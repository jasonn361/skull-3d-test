// The 3D view: renderer, camera, controls, parts, on-demand drawing, picking.
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { computeBoundsTree, disposeBoundsTree, acceleratedRaycast } from 'three-mesh-bvh';
import { shared, makeCelMaterial, makeHullMaterial, makeXrayMaterial, makeToonMaterial, deriveTones, tones, fadeTones, STYLES, STYLE_DEFAULTS, DEFAULT_STYLE } from './cel-material.js';

THREE.BufferGeometry.prototype.computeBoundsTree = computeBoundsTree;
THREE.BufferGeometry.prototype.disposeBoundsTree = disposeBoundsTree;
THREE.Mesh.prototype.raycast = acceleratedRaycast;

const PI = Math.PI;
const POLE = 0.02;
// The model's face is pitched about 5.3 degrees down. Porion (0, 1.579, -0.004) and
// orbitale (0, 1.5735, 0.055), metres in this file's space, were measured by ray casting
// (the rendered pictures use the same landmarks). All views are built in the
// Frankfurt frame: its "up" is the camera's up, so the skull stands upright on screen
// and turns about its own vertical axis.
const FRANKFURT_FRONT = new THREE.Vector3( 0, 1.5735 - 1.579, 0.055 + 0.004 ).normalize();
const FRANKFURT_UP = new THREE.Vector3( 1, 0, 0 ).cross( FRANKFURT_FRONT ).normalize().negate();
// Camera directions as spherical angles in the Frankfurt frame (theta from anterior
// towards +X, phi from superior). Anterior is +Z, superior +Y, anatomical right -X.
export const VIEWS = {
  // three-quarter view from the front-right, 12 degrees above the Frankfurt horizontal
  home: { theta: - 0.7, phi: PI / 2 - THREE.MathUtils.degToRad( 12 ) },
  front: { theta: 0, phi: PI / 2 },
  back: { theta: PI, phi: PI / 2 },
  right: { theta: - PI / 2, phi: PI / 2 }, // camera on the skull's own right
  left: { theta: PI / 2, phi: PI / 2 },
  top: { theta: PI, phi: POLE }, // from above, face towards the top of the screen
  below: { theta: 0, phi: PI - POLE }, // from below, face towards the top of the screen
};
// Parts that sit inside the skull are best seen from a fixed side.
const PART_VIEW = { sphenoid_bone: 'below', vomer: 'below', palatine_bone_l: 'below', palatine_bone_r: 'below', ethmoid_bone: 'front' };

// Selection: a colour used nowhere in the palette, a strong outline, the rest faded.
// (two flat cyan tones, so its own landmarks and borders stay readable)
const SEL_TONES = tones( '#6FD3F2', '#57C1E5', '#3BA7CF', '#0A4D73', '#0B5A85', '#05466B' );
const SEL_XRAY = '#00C2FF';
const SEL_XRAY_ALPHA = 0.42;
const SEL_OUTLINE = { dark: new THREE.Color( '#FFFFFF' ), light: new THREE.Color( '#00314F' ) };
// While a part is selected the others recede (see fadeTones). On the dark page into a light,
// nearly neutral grey (OKLCH L 0.72, chroma 0.012; the steps between their tones halved), so
// the skull stays light and calm instead of sinking into a muddy grey-brown: natural bone
// becomes about #A8A49D, teeth a little lighter. On the light page the bone is nearly as light
// as the page: there it recedes by losing most of its colour and stepping a little darker
// (about #D9D4CB). In colour by bone every receded part takes the same grey (its natural
// tones), not a darkened copy of its own hue.
const BG_COLOR = { dark: new THREE.Color( '#262D39' ), light: new THREE.Color( '#E7EBF0' ) };
const FADE = { dark: { L: 0.72, ref: 0.92, tk: 0.5, k: 0.5, c: 0.012 }, light: { k: 0.45, dL: - 0.06, c: 0.45 } };

// Natural colouring: warm bone, the shade a little darker and cooler (anime style), a flat
// light mid-tone between them; teeth clean white with a soft warm-grey shade (only in the
// gaps between them).
function naturalTones( material ) {
  if ( material === 'tooth' ) {
    return tones( '#FBF9F3', '#FBF9F3', '#D9D6CC', '#B9B4A8', '#6B6358', '#3A332D' );
  }
  return deriveTones( '#F0E4CB', { shadeL: 0.84, shadeHue: 26, cavityL: 0.47, mid: '#E2D2B6', line: '#5A4636' } );
}
// Colour by bone: every bone's own tones, but one shared neutral cavity tone, so the inside
// of an orbit reads as a hollow and not as a dark green or brown stain.
const CODED_CAVITY = '#4A4250';

// Small parts never take the directional mid-tone (a terminator crawling over a small bone
// while the model turns only distracts); teeth neither (they have their own glint). The nasal
// bones do: their shape normal runs on into that of the maxillae beside them, so without it
// the nose bridge stood out as a stark light patch edged by the bone border.
const NO_MIDTONE = /^(hyoid_bone|lacrimal_bone_[lr])$/;
// Paired bones that meet their partner at the midline: that suture is drawn from the exact
// midline plane (the same at every level), not from the baked distance.
const MIDLINE = /^(nasal_bone_[lr]|parietal_bone_[lr]|maxilla_[lr]|palatine_bone_[lr])$/;
// The sagittal suture is serrated and wanders up to about 3 mm off the plane x = 0 (to the
// right at the front): the parietals draw it along a smooth curve x = c0 + c1 z + c2 z^2
// (metres, model space), fitted to the outer-surface contact of the two parietals on the full
// level (the median of every 8 mm, rms 1 mm, the serrations). Their baked z no longer counts
// the partner, so the coarse levels draw no shards there.
const MIDLINE_CURVE = { parietal_bone_l: [ - 0.00179, - 0.0525, - 0.364 ], parietal_bone_r: [ - 0.00179, - 0.0525, - 0.364 ] };
// The front of the face: where the shape normal faces forward it is an outer surface, never a
// hollow (the cracks between the maxillae below the nose and at the nasion baked low cavity values)
const FACE = /^(frontal_bone|nasal_bone_[lr]|maxilla_[lr])$/;
// The bones of the temporal fossa: its outward-facing side above the zygomatic arch is never a hollow.
const SIDE = /^(frontal_bone|parietal_bone_[lr]|temporal_bone_[lr]|sphenoid_bone|zygomatic_bone_[lr])$/;
// The temporal squama laps over the parietal and the sphenoid's greater wing: at its visible
// edge the bones are up to about 0.8 mm apart, so the temporal counts a wider gap as contact.
const SUT_OFF_K = { temporal_bone_l: 2, temporal_bone_r: 2 };
// The vault: its inner face reads as the inside of the braincase (cavity tone) everywhere.
const VAULT = /^(parietal_bone_[lr]|frontal_bone|occipital_bone)$/;
// and the outer face of the parietals and the occipital is never a hollow
const OPEN_OUT = /^(parietal_bone_[lr]|occipital_bone)$/;

// At Low one coarse triangle often spans a whole serrated suture (the bones overlap there in a
// band a few mm wide): a slightly stricter rise filter keeps the suture a line instead of a row
// of filled grey shards. (The worst case, the sagittal suture, is now drawn from its curve; a
// stricter filter and a smaller contact gap at Low also erased most of the squamous suture.)
const LEVEL_TUNING = {
  uSutRise: { low: 0.25, medium: 0.2, full: 0.2 },
  uSutOffMm: { low: 0.4, medium: 0.4, full: 0.4 },
};

const OUTLINE_SELECTED_PX = 3;
// parts around the mouth whose baked shadows count on the mandible being there (the palate,
// and the cranial base round the mandible's fossae and the infratemporal fossae)
const MOUTH_ROOF = [ 'maxilla_l', 'maxilla_r', 'palatine_bone_l', 'palatine_bone_r', 'vomer',
  'sphenoid_bone', 'temporal_bone_l', 'temporal_bone_r', 'zygomatic_bone_l', 'zygomatic_bone_r', 'occipital_bone' ];
const FOV = 28;
const FIT_RADIUS = 0.112; // metres; half the skull's height plus a small margin
const FIT_RADIUS_H = 0.092; // half its width as seen from the usual angles
const FIT_FILL = 0.86; // share of the free area the skull may take
const HOME_FILL = 0.8; // home view: the skull's outline fills this share of the free area
const FOCUS_FILL = 0.9; // a part picked from the list (or select=): the whole skull still fits
const FOCUS_FILL_SMALL = 0.96; // teeth and other small parts

const noRaycast = () => {};
const ease = ( k ) => ( k < 0.5 ? 4 * k * k * k : 1 - Math.pow( - 2 * k + 2, 3 ) / 2 );

export class Viewer {

  constructor( canvas, manifest, opts = {} ) {
    this.canvas = canvas;
    this.manifest = manifest;
    this.look = manifest.anime_look;
    this.opts = opts;
    this.listeners = {};

    // stencil: the x-ray of a selected part shows only where another part is in front of it
    const renderer = new THREE.WebGLRenderer( { canvas, antialias: opts.antialias !== false, alpha: true, stencil: true, powerPreference: 'high-performance' } );
    renderer.setClearColor( 0x000000, 0 );
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    this.renderer = renderer;
    this.antialias = renderer.getContext().getContextAttributes()?.antialias ?? false;
    this.shaderPath = 'cel shader';
    renderer.debug.onShaderError = ( gl, program, vs, fs ) => {
      const log = ( gl.getShaderInfoLog( vs ) || '' ) + ( gl.getShaderInfoLog( fs ) || '' ) + ( gl.getProgramInfoLog( program ) || '' );
      this.shaderError = log.slice( 0, 400 );
      // three.js logs nothing itself while this handler is set: report it (the self-test's
      // 'no console errors' check and the browser console both see it)
      console.error( 'cel shader failed to compile or link, using the fallback: ' + this.shaderError );
      if ( ! this.fallback ) setTimeout( () => this.useFallback( 'shader compile failed' ), 0 );
    };

    this.scene = new THREE.Scene();
    this.camera = new THREE.PerspectiveCamera( FOV, 1, 0.01, 20 );
    // before OrbitControls is made: it reads the camera's up once
    this.camera.up.copy( FRANKFURT_UP );
    this.frameQ = new THREE.Quaternion().setFromUnitVectors( FRANKFURT_UP, new THREE.Vector3( 0, 1, 0 ) ); // world -> Frankfurt frame
    this.frameQi = this.frameQ.clone().invert();
    this.scene.add( this.camera );
    this.root = new THREE.Group();
    this.scene.add( this.root );

    const bb = manifest.bbox;
    const bmin = new THREE.Vector3().fromArray( bb.min ), bmax = new THREE.Vector3().fromArray( bb.max );
    this.center = bmin.clone().add( bmax ).multiplyScalar( 0.5 );
    // shading style (a testing option): its defaults first, URL tuning may override them later
    this.style = STYLES[ opts.style ] ? opts.style : DEFAULT_STYLE;
    for ( const [ k, v ] of Object.entries( STYLE_DEFAULTS[ this.style ] ) ) shared[ k ].value = v;

    const controls = new OrbitControls( this.camera, canvas );
    controls.enableDamping = true;
    controls.dampingFactor = 0.14;
    controls.rotateSpeed = 0.9;
    controls.zoomSpeed = 1.1;
    controls.panSpeed = 0.9;
    controls.minDistance = 0.12;
    controls.maxDistance = 2.4;
    controls.target.copy( this.center );
    controls.addEventListener( 'change', () => this.requestRender( true ) );
    controls.addEventListener( 'start', () => { this.tween = null; this.focusId = null; } );
    this.focusId = null; // part the camera was last framed on by focusPart, until the user moves it
    this.controls = controls;

    // state
    this.parts = new Map(); // id -> { def, mat, hullMat, mesh, hullMesh, hidden, tones }
    this.lookMode = 'natural';
    this.theme = 'dark';
    this.outlines = true;
    this.selected = null;
    this.level = null;
    this.treesReady = false;
    this.stressCount = 1;
    this.stressGroups = [];
    this.insets = { left: 0, right: 0, top: 0, bottom: 0 };
    this.offset = { x: 0, y: 0 };
    this.offsetGoal = { x: 0, y: 0 };
    this.frameCount = 0;
    this.lastRenderMs = 0;
    this.lastInfo = { calls: 0, triangles: 0 };
    this.contextLost = 0;
    this.contextRestored = 0;
    this.firstFrameAt = 0;
    this.forcedRatio = 0;
    this.testing = false;
    this.pinned = new Set(); // shading uniforms set from the URL (level tuning leaves them alone)
    this.raycaster = new THREE.Raycaster();
    this.raycaster.firstHitOnly = true;
    this._ndc = new THREE.Vector2();
    this._raf = 0;
    this._moving = false;
    this._restTimer = 0;

    const naturalBy = { bone: naturalTones( 'bone' ), tooth: naturalTones( 'tooth' ) };
    for ( const def of manifest.parts ) {
      const isTooth = def.material === 'tooth';
      const mat = makeCelMaterial( isTooth, this.style, opts.debug );
      if ( NO_MIDTONE.test( def.id ) ) mat.uniforms.uSoftK.value = 0;
      if ( MIDLINE.test( def.id ) ) mat.uniforms.uMidline.value = 1;
      if ( MIDLINE_CURVE[ def.id ] ) { mat.uniforms.uMidC.value.fromArray( MIDLINE_CURVE[ def.id ] ); mat.uniforms.uMidBand.value = 1; }
      if ( FACE.test( def.id ) ) mat.uniforms.uFace.value = 1;
      if ( SIDE.test( def.id ) ) mat.uniforms.uSide.value = 1;
      if ( def.id === 'frontal_bone' ) mat.uniforms.uSideF.value = 1;
      mat.uniforms.uSutOffK.value = SUT_OFF_K[ def.id ] ?? 1;
      if ( VAULT.test( def.id ) ) mat.uniforms.uVault.value = 1;
      if ( OPEN_OUT.test( def.id ) ) mat.uniforms.uOpenOut.value = 1;
      const hullMat = makeHullMaterial();
      const natural = naturalBy[ isTooth ? 'tooth' : 'bone' ];
      const coded = deriveTones( def.color, { cavity: CODED_CAVITY } );
      this.parts.set( def.id, { def, mat, hullMat, natural, coded, mesh: null, hullMesh: null, hidden: false } );
    }
    this._faded = new Map(); // tone set -> faded copy, per theme
    // see-through outline of the selected part where other parts cover it
    this.xray = new THREE.Mesh( new THREE.BufferGeometry(), makeXrayMaterial( SEL_XRAY ) );
    this.xray.material.uniforms.uAlpha.value = SEL_XRAY_ALPHA;
    this.xray.raycast = noRaycast;
    this.xray.renderOrder = 3;
    this.xray.matrixAutoUpdate = false;
    this.xray.visible = false;
    this.root.add( this.xray );

    canvas.addEventListener( 'webglcontextlost', ( e ) => {
      e.preventDefault();
      this.contextLost ++;
      this.emit( 'context', { lost: true } );
    } );
    canvas.addEventListener( 'webglcontextrestored', () => {
      this.contextRestored ++;
      this.emit( 'context', { lost: false } );
      this.requestRender();
    } );

    this.resizeObserver = new ResizeObserver( () => this.resize() );
    this.resizeObserver.observe( canvas );
    this.resize();
    if ( opts.forceToon ) this.useFallback( 'forced by URL' );
  }

  on( name, fn ) { ( this.listeners[ name ] ||= [] ).push( fn ); }
  emit( name, data ) { ( this.listeners[ name ] || [] ).forEach( ( fn ) => fn( data ) ); }

  get lowRatio() { return Math.min( window.devicePixelRatio || 1, 1 ); }
  get highRatio() { return Math.min( window.devicePixelRatio || 1, 2 ); }

  // ---- loading --------------------------------------------------------

  // Downloads a level. `early` may hold a fetch started by the inline script.
  async download( name, onProgress, early ) {
    const url = this.manifest.levels[ name ].file;
    const expected = this.manifest.levels[ name ].bytes || 0;
    let start = performance.now();
    let resPromise;
    if ( early && early.level === name && early.response ) {
      start = early.start;
      resPromise = early.response;
    } else {
      resPromise = fetch( url );
    }
    const res = await resPromise;
    if ( ! res.ok ) throw new Error( 'HTTP ' + res.status + ' for ' + url );
    // Content-Length is the size on the wire: with gzip or brotli it is smaller
    // than the file, so it only drives the progress bar, never a buffer size
    const encoded = !! res.headers.get( 'Content-Encoding' );
    const total = ( ! encoded && Number( res.headers.get( 'Content-Length' ) ) ) || expected;
    let buffer;
    if ( res.body && res.body.getReader && this.opts.stream !== false ) {
      const reader = res.body.getReader();
      const chunks = [];
      let got = 0;
      for ( ;; ) {
        const { done, value } = await reader.read();
        if ( done ) break;
        chunks.push( value );
        got += value.length;
        if ( total ) onProgress?.( Math.min( 0.99, got / total ) );
      }
      const out = new Uint8Array( got );
      let at = 0;
      for ( const c of chunks ) { out.set( c, at ); at += c.length; }
      buffer = out.buffer;
    } else {
      buffer = await res.arrayBuffer();
    }
    onProgress?.( 1 );
    return { buffer, downloadMs: performance.now() - start, bytes: buffer.byteLength };
  }

  // Replace the current geometry with a downloaded level. The old geometry stays
  // on screen until the new one has been parsed and prepared; if that fails,
  // nothing changes and the error goes to the caller.
  async install( name, dl ) {
    const t0 = performance.now();
    const gltf = await new GLTFLoader().parseAsync( dl.buffer, '' );
    const found = new Map();
    gltf.scene.traverse( ( o ) => {
      if ( ! o.isMesh ) return;
      const id = o.userData.part_id || o.name;
      found.set( id, o.geometry );
      const ms = Array.isArray( o.material ) ? o.material : [ o.material ];
      ms.forEach( ( m ) => m.dispose() );
    } );
    const unknown = [ ...found.keys() ].filter( ( id ) => ! this.parts.has( id ) );
    for ( const id of unknown ) { found.get( id ).dispose(); found.delete( id ); }
    // the baked shading attributes, on every mesh (no per-vertex work here)
    const attrs = { meshes: found.size, snormal: 0, aux: 0 };
    try {
      for ( const g of found.values() ) {
        if ( g.getAttribute( '_snormal' )?.itemSize === 3 ) attrs.snormal ++;
        if ( g.getAttribute( '_aux' )?.itemSize === 4 ) attrs.aux ++;
        prepGeometry( g );
      }
    } catch ( e ) {
      for ( const g of found.values() ) g.dispose();
      throw e;
    }
    this.attrCheck = { ...( this.attrCheck || {} ), [ name ]: attrs };

    // swap in one go (no await below this line)
    this.suspended = true;
    try {
      this.treeToken = ( this.treeToken || 0 ) + 1;
      this.treesReady = false;
      const old = [];
      let triangles = 0;
      const missing = [];
      for ( const [ id, p ] of this.parts ) {
        const g = found.get( id );
        if ( ! g ) {
          missing.push( id );
          if ( p.mesh ) { old.push( p.mesh.geometry ); p.mesh.geometry = p.hullMesh.geometry = new THREE.BufferGeometry(); p.missing = true; }
          continue;
        }
        triangles += g.index ? g.index.count / 3 : g.getAttribute( 'position' ).count / 3;
        if ( ! p.mesh ) {
          p.mesh = new THREE.Mesh( g, this.fallback ? p.toonMat : p.mat );
          p.mesh.userData.partId = id;
          p.mesh.matrixAutoUpdate = false;
          p.hullMesh = new THREE.Mesh( g, p.hullMat );
          p.hullMesh.raycast = noRaycast; // never raycast outlines
          p.hullMesh.renderOrder = 1; // after the surfaces, so early depth test hides most of it
          p.hullMesh.matrixAutoUpdate = false;
          this.root.add( p.mesh, p.hullMesh );
        } else {
          old.push( p.mesh.geometry );
          p.mesh.geometry = g;
          p.hullMesh.geometry = g;
        }
        p.missing = false;
      }
      for ( const g of old ) {
        if ( g.boundsTree ) g.disposeBoundsTree();
        g.dispose();
      }
      this.level = name;
      this.applyLevelTuning();
      this.levelTriangles = triangles;
      this.applyVisibility();
      this.applyColours();
      if ( this.stressCount > 1 ) this.setStress( this.stressCount, false );
      const parseMs = performance.now() - t0;
      this.lastLoad = { level: name, downloadMs: dl.downloadMs, parseMs, bytes: dl.bytes, triangles, missing, unknown, attrs };
      this._needTrees = true;
    } finally {
      this.suspended = false;
    }
    this.requestRender();
    return this.lastLoad;
  }

  // Bounds trees in small slices after the frame is on screen; plain raycasting until then.
  buildTreesSoon() {
    if ( ! this._needTrees ) return;
    this._needTrees = false;
    const token = this.treeToken;
    const list = [ ...this.parts.values() ].filter( ( p ) => p.mesh && ! p.missing ).map( ( p ) => p.mesh.geometry );
    let i = 0;
    const t0 = performance.now();
    const step = () => {
      if ( token !== this.treeToken ) return;
      const s = performance.now();
      while ( i < list.length && performance.now() - s < 6 ) {
        if ( ! list[ i ].boundsTree ) list[ i ].computeBoundsTree();
        i ++;
      }
      if ( i < list.length ) setTimeout( step, 0 );
      else {
        this.treesReady = true;
        this.treeMs = performance.now() - t0;
        this.emit( 'trees', { ms: this.treeMs } );
      }
    };
    setTimeout( step, 30 );
  }

  // ---- looks ----------------------------------------------------------

  // Shading values that depend on the level (see LEVEL_TUNING); a value given in the URL wins.
  applyLevelTuning() {
    for ( const [ k, byLevel ] of Object.entries( LEVEL_TUNING ) ) {
      if ( this.pinned?.has( k ) ) continue;
      shared[ k ].value = byLevel[ this.level ] ?? byLevel.medium;
    }
  }

  setLook( mode ) { this.lookMode = mode === 'coded' ? 'coded' : 'natural'; this.applyColours(); this.requestRender(); }
  setOutlines( on ) { this.outlines = !! on; this.applyVisibility(); this.requestRender(); }
  setTheme( theme ) {
    this.theme = theme === 'light' ? 'light' : 'dark';
    this.applyColours();
    this.requestRender();
  }

  // faded copy of a tone set for the current theme (made once, then kept)
  _fadedTones( src ) {
    const key = this.theme;
    let m = this._faded.get( src );
    if ( ! m ) this._faded.set( src, m = {} );
    return m[ key ] ||= fadeTones( src, BG_COLOR[ key ], FADE[ key ] );
  }

  applyColours() {
    const any = !! this.selected;
    // outline: 2 CSS px at pixel ratio 1, 1.75 on high-density screens (never under 1.5)
    const width = ( window.devicePixelRatio || 1 ) < 1.5 ? 2 : 1.75;
    for ( const [ id, p ] of this.parts ) {
      const sel = id === this.selected;
      const faded = any && ! sel;
      let src = sel ? SEL_TONES : this.lookMode === 'coded' ? p.coded : p.natural;
      if ( faded ) src = this._fadedTones( p.natural );
      const u = p.mat.uniforms;
      u.uBase.value.copy( src.base );
      u.uMid.value.copy( src.mid );
      u.uShade.value.copy( src.shade );
      u.uCavity.value.copy( src.cavity );
      u.uLine.value.copy( src.line );
      u.uFx.value = faded ? 0.5 : 1;
      p.mat.stencilRef = sel ? 1 : 0;
      const hu = p.hullMat.uniforms;
      if ( sel ) hu.uColor.value.copy( SEL_OUTLINE[ this.theme ] );
      else hu.uColor.value.copy( src.outline );
      hu.uWidth.value = sel ? OUTLINE_SELECTED_PX : width;
      if ( p.toonMat ) p.toonMat.color.copy( src.base );
    }
    this._updateXray();
  }

  _updateXray() {
    const p = this.selected && this.parts.get( this.selected );
    const show = !! ( p && p.mesh && ! p.hidden && ! p.missing && ! this.fallback );
    this.xray.visible = show;
    if ( show ) this.xray.geometry = p.mesh.geometry;
    else if ( this.xray.geometry.attributes.position ) this.xray.geometry = new THREE.BufferGeometry();
  }

  applyVisibility() {
    let shown = 0;
    for ( const [ id, p ] of this.parts ) {
      if ( ! p.mesh ) continue;
      const show = ! p.hidden && ! p.missing;
      p.mesh.visible = show;
      if ( show ) shown ++;
      // the selected part keeps its outline even with outlines off
      p.hullMesh.visible = show && ! this.fallback && ( this.outlines || id === this.selected );
    }
    // one part on its own ("Only this"): its own fine shadow, no cavity tone, no suture lines
    shared.uIso.value = shown === 1 ? 1 : 0;
    // mandible hidden: the mouth is open, so the palate is no longer a cavity
    const open = !! this.parts.get( 'mandible' )?.hidden;
    for ( const [ id, p ] of this.parts ) {
      const roof = MOUTH_ROOF.includes( id ) || p.def.material === 'tooth';
      p.mat.uniforms.uCavFine.value = open && roof ? 1 : 0;
    }
    this._updateXray();
    if ( this.stressGroups.length ) this.setStress( this.stressCount, false );
  }

  useFallback( reason ) {
    if ( this.fallback ) return;
    this.fallback = true;
    this.shaderPath = 'MeshToonMaterial fallback (' + reason + ')';
    const sun = new THREE.DirectionalLight( 0xffffff, 2.2 );
    sun.position.set( - 0.55, 0.62, 0.56 );
    this.camera.add( sun, sun.target );
    sun.target.position.set( 0, 0, - 1 );
    this.scene.add( new THREE.AmbientLight( 0xffffff, 0.9 ) );
    for ( const p of this.parts.values() ) {
      p.toonMat = makeToonMaterial( p.mat.uniforms.uBase.value.clone() );
      if ( p.mesh ) p.mesh.material = p.toonMat;
    }
    this.applyColours();
    this.applyVisibility();
    this.emit( 'fallback', reason );
    this.requestRender();
  }

  // ---- parts ----------------------------------------------------------

  select( id ) {
    if ( id && ! this.parts.has( id ) ) id = null;
    if ( id === this.selected ) return;
    if ( id !== this.focusId ) this.focusId = null;
    this.selected = id;
    this.applyColours();
    this.applyVisibility();
    this.requestRender();
    this.emit( 'select', id );
  }
  hide( id ) { const p = this.parts.get( id ); if ( ! p ) return; p.hidden = true; if ( this.selected === id ) this.select( null ); this.applyVisibility(); this.requestRender(); this.emit( 'visibility' ); }
  // "Only this": the part on its own, framed (from the current direction) so it fills the free area
  isolate( id ) {
    for ( const [ k, p ] of this.parts ) p.hidden = k !== id;
    this.applyVisibility();
    this.requestRender();
    this.emit( 'visibility' );
    if ( this.level && this._soloPart() ) {
      const s = this._toFrame( this.camera.position.clone().sub( this.controls.target ) );
      const fit = this.fitOutline( s.theta, s.phi, HOME_FILL, this._partPoints( id ) );
      if ( fit ) { this.focusId = null; this.flyTo( { theta: s.theta, phi: s.phi, radius: fit.radius, target: fit.target } ); }
    }
  }
  showAll() { for ( const p of this.parts.values() ) p.hidden = false; this.applyVisibility(); this.requestRender(); this.emit( 'visibility' ); }
  // ids may also name a class of the manifest (cranial, facial, hyoid, teeth_upper, teeth_lower)
  setHidden( ids ) { for ( const [ k, p ] of this.parts ) p.hidden = ids.includes( k ) || ids.includes( p.def.class ); this.applyVisibility(); this.requestRender(); this.emit( 'visibility' ); }
  shownCount() { let n = 0; for ( const p of this.parts.values() ) if ( p.mesh && p.mesh.visible ) n ++; return n; }

  pickables() {
    const out = [];
    for ( const p of this.parts.values() ) if ( p.mesh && p.mesh.visible ) out.push( p.mesh );
    return out;
  }

  pick( clientX, clientY ) {
    const r = this.canvas.getBoundingClientRect();
    this._ndc.set( ( ( clientX - r.left ) / r.width ) * 2 - 1, - ( ( clientY - r.top ) / r.height ) * 2 + 1 );
    this.raycaster.setFromCamera( this._ndc, this.camera );
    const hits = this.raycaster.intersectObjects( this.pickables(), false );
    return hits.length ? hits[ 0 ].object.userData.partId : null;
  }

  // Screen position (client px) of a world point.
  toClient( v ) {
    const p = v.clone().project( this.camera );
    const r = this.canvas.getBoundingClientRect();
    return { x: r.left + ( p.x + 1 ) / 2 * r.width, y: r.top + ( 1 - p.y ) / 2 * r.height, inFront: p.z < 1 };
  }

  partCenter( id ) {
    const p = this.parts.get( id );
    const c = new THREE.Vector3().fromArray( p.def.center );
    return c.applyMatrix4( this.root.matrixWorld );
  }

  // ---- camera ---------------------------------------------------------

  fitDistance() {
    const w = Math.max( 1, this.width - this.insets.left - this.insets.right );
    const h = Math.max( 1, this.height - this.insets.top - this.insets.bottom );
    const tanV = Math.tan( THREE.MathUtils.degToRad( FOV ) / 2 );
    const dv = FIT_RADIUS / ( tanV * ( h / this.height ) * FIT_FILL );
    const dh = FIT_RADIUS_H / ( tanV * this.camera.aspect * ( w / this.width ) * FIT_FILL );
    return Math.max( dv, dh );
  }

  view( name, ms = 350 ) {
    const v = VIEWS[ name ] || VIEWS.home;
    this.focusId = null;
    // one part shown on its own: the views frame that part
    const solo = this._soloPart();
    if ( solo ) {
      const fit = this.fitOutline( v.theta, v.phi, HOME_FILL, this._partPoints( solo ) );
      if ( fit ) { this.flyTo( { theta: v.theta, phi: v.phi, radius: fit.radius, target: fit.target }, ms ); return; }
    }
    if ( v === VIEWS.home && this.stressCount === 1 ) {
      const fit = this.fitOutline( v.theta, v.phi, HOME_FILL );
      if ( fit ) { this.flyTo( { theta: v.theta, phi: v.phi, radius: fit.radius, target: fit.target }, ms ); return; }
    }
    const grid = this.stressCount > 1 ? this.stressScale : 1;
    this.flyTo( { theta: v.theta, phi: v.phi, radius: this.fitDistance() * grid, target: this.homeTarget() }, ms );
  }

  homeTarget() { return this.center.clone(); }

  // Offset from the target to the camera (world) <-> spherical angles in the Frankfurt frame.
  _toFrame( offset ) { return new THREE.Spherical().setFromVector3( offset.clone().applyQuaternion( this.frameQ ) ); }
  _fromFrame( s ) { return new THREE.Vector3().setFromSpherical( s ).applyQuaternion( this.frameQi ); }

  // A few thousand surface points of the whole skull (all parts, hidden ones too), for fitting.
  _outlinePoints() {
    if ( this._fitPts && this._fitPts.level === this.level ) return this._fitPts.pts;
    const geoms = [ ...this.parts.values() ].filter( ( p ) => p.mesh && ! p.missing ).map( ( p ) => p.mesh.geometry );
    let total = 0;
    for ( const g of geoms ) total += g.getAttribute( 'position' ).count;
    if ( ! total ) return null;
    const stride = Math.max( 1, Math.floor( total / 6000 ) );
    const pts = [];
    for ( const g of geoms ) {
      const a = g.getAttribute( 'position' ).array;
      for ( let i = 0; i < a.length / 3; i += stride ) pts.push( a[ 3 * i ], a[ 3 * i + 1 ], a[ 3 * i + 2 ] );
    }
    this._fitPts = { level: this.level, pts: new Float32Array( pts ) };
    return this._fitPts.pts;
  }

  // the one part shown, if exactly one is (and no stress copies)
  _soloPart() {
    if ( this.stressCount !== 1 ) return null;
    let one = null;
    for ( const [ k, p ] of this.parts ) {
      if ( ! p.mesh || ! p.mesh.visible ) continue;
      if ( one ) return null;
      one = k;
    }
    return one;
  }

  // up to about 3000 surface points of one part, for framing it on its own
  _partPoints( id ) {
    const p = this.parts.get( id );
    if ( ! p || ! p.mesh || p.missing ) return null;
    const a = p.mesh.geometry.getAttribute( 'position' ).array;
    const n = a.length / 3, stride = Math.max( 1, Math.floor( n / 3000 ) );
    const pts = [];
    for ( let i = 0; i < n; i += stride ) pts.push( a[ 3 * i ], a[ 3 * i + 1 ], a[ 3 * i + 2 ] );
    return new Float32Array( pts );
  }

  // Camera distance and target for which the skull's outline (or that of the points given),
  // seen from (theta, phi), fills `fill` of the free area (the tighter of width and height)
  // and sits in its middle.
  fitOutline( theta, phi, fill, points ) {
    const pts = points || this._outlinePoints();
    if ( ! pts ) return null;
    const m = this.root.matrixWorld;
    const z = this._fromFrame( new THREE.Spherical( 1, phi, theta ) ); // target -> camera
    const x = new THREE.Vector3().crossVectors( this.camera.up, z ).normalize();
    const y = new THREE.Vector3().crossVectors( z, x );
    const fw = Math.max( 0.05, ( this.width - this.insets.left - this.insets.right ) / this.width );
    const fh = Math.max( 0.05, ( this.height - this.insets.top - this.insets.bottom ) / this.height );
    const tanV = Math.tan( THREE.MathUtils.degToRad( FOV ) / 2 ), tanH = tanV * this.camera.aspect;
    const target = this.center.clone().applyMatrix4( m );
    const n = pts.length / 3, A = new Float32Array( n ), B = new Float32Array( n ), C = new Float32Array( n );
    const v = new THREE.Vector3();
    // outline extent in free-area units (1 = the free area's half size), and its middle
    const extent = ( d ) => {
      let x0 = Infinity, x1 = - Infinity, y0 = Infinity, y1 = - Infinity;
      for ( let i = 0; i < n; i ++ ) {
        const k = 1 / ( ( d - C[ i ] ) );
        const px = A[ i ] * k / tanH, py = B[ i ] * k / tanV;
        if ( px < x0 ) x0 = px; if ( px > x1 ) x1 = px;
        if ( py < y0 ) y0 = py; if ( py > y1 ) y1 = py;
      }
      return { size: Math.max( ( x1 - x0 ) / 2 / fw, ( y1 - y0 ) / 2 / fh ), cx: ( x0 + x1 ) / 2, cy: ( y0 + y1 ) / 2 };
    };
    let d = this.fitDistance();
    for ( let pass = 0; pass < 3; pass ++ ) {
      let nearest = 0;
      for ( let i = 0; i < n; i ++ ) {
        v.set( pts[ 3 * i ], pts[ 3 * i + 1 ], pts[ 3 * i + 2 ] ).applyMatrix4( m ).sub( target );
        A[ i ] = v.dot( x ); B[ i ] = v.dot( y ); C[ i ] = v.dot( z );
        if ( C[ i ] > nearest ) nearest = C[ i ];
      }
      // the outline shrinks as the camera moves away: halve the interval (camera always outside the skull)
      let lo = nearest + 0.01, hi = 4;
      for ( let it = 0; it < 40; it ++ ) {
        const mid = ( lo + hi ) / 2;
        if ( extent( mid ).size > fill ) lo = mid; else hi = mid;
      }
      d = hi;
      // move the target so the outline's middle comes to the middle of the free area
      const e = extent( d );
      target.addScaledVector( x, e.cx * tanH * d ).addScaledVector( y, e.cy * tanV * d );
    }
    return { radius: d, target };
  }

  // Turn the camera so the part faces the viewer.
  focusPart( id, ms = 350 ) {
    const p = this.parts.get( id );
    if ( ! p ) return;
    this.focusId = id;
    const center = this.center.clone().applyMatrix4( this.root.matrixWorld );
    const pc = this.partCenter( id );
    let theta, phi;
    const fixed = PART_VIEW[ id ];
    const dir = pc.clone().sub( center );
    if ( fixed || dir.length() < 0.018 ) {
      ( { theta, phi } = VIEWS[ fixed || 'front' ] );
    } else {
      dir.normalize().applyQuaternion( this.frameQ );
      theta = Math.atan2( dir.x, dir.z );
      // from level or a little above: a view from below the jaw is hard to read
      phi = THREE.MathUtils.clamp( Math.acos( dir.y ), PI / 2 - 0.6, PI / 2 + 0.3 );
    }
    const small = p.def.material === 'tooth' || ( p.def.triangles?.full || 0 ) < 2500;
    // the whole skull stays inside the free area (clear of the top bar, the view row and the
    // card, list or sheet), so the rest of it never slides under a control; small parts a little closer
    const fit = this.stressCount === 1 ? this.fitOutline( theta, phi, small ? FOCUS_FILL_SMALL : FOCUS_FILL ) : null;
    if ( fit ) { this.flyTo( { theta, phi, radius: fit.radius, target: fit.target }, ms ); return; }
    this.flyTo( { theta, phi, radius: this.fitDistance() * ( small ? 0.75 : 0.95 ), target: center.lerp( pc, 0.55 ) }, ms );
  }

  // Keyboard: turn by an angle, or zoom by a factor.
  nudge( dTheta, dPhi, zoom = 1 ) {
    const c = this.controls;
    const s = this._toFrame( this.camera.position.clone().sub( c.target ) );
    this.focusId = null;
    this.flyTo( { theta: s.theta + dTheta, phi: THREE.MathUtils.clamp( s.phi + dPhi, POLE, PI - POLE ), radius: s.radius * zoom, target: c.target.clone() }, 160 );
  }

  flyTo( to, ms = 350 ) {
    const c = this.controls;
    // drop any damping still in flight
    c.enableDamping = false; c.update(); c.enableDamping = true;
    const s0 = this._toFrame( this.camera.position.clone().sub( c.target ) );
    let dTheta = to.theta - s0.theta;
    dTheta = Math.atan2( Math.sin( dTheta ), Math.cos( dTheta ) );
    const radius = THREE.MathUtils.clamp( to.radius, c.minDistance, c.maxDistance );
    this.tween = {
      t0: performance.now(), ms: Math.max( 1, ms ),
      a: { theta: s0.theta, phi: s0.phi, radius: s0.radius, target: c.target.clone() },
      b: { theta: s0.theta + dTheta, phi: to.phi, radius, target: to.target.clone() },
    };
    if ( ms <= 0 ) this._stepTween( Infinity );
    this.requestRender( true );
  }

  _stepTween( now ) {
    const tw = this.tween;
    if ( ! tw ) return false;
    const k = Math.min( 1, ( now - tw.t0 ) / tw.ms );
    const e = ease( k );
    const lerp = THREE.MathUtils.lerp;
    const s = new THREE.Spherical( lerp( tw.a.radius, tw.b.radius, e ), lerp( tw.a.phi, tw.b.phi, e ), lerp( tw.a.theta, tw.b.theta, e ) );
    const target = tw.a.target.clone().lerp( tw.b.target, e );
    this.controls.target.copy( target );
    this.camera.position.copy( this._fromFrame( s ) ).add( target );
    this.camera.lookAt( target );
    if ( k >= 1 ) {
      this.tween = null;
      this.controls.update();
      return false;
    }
    return true;
  }

  // Shift the picture so the skull sits in the middle of the free area.
  // Does nothing (and draws nothing) when the shift does not change.
  setInsets( insets, animate = true ) {
    this.insets = { ...this.insets, ...insets };
    const goal = { x: ( this.insets.left - this.insets.right ) / 2, y: ( this.insets.top - this.insets.bottom ) / 2 };
    if ( Math.abs( goal.x - this.offsetGoal.x ) < 0.5 && Math.abs( goal.y - this.offsetGoal.y ) < 0.5 ) return false;
    this.offsetGoal = goal;
    if ( animate && this.level ) {
      this._offT = { t0: performance.now(), from: { ...this.offset } };
      this.requestRender( true );
    } else {
      this._offT = null;
      this.offset = { ...goal };
      this._applyOffset();
      this.requestRender();
    }
    return true;
  }

  _stepOffset( now ) {
    if ( ! this._offT ) return false;
    const k = Math.min( 1, ( now - this._offT.t0 ) / 180 );
    const e = ease( k );
    this.offset.x = THREE.MathUtils.lerp( this._offT.from.x, this.offsetGoal.x, e );
    this.offset.y = THREE.MathUtils.lerp( this._offT.from.y, this.offsetGoal.y, e );
    this._applyOffset();
    if ( k >= 1 ) { this._offT = null; return false; }
    return true;
  }

  _applyOffset() {
    const w = this.width, h = this.height;
    if ( Math.abs( this.offset.x ) < 0.5 && Math.abs( this.offset.y ) < 0.5 ) this.camera.clearViewOffset();
    else this.camera.setViewOffset( w, h, - this.offset.x, - this.offset.y, w, h );
  }

  // ---- stress copies --------------------------------------------------

  // Draw n skulls in a grid, sharing geometry and materials.
  setStress( n, moveCamera = true ) {
    for ( const g of this.stressGroups ) this.scene.remove( g );
    this.stressGroups = [];
    this.stressCount = n;
    const cols = n <= 2 ? n : n === 4 ? 2 : 4;
    const rows = Math.ceil( n / cols );
    const sx = 0.17, sy = 0.24;
    const cell = ( i ) => new THREE.Vector3( ( ( i % cols ) - ( cols - 1 ) / 2 ) * sx, ( ( rows - 1 ) / 2 - Math.floor( i / cols ) ) * sy, 0 );
    this.root.position.copy( n > 1 ? cell( 0 ) : new THREE.Vector3() );
    this.root.updateMatrixWorld( true );
    for ( let i = 1; i < n; i ++ ) {
      const g = new THREE.Group();
      for ( const [ id, p ] of this.parts ) {
        if ( ! p.mesh || ! p.mesh.visible ) continue;
        const m = new THREE.Mesh( p.mesh.geometry, p.mesh.material );
        m.raycast = noRaycast;
        g.add( m );
        if ( p.hullMesh.visible ) {
          const h = new THREE.Mesh( p.hullMesh.geometry, p.hullMat );
          h.raycast = noRaycast;
          h.renderOrder = 1;
          g.add( h );
        }
      }
      g.position.copy( cell( i ) );
      this.scene.add( g );
      this.stressGroups.push( g );
    }
    this.scene.updateMatrixWorld( true );
    this.stressScale = n > 1 ? Math.max( cols * sx / 0.2, rows * sy / 0.24 ) * 1.05 : 1;
    if ( moveCamera ) {
      const s = this._toFrame( this.camera.position.clone().sub( this.controls.target ) );
      this.flyTo( { theta: s.theta, phi: s.phi, radius: this.fitDistance() * this.stressScale, target: this.center.clone() }, 350 );
      if ( n > 1 ) this.controls.maxDistance = Math.max( 2.4, this.fitDistance() * this.stressScale * 2 );
    }
    this.requestRender();
  }

  // ---- drawing --------------------------------------------------------

  resize() {
    const w = Math.max( 1, this.canvas.clientWidth ), h = Math.max( 1, this.canvas.clientHeight );
    if ( w === this.width && h === this.height ) return;
    this.width = w; this.height = h;
    this.camera.aspect = w / h;
    shared.uViewport.value.set( w, h );
    this.renderer.setPixelRatio( this._ratioNow() );
    this.renderer.setSize( w, h, false );
    this._applyOffset();
    this.camera.updateProjectionMatrix();
    // draw at once so the cleared canvas never shows (not while a level is being swapped)
    if ( this.level && ! this.testing && ! this.suspended ) this.renderNow();
  }

  _ratioNow() {
    if ( this.forcedRatio ) return this.forcedRatio;
    return ( this._moving || this._restTimer ) ? this.lowRatio : this.highRatio;
  }

  requestRender( moving = false ) {
    if ( moving ) this._moving = true;
    if ( this.testing || this._raf ) return;
    this._raf = requestAnimationFrame( this._frame );
    // some hosts (headless browsers with virtual time) stall animation frames: draw anyway
    clearTimeout( this._rafGuard );
    this._rafGuard = setTimeout( () => {
      if ( this._raf && ! document.hidden ) { cancelAnimationFrame( this._raf ); this.rafStalls = ( this.rafStalls || 0 ) + 1; this._frame(); }
    }, 250 );
  }

  _frame = () => {
    this._raf = 0;
    clearTimeout( this._rafGuard );
    if ( this.suspended || this.testing || ! this.level ) return;
    const now = performance.now();
    let again = false;
    let moving = this._moving;
    this._moving = false;
    if ( this.tween ) { again = this._stepTween( now ) || again; moving = true; }
    else if ( this.controls.update() ) { again = true; moving = true; }
    if ( this._stepOffset( now ) ) { again = true; moving = true; }
    if ( moving ) {
      clearTimeout( this._restTimer );
      this._restTimer = setTimeout( () => { this._restTimer = 0; this.requestRender(); }, 150 );
    }
    const ratio = this.forcedRatio || ( ( moving || this._restTimer ) ? this.lowRatio : this.highRatio );
    if ( this.renderer.getPixelRatio() !== ratio ) this.renderer.setPixelRatio( ratio );
    this.renderNow();
    if ( again ) this.requestRender( true );
  };

  renderNow() {
    this.camera.updateProjectionMatrix();
    shared.uPx.value = this.renderer.getPixelRatio(); // suture lines keep their CSS width
    const t0 = performance.now();
    this.renderer.render( this.scene, this.camera );
    this.lastRenderMs = performance.now() - t0;
    const info = this.renderer.info.render;
    this.lastInfo = { calls: info.calls, triangles: info.triangles };
    this.frameCount ++;
    if ( ! this.firstFrameAt ) {
      this.firstFrameAt = performance.now();
      this.emit( 'firstframe', this.firstFrameAt );
    }
    if ( this._needTrees ) this.buildTreesSoon();
    if ( this.afterRender ) { const f = this.afterRender; this.afterRender = null; f(); }
  }

  // Turn the camera about the skull's vertical axis through the target (speed test).
  spin( angle ) {
    const c = this.controls;
    const off = this.camera.position.clone().sub( c.target ).applyAxisAngle( this.camera.up, angle );
    this.camera.position.copy( c.target ).add( off );
    this.camera.lookAt( c.target );
  }

  setRatioNow( r ) { if ( this.renderer.getPixelRatio() !== r ) this.renderer.setPixelRatio( r ); }

  gpuString() {
    const gl = this.renderer.getContext();
    try {
      const ext = gl.getExtension( 'WEBGL_debug_renderer_info' );
      if ( ext ) return gl.getParameter( ext.UNMASKED_RENDERER_WEBGL );
    } catch ( e ) { /* not revealed */ }
    return gl.getParameter( gl.RENDERER ) || 'not revealed';
  }
}

// The baked attributes come from GLTFLoader as '_snormal' and '_aux' (glTF custom
// attributes, lower-cased); they are renamed (no copy) to plain shader names. COLOR_0
// ('color', grey AO) stays for the fallback toon material. Nothing is computed per vertex.
function prepGeometry( g ) {
  for ( const [ from, to ] of [ [ '_snormal', 'snormal' ], [ '_aux', 'aux' ] ] ) {
    const a = g.getAttribute( from );
    if ( a ) { g.setAttribute( to, a ); g.deleteAttribute( from ); }
  }
  if ( ! g.getAttribute( 'normal' ) ) g.computeVertexNormals();
  // a file without the baked data (should not happen; the self-test checks it): plain stand-ins
  if ( ! g.getAttribute( 'snormal' ) ) g.setAttribute( 'snormal', g.getAttribute( 'normal' ) );
  if ( ! g.getAttribute( 'aux' ) ) g.setAttribute( 'aux', new THREE.BufferAttribute( new Float32Array( g.getAttribute( 'position' ).count * 4 ).fill( 1 ), 4 ) );
  // GLTFLoader sets both from the accessors' min / max
  if ( ! g.boundingSphere ) g.computeBoundingSphere();
  if ( ! g.boundingBox ) g.computeBoundingBox();
}

export { THREE };
