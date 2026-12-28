// Landmark regions: every landmark of the selected bone as a flat colour patch on its surface,
// with its name beside it. One overlay mesh per bone and level (a child of the bone's mesh, so it
// follows a spread and a rail slide exactly); built once, freed on a level switch or deselection.
// The data (models/lower_limb/landmark_regions.json, tools/make_landmark_regions.py) gives, per
// landmark and level, the triangles a region touches and one signed value per vertex: the shader
// interpolates it and cuts at zero. The triangles its edge runs through have three values more, at the
// middles of their sides: there the edge is a curve, and stays smooth on a coarse mesh. A section may keep one
// file per level (models/skull/landmark_regions_<level>.json): data.load( level ) reads another
// level's values when the page changes level, and the overlay is built once they are in.
import * as THREE from 'three';
import { followLocal, followPaint, restOf } from './follow.js';
import { clearOfBlue, isCartilage } from './tissue.js';
import { between, meets } from './rays.js';
import { shared } from './cel-material.js';
import { NEARNESS } from './far.js';

export const REGION_OFFSET = - 1;
export const LABEL_GAP = 7;       // CSS px between a region's centre mark and its name
export const LABEL_MIN_CORE = 12; // a region smaller than this on screen (CSS px) gets no name
export const LABEL_MIN_EXTRA = 24;
const OCCLUSION_MARGIN = 0.0015;
const PAINT_POINTS = 160;          // points tried on a landmark's triangles to tell how much of its paint shows
const OCCLUSION_EVERY = 140;      // ms between cover checks while the picture moves
const PALE = '#EDE5D6';
// brief 56: a typical area (its place varies from person to person) is drawn from its patch,
// lifted this far along its normal (m) and offset in depth; its stored region only takes taps
export const BOW_ROOM = 2;        // the largest bow: from one end of the values to the other (they run from - 1 to 1)
export const SOFT_LIFT = 0.0003;
export const SOFT_RENDER_ORDER = 7;
const SOFT_TAP = 1.15;            // a tap counts inside the area's ellipse times this

const VERTEX = /* glsl */ `
attribute float g;
attribute vec4 bow;
attribute vec2 place;
attribute vec2 mark;
attribute vec3 tint;
attribute float deep;
uniform vec2 uViewport;
uniform float uNearer;
varying float vG;
varying vec3 vBow;
varying vec2 vPlace;
varying float vDeep;
varying vec2 vMark;
varying vec3 vTint;
varying vec3 vN;
varying vec3 vP;
varying float vNear;
${ NEARNESS }
void main() {
  vG = g;
  vBow = bow.xyz;
  vPlace = place;
  vDeep = deep;
  vMark = mark;
  vTint = tint;
  vP = position;
  vN = normalMatrix * normal;
  // worked out in the same steps as the part's own surface (cel-material.js), so that the two depths differ by the
  // offset alone: on a flat face that looks straight at the viewer the rounding of other steps hid the paint
  vec4 mv = modelViewMatrix * vec4( position, 1.0 );
  gl_Position = projectionMatrix * mv;
  vNear = nearness( gl_Position.w );
}`;

const FRAGMENT = /* glsl */ `
uniform float uSel;
uniform float uLines;                        // 1: a landmark that is a line stays from far off too
uniform float uPx;
uniform vec3 uLight;
uniform vec3 uPale;
varying float vG;
varying vec3 vBow;                           // the same for the whole triangle: how far the value bows at the middle of each side
varying vec2 vPlace;                         // the shares of the triangle's second and third corner here
varying float vDeep;                         // how deep the middle of the paint lies inside its edge (see depthOf)
varying vec2 vMark;
varying vec3 vTint;
varying vec3 vN;
varying vec3 vP;
varying float vNear;                         // 1 close by, 0 from far off: the lines go (js/far.js), not the picked landmark's
void main() {
  float a = 1.0 - vPlace.x - vPlace.y;       // (as valueAt)
  float g = vG + ${ BOW_ROOM.toFixed( 1 ) } * 4.0 * ( a * vPlace.x * vBow.x + vPlace.x * vPlace.y * vBow.y + vPlace.y * a * vBow.z );
  float w = max( fwidth( g ), 1e-6 );
  float px = - g / w;                        // device pixels inside the region's edge
  float alpha = clamp( px + 0.5, 0.0, 1.0 );
  if ( alpha <= 0.0 ) discard;
  bool sel = abs( vMark.x - uSel ) < 0.5;
  float kind = vMark.y;                      // 1: an extra landmark, 2: a zone under the others
  float near = sel ? 1.0 : vNear;
  if ( kind > 31.5 ) { kind -= 32.0; alpha *= max( near, uLines ); }   // 32: the landmark is a line itself
  if ( kind > 7.5 ) {                        // 8: where others lie on a zone: drawn while it is picked; 16: what they leave of
    if ( kind > 15.5 ? sel : ! sel ) discard;       // it there: drawn at any other time
    kind = mod( kind, 8.0 );
  }
  if ( kind > 3.5 ) discard;                 // a typical area: drawn soft by its own patch, this region only takes taps
  vec3 c = vTint;
  bool zone = kind > 1.5;
  if ( zone ) kind -= 2.0;
  if ( kind > 0.5 ) {                        // an extra (not core) landmark: pale stripes
    float s = step( 0.5, fract( ( vP.x + vP.y + vP.z ) / 0.0044 ) );
    c = mix( c, mix( c, vec3( 1.0 ), 0.62 ), s );
  }
  float lit = step( 0.05, dot( normalize( vN ), uLight ) );
  c *= mix( 0.87, 1.0, lit );                // two flat tones, as the bone's own shading
  if ( uSel >= 0.0 ) c = sel ? mix( c, vec3( 1.0 ), 0.10 ) : mix( c, uPale, 0.4 );
  float lw = min( ( sel ? 2.0 : 1.1 ) * uPx, 0.35 * vDeep / w );   // (a thin line from far off keeps its colour: not all ink)
  float ink = 1.0 - smoothstep( lw - 0.5, lw + 0.5, px );
  vec3 inkColour = sel ? vec3( 0.015, 0.012, 0.02 ) : vTint * 0.5;
  c = mix( c, inkColour, ink * near * ( sel ? 1.0 : ( uSel >= 0.0 ? 0.35 : 0.8 ) ) );
  // a zone (a whole part of the bone) is a wash the bone's own shading shows through
  gl_FragColor = vec4( c, alpha * ( zone && ! sel ? 0.5 : 1.0 ) );
  #include <colorspace_fragment>
}`;

// A typical area, soft: a pale fill, a dashed outline and a pin at its centre, all in one draw.
// vR: 0 at the centre, 1 on the outline ring; vT: the point in the area's own plane (mm).
const SOFT_VERTEX = /* glsl */ `
attribute float r;
attribute vec2 tp;
uniform vec2 uViewport;
uniform float uNearer;
varying float vR;
varying vec2 vT;
varying float vNear;
${ NEARNESS }
void main() {
  vR = r;
  vT = tp;
  gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1.0 );
  vNear = nearness( gl_Position.w );
}`;

const SOFT_FRAGMENT = /* glsl */ `
uniform vec3 uTint;
uniform float uState;                        // 0: shown, 1: selected, 2: another landmark selected
uniform float uPx;
uniform vec2 uAB;                            // half sizes (mm)
varying float vR;
varying vec2 vT;
varying float vNear;
void main() {
  float px = ( 1.0 - vR ) / max( fwidth( vR ), 1e-6 );   // device pixels inside the outline
  float alpha = clamp( px + 0.5, 0.0, 1.0 );
  if ( alpha <= 0.0 ) discard;
  bool sel = uState > 0.5 && uState < 1.5;
  bool dim = uState > 1.5;
  vec3 c = mix( uTint, vec3( 1.0 ), sel ? 0.3 : 0.5 );
  float a = sel ? 0.6 : dim ? 0.2 : 0.4;
  float lw = ( sel ? 2.0 : 1.5 ) * uPx;
  float band = 1.0 - smoothstep( lw - 0.5, lw + 0.5, px );
  float turn = atan( vT.y / uAB.y, vT.x / uAB.x ) / 6.2831853;
  float dash = step( 0.42, fract( turn * 22.0 ) ) * ( sel ? 1.0 : vNear );
  vec3 ink = sel ? vec3( 0.015, 0.012, 0.02 ) : uTint * 0.5;
  c = mix( c, ink, band * dash );
  a = mix( a, dim ? 0.45 : 1.0, band * dash );
  // the pin: a dot of a fixed size on screen, white rim
  float mmPerPx = max( length( fwidth( vT ) ) * 0.7071, 1e-6 );
  float d = length( vT ) / mmPerPx;
  float rp = ( sel ? 4.0 : 3.0 ) * uPx, rim = 1.4 * uPx;
  float pin = 1.0 - smoothstep( rp - 0.5, rp + 0.5, d );
  float ring = 1.0 - smoothstep( rp + rim - 0.5, rp + rim + 0.5, d );
  c = mix( c, vec3( 1.0 ), ring );
  c = mix( c, sel ? ink : uTint * 0.62, pin );
  a = max( a, ring * ( dim ? 0.5 : 1.0 ) );
  gl_FragColor = vec4( c, a * alpha );
  #include <colorspace_fragment>
}`;

// colour: the landmark's; a: the area's half sizes (m)
const softMaterial = ( colour, a ) => new THREE.ShaderMaterial( {
  name: 'typical area',
  uniforms: {
    uTint: { value: new THREE.Color( colour ) }, uState: { value: 0 }, uPx: { value: 1 },
    uAB: { value: new THREE.Vector2( a[ 0 ] * 1000, a[ 1 ] * 1000 ) }, uViewport: shared.uViewport, uNearer: shared.uNearer,
  },
  vertexShader: SOFT_VERTEX, fragmentShader: SOFT_FRAGMENT,
  transparent: true, depthTest: true, depthWrite: false, side: THREE.DoubleSide,
  polygonOffset: true, polygonOffsetFactor: REGION_OFFSET * 2, polygonOffsetUnits: REGION_OFFSET * 2,
  toneMapped: false,
} );

export function decodeRuns( runs ) {
  let count = 0;
  for ( let i = 1; i < runs.length; i += 2 ) count += runs[ i ] + 1;
  const out = new Int32Array( count );
  let at = - 1, k = 0;
  for ( let i = 0; i < runs.length; i += 2 ) {
    at += runs[ i ] + 1;
    for ( let n = 0; n <= runs[ i + 1 ]; n++ ) out[ k++ ] = at + n;
    at += runs[ i + 1 ];
  }
  return out;
}

// A drawn landmark (a groove, a ridge crest, a pit: thinner than the mesh can paint). Its record of a
// level holds l: lines, each a flat list x, y, z, nx, ny, nz ... of points on that level's surface, and
// w: the half width in mm. Each line becomes a ribbon of triangles just above the surface, a line of one
// dot (d: a centre and its rim) a fan; the value g runs from - w on the middle line to + m on the rim, so the regions'
// own shader cuts the edge at w, smooths it and inks it like any region.
export const RIBBON_LIFT = 0.00006;
export function ribbonOf( packed ) {
  const w = ( packed.w || 0.3 ) / 1000, m = Math.max( w * 0.6, 0.0001 ), out = w + m;
  const P = [], N = [], G = [];
  const a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3(), ab = new THREE.Vector3(), ac = new THREE.Vector3();
  const tri = ( pa, pb, pc, ga, gb, gc, n ) => {
    a.copy( pa ); b.copy( pb ); c.copy( pc );
    const flip = ab.subVectors( b, a ).cross( ac.subVectors( c, a ) ).dot( n ) < 0;   // every triangle faces out
    const list = flip ? [ [ a, ga ], [ c, gc ], [ b, gb ] ] : [ [ a, ga ], [ b, gb ], [ c, gc ] ];
    for ( const [ q, g ] of list ) { P.push( q.x, q.y, q.z ); N.push( n.x, n.y, n.z ); G.push( g ); }
  };
  // a fan round a point: from angle a0 to a1 in the plane of n, the angle 0 along the unit vector x
  const fan = ( at, n, x, a0, a1, steps ) => {
    const y = new THREE.Vector3().crossVectors( n, x ).normalize();
    let last = null;
    for ( let k = 0; k <= steps; k++ ) {
      const t = a0 + ( a1 - a0 ) * k / steps;
      const q = at.clone().addScaledVector( x, Math.cos( t ) * out ).addScaledVector( y, Math.sin( t ) * out );
      if ( last ) tri( at, last, q, - w, m, m, n );
      last = q;
    }
  };
  // a dot: its centre, then the points of its rim on the surface (at 1.6 w, as the generator's DOT_OUT)
  for ( const flat of packed.d || [] ) {
    const q = [];
    for ( let i = 0; i + 5 < flat.length; i += 6 ) {
      const n = new THREE.Vector3( flat[ i + 3 ], flat[ i + 4 ], flat[ i + 5 ] ).normalize();
      q.push( { n, at: new THREE.Vector3( flat[ i ], flat[ i + 1 ], flat[ i + 2 ] ).addScaledVector( n, RIBBON_LIFT ) } );
    }
    for ( let k = 1; k < q.length; k++ ) tri( q[ 0 ].at, q[ k ].at, q[ k === q.length - 1 ? 1 : k + 1 ].at, - w, m, m, q[ 0 ].n );
  }
  for ( const flat of packed.l || [] ) {
    const pts = [];
    for ( let i = 0; i + 5 < flat.length; i += 6 ) {
      const n = new THREE.Vector3( flat[ i + 3 ], flat[ i + 4 ], flat[ i + 5 ] ).normalize();
      pts.push( { n, at: new THREE.Vector3( flat[ i ], flat[ i + 1 ], flat[ i + 2 ] ).addScaledVector( n, RIBBON_LIFT ) } );
    }
    if ( ! pts.length ) continue;
    if ( pts.length === 1 ) {
      const n = pts[ 0 ].n;
      const x = new THREE.Vector3( 1, 0, 0 ).cross( n ).lengthSq() > 0.01 ? new THREE.Vector3( 1, 0, 0 ).cross( n ).normalize() : new THREE.Vector3( 0, 1, 0 ).cross( n ).normalize();
      fan( pts[ 0 ].at, n, x, 0, Math.PI * 2, 14 );
      continue;
    }
    // the side of each point: across the line, in the surface
    const dir = new THREE.Vector3();
    pts.forEach( ( q, i ) => {
      dir.subVectors( pts[ Math.min( i + 1, pts.length - 1 ) ].at, pts[ Math.max( i - 1, 0 ) ].at );
      q.t = dir.clone().addScaledVector( q.n, - dir.dot( q.n ) ).normalize();
      q.s = new THREE.Vector3().crossVectors( q.n, q.t ).normalize();
      q.l = q.at.clone().addScaledVector( q.s, out );
      q.r = q.at.clone().addScaledVector( q.s, - out );
    } );
    for ( let i = 0; i + 1 < pts.length; i++ ) {
      const p = pts[ i ], q = pts[ i + 1 ];
      tri( p.l, p.at, q.at, m, - w, - w, p.n ); tri( p.l, q.at, q.l, m, - w, m, q.n );
      tri( p.at, p.r, q.r, - w, m, m, p.n ); tri( p.at, q.r, q.at, - w, m, - w, q.n );
    }
    // round ends
    const first = pts[ 0 ], last = pts[ pts.length - 1 ];
    fan( first.at, first.n, first.s, 0, Math.PI, 6 );
    fan( last.at, last.n, last.s, Math.PI, Math.PI * 2, 6 );
  }
  return { P: Float32Array.from( P ), N: Float32Array.from( N ), G: Float32Array.from( G ), count: G.length };
}

// The places a drawn landmark is made of, for a tap and for a label's line: those of each line (of a dot its middle), each
// with the way the bone faces there; w: half its width (m).
function placesOf( packed ) {
  const ways = ( packed.l || packed.d ).map( ( flat ) => {
    const way = [];
    for ( let i = 0; i + 5 < flat.length && ( packed.l || ! i ); i += 6 ) way.push( { at: new THREE.Vector3().fromArray( flat, i ), n: new THREE.Vector3().fromArray( flat, i + 3 ) } );
    return way;
  } );
  return { ways, w: ( packed.w || 0.3 ) / 1000 };
}

// The value of a region in its triangle n (its place in cut.tris) where the triangle's corners have the shares a, b and c:
// straight from corner to corner, and in the triangles the edge runs through bowed by what the middles of the sides say
// (cut.bow, three to a triangle: how far each of them is from the straight line).
export function valueAt( cut, n, a, b, c ) {
  const i = n * 3, g = a * cut.g[ i ] + b * cut.g[ i + 1 ] + c * cut.g[ i + 2 ], bow = cut.bow;
  return bow ? g + 4 * ( a * b * bow[ i ] + b * c * bow[ i + 1 ] + c * a * bow[ i + 2 ] ) : g;
}
const valuesOf = ( { g, bow }, n ) => [ g[ n * 3 ], g[ n * 3 + 1 ], g[ n * 3 + 2 ], bow ? bow[ n * 3 ] : 0, bow ? bow[ n * 3 + 1 ] : 0, bow ? bow[ n * 3 + 2 ] : 0 ];
const valueOf = ( x, a, b, c ) => a * x[ 0 ] + b * x[ 1 ] + c * x[ 2 ] + 4 * ( a * b * x[ 3 ] + b * c * x[ 4 ] + c * a * x[ 5 ] );
// The least value at the corners of a triangle and the middles of its sides: below 0 where the paint has a part of it.
export function leastOf( cut, n ) {
  const i = n * 3, g = cut.g, bow = cut.bow, least = Math.min( g[ i ], g[ i + 1 ], g[ i + 2 ] );
  return bow ? Math.min( least, ( g[ i ] + g[ i + 1 ] ) / 2 + bow[ i ], ( g[ i + 1 ] + g[ i + 2 ] ) / 2 + bow[ i + 1 ], ( g[ i + 2 ] + g[ i ] ) / 2 + bow[ i + 2 ] ) : least;
}

// A region whose edge is curved: b, the triangles the edge runs through (runs), and q, their values, one byte each (its root,
// so that small ones are fine): first of every corner they have, then of the middle of every side they have, both in the order
// of the mesh's points. Of the other triangles t and g only say which lie in it as a whole; there the corners that b does not
// have keep their value of g, brought to the scale of q by r.
function curvedOf( packed, tris, corners, g, corner, points ) {
  const edge = decodeRuns( packed.b ), bytes = decodeBytes( packed.q ), own = new Int32Array( edge.length * 3 ), sides = new Float64Array( own.length );
  const value = ( i ) => ( i < bytes.length ? bytes[ i ] * Math.abs( bytes[ i ] ) / 16129 : 1 );
  for ( let i = 0; i < own.length; i ++ ) own[ i ] = corner( edge[ ( i - i % 3 ) / 3 ], i % 3 );
  for ( let i = 0; i < own.length; i ++ ) { const a = own[ i ], b = own[ i % 3 === 2 ? i - 2 : i + 1 ]; sides[ i ] = Math.min( a, b ) * points + Math.max( a, b ); }
  const order = orderOf( own ), sorted = sides.slice().sort(), every = sorted.filter( ( k, i ) => ! i || k !== sorted[ i - 1 ] );
  // both lists are in order: the triangles of the edge, and between them those that lie in the region as a whole (from: the
  // place in the one list, or - 1 - the place in the other)
  const from = new Int32Array( tris.length + edge.length );
  let count = 0;
  for ( let i = 0, j = 0; i < edge.length || j < tris.length; ) {
    if ( j === tris.length || edge[ i ] <= tris[ j ] ) { if ( edge[ i ] === tris[ j ] ) j ++; from[ count ++ ] = - 1 - i ++; continue; }
    if ( g[ j * 3 ] < 0 && g[ j * 3 + 1 ] < 0 && g[ j * 3 + 2 ] < 0 ) from[ count ++ ] = j;
    j ++;
  }
  const cut = { tris: new Int32Array( count ), corners: new Int32Array( count * 3 ), g: new Float32Array( count * 3 ), bow: new Float32Array( count * 3 ) };
  for ( let n = 0; n < count; n ++ ) {
    const j = from[ n ], i = - 1 - j, o = n * 3;
    cut.tris[ n ] = j < 0 ? edge[ i ] : tris[ j ];
    for ( let c = 0; c < 3; c ++ ) {
      const v = cut.corners[ o + c ] = j < 0 ? own[ i * 3 + c ] : corners[ j * 3 + c ], at = order.at( v );
      cut.g[ o + c ] = at < 0 ? g[ j * 3 + c ] * packed.r : value( at );
    }
    for ( let c = 0; j < 0 && c < 3; c ++ ) cut.bow[ o + c ] = value( order.count + placeOf( every, sides[ i * 3 + c ] ) ) - ( cut.g[ o + c ] + cut.g[ o + ( c + 1 ) % 3 ] ) / 2;
  }
  cut.at = new Places( cut.tris );
  return cut;
}

// Where a number stands in a list that is in order (- 1: not in it).
function placeOf( list, number ) {
  let a = 0, b = list.length;
  while ( a < b ) { const m = ( a + b ) >> 1; if ( list[ m ] < number ) a = m + 1; else b = m; }
  return list[ a ] === number ? a : - 1;
}
// Where a triangle of the bone stands among those of a region (as a Map would say it, without the room of one).
class Places {
  constructor( tris ) { this.tris = tris; }
  get( t ) { const n = placeOf( this.tris, t ); return n < 0 ? undefined : n; }
  has( t ) { return placeOf( this.tris, t ) >= 0; }
  keys() { return this.tris.values(); }
}
// The points of a list in the order of the mesh, each once: how many, and the place of a point among them (- 1: not one of them).
function orderOf( list ) {
  let low = Infinity, high = - 1, count = 0;
  for ( const v of list ) { if ( v < low ) low = v; if ( v > high ) high = v; }
  const place = new Int32Array( Math.max( 0, high - low + 1 ) );
  for ( const v of list ) place[ v - low ] = 1;
  for ( let i = 0; i < place.length; i ++ ) if ( place[ i ] ) place[ i ] = ++ count;
  return { count, at: ( v ) => ( v < low || v > high ? - 1 : place[ v - low ] - 1 ) };
}

// How deep a place on a bone's triangle lies inside a landmark's paint: below 0 on the paint, null where there is none.
// A drawn landmark (a line, a dot) has no triangles of the bone: a place near its line is on it, a finger may miss it by a
// little (TAP_ROOM), and the other side of a thin bone is not meant.
const TAP_ROOM = 1.4;
const tapSpan = new THREE.Line3(), tapNear = new THREE.Vector3(), tapFace = new THREE.Triangle(), tapN = new THREE.Vector3(), tapBary = new THREE.Vector3();
export function paintValue( cut, geometry, face, place ) {
  const position = geometry.getAttribute( 'position' ), index = geometry.index, n = cut.at.get( face );
  if ( ! cut.line && n === undefined ) return null;
  const corner = ( c ) => cut.line ? ( index ? index.getX( face * 3 + c ) : face * 3 + c ) : cut.corners[ n * 3 + c ];
  tapFace.setFromAttributeAndIndices( position, corner( 0 ), corner( 1 ), corner( 2 ) );
  if ( ! cut.line ) {
    if ( ! tapFace.getBarycoord( place, tapBary ) ) return null;
    return valueAt( cut, n, tapBary.x, tapBary.y, tapBary.z );
  }
  tapFace.getNormal( tapN );
  let least = Infinity;
  for ( const way of cut.line.ways ) {
    for ( let i = 0; i < way.length; i ++ ) {
      if ( way[ i ].n.dot( tapN ) < - 0.3 ) continue;
      tapSpan.set( way[ Math.max( i - 1, 0 ) ].at, way[ i ].at ).closestPointToPoint( place, true, tapNear );
      least = Math.min( least, tapNear.distanceTo( place ) );
    }
  }
  return least < Infinity ? least / ( cut.line.w * TAP_ROOM ) - 1 : null;
}

// How deep the middle of a landmark's paint lies inside its edge, in the value the edge is cut from (half the width of a
// line): the middle one of what its triangles reach.
export function depthOf( cut ) {
  if ( cut.deep ) return cut.deep;
  const from = cut.ribbon ? { g: cut.ribbon.G } : cut, deep = new Float32Array( Math.floor( from.g.length / 3 ) );
  let count = 0;
  for ( let n = 0; n < deep.length; n ++ ) { const d = - leastOf( from, n ); if ( d > 0 ) deep[ count ++ ] = d; }
  deep.subarray( 0, count ).sort();
  return cut.deep = count ? deep[ count >> 1 ] : 1;
}

// Two washes on the same ground would mix to a colour that is neither's, so the one below gives way: the wash of a shaft is
// drawn only where the washes of its surfaces leave it bare. A triangle that none of them reaches is drawn as it is. One that
// they reach (under) is drawn only while the landmark is picked; at any other time what is left of it is, when it is cut along
// their edges: in every triangle the edge of a landmark is a straight line, or, where it bends by more than a hair, a line
// through each of the small triangles it is first taken apart into. What is left, by threes: a triangle of the landmark's (tri,
// its place in cut.tris) and the shares of that triangle's second and third corner. rest: the bone's points.
export function scrapsOf( cut, others, rest ) {
  const under = new Uint8Array( cut.tris.length ), next = others.map( () => 0 ), tri = [], shares = [];
  for ( let i = 0; i < under.length; i ++ ) {
    const t = cut.tris[ i ], edges = [];
    let fine = 0, covered = false;
    for ( let k = 0; k < others.length && ! covered; k ++ ) {
      const { tris } = others[ k ];
      while ( tris[ next[ k ] ] < t ) next[ k ] ++;
      const j = next[ k ], values = tris[ j ] === t && valuesOf( others[ k ], j );
      if ( ! values || edges.some( ( edge ) => edge.values.every( ( x, n ) => x === values[ n ] ) ) ) continue;   // (one edge of two landmarks is cut once)
      const size = sizeFor( bendOf( others[ k ], j, rest ) ), at = ( size ? SPLIT[ 2 ] : SPLIT[ 0 ] ).points.map( ( q ) => valueOf( values, ...q ) );
      if ( Math.min( ...at ) > 0 ) continue;
      under[ i ] = 1;
      covered = Math.max( ...at ) <= 0;
      fine = Math.max( fine, size );
      edges.push( Object.assign( ( q ) => valueOf( values, ...q ) - 1e-6, { values } ) );   // (two edges that are one leave nothing)
    }
    if ( covered || ! edges.length ) continue;
    for ( let left of SPLIT[ fine ].small ) {
      for ( const edge of edges ) {
        const at = left.map( edge ), old = left;
        left = old.flatMap( ( q, n ) => {
          const m = ( n + 1 ) % old.length, a = at[ n ], b = at[ m ];
          const cross = ( a > 0 ) === ( b > 0 ) ? [] : [ q.map( ( x, k ) => x + ( old[ m ][ k ] - x ) * a / ( a - b ) ) ];
          return a > 0 ? [ q, ...cross ] : cross;
        } );
        if ( left.length < 3 ) break;
      }
      for ( let n = 2; n < left.length; n ++ ) for ( const q of [ left[ 0 ], left[ n - 1 ], left[ n ] ] ) { tri.push( i ); shares.push( q[ 1 ], q[ 2 ] ); }
    }
  }
  return { length: tri.length, under, tri: Int32Array.from( tri ), shares: Float32Array.from( shares ) };
}
// How far (mm) the edge of a region bends away from a straight line within one of its triangles.
function bendOf( { g, bow, corners }, n, rest ) {
  const i = n * 3, most = bow ? Math.max( Math.abs( bow[ i ] ), Math.abs( bow[ i + 1 ] ), Math.abs( bow[ i + 2 ] ) ) : 0;
  if ( ! most ) return 0;
  let side = 0;
  for ( let c = 0; c < 3; c ++ ) {
    const a = corners[ i + c ] * 3, b = corners[ i + ( c + 1 ) % 3 ] * 3;
    side = Math.max( side, Math.hypot( rest[ a ] - rest[ b ], rest[ a + 1 ] - rest[ b + 1 ], rest[ a + 2 ] - rest[ b + 2 ] ) );
  }
  return most / ( Math.max( g[ i ], g[ i + 1 ], g[ i + 2 ] ) - Math.min( g[ i ], g[ i + 1 ], g[ i + 2 ] ) ) * side * 1000;
}
// A triangle whole (0), or taken apart into small ones, two (1) or four (2) to a side: the shares of its corners at theirs, and at
// every point. Half as large, a triangle has a quarter of the bend; what is left of it may be a hair.
const HAIR = 0.02, SPLIT = [ 1, 2, 4 ].map( ( n ) => {
  const q = ( x, y ) => [ 1 - ( x + y ) / n, x / n, y / n ], small = [], points = [];
  for ( let b = 0; b <= n; b ++ ) for ( let c = 0; b + c <= n; c ++ ) {
    points.push( q( b, c ) );
    if ( b + c < n ) small.push( [ q( b, c ), q( b + 1, c ), q( b, c + 1 ) ] );
    if ( b + c < n - 1 ) small.push( [ q( b + 1, c ), q( b + 1, c + 1 ), q( b, c + 1 ) ] );
  }
  return { small, points };
} );
const sizeFor = ( bend ) => ( bend <= HAIR ? 0 : bend <= HAIR * 4 ? 1 : 2 );

export function decodeBytes( text ) {
  const raw = atob( text );
  const out = new Int8Array( raw.length );
  for ( let i = 0; i < raw.length; i++ ) out[ i ] = raw.charCodeAt( i ) << 24 >> 24;
  return out;
}

// The paint of a part's landmarks in the buffers that the shader reads, laid one region after the other: the place and normal of
// each corner, the region's colour, number and kind (see the shader), the value, how deep the region is, the bows of the
// triangle (the same at each of its corners), which corner this is (or the shares of them, inside a triangle), and src, the
// part's own point that it sits on. Small numbers: a bone's paint has many corners.
export class Paint {
  constructor( total, geometry ) {
    this.rest = restOf( geometry );
    this.normal = geometry.getAttribute( 'normal' );
    this.at = 0;   // the next corner
    this.P = new Float32Array( total * 3 ); this.N = new Int16Array( total * 4 ); this.tint = new Uint16Array( total * 4 ); this.G = new Float32Array( total );
    this.mark = new Float32Array( total * 2 ); this.deep = new Float32Array( total ); this.bow = new Int16Array( total * 4 ); this.place = new Uint16Array( total * 2 );
    this.src = new Int32Array( total ).fill( - 1 );
  }
  // what is the same for a whole region
  _same( count, cut, colour, number ) {
    const from = this.at, to = from + count, rgb = [ colour.r, colour.g, colour.b ].map( ( x ) => Math.round( x * 65535 ) );
    this.deep.fill( depthOf( cut ), from, to );
    for ( let o = from; o < to; o ++ ) { this.tint[ o * 4 ] = rgb[ 0 ]; this.tint[ o * 4 + 1 ] = rgb[ 1 ]; this.tint[ o * 4 + 2 ] = rgb[ 2 ]; this.mark[ o * 2 ] = number; }
    this.at = to;
    return from;
  }
  // a region: its triangles of the part, or a drawn landmark's own ones (a ribbon on the surface; 32: a line, which goes
  // from far off). bare: only its name shows and
  // it takes taps, nothing of it is painted; under: what others lie on is drawn while the region is picked (8)
  lay( cut, colour, number, kind, { bare = false, under = null } = {} ) {
    const { ribbon, corners, g, bow } = cut, { P, N, G, mark, place, src, rest, normal } = this, from = this._same( ribbon ? ribbon.count : corners.length, cut, colour, number );
    if ( ribbon ) {
      P.set( ribbon.P, from * 3 ); G.set( ribbon.G, from );
      for ( let i = 0, o = from; i < ribbon.count; i ++, o ++ ) { for ( let k = 0; k < 3; k ++ ) N[ o * 4 + k ] = Math.round( ribbon.N[ i * 3 + k ] * 32767 ); mark[ o * 2 + 1 ] = kind % 2 + ( cut.drawn ? 32 : 0 ); }
      return;
    }
    for ( let i = 0, o = from; i < corners.length; i ++, o ++ ) {
      const v = corners[ i ], c = i % 3, q = o * 4;
      P[ o * 3 ] = rest[ v * 3 ]; P[ o * 3 + 1 ] = rest[ v * 3 + 1 ]; P[ o * 3 + 2 ] = rest[ v * 3 + 2 ];
      if ( normal ) { N[ q ] = Math.round( normal.getX( v ) * 32767 ); N[ q + 1 ] = Math.round( normal.getY( v ) * 32767 ); N[ q + 2 ] = Math.round( normal.getZ( v ) * 32767 ); }
      G[ o ] = bare ? 1 : g[ i ];
      mark[ o * 2 + 1 ] = under && under[ ( i - c ) / 3 ] ? kind + 8 : kind;
      if ( bow && ! bare ) this._bows( o, bow, i - c );
      place[ o * 2 ] = c === 1 ? 65535 : 0; place[ o * 2 + 1 ] = c === 2 ? 65535 : 0;
      src[ o ] = v;
    }
  }
  // what others leave of a region (see scrapsOf), drawn while it is not picked (16)
  layScraps( cut, { length, tri, shares }, colour, number, kind ) {
    const { corners, g } = cut, { P, N, G, mark, place, src, rest, normal } = this, from = this._same( length, cut, colour, number ), n = new THREE.Vector3(), sum = new THREE.Vector3();
    for ( let k = 0, o = from; k < length; k ++, o ++ ) {
      const i = tri[ k ] * 3, b = shares[ k * 2 ], c = shares[ k * 2 + 1 ], own = [ 1 - b - c, b, c ];
      sum.set( 0, 0, 0 );
      for ( let j = 0; j < 3; j ++ ) {
        const v = corners[ i + j ];
        for ( let x = 0; x < 3; x ++ ) P[ o * 3 + x ] += own[ j ] * rest[ v * 3 + x ];
        if ( normal ) sum.addScaledVector( n.fromBufferAttribute( normal, v ), own[ j ] );
        G[ o ] += own[ j ] * g[ i + j ];
        if ( own[ j ] >= Math.max( ...own ) ) src[ o ] = v;
      }
      N[ o * 4 ] = Math.round( sum.x * 32767 ); N[ o * 4 + 1 ] = Math.round( sum.y * 32767 ); N[ o * 4 + 2 ] = Math.round( sum.z * 32767 );
      mark[ o * 2 + 1 ] = kind + 16;
      if ( cut.bow ) this._bows( o, cut.bow, i );
      place[ o * 2 ] = Math.round( b * 65535 ); place[ o * 2 + 1 ] = Math.round( c * 65535 );
    }
  }
  _bows( o, bow, i ) { for ( let k = 0; k < 3; k ++ ) this.bow[ o * 4 + k ] = Math.round( bow[ i + k ] / BOW_ROOM * 32767 ); }
  geometry() {
    const out = new THREE.BufferGeometry(), give = ( name, array, size, whole = false ) => out.setAttribute( name, new THREE.BufferAttribute( array, size, whole ) );
    give( 'position', this.P, 3 ); give( 'normal', this.N, 4, true ); give( 'tint', this.tint, 4, true ); give( 'g', this.G, 1 );
    give( 'mark', this.mark, 2 ); give( 'deep', this.deep, 1 ); give( 'bow', this.bow, 4, true ); give( 'place', this.place, 2, true );
    return out;
  }
}

const noRaycast = () => {};

export class LandmarkRegions {

  // entries: [ { id, part, kind, depth, typical } ]; nameOf( id ) gives the name in the current language,
  // noteOf( id ) a landmark's note in it (or null); data.patches: typical_area_patches.json (or null)
  constructor( viewer, data, entries, { nameOf, noteOf = () => null } ) {
    this.viewer = viewer;
    this.nameOf = nameOf;
    this.noteOf = noteOf;
    this.patches = data.patches?.marks || {};
    this.patchSegs = data.patches?.segs || 32;
    this.softGeometry = new Map();   // id|level -> the patch's geometry (kept: 129 points each)
    this.palette = data.palette;
    this.load = typeof data.load === 'function' ? data.load : null;
    this.loaded = new Set( data.loaded || [ 'full', 'medium', 'low' ] );
    this.loading = new Map();
    this.byId = new Map();
    this.byPart = new Map();
    for ( const entry of entries ) {
      const mark = data.marks[ entry.id ];
      if ( ! mark || ! viewer.parts.has( entry.part ) ) continue;
      const record = {
        id: entry.id, part: entry.part, extra: entry.depth !== 'core', zone: mark.k <= 0, mark, z: mark.z, size: mark.mm2 || 0,
        under: !! mark.under,   // nothing of it shows until it is picked: its smaller parts lie over it
        line: entry.line === true,   // drawn as a line (js/curves.js): its region holds its name and takes taps, nothing of it is painted
        colour: this.palette[ mark.c % this.palette.length ],
        // a typical area with a patch for every level: drawn soft (its stored region only takes taps)
        soft: entry.typical === true && [ 'full', 'medium', 'low' ].every( ( level ) => this.patches[ entry.id ]?.[ level ]?.v?.length >= 3 ),
        // places for its name, the best first: a point well inside what shows of it, and its normal
        spots: mark.a.map( ( a ) => ( { at: new THREE.Vector3( a[ 0 ], a[ 1 ], a[ 2 ] ), normal: new THREE.Vector3( a[ 3 ], a[ 4 ], a[ 5 ] ).normalize() } ) ),
      };
      record.anchor = record.spots[ 0 ].at;
      this.byId.set( entry.id, record );
      if ( ! this.byPart.has( entry.part ) ) this.byPart.set( entry.part, [] );
      this.byPart.get( entry.part ).push( record );
    }
    for ( const [ part, list ] of this.byPart ) {
      list.sort( ( a, b ) => a.z - b.z );
      if ( isCartilage( viewer.parts.get( part ).def ) ) clearOfBlue( list, this.palette );
    }

    this.material = new THREE.ShaderMaterial( {
      name: 'landmark regions',
      uniforms: {
        uSel: { value: - 1 }, uPx: { value: 1 },
        uLight: { value: new THREE.Vector3( - 0.55, 0.62, 0.56 ).normalize() },
        uPale: { value: new THREE.Color( PALE ) }, uViewport: shared.uViewport, uNearer: shared.uNearer, uLines: { value: 0 },
      },
      vertexShader: VERTEX, fragmentShader: FRAGMENT,
      transparent: true, depthTest: true, depthWrite: false,
      polygonOffset: true, polygonOffsetFactor: REGION_OFFSET, polygonOffsetUnits: REGION_OFFSET,
      toneMapped: false,
    } );
    viewer.ahead?.add( this.material, { normal: [ Int16Array, 4, true ], tint: [ Uint16Array, 4, true ], g: 1, bow: [ Int16Array, 4, true ], place: [ Uint16Array, 2, true ], mark: 2, deep: 1 } ); // (the first pick finds it ready: its points as Paint lays them)
    if ( [ ...this.byId.values() ].some( ( record ) => record.soft ) ) this._keepProgram( softMaterial( PALE, [ 0.01, 0.01 ] ), { tp: 2, r: 1 }, true );
    this.display = { part: null, ids: [], selected: null, lang: null };
    this.overlay = null;   // { mesh, part, level, shown: [ record ], index: Map id -> n, cuts: Map id -> { tris: Map, g } }
    this.builds = 0;
    this.labels = [];
    this.sizes = new ResizeObserver( () => this._resized() );
    this.layer = document.createElement( 'div' );
    this.layer.id = 'landmark-labels';
    this.layer.setAttribute( 'aria-hidden', 'true' );
    viewer.canvas.after( this.layer );
    this.ray = new THREE.Raycaster();
    this.ray.firstHitOnly = true;
    this._occAt = 0;
    viewer.on( 'level', () => this._level() );
    viewer.on( 'frame', () => this._placeLabels( false ) );
    viewer.on( 'rest', () => this._placeLabels( true ) );
    // the names shown, in the canvas's own box: the round buttons of "Spread apart" keep clear of them (rails.js, brief 58)
    viewer.labelBoxes = () => this.labels.filter( ( label ) => label.shown && label.box ).map( ( label ) => label.box );
  }

  colourOf( id ) { return this.byId.get( id )?.colour || null; }

  // a level change: drawn again on that level's mesh (_build reads its values first when they are
  // kept per level and not read yet)
  _level() { this._drop(); this._build(); this._labelsSoon(); }

  // Is the paint read that lies on the shape the part has now?
  isRead( part ) { return ! this.load || this.loaded.has( this.viewer.levelOf( part ) ); }
  // read what these parts' shapes need
  readFor( parts ) { return Promise.all( [ ...new Set( parts.map( ( id ) => this.viewer.levelOf( id ) ) ) ].map( ( level ) => this.loadLevel( level ) ) ); }

  // read one level's region values (once; a second call waits for the first)
  loadLevel( level ) {
    if ( this.loaded.has( level ) || ! this.load ) return Promise.resolve();
    if ( ! this.loading.has( level ) ) {
      this.loading.set( level, this.load( level ).then( ( marks ) => {
        for ( const [ id, mark ] of Object.entries( marks || {} ) ) {
          const record = this.byId.get( id );
          if ( record && mark[ level ] ) record.mark[ level ] = mark[ level ];
        }
        this.loaded.add( level );
      } ).finally( () => this.loading.delete( level ) ) );
    }
    return this.loading.get( level );
  }

  // part: the bone whose regions are painted (null: none); ids: the landmarks to paint on it
  // colours (optional): a Map of landmark id -> colour that replaces the landmark's own (the
  // Relations tab paints attachments by kind); names: false paints without the name labels;
  // lines: landmarks that are lines stay from far off (js/far.js)
  setDisplay( { part, ids, selected, lang, colours = null, names = true, lines = false } ) {
    const old = this.display;
    const key = ( d ) => d.part + '|' + d.ids.join() + '|' + ( d.colours ? d.ids.map( ( id ) => d.colours.get( id ) || '' ).join() : '' ) + '|' + ( d.names === false ? 0 : 1 );
    const next = { part: part && ids.length ? part : null, ids: part ? ids.filter( ( id ) => this.byId.get( id )?.part === part ) : [], selected, lang, colours, names, lines };
    if ( ! next.ids.length ) next.part = null;
    // (the cartilage on a bone goes see-through, or it would cover the joint surfaces' paint)
    if ( next.part !== old?.part ) this.viewer.setBare?.( next.part ? [ next.part ] : [] );
    this.display = next;
    this.material.uniforms.uLines.value = lines ? 1 : 0;
    if ( key( old ) !== key( next ) ) {
      this._drop();
      this._build();
    } else if ( old.lang !== next.lang ) this._buildLabels();
    if ( old.selected !== next.selected || key( old ) !== key( next ) ) this._syncSelected();
    // (nothing new to show: the names are placed with the next frame, asked for here. Placing them looks along a ray to
    // each, and one pick calls this three times)
    if ( key( old ) !== key( next ) || old.selected !== next.selected || old.lang !== next.lang ) this._placeLabels( true );
    this.viewer.requestRender();
  }

  // (2026-12-22) Quiet: the colours and names step back while their muscle plays in red (js/feat_landmarks.js). Nothing is
  // taken down, so all is as it was when the Play is over.
  setQuiet( on ) {
    if ( !! this.quiet === !! on ) return;
    this.quiet = !! on;
    this._showOverlay();
    this._placeLabels( true );
    this.viewer.requestRender();
  }

  _showOverlay() { for ( const mesh of this.overlay ? [ this.overlay.mesh, ...this.overlay.soft.map( ( soft ) => soft.mesh ) ] : [] ) mesh.visible = ! this.quiet; }

  _drop() {
    const o = this.overlay;
    if ( ! o ) return;
    o.mesh.removeFromParent();
    o.mesh.geometry.dispose();
    for ( const soft of o.soft ) { soft.mesh.removeFromParent(); soft.material.dispose(); if ( soft.tube && ! soft.mesh.userData.seeThrough ) soft.mesh.geometry.dispose(); }
    this.overlay = null;
    this.layer.replaceChildren();
    this.labels = [];
  }

  // The values of one region at the corners of its triangles, read against this level's own index.
  // kept per geometry, region and level: a bone's regions are cut once, not at every repaint
  _cut( record, level, geometry ) {
    if ( level === this.viewer.level ) level = this.viewer.levelOf( record.part );   // (a part may have another level's shape)
    if ( ! this._cuts ) this._cuts = new WeakMap();
    let m = this._cuts.get( geometry );
    if ( ! m ) { m = new Map(); this._cuts.set( geometry, m ); }
    const key = record.id + '|' + level;
    if ( ! m.has( key ) ) {
      const cut = this._cutNow( record, level, geometry );
      if ( ! cut ) return null;   // (this level's paint is not loaded yet: asked again later)
      m.set( key, cut );
    }
    return m.get( key );
  }

  // The bone's triangles that a landmark's paint lies on, on the level shown: Map triangle -> its area (mm2). null: this
  // level's paint is not loaded, or the landmark is drawn as a line or a tube of its own.
  facesOf( id ) {
    const record = this.byId.get( id ), level = this.viewer.level && record && this.viewer.levelOf( record.part );
    const geometry = record && level && this.viewer.parts.get( record.part )?.mesh?.geometry;
    const cut = geometry && this._cut( record, level, geometry );
    if ( ! cut?.tris?.length ) return null;
    if ( cut.faces ) return cut.faces;
    const pos = geometry.getAttribute( 'position' ), [ a, b, c ] = [ 0, 1, 2 ].map( () => new THREE.Vector3() );
    cut.faces = new Map();
    for ( let i = 0; i < cut.tris.length; i ++ ) {
      if ( valueAt( cut, i, 1 / 3, 1 / 3, 1 / 3 ) >= 0 ) continue;
      [ a, b, c ].forEach( ( v, k ) => v.fromBufferAttribute( pos, cut.corners[ i * 3 + k ] ) );
      cut.faces.set( cut.tris[ i ], b.sub( a ).cross( c.sub( a ) ).length() / 2 * 1e6 );
    }
    return cut.faces;
  }

  // Where a landmark's paint lies on the level shown: points spread evenly over it, each with its normal, and the area
  // (mm2) that each stands for, in the bone's own frame on its resting shape. null: this level's paint is not loaded, or
  // the landmark is a canal drawn through the bone (seen from every side).
  paintOf( id ) {
    const record = this.byId.get( id ), level = this.viewer.level && record && this.viewer.levelOf( record.part );
    const geometry = record && level && this.viewer.parts.get( record.part )?.mesh?.geometry;
    const cut = geometry && this._cut( record, level, geometry );
    if ( ! cut ) return null;
    if ( cut.paint ) return cut.paint;
    // its triangles: corners, normals and the value that is below 0 where the paint is
    const soft = record.soft && this.patches[ id ] ? this._softGeometry( record, level ) : null, r = cut.ribbon;
    const P = soft ? soft.getAttribute( 'position' ).array : restOf( geometry ), N = soft ? null : geometry.getAttribute( 'normal' );
    const count = soft ? soft.index.count : r ? r.count : cut.corners.length;
    const corner = ( i, at, n ) => {
      const v = soft ? soft.index.getX( i ) : cut.corners[ i ];
      if ( r ) { at.fromArray( r.P, i * 3 ); n.fromArray( r.N, i * 3 ); return r.G[ i ]; }
      at.fromArray( P, v * 3 );
      if ( soft ) n.copy( soft.userData.n ); else if ( N ) n.fromBufferAttribute( N, v ); else n.set( 0, 0, 0 );
      return soft ? - 1 : cut.g[ i ];
    };
    const at = [ 0, 1, 2 ].map( () => new THREE.Vector3() ), n = [ 0, 1, 2 ].map( () => new THREE.Vector3() ), g = [ 0, 0, 0 ];
    const read = ( t ) => { for ( let k = 0; k < 3; k ++ ) g[ k ] = corner( t * 3 + k, at[ k ], n[ k ] ); };
    const face = new THREE.Vector3(), side = new THREE.Vector3(), sums = new Float64Array( count / 3 );
    let whole = 0;
    for ( let t = 0; t < sums.length; t ++ ) {
      read( t );
      if ( ( soft || r ? Math.min( ...g ) : leastOf( cut, t ) ) < 0 ) whole += face.subVectors( at[ 1 ], at[ 0 ] ).cross( side.subVectors( at[ 2 ], at[ 0 ] ) ).length() / 2;
      sums[ t ] = whole;
    }
    const points = [];
    for ( let k = 0, t = 0; whole > 0 && k < PAINT_POINTS; k ++ ) {
      while ( sums[ t ] < ( k + 0.5 ) / PAINT_POINTS * whole ) t ++;
      read( t );
      let u = ( 0.5 + k * 0.7548776662466927 ) % 1, v = ( 0.5 + k * 0.5698402909980532 ) % 1;
      if ( u + v > 1 ) { u = 1 - u; v = 1 - v; }
      const w = 1 - u - v;
      if ( ( soft || r ? w * g[ 0 ] + u * g[ 1 ] + v * g[ 2 ] : valueAt( cut, t, w, u, v ) ) >= 0 ) continue;
      face.subVectors( at[ 1 ], at[ 0 ] ).cross( side.subVectors( at[ 2 ], at[ 0 ] ) ).normalize();
      if ( face.dot( side.copy( n[ 0 ] ).add( n[ 1 ] ).add( n[ 2 ] ) ) < 0 ) face.negate();
      points.push( { at: new THREE.Vector3().addScaledVector( at[ 0 ], w ).addScaledVector( at[ 1 ], u ).addScaledVector( at[ 2 ], v ), normal: face.clone() } );
    }
    return cut.paint = points.length ? { points, area: whole * 1e6 / PAINT_POINTS } : null;
  }
  _cutNow( record, level, geometry ) {
    const packed = record.mark[ level ];
    if ( ! packed ) return null;
    if ( packed.l || packed.d ) return { tris: new Int32Array( 0 ), corners: new Int32Array( 0 ), g: new Float32Array( 0 ), at: new Map(), ribbon: ribbonOf( packed ), line: placesOf( packed ), drawn: !! packed.l };
    // a canal inside the bone (tube: its true course, x y z per point; r: radius mm): drawn as a tube seen through the bone
    if ( packed.tube && ! packed.t ) return { tris: new Int32Array( 0 ), corners: new Int32Array( 0 ), g: new Float32Array( 0 ), at: new Map(), tube: packed };
    const index = geometry.index;
    const count = Math.floor( ( index ? index.count : geometry.getAttribute( 'position' ).count ) / 3 );
    const tris = decodeRuns( packed.t ).filter( ( t ) => t < count );
    const values = decodeBytes( packed.g );
    const corners = new Int32Array( tris.length * 3 );
    for ( let i = 0; i < tris.length; i++ ) {
      for ( let c = 0; c < 3; c++ ) corners[ i * 3 + c ] = index ? index.getX( tris[ i ] * 3 + c ) : tris[ i ] * 3 + c;
    }
    const order = orderOf( corners ), g = new Float32Array( corners.length );
    for ( let i = 0; i < corners.length; i++ ) g[ i ] = ( values[ order.at( corners[ i ] ) ] ?? 127 ) / 127;
    const tube = packed.tube ? packed : undefined;
    if ( packed.b ) return { ...curvedOf( packed, tris, corners, g, ( t, c ) => index ? index.getX( t * 3 + c ) : t * 3 + c, geometry.getAttribute( 'position' ).count ), tube };
    return { tris, corners, g, at: new Places( tris ), tube };
  }

  _build() {
    const { part, ids } = this.display;
    const viewer = this.viewer;
    const level = viewer.level && part ? viewer.levelOf( part ) : viewer.level;
    if ( part && ids.length && this.load && level && ! this.loaded.has( level ) ) {
      this.loadLevel( level ).then( () => {
        if ( this.display.part !== part || viewer.levelOf( part ) !== level || this.overlay ) return;
        this._build();
        this._labelsSoon();
        viewer.requestRender();
      }, ( error ) => console.warn( 'landmark regions not loaded:', error.message ) );
      return;
    }
    const mesh = part && viewer.parts.get( part )?.mesh;
    const geometry = mesh?.geometry;
    if ( ! geometry?.getAttribute( 'position' )?.count ) return;
    const want = new Set( ids );
    const shown = this.byPart.get( part ).filter( ( record ) => want.has( record.id ) );
    const cuts = new Map(), scraps = new Map();
    let total = 0;
    for ( const record of shown ) {
      const cut = this._cut( record, level, geometry );
      if ( ! cut || ! ( cut.tris.length || cut.ribbon?.count || cut.tube ) ) continue;
      cuts.set( record.id, cut );
      total += cut.ribbon ? cut.ribbon.count : cut.corners.length;
    }
    if ( ! cuts.size ) return;
    // the washes that others lie on give way to them (what is left is kept for the next time)
    const washes = shown.filter( ( record ) => record.zone && cuts.get( record.id )?.tris.length );
    washes.forEach( ( { id }, i ) => {
      const cut = cuts.get( id ), over = washes.slice( i + 1 ).map( ( record ) => record.id ), by = over.join();
      if ( cut.scraps?.by !== by ) cut.scraps = { by, ...scrapsOf( cut, over.map( ( other ) => cuts.get( other ) ), restOf( geometry ) ) };
      if ( ! cut.scraps.under.includes( 1 ) ) return;
      scraps.set( id, cut.scraps );
      total += cut.scraps.length;
    } );
    // (person 2026-12-19: "all landmarks should move with the animation") each overlay point keeps the bone's point it
    // sits on (a ribbon point: the nearest one) and its offset from it, so a bent muscle carries its landmarks along
    const buffers = new Paint( total, geometry ), colour = new THREE.Color(), index = new Map(), starts = new Map();
    for ( const record of shown ) {
      const cut = cuts.get( record.id ), left = scraps.get( record.id ), n = index.size, kind = ( record.extra ? 1 : 0 ) + ( record.zone ? 2 : 0 );
      if ( ! cut ) continue;
      colour.set( this.display.colours?.get( record.id ) || record.colour );
      index.set( record.id, n );
      starts.set( record.id, buffers.at );
      buffers.lay( cut, colour, n, kind + ( record.soft ? 4 : 0 ), { bare: record.line, under: left?.under } );
      if ( left ) buffers.layScraps( cut, left, colour, n, kind );
    }
    const overlay = buffers.geometry();
    const paint = new THREE.Mesh( overlay, [ this.material ] );   // groups, so the selected region can be drawn last (see _order)
    paint.renderOrder = 6;
    paint.raycast = noRaycast;
    paint.userData = { landmarkRegions: part, level };
    // the overlay follows the part's own points when they move (a muscle's motion bends its mesh in place, and the spread
    // moves a sheet of cartilage with its bones: one picked there glides home)
    const follow = followPaint( paint, mesh, buffers.src );
    paint.onBeforeRender = ( renderer ) => { this.material.uniforms.uPx.value = renderer.getPixelRatio(); follow(); };
    if ( geometry.userData.bent ) follow();   // (laid on the resting shape: a sheet picked where it stood apart with its bones)
    mesh.add( paint );
    // the typical areas of this bone, each its own small mesh over the regions
    const soft = [];
    for ( const record of shown ) {
      if ( ! record.soft || ! cuts.has( record.id ) ) continue;
      const geometry = this._softGeometry( record, level );
      const material = softMaterial( this.display.colours?.get( record.id ) || record.colour, geometry.userData.a );
      const patch = new THREE.Mesh( geometry, material );
      patch.renderOrder = SOFT_RENDER_ORDER;
      patch.raycast = noRaycast;
      patch.userData = { typicalArea: record.id, level };
      patch.onBeforeRender = ( renderer ) => { material.uniforms.uPx.value = renderer.getPixelRatio(); };
      mesh.add( patch );
      soft.push( { id: record.id, mesh: patch, material } );
    }
    // the canals inside the bone: a tube on their true course, drawn twice: plain where nothing covers it, and
    // see-through (paler) where the bone in front hides it, so its place inside the bone shows from any side
    for ( const record of shown ) {
      const tube = cuts.get( record.id )?.tube;
      if ( ! tube ) continue;
      const tint = new THREE.Color( this.display.colours?.get( record.id ) || record.colour );
      for ( const flat of tube.tube ) {   // one course per side
      const pts = [];
      for ( let i = 0; i + 2 < flat.length; i += 3 ) pts.push( new THREE.Vector3( flat[ i ], flat[ i + 1 ], flat[ i + 2 ] ) );
      if ( pts.length < 2 ) continue;
      const geometry = new THREE.TubeGeometry( new THREE.CatmullRomCurve3( pts ), pts.length * 4, ( tube.r || 1 ) / 1000, 10, false );
      for ( const [ hidden, opacity ] of [ [ false, 1 ], [ true, 0.45 ] ] ) {
        const material = new THREE.MeshBasicMaterial( { color: tint, transparent: hidden, opacity, toneMapped: false,
          depthTest: ! hidden, depthWrite: false, depthFunc: THREE.LessEqualDepth } );
        this._keepProgram( material, { normal: 3, uv: 2 } );
        const pipe = new THREE.Mesh( geometry, material );
        pipe.renderOrder = hidden ? SOFT_RENDER_ORDER + 1 : 6;
        pipe.raycast = noRaycast;
        pipe.userData = { innerCanal: record.id, level, seeThrough: hidden };
        mesh.add( pipe );
        soft.push( { id: record.id, mesh: pipe, material, tube: true } );
      }
      }
    }
    this.overlay = { mesh: paint, part, level, shown: shown.filter( ( record ) => cuts.has( record.id ) ), index, starts, cuts, scraps, soft };
    this.builds ++;
    this._showOverlay();
    this._buildLabels();
    this._syncSelected();
  }

  _syncSelected() {
    const o = this.overlay;
    this.material.uniforms.uSel.value = o && o.index.has( this.display.selected ) ? o.index.get( this.display.selected ) : - 1;
    for ( const soft of o?.soft || [] ) if ( ! soft.tube ) soft.material.uniforms.uState.value = ! o.index.has( this.display.selected ) ? 0 : soft.id === this.display.selected ? 1 : 2;
    for ( const label of this.labels ) {
      label.node.classList.toggle( 'sel', label.record.id === this.display.selected );
      // a name with a note (shown only while selected) has another size then
      if ( label.note ) { label.w = label.text.offsetWidth; label.h = label.text.offsetHeight; }
    }
    if ( o ) this._order( o );
  }

  // A typical area's patch on one level: the centre and RINGS rings of SEGS points of
  // typical_area_patches.json, lifted SOFT_LIFT along its normal; r runs 0 (centre) to 1 (the
  // outline), tp is the point in the area's own plane in mm (along, across)
  _softGeometry( record, level ) {
    const key = record.id + '|' + level;
    if ( this.softGeometry.has( key ) ) return this.softGeometry.get( key );
    const patch = this.patches[ record.id ];
    const v = patch[ level ].v, count = v.length / 3;
    const segs = this.patchSegs, rings = ( count - 1 ) / segs;
    const n = new THREE.Vector3().fromArray( patch.n ).normalize();
    const along = new THREE.Vector3().fromArray( patch.along ).normalize();
    const across = new THREE.Vector3().crossVectors( n, along ).normalize();
    const P = new Float32Array( count * 3 ), T = new Float32Array( count * 2 ), Rr = new Float32Array( count );
    const centre = new THREE.Vector3( v[ 0 ], v[ 1 ], v[ 2 ] ), at = new THREE.Vector3(), d = new THREE.Vector3();
    for ( let i = 0; i < count; i++ ) {
      at.set( v[ i * 3 ], v[ i * 3 + 1 ], v[ i * 3 + 2 ] );
      d.copy( at ).sub( centre );
      T[ i * 2 ] = d.dot( along ) * 1000; T[ i * 2 + 1 ] = d.dot( across ) * 1000;
      at.addScaledVector( n, SOFT_LIFT );
      P[ i * 3 ] = at.x; P[ i * 3 + 1 ] = at.y; P[ i * 3 + 2 ] = at.z;
      Rr[ i ] = i ? Math.floor( ( i - 1 ) / segs + 1 ) / rings : 0;
    }
    const index = [];
    for ( let s = 0; s < segs; s++ ) index.push( 0, 1 + s, 1 + ( s + 1 ) % segs );
    for ( let k = 0; k < rings - 1; k++ ) {
      for ( let s = 0; s < segs; s++ ) {
        const a = 1 + k * segs + s, b = 1 + k * segs + ( s + 1 ) % segs, c = a + segs, e = b + segs;
        index.push( a, c, e, a, e, b );
      }
    }
    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute( 'position', new THREE.BufferAttribute( P, 3 ) );
    geometry.setAttribute( 'tp', new THREE.BufferAttribute( T, 2 ) );
    geometry.setAttribute( 'r', new THREE.BufferAttribute( Rr, 1 ) );
    geometry.setIndex( index );
    geometry.userData = { a: patch.a, centre, n, along, across };
    this.softGeometry.set( key, geometry );
    return geometry;
  }

  // the ids drawn soft now (the self-test reads it)
  softShown() { return ( this.overlay?.soft || [] ).filter( ( soft ) => ! soft.tube ).map( ( soft ) => soft.id ); }

  // A program goes with the last thing drawn with it, and the next bone would have it made again: a copy of the
  // material, drawn once out of sight and kept, holds it (js/ahead.js)
  _keepProgram( material, points, later = false ) {
    const kind = material.type + material.name + material.transparent, kept = this._kept ||= new Set();
    if ( kept.has( kind ) ) return;
    kept.add( kind );
    this.viewer.ahead?.add( material.clone(), points, later );
  }

  // The regions of a bone are one mesh drawn in order, the later over the earlier. The selected landmark's triangles go last (the
  // same buffers cut into groups, drawn in the order of the list: no new geometry), so its region and its outline lie over every
  // region that overlaps it; with none selected the order is the normal one (by z).
  _order( o ) {
    const geometry = o.mesh.geometry, total = geometry.getAttribute( 'position' ).count;
    const id = o.index.has( this.display.selected ) ? this.display.selected : null;
    geometry.clearGroups();
    if ( id !== null ) {
      const own = o.cuts.get( id );
      const from = o.starts.get( id ), length = own.ribbon ? own.ribbon.count : own.corners.length;
      if ( from > 0 ) geometry.addGroup( 0, from, 0 );
      if ( from + length < total ) geometry.addGroup( from + length, total - from - length, 0 );
      geometry.addGroup( from, length, 0 );
    } else geometry.addGroup( 0, total, 0 );
    o.last = id;   // the landmark drawn last (null: none selected)
  }

  // ---- names
  _buildLabels() {
    this.layer.replaceChildren();
    this.labels = [];
    this.sizes.disconnect();
    const o = this.overlay;
    if ( ! o ) return;
    for ( const record of o.shown ) {
      const node = document.createElement( 'div' );
      node.className = 'lm-label' + ( record.extra ? ' extra' : '' );
      node.dataset.landmarkId = record.id;
      node.style.setProperty( '--lm', record.colour );
      const dot = document.createElement( 'i' );
      const text = document.createElement( 'span' );
      text.textContent = this.nameOf( record.id );
      // a typical area's note, under its name while it is selected (the page language only)
      const note = this.noteOf( record.id );
      // (drawn by css as a second line, so the name's own text stays the name)
      if ( note ) text.dataset.note = note;
      node.append( dot, text );
      this.layer.append( node );
      this.labels.push( { record, node, text, note: !! note, w: 0, h: 0, shown: false, side: 0, box: null, covered: false, spot: null, fresh: false } );
    }
    for ( const label of this.labels ) { label.w = label.text.offsetWidth; label.h = label.text.offsetHeight; this.sizes.observe( label.text ); }
    this._syncSelected();
  }

  // A name has another size once the font has come (its place was chosen for the size before, and a long one ran
  // under the card): measured and placed again.
  _resized() {
    let changed = false;
    for ( const label of this.labels ) {
      const w = label.text.offsetWidth, h = label.text.offsetHeight;
      if ( ! w || ( w === label.w && h === label.h ) ) continue;
      label.w = w; label.h = h; changed = true;
    }
    if ( changed ) this._labelsSoon();
  }

  _labelsSoon() { this._placeLabels( true ); }

  // Place the names: at each region's visible centre, none for a region that faces away or is
  // covered, the selected one first, then core by size, then the extra ones; a name that would
  // overlap one already placed is left out.
  _placeLabels( checkCover ) {
    const o = this.overlay;
    if ( ! o || ! this.labels.length ) return;
    const viewer = this.viewer, camera = viewer.camera, mesh = o.mesh.parent;
    if ( ! mesh || ! mesh.visible || this.quiet ) { for ( const label of this.labels ) this._hide( label ); return; }
    mesh.updateWorldMatrix( true, false );
    const W = viewer.width, H = viewer.height, ins = viewer.insets;
    // (coverLeft: the parts list open over the model on an upright screen; coverTop: the layers' chips in two rows;
    // main.js updateInsets)
    const free = { l: Math.max( ins.left, viewer.coverLeft || 0 ) + 4, r: W - ins.right - 4, t: Math.max( ins.top, viewer.coverTop || 0 ) + 4, b: H - ins.bottom - 4 };
    const eye = camera.getWorldPosition( new THREE.Vector3() );
    const normalMatrix = new THREE.Matrix3().getNormalMatrix( mesh.matrixWorld );
    const now = performance.now();
    const cover = checkCover || now - this._occAt > OCCLUSION_EVERY;
    if ( cover ) this._occAt = now;
    const front = camera.getWorldDirection( new THREE.Vector3() );
    const pxPerMetre = ( distance ) => camera.isPerspectiveCamera
      ? H / ( 2 * Math.tan( THREE.MathUtils.degToRad( camera.fov ) / 2 ) * distance ) : H * camera.zoom / ( camera.top - camera.bottom );
    const centre = mesh.geometry.boundingSphere
      ? mesh.geometry.boundingSphere.center.clone().applyMatrix4( mesh.matrixWorld ).project( camera ) : new THREE.Vector3();
    const cx = ( centre.x + 1 ) * W / 2;

    const selected = this.display.selected;
    const order = this.labels.slice().sort( ( a, b ) =>
      Number( b.record.id === selected ) - Number( a.record.id === selected )
      || Number( a.record.extra ) - Number( b.record.extra ) || Number( a.record.under ) - Number( b.record.under ) || b.record.size - a.record.size );
    const taken = [];
    // the round arrows of "Spread apart" (rails.js): a name goes to a side clear of them when one is free
    const arrows = viewer.labelAvoid ? viewer.labelAvoid() : [];
    const world = new THREE.Vector3(), facing = new THREE.Vector3(), clip = new THREE.Vector3(), dir = new THREE.Vector3();
    // the parts that can lie between the eye and any of these places
    let beside = null;
    const infront = () => beside ||= between( viewer.pickables(), eye, order.flatMap( ( label ) => label.record.spots.map( ( s ) => followLocal( mesh, s.at, this._follow, new THREE.Vector3() ).applyMatrix4( mesh.matrixWorld ) ) ) );
    for ( const label of order ) {
      const record = label.record;
      // the spot that looks at the viewer most (the one in use is kept unless another is clearly better)
      // the selected landmark's name always shows: any spot will do, and nothing in front hides it
      const isSel = record.id === selected;
      // while a landmark is selected, only its own name shows on the model (the others' names go)
      if ( selected && ! isSel ) { this._hide( label ); continue; }
      let spot = null, best = isSel ? - Infinity : 0.12;
      for ( const s of record.spots ) {
        followLocal( mesh, s.at, this._follow ||= new Map(), world ).applyMatrix4( mesh.matrixWorld );
        dir.copy( eye ).sub( world );
        const f = facing.copy( s.normal ).applyMatrix3( normalMatrix ).normalize().dot( dir ) / dir.length() + ( s === label.spot ? 0.25 : 0 );
        if ( f > best ) { best = f; spot = s; }
      }
      if ( ! spot ) { this._hide( label ); continue; }
      if ( spot !== label.spot ) { label.spot = spot; label.covered = false; label.fresh = true; }
      followLocal( mesh, spot.at, this._follow ||= new Map(), world ).applyMatrix4( mesh.matrixWorld );
      dir.copy( eye ).sub( world );
      const distance = dir.length();
      clip.copy( world ).project( camera );
      if ( Math.abs( clip.z ) > 1 ) { this._hide( label ); continue; }
      const x = ( clip.x + 1 ) * W / 2, y = ( 1 - clip.y ) * H / 2;
      if ( x < free.l || x > free.r || y < free.t || y > free.b ) { this._hide( label ); continue; }
      const size = Math.sqrt( record.size ) * 0.001 * pxPerMetre( distance );
      if ( record.id !== selected && size < ( record.extra ? LABEL_MIN_EXTRA : LABEL_MIN_CORE ) ) { this._hide( label ); continue; }
      if ( cover || label.fresh ) {
        label.fresh = false;
        dir.multiplyScalar( - 1 / distance );
        this.ray.set( eye, dir );
        this.ray.near = camera.near / Math.max( 1e-6, dir.dot( front ) );
        this.ray.far = distance - OCCLUSION_MARGIN;
        label.covered = meets( this.ray, infront() ) >= 0;
      }
      if ( label.covered && ! isSel ) { this._hide( label ); continue; }
      // beside the mark: the side away from the middle of the bone first, the last side kept if it still fits
      const w = label.w, h = label.h, gap = LABEL_GAP;
      const out = x >= cx ? 1 : - 1;
      const sides = [ [ out, 0 ], [ - out, 0 ], [ 0, - 1 ], [ 0, 1 ] ];
      if ( label.side ) sides.unshift( sides.splice( label.side - 1, 1 )[ 0 ] );
      let placed = null;
      const fits = ( box ) => ! ( box.l < free.l || box.r > free.r || box.t < free.t || box.b > free.b )
        && ! taken.some( ( k ) => box.l < k.r + 2 && box.r > k.l - 2 && box.t < k.b + 2 && box.b > k.t - 2 );
      const onArrow = ( box ) => arrows.some( ( k ) => box.l < k.r + 2 && box.r > k.l - 2 && box.t < k.b + 2 && box.b > k.t - 2 );
      for ( const [ sx, sy ] of sides ) {
        const left = sx > 0 ? x + gap : sx < 0 ? x - gap - w : x - w / 2;
        const top = sy > 0 ? y + gap : sy < 0 ? y - gap - h : y - h / 2;
        const box = { l: left, t: top, r: left + w, b: top + h };
        if ( ! fits( box ) || onArrow( box ) ) continue;
        placed = { box, sx, sy };
        break;
      }
      // every side is under an arrow of "Spread apart": the selected name stands right beside that
      // arrow (it always shows); another name is left out until the view or the arrow moves
      if ( ! placed && isSel && arrows.length ) {
        for ( const k of arrows ) {
          for ( const [ left, top ] of [ [ k.l - 4 - w, y - h / 2 ], [ k.r + 4, y - h / 2 ], [ x - w / 2, k.t - 4 - h ], [ x - w / 2, k.b + 4 ] ] ) {
            const box = { l: left, t: top, r: left + w, b: top + h };
            if ( ! fits( box ) || onArrow( box ) ) continue;
            placed = { box, sx: 0, sy: 0 };
            break;
          }
          if ( placed ) break;
        }
      }
      const markBox = { l: x - 4, t: y - 4, r: x + 4, b: y + 4 };
      if ( ! placed || taken.some( ( k ) => markBox.l < k.r && markBox.r > k.l && markBox.t < k.b && markBox.b > k.t ) ) { this._hide( label ); continue; }
      label.side = 1 + [ [ out, 0 ], [ - out, 0 ], [ 0, - 1 ], [ 0, 1 ] ].findIndex( ( [ a, b ] ) => a === placed.sx && b === placed.sy );
      taken.push( placed.box, markBox );
      label.box = placed.box;
      label.at = { x, y };
      const style = label.node.style;
      const tx = Math.round( placed.box.l ), ty = Math.round( placed.box.t );
      const move = `translate(${ tx }px,${ ty }px)`;
      if ( label.move !== move ) { style.transform = move; label.move = move; }
      const mx = Math.round( x - tx ) + 'px', my = Math.round( y - ty ) + 'px';
      if ( label.mx !== mx || label.my !== my ) { style.setProperty( '--mx', mx ); style.setProperty( '--my', my ); label.mx = mx; label.my = my; }
      if ( ! label.shown ) { label.node.classList.add( 'on' ); label.shown = true; }
    }
  }

  _hide( label ) {
    if ( label.shown ) { label.node.classList.remove( 'on' ); label.shown = false; }
    label.box = null;
  }

  // the name under a client point (names sit in the canvas's own box)
  labelAt( x, y ) {
    const rect = this.viewer.canvas.getBoundingClientRect();
    const px = x - rect.left, py = y - rect.top;
    for ( const label of this.labels ) {
      const b = label.box;
      if ( label.shown && b && px >= b.l - 3 && px <= b.r + 3 && py >= b.t - 3 && py <= b.b + 3 ) return label.record.id;
    }
    return null;
  }

  // the region under a client point of the bone that is painted: the one drawn last there
  regionAt( x, y ) {
    const o = this.overlay;
    const mesh = o?.mesh.parent;
    if ( ! mesh?.visible || this.quiet ) return null;
    const viewer = this.viewer;
    const rect = viewer.canvas.getBoundingClientRect();
    const ndc = new THREE.Vector2( ( x - rect.left ) / rect.width * 2 - 1, - ( y - rect.top ) / rect.height * 2 + 1 );
    this.ray.near = 0; this.ray.far = Infinity;
    this.ray.setFromCamera( ndc, viewer.camera );
    const hit = this.ray.intersectObjects( viewer.pickables(), false )[ 0 ];
    if ( ! hit || hit.object !== mesh || ! Number.isInteger( hit.faceIndex ) ) return null;
    return this.regionOnFace( hit.faceIndex, mesh.worldToLocal( hit.point.clone() ) );
  }

  regionOnFace( face, local ) {
    const o = this.overlay;
    if ( ! o ) return null;
    for ( let i = o.shown.length - 1; i >= 0; i-- ) {
      const g = paintValue( o.cuts.get( o.shown[ i ].id ), o.mesh.parent.geometry, face, local );
      if ( g === null || g >= 0 ) continue;
      // a typical area takes a tap only inside the area that is drawn (its stored region can be larger)
      if ( o.shown[ i ].soft && ! this._inSoft( o.shown[ i ], o.level, local ) ) continue;
      return o.shown[ i ].id;
    }
    return null;
  }

  _inSoft( record, level, local ) {
    const { a, centre, along, across } = this._softGeometry( record, level ).userData;
    const d = local.clone().sub( centre );
    return ( d.dot( along ) / a[ 0 ] ) ** 2 + ( d.dot( across ) / a[ 1 ] ) ** 2 <= SOFT_TAP * SOFT_TAP;
  }

  // a point of the region's visible centre, in the world (it moves with the bone)
  worldAnchor( id ) {
    const record = this.byId.get( id );
    const mesh = record && this.viewer.parts.get( record.part ).mesh;
    if ( ! mesh ) return null;
    mesh.updateWorldMatrix( true, false );
    return followLocal( mesh, record.anchor, this._follow ||= new Map(), new THREE.Vector3() ).applyMatrix4( mesh.matrixWorld );
  }
}
