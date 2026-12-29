// Inner lines: thin ink lines inside each part where its surface folds sharply (rims, ridges,
// the edges of holes and of thin plates), next to the outline hull, which draws the outer edge.
//
// The lines are crease edges of the mesh itself: an edge shared by two triangles whose faces
// turn by more than an angle (see CREASE_DEG). Baked lines (2026-12-17, the owner's wish): where a
// region has models/<region>/baked_lines.json (tools/baked_lines/bake.py), a part's lines are the
// crease edges of its DETAILED model, found once, and every level draws those same lines, laid onto
// its own surface (both ends moved to the nearest point of the part on screen): a light model then
// draws no stray lines of its own, and the lines stay put when the level changes. The tendons and sheets among the
// muscles too (2026-12-23: fewer triangles, more of them on edge; found on each level, the iliotibial tract had 0.4 m of
// lines on its detailed model and 1.9 m on the medium one). Other parts' lines are found once per detail level in memory
// (a few milliseconds per level, in small slices while nothing moves) and drawn for the whole
// skull in ONE instanced draw call: one instance per edge, a quad a little over one CSS pixel
// wide, built in the vertex shader, depth-tested against the surfaces, not writing depth.
// Each part's place (Spread apart; a bone that a Play turns), visibility and ink colour come from a small table the vertex
// shader reads (uPart), so a part hidden, moved or recoloured costs nothing here. An edge is drawn only while at least
// one of its two faces turns towards the camera, so the far side never shows through.
// The lines on what a Play bends are moved point by point (js/muscle_motion.js _lines), or, when the graphics chip puts its
// pictures together from poses (js/play_poses.js), drawn from a small mesh of their own that has their ends at every pose.
import * as THREE from 'three';
import { MeshBVH } from 'three-mesh-bvh';
import { shared, frameLook, POSE } from './cel-material.js';
import { readJson } from './joined.js';
import { FADES, NEARNESS, reach } from './far.js';

// crease angle between the two faces of an edge, degrees: [ ridge, valley ] per material and
// level. Coarser levels turn by more on the same rounded rim, so they need a larger angle.
const CREASE_DEG = {
  bone: { low: [ 50, 70 ], medium: [ 46, 66 ], full: [ 42, 62 ] },
  tooth: { low: [ 70, 90 ], medium: [ 66, 90 ], full: [ 62, 90 ] },
  // muscles are shaded smoothly, which shows their bellies and fibres: lines only at real sharp folds
  muscle: { low: [ 80, 100 ], medium: [ 78, 100 ], full: [ 76, 100 ] },
};
// a run of joined crease edges shorter than this (metres) is dropped: kinks of a bumpy surface
const MIN_RUN = { low: 0.006, medium: 0.005, full: 0.0045 };
// muscles: only folds that run on (short dashes on a smoothly shaded belly or sheet read as dirt)
const MIN_RUN_MUSCLE = 0.025;
// (2026-12-22, asked: thin vessels looked nearly black, "red and blue should stay readable") a nerve
// or a vessel is a smooth tube: the edges between its facets are no folds. Drawn as lines, three or
// four of them ran along a branch two pixels wide and left nothing of its colour. They take none.
const SMOOTH = new Set( [ 'nerve', 'vessel' ] );
// (2026-12-23: "stray lines everywhere") so is a muscle with a belly: its shade shows the folds. As ink, what came
// out of a fold here and there were loose strokes across the back and the thigh. The tendons and sheets, pale all over,
// keep their edges.
const fleshy = ( g ) => {
  const c = g.getAttribute( 'color' );   // (alpha: 1 belly, 0 tendon, see tools/tendons)
  for ( let i = 0; c?.itemSize === 4 && i < c.count; i ++ ) if ( c.getW( i ) > 0.5 ) return true;
  return false;
};
const NO_LINES = { n: 0, a: new Float32Array( 0 ), b: new Float32Array( 0 ), n1: new Float32Array( 0 ), n2: new Float32Array( 0 ) };
// The table of the parts, a float texture: a column for each part, rows of PART_COLS parts, four texels
// each, one below the other (the three rows of its matrix; its ink and 1 = drawn, 2 = drawn from a Play's poses). A view may
// hold any number of parts. (2026-12-22:
// these were uniform arrays, and the whole body with every layer, 865 parts, needed 1744 uniform
// vectors. An iPad takes 1024: the shader failed there and the page went over to its plain look, without
// outlines, tendons or smooth shading.)
const PART_COLS = 256;
const LINE_VERT = /* glsl */`
attribute vec3 aA;
attribute vec3 aB;
attribute vec3 aN1;
attribute vec3 aN2;
attribute float aPart;
uniform highp sampler2D uPart; // see PART_COLS: the rows of the part's matrix (model space); its ink, w 1 = drawn
uniform vec2 uViewport;        // canvas size, CSS pixels
uniform float uNearer;
uniform float uLineW;          // line width, CSS pixels
uniform float uPull;           // share of the distance by which a line comes towards the camera
varying vec4 vInk;             // a: 1 close by, 0 from far off (js/far.js)
${ NEARNESS }
void main() {
  int i = int( aPart + 0.5 );
  ivec2 at = ivec2( i % PART_COLS, i / PART_COLS * 4 );
  vec4 x = texelFetch( uPart, at, 0 ), y = texelFetch( uPart, at + ivec2( 0, 1 ), 0 ), z = texelFetch( uPart, at + ivec2( 0, 2 ), 0 ), ink = texelFetch( uPart, at + ivec2( 0, 3 ), 0 );
  mat4 place = mat4( x.x, y.x, z.x, 0.0, x.y, y.y, z.y, 0.0, x.z, y.z, z.z, 0.0, x.w, y.w, z.w, 1.0 );
  vec4 va = modelViewMatrix * ( place * vec4( aA, 1.0 ) );
  vec4 vb = modelViewMatrix * ( place * vec4( aB, 1.0 ) );
  // at least one of the two faces turns towards the camera (view space, perspective)
  vec3 toCam = - 0.5 * ( va.xyz + vb.xyz );
  mat3 turn = normalMatrix * mat3( place );
  float facing = max( dot( turn * aN1, toCam ), dot( turn * aN2, toCam ) );
  va.xyz *= 1.0 - uPull;
  vb.xyz *= 1.0 - uPull;
  vec4 ca = projectionMatrix * va;
  vec4 cb = projectionMatrix * vb;
  // an end in front of the near plane (the camera close to the model) would blow the line up into
  // a large quad across the screen: such a line is not drawn
  vInk = vec4( ink.rgb, nearness( 0.5 * ( ca.w + cb.w ) ) );
  if ( ink.w != DRAWN || vInk.a <= 0.0 || facing <= 0.0 || ca.w <= 1e-4 || cb.w <= 1e-4 || ca.z < - ca.w || cb.z < - cb.w ) {
    gl_Position = vec4( 2.0, 2.0, 2.0, 1.0 ); // outside the clip volume: nothing drawn
    return;
  }
  vec2 sa = ca.xy / ca.w * uViewport, sb = cb.xy / cb.w * uViewport; // twice the CSS pixels
  vec2 d = sb - sa;
  float len = length( d );
  if ( len > 4.0 * max( uViewport.x, uViewport.y ) ) { gl_Position = vec4( 2.0, 2.0, 2.0, 1.0 ); return; }
  d = len > 1e-6 ? d / len : vec2( 1.0, 0.0 );
  vec2 nrm = vec2( - d.y, d.x );
  // position.x: 0 at a, 1 at b; position.y: -1 or 1 across; the ends reach half a width past the
  // edge's ends, so the edges of a run meet without gaps
  vec4 c = position.x < 0.5 ? ca : cb;
  float hw = uLineW * 0.5;
  vec2 px = nrm * position.y * hw + d * ( position.x < 0.5 ? - hw : hw );
  c.xy += px * 2.0 / uViewport * c.w;
  gl_Position = c;
}`;
// the same for lines whose ends come in poses, four of them round the moment (js/cel-material.js posed)
const LINE_VERT_POSED = LINE_VERT
  .replace( 'uniform highp sampler2D uPart;', 'attribute vec3 aA1, aA2, aA3, aB1, aB2, aB3;\nuniform vec4 uPose;\nuniform highp sampler2D uPart;' )
  .replace( 'vec4( aA, 1.0 )', 'vec4( aA * uPose.x + aA1 * uPose.y + aA2 * uPose.z + aA3 * uPose.w, 1.0 )' )
  .replace( 'vec4( aB, 1.0 )', 'vec4( aB * uPose.x + aB1 * uPose.y + aB2 * uPose.z + aB3 * uPose.w, 1.0 )' );

const LINE_FRAG = /* glsl */`
varying vec4 vInk;
void main() {
  gl_FragColor = vInk;
  #include <colorspace_fragment>
}`;

// ---- crease edges of one indexed mesh ----------------------------------------------------------

// Returns { n, a, b, n1, n2 } (Float32Arrays, 3 values per edge) for the crease and border edges
// of geometry g. cosT, cosC: cosines of the crease angle of a ridge and of a valley; minRun:
// shortest run kept (metres).
export function findCreases( g, cosT, cosC, minRun ) {
  const P = g.getAttribute( 'position' );
  const nv = P.count;
  const pos = new Float32Array( nv * 3 );
  for ( let i = 0; i < nv; i ++ ) { pos[ i * 3 ] = P.getX( i ); pos[ i * 3 + 1 ] = P.getY( i ); pos[ i * 3 + 2 ] = P.getZ( i ); }
  const idx = g.index ? g.index.array : null;
  const nt = idx ? idx.length / 3 : nv / 3;
  const vi = ( k ) => ( idx ? idx[ k ] : k );
  // face normals
  const fn = new Float32Array( nt * 3 );
  for ( let t = 0; t < nt; t ++ ) {
    const a = vi( t * 3 ) * 3, b = vi( t * 3 + 1 ) * 3, c = vi( t * 3 + 2 ) * 3;
    const ux = pos[ b ] - pos[ a ], uy = pos[ b + 1 ] - pos[ a + 1 ], uz = pos[ b + 2 ] - pos[ a + 2 ];
    const wx = pos[ c ] - pos[ a ], wy = pos[ c + 1 ] - pos[ a + 1 ], wz = pos[ c + 2 ] - pos[ a + 2 ];
    let x = uy * wz - uz * wy, y = uz * wx - ux * wz, z = ux * wy - uy * wx;
    const l = Math.hypot( x, y, z ) || 1;
    fn[ t * 3 ] = x / l; fn[ t * 3 + 1 ] = y / l; fn[ t * 3 + 2 ] = z / l;
  }
  // edges grouped by their lower vertex (compressed rows): pairs of faces sharing an edge
  const start = new Uint32Array( nv + 1 );
  for ( let k = 0; k < nt * 3; k ++ ) {
    const a = vi( k ), b = vi( k - ( k % 3 ) + ( ( k % 3 ) + 1 ) % 3 );
    start[ Math.min( a, b ) + 1 ] ++;
  }
  for ( let i = 0; i < nv; i ++ ) start[ i + 1 ] += start[ i ];
  const fill = start.slice( 0, nv );
  const hi = new Uint32Array( nt * 3 ), face = new Uint32Array( nt * 3 );
  for ( let k = 0; k < nt * 3; k ++ ) {
    const a = vi( k ), b = vi( k - ( k % 3 ) + ( ( k % 3 ) + 1 ) % 3 );
    const s = fill[ Math.min( a, b ) ] ++;
    hi[ s ] = Math.max( a, b ); face[ s ] = ( k / 3 ) | 0;
  }
  // crease edges: lo, hi, face 1, face 2 (face 2 = face 1 on a border edge)
  const eLo = [], eHi = [], eF1 = [], eF2 = [];
  const used = new Uint8Array( nt * 3 );
  for ( let v = 0; v < nv; v ++ ) {
    for ( let j = start[ v ]; j < start[ v + 1 ]; j ++ ) {
      if ( used[ j ] ) continue;
      let pair = - 1;
      for ( let k = j + 1; k < start[ v + 1 ]; k ++ ) if ( ! used[ k ] && hi[ k ] === hi[ j ] ) { pair = k; break; }
      const f1 = face[ j ];
      let f2 = f1;
      if ( pair >= 0 ) {
        used[ pair ] = 1;
        f2 = face[ pair ];
        const d = fn[ f1 * 3 ] * fn[ f2 * 3 ] + fn[ f1 * 3 + 1 ] * fn[ f2 * 3 + 1 ] + fn[ f1 * 3 + 2 ] * fn[ f2 * 3 + 2 ];
        if ( d >= cosT ) continue;
        if ( d >= cosC ) {
          // a valley (the third corner of the second face lies above the first face) needs the
          // larger angle: valleys between a bone's processes are mostly gentle, and the
          // borders with other bones have their own suture lines
          const a = v * 3, f = f2 * 3;
          let c = a;
          for ( let q = 0; q < 3; q ++ ) { const w = vi( f + q ); if ( w !== v && w !== hi[ j ] ) c = w * 3; }
          const up = fn[ f1 * 3 ] * ( pos[ c ] - pos[ a ] ) + fn[ f1 * 3 + 1 ] * ( pos[ c + 1 ] - pos[ a + 1 ] ) + fn[ f1 * 3 + 2 ] * ( pos[ c + 2 ] - pos[ a + 2 ] );
          if ( up > 0 ) continue;
        }
      }      eLo.push( v ); eHi.push( hi[ j ] ); eF1.push( f1 ); eF2.push( f2 );
    }
  }
  // runs: crease edges joined at shared vertices; a run shorter than minRun is dropped
  const ne = eLo.length;
  const parent = new Int32Array( nv ).fill( - 1 );
  const find = ( x ) => { while ( parent[ x ] >= 0 && parent[ parent[ x ] ] >= 0 ) { parent[ x ] = parent[ parent[ x ] ]; x = parent[ x ]; } return parent[ x ] >= 0 ? parent[ x ] : x; };
  for ( let e = 0; e < ne; e ++ ) {
    const ra = find( eLo[ e ] ), rb = find( eHi[ e ] );
    if ( ra !== rb ) parent[ rb ] = ra;
  }
  const len = new Float32Array( ne );
  const runLen = new Map();
  for ( let e = 0; e < ne; e ++ ) {
    const a = eLo[ e ] * 3, b = eHi[ e ] * 3;
    len[ e ] = Math.hypot( pos[ b ] - pos[ a ], pos[ b + 1 ] - pos[ a + 1 ], pos[ b + 2 ] - pos[ a + 2 ] );
    const r = find( eLo[ e ] );
    runLen.set( r, ( runLen.get( r ) || 0 ) + len[ e ] );
  }
  const keep = [];
  for ( let e = 0; e < ne; e ++ ) if ( runLen.get( find( eLo[ e ] ) ) >= minRun ) keep.push( e );
  const n = keep.length;
  const A = new Float32Array( n * 3 ), B = new Float32Array( n * 3 ), N1 = new Float32Array( n * 3 ), N2 = new Float32Array( n * 3 );
  keep.forEach( ( e, i ) => {
    for ( let c = 0; c < 3; c ++ ) {
      A[ i * 3 + c ] = pos[ eLo[ e ] * 3 + c ];
      B[ i * 3 + c ] = pos[ eHi[ e ] * 3 + c ];
      N1[ i * 3 + c ] = fn[ eF1[ e ] * 3 + c ];
      N2[ i * 3 + c ] = fn[ eF2[ e ] * 3 + c ];
    }
  } );
  return { n, a: A, b: B, n1: N1, n2: N2 };
}

// ---- the lines of the whole skull ---------------------------------------------------------------

const SLICE_MS = 6; // longest piece of work in one go while the lines of a level are found
const QUAD = [ 0, - 1, 0, 0, 1, 0, 1, - 1, 0, 1, 1, 0 ]; // x: 0 at a, 1 at b; y: across

export class InnerLines {

  // viewer: the Viewer (its parts, root, scene, level and kept levels are read, never changed)
  constructor( viewer ) {
    this.viewer = viewer;
    this.ids = [ ...viewer.parts.keys() ];
    this.slot = new Map( this.ids.map( ( id, i ) => [ id, i ] ) );
    this.parts = [ ...viewer.parts.values() ]; // (by the slot, too: every picture asks all of them)
    this.deg = CREASE_DEG;
    this.minRun = MIN_RUN;
    this.levels = new Map(); // level -> { geom, src: part geometries it was found on }
    this.facts = {}; // level -> { edges, ms (time spent finding them), bytes }
    this._job = null; // the level being worked on: { level, src, i, found, ms }
    this._timer = 0;
    this._keptN = 0;
    const rows = 4 * Math.max( 1, Math.ceil( this.ids.length / PART_COLS ) );
    this.table = new THREE.DataTexture( new Float32Array( PART_COLS * rows * 4 ), PART_COLS, rows, THREE.RGBAFormat, THREE.FloatType );
    this.table.needsUpdate = true;
    this.material = new THREE.ShaderMaterial( {
      name: 'innerlines',
      vertexShader: LINE_VERT,
      fragmentShader: LINE_FRAG,
      defines: { PART_COLS, DRAWN: '1.0' },
      depthWrite: false,
      ...FADES,
      // These quads are built in screen space, so their winding stays fixed when a model mirrors.
      side: viewer.ghostModel ? THREE.DoubleSide : THREE.FrontSide,
      uniforms: {
        uPart: { value: this.table },
        uViewport: shared.uViewport, uNearer: shared.uNearer,
        uLineW: { value: 1.1 },
        uPull: { value: 0.0015 },
      },
    } );
    this.mesh = new THREE.Mesh( new THREE.InstancedBufferGeometry(), this.material );
    this.mesh.frustumCulled = false;
    this.mesh.raycast = () => {};
    this.mesh.renderOrder = 2; // after the surfaces and the outline hulls
    this.mesh.matrixAutoUpdate = false;
    this.mesh.visible = false;
    viewer.root.add( this.mesh );
    // Named anatomy lines (the linea aspera, the soleal line...): polylines from a data file, the
    // same for every level, laid on the level's surface when its search trees are ready and
    // drawn like the crease lines, a little heavier. A smooth model has no crease there to find.
    this.named = null;      // part id -> [ polyline (array of [ x, y, z ]) ]
    this.namedFor = null;   // the part geometries the lines were laid on
    this.namedFacts = null;
    this.namedMaterial = this.material.clone();
    for ( const k of [ 'uPart', 'uViewport', 'uNearer' ] ) this.namedMaterial.uniforms[ k ] = this.material.uniforms[ k ];
    this.namedMaterial.uniforms.uLineW.value = 1.6;
    this.namedMaterial.uniforms.uPull.value = 0.002;
    this.namedMesh = new THREE.Mesh( new THREE.InstancedBufferGeometry(), this.namedMaterial );
    this.namedMesh.frustumCulled = false;
    this.namedMesh.raycast = () => {};
    this.namedMesh.renderOrder = 2;
    this.namedMesh.matrixAutoUpdate = false;
    this.namedMesh.visible = false;
    viewer.root.add( this.namedMesh );
    this._posed = null;     // a Play's own lines, in poses (forPlay)
    // (the programs of both: made while the page rests. From far off no line is drawn, see sync: the first look from close
    // by would wait for the one, the first Play for the other)
    const end = [ Float32Array, 3, false, 'each' ], face = [ Int8Array, 3, true, 'each' ], like = { aA: end, aB: end, aN1: face, aN2: face, aPart: [ Uint16Array, 1, false, 'each' ] };
    viewer.ahead?.add( this.material, like, true );
    if ( viewer.section.motionsUrl ) viewer.ahead?.add( this.posedMaterial(), { ...like, aA1: end, aA2: end, aA3: end, aB1: end, aB2: end, aB3: end }, true );
    // baked lines: part id -> { n, a, b, n1, n2 } (the detailed model's crease edges)
    this.baked = null;
    const bakedUrl = viewer.section.bakedLinesUrl;
    if ( bakedUrl ) readJson( bakedUrl ).then( ( d ) => {
      if ( ! d || ! Array.isArray( d.parts ) ) return;
      const out = new Map();
      const lines = ( edges ) => {
        const n = edges.length, a = new Float32Array( n * 3 ), b = new Float32Array( n * 3 ), n1 = new Float32Array( n * 3 ), n2 = new Float32Array( n * 3 );
        edges.forEach( ( e, i ) => { a.set( e.slice( 0, 3 ), i * 3 ); b.set( e.slice( 3, 6 ), i * 3 ); n1.set( e.slice( 6, 9 ), i * 3 ); n2.set( e.slice( 9, 12 ), i * 3 ); } );
        return { n, a, b, n1, n2 };
      };
      for ( const p of d.parts ) {
        if ( ! this.slot.has( p.id ) || out.has( p.id ) || ! Array.isArray( p.edges ) ) continue;
        // (a tendon's edge has a 13th number: 1 = drawn on the medium level, 2 = on the low one, 3 = on both)
        const own = p.edges[ 0 ]?.length > 12 && [ 1, 2 ].map( ( bit ) => lines( p.edges.filter( ( e ) => e[ 12 ] & bit ) ) );
        out.set( p.id, own ? { medium: own[ 0 ], low: own[ 1 ] } : lines( p.edges ) );
      }
      this.baked = out;
      this.rebuild();
    } ).catch( () => {} );
    const url = viewer.section.namedLinesUrl;
    if ( url ) readJson( url ).then( ( d ) => {   // (a region with members: the list of its members' files, joined)
      if ( ! d || ! Array.isArray( d.lines ) ) return;
      const by = new Map();
      for ( const l of d.lines ) if ( this.slot.has( l.part ) && Array.isArray( l.points ) && l.points.length > 1 ) ( by.get( l.part ) || by.set( l.part, [] ).get( l.part ) ).push( l.points );
      this.named = by;
      viewer.requestRender();
    } ).catch( () => {} );
    // baked lines laid before the search trees were there are laid again as soon as the trees are built
    // (2026-12-22: only a drawn frame noticed it, see sync, and a view at rest draws none)
    viewer.on( 'trees', () => { if ( this.levels.get( viewer.level )?.raw ) this._schedule( 0 ); } );
    // before each frame is put together (after the world matrices, before the draw list): the
    // lines, and the look values that follow what is shown (see frameLook)
    const prev = viewer.scene.onBeforeRender;
    viewer.scene.onBeforeRender = ( ...args ) => { prev.apply( viewer.scene, args ); frameLook( viewer ); this.sync( args[ 2 ] ); };
  }

  // the part geometries of a level (slot -> geometry, null where the part is not in it)
  _src( level ) {
    const v = this.viewer, set = level !== v.level ? v.kept?.get( level ) : v.near ? v._set.base : null;
    return this.ids.map( ( id ) => ( set ? set.geoms.get( id ) || null : level === v.level ? this._shape( id ) : null ) );
  }
  // a part's shape in the level on screen
  _shape( id ) { const v = this.viewer, p = v.parts.get( id ); return p.mesh && ! p.missing && v.ownShape( id ) ? p.mesh.geometry : null; }

  _ready( level, src ) {
    const L = this.levels.get( level );
    if ( L && L.raw && this._treesIn( level ) ) return false;
    return !! L && L.src.length === src.length && L.src.every( ( g, i ) => g === src[ i ] );
  }

  // The baked lines of the part a job is at, or null. (A tooth on the detailed level keeps its own creases: there the
  // on-screen pass of edge-ink.js draws its grooves too, as before; the baked ones are for the light levels. A tendon
  // on that level finds the same lines itself, without waiting for its search tree)
  _bakedOf( { level, i } ) {
    const { material } = this.viewer.parts.get( this.ids[ i ] ).def;
    const b = this.baked && ! ( level === 'full' && ( material === 'tooth' || material === 'muscle' ) ) && this.baked.get( this.ids[ i ] );
    return b && ( b[ level ] || b );
  }

  // every part with baked lines has its search tree on this level
  _treesIn( level ) {
    if ( ! this.baked ) return true;
    return this._src( level ).every( ( g, i ) => ! g || ! this._bakedOf( { level, i } )?.n || !! g.boundsTree );
  }

  // Find the lines of the level on screen (then of the other levels in memory) in small slices,
  // only while nothing moves; the lines appear when their level is complete.
  _schedule( delay = 0 ) {
    if ( this._timer ) return;
    this._timer = setTimeout( () => { this._timer = 0; this._work(); }, delay );
  }

  _work() {
    const v = this.viewer;
    if ( v.moving || v.suspended ) { this._schedule( 150 ); return; }
    if ( ! this._job ) {
      const names = [ v.level, ...( v.kept ? v.kept.keys() : [] ) ].filter( Boolean );
      const level = names.find( ( name ) => ! this._ready( name, this._src( name ) ) );
      if ( ! level ) { if ( v.near && ! this._mix( v._set ) ) this._schedule( 400 ); return; }
      this._job = { level, src: this._src( level ), i: 0, found: [], ms: 0, raw: false };
    }
    const job = this._job, t0 = performance.now(), had = this.levels.get( job.level );
    const [ deg, cos ] = [ this.deg, ( x ) => Math.cos( x * Math.PI / 180 ) ];
    while ( job.i < this.ids.length && performance.now() - t0 < SLICE_MS ) {
      let g = job.src[ job.i ];
      // (some more files of a level: the lines that were found on the others stay)
      if ( g && had && ! had.raw && had.src[ job.i ] === g && ! this._played() ) { job.found.push( [ job.i, this._linesOf( had, job.i ) ] ); job.i ++; continue; }
      // (2026-12-18) a muscle the motion has bent: its lines are found on its resting shape (js/muscle_motion.js
      // keeps it), else they were bent a second time and ink marks stayed behind
      const rest = g && v._motionRest?.get( g );
      if ( rest ) {
        const r = new THREE.BufferGeometry(), tree = g.boundsTree;
        r.setAttribute( 'position', new THREE.BufferAttribute( rest.pos, 3 ) );
        if ( rest.nrm ) r.setAttribute( 'normal', new THREE.BufferAttribute( rest.nrm, 3 ) );
        if ( g.index ) r.setIndex( g.index );
        // (a tendon's baked lines are laid on that shape at once, with a tree of its own)
        if ( tree && this._bakedOf( job ) && v.parts.get( this.ids[ job.i ] ).def.material === 'muscle' ) r.boundsTree = new MeshBVH( r, { indirect: true } );
        g = r;
      } else if ( g?.userData.bent && g.userData.restPos ) {
        // (a sheet of cartilage that stands apart with its bones, js/riders.js: likewise; its baked lines are laid on
        // that shape at once, with a tree of its own, and go with the bones once they are on screen, see sync)
        const r = new THREE.BufferGeometry();
        r.setAttribute( 'position', new THREE.BufferAttribute( g.userData.restPos, 3 ) );
        if ( g.getAttribute( 'normal' ) ) r.setAttribute( 'normal', g.getAttribute( 'normal' ) );
        if ( g.index ) r.setIndex( g.index );
        if ( g.boundsTree ) r.boundsTree = new MeshBVH( r, { indirect: true } );
        g = r;
      }
      if ( g && g.getAttribute( 'position' ) ) {
        const [ ridge, valley ] = ( deg[ v.parts.get( this.ids[ job.i ] ).def.material ] || deg.bone )[ job.level ] || deg.bone.medium;
        const { material, no_lines: plain } = v.parts.get( this.ids[ job.i ] ).def;   // (no_lines: a sheet or a slip without a fold of its own, manifest)
        // (a muscle with a belly takes none; the page does not wait for its search tree then)
        const none = plain || SMOOTH.has( material ) || ( material === 'muscle' && fleshy( job.src[ job.i ] ) );   // (the resting shape of a Play has no colours)
        const baked = ! none && this._bakedOf( job );
        if ( baked?.n && rest && ! g.boundsTree ) { this._job = null; this._schedule( 400 ); return; } // (laid on the surface: after the motion)
        if ( baked?.n && ! g.boundsTree ) job.raw = true; // laid again once the part's search tree is there
        job.found.push( [ job.i, none ? NO_LINES : baked ? layBaked( baked, g, material === 'muscle' ) : findCreases( g, cos( ridge ), cos( valley ), material === 'muscle' ? MIN_RUN_MUSCLE : this.minRun[ job.level ] ?? MIN_RUN.medium ) ] );
      }
      job.i ++;
    }
    job.ms += performance.now() - t0;
    if ( job.i < this.ids.length ) { this._schedule( 0 ); return; }
    this._job = null;
    // the level was replaced meanwhile (forgotten and loaded again): start it over
    const now = this._src( job.level );
    if ( job.src.some( ( g, i ) => g !== now[ i ] ) ) { this._schedule( 0 ); return; }
    const t1 = performance.now();
    const geom = merge( job.found );
    this.levels.get( job.level )?.geom.dispose();
    this.levels.set( job.level, { geom, src: job.src, raw: job.raw } );
    const edges = geom.instanceCount;
    this.facts[ job.level ] = { edges, ms: Math.round( job.ms + performance.now() - t1 ), bytes: edges * BYTES_PER_EDGE };
    if ( job.level === v.level ) v.requestRender();
    this._schedule( 0 );
  }

  // (a Play has moved ends of the lines on screen: they cannot be taken over into another list now)
  _played() { const v = this.viewer; return !! ( v._motionParts?.size || v._motionLines ); }
  // A part's lines out of a level's list, as they lie on its resting shape (on screen those of a sheet of cartilage whose bones stand
  // apart go with them: js/riders.js keeps how they lay)
  _linesOf( L, i ) {
    const c = linesOf( L, i ), on = this.viewer.riders?.ink, rest = on?.g === L.geom ? on.rest.get( this.ids[ i ] ) : null;
    return rest ? { ...c, a: rest[ 1 ], b: rest[ 2 ] } : c;
  }

  // The lines of a mixed set (viewer.lay: some parts in the shapes of a finer level), in one list as a level's: each part's from the level
  // that its shape is of. They stay with the set (lines). False: not yet
  _mix( set ) {
    if ( set.lines ) return true;
    const src = this.ids.map( ( id ) => set.geoms.get( id ) || null );
    const [ fine, whole ] = [ set.near, set.base ].map( ( s ) => { const L = this.levels.get( s.name ); return L && ! L.raw && s.geoms.size && this.ids.every( ( id, i ) => L.src[ i ] === ( s.geoms.get( id ) || null ) ) ? L : null; } );
    if ( ! fine || ! whole || this._played() ) { this._schedule( 0 ); return false; }
    // (a tooth's grooves: on the detailed level the screen pass draws them, edge-ink.js, and that goes by the level's name; here they are the baked ones, as on the light levels)
    const grooves = ( id ) => this.viewer.parts.get( id ).def.material === 'tooth' && this.baked?.get( id ) || null;
    const t0 = performance.now(), geom = merge( src.map( ( g, i ) => [ i, ! g ? NO_LINES : g !== fine.src[ i ] ? this._linesOf( whole, i ) : grooves( this.ids[ i ] ) || this._linesOf( fine, i ) ] ) );
    set.lines = { geom, src, raw: false };
    this.facts.mixed = { edges: geom.instanceCount, ms: Math.round( performance.now() - t0 ), bytes: geom.instanceCount * BYTES_PER_EDGE };
    if ( this.viewer._set === set ) this.viewer.requestRender();
    return true;
  }
  // All lines of a set that comes on screen next, made ahead. False: not yet
  ready( set ) {
    if ( ! this._mix( set ) ) return false;
    if ( ! this.named || this._namedOn( this.namedFor, set.geoms ) || this._namedOn( this._namedNext?.src, set.geoms ) ) return true;
    this._namedNext?.geom.dispose();
    this._namedNext = this._laid( set.geoms );
    return !! this._namedNext;
  }

  // Lay the named lines on the surfaces of the level on screen: every 2.5 mm a point, moved to the
  // nearest point of the part's surface (its search tree), with that face's normal (a line is
  // drawn only where the surface under it turns to the camera). Waits for the trees.
  _layNamed() {
    const v = this.viewer;
    if ( ! this.named ) return;
    const later = () => { if ( ! this._namedTimer ) this._namedTimer = setTimeout( () => { this._namedTimer = 0; this._layNamed(); }, 400 ); };
    if ( v.moving || v.suspended || v._motionParts ) { later(); return; } // (not on a bent muscle)
    const t0 = performance.now(), L = this._laid();
    if ( ! L ) { later(); return; } // not yet: the trees are built after the first frames
    this._showNamed( L, Math.round( performance.now() - t0 ) );
    v.requestRender();
  }
  _showNamed( { geom, src, edges }, ms = 0 ) {
    if ( this._namedNext?.geom !== this.namedMesh.geometry ) this.namedMesh.geometry.dispose();
    this.namedMesh.geometry = geom;
    this.namedFor = src;
    this.namedFacts = { level: this.viewer.level, edges, ms };
  }
  // the named lines on these shapes (none given: on those on screen); null: a search tree is missing
  _laid( geoms = null ) {
    const v = this.viewer, src = [], found = [];
    for ( const [ id ] of this.named ) {
      const p = v.parts.get( id ), g = geoms ? geoms.get( id ) || null : p && p.mesh && ! p.missing ? p.mesh.geometry : null;
      if ( g && ! g.boundsTree ) return null;
      src.push( g );
    }
    const STEP = 0.0025, FAR = 0.004;
    const q = new THREE.Vector3(), hit = { point: new THREE.Vector3(), distance: 0, faceIndex: - 1 };
    const a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3(), n = new THREE.Vector3();
    let k = 0, edges = 0;
    for ( const [ id, lines ] of this.named ) {
      const g = src[ k ++ ];
      if ( ! g ) continue;
      const P = g.getAttribute( 'position' ), ix = g.index, A = [], B = [], N1 = [], N2 = [];
      for ( const pts of lines ) {
        let prev = null;
        for ( let i = 0; i + 1 < pts.length; i ++ ) {
          a.fromArray( pts[ i ] ); b.fromArray( pts[ i + 1 ] );
          const steps = Math.max( 1, Math.ceil( a.distanceTo( b ) / STEP ) );
          for ( let s = i ? 1 : 0; s <= steps; s ++ ) {
            q.lerpVectors( a, b, s / steps );
            const h = g.boundsTree.closestPointToPoint( q, hit );
            if ( ! h || h.distance > FAR || h.faceIndex < 0 ) { prev = null; continue; }
            const f = h.faceIndex * 3, i0 = ix ? ix.getX( f ) : f, i1 = ix ? ix.getX( f + 1 ) : f + 1, i2 = ix ? ix.getX( f + 2 ) : f + 2;
            n.fromBufferAttribute( P, i1 ).sub( c.fromBufferAttribute( P, i0 ) ).cross( q.fromBufferAttribute( P, i2 ).sub( c ) ).normalize();
            const cur = [ h.point.x, h.point.y, h.point.z, n.x, n.y, n.z ];
            if ( prev ) { A.push( prev[ 0 ], prev[ 1 ], prev[ 2 ] ); B.push( cur[ 0 ], cur[ 1 ], cur[ 2 ] ); N1.push( prev[ 3 ], prev[ 4 ], prev[ 5 ] ); N2.push( cur[ 3 ], cur[ 4 ], cur[ 5 ] ); }
            prev = cur;
          }
        }
      }
      const m = A.length / 3;
      edges += m;
      found.push( [ this.slot.get( id ), { n: m, a: A, b: B, n1: N1, n2: N2 } ] );
    }
    return { geom: merge( found ), src, edges };
  }

  // (src: the shapes that named lines were laid on) are those the shapes on screen, or the ones given?
  _namedOn( src, geoms = null ) {
    if ( ! this.named || ! src ) return false;
    let k = 0;
    for ( const [ id ] of this.named ) {
      const p = this.viewer.parts.get( id ), g = geoms ? geoms.get( id ) || null : p && p.mesh && ! p.missing ? p.mesh.geometry : null;
      if ( src[ k ++ ] !== g ) return false;
    }
    return true;
  }
  _namedReady() {
    if ( this._namedOn( this.namedFor ) ) return true;
    // (laid ahead, or on screen before: a finer level's shapes come and go)
    const next = this._namedNext;
    if ( ! next || ! this._namedOn( next.src ) ) return false;
    this._namedNext = this.namedFor && this.viewer.opts.keepLevels ? { geom: this.namedMesh.geometry, src: this.namedFor, edges: this.namedFacts?.edges } : null;
    this._showNamed( next );
    return true;
  }

  // forget every level's lines (after a change of the crease angles); they are found again
  rebuild() {
    const S = this.viewer._set;
    for ( const L of [ ...this.levels.values(), ...( S?.lines ? [ S.lines ] : [] ) ] ) L.geom.dispose();
    this.levels.clear();
    if ( S ) S.lines = null;
    this._job = null;
    this.viewer.requestRender();
  }

  // Each picture that shows lines: the lines of the level on screen (when found), and each part's offset,
  // are the lines on screen those that stay: found with the search trees there, and of the very shapes on screen (js/viewer.js lay: some in full detail)?
  get settled() {
    const v = this.viewer, L = v.near ? v._set.lines : this.levels.get( v.level );
    return !! L && ! L.raw && ! this._job && this.mesh.geometry === L.geom;
  }

  // visibility and ink. A part's lines are drawn exactly when its outline hull is drawn (so the
  // Outlines setting, a hidden part and the fallback look need nothing here). Where the camera is so far off that no line
  // of any part would show (js/far.js), nothing is drawn.
  sync( camera = this.viewer.camera ) {
    if ( ! camera.layers.test( this.mesh.layers ) ) return;   // (the outlines' map: it has no lines)
    const v = this.viewer;
    // a level newly kept in memory: its lines are found while nothing moves, before it is shown
    const keptN = v.keptCount || 0;
    if ( keptN !== this._keptN ) { this._keptN = keptN; this._schedule( 0 ); }
    const near = v.near, L = near ? v._set.lines : v.level && this.levels.get( v.level );
    // (only the view has changed since the last picture: the parts are what they were, js/together.js)
    const same = !! v._order && v._order === this._of && L === this._ofL;
    const ready = same || !! L && ( !! near || this._fits( L.src ) );
    this._of = ready ? v._order : null; this._ofL = L;
    if ( ! same ) { this._told = false; this._balls = null; }
    // the named lines: laid again when the level on screen changed (not while anything moves)
    const namedOk = this._namedReady();
    if ( this.named && ! namedOk && ! this._namedTimer ) this._namedTimer = setTimeout( () => { this._namedTimer = 0; this._layNamed(); }, 60 );
    this.namedMesh.visible = false;
    if ( ! ready ) {
      this.mesh.visible = false;
      if ( v.level ) this._schedule( 0 );
      return;
    }
    // baked lines laid before the search trees were there: laid again (the old ones stay meanwhile)
    if ( L.raw && this._treesIn( v.level ) ) this._schedule( 0 );
    if ( this.mesh.geometry !== L.geom ) {
      this.mesh.geometry = L.geom;
      v._motionRelines?.(); // (lines found on resting shapes during a motion: bent with the muscles once on screen)
      v.riders?.lines();
      v.emit( 'lines' );
    }
    // (a Play that the graphics chip puts together: the lines on what bends have their own meshes)
    const keys = v._motionPoses || null, inPoses = keys ? keys.groups.bent : null;
    const any = this._closeBy( camera, inPoses, same );
    if ( any && ! this._told ) { this._tell( inPoses, keys ? null : v._motionLines ); this._told = true; }
    this.mesh.visible = any;
    this.namedMesh.visible = any && namedOk;
    const P = keys && any ? this.forPlay( keys ) : this._posed;
    if ( P ) P.meshes.forEach( ( m, i ) => { m.visible = !! keys && any && m.userData.n > 0 && ( ! i || namedOk ); if ( m.visible ) m.geometry = P.frameOf( i, keys.now ); } );
  }

  // Do the parts on screen have the very shapes that these lines were found on? (Asked for every picture: most have, seen at once)
  _fits( src ) {
    const { parts, ids } = this;
    for ( let i = 0; i < parts.length; i ++ ) {
      const p = parts[ i ];
      if ( ( p.mesh && ! p.missing ? p.mesh.geometry : null ) !== src[ i ] && this._shape( ids[ i ] ) !== src[ i ] ) return false;
    }
    return true;
  }

  // Is any part with lines so close to the camera that one of them shows? (One that a Play bends may be anywhere: its lines look for themselves.)
  // While only the view changes: asked of the balls round the parts, side by side
  _closeBy( camera, inPoses, same ) {
    const far = reach( camera, shared.uViewport.value.y ), c = camera.matrixWorldInverse.elements, a = c[ 2 ], b = c[ 6 ], d = c[ 10 ], z0 = c[ 14 ], { parts, ids } = this;
    if ( same && this._balls ) {
      const B = this._balls;
      for ( let i = 0; i < B.length; i += 4 ) if ( - ( a * B[ i ] + b * B[ i + 1 ] + d * B[ i + 2 ] + z0 ) - B[ i + 3 ] < far ) return true;
      return false;
    }
    const balls = [];
    for ( let i = 0; i < parts.length; i ++ ) {
      const { mesh, hullMesh } = parts[ i ];
      if ( ! hullMesh || ! hullMesh.visible || ! mesh.visible ) continue;
      if ( inPoses !== null && inPoses.has( ids[ i ] ) ) return true;
      const g = mesh.geometry, { center, radius } = g.boundingSphere || ( g.computeBoundingSphere(), g.boundingSphere ), { x, y, z } = _q.copy( center ).applyMatrix4( mesh.matrixWorld ), r = radius * 1.1 + 0.03;
      if ( ! same && - ( a * x + b * y + d * z + z0 ) - r < far ) return true;
      balls.push( x, y, z, r );
    }
    if ( ! same ) return false;
    this._balls = new Float64Array( balls );
    return this._closeBy( camera, inPoses, true );
  }

  // The table of the parts for the graphics chip: which of them have lines now, where each stands, its ink. moved: the parts whose lines
  // js/muscle_motion.js moves point by point. (It goes to the chip again only when something in it changed)
  _tell( inPoses, moved ) {
    const table = this.table.image.data, { parts, ids } = this, ROW = PART_COLS * 4;
    let changed = false;
    for ( let i = 0; i < parts.length; i ++ ) {
      const p = parts[ i ], h = p.hullMesh, at = ( Math.floor( i / PART_COLS ) * 4 * PART_COLS + i % PART_COLS ) * 4, last = at + 3 * ROW;
      const on = ! h || ! h.visible || ! p.mesh.visible ? 0 : inPoses !== null && inPoses.has( ids[ i ] ) ? 2 : 1;
      if ( table[ last + 3 ] !== on ) { table[ last + 3 ] = on; changed = true; }
      if ( on === 0 ) continue;
      // the part's place (Spread apart, a bone's turn), by rows; and the outline's ink: the part's own, also on the selected part (its blue
      // outline is a separate mesh, see viewer.js selLine)
      const e = moved && moved.has( ids[ i ] ) ? STILL : h.matrix.elements, ink = p.hullMat.uniforms.uColor.value;
      let same = table[ last ] === Math.fround( ink.r ) && table[ last + 1 ] === Math.fround( ink.g ) && table[ last + 2 ] === Math.fround( ink.b );
      for ( let r = 0; same && r < 3; r ++ ) { const t = at + r * ROW; same = table[ t ] === Math.fround( e[ r ] ) && table[ t + 1 ] === Math.fround( e[ 4 + r ] ) && table[ t + 2 ] === Math.fround( e[ 8 + r ] ) && table[ t + 3 ] === Math.fround( e[ 12 + r ] ); }
      if ( same ) continue;
      for ( let r = 0; r < 3; r ++ ) for ( let c = 0; c < 4; c ++ ) table[ at + r * ROW + c ] = e[ c * 4 + r ];
      table[ last ] = ink.r; table[ last + 1 ] = ink.g; table[ last + 2 ] = ink.b;
      changed = true;
    }
    if ( changed ) { this.table.needsUpdate = true; this.viewer.renderer.initTexture( this.table ); }   // (now, before anything of this picture is drawn: in the middle of it the chip would have to stop for it)
  }

  // The lines on what a Play bends (js/play_poses.js runs), in poses: two small meshes, the creases and the named lines, with the
  // ends of every line at every pose. Made once for a Play, ahead of it (js/motion_ui.js).
  forPlay( keys ) {
    if ( this._posed?.runs === keys.runs ) return this._posed;
    this.dropPlay();
    const runs = [ ...keys.runs.values() ], attribute = ( a, n = 3, normalized = false ) => new THREE.InstancedBufferAttribute( a, n, normalized );
    const quad = new THREE.Float32BufferAttribute( QUAD, 3 ), made = [];
    const meshes = [ this.mesh, this.namedMesh ].map( ( own, i ) => {
      const list = runs.filter( ( r ) => r.named === ( i === 1 ) ), n = list.reduce( ( s, r ) => s + r.n, 0 ), from = own.geometry;
      const all = ( Kind, put ) => { const a = new Kind( n * 3 ); let at = 0; for ( const r of list ) { a.set( put( r ), at * 3 ); at += r.n; } return attribute( a, 3, Kind === Int8Array ); };
      const poses = [ 0, 1 ].map( ( j ) => Array.from( { length: keys.n }, ( _, k ) => ( n ? all( Float32Array, ( r ) => r.P[ j ][ k ] ) : null ) ) );
      const slots = new Uint16Array( n ); let at = 0; for ( const r of list ) { slots.fill( r.slot, at, at + r.n ); at += r.n; }
      const same = n ? { aN1: all( Int8Array, ( r ) => from.getAttribute( 'aN1' ).array.subarray( r.start * 3, ( r.start + r.n ) * 3 ) ), aN2: all( Int8Array, ( r ) => from.getAttribute( 'aN2' ).array.subarray( r.start * 3, ( r.start + r.n ) * 3 ) ), aPart: attribute( slots, 1 ) } : {};
      const geometry = ( A, B ) => {
        const g = new THREE.InstancedBufferGeometry();
        g.setAttribute( 'position', quad ); g.setIndex( [ 0, 2, 1, 1, 2, 3 ] );
        for ( const [ name, a ] of Object.entries( { ...same, aA: A[ 0 ], aA1: A[ 1 ], aA2: A[ 2 ], aA3: A[ 3 ], aB: B[ 0 ], aB1: B[ 1 ], aB2: B[ 2 ], aB3: B[ 3 ] } ) ) g.setAttribute( name, a );
        g.instanceCount = n;
        return g;
      };
      const frames = n ? Array.from( { length: keys.n - 3 }, ( _, k ) => geometry( poses[ 0 ].slice( k, k + 4 ), poses[ 1 ].slice( k, k + 4 ) ) ) : [];
      let held = null, heldOf = null;   // (where the movement stands still)
      const heldAt = ( H ) => {
        if ( heldOf === H ) return held;
        heldOf = H;
        held?.dispose();
        const at = [ 0, 1 ].map( ( j ) => all( Float32Array, ( r ) => H.runs.get( r.ends )?.[ j ] || r.ends[ j ] ) );
        return ( held = geometry( [ at[ 0 ], ...poses[ 0 ].slice( 0, 3 ) ], [ at[ 1 ], ...poses[ 1 ].slice( 0, 3 ) ] ) );
      };
      made.push( { frames, heldAt, drop: () => { for ( const g of [ ...frames, held ] ) g?.dispose(); } } );
      const m = new THREE.Mesh( frames[ 0 ] || new THREE.InstancedBufferGeometry(), this.posedMaterial( i === 1 ) );
      m.frustumCulled = m.matrixAutoUpdate = m.visible = false;
      m.raycast = () => {};
      m.renderOrder = own.renderOrder;
      m.userData.n = n;
      this.viewer.root.add( m );
      return m;
    } );
    return ( this._posed = { runs: keys.runs, meshes, frameOf: ( i, at ) => ( at.parts ? made[ i ].heldAt( at ) : made[ i ].frames[ at.k ] ), drop: () => { for ( const q of made ) q.drop(); } } );
  }
  dropPlay() {
    for ( const m of this._posed?.meshes || [] ) m.removeFromParent();
    this._posed?.drop();
    this._posed = null;
  }

  posedMaterial( named = false ) {
    return ( this._posedMats ||= [ this.material, this.namedMaterial ].map( ( like ) => {
      const m = like.clone();
      m.name = 'innerlines-posed';
      m.vertexShader = LINE_VERT_POSED;
      m.defines = { ...like.defines, DRAWN: '2.0' };
      m.uniforms = { ...like.uniforms, uPose: POSE };
      return m;
    } ) )[ named ? 1 : 0 ];
  }
}
const STILL = new THREE.Matrix4().elements;

// A part's baked lines laid on a level's surface: each end moved to the nearest point of the part
// (its search tree; without one yet, as baked). Ends further than 4 mm from it stay as baked; with `near` such a line
// is left out (a tendon's thin slip that this level does not have: its lines hung in the air).
const _q = new THREE.Vector3(), _hit = { point: new THREE.Vector3(), distance: 0, faceIndex: - 1 };
function layBaked( baked, g, near ) {
  const tree = g.boundsTree;
  if ( ! tree ) return baked;
  const a = baked.a.slice(), b = baked.b.slice(), off = near ? new Set() : null;
  for ( const arr of [ a, b ] ) for ( let k = 0; k < baked.n; k ++ ) {
    _q.fromArray( arr, k * 3 );
    const h = tree.closestPointToPoint( _q, _hit );
    if ( h && h.distance < 0.004 ) h.point.toArray( arr, k * 3 ); else off?.add( k );
  }
  if ( ! off?.size ) return { n: baked.n, a, b, n1: baked.n1, n2: baked.n2 };
  const on = ( arr ) => arr.filter( ( _, i ) => ! off.has( ( i / 3 ) | 0 ) );
  return { n: baked.n - off.size, a: on( a ), b: on( b ), n1: on( baked.n1 ), n2: on( baked.n2 ) };
}

// a, b: 12 bytes each; the two face normals: 3 bytes each; the part: 2 bytes
const BYTES_PER_EDGE = 32;

// the lines of one part out of a level's list (packed: the normals are bytes already)
function linesOf( L, slot ) {
  if ( ! L.at ) {
    L.at = new Map();
    const S = L.geom.getAttribute( 'aPart' ).array;
    for ( let i = 0; i < S.length; ) { let k = i; while ( k < S.length && S[ k ] === S[ i ] ) k ++; L.at.set( S[ i ], [ i, k ] ); i = k; }
  }
  const run = L.at.get( slot );
  if ( ! run ) return NO_LINES;
  const cut = ( name ) => L.geom.getAttribute( name ).array.subarray( run[ 0 ] * 3, run[ 1 ] * 3 );
  return { n: run[ 1 ] - run[ 0 ], a: cut( 'aA' ), b: cut( 'aB' ), n1: cut( 'aN1' ), n2: cut( 'aN2' ), packed: true };
}

// one instanced geometry from the crease edges of every part ([ slot, creases ] pairs)
// (a part's number takes two bytes. 2026-12-22: in one byte, from the 257th part on a line followed the switch,
// the offset and the motion of another part: in the skull with its nerves and in the whole body the lines of hidden
// ribs and vertebrae hung in the air as loose strokes)
function merge( found ) {
  const n = found.reduce( ( s, [ , c ] ) => s + c.n, 0 );
  const A = new Float32Array( n * 3 ), B = new Float32Array( n * 3 ), N1 = new Int8Array( n * 3 ), N2 = new Int8Array( n * 3 ), S = new Uint16Array( n );
  let at = 0;
  for ( const [ s, c ] of found ) {
    A.set( c.a, at * 3 ); B.set( c.b, at * 3 );
    if ( c.packed ) { N1.set( c.n1, at * 3 ); N2.set( c.n2, at * 3 ); }
    else for ( let i = 0; i < c.n * 3; i ++ ) { N1[ at * 3 + i ] = Math.round( c.n1[ i ] * 127 ); N2[ at * 3 + i ] = Math.round( c.n2[ i ] * 127 ); }
    S.fill( s, at, at + c.n );
    at += c.n;
  }
  const g = new THREE.InstancedBufferGeometry();
  g.setAttribute( 'position', new THREE.Float32BufferAttribute( QUAD, 3 ) );
  g.setIndex( [ 0, 2, 1, 1, 2, 3 ] );
  g.setAttribute( 'aA', new THREE.InstancedBufferAttribute( A, 3 ) );
  g.setAttribute( 'aB', new THREE.InstancedBufferAttribute( B, 3 ) );
  g.setAttribute( 'aN1', new THREE.InstancedBufferAttribute( N1, 3, true ) );
  g.setAttribute( 'aN2', new THREE.InstancedBufferAttribute( N2, 3, true ) );
  g.setAttribute( 'aPart', new THREE.InstancedBufferAttribute( S, 1, false ) );
  g.instanceCount = n;
  return g;
}
