// Anime cel shading on attributes baked into the model files (see models/manifest.json,
// "vertex_data"): nothing is smoothed or computed per vertex at load time.
//   snormal (vec3): shape normal, the surface normal averaged over 10 mm across all bones
//   aux.x: fine shadow, whole skull (short-reach AO; 1 open, 0 hidden)
//   aux.y: cavity shadow (long reach): low inside the orbits, the nose and the braincase
//   aux.z: distance to the nearest other bone / 6 mm (0 = touching): suture lines
//   aux.w: fine shadow of the part alone (used when one part is shown on its own)
// Three styles, chosen once at start (defines, so no branch at run time):
//   a "Light and shadow": two flat tones split by a key light fixed to the camera
//   b "Ambient": base tone, shade tone in real creases; no light at all
//   c "Hybrid" (the page's look): b plus one flat, light mid-tone on the side away from a
//     key light fixed to the camera, only on large open surfaces
// Every tone edge is a hard step, anti-aliased over about one pixel (cel look, no airbrush).
// In every style: the walls of hollows (orbits, nose, fossae, the inside of the braincase) are
// shaded by the key light like everything else, one step lower (the mid-tone where lit, the
// shade where not), and only their walls away from the light in real cavities, back faces and
// the inner face of the closed vault take a deep tone, a light step below the shade (the baked
// shadows decide where a hollow is, never how dark it is); thin dark suture lines (about 1.5
// CSS px, never wider than about 0.5 mm on the model), also inside hollows; ink outlines drawn
// from what is on screen (edge-ink.js; the inverted hull below is what they replace, and is still
// drawn when they cannot be) (with the inner lines of inner-lines.js; the selected part's is a wider soft-blue one) and
// a see-through blue x-ray layer for a selected part where other parts hide it.
import * as THREE from 'three';
import { SKULL } from './sections.js';

export const STYLES = {
  a: { name: 'Light and shadow', define: 1 },
  b: { name: 'Ambient', define: 2 },
  c: { name: 'Hybrid', define: 3 },
};
export const DEFAULT_STYLE = 'c';

// a point near the middle of the braincase, model space (metres): surfaces facing it are
// endocranial (used while the mouth is open, see uCavFine)
const BRAIN = new THREE.Vector3( 0, 1.625, - 0.025 );

const CEL_VERT = /* glsl */`
attribute vec3 snormal;
attribute vec4 aux;
attribute vec4 color;      // COLOR_0: its alpha marks tendon on muscles (1 = belly, 0 = tendon; 1 everywhere else)
varying float vTendon;     // 1 on tendon and aponeurosis (tools/tendons)
uniform float uNormalMix;  // 0 = light from the shape normal, 1 = from the ordinary normal
uniform vec3 uBrain;       // middle of the braincase, model space
uniform vec3 uMidC;        // midline suture course: x = c0 + c1 z + c2 z^2 (0 = the plane x = 0)
varying vec3 vN;           // lighting normal, view space
varying vec3 vG;           // ordinary normal, view space (glint)
varying vec3 vViewPos;
varying vec4 vAux;
varying float vMid;        // signed distance to the midline suture / 6 mm (paired bones that meet
                           // there); signed, so a triangle across it interpolates exactly
varying float vInward;     // > 0 where the surface faces the middle of the braincase
varying vec3 vSn;          // shape normal, model space (front of the face, see uFace)
varying float vSide;       // 1 on the side of the vault above the zygomatic arch, facing out (see uSide)
varying vec3 vMPos;        // model-space position (the mottle of a tissue: marrow)
uniform float uSide;       // 1 on the bones of the temporal fossa (see vSide)
uniform float uSideF;      // 1 on the frontal: a looser gate for its temporal surface (see vSide)
void main() {
  vN = normalMatrix * normalize( mix( snormal, normal, uNormalMix ) );
  vG = normalMatrix * normal;
  vec4 mv = modelViewMatrix * vec4( position, 1.0 );
  vViewPos = mv.xyz;
  vAux = aux;
  vTendon = 1.0 - color.a;
  vMid = ( position.x - ( uMidC.x + ( uMidC.y + uMidC.z * position.z ) * position.z ) ) / 0.006;
  vInward = dot( normal, normalize( uBrain - position ) );
  vSn = snormal;
  vMPos = position;
  // the side of the vault (temporal fossa, pterion): facing out sideways, more than 4 cm off
  // the midline (the medial orbital walls face sideways too) and above the upper edge of the
  // zygomatic arch; the infratemporal fossa below it and the inside of the orbits stay hollows
  vSide = uSide * smoothstep( 0.5, 0.75, snormal.x * sign( position.x ) ) * smoothstep( 1.568, 1.578, position.y )
    * smoothstep( 0.034, 0.042, abs( position.x ) );
  // the frontal's temporal surface just behind the lateral orbital margin faces down and back,
  // into the temporal fossa (at Low and Medium a band of cavity tone along the sphenofrontal
  // suture read as a slit into the orbit): on the frontal the shape normal only needs to face
  // out a little, or backwards without facing in; the orbit roof (facing down and forwards), the
  // lateral orbital wall (facing in) and the endocranial face stay hollows
  float sx = snormal.x * sign( position.x );
  vSide = max( vSide, uSideF * max( smoothstep( 0.3, 0.55, sx ), smoothstep( 0.25, 0.5, - snormal.z ) * smoothstep( - 0.3, - 0.1, sx ) )
    * smoothstep( 1.568, 1.578, position.y ) * smoothstep( 0.034, 0.042, abs( position.x ) ) * ( 1.0 - smoothstep( 0.55, 0.8, vInward ) ) );
  gl_Position = projectionMatrix * mv;
}`;

const CEL_FRAG = /* glsl */`
uniform vec3 uBase;
uniform vec3 uTendonCol;   // pale tendon tone, its shade, and how far a tendon goes towards them
uniform vec3 uTendonShade;
uniform float uTendonK;
uniform vec2 uSmoothAB;    // smooth shading: the light in full shade, and what the light adds
uniform float uSmoothN;    // smooth shading: share of the ordinary normal (the rest is the shape normal)
uniform float uSutN;       // smooth shading: 1 = the shape normal alone beside a suture (the bones of the vault)
uniform float uSmoothWarm; // smooth shading: 1 = shade towards the part's own shade tone (all but muscles)
uniform float uHollowSoft; // smooth shading: half width of the soft edge of the hollow tone (in the hollow measure)
uniform float uSmooth;     // 1 = smooth light and shade (every layer), 0 = the flat cel tones (cut views)
uniform float uBackLit;    // smooth shading: 1 = the inner face of a surface is lit like its outer face (soft tissue)
uniform vec3 uMid;         // style c: flat mid-tone on the side away from the light
uniform vec3 uShade;
uniform vec3 uCavity;
uniform vec3 uLine;        // suture line tone
uniform float uFx;         // glint strength factor (1; parts are no longer faded)
uniform vec3 uLightDir;    // view space, unit length, fixed to the camera
uniform float uT1;         // style a: light value (N.L) above which the base tone shows
uniform float uAoBias;     // style a: how far the fine shadow pushes the light value down
uniform float uAoT;        // fine shadow below which the shade tone shows (semi-enclosed surfaces)
uniform float uAoTOpen;    // the same on open outer surfaces (only real pits and deep creases)
uniform float uAoTTooth;   // the same on teeth (only the gaps between them)
uniform float uAoSoft;     // width of that edge (0 = crisp, anti-aliased)
uniform float uIsoAoT;     // the same when one part is shown on its own (its own grooves and pits)
uniform float uSoft;       // style c: strength of the mid-tone (1 = the flat mid-tone)
uniform float uSoftT;      // style c: N.L below which the mid-tone shows
uniform float uSoftW;      // style c: width of its edge (0 = crisp, anti-aliased)
uniform float uIsoSoft;    // style c: mid-tone strength when one part is shown on its own
uniform float uSoftY;      // style c: cavity shadow below which there is no mid-tone (near hollows)
uniform float uCavT;       // cavity shadow below which the cavity tone shows
uniform float uHollowT;    // cavity shadow below which the base tone gives way to the shade tone
uniform float uHoleT;      // own fine shadow below which a hole shows the cavity tone (alone, mouth open)
uniform float uAoTHollow;  // fine shadow below which the crease shade shows inside hollows
uniform float uHollowLit;  // inside hollows: N.L above which a wall is lit
uniform float uHollowMid;  // inside hollows: 1 = the lit walls take the mid-tone
uniform float uDeepK;      // the deep tone: this share of the way from the shade to the cavity tone
uniform float uCavShow;    // 1 = hollows take the deep tone, 0 = no dark spots: the cel bands alone
uniform float uAoShow;     // 1 = the baked crease shadow shades pits and creases, 0 = off (no brown spots)
uniform float uVaultOpen;  // 1 = a bone of the vault is not shown: the braincase is open (see frameLook)
uniform float uSutPx;      // suture line width, CSS px (both sides of the suture together)
uniform float uSutMinMm;   // suture line at least this wide on the model when zoomed in
uniform float uSutMaxMm;   // and never wider than this (both sides)
uniform float uSutOffMm;   // gap still counted as contact (bones seldom touch exactly)
uniform float uSutK;       // suture line strength (alpha)
uniform float uSutRise;    // z must rise at least this fast (x 1/6 per mm) for a line
uniform float uPx;         // device pixels per CSS pixel in use
uniform float uIso;        // 1 = one part shown on its own: own fine shadow, no cavity, no sutures
uniform float uApart;      // "Spread apart" (0 to 1, follows its animation): own fine shadow, no sutures
uniform float uGlint;      // 1 on teeth
uniform float uGlintK;     // glint strength
uniform float uGlintT;     // glint threshold (closer to 1 = smaller)
uniform float uCavK;       // 1 = cavity tone allowed (bones), 0 = never (teeth)
uniform float uSoftK;      // 1 = this part may take the mid-tone (0: teeth and small bones)
uniform float uMidline;    // 1 = paired bone meeting its partner at the midline: line from |x|
uniform float uMidBand;    // 1 on the parietals: no crease shade in the band of the serrated midline suture
uniform float uSutOffK;    // per part: multiplies the contact gap (overlapping squamous border)
uniform float uVault;      // 1 on the vault bones: their inner (endocranial) face is a cavity
                           // even where light leaking through a suture gap lifted its baked shadow
uniform float uOpenOut;    // 1 on the parietals and the occipital: their outer face is never a hollow
                           // (at Low, overlapping coarse triangles at a suture bake dark spots there)
uniform float uFace;       // 1 on the frontal, the nasal bones and the maxillae (see uFaceT); near the midline
uniform float uFaceT;      // shape normal z (forward) above which their surface is never a hollow
uniform float uCavFine;    // 1 = the mouth is open (mandible hidden) and this part's baked
                           // shadows counted on the mandible: own fine shadow, cavity tone only
                           // on endocranial surfaces and in the part's own holes
varying vec3 vN;
varying vec3 vG;
varying vec3 vViewPos;
varying vec4 vAux;
varying float vTendon;
varying float vMid;
varying float vInward;
varying vec3 vSn;
varying float vSide;
varying vec3 vMPos;
uniform float uMottle;      // 0 = flat; else how far the mottle goes towards uMottleTint (soft tissue such as marrow)
uniform float uMottleScale; // blotches per metre
uniform vec3 uMottleTint;   // the blotch tone as a factor of the part's own tone

float hash3( vec3 p ) { p = fract( p * 0.3183099 + 0.1 ); p *= 17.0; return fract( p.x * p.y * p.z * ( p.x + p.y + p.z ) ); }
float vnoise( vec3 x ) {
  vec3 i = floor( x ), f = fract( x ); f = f * f * ( 3.0 - 2.0 * f );
  return mix( mix( mix( hash3( i ), hash3( i + vec3( 1, 0, 0 ) ), f.x ), mix( hash3( i + vec3( 0, 1, 0 ) ), hash3( i + vec3( 1, 1, 0 ) ), f.x ), f.y ),
              mix( mix( hash3( i + vec3( 0, 0, 1 ) ), hash3( i + vec3( 1, 0, 1 ) ), f.x ), mix( hash3( i + vec3( 0, 1, 1 ) ), hash3( i + vec3( 1, 1, 1 ) ), f.x ), f.y ), f.z );
}

// crisp step, anti-aliased over about one pixel
float aaStep( float edge, float x ) {
  float w = max( fwidth( x ), 1e-5 ) * 0.75;
  return smoothstep( edge - w, edge + w, x );
}
float edgeStep( float edge, float soft, float x ) {
  return soft > 1e-4 ? smoothstep( edge - soft, edge + soft, x ) : aaStep( edge, x );
}

void main() {
  // Everything is computed for every fragment and the back-face tone is chosen at the end, so
  // every derivative (fwidth, dFdx, dFdy) is taken in uniform control flow (no stray pixels
  // where a 2 x 2 pixel quad straddles a silhouette or a thin opening).
  float own = max( uIso, uCavFine );
  // distance to the nearest other bone / 6 mm (on the midline pairs: or to the midline suture)
  float mid = abs( vMid );
  float z = min( vAux.z, mix( 1.0, mid, uMidline ) );
  // z change per device pixel; on the midline the slope of the signed distance (that of its
  // absolute value is 0 in a pixel quad across the middle of the line, which would gap it)
  float zgBaked = length( vec2( dFdx( vAux.z ), dFdy( vAux.z ) ) );
  float zgMid = length( vec2( dFdx( vMid ), dFdy( vMid ) ) );
  float zg = max( uMidline > 0.5 && mid < vAux.z ? zgMid : zgBaked, 1e-6 );
  float mmPx = max( length( dFdx( vViewPos ) ), length( dFdy( vViewPos ) ) ) * 1000.0; // mm per device pixel
  // fine shadow: the part's own when it is shown alone or the mouth is open; next to a suture
  // the narrow crack between two bones is not a shadow worth a shape (the suture line marks it)
  float fineOwn = vAux.w;
  float fine = mix( vAux.x, fineOwn, max( own, uApart ) );
  // (the parietals: none within 4.5 mm of the sagittal suture, whose serrations interlock
  // in a band that wide and baked a crack shadow along every tooth)
  float ease = smoothstep( 0.08, 0.6, z ) * mix( 1.0, smoothstep( 0.45, 0.75, mid ), uMidBand );
  fine = mix( 1.0, fine, max( ease, uIso ) );
  // openness: with the mouth open, outward-facing surfaces of the parts around it are open
  float y = vAux.y;
  y = max( y, uOpenOut * ( 1.0 - smoothstep( - 0.6, - 0.3, vInward ) ) );
  // the middle of the face (frontal, nasal bones, maxillae within 3 mm of the midline): a
  // surface whose shape normal faces forward is an outer surface; the narrow midline cracks
  // there (between the maxillae below the nose, at the nasion) baked a low cavity value but
  // are not hollows (further out the orbit roofs face forward too, so the gate stops there)
  y = max( y, uFace * ( 1.0 - smoothstep( 0.35, 0.6, mid ) ) * smoothstep( uFaceT, uFaceT + 0.12, normalize( vSn ).z ) );
  // the temporal fossa is a shallow bowl, not a hollow: no cavity tone, and the shade only in
  // real creases (its noisy cavity value broke into stair-stepped blocks at Low and Medium)
  y = max( y, vSide );
  y = mix( y, max( y, 1.0 - smoothstep( 0.0, 0.3, vInward ) ), uCavFine );
  // holes in the part itself (foramina, canals) when its neighbours are not there
  float hole = ( 1.0 - aaStep( uHoleT, fineOwn ) ) * own * uCavK;
  vec3 n = normalize( vN );
  vec3 v = normalize( - vViewPos );
  float nl = dot( n, uLightDir );
  // the walls of hollows (orbits, nose, fossae, the inside of the braincase)
  float hollow = ( 1.0 - aaStep( uHollowT, y ) ) * ( 1.0 - uIso ) * uCavK;
  // crease shade: one hard step; on open outer surfaces only the deepest creases and pits
  // count, so soft dips of the baked shadow never break into small islands; inside hollows only
  // real crevices (the baked shadow is low all over there, and its blotches hid the forms): the
  // light makes the hollow's shadow instead
  float aot = mix( uAoT, uAoTOpen, smoothstep( 0.6, 0.95, y ) * ( 1.0 - uIso ) );
  aot = mix( aot, uAoTHollow, hollow );
  aot = mix( mix( aot, uIsoAoT, uIso ), uAoTTooth, uGlint );
  float lit = mix( 1.0, edgeStep( aot, uAoSoft, fine ), uAoShow );
#if STYLE == 1
  lit *= aaStep( uT1, nl - ( 1.0 - fine ) * uAoBias );
#endif
  // inside hollows a wall is lit only where it turns well towards the key light: the hollow
  // reads as hollow from its light and shade bands, one flat step each (no airbrush)
  float key = aaStep( uHollowLit, nl );
  lit *= mix( 1.0, key, hollow );
  vec3 top = uBase;
#if STYLE == 3
  // one flat mid-tone on the side away from the light; never inside hollows or on small
  // parts, so no terminator crawls over them while the model turns
  float d = 1.0 - edgeStep( uSoftT, uSoftW, nl );
  d *= mix( aaStep( uSoftY, y ), 1.0, uIso ) * uSoftK * mix( uSoft, uIsoSoft, uIso );
  top = mix( uBase, uMid, d );
#endif
  // the lit walls of a hollow take the mid-tone, a step below the open surface
  top = mix( top, uMid, hollow * uHollowMid );
  vec3 col = mix( uShade, top, lit );
#if STYLE != 2
  if ( uGlint > 0.5 ) {
    vec3 g2 = normalize( vG );
    float s = dot( g2, normalize( uLightDir + v ) );
    col = mix( col, vec3( 1.0 ), aaStep( uGlintT, s ) * uGlintK * uFx * step( 0.0, nl ) );
  }
#endif
  // deep cavities (orbits, nose, foramen magnum, inside of the braincase) take the deep tone,
  // the old dark cavity tone made lighter (uDeepK of the way from the shade to the cavity
  // tone), so they still read as dark hollows. While spread, faces that the spread uncovers
  // are no cavities: the light and shade bands alone.
  vec3 deep = mix( uShade, uCavity, uDeepK );
  float endo = uVault * smoothstep( 0.3, 0.6, vInward );
  float cavT = mix( uCavT, 0.8, endo );
  float cav = max( ( 1.0 - aaStep( cavT, y ) ) * ( 1.0 - uIso ) * uCavK * ( 1.0 - uApart ), hole );
  // the inner face of the closed vault, seen only through the foramen magnum, the orbits'
  // fissures and other openings, stays deep even where lit, so an opening reads as an opening
  // (with a vault bone hidden the braincase is open: its inside takes the light like the rest)
  col = mix( col, deep, cav * uCavShow );
  // suture lines where the neighbouring bone is close: each bone draws its own half
  // half the line on each bone, in z units (6 mm): the width from screen pixels, kept
  // between the min and max on the model; neighbouring bones seldom touch exactly (at the
  // visible border they are usually 0.2 to 0.6 mm apart), so the line reaches the contact
  // gap further out (none at the midline, where the plane or curve is exact)
  float w = clamp( zg * uSutPx * uPx * 0.5, uSutMinMm / 12.0, uSutMaxMm / 12.0 );
  float off = uSutOffMm * uSutOffK / 6.0 * ( 1.0 - uMidline * step( mid, vAux.z ) );
  float half_ = w + off;
  float sut = 1.0 - smoothstep( half_ - zg * 0.6, half_ + zg * 0.6, z );
  // at a real border z rises about 1/6 per mm; where it rises much more slowly (a
  // neighbour lying under the surface, or one coarse triangle spanning the border)
  // a line would be a broad smudge: none there
  sut *= smoothstep( uSutRise * 0.75, uSutRise, zg / max( mmPx, 1e-6 ) * 6.0 );
  // (inside cavities too: there they show how the walls' bones join)
  col = mix( col, uLine, sut * uSutK * ( 1.0 - uIso ) * ( 1.0 - uApart ) );
  // smooth light and shade (person 2026-12-21: muscles first, the flat tones hid their sculpted bellies and fibres;
  // 2026-12-22: every layer): the part's tone times a soft light from the ordinary normal, so bulges, grooves and
  // fibres read as form. Deep cavities keep their deep tone and the sutures their lines.
  // (bones: part of the way to the shape normal, which evens out the facets of large triangles; the ordinary one
  // alone where the two face away from each other: their mean has no direction there. Beside a suture of the vault
  // the shape normal alone (tools/suture_normals): the ordinary one leans into the teeth of the suture there, which
  // reach up to 6 mm from it, and up to 15 mm from the middle of the skull between the two parietals)
  float ns = max( uSmoothN, 1.0 - smoothstep( 0.0, 0.4, dot( n, normalize( vG ) ) ) );
  ns *= mix( 1.0, smoothstep( 0.1, 1.0, min( vAux.z, mix( 1.0, mid * 0.4, uMidBand ) ) ), uSutN );
  vec3 gs = normalize( mix( vN, vG, ns ) ) * ( gl_FrontFacing ? 1.0 : - 1.0 );
  float dl = dot( gs, uLightDir );
  float sh = mix( 1.0, uSmoothAB.x + uSmoothAB.y * max( dl, 0.0 ) + 0.10 * max( - dl, 0.0 ), uSmooth );
  float gl2 = pow( max( dot( gs, normalize( uLightDir + v ) ), 0.0 ), 24.0 ) * 0.10 * uSmooth;
  // (bones, teeth, ligaments, nerves: from the part's own warm shade tone to its base tone, so that the side away
  // from the light keeps the colour of the part and does not go grey)
  float lw = pow( max( dl, 0.0 ), 0.8 );
  vec3 sm = mix( uBase * sh, mix( uShade * 0.86, uBase * 1.05, lw ), uSmoothWarm ) + gl2;
  // hollows (eye sockets, nose): a clear step darker, still under the light
  // (a soft edge on bones: the flat look's hard edge of the hollow tone reads as a flat patch under smooth light)
  float hs = mix( hollow, ( 1.0 - smoothstep( uHollowT - uHollowSoft, uHollowT + uHollowSoft, y ) ) * ( 1.0 - uIso ) * uCavK, uSmoothWarm );
  sm = mix( sm, mix( uMid * ( 0.25 + 0.7 * sh ), mix( uShade * 0.62, uMid * 0.9, lw ), uSmoothWarm ), hs * uHollowMid );
  sm = mix( sm, deep * ( 0.8 + 0.2 * sh ), cav * uCavShow );
  sm = mix( sm, uLine, sut * uSutK * ( 1.0 - uIso ) * ( 1.0 - uApart ) );
  col = mix( col, sm, uSmooth );
  // a tissue's mottle (marrow: islands of fat in red marrow, a little unevenness in yellow marrow)
  if ( uMottle > 0.0 ) {
    vec3 q = vMPos * uMottleScale;
    float m = vnoise( q ) * 0.65 + vnoise( q * 2.7 + 11.0 ) * 0.35;
    col = mix( col, col * uMottleTint, smoothstep( 0.45, 0.75, m ) * uMottle );
  }
  // tendons and aponeuroses of a muscle: pale, as textbook figures draw them (person 2026-12-21); the pale tone
  // is mixed over the part's own tones, so a tinted, greyed or highlighted muscle keeps its tint on the tendon
  col = mix( col, mix( uTendonShade, uTendonCol, lit ) * sh + gl2, uTendonK * aaStep( 0.5, vTendon ) );
  // looking into a part from the inside (through an opening): deep; a lighter deep when
  // the part is shown alone, the shade on teeth
  // (with uCavShow 0 there are no dark spots: an inside seen through a hole takes the shade)
  vec3 back = mix( uShade, uCavK > 0.5 ? mix( deep, uShade, 0.45 * uIso ) : uShade, uCavShow );
  // (the inner face of a tendon or an aponeurosis is pale too)
  back = mix( back, mix( uTendonShade, uTendonCol, 0.6 ), uTendonK * aaStep( 0.5, vTendon ) );
  // (soft tissue under smooth light: the inner face takes the same light as the outer one. Its thin sheets cross here
  // and there on the lighter models, and a flat inside tone reads as a dark patch on the muscle or ligament)
  back = mix( back, col, uBackLit * uSmooth );
  col = gl_FrontFacing ? col : back;
#ifdef TENDON_ONLY
  // (tendonOnly below; here at the end, so that every derivative above is taken for whole pixel quads)
  if ( vTendon < 0.5 ) discard;
#endif
#ifdef DEBUG_CH
  // look development (debug=x|y|z|w): the channel in coloured steps of 0.1, white at 1
  // (z in mm: steps of 0.1 mm, white from 1 mm)
  float c = DEBUG_CH;
  if ( DEBUG_Z ) c = c * 6.0;
  float k = floor( clamp( c, 0.0, 0.999 ) * 10.0 );
  vec3 ramp[ 10 ];
  ramp[ 0 ] = vec3( 0.35, 0.0, 0.0 ); ramp[ 1 ] = vec3( 0.9, 0.0, 0.0 ); ramp[ 2 ] = vec3( 1.0, 0.45, 0.0 );
  ramp[ 3 ] = vec3( 1.0, 0.85, 0.0 ); ramp[ 4 ] = vec3( 0.55, 0.85, 0.0 ); ramp[ 5 ] = vec3( 0.0, 0.65, 0.2 );
  ramp[ 6 ] = vec3( 0.0, 0.6, 0.8 ); ramp[ 7 ] = vec3( 0.25, 0.3, 0.95 ); ramp[ 8 ] = vec3( 0.65, 0.4, 0.95 );
  ramp[ 9 ] = vec3( 0.92 );
  col = c >= 1.0 ? vec3( 1.0 ) : ramp[ int( k ) ];
#endif
  gl_FragColor = vec4( col, 1.0 );
  #include <colorspace_fragment>
}`;

const HULL_VERT = /* glsl */`
attribute vec3 snormal;
uniform float uWidth;     // outline width in CSS pixels
uniform float uGrow;      // added to it for a moment (the pulse of a new selection)
uniform vec2 uViewport;   // canvas size in CSS pixels
uniform float uDepthPush; // pushes the hull back a little: fewer stray interior lines
uniform float uHullSn;    // 0 = push along the ordinary normal, 1 = along the shape normal
void main() {
  vec4 clip = projectionMatrix * modelViewMatrix * vec4( position, 1.0 );
  // along the shape normal (mostly), so the outline follows the smoothed form and does not
  // stress the facets of a coarse level
  vec3 vn = normalize( normalMatrix * normalize( mix( normal, snormal, uHullSn ) ) );
  // projected normal, measured in pixels so the width is the same in every direction
  vec2 d = ( projectionMatrix * vec4( vn, 0.0 ) ).xy * uViewport;
  float len = length( d );
  if ( len > 1e-6 ) d /= len;
  clip.xy += d * ( uWidth + uGrow ) * 2.0 / uViewport * clip.w;
  clip.z += uDepthPush * clip.w;
  gl_Position = clip;
}`;

const HULL_FRAG = /* glsl */`
uniform vec3 uColor;
void main() {
  gl_FragColor = vec4( uColor, 1.0 );
  #include <colorspace_fragment>
}`;

// Drawn only where other parts hide the selected part (depth test "greater", and the stencil
// says the nearest surface there is not the selected part itself), at most once per pixel
// (the stencil is marked as it draws): one flat see-through layer, no tangle of inner walls.
const XRAY_VERT = /* glsl */`
void main() {
  gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1.0 );
}`;

const XRAY_FRAG = /* glsl */`
uniform vec3 uColor;
uniform float uAlpha;
void main() {
  gl_FragColor = vec4( uColor, uAlpha );
  #include <colorspace_fragment>
}`;

// Uniforms shared by every material (same objects, so one update reaches all).
// Defaults per style; URL options may override them (see main.js).
export const shared = {
  uLightDir: { value: new THREE.Vector3( - 0.55, 0.62, 0.56 ).normalize() },
  uNormalMix: { value: 0 },
  uBrain: { value: BRAIN.clone() },
  uT1: { value: 0.15 },
  uAoBias: { value: 0.0 },
  uAoT: { value: 0.7 },
  uAoTOpen: { value: 0.5 },
  uAoTTooth: { value: 0.6 },
  uAoSoft: { value: 0 },
  uIsoAoT: { value: 0.86 },
  uSoft: { value: 1 },
  uSoftT: { value: 0.05 },
  uSoftW: { value: 0 },
  uIsoSoft: { value: 1 },
  uSoftY: { value: 0.85 },
  uCavT: { value: 0.48 },
  uHollowT: { value: 0.72 },
  uHoleT: { value: 0.3 },
  uAoTHollow: { value: 0.45 },
  uHollowLit: { value: 0.1 },
  uHollowMid: { value: 1 },
  uDeepK: { value: 0.5 },
  uCavShow: { value: 0 },
  uAoShow: { value: 0 },
  uVaultOpen: { value: 0 },
  uFaceT: { value: 0.55 },
  uSutPx: { value: 1.5 },
  uSutMinMm: { value: 0.2 },
  uSutMaxMm: { value: 0.5 },
  uSutOffMm: { value: 0.4 },
  uSutK: { value: SKULL.sutK },
  // 0.6: on the coarse levels a suture line inside one large triangle (z rising slowly across
  // it) spread into a dark brown wedge when zoomed in; only real, steep borders keep a line
  uSutRise: { value: 0.6 },
  uGlintK: { value: 0.6 },
  uGlintT: { value: 0.985 },
  uPx: { value: 1 },
  uIso: { value: 0 },
  // "Spread apart": the animation value k of the parts' offsets (one value for every part)
  uApart: { value: 0 },
  uViewport: { value: new THREE.Vector2( 1, 1 ) },
  uNearer: { value: 1 },     // a picture is drawn at another size than the view it shows: its lines go as if it were so much larger (js/far.js)
  uDepthPush: { value: 0.00012 },
  uHullSn: { value: 0.75 },
};
export const STYLE_DEFAULTS = {
  a: {},
  b: {},
  c: {},
};

export function makeCelMaterial( isTooth, style, debug ) {
  const defines = { STYLE: ( STYLES[ style ] || STYLES[ DEFAULT_STYLE ] ).define };
  if ( /^[xyzw]$/.test( debug || '' ) ) { defines.DEBUG_CH = 'vAux.' + debug; defines.DEBUG_Z = debug === 'z' ? 'true' : 'false'; }
  // debug=n: the shape normal's forward component (front of the face, see uFaceT)
  if ( debug === 'n' ) { defines.DEBUG_CH = 'max( normalize( vSn ).z, 0.0 )'; defines.DEBUG_Z = 'false'; }
  // debug=s: the temporal-fossa gate (see vSide)
  if ( debug === 's' ) { defines.DEBUG_CH = 'vSide'; defines.DEBUG_Z = 'false'; }
  // debug=m: the border distance the suture lines use (z, or the midline suture), in mm as z
  // debug=l: the light value N.L round the terminator, steps of 0.02 (0.5 = N.L 0)
  if ( debug === 'l' ) { defines.DEBUG_CH = 'clamp( dot( normalize( vN ), uLightDir ) * 5.0 + 0.5, 0.0, 1.0 )'; defines.DEBUG_Z = 'false'; }
  if ( debug === 'm' ) { defines.DEBUG_CH = 'min( vAux.z, mix( 1.0, abs( vMid ), uMidline ) )'; defines.DEBUG_Z = 'true'; }
  return new THREE.ShaderMaterial( {
    name: 'cel',
    vertexShader: CEL_VERT,
    fragmentShader: CEL_FRAG,
    defines,
    // back faces are drawn too, in the cavity tone, so openings read as deep
    side: THREE.DoubleSide,
    // the stencil keeps the id of the nearest surface (1 = the selected part), for the x-ray
    stencilWrite: true,
    stencilRef: 0,
    stencilFunc: THREE.AlwaysStencilFunc,
    stencilZPass: THREE.ReplaceStencilOp,
    uniforms: {
      uBase: { value: new THREE.Color() },
      uTendonCol: { value: new THREE.Color( '#EDE6DA' ) },
      uTendonShade: { value: new THREE.Color( '#CFC5B6' ) },
      uTendonK: { value: 0.86 },
      uSmooth: { value: 0 },
      uHollowSoft: { value: 0.18 },
      uSmoothWarm: { value: 0 },
      uSmoothN: { value: 1 },
      uSutN: { value: 0 },
      uBackLit: { value: 0 },
      uSmoothAB: { value: new THREE.Vector2( 0.20, 1.22 ) },
      uMid: { value: new THREE.Color() },
      uShade: { value: new THREE.Color() },
      uCavity: { value: new THREE.Color() },
      uLine: { value: new THREE.Color() },
      uFx: { value: 1 },
      uMottle: { value: 0 }, uMottleScale: { value: 400 }, uMottleTint: { value: new THREE.Color( 1, 1, 1 ) },
      uGlint: { value: isTooth ? 1 : 0 },
      uCavK: { value: isTooth ? 0 : 1 },
      uSoftK: { value: isTooth ? 0 : 1 },
      uMidline: { value: 0 },
      uSutOffK: { value: 1 },
      uVault: { value: 0 },
      uOpenOut: { value: 0 },
      uCavFine: { value: 0 },
      uFace: { value: 0 },
      uMidC: { value: new THREE.Vector3() },
      uMidBand: { value: 0 },
      uSide: { value: 0 },
      uSideF: { value: 0 },
      ...shared,
    },
  } );
}

// A muscle's look with its red left out: only its tendons and aponeuroses are drawn, as solid as ever. For a muscle that
// goes see-through while the Play of one it hides runs (js/viewer.js setSeeThrough). A shader of its own, so that no other
// part's surface pays for the test; the uniforms are the muscle's own, so its colours and the light reach both.
export function tendonOnly( mat ) {
  const m = mat.clone();
  m.defines = { ...mat.defines, TENDON_ONLY: 1 };
  m.uniforms = mat.uniforms;
  return m;
}

// The same look for many parts drawn in one go (js/together.js). A point knows its part (color.r: the part's number, a
// value the look itself has no use for), and where the part stands is read from a table: the model-view matrix that
// three.js would have given the part, so the point lands on the very same spot. places: that table (a uniform); tones: a
// table with the five tones of every part, for looks in which each part has its own (null: they are settings, as ever).
export const TONE_NAMES = [ 'uBase', 'uMid', 'uShade', 'uCavity', 'uLine' ];
export const PLACE_GLSL = /* glsl */`
uniform highp sampler2D uPlaces; // four texels a part: the three rows of its model-view matrix, then its numbers
ivec2 partAt( float number ) { int i = int( number * 65535.0 + 0.5 ); return ivec2( ( i & 63 ) << 2, i >> 6 ); }
mat4 placeOf( ivec2 at ) {
  vec4 x = texelFetch( uPlaces, at, 0 ), y = texelFetch( uPlaces, at + ivec2( 1, 0 ), 0 ), z = texelFetch( uPlaces, at + ivec2( 2, 0 ), 0 );
  return mat4( x.x, y.x, z.x, 0.0, x.y, y.y, z.y, 0.0, x.z, y.z, z.z, 0.0, x.w, y.w, z.w, 1.0 );
}`;
// A Play whose poses are known (js/play_poses.js): each point brings its places and normals at the four poses round the
// moment, and how much of each goes into this picture is one setting for all. So the graphics chip puts the picture together,
// and no point is sent to it while the Play runs.
export const POSE = { value: new THREE.Vector4( 1, 0, 0, 0 ) };
export function posed( vertex ) {
  const main = 'void main() {\n', at = vertex.indexOf( main );
  if ( at < 0 || vertex.indexOf( main, at + 1 ) >= 0 ) throw new Error( 'a look for a Play\'s poses no longer fits the parts\' own' );
  const body = vertex.slice( at + main.length ).replace( /\bposition\b/g, 'posedAt' ).replace( /\bnormal\b/g, 'posedN' ), turns = body.includes( 'posedN' );
  return vertex.slice( 0, at ) + /* glsl */`// posed
attribute vec3 position1, position2, position3${ turns ? ', normal1, normal2, normal3' : '' };
uniform vec4 uPose;
` + main + `  vec3 posedAt = position * uPose.x + position1 * uPose.y + position2 * uPose.z + position3 * uPose.w;
${ turns ? '  vec3 posedN = normal * uPose.x + normal1 * uPose.y + normal2 * uPose.z + normal3 * uPose.w;\n' : '' }` + body;
}

// inPoses: for the points of a Play's poses
export function celTogether( like, places, tones = null, inPoses = false ) {
  const swap = ( src, a, b ) => { if ( src.split( a ).length !== 2 ) throw new Error( 'the look for parts drawn together no longer fits the parts\' own: ' + a.trim().slice( 0, 60 ) ); return src.replace( a, () => b ); };
  const m = like.clone();
  m.name = 'cel-together';
  m.stencilRef = 0;
  let vertex = swap( like.vertexShader, 'void main() {\n', PLACE_GLSL + '\nvoid main() {\n  mat4 place = placeOf( partAt( color.r ) );\n' )
    .replaceAll( 'modelViewMatrix', 'place' ).replaceAll( 'normalMatrix', 'mat3( place )' );
  let fragment = swap( like.fragmentShader, 'void main() {\n', '// drawn-together\nvoid main() {\n' );
  if ( tones ) {
    // (the part's number to the pixels, which read its tones: five colours for every point would be far more to carry)
    vertex = swap( vertex, PLACE_GLSL + '\nvoid main() {\n', PLACE_GLSL + '\nvarying float vPart;\nvoid main() {\n  vPart = floor( color.r * 65535.0 + 0.5 );\n' );
    for ( const k of TONE_NAMES ) fragment = swap( fragment, `uniform vec3 ${ k };`, `vec3 ${ k };` );
    fragment = swap( fragment, '// drawn-together\nvoid main() {\n', '// drawn-together\nvarying float vPart;\nuniform highp sampler2D uTones; // eight texels a part: its tones\nvoid main() {\n  int part = int( vPart + 0.5 );\n  ivec2 tone = ivec2( ( part & 31 ) << 3, part >> 5 );\n'
      + TONE_NAMES.map( ( k, i ) => `  ${ k } = texelFetch( uTones, tone + ivec2( ${ i }, 0 ), 0 ).rgb;\n` ).join( '' ) );
  }
  m.vertexShader = inPoses ? posed( vertex ) : vertex;
  m.fragmentShader = fragment;
  // (settings of its own, copied; those that all looks share stay shared)
  m.uniforms = { ...m.uniforms, ...shared, uPlaces: places };
  if ( inPoses ) m.uniforms.uPose = POSE;
  if ( tones ) { for ( const k of TONE_NAMES ) delete m.uniforms[ k ]; m.uniforms.uTones = tones; }
  return m;
}

// ---- the same look, drawn along with the outlines' map while the model moves (js/once.js) ----
//
// Most of the look above is off in nearly every view: the flat tones, the crease shadows, the dark hollows, the mottle, the gates that a few bones
// of the skull need. Off means multiplied by a setting that is 0; the chip works all of it out all the same, at every point of the model. So for the
// pictures of a movement such a setting is written into the shader as the number it is, and the compiler leaves out what hangs on it. Nothing
// about the picture changes by that. What is left for a muscle, a nerve, a vessel or a ligament is a tenth of it (soft), for a bone about half.
const AS_EVER = { uSmooth: 1, uAoShow: 0, uCavShow: 0, uNormalMix: 0, uMottle: 0, uCavFine: 0 };
const NO_GATE = { uMidline: 0, uSutN: 0, uMidBand: 0, uOpenOut: 0, uFace: 0, uSide: 0, uSideF: 0, uVault: 0 };
const SOFT = { ...NO_GATE, uSmoothN: 1, uBackLit: 1 };
const LEAN = { any: AS_EVER, plain: { ...AS_EVER, ...NO_GATE }, soft: { ...AS_EVER, ...SOFT } };

// Which of the three fits a part with these settings: 'soft', 'plain' or 'any'; null: none, the look is not the one of every day (a cut view,
// marrow, a skull with its mouth open ...). open: no point of it lies in a hollow or near another bone (aux.y and aux.z are 1 everywhere)
export function leanKind( mat, open ) {
  const u = mat.uniforms, are = ( list ) => { for ( const k in list ) if ( u[ k ].value !== list[ k ] ) return false; return true; };
  if ( mat.defines.STYLE !== 3 || mat.defines.DEBUG_CH || mat.defines.TENDON_ONLY || ! are( AS_EVER ) ) return null;
  if ( ! are( NO_GATE ) ) return 'any';
  return open && are( SOFT ) && u.uHollowT.value + u.uHollowSoft.value <= 1 && u.uSutMaxMm.value / 12 + u.uSutOffMm.value * u.uSutOffK.value / 6 < 0.99 ? 'soft' : 'plain';
}
// (the settings that all parts share, looked at for every picture: they may change at any moment)
export const asEver = () => shared.uAoShow.value === 0 && shared.uCavShow.value === 0 && shared.uNormalMix.value === 0;

// mat: a part's own material, or a look's for parts drawn together; kind: leanKind's; MAP: what writes a point into the map (js/edge-ink.js MAP_GLSL), uFar: its setting;
// id: a part's own material: the settings with its number in the map; inPoses: for the points of a Play's poses
const onceText = new Map();
export function celOnce( mat, kind, MAP, uFar, { id = null, inPoses = false } = {} ) {
  const key = [ kind, id ? 'alone' : 'together', mat.uniforms.uTones ? 'tones' : '', inPoses ? 'posed' : '' ].join();
  let text = onceText.get( key );
  if ( ! text ) onceText.set( key, text = onceShaders( mat, kind, MAP, id !== null, inPoses ) );
  const m = new THREE.ShaderMaterial( {
    name: id ? 'cel-once' : 'cel-together-once',
    ...text,
    defines: { ...mat.defines },
    side: mat.side,
    stencilWrite: mat.stencilWrite, stencilRef: mat.stencilRef, stencilFunc: mat.stencilFunc, stencilZPass: mat.stencilZPass,
  } );
  // (the very same settings: what changes them there reaches these too)
  m.uniforms = { ...mat.uniforms, uFar, ...id ? { uId: id.uId, uNum: id.uNum || { value: 0 } } : {}, ...inPoses ? { uPose: POSE } : {} };
  return m;
}
function onceShaders( mat, kind, MAP, alone, inPoses ) {
  let vertex = mat.vertexShader, fragment = mat.fragmentShader;
  const swap = ( src, a, b ) => { if ( src.split( a ).length !== 2 ) throw new Error( 'the look for parts drawn once no longer fits the parts\' own: ' + a.trim().slice( 0, 60 ) ); return src.replace( a, () => b ); };
  for ( const [ k, x ] of Object.entries( LEAN[ kind ] ) ) {
    const a = `uniform float ${ k };`, there = vertex.includes( a ) || fragment.includes( a );
    if ( ! there ) throw new Error( 'the look for parts drawn once no longer fits the parts\' own: ' + k );
    const b = `const float ${ k } = ${ x.toFixed( 1 ) };`;
    vertex = vertex.replace( a, b ); fragment = fragment.replace( a, b );
  }
  fragment = swap( fragment, 'col = mix( col, sm, uSmooth );', 'col = sm;' );
  // what the points then need not bring along any more
  const drop = ( type, name, value ) => { vertex = swap( vertex, `varying ${ type } ${ name };`, `${ type } ${ name };` ); fragment = swap( fragment, `varying ${ type } ${ name };`, `const ${ type } ${ name } = ${ value };` ); };
  drop( 'vec3', 'vMPos', 'vec3( 0.0 )' );
  if ( kind !== 'any' ) { drop( 'float', 'vMid', '0.0' ); drop( 'float', 'vInward', '0.0' ); drop( 'vec3', 'vSn', 'vec3( 0.0, 0.0, 1.0 )' ); drop( 'float', 'vSide', '0.0' ); }
  if ( kind === 'soft' ) {
    drop( 'vec3', 'vN', 'vec3( 0.0, 0.0, 1.0 )' ); drop( 'vec4', 'vAux', 'vec4( 1.0 )' );
    vertex = swap( swap( vertex, 'attribute vec3 snormal;', 'const vec3 snormal = vec3( 0.0, 0.0, 1.0 );' ), 'attribute vec4 aux;', 'const vec4 aux = vec4( 1.0 );' );
    // (no hollow, no suture, lit from the ordinary normal alone)
    fragment = swap( fragment, 'float hollow = ( 1.0 - aaStep( uHollowT, y ) ) * ( 1.0 - uIso ) * uCavK;', 'float hollow = 0.0;' );
    fragment = swap( fragment, 'float hs = mix( hollow, ( 1.0 - smoothstep( uHollowT - uHollowSoft, uHollowT + uHollowSoft, y ) ) * ( 1.0 - uIso ) * uCavK, uSmoothWarm );', 'float hs = 0.0;' );
    fragment = swap( fragment, 'float sut = 1.0 - smoothstep( half_ - zg * 0.6, half_ + zg * 0.6, z );', 'float sut = 0.0;' );
    fragment = swap( fragment, 'float ns = max( uSmoothN, 1.0 - smoothstep( 0.0, 0.4, dot( n, normalize( vG ) ) ) );', 'float ns = 1.0;' );
  } else {
    vertex = swap( swap( vertex, 'varying vec4 vAux;', 'varying vec2 vAuxYZ;' ), 'vAux = aux;', 'vAuxYZ = aux.yz;' );
    fragment = swap( fragment, 'varying vec4 vAux;', 'varying vec2 vAuxYZ;\n#define vAux vec4( 1.0, vAuxYZ, 1.0 )' );
  }
  // and the map, as a second colour
  if ( ! alone ) {
    const start = 'void main() {\n  mat4 place = placeOf( partAt( color.r ) );\n', given = vertex.includes( start ) ? start : 'void main() {\n  vPart = floor( color.r * 65535.0 + 0.5 );\n  mat4 place = placeOf( partAt( color.r ) );\n';
    vertex = swap( vertex, given, 'varying float vId;\nvarying float vNum;\n' + given + '  vec4 numbers = texelFetch( uPlaces, partAt( color.r ) + ivec2( 3, 0 ), 0 );\n  vId = numbers.x; vNum = numbers.y;\n' );
  }
  fragment = 'layout(location = 1) out highp vec4 mapColor;\n' + MAP + ( alone ? 'uniform float uId;\nuniform float uNum;\n' : 'varying float vId;\nvarying float vNum;\n' )
    + swap( fragment, '  #include <colorspace_fragment>\n}', `  #include <colorspace_fragment>\n  mapColor = mapOut( ${ alone ? 'uId, uNum' : 'vId, vNum' }, - vViewPos.z );\n}` );
  return { vertexShader: inPoses ? posed( vertex ) : vertex, fragmentShader: fragment };
}

// The pale see-through look of the layers beside the one in question (js/viewer.js fadeMaterial), for many parts of several
// colours drawn in one go: colours is the list of them, a part's own one stands in the table of places. The other settings
// are the very same ones, so what changes them there reaches these too.
export function fadeTogether( like, places, colours ) {
  const swap = ( src, a, b ) => { if ( src.split( a ).length !== 2 ) throw new Error( 'the see-through look for parts drawn together no longer fits the parts\' own: ' + a.trim().slice( 0, 60 ) ); return src.replace( a, () => b ); };
  const m = like.clone();
  m.name = 'fade-together';
  m.vertexShader = 'attribute vec4 color;\n' + swap( like.vertexShader, 'void main(){', PLACE_GLSL + '\nvarying float vHue;\nvoid main(){ ivec2 at = partAt( color.r ); mat4 place = placeOf( at ); vHue = texelFetch( uPlaces, at + ivec2( 3, 0 ), 0 ).z;' )
    .replaceAll( 'modelViewMatrix', 'place' ).replaceAll( 'normalMatrix', 'mat3( place )' );
  m.fragmentShader = '// drawn-together\n' + swap( swap( like.fragmentShader, 'uniform vec3 uColor;', `uniform vec3 uColours[ ${ colours.value.length } ]; varying float vHue;` ), 'void main(){', 'void main(){ vec3 uColor = uColours[ int( vHue + 0.5 ) ];' );
  m.uniforms = { ...like.uniforms, uPlaces: places, uColours: colours };
  delete m.uniforms.uColor;
  return m;
}

// Before each frame (see inner-lines.js, which calls it): look values that follow what is shown.
export function frameLook( viewer ) {
  let open = 0;
  for ( const id of viewer.section.vaultIds ) {
    const p = viewer.parts.get( id );
    if ( p && ! ( p.mesh && p.mesh.visible ) ) open = 1;
  }
  shared.uVaultOpen.value = open;
}

export function makeHullMaterial() {
  return new THREE.ShaderMaterial( {
    name: 'outline',
    vertexShader: HULL_VERT,
    fragmentShader: HULL_FRAG,
    side: THREE.BackSide,
    uniforms: {
      uColor: { value: new THREE.Color() },
      uWidth: { value: 2 },
      uGrow: { value: 0 },
      uViewport: shared.uViewport,
      uDepthPush: shared.uDepthPush,
      uHullSn: shared.uHullSn,
    },
  } );
}

export function makeXrayMaterial( color ) {
  return new THREE.ShaderMaterial( {
    name: 'xray',
    vertexShader: XRAY_VERT,
    fragmentShader: XRAY_FRAG,
    side: THREE.FrontSide,
    transparent: true,
    depthWrite: false,
    depthFunc: THREE.GreaterDepth,
    // only where the nearest surface is another part, and once per pixel
    stencilWrite: true,
    stencilRef: 1,
    stencilFunc: THREE.NotEqualStencilFunc,
    stencilFail: THREE.KeepStencilOp,
    stencilZFail: THREE.KeepStencilOp,
    stencilZPass: THREE.ReplaceStencilOp,
    uniforms: { uColor: { value: new THREE.Color( color ) }, uAlpha: { value: 0.5 } },
  } );
}

// Fallback when the custom shader does not compile: three's own toon material,
// darkened by the grey ambient occlusion baked into COLOR_0.
let toonRamp = null;
export function makeToonMaterial( color ) {
  if ( ! toonRamp ) {
    toonRamp = new THREE.DataTexture( new Uint8Array( [ 90, 170, 255 ] ), 3, 1, THREE.RedFormat );
    toonRamp.minFilter = toonRamp.magFilter = THREE.NearestFilter;
    toonRamp.needsUpdate = true;
  }
  return new THREE.MeshToonMaterial( { color, gradientMap: toonRamp, vertexColors: true } );
}

// ---- tones (OKLab / OKLCH, so lightness steps look even across hues) ----

export function toOklch( c ) {
  // c: THREE.Color, linear sRGB
  const l = Math.cbrt( 0.4122214708 * c.r + 0.5363325363 * c.g + 0.0514459929 * c.b );
  const m = Math.cbrt( 0.2119034982 * c.r + 0.6806995451 * c.g + 0.1073969566 * c.b );
  const s = Math.cbrt( 0.0883024619 * c.r + 0.2817188376 * c.g + 0.6299787005 * c.b );
  const L = 0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s;
  const a = 1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s;
  const b = 0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s;
  return { L, C: Math.hypot( a, b ), h: ( Math.atan2( b, a ) * 180 / Math.PI + 360 ) % 360 };
}

function lchToLinear( L, C, h ) {
  const a = C * Math.cos( h * Math.PI / 180 ), b = C * Math.sin( h * Math.PI / 180 );
  const l = ( L + 0.3963377774 * a + 0.2158037573 * b ) ** 3;
  const m = ( L - 0.1055613458 * a - 0.0638541728 * b ) ** 3;
  const s = ( L - 0.0894841775 * a - 1.2914855480 * b ) ** 3;
  return [
    4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
    - 1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
    - 0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s,
  ];
}

// OKLCH -> THREE.Color (linear); chroma is reduced until the colour fits sRGB.
export function fromOklch( L, C, h ) {
  let rgb = lchToLinear( L, C, h );
  for ( let i = 0; i < 24 && rgb.some( ( x ) => x < - 1e-4 || x > 1 + 1e-4 ); i ++ ) { C *= 0.92; rgb = lchToLinear( L, C, h ); }
  return new THREE.Color().setRGB( ...rgb.map( ( x ) => Math.min( 1, Math.max( 0, x ) ) ), THREE.LinearSRGBColorSpace );
}

// hue step towards a target hue, the short way round; a step never enters the
// selection's cyan-blue range (168..272 degrees) from outside it
function hueTowards( h, target, deg ) {
  let d = target - h;
  if ( d > 180 ) d -= 360; else if ( d < - 180 ) d += 360;
  const step = Math.sign( d ) * Math.min( Math.abs( d ), deg );
  const out = ( h + step + 360 ) % 360;
  const inside = ( x ) => x > 168 && x < 272;
  if ( inside( out ) && ! inside( h ) ) return h < 168 ? Math.max( h, 165 ) : Math.min( h, 275 );
  return out;
}

// the colour a third of the way from a to b in OKLab (for the flat mid-tone)
function mixLab( a, b, t ) {
  const A = toOklch( a ), B = toOklch( b );
  const ab = ( o ) => [ o.C * Math.cos( o.h * Math.PI / 180 ), o.C * Math.sin( o.h * Math.PI / 180 ) ];
  const [ a1, b1 ] = ab( A ), [ a2, b2 ] = ab( B );
  const L = A.L + ( B.L - A.L ) * t, x = a1 + ( a2 - a1 ) * t, y = b1 + ( b2 - b1 ) * t;
  return fromOklch( L, Math.hypot( x, y ), ( Math.atan2( y, x ) * 180 / Math.PI + 360 ) % 360 );
}

// Anime-style tones from one base colour (any CSS colour string): the shade is darker and
// a little cooler (hue nudged towards violet-blue), the mid-tone a third of the way to it,
// the cavity tone much darker and cooler still (chroma kept low, so hollows read as hollows,
// not as stains), the suture line darker again. Returns linear THREE.Colors.
const COOL = 285;
export function deriveTones( hex, opt = {} ) {
  const base = new THREE.Color( hex );
  const { L, C, h } = toOklch( base );
  const k = opt.shadeL ?? 0.84;
  const shade = fromOklch( L * k, C * 1.05 + 0.008, hueTowards( h, COOL, opt.shadeHue ?? 22 ) );
  const mid = opt.mid ? new THREE.Color( opt.mid ) : mixLab( base, shade, opt.midT ?? 0.36 );
  const cavity = opt.cavity ? new THREE.Color( opt.cavity ) : fromOklch( L * ( opt.cavityL ?? 0.5 ), Math.min( opt.cavityC ?? 1, C * 0.75 + 0.012 ), hueTowards( h, COOL, 40 ) );
  const line = opt.line ? new THREE.Color( opt.line ) : fromOklch( L * ( opt.lineL ?? 0.44 ), C * 0.7 + 0.01, hueTowards( h, COOL, 30 ) );
  const outline = fromOklch( opt.outlineL ?? 0.24, Math.min( 0.04, C * 0.6 + 0.01 ), hueTowards( h, COOL, 30 ) );
  return { base, mid, shade, cavity, line, outline };
}

export function tones( base, mid, shade, cavity, line, outline ) {
  const c = ( x ) => new THREE.Color( x );
  return { base: c( base ), mid: c( mid ), shade: c( shade ), cavity: c( cavity ), line: c( line ?? cavity ), outline: c( outline ?? cavity ) };
}

// (2026-12-07.11: fadeTones, the greyed copy of a tone set for the parts not selected, is gone:
// every part keeps its own colours while another is selected; see viewer.js, SEL_COLOR)
