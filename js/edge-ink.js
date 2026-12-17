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
// Cost: the parts are drawn once more with a trivial shader (the hulls, which this replaces,
// cost the same), plus one full-screen pass of 8 to 16 texture reads per pixel.
import * as THREE from 'three';
import { shared } from './cel-material.js';

export const HULL_LAYER = 1; // the hull outlines: drawn only while the ink pass is off
export const ID_LAYER = 2;   // the parts' surfaces, for the off-screen picture
// the bend (groove, ridge) from which a tooth's surface takes an on-screen crease line
const TOOTH_CREASE = [ 0.3, 0.8 ];

const ID_VERT = /* glsl */`
varying float vZ;
void main() {
  vec4 mv = modelViewMatrix * vec4( position, 1.0 );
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

const INK_VERT = /* glsl */`
void main() {
  gl_Position = vec4( position.xy, 0.0, 1.0 );
}`;

const INK_FRAG = /* glsl */`
// edge-ink
uniform sampler2D tId;
uniform vec2 uTexel;      // 1 / size of the picture, device pixels
uniform float uPx;        // device pixels per CSS pixel
uniform float uFar;
uniform float uTanPx;     // size of one device pixel at distance 1
uniform float uReach;     // reach of a heavy line, CSS pixels (uR, less when zoomed far out)
uniform float uK;         // strength (alpha) of the ink
uniform vec3 uInk;
uniform vec2 uLight2;     // towards the light, on screen (unit length)
uniform mat4 uProjInv;
uniform mat4 uCamWorld;
uniform float uWobble;    // how much a line's weight varies along its length (0 = none)
uniform float uThin;      // weight of a heavy line on its lit side (1 = the same all round)
uniform float uCreaseR;   // span over which the bend of a surface is measured, CSS pixels
uniform vec2 uGroove;     // bend (tangent) from which a groove inside a part takes a line (x: bones, y: teeth)
uniform vec2 uRidge;      // the same for a ridge
uniform vec2 uCreaseMm;   // and at most this much of the model, millimetres (x: bones, y: teeth)
uniform float uCrease;    // strength of those lines (0 = none)
uniform float uFine;      // how narrow they are (share of the groove's width)

const vec2 D[ 8 ] = vec2[ 8 ]( vec2( 1.0, 0.0 ), vec2( 0.7071, 0.7071 ), vec2( 0.0, 1.0 ), vec2( - 0.7071, 0.7071 ),
  vec2( - 1.0, 0.0 ), vec2( - 0.7071, - 0.7071 ), vec2( 0.0, - 1.0 ), vec2( 0.7071, - 0.7071 ) );

vec4 tap( vec2 uv ) { return textureLod( tId, uv, 0.0 ); }
float dist( vec4 s ) { return dot( s.gba, vec3( 1.0, 1.0 / 255.0, 1.0 / 65025.0 ) ) * uFar; }
// a read lands on a whole pixel: the step really taken in direction i at radius r
vec2 stepOf( int i, float r ) { return floor( D[ i ] * r + 0.5 ); }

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

// One ring of 8 reads at radius r (device pixels) round the pixel uv (part idc, distance zc).
// x: ink from edges whose near side is elsewhere (this pixel is the farther side, or level with
// it), each read weighted by w; y: reads that found a farther part (this pixel is the near side);
// z: 1 when every read is the same part. near: the nearest surface found (xy: its place on
// screen, z: its distance). z: the distances read.
vec3 ring( vec2 uv, float idc, float zc, float r, float heavyK, inout vec3 near, out float z[ 8 ] ) {
  vec4 s[ 8 ];
  for ( int i = 0; i < 8; i ++ ) { s[ i ] = tap( uv + stepOf( i, r ) * uTexel ); z[ i ] = dist( s[ i ] ); }
  float ink = 0.0, nearSide = 0.0, same = 1.0;
  for ( int i = 0; i < 8; i ++ ) {
    float dz = zc - z[ i ];                            // > 0: that surface is nearer than this pixel
    float foot = min( zc, z[ i ] ) * uTanPx * length( stepOf( i, r ) ); // what the step spans on the model
    float h = 0.0, heavy = 0.0;
    if ( abs( s[ i ].r - idc ) > 0.002 ) {
      same = 0.0;
      // another part (or the background): the far side takes the line; level with each other
      // (two parts in contact), both sides take a lighter one
      float farSide = smoothstep( 0.6 * foot, 1.4 * foot, dz );
      float level = 1.0 - smoothstep( 0.6 * foot, 1.4 * foot, abs( dz ) );
      h = max( farSide, 0.62 * level );
      heavy = farSide * smoothstep( 2.0 * foot, 8.0 * foot, dz );
      nearSide += smoothstep( 0.6 * foot, 1.4 * foot, - dz );
    } else {
      // the same part: a real step (a fold in front of this pixel), not a slope and not a
      // valley: the surface goes on smoothly on the other side of the pixel
      int j = i < 4 ? i + 4 : i - 4;
      float step_ = smoothstep( 1.6 * foot, 3.2 * foot, dz );
      float goesOn = abs( s[ j ].r - idc ) > 0.002 ? 0.0 : 1.0 - smoothstep( 0.35 * dz, 0.6 * dz, abs( z[ j ] - zc ) );
      h = step_ * goesOn;
      heavy = h * smoothstep( 6.0 * foot, 20.0 * foot, dz ) * 0.6;
    }
    // heavier on the side away from the light
    float shadow = smoothstep( - 0.35, 0.65, dot( D[ i ], uLight2 ) );
    ink += h * mix( 1.0, mix( 0.3, 1.0, heavy ) * mix( uThin, 1.0, shadow ), heavyK );
    if ( h > 0.01 && z[ i ] < near.z ) near = vec3( uv + stepOf( i, r ) * uTexel, z[ i ] );
  }
  return vec3( ink, nearSide, same );
}

void main() {
  vec2 uv = gl_FragCoord.xy * uTexel;
  vec4 c = tap( uv );
  float idc = c.r, zc = dist( c );
  float rOut = max( uReach * uPx, 1.0 ), rIn = max( rOut * 0.5, 1.0 );
  vec3 near = vec3( uv, zc );
  float zo[ 8 ], zi[ 8 ];
  vec3 o = ring( uv, idc, zc, rOut, 1.0, near, zo );
  // Creases inside the part: how much the surface bends across this pixel, measured over a wider
  // span (a: its slope towards one read, b: its slope away from the opposite one, as tangents;
  // t: the tangent of the bend between them, > 0 in a groove, < 0 on a ridge). A flat or evenly
  // sloping surface does not bend, however steep.
  float cr[ 4 ], sOut[ 4 ], bend[ 4 ];
  float crMax = 0.0;
  bool part = idc < 0.999 && uCrease > 0.0;
  if ( part ) {
    // the span is never more than a few millimetres on the model: seen from far away a small
    // part bends as a whole across it, and its crease lines fade out (they come back zooming in)
    float rcCss = min( uCreaseR, ( idc > 0.5 ? uCreaseMm.y : uCreaseMm.x ) * 0.001 / ( zc * uTanPx * uPx ) );
    float fade = smoothstep( 1.8, 3.6, rcCss );
    float rc = max( rcCss * uPx, 2.0 );
    // (teeth, whose models are fine and smooth, take a line from a gentler bend than bones,
    // whose coarse facets would show)
    float groove = idc > 0.5 ? uGroove.y : uGroove.x, ridge = idc > 0.5 ? uRidge.y : uRidge.x;
    vec4 s[ 8 ];
    for ( int i = 0; i < 8; i ++ ) s[ i ] = tap( uv + stepOf( i, rc ) * uTexel );
    for ( int k = 0; k < 4; k ++ ) {
      cr[ k ] = 0.0; sOut[ k ] = 0.0; bend[ k ] = 1.0;
      if ( abs( s[ k ].r - idc ) > 0.002 || abs( s[ k + 4 ].r - idc ) > 0.002 ) continue;
      float foot = zc * uTanPx * length( stepOf( k, rc ) );
      float z1 = dist( s[ k ] ), z2 = dist( s[ k + 4 ] );
      float a = ( zc - z1 ) / foot, b = ( z2 - zc ) / foot;
      float t = ( a - b ) / max( 1.0 + a * b, 0.08 );
      cr[ k ] = fade * max( smoothstep( groove, groove * 1.8, t ), 0.85 * smoothstep( ridge, ridge * 1.8, - t ) );
      sOut[ k ] = ( z2 - z1 ) / ( 2.0 * foot );
      bend[ k ] = max( abs( a - b ), 1e-4 );
      crMax = max( crMax, cr[ k ] );
    }
  }
  if ( o.z > 0.5 && crMax < 0.02 ) discard;            // nothing near: most pixels end here
  vec3 n = ring( uv, idc, zc, rIn, 0.0, near, zi );
  // the crease's line is drawn only along its middle: where the surface right at the pixel runs
  // parallel to the chord of the wide span (the bottom of the groove, the top of the ridge)
  float crease = 0.0;
  if ( crMax >= 0.02 && n.z > 0.5 ) {
    for ( int k = 0; k < 4; k ++ ) {
      float sIn = ( zi[ k + 4 ] - zi[ k ] ) / ( 2.0 * zc * uTanPx * length( stepOf( k, rIn ) ) );
      float off = abs( sIn - sOut[ k ] ) / bend[ k ];
      crease = max( crease, cr[ k ] * ( 1.0 - smoothstep( uFine, 2.0 * uFine, off ) ) );
    }
  }
  // the weight along the line: noise fixed to the model, its grain following the zoom
  float swell = 1.0;
  if ( uWobble > 0.0 && near.z < uFar * 0.99 ) {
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

export class EdgeInk {

  constructor( viewer ) {
    this.viewer = viewer;
    this.enabled = viewer.opts.ink !== false; // ink=0 in the address: the old hull outlines
    this.failed = false;
    this.far = { value: viewer.camera.far };
    this.target = this._newTarget();
    this._restored = 0;
    this.material = new THREE.ShaderMaterial( {
      name: 'edgeink',
      vertexShader: INK_VERT,
      fragmentShader: INK_FRAG,
      depthTest: false,
      depthWrite: false,
      // premultiplied ink over the frame; the canvas's own alpha is written too (a line lies on
      // the page's background at the outer contour)
      blending: THREE.CustomBlending,
      blendSrc: THREE.OneFactor,
      blendDst: THREE.OneMinusSrcAlphaFactor,
      uniforms: {
        tId: { value: this.target.texture },
        uTexel: { value: new THREE.Vector2( 1, 1 ) },
        uPx: shared.uPx,
        uFar: this.far,
        uTanPx: { value: 0.001 },
        uReach: { value: 2.3 },
        uThin: { value: 0.25 },
        uCreaseR: { value: 5 },
        uGroove: { value: new THREE.Vector2( 99, TOOTH_CREASE[ 0 ] ) },   // bones: off, the model facets drew stray strokes
        uRidge: { value: new THREE.Vector2( 99, TOOTH_CREASE[ 1 ] ) },
        uCreaseMm: { value: new THREE.Vector2( 3, 1.3 ) },
        uCrease: { value: 0.9 },
        uFine: { value: 0.12 },
        uK: { value: 0.96 },
        uInk: { value: new THREE.Color() },
        uLight2: { value: new THREE.Vector2( - 0.66, 0.75 ) },
        uProjInv: { value: new THREE.Matrix4() },
        uCamWorld: { value: new THREE.Matrix4() },
        uWobble: { value: 0.45 },
      },
    } );
    const g = new THREE.BufferGeometry();
    g.setAttribute( 'position', new THREE.Float32BufferAttribute( [ - 1, - 1, 0, 3, - 1, 0, - 1, 3, 0 ], 3 ) );
    this.mesh = new THREE.Mesh( g, this.material );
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
    this.lastCalls = 0;
    this.lastTriangles = 0;
  }

  _newTarget() {
    return new THREE.WebGLRenderTarget( 1, 1, {
      minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, depthBuffer: true, stencilBuffer: false,
      generateMipmaps: false, type: THREE.UnsignedByteType, format: THREE.RGBAFormat, colorSpace: THREE.NoColorSpace,
    } );
  }

  // the material that writes a part's number and distance
  idMaterial( slot, fine ) {
    return new THREE.ShaderMaterial( {
      name: 'partid',
      vertexShader: ID_VERT,
      fragmentShader: ID_FRAG,
      side: THREE.DoubleSide,
      uniforms: { uId: { value: ( ( slot % 127 ) + ( fine ? 128 : 0 ) ) / 255 }, uFar: this.far },
    } );
  }

  // drawn this frame? (with the Outlines setting; never with the fallback look)
  get active() {
    const v = this.viewer;
    return this.enabled && ! this.failed && v.outlines && ! v.fallback && ! ( v.contextLost > v.contextRestored );
  }

  // Before the frame itself: the off-screen picture of the parts. meshes: every surface mesh
  // drawn ([ mesh, idMaterial ] pairs are read from mesh.userData.idMat).
  prepass( meshes ) {
    const v = this.viewer, r = v.renderer, cam = v.camera;
    r.getDrawingBufferSize( this._size );
    const w = Math.max( 1, this._size.x ), h = Math.max( 1, this._size.y );
    // after a lost WebGL context the old picture's buffers are gone with it: a new one (the old
    // one is not disposed of: deleting buffers of the lost context only draws warnings)
    if ( this._restored !== v.contextRestored ) {
      this._restored = v.contextRestored;
      this.target = this._newTarget();
      this.material.uniforms.tId.value = this.target.texture;
    }
    if ( this.target.width !== w || this.target.height !== h ) this.target.setSize( w, h );
    const u = this.material.uniforms;
    u.uTexel.value.set( 1 / w, 1 / h );
    u.uTanPx.value = 2 / ( cam.projectionMatrix.elements[ 5 ] * h );
    const px = r.getPixelRatio(), d = cam.position.distanceTo( v.controls.target );
    u.uReach.value = Math.min( this.R, Math.max( this.minR, this.maxMm * 0.001 / ( d * u.uTanPx.value * px ) ) );
    // the teeth's on-screen creases only on the detailed level (2026-12-17): on a light tooth its
    // facets drew stray strokes; there the teeth's lines are the detailed teeth's, baked (inner-lines.js)
    const fineTeeth = v.level === 'full' || ! v.section.bakedLinesUrl;
    u.uGroove.value.y = fineTeeth ? TOOTH_CREASE[ 0 ] : 99;
    u.uRidge.value.y = fineTeeth ? TOOTH_CREASE[ 1 ] : 99;
    cam.updateMatrixWorld();
    u.uProjInv.value.copy( cam.projectionMatrixInverse );
    u.uCamWorld.value.copy( cam.matrixWorld );
    const l = shared.uLightDir.value;
    u.uLight2.value.set( l.x, l.y ).normalize();
    this.far.value = cam.far;
    const swapped = this._swapped;
    swapped.length = 0;
    for ( const m of meshes ) {
      const id = m.userData.idMat;
      if ( ! id || ! m.visible ) continue;
      swapped.push( m, m.material );
      m.material = id;
    }
    const mask = cam.layers.mask, alpha = r.getClearAlpha(), prev = r.getRenderTarget();
    r.getClearColor( this._clear );
    try {
      cam.layers.set( ID_LAYER );
      r.setRenderTarget( this.target );
      r.setClearColor( 0xffffff, 1 );
      r.render( v.scene, cam );
      this.lastCalls = r.info.render.calls;
      this.lastTriangles = r.info.render.triangles;
    } finally {
      r.setRenderTarget( prev );
      r.setClearColor( this._clear, alpha );
      cam.layers.mask = mask;
      for ( let i = 0; i < swapped.length; i += 2 ) swapped[ i ].material = swapped[ i + 1 ];
      swapped.length = 0;
    }
  }

  facts() {
    return { active: this.active, enabled: this.enabled, failed: this.failed, w: this.target.width, h: this.target.height, calls: this.lastCalls };
  }
}
