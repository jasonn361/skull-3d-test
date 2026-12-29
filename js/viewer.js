// The 3D view: renderer, camera, controls, parts, on-demand drawing, picking.
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { computeBoundsTree, disposeBoundsTree } from 'three-mesh-bvh';
import { raycastNear } from './rays.js';
import { nextTurn, allNow, inTurns, rests } from './turns.js'; // work done a little at a time
import { buildTrees, treeWorkerState } from './tree_worker.js'; // brief 07: the pick trees in a worker
import { SpreadWorld, solidOfShape } from './spread.js';
import { plansBeside, plansLost, sendShapes, askPlan, planOpen, stopPlan } from './spread_plans.js';
import { SKULL, POLE, packedName } from './sections.js';
import { sideSteps } from './side.js'; // the side a picked part is looked at from
import { fetchRetry } from './net.js';
import { isCartilage } from './tissue.js';
import { takeShares, mirrorShares } from './follow_shares.js';
import { InnerLines } from './inner-lines.js'; // inner lines (see inner-lines.js)
import { Riders } from './riders.js'; // the sheets of cartilage go with their bones in the spread
import { restOf } from './follow.js';
import { homeId } from './joined.js';
import { EdgeInk, HULL_LAYER, ID_LAYER } from './edge-ink.js'; // the ink outlines (see edge-ink.js)
import { DrawnAhead } from './ahead.js'; // the chip's programs, made before the first tap
import { Together } from './together.js'; // the parts that look alike, drawn in one go
import { MoveSize, moveText, SLOW } from './movesize.js'; // the moving picture's steps (see Viewer.lowRatio)
import { Picture } from './picture.js'; // the memory the picture is drawn into
import { Awake } from './awake.js'; // what the next picture is made of, kept at hand on the chip
import { Once } from './once.js'; // while the model moves, every part is drawn once
import { shared, makeCelMaterial, tendonOnly, makeHullMaterial, makeXrayMaterial, makeToonMaterial, deriveTones, tones, STYLES, STYLE_DEFAULTS, DEFAULT_STYLE } from './cel-material.js';

// brief 07: models packed with EXT_meshopt_compression (tools/meshopt_pack.py: lossless codecs, positions and
// normals kept as float32 to 0.00001) need three's meshopt decoder; it is fetched only when a model needs it.
// If it cannot start, the viewer takes the plain twin of the file instead (Viewer.meshoptOff).
let meshoptDecoder = null;

// the glide after a flick (see the controls' 'end'): speeds in screen px per ms, times in ms
const GLIDE = { tau: 260, tauZoom: 200, start: 0.25, stop: 0.02, max: 4, lastMs: 60, windowMs: 100, minTravel: 12 };
// the end of a turn (_land): of what the damping still holds (it falls by 14 % per frame at 60 a second) the last LAND_PX
// on screen are covered in LAND_MS, twice the damping's own time: a move that slows evenly from the same speed takes that
// long for the same way, and then it stands. Under SEEN_PX a move is not seen.
const LAND_PX = 8, LAND_MS = 2 * 16.7 / - Math.log( 0.86 ), SEEN_PX = 0.5;
const MESHOPT_URL = new URL( '../vendor/three/addons/libs/meshopt_' + ( new URLSearchParams( location.search ).get( 'models' ) === 'broken' ? 'missing' : 'decoder' ) + '.module.js', import.meta.url ).href; // ?models=broken: a missing file, to test the fallback
function glbNeedsMeshopt( buffer ) {
  try {
    const v = new DataView( buffer );
    if ( v.getUint32( 0, true ) !== 0x46546C67 ) return false;
    const len = v.getUint32( 12, true );
    return new TextDecoder().decode( new Uint8Array( buffer, 20, len ) ).indexOf( '"EXT_meshopt_compression"' ) >= 0;
  } catch ( e ) { return false; }
}
// rest (js/turns.js rests): the shapes are taken out of the file one after the other, with a pause whenever that has taken a while
async function loaderFor( buffer, rest = null ) {
  const loader = new GLTFLoader();
  if ( rest ) loader.register( ( parser ) => {
    let last = Promise.resolve();
    return { name: 'one_by_one', loadMesh( i ) {
      const mesh = last.then( rest ).then( () => parser.loadMesh( i ) );
      last = mesh.catch( () => {} );
      return mesh;
    } };
  } );
  if ( glbNeedsMeshopt( buffer ) ) {
    meshoptDecoder = meshoptDecoder || import( MESHOPT_URL ).then( async ( m ) => { await m.MeshoptDecoder.ready; return m.MeshoptDecoder; } );
    meshoptDecoder.catch( () => { meshoptDecoder = null; } );
    loader.setMeshoptDecoder( await meshoptDecoder );
  }
  return loader;
}

THREE.BufferGeometry.prototype.computeBoundsTree = computeBoundsTree;
THREE.BufferGeometry.prototype.disposeBoundsTree = disposeBoundsTree;
THREE.Mesh.prototype.raycast = raycastNear;

const PI = Math.PI;
export const VIEWS = SKULL.views;
// The six directions a view button can stay marked for (see viewName), and how far (radians)
// the camera's orientation may be from that view's before the mark goes (about 6 degrees).
const VIEW_NAMES = [ 'front', 'back', 'right', 'left', 'top', 'below' ];
const VIEW_MARK_RAD = 0.1;
const _q1 = new THREE.Quaternion(), _q2 = new THREE.Quaternion(), _m4 = new THREE.Matrix4();
const _v1 = new THREE.Vector3(), _zero = new THREE.Vector3(), _sph = new THREE.Spherical();
// Selection (2026-12-07.11, the owner's wish: no blue fill, no greyed-out rest): every part keeps
// its own colours, the selected one included; the selected part gets a thin soft sky blue outline (the owner's wish of 2026-12-08: less obstructive, thinner and lighter)
// (SEL_WIDTH CSS px) with a thin dark rim outside it (SEL_RIM px more), so it reads on the dark
// and the light page and next to every bone. The outline goes round the part's whole shape on
// screen, drawn over its neighbours (a tooth or a nasal bone sits among other parts, where a
// depth-tested outline hardly showed), and also round the parts of it that others hide. The soft sky blue (#6EC1FF) is more saturated than
// any colour-by-bone colour (chroma 0.085, see main.js) and was picked to stay clear of them
// (the bone colours sit between warm and green hues). Where other parts hide the
// selected one, the x-ray shows it as a see-through soft blue layer. A short soft pulse (outline a
// little wider, the x-ray a little stronger, SEL_PULSE_MS) marks a new selection; none with
// prefers-reduced-motion.
const SEL_COLOR = new THREE.Color( '#6EC1FF' );
const SEL_RIM_COLOR = new THREE.Color( '#06243D' );
const SEL_WIDTH = 2.5;
const SEL_RIM = 1;
const SEL_XRAY_ALPHA = 0.28;
const SEL_XRAY_FOCUS_ALPHA = 0.12; // selectFocus sections: the rest is greyed, so a fainter see-through layer
const ASKED_XRAY_ALPHA = 0.45; // the parts a question asks about: nothing else says which part is meant
const ASKED_TENDON = 0.4;      // how pale a tendon or an aponeurosis of an asked part stays under its tint (0: as blue as the belly)
const SEL_PULSE_MS = 650;
const SEL_PULSE_PX = 1.5;

// Natural colouring: warm bone, the shade a little darker and cooler (anime style), a flat
// light mid-tone between them; teeth clean white with a soft warm-grey shade (only in the
// gaps between them).
// the soft tissue layers: spread apart on their own, apart from the bones (Viewer._spreadKind)
const DYN_STEPS = 3; // the moving picture's steps between sharp and 1x (Viewer.lowRatio)
const SOFT_LAYERS = new Set( [ 'muscle', 'ligament', 'nerve', 'vessel' ] );
const SOFT_SPREAD = 3;
// (person, 2026-12-17) a layer that is on is never hidden by a pick: while a part of another layer is picked,
// spread or shown on its own, it is drawn faded (see-through, its colour kept), so only the layer toggles hide it
const FADE_ALPHA = 0.08;
// (the red of a muscle that hides one that plays: see setSeeThrough)
const FRONT_ALPHA = 0.13;
// a part's layer (the layer toggles): its own field, else teeth, else bone (as js/region_picker.js layerOf)
// cartilage parts (the larynx) are switched with the bones
export const partLayer = ( d ) => ( d?.layer === 'cartilage' ? 'bone' : d?.layer ) || ( d?.material === 'tooth' ? 'tooth' : 'bone' );
const fadeColour = ( d ) => ( isCartilage( d ) ? d.color : d.layer === 'muscle' ? '#D98A80' : SOFT_LAYERS.has( d.layer ) ? '#B9A27A' : '#E9DFC6' );
const fadeMats = new Map();
// (redesign) on the light page a pale see-through part was hardly there: its colour is darker then, its faces a little
// clearer and its edges stronger, so many of them over one another do not turn murky (not what lies in front of a
// muscle that plays: that has its own measure, setSeeThrough)
let fadePale = false;
function fadeTone( m, hex ) {
  m.uniforms.uColor.value.set( hex ).multiplyScalar( fadePale ? 0.4 : 1 );
  m.uniforms.uAlpha.value = fadePale ? 0.05 : FADE_ALPHA;
  m.uniforms.uEdge.value = fadePale ? 0.42 : 0.22;
}
function fadeTheme( theme ) {
  if ( fadePale === ( theme === 'light' ) ) return;
  fadePale = theme === 'light';
  for ( const m of fadeMats.values() ) if ( m.userData.away ) fadeTone( m, m.userData.away );
}
function fadeMaterial( hex, front = false ) {   // (front: all but the tendon, see setSeeThrough)
  const key = hex + '|' + front;
  if ( fadeMats.has( key ) ) return fadeMats.get( key );
  const m = new THREE.ShaderMaterial( {
    uniforms: { uColor: { value: new THREE.Color( hex ) }, ...( front ? {} : { uAlpha: { value: FADE_ALPHA }, uEdge: { value: 0.22 } } ) },
    vertexShader: ( front ? 'attribute vec4 color; varying float vRed; ' : '' ) + 'varying vec3 vN; varying vec3 vV; void main(){ vec4 mv = modelViewMatrix * vec4( position, 1.0 ); vN = normalize( normalMatrix * normal ); vV = normalize( - mv.xyz ); gl_Position = projectionMatrix * mv; ' + ( front ? 'vRed = color.a; ' : '' ) + '}',
    fragmentShader: 'uniform vec3 uColor; ' + ( front ? '' : 'uniform float uAlpha; uniform float uEdge; ' ) + 'varying vec3 vN; varying vec3 vV; ' + ( front ? 'varying float vRed; ' : '' ) + 'void main(){ ' + ( front ? 'if ( vRed < 0.5 ) discard; ' : '' ) + 'float f = 1.0 - abs( dot( normalize( vN ), normalize( vV ) ) ); gl_FragColor = vec4( uColor * ( 0.8 + 0.3 * f ), ' +
      ( front ? `${ FRONT_ALPHA } * ( 1.0 + 2.0 * f * f )` : 'uAlpha + uEdge * f * f' ) + ' );\n#include <colorspace_fragment>\n}',
    transparent: true, depthWrite: false, side: front ? THREE.FrontSide : THREE.DoubleSide,
  } );
  if ( ! front ) { m.userData.away = hex; fadeTone( m, hex ); }
  fadeMats.set( key, m );
  return m;
}

function naturalTones( material ) {
  if ( material === 'tooth' ) {
    return tones( '#FBF9F3', '#FBF9F3', '#D9D6CC', '#B9B4A8', '#6B6358', '#3A332D' );
  }
  // muscles (soft tissue, 2026-12-17): a muted muscle red in the same cel style
  if ( material === 'muscle' ) return deriveTones( '#C9675C', { shadeL: 0.8, shadeHue: 12, cavityL: 0.45, mid: '#BB5B51', line: '#4A1F1A' } );
  return deriveTones( '#F0E4CB', { shadeL: 0.84, shadeHue: 26, cavityL: 0.47, mid: '#E2D2B6', line: '#5A4636' } );
}
// Colour by bone: every bone's own tones, but one shared neutral cavity tone, so the inside
// of an orbit reads as a hollow and not as a dark green or brown stain.
const CODED_CAVITY = '#4A4250';

const FOV = 28;
const FAR = 20; // metres; what lies further from the camera is not drawn (more when the camera may go further, see _updateMaxDistance)
const GHOST_COLOR = '#96929A';
const GHOST_OPACITY = 0.25;
// "Spread apart": each way (ms); a slide of the selected part along a rail, stepped or sent home
// (ms); a tap on a rail's arrow takes the part this share of the rail further.
// What moves and where to is worked out in js/spread.js from the parts' shapes and from the
// region's own description (setSpreadData); nothing in this file knows which region it shows.
const APART_MS = 280;
const SPREAD_OPEN = 0.07; // how far the parts around the selected one open up at most (SpreadWorld rule frontOpen; 0: only what is in the way moves)
const within = ( a, b, d ) => !! a && !! b && b.min.every( ( x, k ) => x <= a.max[ k ] + d && b.max[ k ] >= a.min[ k ] - d );   // (two boxes, no more than d apart)
const CLOSE_MM = 0.35; // (closeFiles) so little of the model in a dot of the picture is close by: three quarters of a metre of the body on the screen. Measured (28 December 2026): there an
// eighth of a muscle's dots looks different on the medium level, of a ligament's a twelfth, of a bone's hardly any
const CLOSE_STRAND_MM = 0.12; // and of nerves and vessels, whose tubes are as round on the medium level: a hand that fills the screen
const CLOSE_SHARE = 0.01; // and so much of the picture shows parts of its file
const TAP_MOST = 280; // ms: how long the spread of the part under a resting finger is worked out ahead (tapAhead), and the longest turn of that work
const TAP_SLICE_MS = 8;
const PLAN_STEPS_FROM = 80; // parts in a spread world above which its plans are made over many turns (_planLater)
const PLAN_SLICE_MS = 12; // ms: the longest turn of that work
const SIDE_SLICE_MS = 7;   // ms: the search for the side a picked part is looked at from takes so long at a time (see focusPart)
const STILL_MOST = 400;    // ms: how long the picture may stand still at most (see holdPicture)
const PLAN_SLICE_FEW = 40; // ms: the same in a world of fewer parts, whose pictures are drawn sooner
// ms from the end of a turn (the last finger lifts, a view is asked for) until the parts go aside for the new view; what
// they do then is worked out meanwhile (_turnSoon). (Person, 2026-12-23: "a small delay so its not constantly updating",
// "like 1 sec")
const SPREAD_PAUSE = 1000;
const RAIL_MS = 180;
const RAIL_STEP = 1 / 3;
// free turning: how near a pole the camera may come (radians; the turn goes on past it)
const FREE_EPS = 1e-4;
const _zAxis = new THREE.Vector3( 0, 0, 1 );
// keepInView: the camera's ease (ms), and how far (px) the part's outline and the middle of an
// arrow stay inside the free area's edge (an arrow is 48 px with 6 px kept clear: 30)
const KIV_MS = 420;
const KIV_PART_PX = 12;
const KIV_ARROW_PX = 30;
const reducedMotion = () => typeof matchMedia === 'function' && matchMedia( '(prefers-reduced-motion: reduce)' ).matches;

// adds the offset o (or nothing) to the points a[ from .. to ) (x, y, z after each other)
function addOffset( a, from, to, o ) {
  if ( ! o ) return;
  for ( let i = from; i < to; i += 3 ) { a[ i ] += o.x; a[ i + 1 ] += o.y; a[ i + 2 ] += o.z; }
}

const noRaycast = () => {};
const ease = ( k ) => ( k < 0.5 ? 4 * k * k * k : 1 - Math.pow( - 2 * k + 2, 3 ) / 2 );

// Frame rate of motion, for the small readout on the page. The view draws on demand, so the time
// between two frames is a frame time only when they were drawn back to back: the later one was
// asked for while the earlier, a moving one, was being drawn, or within about one screen refresh
// after it was finished (input events arrive about once per refresh, so a zoom by smooth wheel or
// pinch, which has no glide, still counts). How soon the next frame was asked for is what decides,
// not how long frames take: so the follow window is the screen's refresh interval, learned once
// at the start and only ever made shorter. Pauses of the hand, the sharp frame after a movement,
// frames started by a timer and the separate notches of a notched mouse wheel are left out.
// Costs a few additions per frame, has no timer of its own, never asks for a frame, and reports
// about twice a second while the model moves.
const median = ( a ) => {
  const s = Array.from( a ).sort( ( x, y ) => x - y ), k = s.length >> 1;
  return s.length % 2 ? s[ k ] : ( s[ k - 1 ] + s[ k ] ) / 2;
};
// The frame rate of a window without its longest tenth of intervals (at least one): a flight
// often starts with a long frame or two that come from page work (the card, the list), not from
// drawing; the detail governor must judge sustained speed only. `kept` holds the first intervals
// of the window (at most 128); when there were more, the mean of the kept ones stands for the rest.
function steadyRate( kept, n, ms ) {
  if ( ! n || ! ( ms > 0 ) ) return 0;
  const k = Math.max( 1, Math.ceil( 0.1 * n ) );
  if ( k >= n ) return 1000 * n / ms;
  const all = Array.from( kept );
  if ( n > all.length && all.length ) {
    const mean = all.reduce( ( a, b ) => a + b, 0 ) / all.length;
    for ( let i = all.length; i < n; i ++ ) all.push( mean );
  }
  all.sort( ( a, b ) => b - a );
  let rest = 0;
  for ( let i = k; i < all.length; i ++ ) rest += all[ i ];
  return rest > 0 ? 1000 * ( n - k ) / rest : 1000 * n / ms;
}
export class FpsMeter {

  constructor( report ) {
    this.report = report; // ( framesPerSecond, live, fresh, ms, n, steady ) => void
    this.value = 0; // last reported figure (0: nothing measured yet)
    this.steady = 0; // the same window without its longest intervals (see steadyRate)
    this.live = false; // a movement is being measured (the readout is lit)
    this.last = 0; // animation-frame time of the previous moving frame, ms (0: not known)
    this.sum = 0; // ms of the intervals counted so far in the open window
    this.n = 0; // intervals counted so far in the open window
    this.first = 0; // animation-frame time at which the window's first counted interval began
    this.dts = new Float32Array( 128 ); // the intervals of the open window (any beyond 128 are not kept)
    // a fast window only ever lowers the refresh (see _report); the learning sets it to the value
    // two samples agreed on (afterwards only a shorter sample replaces it), which can be longer
    // than a value a fast window set before anything was learned
    this.refresh = 1000 / 60; // the screen's refresh interval, ms (learned by the viewer)
    this.learned = false;
    this.period = Math.min( 50, this.refresh ); // follow window: a frame asked for sooner than this (+3 ms) follows
  }

  // The next frame was asked for `gap` ms after the previous moving frame was finished; ts: its
  // animation-frame time, endAt: when the previous frame was finished. A frame asked for after
  // the previous one was finished (by input, not by the movement itself) must also have run at
  // the first refresh that the work of the previous frame allows: when drawing takes almost a
  // whole refresh, a separate wheel notch still arrives inside the follow window, but its frame
  // runs refreshes later than the work explains (it waited for the hand), so it does not follow.
  // Frames asked for while the one before was being drawn (a drag, a glide, a flight) always
  // follow, however long they take.
  follows( gap, ts, endAt ) {
    if ( ! ( gap < this.period + 3 ) ) return false;
    if ( gap >= 0 && ts && this.last && endAt > this.last ) {
      const need = Math.max( 1, Math.ceil( ( endAt - this.last ) / this.refresh - 0.1 ) );
      if ( Math.round( ( ts - this.last ) / this.refresh ) > need ) return false;
    }
    return true;
  }

  // the refresh interval measured from empty animation frames
  learn( ms ) {
    if ( ! ( ms > 3 && ms < 50 ) ) return false;
    this.refresh = ms;
    this.period = Math.min( 50, this.refresh );
    this.learned = true;
    return true;
  }

  // A moving frame was drawn. ts: its animation-frame time (nothing when a timer started it);
  // follows: it was drawn back to back with the moving frame before it.
  frame( ts, follows ) {
    if ( ! ts ) { this.last = 0; return; }
    const dt = ts - this.last;
    if ( follows && this.last && dt > 0 && dt < 300 ) {
      if ( ! this.n ) this.first = this.last;
      if ( this.n < this.dts.length ) this.dts[ this.n ] = dt;
      this.sum += dt;
      this.n ++;
      // half a second of frames, or (slow, jerky drags) 8 frames spread over half a second
      if ( this.sum >= 500 || ( this.n >= 8 && ts - this.first >= 500 ) ) this._report( true );
    }
    this.last = ts;
  }

  // The movement is over (the sharp frame is drawn, or drawing stopped): the tail of the movement
  // is reported if it holds 8 intervals or more and either a quarter of a second of them or the
  // only measure of this movement; anything less is forgotten, so it can never be mixed into the
  // next movement. The readout dims.
  settle() {
    this.last = 0;
    if ( this.n >= 8 && ( this.sum >= 250 || ! this.live ) ) { this._report( false ); return; }
    this.sum = 0; this.n = 0;
    if ( this.live ) { this.live = false; this.report( this.value, false, false, 0, 0, this.steady ); }
  }

  // A frame that is not part of the movement was drawn: the next interval is not a frame time.
  skip() { this.last = 0; }

  // Forget the open window without reporting (the figure and the lit state stay); the next
  // interval is not counted either (what is drawn has just changed).
  drop() { this.sum = 0; this.n = 0; this.last = 0; }

  _report( live ) {
    const ms = this.sum, n = this.n;
    const kept = this.dts.subarray( 0, Math.min( n, this.dts.length ) );
    // a screen faster than was learned (or than the start value): follow it
    const med = median( kept );
    if ( med < 0.75 * this.refresh ) this.refresh = Math.max( 4, med );
    this.period = Math.min( 50, this.refresh );
    this.value = 1000 * n / ms;
    this.steady = steadyRate( kept, n, ms );
    this.sum = 0; this.n = 0;
    this.live = live;
    this.report( this.value, live, true, ms, n, this.steady );
  }

}

export class Viewer {

  constructor( canvas, manifest, opts = {} ) {
    this.canvas = canvas;
    this.manifest = manifest;
    this.look = manifest.anime_look;
    this.opts = opts;
    this.layerOff = new Set( opts.layerOff || [] ); // the layers turned off (setLayerOff)
    this.section = opts.section || SKULL;
    const section = this.section;
    this.listeners = {};

    // stencil: the x-ray of a selected part shows only where another part is in front of it
    const smooth = opts.antialias !== false;
    this.picture = new Picture( canvas, { smooth, own: opts.ownPicture !== false } );
    const renderer = new THREE.WebGLRenderer( this.picture.options( smooth ) );
    renderer.setClearColor( 0x000000, 0 );
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    this.renderer = renderer;
    this.picture.of( this );
    this.antialias = this.picture.samples > 0;
    this.shaderPath = 'cel shader';
    renderer.debug.onShaderError = ( gl, program, vs, fs ) => {
      const log = ( gl.getShaderInfoLog( vs ) || '' ) + ( gl.getShaderInfoLog( fs ) || '' ) + ( gl.getProgramInfoLog( program ) || '' );
      this.shaderError = log.slice( 0, 400 );
      // three.js logs nothing itself while this handler is set: report it (the self-test's
      // 'no console errors' check and the browser console both see it)
      // the outlines' batch (edge-ink.js _makeBatch): the parts one by one as before, nothing else changes
      if ( ( gl.getShaderSource( fs ) || '' ).includes( '// ink-batch' ) ) {
        console.error( 'ink outline batch shader failed, drawing the parts one by one: ' + this.shaderError );
        if ( this.ink ) this.ink.noBatch = true;
        setTimeout( () => this.requestRender(), 0 );
        return;
      }
      // the parts drawn together (js/together.js): every part on its own as before, nothing else changes
      if ( ( gl.getShaderSource( fs ) || '' ).includes( '// drawn-together' ) ) { this.together.fail( 'its shader: ' + this.shaderError ); return; }
      // the ink outlines' own shaders: the hull outlines take over, the cel look stays
      if ( ( gl.getShaderSource( fs ) || '' ).includes( '// edge-ink' ) ) {
        console.error( 'ink outline shader failed, using the hull outlines: ' + this.shaderError );
        if ( this.ink ) this.ink.failed = true;
        setTimeout( () => this.requestRender(), 0 );
        return;
      }
      console.error( 'cel shader failed to compile or link, using the fallback: ' + this.shaderError );
      if ( ! this.fallback ) setTimeout( () => this.useFallback( 'shader compile failed' ), 0 );
    };

    this.scene = new THREE.Scene();
    this.camera = new THREE.PerspectiveCamera( FOV, 1, 0.01, FAR );
    // before OrbitControls is made: it reads the camera's up once
    this.camera.up.copy( section.frame );
    this.frameQ = new THREE.Quaternion().setFromUnitVectors( section.frame, new THREE.Vector3( 0, 1, 0 ) ); // world -> section frame
    this.frameQi = this.frameQ.clone().invert();
    this.scene.add( this.camera );
    const ghost = section.ghost ? manifest.ghost : null;
    this.ghostModel = ghost?.mirror === 'x' && Number.isFinite( ghost.mirror_x ) ? ghost : null;
    this.root = new THREE.Group();
    this.scene.add( this.root );

    // the opposite arm and leg (js/joined.js addTwins): shown, unless they are switched off (setBothSides)
    this.bothSides = opts.bothSides !== false;
    this._setBounds();
    // shading style (a testing option): its defaults first, URL tuning may override them later
    this.style = STYLES[ opts.style ] ? opts.style : DEFAULT_STYLE;
    for ( const [ k, v ] of Object.entries( STYLE_DEFAULTS[ this.style ] ) ) shared[ k ].value = v;
    shared.uSutK.value = section.sutK;

    const controls = new OrbitControls( this.camera, canvas );
    controls.enableDamping = true;
    controls.dampingFactor = 0.14;
    controls.rotateSpeed = 0.9;
    controls.zoomSpeed = 1.1;
    controls.panSpeed = 0.9;
    controls.minDistance = section.minDistance;
    controls.maxDistance = section.maxDistance;
    // A camera standing exactly at the nearest or farthest distance (a step back by keepInView
    // stops at maxDistance) reads back from its position a hair beyond it (2.4000000000000004 for
    // 2.4); the controls then clamp it, call that a zoom and ask for a frame, the next frame reads
    // it back beyond again, and the view never rests (an idle redraw every rest timer: battery).
    // A clamp of less than a billionth is no move: the distance is left as it is.
    const clampDistance = controls._clampDistance.bind( controls );
    controls._clampDistance = ( dist ) => {
      const r = clampDistance( dist );
      return Math.abs( r - dist ) <= 1e-9 * Math.max( 1, Math.abs( dist ) ) ? dist : r;
    };
    controls.target.copy( this.center );
    // The controls listen for moves and releases on the whole document (from their first press):
    // a second finger resting on a panel (the tab, the card, an arrow being dragged) would be taken
    // for the camera's own and throw the model round. Only their own pointers reach them.
    for ( const n of [ '_onPointerMove', '_onPointerUp' ] ) {
      const f = controls[ n ];
      controls[ n ] = ( e ) => { if ( controls._pointers.includes( e.pointerId ) ) f( e ); };
    }
    // Free turning (owner, 2026-12-07): over the top and under the bottom without a stop. The
    // controls keep their own turning about the up axis (one finger, damping, the keys); only
    // their stop at the poles goes: their polar limits are lifted, and their spherical's
    // makeSafe() takes a turn that goes past a pole to the other side of it (theta + PI, the
    // distance from the pole mirrored) with the camera's up vector turned over, so the picture
    // goes on without a jump and the model then shows upside down. While turned over (flipped)
    // the turns a finger or a key asks for are mirrored, so the model still follows the finger.
    // A flight (a view button, Reset, a list pick) rolls the camera back upright on its way.
    controls.minPolarAngle = - Infinity;
    controls.maxPolarAngle = Infinity;
    this.flipped = false;
    const sph = controls._spherical;
    sph.makeSafe = () => {
      let over = false;
      if ( sph.phi < 0 ) { sph.phi = - sph.phi; over = true; } else if ( sph.phi > Math.PI ) { sph.phi = 2 * Math.PI - sph.phi; over = true; }
      if ( over ) {
        sph.theta += Math.PI;
        this.flipped = ! this.flipped;
        this.camera.up.negate();
        // what is left of the turn (the glide) goes on the same way on screen
        controls._sphericalDelta.theta *= - 1;
        controls._sphericalDelta.phi *= - 1;
        this.flips = ( this.flips || 0 ) + 1;
      }
      sph.phi = Math.max( FREE_EPS, Math.min( Math.PI - FREE_EPS, sph.phi ) );
      return sph;
    };
    for ( const n of [ '_rotateLeft', '_rotateUp' ] ) {
      const f = controls[ n ].bind( controls );
      controls[ n ] = ( a ) => f( this.flipped ? - a : a );
    }
    // Momentum (his ask 2026-12-16: "preserved momentum ... with viewport interactions"): a flick
    // of the model goes on turning (or moving, or zooming) after the fingers let go and slows to a
    // stop, as a flicked page does on the iPad. What the fingers asked of the controls in their
    // last tenth of a second gives the speed (only the moves of fingers: keys, the wheel, flights
    // and the self-test are not logged); _stepGlide() feeds that speed back, falling away by
    // e^(-t/GLIDE.tau), until it is below a third of a pixel a frame. It then ends by itself, so
    // the view still comes to rest and stops drawing (the 2026-12-08.92 battery fix). A finger on
    // the model, a flight or a tap stops it at once.
    this._glide = null;
    this._flick = { log: [], dist: 0 };
    this._landing = { ms: 0, theta: 0, phi: 0, pan: new THREE.Vector3() }; // what the last frame left of a turn, and the time it still has (_land)
    this._gapMs = 16.7; this._workMs = 0; // the last frame: ms since the one before it, ms of the page's own work in it (_spareMs)
    const logged = ( n, k, get ) => {
      const f = controls[ n ].bind( controls );
      controls[ n ] = ( ...a ) => {
        const v = get( ...a );
        // (a finger still on the model as a page of notes comes over it: measured on a canvas without a height, the shortest way is
        // endless. The camera went with it and the model was gone until the app was loaded again)
        if ( ! canvas.clientHeight || ! [ v ].flat().every( Number.isFinite ) ) return;
        if ( controls._pointers.length && ! this._ownUpdate ) {
          const F = this._flick, t = performance.now();
          F.log.push( { t, n: controls._pointers.length, k, v } );
          F.dist += Math.abs( this._glidePx( k, v ) );
          while ( F.log.length > 64 ) F.log.shift();
        }
        return f( ...a );
      };
    };
    logged( '_rotateLeft', 'l', ( a ) => a );
    logged( '_rotateUp', 'u', ( a ) => a );
    logged( '_pan', 'p', ( x, y ) => [ x, y ] );
    logged( '_dollyIn', 'z', ( s ) => Math.log( s ) );
    logged( '_dollyOut', 'z', ( s ) => - Math.log( s ) );
    // The user takes the camera when a gesture really moves it (a 'change' between the controls'
    // start and end that the viewer did not cause itself): a flight in progress stops and the
    // framing markers go. A gesture that moves nothing changes nothing, so a tap during a flight
    // ("Only this", a list pick) no longer stops it half-way. A tap (the rule of wirePointer in
    // main.js: at most 8 px within 300 ms; a finger seldom stays on the same pixel) puts back what
    // a pixel or two of movement took, through tap(), so a part framed on its own is still
    // framed again when the free area changes; a drag or a wheel step moves the camera and the
    // markers stay cleared. What the viewer held at the gesture's start is kept until the next start.
    this._held = null;
    this._ownUpdate = false; // the viewer itself is calling controls.update()
    let gesture = false;
    controls.addEventListener( 'change', () => {
      if ( gesture && ! this._ownUpdate ) {
        // the flight keeps the time it stands still from: that of the last frame it drew (its
        // start when it drew none), not this moment, which can be a frame or more later; a tap
        // puts it back from where it stood (see tap())
        if ( this.tween ) this.tween.stoppedAt = this.tween.at ?? this.tween.t0;
        this.tween = null; this.focusId = null; this.framed = false; this.placed = null;
        // a sideways move by her while a part is selected: the pivot lets the view be at once
        if ( this._held && this.selected && controls.target.distanceTo( this._held.target ) > 1e-6 ) this._pivotHold = this.selected;
        if ( this._maxAt && this._maxAt.distanceToSquared( controls.target ) > 1e-10 ) this._updateMaxDistance(); // (moved sideways: see there)
      }
      this.requestRender( true, true );
    } );
    controls.addEventListener( 'start', () => {
      gesture = true;
      if ( this._focusWait ) this._focusWait = this.focusId = null; // (see focusPart)
      this._glide = null; // a finger on the model catches a glide
      this._flick = { log: [], dist: 0 };
      // after a rest the controls still hold the damping of the last sharp frame (worked out from
      // the long time before it): the first move of a drag turns as at 60 frames a second
      if ( ! this._wasMoving ) controls.dampingFactor = 0.14;
      this._updateMaxDistance();
      this._held = { focusId: this.focusId, framed: this.framed, placed: this.placed, tween: this.tween, pos: this.camera.position.clone(), target: controls.target.clone(), off: { ...this.offset }, end: 0,
        up: this.camera.up.clone(), flipped: this.flipped };
    } );
    controls.addEventListener( 'end', () => {
      gesture = false;
      this._glide = this._flickOf();
      if ( this._glide ) this.requestRender( true, true );
      if ( this._held ) this._held.end = performance.now();
      // she moved the view sideways (the target moved): the view stays where she put it, the
      // pivot no longer pulls it back to the selected part (until another part is selected)
      if ( this._held && this.selected && controls.target.distanceTo( this._held.target ) > 1e-6 ) this._pivotHold = this.selected;
      this._turnedAt = performance.now();
      this._turnSoon();
    } );
    this.focusId = null; // part the camera was last framed on by focusPart, until the user moves it
    this.focusSide = null; // and the side found for it then (js/side.js): { id, theta, phi, study }
    this._focusWait = null; // the part whose outline is drawn first (see focusPart)
    // the camera sits where a framing of the shown parts put it (isolate(), frameShown(), a view
    // button while keeping), until the user moves the camera; see fitId and reframe()
    this.framed = false;
    // the camera sits on a place of a part (js/feat_landmarks.js look): { part, again( ms ), follow( ms, bars ) }, until
    // any other flight or the user moves it. again() keeps the place in the free area when that changes; follow() goes with
    // the part when the spread moves it (keepInView does nothing else meanwhile).
    this.placed = null;
    // "Only this" was used: the parts shown are the ones the user keeps; picks from the list add to them
    this.keeping = false;
    this._viewName = null; // the marked view (see viewName)
    this.controls = controls;

    // state
    this.parts = new Map(); // id -> { def, mat, hullMat, mesh, hullMesh, hidden, tones }
    this.lookMode = 'natural';
    this.theme = 'dark';
    this.outlines = true;
    this.outlinesAsked = true;   // the user's own switch (setOutlines)
    this.selected = null;
    this.level = null;
    this.treesReady = false;
    this.stressCount = 1;
    this.stressGroups = [];
    this.ghostOn = false;
    this.ghostScene = null;
    this._ghostLoad = null;
    this._shownCount = 0;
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
    this._wasMoving = false; // the last frame drawn was a moving one
    this._askedAt = 0; // when the pending frame was asked for, ms
    this._endAt = 0; // when the last frame was finished, ms
    this._frameAt = 0; // animation-frame time of the last frame drawn, ms (the glide's clock)
    this._treesBuilding = false; // bounds trees of the level on screen are being built
    this._learnFrom = null; // what armed the learning of the refresh: 'trees' or 'timer'
    this._learn = { started: 0, done: 0, want: false, sampling: false, cand: null, timer: 0 }; // samples of it (see _learnOnce)
    this._parsing = 0; // model files being parsed now
    this.fpsMeter = new FpsMeter( ( fps, live, fresh, ms, n, steady ) => this.emit( 'fps', { fps, live, fresh, ms, n, steady } ) );
    // size of the moving picture, a factor on the moving pixel ratio (the detail governor sets it)
    this.moveScale = 1;
    // ... and its steps between sharp and 1x (see lowRatio): one ladder for the frames of a Play, one for every other
    // movement, each begun from what this device learned in this view before (option moveStart: { t, p })
    this.moveSize = {
      turn: new MoveSize( { steps: DYN_STEPS, start: opts.moveStart?.t } ),
      play: new MoveSize( { steps: DYN_STEPS, start: opts.moveStart?.p } ),
    };
    this._dynKind = 'turn';
    this._dyn = this.moveSize.turn.step;
    this._poseSeen = null; this._poseAt = - Infinity; // the Play's last pose seen by a frame, and when
    // levels kept in memory (option keepLevels): name -> { geoms: id -> geometry, ... }
    this.kept = new Map();
    this._set = null; // the one on screen
    this.parseCount = 0; // GLB files parsed so far (a test hook: a kept level is never parsed again)
    // "Spread apart" (see the section of that name): on, the centre part, the target offsets
    // (part id -> Vector3, model metres; empty while off), the offsets on screen (cur), the
    // animation in progress and the value k on screen (u, the shading's uApart)
    this.spreadScale = 1;
    this._ap = { on: false, id: null, to: new Map(), cur: new Map(), anim: null, u: 0, paths: new Map(), plan: null, computeMs: 0, solidMs: 0,
      rails: [], rail: { i: - 1, t: 0 }, settled: false, rest: new THREE.Vector3(), applied: new Set(), slid: new Map(),
      // her own moves against the automatic spreads (see _apartNext, _railReturn): base: the
      // state before the selected part's own spread (null: everything home), baseId: that part,
      // hand: she slid something since it was selected; seq counts events, selSeq: the
      // selection's; handAt: part -> seq of its last slide by hand; slideBase: part -> { to, seq },
      // every offset as it stood when that part left its place on its rails; anew: the selected part's own spread is laid
      // out once more, for another view (_apartAgain)
      base: null, baseId: null, anew: false, hand: false, seq: 0, selSeq: 0, handAt: new Map(), slideBase: new Map(),
      // eye: the one the parts stand aside for (SpreadWorld.eyeOf); looked: { eye, seen } another one from which the
      // selected part shows well enough as they stand (see _turnSoon)
      eye: null, looked: null };
    this._turn = null; // the spread's next step for a view that was turned, on its way (see _turnSoon)
    this._turnedAt = - Infinity; // when the last turn ended (SPREAD_PAUSE)
    // the camera eases to keep the selected part and its arrows in view at the end of a spread
    // or a slide (keepInView; false: never, as some older test cases expect)
    this.keepView = true;
    // a view of several regions (js/main.js): a part picked from the list does not turn the view, see _focusPart
    this.keepAngle = false;
    this._fingers = new Set(); // pointers pressed anywhere on the page now (see keepInView)
    this._kivWant = false;
    {
      const down = ( e ) => { if ( e.pointerType !== 'mouse' || e.buttons ) this._fingers.add( e.pointerId ); };
      const up = ( e ) => {
        if ( ! this._fingers.delete( e.pointerId ) || this._fingers.size ) return;
        if ( this._kivWant ) setTimeout( () => this.keepInView(), 60 );
      };
      window.addEventListener( 'pointerdown', down, true );
      for ( const n of [ 'pointerup', 'pointercancel' ] ) window.addEventListener( n, up, true );
      window.addEventListener( 'blur', () => this._fingers.clear() );
    }
    // the region's own description for the spread (setSpreadData) and the solid model made from it
    this._spreadData = null;
    plansLost( () => { if ( this.treesReady ) this._solidsSoon(); } ); // (the worker is given up: the solids are made ahead here)
    this._spreadWorld = null; this._spreadWorlds = null;
    // selecting a part spreads around it (the page's default; false: only "Spread apart" does)
    this.spreadOnSelect = true;
    this.spreadTogether = true; // (all that is on spreads as one world, see _layered)
    this.spreadThen = false; // (a stored view of one layer: as it was spread before 2026-12-28, until another part is picked or all is put back)
    // the selected part is the camera's pivot: the view glides to centre on it and turning goes
    // round it (also as it moves out when spread) until it is deselected; then the pivot glides
    // back to the middle of the model (the page's default; false: the camera stays where it is)
    this.pivotOnSelect = true;
    this._pivotBack = false;
    this._litKind = null; // the kind of the parts of a whole that is lit (setLit)
    this._rest = null;     // "Only this": { kind: the layer it hides, gone: what was hidden before it } (keepOnly)
    this.restPale = false; // its switch: the other layers stand pale round it (setRestPale); off: nothing but the part
    this._pivotHold = null; // the selected part whose view she moved sideways (see the controls' 'end')

    const naturalBy = { bone: naturalTones( 'bone' ), tooth: naturalTones( 'tooth' ), muscle: naturalTones( 'muscle' ) };
    for ( const def of [ ...manifest.parts, ...( manifest.auxParts || [] ) ] ) {
      const isTooth = def.material === 'tooth';
      const mat = makeCelMaterial( isTooth, this.style, opts.debug );
      // every layer is shaded smoothly (person, 2026-12-22); the cut views of "See inside" stay flat, as textbook
      // diagrams of a cut are drawn. ?smooth=none shows the flat look (a look check, not a setting)
      const flatLook = this.section.cutOf || new URLSearchParams( location.search ).get( 'smooth' ) === 'none';
      mat.uniforms.uSmooth.value = flatLook ? 0 : 1;
      if ( def.material !== 'muscle' ) {
        // (all but muscles: a softer light, and the shade in the part's own warm tone)
        mat.uniforms.uSmoothAB.value.set( 0.30, 0.85 );
        mat.uniforms.uSmoothWarm.value = 1;
      }
      // (bones and teeth: half of the shape normal, which evens out the facets of large triangles. Not the layers
      // that bend in Play: muscle_motion.js turns their ordinary normal along, the shape normal stays as it was)
      if ( isTooth || def.material === 'bone' ) mat.uniforms.uSmoothN.value = 0.5;
      // (soft tissue: both faces of its thin sheets are lit; into a bone one looks through an opening, which stays deep)
      else mat.uniforms.uBackLit.value = 1;
      if ( section.noMidtone.test( def.id ) ) mat.uniforms.uSoftK.value = 0;
      if ( section.midline.test( def.id ) ) mat.uniforms.uMidline.value = 1;
      if ( section.midlineCurve[ def.id ] ) { mat.uniforms.uMidC.value.fromArray( section.midlineCurve[ def.id ] ); mat.uniforms.uMidBand.value = 1; }
      if ( section.face.test( def.id ) ) mat.uniforms.uFace.value = 1;
      if ( section.side.test( def.id ) ) mat.uniforms.uSide.value = 1;
      if ( def.id === section.sideFront ) mat.uniforms.uSideF.value = 1;
      mat.uniforms.uSutOffK.value = section.sutureOffset[ def.id ] ?? 1;
      if ( section.vault.test( def.id ) ) mat.uniforms.uVault.value = mat.uniforms.uSutN.value = 1;
      if ( section.openOut.test( def.id ) ) mat.uniforms.uOpenOut.value = 1;
      const hullMat = makeHullMaterial();
      // a part with its own natural colour (the inside of bone: marrow, cartilage, vessels) keeps it in the natural look
      const natural = def.natural ? deriveTones( def.natural, { cavity: CODED_CAVITY } ) : naturalBy[ isTooth ? 'tooth' : def.material === 'muscle' ? 'muscle' : 'bone' ];
      const coded = deriveTones( def.color, { cavity: CODED_CAVITY } );
      this.parts.set( def.id, { def, mat, hullMat, natural, coded, mesh: null, hullMesh: null, hidden: false } );
    }
    // (2026-12-21, the person: "Only during Play") the bones of the regions a view's muscles move or move on
    // (js/sections.js auxMembers) are loaded hidden: not drawn, counted or picked until a Play shows them (auxOn)
    const auxIds = new Set( ( manifest.auxParts || [] ).map( ( p ) => p.id ) );
    for ( const m of manifest.members || [] ) if ( m.aux ) for ( const id of m.parts ) { const q = this.parts.get( id ); if ( q && auxIds.has( id ) ) q.aux = m.id; }
    this.auxOn = null; // the aux regions shown now (a Set of member ids), or null
    // the left arm and leg: id -> its part. auxIn: one of a region around, hidden in any case
    this.twins = new Map( [ ...this.parts ].filter( ( [ , p ] ) => p.def.mirror_of ) );
    for ( const p of this.twins.values() ) { if ( p.aux ) p.auxIn = p.aux; if ( this._unshaped( p ) ) p.missing = true; }
    this._sideAux();
    // (2026-12-22) the bones of a view without the bones layer (js/joined.js playParts): only a Play reckons with them
    // (js/muscle_motion.js). They are not among the parts above and have no place in the scene: part id -> { def, aux, mesh: { geometry } }
    this.playParts = manifest.playParts?.length ? new Map( manifest.playParts.map( ( p ) => [ p.def.id, { ...p, mesh: null } ] ) ) : null;
    // the selection's look (read by the self-test): its outline colour and width
    this.highlight = { color: SEL_COLOR, rim: SEL_RIM_COLOR, width: SEL_WIDTH, rimWidth: SEL_WIDTH + SEL_RIM, pulseMs: SEL_PULSE_MS };
    this._pulse = null; // { id, t0 }: the soft pulse of a new selection
    // The blue outline of the selected part and its dark rim: its hull, drawn after the x-ray
    // without the depth test, only where the stencil does not hold 1. The selected part's own
    // surface (where it is the nearest) and the x-ray (where others hide it) both mark 1, so
    // exactly the band round its whole shape on screen is left. The rim first, a little wider;
    // the blue over it.
    const selHull = ( color, width, order ) => {
      const m = new THREE.Mesh( new THREE.BufferGeometry(), makeHullMaterial() );
      const mat = m.material;
      mat.uniforms.uColor.value.copy( color );
      mat.uniforms.uWidth.value = width;
      Object.assign( mat, { transparent: true, depthTest: false, depthWrite: false, stencilWrite: true, stencilRef: 1,
        stencilFunc: THREE.NotEqualStencilFunc, stencilFail: THREE.KeepStencilOp, stencilZFail: THREE.KeepStencilOp, stencilZPass: THREE.KeepStencilOp } );
      m.raycast = noRaycast;
      m.renderOrder = order;
      m.matrixAutoUpdate = false;
      m.visible = false;
      this.root.add( m );
      return m;
    };
    this.selRim = selHull( SEL_RIM_COLOR, SEL_WIDTH + SEL_RIM, 4 );
    this.selLine = selHull( SEL_COLOR, SEL_WIDTH, 5 );
    // see-through layer of the selected part where other parts cover it
    this.xray = new THREE.Mesh( new THREE.BufferGeometry(), makeXrayMaterial( SEL_COLOR ) );
    this.xray.material.uniforms.uAlpha.value = SEL_XRAY_ALPHA;
    this.xray.raycast = noRaycast;
    this.xray.renderOrder = 3;
    this.xray.matrixAutoUpdate = false;
    this.xray.visible = false;
    this.root.add( this.xray );
    // these three mark one part; a question about several parts has a set for each (_markSet), with the same materials
    this._marks = [ { xray: this.xray, rim: this.selRim, line: this.selLine, part: null } ];
    // what the first tap draws with is made ready before it (js/ahead.js)
    this.ahead = new DrawnAhead( this );
    const some = [ ...this.parts.values() ][ 0 ];
    if ( some ) this.ahead.add( some.mat ); // (a picked part is drawn on its own: js/together.js)
    for ( const m of [ this.xray, this.selRim ] ) this.ahead.add( m.material ); // (selLine has selRim's program)
    if ( new Set( manifest.parts.map( ( p ) => p.layer ) ).size > 1 ) this.ahead.add( fadeMaterial( fadeColour( manifest.parts[ 0 ] ) ), null, true ); // (a whole that a card's row lights, and "Only this" with its switch on, leave the other layers pale)
    this.innerLines = new InnerLines( this ); // inner lines: drawn where the outline hulls are drawn
    this.riders = new Riders( this );
    this.on( 'trees', () => this.riders.treesCame() );
    // the ink outlines: drawn from what is on screen, so a line holds where parts touch or overlap;
    // while they are drawn the hulls are not (the hulls' 'visible' still says which parts have an outline)
    this.ink = new EdgeInk( this );
    this._slots = new Map( [ ...this.parts.keys() ].map( ( id, i ) => [ id, i ] ) );
    // the parts that look alike are drawn in one go (together=0 in the address: each on its own, as before)
    this.together = new Together( this, { off: opts.together === false, lighter: opts.lighter !== false, seen: opts.seen !== false } );
    this.once = new Once( this, { off: opts.once === false } );
    this.awake = new Awake( this, { off: opts.awake === false } );
    if ( some ) this.together.readyAhead( this.ahead, some.mat, new Set( manifest.parts.map( ( p ) => p.layer ) ).size > 1 ? fadeMaterial( fadeColour( manifest.parts[ 0 ] ) ) : null );
    // (a part that a Play bends is drawn on its own into the outlines' map as well)
    for ( const strand of new Set( [ ...this.parts.values() ].map( ( p ) => p.def.layer === 'nerve' || p.def.layer === 'vessel' ) ) ) this.ahead.add( this.ink.idMaterial( 0, false, strand ), null, true, { layer: ID_LAYER } );

    canvas.addEventListener( 'webglcontextlost', ( e ) => {
      e.preventDefault();
      this.contextLost ++;
      this.emit( 'context', { lost: true } );
    } );
    canvas.addEventListener( 'webglcontextrestored', () => {
      this.contextRestored ++;
      this.picture.again();
      this.once.again();
      this.ahead.again();
      this.emit( 'context', { lost: false } );
      this.requestRender();
    } );

    this.resizeObserver = new ResizeObserver( () => this.resize() );
    this.resizeObserver.observe( canvas );
    this.resize();
    if ( opts.forceToon ) this.useFallback( 'forced by URL' );
  }

  on( name, fn ) { ( this.listeners[ name ] ||= [] ).push( fn ); }
  emit( name, ...data ) { ( this.listeners[ name ] || [] ).forEach( ( fn ) => fn( ...data ) ); }

  // the part framed on its own: exactly one part shown and the framing marker set (else null)
  get fitId() { return this.framed ? this._soloPart() : null; }

  // The speed test owns rendering while it runs. It uses the section's spread behavior.
  get testing() { return this._testing; }
  set testing( on ) {
    this._testing = on;
    if ( on && this._ap ) this._apartAim( null, 0 );
  }

  // while the model moves. (2026-12-18, perf: the person saw the model go blurry on every turn, and each switch
  // between a half-size moving picture and the sharp one re-made the whole canvas, a stall of its own at the start
  // and the end of every drag, slider move and animation.) Now the moving picture is the sharp one, so nothing
  // changes when a movement starts or stops; only when the detail governor finds movement slow (moveScale under 1)
  // does it get smaller: one step to the old moving picture (1 CSS px a pixel), then three quarters of that. A
  // screen of 1 or less keeps the old sizes (moveScale times its own).
  // (2026-12-18, perf pass 2) Between the sharp picture and the 1x one, the moving picture follows the frame rate
  // (this._dyn, 0 sharp .. DYN_STEPS 1x): when moving frames come slower than the screen's refresh, one step smaller
  // (at most one step in 0.4 s); when they come fast again, one step back after 2 s. A heavy view (several regions
  // and layers, a muscle playing) moves smoothly at a softer picture; a light one stays sharp. At rest: always sharp.
  // (2026-12-23, steady 60 frames a second) The steps are js/movesize.js now. What it adds: the step is remembered
  // per view from one visit to the next (every visit began sharp and went down again, three dips and three re-made
  // canvases at the first turn); and a smaller picture is kept only when it made frames faster. While a Play moves
  // many muscles the page's own work holds the frames back, not the picture's size: the picture went soft all the
  // same and bought nothing. Now it is tried once, measured against the sharp picture, and stays sharp. The frames
  // of a Play have a ladder of their own for that (this._dynKind, see _frame): what holds a Play back says nothing
  // about plain turning.
  // (2026-12-28) A step no longer re-makes the canvas, nor does the start or the end of a movement: js/picture.js.
  get lowRatio() { return this._lowAt( this._dyn || 0 ); }
  _lowAt( step ) {
    const base = Math.min( window.devicePixelRatio || 1, 1 ), hi = this.highRatio, s = this.moveScale;
    if ( hi <= base ) return base * s;
    if ( s >= 1 ) return Math.round( ( hi - ( hi - base ) * step / DYN_STEPS ) * 100 ) / 100;
    return s >= 0.75 ? base : base * 0.75;
  }
  // one moving frame drawn dt ms after the one before it: the moving picture's step (see lowRatio)
  _dynFrame( dt ) {
    if ( this.near && ! this._finePace( dt ) ) return;
    if ( this.forcedRatio || this.moveScale < 1 || this.highRatio <= Math.min( window.devicePixelRatio || 1, 1 ) ) return;
    this.moveSize[ this._dynKind ].frame( dt, this.fpsMeter.refresh || 16.7, performance.now() );
  }
  // The finer shapes of what is looked at closely (lay) are drawn while the model moves, too, as long as the frames come in time with them. If
  // they come late, that is what goes first, before the picture gets smaller: the moving picture is of the whole level's shapes then, for
  // ten minutes. False: late, and not to be put down to the picture's size
  _finePace( dt ) {
    const T = this.together, F = this._pace ||= { ema: 0, n: 0, until: 0 }, t = performance.now(), R = this.fpsMeter.refresh || 16.7;
    if ( ! T.fineMoving ) { if ( t < F.until ) return true; T.fineMoving = true; F.n = 0; }
    if ( ! T.last.fine ) { F.n = 0; return true; }
    F.ema = F.n ++ ? F.ema * 0.75 + Math.min( dt, 250 ) * 0.25 : Math.min( dt, 250 );
    if ( F.ema <= R * SLOW ) return true;
    if ( F.n >= 8 ) { T.fineMoving = false; F.until = t + 10 * 60 * 1000; this.fpsMeter.drop(); }
    return false;
  }
  // what the two ladders learned, as text for the device's store (js/main.js keeps it per view)
  moveMemory() { return moveText( this.moveSize.turn, this.moveSize.play ); }
  // a movement, a flight or the rest timer is in progress (the sharp frame is still to come)
  get moving() { return !! ( this._moving || this._glide || this.tween || this._offT || this._restTimer || this._ap.anim ); }
  get highRatio() { return Math.min( window.devicePixelRatio || 1, 2 ); }

  // ---- loading --------------------------------------------------------

  // The optional comparison is downloaded only once requested and is never a study part.
  async setGhost( enabled ) {
    const model = this.ghostModel;
    if ( ! model ) return false;
    const changed = this.ghostOn !== !! enabled;
    this.ghostOn = !! enabled;
    if ( this.ghostScene && changed ) this.requestRender();
    if ( ! this.ghostOn || this.ghostScene ) return !! this.ghostScene;
    if ( ! this._ghostLoad ) {
      this._ghostLoad = this._loadGhost( model ).catch( () => {
        console.warn( 'The comparison model could not load.' );
        return false;
      } ).finally( () => { this._ghostLoad = null; } );
    }
    return this._ghostLoad;
  }

  async _loadGhost( model ) {
    // brief 07: the packed twin first, the plain file when it cannot be read
    const get = async ( url ) => { const r = await fetchRetry( url ); if ( ! r.ok ) throw new Error( 'HTTP ' + r.status + ' for ' + url ); const b = await r.arrayBuffer(); return ( await loaderFor( b ) ).parseAsync( b, '' ); };
    let gltf;
    if ( this.section.packed && ! this.meshoptOff ) {
      try { gltf = await get( packedName( model.file ) ); } catch ( e ) { this.meshoptOff = true; }
    }
    if ( ! gltf ) gltf = await get( model.file );
    const source = gltf.scene.getObjectByProperty( 'isMesh', true );
    if ( ! source ) throw new Error( 'Invalid comparison model' );
    gltf.scene.updateMatrixWorld( true );
    const geometry = source.geometry.applyMatrix4( source.matrixWorld );
    // It lies behind the studied parts wherever it stands: at the far end of the depth, so that it may be drawn before them or after them. One flat
    // see-through layer, no tangle of inner walls: each point takes it once (it marks a bit of the stencil that nothing else asks for).
    const pale = new THREE.MeshBasicMaterial( {
      color: GHOST_COLOR, transparent: true, opacity: GHOST_OPACITY, depthWrite: false,
      stencilWrite: true, stencilRef: 128, stencilFuncMask: 128, stencilWriteMask: 128, stencilFunc: THREE.NotEqualStencilFunc, stencilZPass: THREE.ReplaceStencilOp,
    } );
    pale.onBeforeCompile = ( s ) => { s.vertexShader = s.vertexShader.replace( '#include <project_vertex>', '#include <project_vertex>\n\tgl_Position.z = gl_Position.w;' ); };
    pale.customProgramCacheKey = () => 'comparison';
    // (the arm's file begins with the opposite arm, which is a real one now: only the neighbouring bones after it are drawn)
    if ( model.extra_triangles && geometry.index ) geometry.setDrawRange( geometry.index.count - 3 * model.extra_triangles, 3 * model.extra_triangles );
    this.ghostScene = new THREE.Scene();
    this.ghostScene.add( new THREE.Mesh( geometry, pale ) );
    if ( this.ghostOn ) this.requestRender();
    return true;
  }

  // ---- the opposite arm and leg (js/joined.js addTwins)
  // (person, 2026-12-28: "can we have the opposing limbs show now", "allow the option to hide oppsing limbs in settings", "Even in
  // animations allow singular universal option to show or hide opposing limb") Its parts are parts of the view like any other. Switched
  // off they stay in the parts' list, so that their number never changes while a view stands, but have no mesh, as a part whose file could
  // not be had: nothing draws, picks, counts, frames or bends them. Their shapes are the right parts' mirrored, made when they are first shown.

  // of those parts: is this one switched off now? (what lists, counts, leads or stores)
  sideOff( id ) { return ! this.bothSides && this.twins.has( id ); }
  // (no shape then; the bones that the trunk's left muscles pull on have theirs all the same, for the reckoning: js/muscle_motion.js)
  _unshaped( p ) { return ! this.bothSides && !! p.def.mirror_of && ! p.def.play_as && ! p.auxIn; }
  // (never drawn then, in a Play neither: but for a hip bone that comes with the whole pelvis)
  _unseen( p ) { return ! this.bothSides && !! p.def.mirror_of && ! p.def.own; }
  // the same part on the other side of the body: 'femur_r' <-> 'femur_l' (null: it has none here)
  otherSide( id ) { const p = this.parts.get( id ), o = p?.def.mirror_of || ( /_r$/.test( id ) ? id.replace( /_r$/, '_l' ) : null ); return o && this.parts.has( o ) ? o : null; }
  // the part whose name everything stored bears: the right one's, but for a left part that has notes of its own (js/joined.js homeId)
  homeId( id ) { return homeId( this.parts.get( id )?.def, id ); }

  // Shown or hidden, all of them, in every layer and in movements. now: at once (a link or a row leads to one); else their shapes are made a
  // little at a time and all come on in one go. A promise: true when the picture is right
  setBothSides( on, { now = false } = {} ) {
    on = !! on;
    if ( on === this.bothSides ) return this._sidesDone || Promise.resolve( true );
    this.bothSides = on;
    if ( ! this.twins.size ) return Promise.resolve( true );
    // (as with a layer that is turned off: a picked part of it is let go)
    if ( ! on && this.twins.has( this.selected ) ) this.select( null );
    this._sideAux();
    this._setBounds();
    const job = this._sidesJob = {}, done = () => {
      if ( this._sidesJob !== job ) return false;
      this._sidesJob = this._sidesDone = null;
      if ( this._set ) this._put( this._set, false );
      if ( ! on && this.keeping && ! this.shownCount() ) this.showAll();
      this.requestRender();
      this.emit( 'sides', on );
      this.emit( 'visibility' );
      return true;
    };
    if ( ! on || ! this._set ) { done(); return Promise.resolve( true ); }
    if ( this.near ) this.unlay(); // (the full detail of what is close by comes back while the page rests)
    if ( now ) { allNow( this._sideSteps( [ this._set, this._set.under ] ) ); done(); this._restOfSides(); return Promise.resolve( true ); }
    const waits = () => this._sidesJob === job;
    return this._sidesDone = ( async () => {
      for ( ;; ) {
        // A set of its own, whose row for the chip is made too before it comes on (js/together.js): the picture that stands is not held up.
        const set = this._set, whole = ! set.files && this.kept.get( set.name ) === set, next = whole ? { ...set, geoms: new Map( set.geoms ), play: new Map( set.play ), lines: null } : set;
        if ( ! await inTurns( this._sideSteps( [ next, next.under ] ), waits, SIDE_SLICE_MS ) || ! waits() ) return false;
        if ( whole ) await new Promise( ( go ) => { if ( this.together.rowReady( next, go ) ) go(); else setTimeout( go, 2000 ); } );
        if ( ! waits() ) { if ( whole ) this.together.forget( next ); return false; }
        if ( this._set !== set ) { if ( whole ) this.together.forget( next ); continue; } // (another level came on meanwhile)
        if ( whole ) { this.kept.set( set.name, next ); this._unmix( set ); this._put( next, false ); this.together.forget( set ); this._unlined( set ); }
        done();
        this._restOfSides();
        return true;
      }
    } )();
  }
  // the mirrored shapes that these sets lack
  * _sideSteps( sets ) {
    for ( const set of new Set( sets.filter( Boolean ) ) ) {
      let any = false;
      for ( const what of [ 'geoms', 'play' ] ) for ( const [ id, p ] of what === 'geoms' ? this.twins : this.playParts || [] ) {
        const from = p.def.mirror_of && ! this._unshaped( p ) && ! set[ what ].has( id ) && set[ what ].get( p.def.mirror_of );
        if ( ! from ) continue;
        set[ what ].set( id, mirrorGeometry( from ) );
        any = true;
        yield;
      }
      if ( any ) this.together.forget( set ); // (its row of shapes was made without them)
    }
  }
  // the other levels in memory, while the page rests
  async _restOfSides() {
    for ( const set of [ ...this.kept.values() ] ) if ( set !== this._set && ! await inTurns( this._sideSteps( [ set ] ), () => this.bothSides && set !== this._set, SIDE_SLICE_MS ) && ! this.bothSides ) return;
    this._keptTreesSoon();
  }
  _putSidesSoon() {
    const job = this._sidesJob = {}, set = this._set;
    inTurns( this._sideSteps( [ set, set.under ] ), () => this._sidesJob === job, SIDE_SLICE_MS ).then( () => {
      if ( this._sidesJob !== job ) return;
      this._sidesJob = null;
      if ( this._set === set && this.bothSides ) { this._put( set, false ); this.requestRender(); }
    } );
  }
  _lacksSides( set ) { if ( this.bothSides ) for ( const [ id, p ] of this.twins ) if ( ! set.geoms.has( id ) && set.geoms.has( p.def.mirror_of ) ) return true; return false; }
  // (where the opposite arm is off, those of its bones that the trunk's left muscles need are what they are in a view without the arm: hidden
  // models of a region around)
  _sideAux() { for ( const p of this.twins.values() ) if ( ! p.auxIn ) p.aux = ! this.bothSides && p.def.play_as || undefined; }

  // The model's middle and size. limbMid: the middle of the right arm or leg where the view has nothing else (which side of a part is
  // looked at goes by it: poseOf), else null
  _setBounds() {
    const { manifest, section } = this, one = manifest.bbox, bb = this.bothSides && manifest.bboxBoth || one;
    const bmin = new THREE.Vector3().fromArray( bb.min ), bmax = new THREE.Vector3().fromArray( bb.max );
    const mid = ( b ) => new THREE.Vector3().fromArray( b.min ).add( _v1.fromArray( b.max ) ).multiplyScalar( 0.5 );
    this.center = mid( bb );
    this.halfWidth = ( bmax.x - bmin.x ) / 2;
    this.limbMid = Math.abs( one.min[ 0 ] + one.max[ 0 ] ) / 2 > ( one.max[ 0 ] - one.min[ 0 ] ) / 4 ? mid( one ) : null;
    this.fitFromBounds = section.fitRadius == null || section.fitRadiusH == null;
    this.fitRadius = section.fitRadius ?? ( bmax.y - bmin.y ) * 0.525;
    this.fitRadiusH = section.fitRadiusH ?? ( bmax.x - bmin.x ) * 0.525;
    // (person, 2026-12-22: "if all regions are on i cant zoom out far enough") The skull's profile brings the skull's own
    // size, and a view of the skull with other regions has that profile (js/sections.js joinedSection): the whole body was
    // framed as a skull. A model that does not fit into a skull's picture is framed by its own size.
    if ( ! this.fitFromBounds && ( ( bmax.y - bmin.y ) / 2 * section.fitFill > this.fitRadius || ( bmax.x - bmin.x ) / 2 * section.fitFill > this.fitRadiusH ) ) {
      this.fitRadius = Math.max( this.fitRadius, ( bmax.y - bmin.y ) * 0.525 );
      this.fitRadiusH = Math.max( this.fitRadiusH, ( bmax.x - bmin.x ) * 0.525 );
      this.fitFromBounds = true;
    }
    this._fitPts = null;
  }

  // Downloads a level. `early` may hold a fetch started by the inline script. only: a Set of file numbers, just these (see missingFiles)
  async download( name, onProgress, early, plain, only = null ) {
    // brief 64: a region made of other regions has one file per member at each level (joined manifest)
    const files = this.manifest.levels[ name ].files;
    if ( Array.isArray( files ) && files.length > 1 ) return this._downloadAll( name, files, onProgress, plain, early, only );
    // brief 07: a packed region's level comes as its .mo.glb twin, unless that could not be read before
    const file = this.manifest.levels[ name ].file, packed = !! this.section.packed && ! this.meshoptOff && ! plain && packedName( file ) !== file;
    const url = packed ? packedName( file ) : file;
    if ( early && early.url && early.url !== url ) early = null;
    const expected = this.manifest.levels[ name ].bytes || 0;
    let start = performance.now();
    let resPromise;
    if ( early && early.level === name && early.response ) {
      start = early.start;
      // (the inline script's request failed or the server could not give the file then: asked again here)
      resPromise = early.response.then( ( r ) => ( r.ok ? r : fetchRetry( url ) ), () => fetchRetry( url ) );
    } else {
      resPromise = fetchRetry( url );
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
    return { buffer, downloadMs: performance.now() - start, bytes: buffer.byteLength, packed, url };
  }

  // every member's file of a level, at once; the progress counts the bytes of them all
  async _downloadAll( name, files, onProgress, plain, early, only ) {
    const members = [ ...( this.section.members || [] ), ...( this.section.auxMembers || [] ) ];
    // (2026-12-23: each member packed or not by itself, as the bones that only a Play needs were already (js/joined.js
    // playParts): the bones of a view with muscles come in the same files as those of the bones alone, so a layer turned
    // on does not load them a second time)
    const packed = ! this.meshoptOff && ! plain;
    const forPlay = ( i ) => !! this.section.playBones && i >= this.section.members.length;
    const urls = files.map( ( f, i ) => ( packed && members[ i ]?.packed ? packedName( f ) : f ) );
    const expected = this.manifest.levels[ name ].bytes || 0;
    const start = performance.now();
    let got = 0;
    // (2026-12-18) a layer of the view (a member region with status "member": muscles, nerves, ligaments, the
    // larynx cartilages) that cannot be had even after the retries is left out (null): its parts stay missing,
    // the rest of the model is drawn, and the page says so (event 'skipped'). A region's own bones still stop the load.
    const skipped = [];
    const buffers = await Promise.all( urls.map( async ( url, i ) => {
      if ( only && ! only.has( i ) ) return null;
      const n = ( this.section.members || [] ).length, optional = ! only && ( n > 1 && members[ i ]?.status === 'member' || i >= n );  // (the hidden bones a Play needs; a view's only layer is not optional)
      // (the inline script's request, for a region that brings member regions with it: the skull)
      const begun = early?.level === name && early.url === url ? early.response : null;
      try { return await this._getOne( url, ( n ) => { got += n; if ( expected ) onProgress?.( Math.min( 0.99, got / expected ) ); }, begun ); } catch ( e ) {
        if ( ! optional ) throw e;
        console.warn( 'layer left out:', members[ i ].id, e.message );
        if ( ! forPlay( i ) ) skipped.push( members[ i ].id );   // (nothing of the view is missing without those)
        return null;
      }
    } ) );
    if ( skipped.length ) { this.skippedMembers = [ ...new Set( [ ...( this.skippedMembers || [] ), ...skipped ] ) ]; this.emit( 'skipped', this.skippedMembers ); }
    onProgress?.( 1 );
    return { buffers, buffer: buffers[ 0 ], downloadMs: performance.now() - start, bytes: buffers.reduce( ( s, b ) => s + ( b ? b.byteLength : 0 ), 0 ), packed: urls.some( ( u, i ) => u !== files[ i ] && buffers[ i ] ), url: urls.filter( ( u, i ) => buffers[ i ] ).join( ' + ' ), only };
  }

  // one file of a level (tried again on a passing fault); onBytes: each chunk's size, for the progress
  async _getOne( url, onBytes, begun = null ) {
    const res = begun ? await begun.then( ( r ) => ( r.ok ? r : fetchRetry( url ) ), () => fetchRetry( url ) ) : await fetchRetry( url );
    if ( ! res.ok ) throw new Error( 'HTTP ' + res.status + ' for ' + url );
    if ( ! res.body?.getReader || this.opts.stream === false ) { const b = await res.arrayBuffer(); onBytes( b.byteLength ); return b; }
    const reader = res.body.getReader(), chunks = [];
    let n = 0;
    for ( ;; ) {
      const { done, value } = await reader.read();
      if ( done ) break;
      chunks.push( value ); n += value.length; onBytes( value.length );
    }
    const out = new Uint8Array( n );
    let at = 0;
    for ( const c of chunks ) { out.set( c, at ); at += c.length; }
    return out.buffer;
  }

  // Replace the current geometry with a downloaded level. The old geometry stays
  // on screen until the new one has been parsed and prepared; if that fails,
  // nothing changes and the error goes to the caller.
  // With the option keepLevels the old geometry is kept in memory (see show()), and a level that
  // is already in memory is put on screen without being parsed again.
  async install( name, dl ) {
    const keep = !! this.opts.keepLevels;
    if ( keep && this.whole( name ) ) { this.show( name ); return this.lastLoad; }
    const t0 = performance.now();
    let set = await this._parse( name, dl );
    if ( keep ) {
      // parsed twice at the same time (a background load and a pinned one): the first one stays
      if ( this.kept.has( name ) && this.whole( name ) ) { this._disposeSet( set ); set = this.kept.get( name ); } else this._keep( name, set );
    }
    this._put( set, ! keep );
    this.lastLoad = { ...set.load, parseMs: performance.now() - t0 };
    return this.lastLoad;
  }

  // Parse a downloaded level and keep it in memory WITHOUT showing it (nothing on screen
  // changes); its bounds trees are built later, while nothing moves. Does nothing when the level
  // is already loaded. Returns true when it was parsed. most: of a level of which only some files are there, so many triangles are kept.
  // needs: the files it is loaded for, if that is not what is shown (closeFiles)
  async prepare( name, dl, most = Infinity, needs = undefined ) {
    if ( needs ? this.holds( name, needs ) : this.loaded( name ) ) return false;
    // (a little at a time: the whole body's full detail held the page for 200 to 300 ms)
    const set = await this._parse( name, dl, rests( SIDE_SLICE_MS ) );
    if ( this.whole( name ) ) { this._disposeSet( set ); return false; }
    if ( dl.only ) this._some( set, dl.only, most, needs );
    this._keep( name, set );
    this._keptTreesSoon();
    this.together.ahead( set );
    return true;
  }

  // the level is on screen or kept in memory, with everything that is shown now; whole: with every part there is
  loaded( name ) { const set = this.kept.get( name ); return set ? this._covers( set ) : this.level === name; }
  whole( name ) { const set = this.kept.get( name ); return set ? ! set.files : this.level === name; }

  // Put a kept level on screen at once (synchronously). False when it is not in memory.
  show( name ) {
    const set = this.kept.get( name );
    if ( ! set || ! this._covers( set ) ) return false;
    if ( set === this._set ) return true;
    this._put( set, false );
    this.lastLoad = { ...set.load, downloadMs: 0, parseMs: 0, fromMemory: true };
    return true;
  }

  // Can a loaded level be shown without a stop? If not, what the graphics chip needs for it is made a little at a time, and `then` is told
  rowReady( name, then ) { const set = this.kept.get( name ); return ! set || this.together.rowReady( set, then ); }

  // Free a kept level that is not on screen (memory; a test hook). False when there was none.
  forget( name ) {
    const set = this.kept.get( name );
    if ( ! set || name === this.level || this._holds( set ) ) return false;
    this.kept.delete( name );
    this._disposeSet( set );
    return true;
  }

  // ---- a level of which only some files are there
  // (2026-12-28) A part looked at alone is shown in full detail. The full detail of a large view is many files: 36 for the whole body with
  // every layer, 90 MB to load and some 250 to hold, for one bone; a tablet may close the page over it. So only the files that hold
  // what is shown are loaded then (js/main.js loadInBackground). The set of such a level has "files", their numbers in the
  // level's list. It comes on screen over a whole level, whose shapes the parts that it lacks keep (under), and stands there only as long as
  // it has every part that is shown (applyVisibility).

  // which file a part's shape is in, and which files go with it: a layer's with the bones it lies on, which a Play reckons with, and with those that
  // its muscles' Plays move; a bone's with the hidden bones (aux) that a joint's movement may show
  get _files() {
    if ( this._fileTable ) return this._fileTable;
    const M = this.manifest, hidden = this.section.auxMembers || [], n = ( this.section.members || [] ).length, members = [ ...( this.section.members || [] ), ...hidden ], of = new Map();
    const read = ( list, from ) => ( list || [] ).forEach( ( m, i ) => { if ( from + i < members.length ) for ( const id of m.parts ) if ( ! of.has( id ) ) of.set( id, from + i ); } );
    read( M.members, 0 );
    read( M.playMembers, n ); // (js/joined.js withPlayParts)
    for ( const p of [ ...this.parts.values(), ...( this.playParts?.values() || [] ) ] ) if ( p.def.mirror_of && ! of.has( p.def.id ) ) of.set( p.def.id, of.get( p.def.mirror_of ) );
    const at = new Map( members.map( ( m, i ) => [ m.id, i ] ) );
    const go = ( m ) => ( m.layerOf ? [ ...m.layerOf, ...( m.playsWith || [] ) ].map( ( id ) => at.get( id ) ).filter( ( k ) => k !== undefined ) : hidden.map( ( h, k ) => n + k ) );
    return this._fileTable = { of, need: new Map(), go: members.map( ( m, i ) => [ i, ...go( m ) ] ) };
  }
  // (a hidden bone that a movement shows does not count: the model must not turn coarser as the movement begins)
  _shows( p ) { return ! p.aux && ( ! p.hidden || this.isRest( p ) ) && ! this._unshaped( p ); }
  // The files that a shown part needs: its own and those that go with it. A muscle, which may play, is bent by the muscles and bones round it, hidden or
  // not (js/muscle_motion.js reckons with those within 4 cm): beside a coarser latissimus dorsi the biceps had a notch
  _filesFor( id, p ) {
    const F = this._files, had = F.need.get( id );
    if ( had ) return had;
    const own = F.of.get( id ), out = new Set( F.go[ own ] ), b = p.def.layer === 'muscle' && p.def.bbox;
    if ( b ) for ( const [ other, q ] of [ ...this.parts, ...( this.playParts || [] ) ] ) {
      const i = F.of.get( other );
      if ( i === undefined || out.has( i ) || ! [ 'muscle', 'bone', 'cartilage' ].includes( q.def.layer || 'bone' ) ) continue;
      if ( within( b, q.def.bbox, 0.04 ) ) out.add( i );
    }
    F.need.set( id, [ ...out ] );
    return F.need.get( id );
  }
  _filesShown() {
    const out = new Set();
    for ( const [ id, p ] of this.parts ) if ( this._shows( p ) && this._files.of.has( id ) ) for ( const i of this._filesFor( id, p ) ) out.add( i );
    return out;
  }
  _covers( set ) {
    if ( ! set.files ) return true;
    for ( const [ id, p ] of this.parts ) if ( this._shows( p ) && this._files.of.has( id ) && ! this._filesFor( id, p ).every( ( i ) => set.files.has( i ) ) ) return false;
    return true;
  }
  // the level that the part's shape is of now: this one, that of the level under it, or (looked at closely) a finer one
  levelOf( id ) {
    const S = this._set;
    if ( S?.near ) return S.near.geoms.has( id ) && S.geoms.get( id ) === S.near.geoms.get( id ) ? S.near.name : this.level;
    return ! S?.files || S.geoms.has( id ) ? this.level : S.under.name;
  }
  ownShape( id ) { return this.levelOf( id ) === this.level; }
  // is the set on screen, or does it give a part there its shape?
  _holds( set ) { const S = this._set; return !! S && ( S === set || S.under === set || S.near === set || S.base === set ); }
  // the shapes on screen in a word, for whoever keeps something that hangs on them
  get shapes() { return this._set?.near ? this.level + '+' + [ ...this._set.laid ].join( '.' ) : this.level; }

  // These parts are drawn or measured next, whatever is hidden (a figure of the notes; none named: every part). A level that lacks one gives way
  cover( ids = this.parts.keys() ) {
    if ( this._set?.files ) for ( const id of ids ) if ( this.parts.has( id ) && ! this.ownShape( id ) ) { this._put( this._set.under, false ); return; }
  }

  // The files to load for what is shown now in this level (or those of these that are not there yet); null: all of it
  missingFiles( name, of = null ) {
    const files = this.manifest.levels[ name ].files, had = this.kept.get( name )?.files;
    if ( ! this.opts.keepLevels || ! Array.isArray( files ) || files.length < 2 ) return null;
    const need = [ ...( of || this._filesShown() ) ].filter( ( i ) => ! had?.has( i ) );
    return need.length && need.length < files.length ? new Set( need ) : null;
  }

  // a set made of these files alone, with what was loaded of the level before as long as there is room (most: triangles)
  _some( set, only, most, now = this._filesShown() ) {
    const was = this.kept.get( set.name ), F = this._files, size = new Map(), count = ( g ) => ( g.index ? g.index.count : g.getAttribute( 'position' ).count ) / 3;
    let all = set.load.triangles;
    set.files = new Set( only );
    if ( was ) {
      for ( const [ id, g ] of was.geoms ) size.set( F.of.get( id ), ( size.get( F.of.get( id ) ) || 0 ) + count( g ) );
      for ( const i of was.files ) {
        const n = size.get( i ) || 0;
        if ( set.files.has( i ) || ! now.has( i ) && all + n > most ) continue;
        set.files.add( i ); all += n;
      }
      for ( const what of [ 'geoms', 'play' ] ) for ( const [ id, g ] of was[ what ] ) if ( set.files.has( F.of.get( id ) ) && ! set[ what ].has( id ) ) set[ what ].set( id, g );
    }
    set.load.triangles = all;
    if ( set.files.size === this.manifest.levels[ set.name ].files.length ) set.files = null;
  }

  // The level's set from now on. One that it takes the place of (some of its files) goes, with what the new one did not take over; on screen, it goes when it leaves
  _keep( name, set ) {
    const was = this.kept.get( name );
    this.kept.set( name, set );
    this.keptCount = ( this.keptCount || 0 ) + 1;
    if ( ! was ) return;
    const has = new Set( [ ...set.geoms.values(), ...set.play.values() ] );
    was.gone = [ ...was.geoms.values(), ...was.play.values() ].filter( ( g ) => ! has.has( g ) );
    if ( ! this._holds( was ) ) this._drop( was );
  }
  _drop( set ) {
    this.together.forget( set );
    this._unmix( set );
    // (what a set on screen, itself no longer kept, still has goes with that one)
    const on = this._set?.near || this._set, still = on?.gone ? new Set( [ ...on.geoms.values(), ...on.play.values() ] ) : null;
    for ( const g of set.gone ) if ( still?.has( g ) ) on.gone.push( g ); else { if ( g.boundsTree ) g.disposeBoundsTree(); g.dispose(); }
    set.gone = [];
    set.empty?.dispose();
  }

  // ---- full detail for what is looked at closely
  // (2026-12-28) With the whole body on, a tablet cannot hold the full detail of everything, so all of it was drawn on the medium level, close
  // up too: a tendon without its ridges, a muscle without its fibres. (Person, 2026-12-17: light models are only for far away; 2026-12-22:
  // "better lods", what is not in view in lower quality.) Now the parts in view from close by have their full detail: closeFiles says in
  // which files they are, js/main.js loads those while the page rests, lay() puts them on. The set on screen is a mixed one then: it goes by
  // the name of the whole level (base), which gives every part its shape that is not in the files (laid) of the finer one (near).

  get near() { return this._set?.near || null; }
  // so much of a part (mm) in a dot of the picture, at the most, is close by: its full detail can be seen
  closeMm( p ) { return p.def.layer === 'nerve' || p.def.layer === 'vessel' ? CLOSE_STRAND_MM : CLOSE_MM; }
  // so far away (metres) a dot of the picture at rest covers that much of the model (mm)
  closeUpTo( mm ) { return mm / 2000 * this.camera.projectionMatrix.elements[ 5 ] * this.height * this.highRatio; }

  // the parts in the view of which some is close by (by their boxes; behind others or not)
  *_closeBy() {
    if ( ! this.opts.keepLevels || ! this.level ) return;
    const cam = this.camera, root = this.root, perMm = this.closeUpTo( 1 );
    root.updateWorldMatrix( true, false ); cam.updateMatrixWorld();
    const cone = new THREE.Frustum().setFromProjectionMatrix( _m4.multiplyMatrices( cam.projectionMatrix, cam.matrixWorldInverse ).multiply( root.matrixWorld ) );
    const eye = root.worldToLocal( new THREE.Vector3().setFromMatrixPosition( cam.matrixWorld ) ), box = new THREE.Box3(), way = new THREE.Vector3();
    for ( const [ id, p ] of this.parts ) {
      if ( ! p.mesh?.visible || p.missing || p.away || p.aux || ! p.def.bbox ) continue;
      way.setFromMatrixPosition( p.mesh.matrix );
      box.min.fromArray( p.def.bbox.min ).add( way ); box.max.fromArray( p.def.bbox.max ).add( way );
      if ( box.distanceToPoint( eye ) <= perMm * this.closeMm( p ) && cone.intersectsBox( box ) ) yield id;
    }
  }
  get someClose() { return ! this._closeBy().next().done; }

  // The files of that level with what is seen from close by, a dot of the picture being no more than closeMm of it: what fills most of the
  // picture first, as many as so many triangles allow. With those that the picked part's movement reckons with. null: nothing is so close,
  // or what the view shows is not known yet (js/seen.js)
  closeFiles( name, most = Infinity ) {
    const files = this.manifest.levels[ name ]?.files, F = this._files, seen = this.together.seen;
    if ( ! Array.isArray( files ) || files.length < 2 || ! seen.fresh ) return null;
    const fills = new Map(), out = new Set(), m = this.motionAhead?.m;   // (the movement of the card that is open)
    let sum = 0, own = false;
    for ( const id of this._closeBy() ) {
      const i = F.of.get( id );
      if ( i === undefined ) continue;
      own ||= id === this.selected || !! m?.acting.has( id );
      fills.set( i, ( fills.get( i ) || 0 ) + seen.share( id ) );
    }
    const take = ( i ) => { if ( ! out.has( i ) ) { out.add( i ); sum += this._sizeOf( i, name ); } };
    if ( own ) for ( const i of m ? this._filesOf( m ) : this._filesFor( this.selected, this.parts.get( this.selected ) ) ) take( i );   // (whatever they hold, as when it is shown alone)
    for ( const [ i, share ] of [ ...fills ].sort( ( x, y ) => y[ 1 ] - x[ 1 ] ) ) if ( share > CLOSE_SHARE && ( out.has( i ) || sum + this._sizeOf( i, name ) <= most ) ) take( i );
    return out.size ? out : null;
  }
  // the triangles of a file at a level
  _sizeOf( i, name ) {
    const F = this._files, key = name + i;
    if ( ! F.size ) F.size = new Map();
    if ( ! F.size.has( key ) ) { let n = 0; for ( const [ id, k ] of F.of ) if ( k === i ) n += this.parts.get( id )?.def.triangles?.[ name ] || 0; F.size.set( key, n ); }
    return F.size.get( key );
  }

  // ---- movements while some parts have their full detail and others not
  // A movement (js/muscle_motion.js) bends a muscle by the muscles and bones round it, and their shapes have to be of one kind: with the biceps in
  // full beside medium neighbours, points of the triceps went 13 mm astray, those of the biceps 6 (measured, 28 December 2026). So one is made
  // ready, and begins, only while all that it reckons with is of one level.

  // the files with that: for a muscle's Play those it needs (_filesFor); for a joint's movement those of the bones that it turns, of the muscles
  // at them, and of what lies round these there (not at their far ends: the trapezius would bring the skull along)
  _filesOf( m ) {
    const seq = this._shownSeq || 0;
    if ( m.reckons?.seq === seq ) return m.reckons.files;
    const all = new Map( [ ...this.parts, ...( this.playParts || [] ) ] ), F = this._files, out = new Set(), at = ( p, boxes, d ) => boxes.some( ( b ) => within( p.def.bbox, b, d ) );
    const add = ( id ) => { const i = F.of.get( id ); if ( i !== undefined ) out.add( i ); };
    for ( const id of m.acting ) for ( const i of this._filesFor( id, all.get( id ) ) ) out.add( i );
    if ( ! m.acting.size ) {
      const turned = new Set( m.motions.flatMap( ( q ) => m.moving( q ) ).filter( ( id ) => all.has( id ) ) ), bones = [ ...turned ].map( ( id ) => all.get( id ).def.bbox );
      const bent = [ ...this.parts ].filter( ( [ , p ] ) => p.def.layer === 'muscle' && this._shows( p ) && ! this._isLayerOff( p ) && at( p, bones, 0.01 ) ), muscles = bent.map( ( [ , p ] ) => p.def.bbox );
      for ( const id of turned ) add( id );
      for ( const [ id ] of bent ) add( id );
      for ( const [ id, p ] of all ) if ( [ 'muscle', 'bone', 'cartilage' ].includes( p.def.layer || 'bone' ) && at( p, bones, 0.05 ) && at( p, muscles, 0.04 ) ) add( id );
    }
    m.reckons = { seq, files: [ ...out ] };
    return m.reckons.files;
  }
  even( m ) {
    const laid = this._set?.near && this._set.laid, files = laid ? this._filesOf( m ) : [], n = files.filter( ( i ) => laid.has( i ) ).length;
    return ! n || n === files.length;
  }
  // It is wanted now: if the rest of the full detail is not there yet, everything is medium for it, as before the view came close
  begins( m ) { return ! this.even( m ) && this.unlay(); }

  // are these files of a level in memory?
  holds( name, files ) { const set = this.kept.get( name ); return !! set && ( ! set.files || [ ...files ].every( ( i ) => set.files.has( i ) ) ); }
  // are the parts of these files on screen in that level's detail?
  shows( name, files ) { const S = this._set; return this.level === name ? ! S.files || [ ...files ].every( ( i ) => S.files.has( i ) ) : S?.near?.name === name && [ ...files ].every( ( i ) => S.laid.has( i ) ); }

  // These files of a finer level in memory over the whole one, as a set. One is kept, for its lines (js/inner-lines.js) and for the way back. null: not possible
  _mixed( name, files ) {
    const near = this.kept.get( name ), base = this.near ? this._set.base : this._set, F = this._files, had = this._mix;
    if ( ! near || ! base || base.files || base === near || ! this.holds( name, files ) ) return null;
    const laid = near.files || files;
    if ( had && had.near === near && had.base === base && had.laid.size === laid.size && [ ...laid ].every( ( i ) => had.laid.has( i ) ) ) return had;
    const geoms = new Map( base.geoms ), play = new Map( base.play );
    for ( const [ to, from ] of [ [ geoms, near.geoms ], [ play, near.play ] ] ) for ( const [ id, g ] of from ) if ( laid.has( F.of.get( id ) ) ) to.set( id, g );
    this._mix = { name: base.name, geoms, play, load: base.load, empty: base.empty, base, near, laid, lines: null };
    this._unlined( had );
    return this._mix;
  }
  // (a mixed set that is neither on screen nor the one kept: its lines go)
  _unlined( set ) { if ( set?.lines && set !== this._set && set !== this._mix ) { set.lines.geom.dispose(); set.lines = null; } }

  // Everything that laying them on takes, made ahead a little at a time while the page rests. False: not all of it is there yet
  layReady( name, files ) {
    const set = this._mixed( name, files );
    if ( ! set || ! this.together.rowReady( set.near, null ) ) return false;
    for ( const g of set.near.geoms.values() ) if ( ! g.boundsTree ) { this._keptTreesSoon(); return false; }
    return this.innerLines.ready( set );
  }

  // They come on screen, in one go. False: nothing changed
  lay( name, files ) {
    const set = this._mixed( name, files );
    if ( ! set || set === this._set ) return false;
    this._put( set, false );
    return true;
  }
  // everything of the whole level again
  unlay() { if ( ! this.near ) return false; this._put( this._set.base, false ); return true; }

  // (a set that goes: the mixed one kept with it goes too, unless it is on screen)
  _unmix( set ) { const M = this._mix; if ( M && ( M.near === set || M.base === set ) ) { this._mix = null; this._unlined( M ); } }

  _disposeSet( set ) {
    this.together.forget( set );
    this._unmix( set );
    for ( const g of set.geoms.values() ) {
      if ( g.boundsTree ) g.disposeBoundsTree();
      g.dispose();
    }
    set.empty?.dispose();
  }

  // GLB -> { name, geoms: part id -> geometry, load: facts }. Nothing on screen changes. rest: with pauses (loaderFor)
  async _parse( name, dl, rest = null ) {
    const t0 = performance.now();
    this._parsing ++;
    const gltfs = [];
    let failed = null;
    try {
      // (brief 64: a level of a region with members is one file per member)
      for ( const b of dl.buffers || [ dl.buffer ] ) if ( b ) { if ( rest ) await rest(); gltfs.push( await ( await loaderFor( b, rest ) ).parseAsync( b, '' ) ); }
    } catch ( e ) { failed = e; } finally { this._parsing --; this._learnTry(); }
    if ( failed ) {
      // brief 07: a packed file that cannot be read (no decoder, no WebAssembly): the plain twin, for the rest of the visit
      if ( ! dl.packed ) throw failed;
      this.meshoptOff = true;
      return this._parse( name, await this.download( name, null, null, true, dl.only ), rest );
    }
    this.parseCount ++;
    const found = new Map();
    for ( const gltf of gltfs ) gltf.scene.traverse( ( o ) => {
      if ( ! o.isMesh ) return;
      const id = o.userData.part_id || o.name;
      // (a part two members share, the leg + pelvis view's right hip bone: the first member's mesh)
      if ( found.has( id ) ) o.geometry.dispose();
      else found.set( id, o.geometry );
      const ms = Array.isArray( o.material ) ? o.material : [ o.material ];
      ms.forEach( ( m ) => m.dispose() );
    } );
    // (the bones that only a Play needs: their points, apart from the view's parts; never drawn, so nothing of them to free)
    const play = new Map();
    for ( const [ id, p ] of this.playParts || [] ) {
      const own = found.get( id );
      if ( own ) { prepGeometry( own ); play.set( id, own ); found.delete( id ); }
    }
    for ( const [ id, p ] of this.playParts || [] ) if ( play.has( p.def.mirror_of ) && ! play.has( id ) && ! this._unshaped( p ) ) play.set( id, mirrorGeometry( play.get( p.def.mirror_of ) ) );
    // (js/joined.js: the left twins of what is modelled on the right only; switched off, they get no shape)
    const twins = [ ...this.twins ].filter( ( [ id, p ] ) => ! found.has( id ) && found.has( p.def.mirror_of ) && ! this._unshaped( p ) ), copied = new Set( twins.map( ( [ id ] ) => id ) );
    const unknown = [ ...found.keys() ].filter( ( id ) => ! this.parts.has( id ) );
    for ( const id of unknown ) { found.get( id ).dispose(); found.delete( id ); }
    // the baked shading attributes, on every mesh (no per-vertex work here)
    const attrs = { meshes: found.size, snormal: 0, aux: 0 };
    try {
      for ( const g of found.values() ) {
        if ( g.getAttribute( '_snormal' )?.itemSize === 3 ) attrs.snormal ++;
        if ( g.getAttribute( '_aux' )?.itemSize === 4 ) attrs.aux ++;
        prepGeometry( g );
        if ( rest ) await rest();
      }
    } catch ( e ) {
      for ( const g of found.values() ) g.dispose();
      throw e;
    }
    for ( const [ id, p ] of twins ) { found.set( id, mirrorGeometry( found.get( p.def.mirror_of ) ) ); if ( rest ) await rest(); }
    this.attrCheck = { ...( this.attrCheck || {} ), [ name ]: attrs };
    let triangles = 0;
    const missing = [];
    for ( const id of this.parts.keys() ) {
      const g = found.get( id );
      if ( ! g ) { if ( ! this.twins.has( id ) && ( ! dl.only || dl.only.has( this._files.of.get( id ) ) ) ) missing.push( id ); continue; }
      if ( ! copied.has( id ) ) triangles += g.index ? g.index.count / 3 : g.getAttribute( 'position' ).count / 3; // (as the files have it)
    }
    return { name, geoms: found, play, load: { level: name, downloadMs: dl.downloadMs, parseMs: performance.now() - t0, bytes: dl.bytes, triangles, missing, unknown, attrs } };
  }

  // Put a parsed level on screen in one go (no await in here): the geometry of every part, the
  // level and its tuning, visibility, colours, the x-ray's geometry, the stress copies, the
  // fit-points cache and treesReady. dispose: free the geometry it replaces (without keepLevels).
  _put( set, dispose ) {
    const name = set.name, before = this._set, under = set.files ? before?.files ? before.under : before?.base || before : null;
    set.under = under; // (only some files of it are there: the other parts, none of them shown, keep the shapes of the level under it)
    const paused = this.suspended;
    this.suspended = this._putting = true;
    try {
      this.treeToken = ( this.treeToken || 0 ) + 1;
      this.treesReady = false;
      const old = [];
      for ( const [ id, p ] of this.parts ) {
        // (the opposite arm or leg, switched off: its meshes are put aside until it is on again)
        if ( this._unshaped( p ) ) {
          if ( p.mesh ) { p.stowed = { mesh: p.mesh, hullMesh: p.hullMesh }; this.root.remove( p.mesh, p.hullMesh ); p.mesh = p.hullMesh = null; }
          p.missing = true;
          continue;
        }
        if ( p.stowed ) { Object.assign( p, p.stowed ); p.stowed = null; this.root.add( p.mesh, p.hullMesh ); }
        const g = set.geoms.get( id ) || under?.geoms.get( id );
        if ( ! g ) {
          if ( p.mesh ) {
            old.push( p.mesh.geometry );
            p.mesh.geometry = p.hullMesh.geometry = dispose ? new THREE.BufferGeometry() : ( set.empty ||= new THREE.BufferGeometry() );
            p.missing = true;
          }
          continue;
        }
        if ( ! p.mesh ) {
          p.mesh = new THREE.Mesh( g, this.fallback ? p.toonMat : p.mat );
          p.mesh.userData.partId = id;
          p.mesh.matrixAutoUpdate = false;
          p.mesh.userData.idMat = this.ink.idMaterial( this._slots.get( id ), p.def.material === 'tooth', p.def.layer === 'nerve' || p.def.layer === 'vessel' );
          p.mesh.layers.enable( ID_LAYER );
          p.hullMesh = new THREE.Mesh( g, p.hullMat );
          p.hullMesh.layers.set( HULL_LAYER );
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
      for ( const [ id, p ] of this.playParts || [] ) { const g = set.play.get( id ) || under?.play.get( id ); p.mesh = g ? { geometry: g } : null; }
      if ( dispose ) {
        for ( const g of old ) {
          if ( g.boundsTree ) g.disposeBoundsTree();
          g.dispose();
        }
      }
      this.level = name;
      this._set = set;
      this.riders.relevel( dispose ? old : null );
      this.together.show( set );
      this.applyLevelTuning();
      this.levelTriangles = set.load.triangles;
      this._fitPts = null;
      this.applyVisibility();
      this.applyColours();
      if ( this.stressCount > 1 ) this.setStress( this.stressCount, false );
      this.lastLoad = { ...set.load };
      // a kept level may have its bounds trees already (built while it was on screen, or at rest)
      const geos = [ ...this.parts.values() ].filter( ( p ) => p.mesh && ! p.missing ).map( ( p ) => p.mesh.geometry );
      if ( ! dispose && geos.every( ( g ) => g.boundsTree ) ) this.treesReady = true;
      else this._needTrees = true;
      for ( const left of [ before, before?.near ] ) if ( left?.gone && ! this._holds( left ) ) this._drop( left );
      this._unlined( before );
      // (a level that was loaded while the opposite side was off)
      if ( ! this._sidesJob && this._lacksSides( set ) ) this._putSidesSoon();
    } finally {
      this._putting = false;
      this.suspended = paused;
    }
    this.requestRender();
    this.emit( 'level', { level: name } );
  }

  // Bounds trees of the kept levels that are not on screen, in the same small slices, but only
  // while nothing moves (a movement pauses it; the next frame at rest goes on), so that a later
  // show() finds them ready.
  _keptTreesSoon() {
    if ( this._keptTrees ) return;
    this._keptTrees = true;
    // brief 07: in the worker (the page does not stop, so movement need not wait); on the page as before when it says no
    const kept = [];
    for ( const set of this.kept.values() ) if ( set !== this._set ) for ( const g of set.geoms.values() ) if ( ! g.boundsTree ) kept.push( g );
    if ( ! kept.length ) { this._keptTrees = false; return; }
    if ( treeWorkerState() !== 'main' && treeWorkerState() !== 'fallback' ) {
      buildTrees( kept, this.section.landmarksUrl ? { indirect: true } : {}, () => false ).then( ( r ) => {
        this._keptTrees = false;
        if ( r.ok ) this._learnTry(); else this._keptTreesSoon();
      } );
      return;
    }
    const step = () => {
      if ( this.moving || this.suspended ) { this._keptTrees = false; this._keptTreesLater = true; this._learnTry(); return; }
      const s = performance.now();
      let left = false;
      for ( const set of this.kept.values() ) {
        if ( set === this._set ) continue;
        for ( const g of set.geoms.values() ) {
          if ( g.boundsTree ) continue;
          if ( performance.now() - s >= 6 ) { left = true; break; }
          // Landmark area indices refer to the triangles in the original model order.
          g.computeBoundsTree( this.section.landmarksUrl ? { indirect: true } : undefined );
        }
        if ( left ) break;
      }
      if ( left ) setTimeout( step, 0 );
      else { this._keptTrees = false; this._learnTry(); }
    };
    setTimeout( step, 30 );
  }

  // Bounds trees in small slices after the frame is on screen; plain raycasting until then.
  buildTreesSoon() {
    if ( ! this._needTrees ) return;
    this._needTrees = false;
    const token = this.treeToken;
    const list = [ ...this.parts.values() ].filter( ( p ) => p.mesh && ! p.missing ).map( ( p ) => p.mesh.geometry );
    let i = 0;
    const t0 = performance.now();
    this._treesBuilding = true;
    this.treeLongestMs = 0; // the longest the page stopped for one part's tree (brief 07)
    const step = () => {
      if ( token !== this.treeToken ) { this._treesBuilding = false; this._learnTry(); return; }
      const s = performance.now();
      while ( i < list.length && performance.now() - s < 6 ) {
        if ( ! list[ i ].boundsTree ) {
          const a = performance.now();
          list[ i ].computeBoundsTree( this.section.landmarksUrl ? { indirect: true } : undefined );
          this.treeLongestMs = Math.max( this.treeLongestMs, performance.now() - a );
        }
        i ++;
      }
      if ( i < list.length ) setTimeout( step, 0 );
      else {
        this.treesReady = true;
        this._treesBuilding = false;
        this.treeWay = treeWorkerState() === 'worker' ? 'worker' : 'page';
        this.treeMs = performance.now() - t0;
        this._solidsSoon();
        this.emit( 'trees', { ms: this.treeMs } );
        // the busiest part of the start is over: now the screen's refresh can be learned
        if ( this.firstFrameAt ) this._learnOnce( 'trees' );
        this._learnTry();
      }
    };
    // brief 07: the worker first; whatever it leaves (it said no, or failed) the slices above build
    if ( treeWorkerState() === 'main' || treeWorkerState() === 'fallback' ) { setTimeout( step, 30 ); return; }
    buildTrees( list, this.section.landmarksUrl ? { indirect: true } : {}, () => token !== this.treeToken ).then( ( r ) => {
      this.treeLongestMs = Math.max( this.treeLongestMs, r.longest || 0 );
      if ( r.stopped || token !== this.treeToken ) { this._treesBuilding = false; this._learnTry(); return; }
      setTimeout( step, 0 ); // all built: step only finishes; else it builds the rest on the page
    } );
  }

  // ---- looks ----------------------------------------------------------

  // Shading values that depend on the level (see the section); a value given in the URL wins.
  applyLevelTuning() {
    for ( const [ k, byLevel ] of Object.entries( this.section.levelTuning ) ) {
      if ( this.pinned?.has( k ) ) continue;
      shared[ k ].value = byLevel[ this.level ] ?? byLevel.medium;
    }
  }

  setLook( mode ) { this.lookMode = mode === 'coded' ? 'coded' : 'natural'; this.applyColours(); this.requestRender(); }
  // (person 2026-12-19: "if outlines are turned off, all outlines should be turned off even when a part is selected", and
  // 2026-12-22: "no outlines should not apply to the blue highlight") The switch is for the black lines only. `asked` is the
  // user's own switch: off, the selected part's black line goes as every other's does; its blue edge and see-through
  // overlay, and those of the parts a question marks, are drawn all the same (_updateXray).
  setOutlines( on, asked = on ) { this.outlines = !! on; this.outlinesAsked = !! asked; this.applyVisibility(); this._updateXray(); this.requestRender(); }
  setTheme( theme ) {
    this.theme = theme === 'light' ? 'light' : 'dark';
    fadeTheme( this.theme );
    this.applyColours();
    this.requestRender();
  }

  // "Plain": the selected part is the only part shown. Nothing is there to tell it from, so it
  // is drawn as every part is (no blue outline, no see-through overlay).
  _isPlain() { return !! this.selected && this.selected === this._soloPart(); }

  // Tint a set of parts (Relations: the bones that join the selected one). tints: a Map of part
  // id -> colour, or null to clear. The tones are worked out once per colour; nothing runs per frame.
  // 2026-12-17 (his ask, notes beside the model): the parts of the open notes in their colours, every
  // other part grey so she keeps to them (null: all in their colours). A tint (Relations) still wins.
  setFocus( ids ) {
    const next = ids && ids.length ? new Set( ids ) : null;
    const key = ( x ) => x ? [ ...x ].sort().join() : '';
    if ( key( next ) === key( this._focus ) ) return;
    this._focus = next;
    this.applyColours();
    this.requestRender();
  }
  _greyTone() {
    if ( ! this._grey ) this._grey = deriveTones( '#b9bec6', { cavity: CODED_CAVITY } );
    return this._grey;
  }
  // the rest of a selectFocus section while a part is picked: a dark grey that steps back
  _dimTone() {
    if ( ! this._dim ) this._dim = deriveTones( '#767c86', { cavity: CODED_CAVITY } );
    return this._dim;
  }
  // through: the tinted parts are marked as a picked part is (the outline, and the see-through layer where others
  // cover them), in their own tint: the parts a review question asks about (js/review_model.js)
  setTints( tints, { through = false } = {} ) {
    const next = tints && tints.size ? new Map() : null;
    if ( next ) {
      this._tintTones = this._tintTones || new Map();
      for ( const [ id, colour ] of tints ) {
        if ( ! this.parts.has( id ) ) continue;
        if ( ! this._tintTones.has( colour ) ) this._tintTones.set( colour, deriveTones( colour, { cavity: CODED_CAVITY } ) );
        next.set( id, this._tintTones.get( colour ) );
      }
    }
    const key = ( map ) => map ? [ ...map ].map( ( [ id, tone ] ) => id + ':' + tone.base.getHexString() ).sort().join() : '';
    const marked = !! ( through && next && next.size );
    if ( key( next ) === key( this._tints ) && marked === !! this._through ) return;
    this._tints = next && next.size ? next : null;
    this._through = marked;
    this.tinted = this._tints ? [ ...this._tints.keys() ] : [];
    this.applyColours();
    this.requestRender();
  }
  // The parts a question is about (js/review_model.js), or null: drawn even while their layer is off or faded ("Only
  // this" on a part of another layer), or she would be asked about something she cannot see. The layer buttons stay as
  // they are, and so does the rest of the layer.
  setAsked( ids ) {
    const next = ids && ids.length ? new Set( ids ) : null;
    const key = ( x ) => x ? [ ...x ].sort().join() : '';
    if ( key( next ) === key( this._asked ) ) return;
    this._asked = next;
    this.applyVisibility();
    this.requestRender();
  }

  // The bones whose landmarks are painted now (js/regions.js, js/twins.js). A joint's cartilage coats its bone (the model
  // list's "on"), so it would hide the paint of every joint surface: the sheets on these bones are drawn see-through
  // meanwhile, as any other layer that covers what is picked, and a tap goes through them to the bone.
  setBare( bones ) {
    const on = ( d ) => ( typeof d.on === 'string' ? [ d.on ] : d.on ? Object.values( d.on )[ 0 ].map( ( r ) => r[ 0 ] ) : [] );
    const next = new Set( [ ...this.parts.values() ].filter( ( p ) => on( p.def ).some( ( b ) => bones.includes( b ) ) ).map( ( p ) => p.def.id ) );
    if ( next.size === ( this._bare?.size || 0 ) && [ ...next ].every( ( id ) => this._bare.has( id ) ) ) return;
    this._bare = next;
    this.applyVisibility();
    this.requestRender();
  }

  applyColours() {
    this.together.stale = true;
    this._plain = this._isPlain();
    // outline: 2 CSS px at pixel ratio 1, 1.75 on high-density screens (never under 1.5)
    const width = ( window.devicePixelRatio || 1 ) < 1.5 ? 2 : 1.75;
    // a section whose parts lie inside one another (selectFocus): the picked part in its colours, the rest grey
    const focus = this._focus || ( this.section.selectFocus && this.selected && ! this._plain ? new Set( [ this.selected ] ) : null );
    for ( const [ id, p ] of this.parts ) {
      const sel = id === this.selected && ! this._plain;
      // every part in its own colours, the selected one too (the outline marks it)
      const src = this._tints?.get( id ) || ( focus && ! focus.has( id ) ? ( this._focus ? this._greyTone() : this._dimTone() ) : this.lookMode === 'coded' ? p.coded : p.natural );
      const u = p.mat.uniforms;
      u.uBase.value.copy( src.base );
      u.uMid.value.copy( src.mid );
      u.uShade.value.copy( src.shade );
      u.uCavity.value.copy( src.cavity );
      u.uLine.value.copy( src.line );
      u.uFx.value = 1;
      // a tissue's mottle (manifest part mottle: { color, k, scale }), on its own natural tones only
      const mo = p.def.mottle;
      u.uMottle.value = mo && src === p.natural ? mo.k : 0;
      if ( mo && src === p.natural ) {
        const c = new THREE.Color( mo.color ), b = p.natural.base;
        u.uMottleTint.value.setRGB( c.r / Math.max( b.r, 1e-3 ), c.g / Math.max( b.g, 1e-3 ), c.b / Math.max( b.b, 1e-3 ) );
        u.uMottleScale.value = mo.scale;
      }
      const asked = this._through && this._tints.has( id );
      // a tendon or an aponeurosis stays pale in a tint, but one that a question asks about has to show its colour
      p.tendonPale ??= u.uTendonK.value;
      u.uTendonK.value = asked ? ASKED_TENDON : p.tendonPale;
      p.mat.stencilRef = sel || asked ? 1 : 0;
      // its own outline as every part's (the blue one is selLine, drawn round it)
      const hu = p.hullMat.uniforms;
      hu.uColor.value.copy( src.outline );
      hu.uWidth.value = width;
      if ( ! this._slots.get( id ) ) this.ink.material.uniforms.uInk.value.copy( src.outline );
      if ( p.toonMat ) p.toonMat.color.copy( src.base );
    }
    this._updateXray();
  }

  // The marks that show a part through whatever covers it (see SEL_COLOR): on the selected part, or on the parts a
  // question asks about, in their tint (setTints, through)
  _updateXray() {
    const sel = this.selected && this.parts.get( this.selected );
    const can = ( p ) => !! ( p && p.mesh && ! p.hidden && ! p.missing && ! this.fallback );
    const asked = this._through ? [ ...this._tints.keys() ].map( ( id ) => this.parts.get( id ) ).filter( can ) : [];
    const list = asked.length ? asked : [ sel ];
    const show = !! asked.length || ( can( sel ) && ! this._plain );
    const color = asked.length ? this._tints.get( asked[ 0 ].def.id ).base : SEL_COLOR;
    for ( const m of [ this.xray, this.selLine ] ) m.material.uniforms.uColor.value.copy( color );
    this.xray.material.uniforms.uAlpha.value = this._xrayAlpha();
    // cut-open shells (the periosteum of a halved bone) show their inside: both faces mark the
    // stencil, or the blue outline's hull would fill the open shell
    const side = this.section.selectFocus ? THREE.DoubleSide : THREE.FrontSide;
    if ( this.xray.material.side !== side ) { this.xray.material.side = side; this.xray.material.needsUpdate = true; }
    for ( let i = 0; i < Math.max( list.length, this._marks.length ); i ++ ) {
      const s = this._markSet( i ), on = show && !! list[ i ];
      s.part = list[ i ] || null;
      if ( on ) s.xray.geometry = s.part.mesh.geometry;
      else if ( s.xray.geometry.attributes.position ) s.xray.geometry = new THREE.BufferGeometry();
      // the blue outline and its rim go with the x-ray (they need its stencil marks)
      s.rim.geometry = s.line.geometry = s.xray.geometry;
      s.xray.visible = on;
      s.rim.visible = s.line.visible = on;   // (whatever the Outlines switch says: setOutlines)
    }
    this._marksFollow();
    if ( ! show ) this._pulseSet( 0 );
  }
  // parts inside one another (selectFocus): a faint see-through layer, the rest is grey already
  _xrayAlpha() { return this.section.selectFocus ? SEL_XRAY_FOCUS_ALPHA : this._through ? ASKED_XRAY_ALPHA : SEL_XRAY_ALPHA; }
  // the marks of the i-th marked part (made when a question first needs them; the first set is the selection's)
  _markSet( i ) {
    while ( this._marks.length <= i ) {
      const copy = ( m ) => {
        const o = m.clone();
        o.raycast = m.raycast;
        o.geometry = new THREE.BufferGeometry();
        o.visible = false;
        this.root.add( o );
        return o;
      };
      const s = this._marks[ 0 ];
      this._marks.push( { xray: copy( s.xray ), rim: copy( s.rim ), line: copy( s.line ), part: null } );
    }
    return this._marks[ i ];
  }
  // every mark sits where its part is drawn (a part may be sliding home after a spread)
  _marksFollow() {
    for ( const s of this._marks ) {
      for ( const m of [ s.xray, s.rim, s.line ] ) {
        if ( s.part && s.part.mesh ) m.matrix.copy( s.part.mesh.matrix ); else m.matrix.identity();
        m.matrixWorldNeedsUpdate = true;
      }
    }
  }
  // all of them, for a figure that leaves the marks out
  get marks() { return this._marks.flatMap( ( s ) => [ s.xray, s.rim, s.line ] ); }

  // the soft pulse of a new selection: 0 -> 1 -> 0 over SEL_PULSE_MS (a smooth bump)
  _pulseStart() {
    this._pulseSet( 0 );
    this._pulse = this.selected && ! this._plain && ! this.fallback && ! this.testing && ! reducedMotion() ? { id: this.selected, t0: performance.now() } : null;
  }
  _pulseSet( k ) {
    this.selRim.material.uniforms.uGrow.value = this.selLine.material.uniforms.uGrow.value = k * SEL_PULSE_PX;
    // (a cut view keeps its fainter see-through layer once the pulse is over: it used to end on the full one, which
    // painted every covered face of the picked part blue)
    this.xray.material.uniforms.uAlpha.value = this._xrayAlpha() + k * 0.25;
    if ( ! k ) this._pulse = null;
  }
  // one frame of the pulse; true while it goes on
  _stepPulse( now ) {
    const pu = this._pulse;
    if ( ! pu || pu.id !== this.selected ) { this._pulseSet( 0 ); return false; }
    const e = ( now - pu.t0 ) / SEL_PULSE_MS;
    if ( e >= 1 ) { this._pulseSet( 0 ); return false; }
    this._pulseSet( Math.sin( Math.PI * Math.max( 0, e ) ) ** 2 || 1e-6 );
    return true;
  }

  // The parts that go see-through because they hide a deep muscle that plays (a Set of ids), or null when the Play is over:
  // their red does, their tendons and their outline stay as they are (person, 2026-12-22: "Some of the tendons disappear when
  // the animation play"). Nothing is hidden by it, and no choice of the person is changed.
  setSeeThrough( parts ) {
    const next = parts?.size ? parts : null, key = ( ids ) => ( ids ? [ ...ids ].sort().join() : '' );
    if ( key( next ) === key( this.seeThrough ) ) return;
    this.seeThrough = next;
    this.applyVisibility();
    this.requestRender( true );
  }

  // (what such a part is drawn with, made ready before the first Play: js/ahead.js)
  playAhead() {
    const p = [ ...this.parts.values() ].find( ( q ) => q.def.material === 'muscle' );
    if ( p ) for ( const m of [ fadeMaterial( fadeColour( p.def ), true ), tendonOnly( p.mat ) ] ) this.ahead.add( m, null, true );
  }

  // (it goes where the part's own mesh goes, and has its shape: also while a Play bends it, and on another level of detail)
  _redMesh( p ) {
    const m = new THREE.Mesh( undefined, fadeMaterial( fadeColour( p.def ), true ) );
    Object.defineProperty( m, 'geometry', { get: () => p.mesh.geometry, set() {} } );
    m.raycast = noRaycast;
    m.renderOrder = 2;
    m.matrixAutoUpdate = false;
    p.mesh.add( m );
    return m;
  }

  applyVisibility() {
    // (a level of which only some files are there, and now a part is shown that is in none of them: back to the whole one under it)
    if ( this._set?.files && ! this._putting && ! this._covers( this._set ) ) { this._put( this._set.under, false ); return; }
    let shown = 0, sig = 0, at = 0;
    for ( const p of this.parts.values() ) {
      at ++;
      if ( ! p.mesh ) continue;
      // (the muscle motion's "only the affected muscles": js/muscle_motion.js; the bones stay)
      const asked = !! this._asked?.has( p.def.id ); // (setAsked)
      // ("Only this": nothing but the kept parts, so not the bones that a Play brings along either; rest: the other layers
      // round them, pale, while its switch is on, and those bones with them)
      const rest = p.aux ? this.keeping && this.restPale : this.isRest( p );
      const show = ( ! p.hidden || rest ) && ! p.missing && ! ( p.aux && ( this.keeping && ! rest || ! this.auxOn?.has( p.aux ) ) ) && ( asked || ! this._isLayerOff( p ) ) && ! this._unseen( p ) && ! ( this._motionOnly && p.def.layer === 'muscle' && ! this._motionOnly.has( p.def.id ) );
      // faded: the rest round what "Only this" keeps, another layer than the whole that is lit (not hidden: only the toggles
      // and "Only this" hide a layer), or a sheet of cartilage on a bone whose landmarks are painted (setBare)
      const away = show && ! asked && ( rest || this._apartAway( p.def.id ) || ( !! this._litKind && this._spreadKind( p.def.id ) !== this._litKind ) || !! this._aside?.has( p.def.id ) || !! this._bare?.has( p.def.id ) );
      // or what lies in front of a deep muscle while its Play runs (js/play_view.js; it counts as shown)
      const front = show && ! asked && ! away && ! this.fallback && !! this.seeThrough?.has( p.def.id );
      p.mesh.visible = show; p.away = away;
      const as = away ? 'away' : front ? 'front' : null;
      if ( as !== ( p.fadedAs ?? null ) ) {
        p.fadedAs = as; p.faded = away || front;
        // (front: the part's own mesh goes on drawing the tendon, a second one draws the red over it)
        p.mesh.material = away ? fadeMaterial( fadeColour( p.def ) ) : front ? p.tendonMat ||= tendonOnly( p.mat ) : this.fallback && p.toonMat ? p.toonMat : p.mat;
        if ( front && ! p.redMesh ) p.redMesh = this._redMesh( p );
        if ( p.redMesh ) p.redMesh.visible = front;
        if ( away ) p.mesh.layers.disable( ID_LAYER ); else p.mesh.layers.enable( ID_LAYER );
        p.mesh.renderOrder = away ? 2 : 0;
      }
      if ( show && ! away && ! p.aux ) shown ++;
      if ( show && ! away ) sig = ( Math.imul( sig, 31 ) + at ) | 0;
    }
    // (which parts are drawn changed: a spread of several layers is planned for those, see _world)
    // (the spread that is on was made for those that were drawn: at rest it is looked at again, as after a turn, see _turnSoon.
    // A layer turned on, or "Show all", buried the picked part under what came until the model was turned.)
    if ( sig !== this._shownSig ) { this._shownSig = sig; this._shownSeq = ( this._shownSeq || 0 ) + 1; if ( this._layered ) this._ap.eye = null; }
    // every part back: nothing is kept any more
    if ( this.keeping && [ ...this.parts.values() ].every( ( p ) => ! p.hidden ) ) { this.keeping = false; this.framed = false; this._rest = null; }
    this._shownCount = shown;
    // the selected part alone is drawn plain: when that flips, the colours follow
    if ( this._isPlain() !== !! this._plain ) this.applyColours();
    for ( const [ id, p ] of this.parts ) {
      if ( ! p.mesh ) continue;
      // the selected part keeps its outline where the view itself draws none (not when the user turned outlines off; not when it is drawn plain; not in a cut view, where
      // dark ink round every fine strut would bury the part's own colours: the blue line alone marks it there)
      p.hullMesh.visible = p.mesh.visible && ! p.faded && ! this.fallback && ( this.outlines || ( id === this.selected && ! this._plain && ! this.section.selectFocus && this.outlinesAsked !== false ) );
    }
    // one part on its own ("Only this"): its own fine shadow, no cavity tone, no suture lines
    shared.uIso.value = shown === 1 ? 1 : 0;
    // mandible hidden: the mouth is open, so the palate is no longer a cavity
    const open = !! this.parts.get( this.section.mouth )?.hidden;
    this.together.stale = true;
    for ( const [ id, p ] of this.parts ) {
      const roof = this.section.mouthRoof.includes( id ) || p.def.material === 'tooth';
      p.mat.uniforms.uCavFine.value = open && roof ? 1 : 0;
    }
    this._updateXray();
    if ( this.stressGroups.length ) this.setStress( this.stressCount, false );
    this._apartShown( shown );
    this._zoomLimit();
  }

  // one part on its own, or a few kept parts, may be looked at from much closer than the whole skull
  // While spread the parts reach further out: the limit grows by the largest target offset of a
  // part shown (so the near plane cuts nothing), and during the spread's animation it follows it.
  _zoomLimit() {
    const reach = this._apartReach();
    let min = this.section.minDistance + reach;
    if ( this.stressCount === 1 && ( this.keeping || this._soloPart() ) ) {
      const r = this._shownRadius();
      if ( r ) min = Math.min( this.section.minDistance + reach, r + 0.02 );
    }
    // 2026-12-17 (his ask: a tooth could not be looked at closely): a part selected may be come as close
    // to as its own size allows (about one and a half times its radius), not only the whole skull's limit
    const sp = this.selected && this.parts.get( this.selected );
    if ( sp && sp.mesh && sp.mesh.visible ) {
      const g = sp.mesh.geometry;
      if ( ! g.boundingSphere ) g.computeBoundingSphere();
      const r = g.boundingSphere && ! g.boundingSphere.isEmpty() ? g.boundingSphere.radius : 0;
      if ( r ) min = Math.min( min, Math.max( 0.012, r * 1.6 + reach ) );
    }
    // a card that shows something small on the model (the incisor overlaps: js/dental_marks.js) may come closer
    if ( this.closeLook ) min = Math.min( min, this.closeLook + reach );
    // the near plane comes along, so a close look cuts nothing
    const near = Math.max( 0.002, Math.min( 0.01, min * 0.3 ) );
    if ( Math.abs( this.camera.near - near ) > 1e-6 ) { this.camera.near = near; this.camera.updateProjectionMatrix(); }
    const an = this._ap.anim;
    if ( an ) { if ( an.minFrom === undefined ) an.minFrom = this.controls.minDistance; an.minTo = min; } else this.controls.minDistance = min;
    this._updateMaxDistance(); // (parts spread apart reach further out)
  }

  // how close the camera may come while such a card is open (metres), or 0 for the usual limit
  setCloseLook( r ) {
    const next = r > 0 ? r : 0;
    if ( next === ( this.closeLook || 0 ) ) return;
    this.closeLook = next;
    this._zoomLimit();
  }

  // radius of a sphere around the parts shown (from their bounding spheres); 0 when none
  _shownRadius() {
    let s = null;
    for ( const [ id, p ] of this.parts ) {
      if ( ! p.mesh || ! p.mesh.visible || p.away ) continue;
      const g = p.mesh.geometry;
      if ( ! g.boundingSphere ) g.computeBoundingSphere();
      if ( ! g.boundingSphere || g.boundingSphere.isEmpty() ) continue;
      // while spread: where the part will be when the animation has ended
      const b = this._apOff( id ) ? g.boundingSphere.clone().translate( this._apOff( id ) ) : g.boundingSphere;
      if ( s ) s.union( b ); else s = b.clone();
    }
    return s ? s.radius : 0;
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

  // soon: a tap on the model: the highlight is drawn first, and who listens for 'select' (the card, the parts list, the
  // landmarks) is told right after that frame. Told at once, their work stood between the tap and its highlight.
  // Everything else is told at once, as whoever asks goes on with the new card. tellNow(): what is owed, now.
  select( id, { soon = false } = {} ) {
    if ( id && ! this.parts.has( id ) ) id = null;
    if ( id && this.sideOff( id ) ) id = this.parts.get( id ).def.mirror_of; // (the opposite side is switched off)
    if ( id === this.selected ) { if ( ! soon ) this.tellNow(); return; }
    if ( id !== this.focusId ) this.focusId = null;
    this._focusWait = null;
    this.selected = id;
    this._untold = null; // (a pick not told yet: this one takes its place)
    if ( soon ) this._tellSoon( id ); // (before the spread asks for its own turn below: the card comes first)
    if ( this._apartWait && this._apartWait !== id ) this._apartWait = null; // (a spread waiting for another part)
    // spreadOnSelect (the default): a part selected is spread around at once; while spread, the
    // parts stay where they are and the spread goes on around the new part (only "Put back"
    // sends them home; with no part selected they stay too). Without it: re-centred, or back.
    if ( ! this.spreadOnSelect ) this._apartFollow();
    else if ( ! id ) this._apartDrop();
    this.applyColours();
    this.applyVisibility();
    if ( id && this.spreadOnSelect ) {
      // (before the bounds trees are there, it waits for them and for the preparation)
      // (2026-12-18, perf: the person saw a muscle's outline come a second or more after the tap. Working out the
      // spread, 60 to 250 ms for a muscle and once seconds, ran before the frame with the outline was drawn. Now the
      // outline is drawn first and the spread is worked out in a task after that frame; the card's button reads
      // "pending" meanwhile, as it does while the preparation is made.)
      if ( ! this._ap.on ) {
        if ( this.canApart() ) {
          this._apartWait = id;
          if ( this.treesReady ) this._afterDrawn( () => {
            if ( this._apartWait !== id || this.selected !== id || this._ap.on ) return;
            if ( this._solidsBusy && ! this._layered ) return; // (the preparation running takes it up and starts it: _apartGo; several layers as one world do not wait for it)
            this._apartWait = null;
            if ( ! this.setApartSoon() ) this.emit( 'apart', { on: this._ap.on, id: this._ap.id } );
          } );
        }
      } else if ( this.canApart() ) this._afterDrawn( () => { if ( this.selected === id && this._ap.on && this._ap.id !== id && this.canApart() ) this._apartAim( id, this._apartMs( APART_MS ), true ); } );
      else this._apartDrop();
    }
    this._pulseStart();
    this.requestRender();
    if ( ! soon ) this.emit( 'select', id );
  }
  _tellSoon( id ) {
    const tell = () => { if ( this._untold === job ) this.tellNow( true ); }, job = this._untold = { id, tell };
    this._afterDrawn( tell );
    setTimeout( tell, 250 ); // (no frame comes: the page was left right after the tap)
  }
  // (the second value of the event, true: the highlight has just been drawn and the model still moves, so what can wait
  // for the next frame does)
  tellNow( moving = false ) {
    const job = this._untold;
    if ( ! job ) return;
    this._untold = null;
    this.emit( 'select', job.id, moving );
  }
  // While parts are kept, the remaining ones are framed again (if the camera still sits where a
  // framing put it).
  hide( id ) {
    const p = this.parts.get( id );
    if ( ! p ) return;
    const spread = this._ap.on; // never re-framed while spread (the camera stays)
    p.hidden = true;
    this._rest?.gone.add( id );   // (by hand: not one of the rest that stands pale round "Only this")
    if ( this.selected === id ) this.select( null );
    this.applyVisibility();
    this.requestRender();
    this.emit( 'visibility' );
    if ( this.keeping && this.framed && this.shownCount() && ! spread ) this.reframe();
  }
  // The layer toggles (person, 2026-12-17: only they hide a layer, and since 2026-12-28 "Only this"): a layer off is not
  // drawn whatever else shows or hides parts ("Show all" included); a selected part of it is let go. With the layer of the
  // only part kept turned off nothing would be left to look at: "Only this" is over then, and the layers still on are back
  setLayerOff( layer, off ) {
    if ( layer === 'other_side' ) { this.setBothSides( ! off, { now: true } ); return; } // (layersOffOf)
    if ( off === this.layerOff.has( layer ) ) return;
    if ( off ) this.layerOff.add( layer ); else this.layerOff.delete( layer );
    // (a tooth goes with the bones too)
    if ( off && this.selected && ! this._asked?.has( this.selected ) && this.layersOffOf( this.selected ).includes( layer ) ) this.select( null );
    this.applyVisibility();
    if ( off && this.keeping && ! this.shownCount() ) this.showAll();
    this.requestRender();
    this.emit( 'visibility' );
    this.emit( 'layers', [ ...this.layerOff ] );
  }
  // A whole lit by itself (js/feat_relations.js openWhole): the layers its parts do not belong to are drawn faded,
  // as they are for a picked part of another layer (person, 2026-12-17: only the toggles hide a layer). No ids: as
  // before.
  setLit( ids ) {
    const kind = ids?.length && this._spreadKinds.size > 1 ? this._spreadKind( ids[ 0 ] ) : null;
    if ( kind === this._litKind ) return;
    this._litKind = kind;
    this.applyVisibility();
    this.requestRender();
  }
  // Parts that cover an item over several bones step back: drawn faded as a layer beside the picked one is, never hidden
  // (person, 2026-12-17: only the toggles hide something). A Set of ids; null: as before (js/feat_landmarks.js uncover)
  setAside( ids ) {
    const next = ids?.size ? ids : null;
    if ( ! next && ! this._aside ) return;
    this._aside = next;
    this.applyVisibility();
    this.requestRender();
  }
  // the layers turned off that keep a part from being drawn: its own, and for a tooth the bones' (the teeth go
  // with the bones). A part opened from a row of a card turns them on again (js/feat_relations.js jump).
  layersOffOf( id ) {
    const p = this.parts.get( id ), layer = p ? partLayer( p.def ) : null, off = [ layer, layer === 'tooth' ? 'bone' : null ].filter( ( l ) => l && this.layerOff.has( l ) );
    if ( this.sideOff( id ) ) off.push( 'other_side' ); // (not a layer, but turned on again in the same way: setLayerOff)
    return off;
  }
  // (the teeth go with the bones)
  _isLayerOff( p ) {
    const l = partLayer( p.def );
    return this.layerOff.has( l ) || ( l === 'tooth' && this.layerOff.has( 'bone' ) );
  }
  // "Only this": the part on its own, in the middle of the free area and filling it, seen from
  // the side it was seen from; from then on the camera turns about the part's own middle. The
  // parts shown from now on are kept: a pick from the list adds to them (see frameShown).
  isolate( id ) {
    if ( ! this.parts.has( id ) ) return;
    const dir = this._direction();
    this.isolated = { id };   // (each time another object: whose doing it was, see js/feat_landmarks.js setAlone)
    this.keepOnly( [ id ], this._spreadKind( id ) );
    if ( this.level && this._soloPart() === id ) this._frameShownFrom( dir.theta, dir.phi );
  }
  // These parts and nothing else, whatever layer it is of (person, 2026-12-28: "should only show that part all others are
  // hidden", then "Actually keep the ghosting but allow toggle": setRestPale). The camera stays. kind: the layer whose other
  // parts stay hidden with the switch on as well; gone: what was hidden before, else what is hidden now. False: none is here
  keepOnly( ids, kind = null, gone = null ) {
    const keep = new Set( ids.filter( ( id ) => this.parts.has( id ) ) );
    if ( ! keep.size ) return false;
    this._rest = { kind: kind ?? this._spreadKind( ids.find( ( id ) => keep.has( id ) ) ),
      gone: new Set( gone || [ ...this.parts ].filter( ( [ id, p ] ) => p.hidden && ( ! ( this.keeping && this._rest ) || this._rest.gone.has( id ) ) ).map( ( [ id ] ) => id ) ) };
    for ( const [ id, p ] of this.parts ) if ( ! p.aux ) p.hidden = ! keep.has( id );
    this.keeping = true;
    this.applyVisibility();
    this.requestRender();
    this.emit( 'visibility' );
    return true;
  }
  // Is the part one of the rest round what "Only this" keeps, that is of another layer and shown before? With the switch on
  // the rest is drawn pale. It counts as hidden all the same: not picked, framed, spread or counted, its eye is shut
  isRest( p, on = this.restPale ) { return !! on && this.keptOut( p ) && this._spreadKind( p.def.id ) !== this._rest.kind; }
  // only "Only this" hides it (whatever its layer)
  keptOut( p ) { return this.keeping && !! this._rest && p.hidden && ! p.aux && ! this._rest.gone.has( p.def.id ); }
  // the switch has something to show: a layer that is on beside the kept parts
  get hasRest() { return this.keeping && [ ...this.parts.values() ].some( ( p ) => ! p.missing && this.isRest( p, true ) && ! this._isLayerOff( p ) ); }
  setRestPale( on ) {
    if ( !! on === this.restPale ) return;
    this.restPale = !! on;
    this.applyVisibility();
    this.requestRender();
    this.emit( 'visibility' );
  }
  // what is shown now, and back to it: a place that its neighbours cover is shown on its bone alone (isolate), and
  // the way back from it (js/main.js goBack) shows again what that hid; the camera is the caller's
  shownNow() { return { ids: [ ...this.parts.keys() ].filter( ( id ) => ! this.parts.get( id ).hidden ), keeping: this.keeping, rest: this._rest }; }
  showAgain( { ids, keeping, rest } ) {
    for ( const id of ids ) if ( this.parts.has( id ) ) this.parts.get( id ).hidden = false;
    this.keeping = keeping;
    this._rest = rest || null;
    this.applyVisibility();
    this.requestRender();
    this.emit( 'visibility' );
  }
  // every part back; after parts were kept (or one part on its own), the whole skull comes back
  // into the free area, seen from the same side
  showAll() {
    const from = this.keeping || !! this._soloPart();
    const dir = this._direction();
    for ( const p of this.parts.values() ) p.hidden = false;
    this.keeping = false;
    this.framed = false;
    this._aside = this._rest = null;
    this.applyVisibility();
    this.requestRender();
    this.emit( 'visibility' );
    // a part is selected: the camera stays on it (the owner's wish), only the other parts come back
    // (person, 2026-12-18: "some buttons make the view switch angles too much like show all": from the side it was seen from)
    if ( from && this.selected && this.level && this.stressCount === 1 ) { this.focusPart( this.selected, 350, dir ); return; }
    if ( from && this.level && this.stressCount === 1 ) {
      const fit = this.fitOutline( dir.theta, dir.phi, this.selected ? this.section.focusFill : this.section.homeFill );
      if ( fit ) { this.focusId = null; this.flyTo( { theta: dir.theta, phi: dir.phi, radius: fit.radius, target: fit.target } ); }
    }
  }
  // "Reset": every part back and the home view
  reset( ms = 350 ) {
    // a spread goes back (animated; at once with ms 0); the selection stays
    this._apartAim( null, ms > 0 ? this._apartMs( APART_MS ) : 0 );
    let any = !! this._aside;
    this._aside = this._rest = null;
    for ( const p of this.parts.values() ) if ( p.hidden ) { p.hidden = false; any = true; }
    this.keeping = false;
    this.framed = false;
    if ( any ) { this.applyVisibility(); this.emit( 'visibility' ); } else this._zoomLimit();
    this.view( 'home', ms );
  }
  // the side the camera looks from: where a flight in progress will end, else where it is now
  _direction() {
    if ( this.tween ) return { theta: this.tween.b.theta, phi: this.tween.b.phi };
    const s = this._toFrame( this.camera.position.clone().sub( this.controls.target ) );
    return { theta: s.theta, phi: s.phi };
  }
  // fly to the parts shown (one part on its own, or the kept parts) seen from (theta, phi): their
  // outline in the middle of the free area, filling it; the camera then turns about their middle
  _frameShownFrom( theta, phi, ms = 350 ) {
    if ( this.stressCount !== 1 ) return false;
    const pts = this._shownPoints();
    const fit = pts && this.fitOutline( theta, phi, this.section.homeFill, pts );
    if ( ! fit ) return false;
    this.focusId = null;
    this.framed = true;
    this.lastFit = { theta, phi, radius: fit.radius, target: fit.target.clone() };
    this.flyTo( { theta, phi, radius: fit.radius, target: fit.target }, ms );
    return true;
  }
  // the parts shown, framed together from the side the camera is on now (a pick from the list
  // while parts are kept)
  frameShown( ms = 350 ) {
    if ( ! this.level ) return false;
    const d = this._direction();
    return this._frameShownFrom( d.theta, d.phi, ms );
  }

  // Frame the available home bones of a region in the current direction (or from the side given).
  frameRegion( ids, ms = 350, side = this._direction() ) {
    const fit = this.regionFit( ids, side );
    if ( ! fit ) return false;
    this.focusId = null;
    this.framed = false;
    this.flyTo( { theta: side.theta, phi: side.phi, radius: fit.radius, target: fit.target }, ms );
    return true;
  }
  // where the camera frames these parts together from a side: { radius, target }, or null
  regionFit( ids, { theta, phi } ) {
    const chunks = Array.from( ids, ( id ) => this._partPoints( id ) ).filter( Boolean );
    if ( ! chunks.length ) return null;
    const points = new Float32Array( chunks.reduce( ( size, chunk ) => size + chunk.length, 0 ) );
    let offset = 0;
    for ( const chunk of chunks ) {
      points.set( chunk, offset );
      offset += chunk.length;
    }
    return this.fitOutline( theta, phi, this.section.homeFill, points );
  }

  // the free area changed (or a kept part was hidden) while the shown parts are framed: frame them again
  reframe( ms = 350 ) {
    if ( ! this.framed || ! this.level || ! this.shownCount() ) return false;
    const d = this._direction();
    if ( this.framed === 'whole' ) return this.frameWhole( d, ms );
    return this._frameShownFrom( d.theta, d.phi, ms );
  }

  // ---- (redesign) a panel takes part of the screen for a while: My notes, the review's dashboard ----
  // The whole model stands on the screen (no part framed or shown alone): as far away as the home view would be from this
  // side, or farther.
  isWhole() {
    if ( this.framed || this.focusId || this.keeping || ! this.level || this.stressCount !== 1 || this._soloPart() ) return false;
    const pose = this.poseNow(), fit = this.fitOutline( pose.theta, pose.phi, this.section.homeFill );
    return !! fit && pose.radius > 0.95 * fit.radius;
  }
  // The whole model in the free area as it is now, from the side given (else the one it is seen from). Upright a panel leaves
  // half of the screen: the top of a head stood past its edge.
  frameWhole( dir = this._direction(), ms = 350 ) {
    const { theta, phi } = dir, fit = this.fitOutline( theta, phi, Math.max( this.section.homeFill, 0.92 ) ); // (little room: smaller margins than the home view's)
    if ( ! fit ) return false;
    this.focusId = null;
    this.framed = 'whole';
    this.flyTo( { theta, phi, radius: fit.radius, target: fit.target, back: true }, ms );
    return true;
  }
  // the free area is another one than it was then
  areaMoved( then ) { return [ 'left', 'right', 'top', 'bottom' ].some( ( k ) => Math.abs( ( then[ k ] || 0 ) - ( this.insets[ k ] || 0 ) ) > 0.5 ); }
  // where the camera is, or where a flight in progress will end
  poseNow() {
    if ( this.tween ) { const b = this.tween.b; return { theta: b.theta, phi: b.phi, radius: b.radius, target: b.target.clone() }; }
    const c = this.controls, s = this._toFrame( this.camera.position.clone().sub( c.target ) );
    return { theta: s.theta, phi: s.phi, radius: s.radius, target: c.target.clone() };
  }
  // The gesture that has just ended was a tap (main.js, wirePointer: at most 8 px within 300 ms)
  // that went down at ( x, y ). It picks what was under the pointer when it LANDED, seen from the
  // camera of that moment and with the picture shifted as it was then (a card that opens or
  // closes slides it): a finger seldom lifts on the pixel it landed on, one pixel of movement
  // turns the front of the model by two or three, and a model still gliding after a drag moves
  // on under a still finger. Then what the movement took is put back: with a framing or a focus
  // marker held the camera stays where the gesture began (with nothing left to glide) and the
  // markers come back; a flight that the gesture stopped comes back and goes on from where it
  // stood (its clock moves on by the time it stood still, so no frame skips that time), and one
  // that ended by itself during the tap lands where it would have; with nothing held the camera,
  // its target and the glide are exactly as they were before the pick, so nothing jumps and a
  // glide goes on. Only right after the controls' end of that gesture: otherwise (a tap not made
  // through the controls) the pick is made with the camera as it is. A pen has no gesture of its
  // own (the pen rule switches the controls off for it), so a pen tap always picks with the
  // camera as it is and leaves what another pointer's gesture held alone. A feature can resolve
  // a part hit in the same pose. Any selection it returns is applied after the camera is restored.
  tap( x, y, pen = false, resolve = null ) {
    const pick = () => {
      const id = this.pick( x, y );
      return id && ( resolve?.( x, y, id ) ?? id );
    };
    this._glide = null;
    if ( pen ) return pick();
    const h = this._held;
    if ( ! h || ! h.end || performance.now() - h.end > 100 ) return pick();
    this._held = null;
    const cam = this.camera, c = this.controls;
    const pos = cam.position.clone(), quat = cam.quaternion.clone(), target = c.target.clone(), up = cam.up.clone(), flipped = this.flipped;
    // the camera of the gesture's start (set directly: controls.update() would fire the controls'
    // 'change', which clears the markers and stops a flight)
    cam.position.copy( h.pos );
    c.target.copy( h.target );
    if ( h.up ) { cam.up.copy( h.up ); this.flipped = h.flipped; }
    cam.lookAt( c.target );
    // lookAt() leaves the turned rotation in the world matrix, and the ray is cast from that matrix
    cam.updateMatrixWorld();
    // and the picture shifted as it was then (the slide of a card lasts 180 ms)
    const off = this.offset, offMoved = h.off.x !== off.x || h.off.y !== off.y;
    if ( offMoved ) { this.offset = { ...h.off }; this._applyOffset(); }
    const id = pick();
    if ( offMoved ) { this.offset = off; this._applyOffset(); }
    const marker = !! ( h.framed || h.focusId || h.placed );
    if ( h.tween || ! marker ) {
      // back to the camera of this moment, its world matrix up to date for the next frame and pick
      cam.position.copy( pos );
      c.target.copy( target );
      cam.quaternion.copy( quat );
      cam.up.copy( up ); this.flipped = flipped;
      cam.updateMatrixWorld();
      if ( ! h.tween ) return id;
    }
    c._sphericalDelta?.set( 0, 0, 0 );
    c._panOffset?.set( 0, 0, 0 );
    let draw;
    if ( h.tween ) {
      const tw = h.tween;
      draw = this.tween !== tw;
      // the time of its last drawn frame moves on with its clock: a second gesture that stops it
      // before a frame is drawn must take the pose it stands in now, not the one before this tap
      if ( draw && tw.stoppedAt ) { const d = performance.now() - tw.stoppedAt; tw.t0 += d; tw.at = tw.stoppedAt + d; }
      tw.stoppedAt = 0;
      this.tween = tw;
    } else draw = ! pos.equals( h.pos ) || ! target.equals( h.target );
    this.focusId = h.focusId;
    this.framed = h.framed;
    this.placed = h.placed;
    if ( draw ) this.requestRender( true );
    return id;
  }
  // ids may also name a class of the manifest (cranial, facial, hyoid, teeth_upper, teeth_lower)
  // ("Only this" is over: just these are hidden)
  setHidden( ids ) { if ( this.keeping && ! ids.length ) this.framed = false; this._rest = null; this.keeping = false; for ( const [ k, p ] of this.parts ) p.hidden = ids.includes( k ) || ids.includes( p.def.class ); this.applyVisibility(); this.requestRender(); this.emit( 'visibility' ); }
  // Hide or show several parts in one batch (an eye in the parts tree): every part named is set,
  // visibility is applied once, one 'visibility' event, at most one re-framing (as hide(): only
  // while parts are kept and the camera still sits where a framing put it). A selected part that
  // gets hidden is deselected, as hide() does. A call that would leave no part on screen changes
  // nothing and returns false; true when something changed (unknown ids are left out).
  // byHand: her own doing (an eye), so not drawn pale either round what "Only this" keeps
  setPartsHidden( ids, hidden, byHand = false ) {
    hidden = !! hidden;
    const list = [ ...new Set( typeof ids === 'string' ? [ ids ] : ids || [] ) ].map( ( id ) => this.parts.get( id ) ).filter( ( p ) => p && p.hidden !== hidden );
    if ( ! list.length ) return false;
    if ( hidden ) {
      const going = new Set( list );
      let left = 0;
      for ( const p of this.parts.values() ) if ( ! p.hidden && ! p.missing && ! p.aux && ! going.has( p ) ) left ++;
      if ( ! left ) return false;
    }
    const spread = this._ap.on; // never re-framed while spread (the camera stays)
    for ( const p of list ) p.hidden = hidden;
    if ( byHand && hidden && this._rest ) for ( const id of [].concat( ids ) ) this._rest.gone.add( id );   // (of a group also those that stood pale)
    // select( null ) applies the visibility itself (with the new flags): once in either case
    if ( this.selected && this.parts.get( this.selected ).hidden ) this.select( null );
    else this.applyVisibility();
    this.requestRender();
    this.emit( 'visibility' );
    if ( this.keeping && this.framed && this.shownCount() && ! spread ) this.reframe();
    return true;
  }
  shownCount() { let n = 0; for ( const p of this.parts.values() ) if ( p.mesh && p.mesh.visible && ! p.away ) n ++; return n; }
  // triangles of the parts shown, per level (from the manifest), for the detail governor
  shownTriangles() {
    const t = { low: 0, medium: 0, full: 0 };
    for ( const p of this.parts.values() ) {
      if ( p.hidden && ! this.isRest( p ) ) continue;
      // (a left arm or leg beside the right one does not count: the numbers it is held against are those of the files)
      if ( p.def.mirror_of && ( p.missing || ! this.parts.get( p.def.mirror_of ).hidden ) ) continue;
      const d = p.def.triangles || {};
      for ( const k in t ) t[ k ] += d[ k ] || 0;
    }
    return t;
  }

  pickables() {
    this._motionFresh?.();   // (a Play whose bent parts lie on the graphics chip: their points as they are now, js/muscle_motion.js _light)
    const out = [];
    for ( const p of this.parts.values() ) if ( p.mesh && p.mesh.visible && ! p.faded ) out.push( p.mesh );
    return out;
  }

  pick( clientX, clientY ) {
    const r = this.canvas.getBoundingClientRect();
    this._ndc.set( ( ( clientX - r.left ) / r.width ) * 2 - 1, - ( ( clientY - r.top ) / r.height ) * 2 + 1 );
    this.raycaster.setFromCamera( this._ndc, this.camera );
    const id = this.raycaster.intersectObjects( this.pickables(), false )[ 0 ]?.object.userData.partId;
    // (a bone that is only there for the Play, js/sections.js auxMembers, has no card in this view: a tap on it does nothing)
    return id && ! this.parts.get( id )?.aux ? id : null;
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
    if ( this._apOff( id ) ) c.add( this._apOff( id ) ); // while spread: where it will be
    return c.applyMatrix4( this.root.matrixWorld );
  }

  // ---- spread apart ---------------------------------------------------
  // Local: the selected part stays; the parts that touch it step back from it, whatever stands
  // in its way out moves out of that way, and a part that one of those would run into goes with
  // it; everything else stays where it is (hidden parts are treated like shown ones, so that
  // "Show all" brings them back in their spread places). The places come from js/spread.js.
  // An offset lives only on the matrices of a part's mesh and of its outline hull (the geometry
  // is never changed, so every level shows the same offsets); back together both are set to the
  // identity. The animation runs in the frame loop and counts as movement. Fitting measures the
  // parts where they will be when it has ended (the target offsets).
  // Rails: while spread and at rest, the selected part may slide along its way out (see rails,
  // railTo, railMove, railStep, railHome). The slide is one more target offset, that of the
  // selected part.
  // spreadOnSelect (the default): a selection spreads by itself, and the spread goes on from
  // part to part (see select, _apartMore): the offsets stay and add up until "Put back"
  // (setApart( false )), which alone sends every part home.

  // a part is selected and shown, at least one other part is shown, and no stress copies
  canApart() { return this._canCentre( this.selected ); }
  _canCentre( id ) {
    const p = id && this.parts.get( id );
    if ( ! p || ! p.mesh || ! p.mesh.visible || this.stressCount !== 1 ) return false;
    return this.shownCount() >= 2;
  }

  // { on, id: the centre part or null, t: the animation value on screen (0 to 1), offsets: part
  // id -> target offset (Vector3, metres; empty while off), around: the part it was last spread around,
  // also when that is no longer selected (id null) }
  get apart() { const a = this._ap; return { on: a.on, id: a.id, t: a.u, offsets: a.to, around: a.on ? a.id || a.was || null : null }; }

  // Spread on (around the selected part) or off. ms: the animation (0 = at once; "reduce motion"
  // makes it 0). True when the state changed, false when it could not or did not.
  setApart( on, ms = APART_MS ) {
    ms = this._apartMs( ms );
    if ( on ) {
      if ( ! this.canApart() || ( this._ap.on && this._ap.id === this.selected ) ) return false;
      this._apartAim( this.selected, ms );
      return true;
    }
    const was = this._ap.on;
    this._apartAim( null, ms );
    return was;
  }

  // The spread around a part that is not selected (a review question about it must not give its name away): it
  // stays where it is and the others move away from it; setApart( false ) puts them back.
  setApartAround( id, ms = APART_MS ) {
    if ( ! this._canCentre( id ) || ( this._ap.on && this._ap.id === id ) ) return false;
    this._apartAim( id, this._apartMs( ms ) );
    return true;
  }

  _apartMs( ms ) { return ms > 0 && ! reducedMotion() ? ms : 0; }

  // The target offset of a part while spread (null: none). For a part just picked, whose own spread is aimed once its
  // outline is drawn (select), it is where that spread will have it: the last part's spread is taken back first, unless she
  // moved something by hand (_apartNext, wayLeft). The camera flew to where the last spread had put it, and then after it.
  _apOff( id ) {
    const a = this._ap;
    if ( ! a.on ) return null;
    if ( id !== this.selected && this.riders.goes( id ) ) return this._apOff( this.riders.on.get( id )[ 0 ] );
    const picked = id === this.selected && a.id !== id && this.canApart(), next = picked && ! a.hand && a.baseId !== id;
    const o = ( next ? a.base?.to.get( id ) : a.to.get( id ) ) || null, k = picked ? 1 : this._spreadK( id );
    return o && k !== 1 ? o.clone().multiplyScalar( k ) : o;
  }

  // How far a part has still to go from where it is drawn, to where it stands once the spread has gone on around it (it is
  // selected: _apartNext takes the last selection's own spread back first, unless she moved something by hand) or is put
  // back; world space. What only the plan can tell (a tooth comes out of its socket) is in it when the plan is there.
  wayLeft( id ) {
    const a = this._ap, aimed = a.id === id && ! this._planJob, to = ! a.on ? null : aimed || a.hand || a.baseId === id ? a.to.get( id ) : a.base?.to.get( id );
    return this._fromDrawn( id, to );
  }
  // from where a part is drawn to where the offset to (model space; null: home) puts it, world space
  _fromDrawn( id, to ) {
    const a = this._ap, mesh = this.parts.get( id )?.mesh, way = new THREE.Vector3();
    if ( ! mesh || ! a.on && ! a.cur.size ) return way;   // (no spread: a Play may have moved it, that is not measured here)
    if ( to ) way.copy( to );
    return way.sub( _v1.setFromMatrixPosition( mesh.matrix ) ).applyMatrix3( new THREE.Matrix3().setFromMatrix4( this.root.matrixWorld ) );
  }

  // The spread's slider (spreadScale, 0.5 to 3; 1: the plan's own distances): every part but the
  // selected one stands that many times as far off its home, on the same line; the selected part
  // stays where it is. Only the drawing (and what is measured from it) changes: the plan, its
  // checks and the offsets kept are the plan's own, so a scale never changes which parts move.
  // The part that stays is the one the places were worked out around (_ap.baseId): one just picked keeps
  // its distance until its own plan is there, and one whose card was closed does not jump away. What was
  // slid by hand stays where it was put too, also while another part is picked.
  // (soft parts go SOFT_SPREAD times as far: a muscle is as thick as the room the plan makes, enough for thin
  // bones, so the gaps did not show)
  _spreadK( id ) { return id === this._ap.baseId || this._ap.handAt.has( id ) ? 1 : ( this.spreadScale || 1 ) * ( this._byKind && ! this._ap.near && SOFT_LAYERS.has( this.parts.get( id )?.def.layer ) ? SOFT_SPREAD : 1 ); }
  setSpreadScale( k ) {
    k = Math.min( 3, Math.max( 0.5, + k || 1 ) );
    if ( k === this.spreadScale ) return;
    this.spreadScale = k;
    const a = this._ap;
    if ( ! a.anim && a.cur ) this._apartShow( 1, a.cur, a.u );
    this.requestRender( true );
    this.emit( 'rails', this.railState );
  }

  // the selection moved while spread: re-centred on the new part (it slides home, the others
  // from where they are to their new places), or everything goes back when none is left
  _apartFollow() {
    if ( ! this._ap.on ) return;
    this._apartAim( this.canApart() ? this.selected : null, this._apartMs( APART_MS ) );
  }

  // after visibility is applied: fewer than two parts shown ends a spread at once (also one going
  // back); a centre part no longer shown sends it back
  _apartShown( shown ) {
    const a = this._ap;
    if ( this._inAway ) return;
    if ( ! a.on && ! a.anim ) return;
    if ( shown < 2 ) this._apartAim( null, 0 );
    else if ( a.on && a.id && a.id !== this._apFree && ! this._canCentre( a.id ) ) this._apartAim( null, this._apartMs( APART_MS ) );
  }

  // no part is selected any more while spread: every part stays where it is, without rails
  _apartDrop() {
    const a = this._ap;
    if ( ! a.on || ! a.id ) return;
    this._turnOff();
    a.was = a.id;
    a.id = null; a.rails = []; a.rail = { i: - 1, t: 0 }; a.rest = new THREE.Vector3();
    this.emit( 'apart', { on: true, id: null } );
    this.emit( 'rails', this.railState );
  }

  // The spread as it stands with no part selected (a tap beside the model after a pick, see _apartDrop), put back in
  // another view (main.js takeView): spread around the part id at once, without selecting it.
  apartAround( id ) {
    if ( ! this._canAround( id ) ) return false;
    this._apFree = id;
    this._apartAim( id, 0 );
    return true;
  }

  _canAround( id ) { return ! this.selected && ! this._ap.on && !! this.parts.get( id )?.mesh && this.stressCount === 1 && this.shownCount() >= 2; }

  // A page that goes on from another one (js/main.js carryView): the parts stand where they stood there, spread around the
  // part id (the selected one, or with none selected as in apartAround), until this page's own plan is made; then they go on
  // from there to its places. places: [ [ id, x, y, z ], ... ] as they were drawn. Only where several layers are one world,
  // whose plan comes a moment later (false else: nothing done).
  apartFrom( id, places ) {
    const a = this._ap;
    if ( a.on || ! this._layered || ! ( this.selected ? this.selected === id && this.canApart() : this._canAround( id ) ) ) return false;
    const to = new Map();
    for ( const [ k, ...at ] of places || [] ) if ( this.parts.get( k )?.mesh ) to.set( k, new THREE.Vector3( ...at ).divideScalar( this._spreadK( k ) ) );
    if ( ! to.size ) return false;
    if ( ! this.selected ) this._apFree = id;
    a.on = true; a.id = id; a.to = to;
    this._apartShow( 1, a.cur, 1 );
    this._apartAim( id, 0 );
    if ( this._planJob ) this._planJob.ms = this._apartMs( APART_MS ); // (nothing moves until the plan is there)
    this.emit( 'apart', { on: true, id } );
    return true;
  }

  // Aim the spread at the part id (null: back together), animated over ms from the offsets on
  // screen, or at once. 'apart' ( { on, id } ) when either changed. planned: with the plan just made
  // (_planLater), for the view it was made for: a turn meanwhile has its own time (_turnSoon).
  _apartAim( id, ms, keep = false, planned = false ) {
    const a = this._ap, on = !! id;
    if ( ! on || ( a.on && a.id !== id ) ) this.spreadThen = false;
    const W = on ? this._world( this._byKind ? this._spreadKind( id ) : null, id ) : null;
    this._turnOff();
    if ( ! on && ! a.on ) {
      if ( ! a.anim && ! a.cur.size && a.u === 0 ) return; // nothing to put back
      if ( a.anim && ms > 0 ) return; // already on its way back
    }
    const changed = on !== a.on || ( on && id !== a.id );
    if ( on ) { W.sel = id; if ( ! planned ) W.look( this._endDir() ); } // (the others go aside for this view)
    if ( ! on || ( this._planJob && this._planJob.id !== id ) ) this._planDrop();
    // (while a large world's plan is on its way, 9.20.6 left everything as it was until it came: the other
    // layers stayed solid in front of the selected part and its blue outline for seconds. As before 9.20.6,
    // the spread is on for the part at once: the other layers go see-through, the card's spread buttons show;
    // the parts stay where they stand until the plan comes and then go to their places.)
    const later = on && this._planLater( id, ms, keep );
    if ( later ) { a.rails = []; a.plan = null; if ( ! a.on ) a.to = new Map(); }
    // keep: the spread goes on from where the parts stand (see SpreadWorld.planFrom), after the
    // last selection's own spread was undone if she moved nothing by hand (_apartNext)
    else if ( on && keep && a.on ) a.to = this._apartNext( id );
    else if ( on ) { a.to = this._apartTargets( id ); this._apartFresh( id ); }
    else a.to = new Map();
    if ( ! later ) { a.eye = on ? W.eye : null; a.looked = null; }
    if ( ! on ) { a.rails = []; a.plan = null; a.paths = new Map(); a.rest = new THREE.Vector3(); a.applied = new Set(); a.slid = new Map(); this._apartFresh( null ); }
    a.rail = { i: - 1, t: 0 };
    if ( on && a.back && a.backId === id ) { const s = a.back, i = s.findIndex( ( x ) => x > 0 ); a.rail = { i, t: i < 0 ? 0 : s[ i ], s }; }
    a.back = null; a.backId = null;
    a.on = on;
    a.id = on ? id : null;
    a.settled = false;
    // (soft tissue: the other kinds of parts are not drawn while spread)
    if ( this._byKind && ! this._inAway ) { this._inAway = true; try { this.applyVisibility(); } finally { this._inAway = false; } }
    if ( ms > 0 ) {
      const from = new Map();
      for ( const [ k, v ] of a.cur ) from.set( k, v.clone() );
      a.anim = { t0: performance.now(), ms, from, u0: a.u };
      this.requestRender( true );
    } else {
      a.anim = null;
      this._apartShow( 1, a.cur, a.u );
      a.settled = on;
      this.requestRender();
    }
    this._zoomLimit();
    if ( this.placed && ! later ) this.placed.follow( Math.max( ms, this.tween ? this.tween.t0 + this.tween.ms - performance.now() : 0 ) );
    if ( changed ) this.emit( 'apart', { on: a.on, id: a.id } );
    this.emit( 'rails', this.railState );
    // (apartAround: the parts are in their places, or something else was asked for meanwhile)
    if ( this._apFree && ! later ) { const free = on && this._apFree === id && ! this.selected; this._apFree = null; if ( free ) this._apartDrop(); }
    if ( planned ) this._turnSoon(); // (turned while the plan was made)
  }

  // (perf, 2026-12-19: one pick in the whole body with every layer froze the page for up to a minute.) The
  // plan of a large world (more than PLAN_STEPS_FROM parts) is worked out over many short turns of at most
  // PLAN_SLICE_MS (its solids, then SpreadWorld.plannedSteps), between which the page draws and takes touches;
  // when it is ready, the spread is aimed as it would have been at once. The same plan, only not all in one go.
  // (2026-12-22: so are those of the ribcage and the spine, SpreadWorld.many, small as their worlds are: several plans
  // are made there and the calmest is taken, and a broad muscle's held the page for seconds.)
  // (2026-12-23: the plans of several layers as one world, and the solids they need, are made by a worker beside the page
  // (_planBeside); in turns on the page only where that cannot be used.)
  // True while it is on its way (the aim waits for it); false when it can be made at once, or has to be (planNow: a
  // stored view that is drawn and put away again in one task, js/still.js showView).
  _planLater( id, ms, keep ) {
    const W = this._world( this._byKind ? this._spreadKind( id ) : null, id ), front = !! W && W.R.front > 0; // (front: several layers as one world; its plans ask for the solids they need themselves)
    if ( ! W || this.planNow || ( W.parts.size <= PLAN_STEPS_FROM && ! W.many && ! front ) || ( ( front || ! W.missing().length ) && this._planReady( W, id, keep ) ) ) return false;
    const j = this._planJob;
    if ( j && j.id === id && j.W === W ) {
      j.ms = ms; j.keep = keep;
      if ( planOpen( j.q ) && j.key !== W._planKey() ) this._planBeside( j ); // (for another view, or other parts are drawn)
      return true;
    }
    // (begun while the finger was still down: tapAhead)
    const F = this._tap?.id === id && this._tap.W === W && this._tap.key === W._planKey() ? this._tap : null;
    this._tap = null;
    const job = this._planJob = { id, W, ms, keep, g: F?.g || null, key: W._planKey(), q: 0 };
    if ( this._beside( W ) ) this._planBeside( job ); else this._planHere( job );
    return true;
  }
  _planDrop() { if ( this._planJob ) stopPlan( this._planJob.q ); this._planJob = null; }
  // the plan is there, and planFrom's answer where the spread goes on from where the parts stand (else that is asked, too:
  // the page has no solids to work it out with)
  _planReady( W, id, keep ) {
    if ( ! W.ready( id ) ) return false;
    const more = this._beside( W ) && this._moreFor( W, id, keep );
    return ! more || W.moreKept( id, more );
  }
  _planMade( job ) {
    this._planJob = null;
    if ( this.selected === job.id || this._ap.id === job.id ) this._apartAim( job.id, job.ms, job.keep, true );
  }

  // whether the plans of W are asked of the worker (js/spread_plans.js); its shapes go there first
  _beside( W ) { return W.R.front > 0 && plansBeside(); }
  _sendShapes( W ) { return sendShapes( W, ( id ) => this._shapeOf( id ) ); }
  // the parts not drawn, and the number of that state
  _drawnNow( W ) { return { hidden: [ ...W.parts.keys() ].filter( ( k ) => ! W.shown( k ) ), shown: W.shownKey() }; }
  // The job's plan, asked of the worker; once more when the view or what is drawn has changed until it comes.
  _planBeside( job ) {
    if ( this._planJob !== job ) return;
    const { id, W } = job;
    if ( this._beside( W ) && this._sendShapes( W ) ) { nextTurn( () => this._planBeside( job ) ); return; }
    if ( ! this._beside( W ) ) { this._planHere( job ); return; }
    const key = job.key = W._planKey(), more = this._moreFor( W, id, job.keep );
    job.q = askPlan( W, { id, eye: W.eye, eyeKey: W._eyeKey, key, ...this._drawnNow( W ), cover: null, more }, ( r ) => {
      if ( this._planJob !== job ) return;
      if ( ! r || ! r.plan ) this._planHere( job );
      else if ( W.take( id, key, r.plan, more, r.more ) && this._planReady( W, id, job.keep ) ) this._planMade( job );
      else this._planBeside( job );
    } );
  }
  // The same on the page, in turns.
  _planHere( job ) {
    const { id, W } = job, front = W.R.front > 0;
    const step = () => {
      if ( this._planJob !== job ) return;
      const t = performance.now();
      try {
        let miss = job.g || front ? [] : W.missing();
        while ( performance.now() - t < ( W.parts.size > PLAN_STEPS_FROM ? PLAN_SLICE_MS : PLAN_SLICE_FEW ) ) {
          if ( miss.length ) { W.solid( miss.pop() ); continue; }
          // (aimed again meanwhile, for another view, or other parts are drawn: the plan is made for that)
          if ( ! job.g || job.key !== W._planKey() ) { job.g = W.plannedSteps( id ); job.key = W._planKey(); }
          if ( job.g.next().done ) { this._planMade( job ); return; }
        }
      } catch ( e ) { this._planJob = null; console.error( e ); return; }
      setTimeout( step, 0 );
    };
    setTimeout( step, 0 );
  }

  // A finger has landed on the model (js/main.js). The spread that a tap would bring is worked out while the finger is
  // still down, so that it is ready, or nearly, when it lifts: a tap never turns the view, so the plan is the one the pick
  // will ask for, and _planLater goes on where this stopped. Begun once the finger has rested a moment, since it may be the
  // start of a turn; dropped when it moves away, when a second one joins or when it stays too long for a tap (tapOff).
  // Only in the views whose layers are one world: the plans of the others take steps too long for it.
  tapAhead( x, y ) {
    this.tapOff();
    // (a finger on the model counts as movement already, so it is asked whether the picture itself moves)
    const calm = () => ! this._planJob && ! this._glide && ! this.tween && ! this._offT && ! this._ap.anim && ! this._motionParts?.size;
    if ( ! this.spreadOnSelect || this.testing || this.suspended || ! this.treesReady || this.stressCount !== 1 || ! calm() ) return;
    const F = this._tap = { id: null, W: null, eye: null, g: null, q: 0, key: '', raf: 0, held: false };
    const begin = () => {
      const id = calm() && this.pick( x, y );
      if ( ! id || id === this.selected || ! this._canCentre( id ) ) return;
      const W = this._world( this._byKind ? this._spreadKind( id ) : null, id );
      if ( ! W || ! ( W.R.front > 0 ) ) return;
      F.id = id; F.W = W; F.eye = W.eye;
      W.look( this._eyeDir() );
      if ( this._planReady( W, id, true ) ) return;
      F.key = W._planKey();
      if ( this._beside( W ) ) { this._tapBeside( F ); return; }
      F.g = W.plannedSteps( id );
      const end = performance.now() + TAP_MOST, step = () => {
        if ( this._tap !== F || F.held || ! F.g ) return;
        const t = performance.now();
        if ( t > end ) { this.tapOff(); return; }
        try { do if ( F.g.next().done ) { F.g = null; return; } while ( performance.now() - t < TAP_SLICE_MS ); }
        catch ( e ) { this.tapOff(); console.error( e ); return; }
        nextTurn( step );
      };
      step();
    };
    // (two frames of the screen, 16 to 33 ms: not by a timer, which a browser may hold back while a finger lands)
    F.raf = requestAnimationFrame( () => { F.raf = requestAnimationFrame( begin ); } );
  }
  // the finger lifted, moved or was joined by another. picked: the part its tap has picked; what is worked out of its plan
  // so far waits for it, the frame with the highlight goes first
  tapOff( picked = null ) {
    const F = this._tap;
    if ( ! F ) return;
    cancelAnimationFrame( F.raf );
    if ( picked && picked === F.id ) { F.eye = null; F.held = true; return; }
    this._tap = null;
    stopPlan( F.q );
    if ( F.W && F.eye ) F.W.look( F.eye ); // (what is spread now goes by the view it was made for)
  }
  // asked of the worker: the tap finds the plan kept, or asks for the same one, which goes on
  _tapBeside( F ) {
    if ( this._tap !== F || F.held || ! this._beside( F.W ) ) return;
    if ( this._sendShapes( F.W ) ) { nextTurn( () => this._tapBeside( F ) ); return; }
    if ( ! this._beside( F.W ) ) return;
    const more = this._moreFor( F.W, F.id, true );
    F.q = askPlan( F.W, { id: F.id, eye: F.W.eye, eyeKey: F.W._eyeKey, key: F.key, ...this._drawnNow( F.W ), cover: null, more }, ( r ) => { if ( r?.plan ) F.W.take( F.id, F.key, r.plan, more, r.more ); } );
  }

  // the direction from the model to the eye (model space), at the end of a flight that runs
  _eyeDir( d = this._direction() ) {
    const s = Math.sin( d.phi );
    const v = new THREE.Vector3( s * Math.sin( d.theta ), Math.cos( d.phi ), s * Math.cos( d.theta ) );
    return v.applyQuaternion( this.frameQ.clone().invert() ).transformDirection( this.root.matrixWorld.clone().invert() ).toArray();
  }
  // The same at the end of whatever turns the view now: a flight, the glide after a flick, the damping's rest. It is known
  // as soon as the fingers let go: both are fixed falls, and neither the frame rate nor _land() changes how far they go.
  // (Within a degree when the frames come slower than now, further off only where the turn goes over a pole: what is
  // worked out for this end looks once more where the view really stands.)
  _endDir() { return this._eyeDir( this._endAngles() ); }
  _endAngles() {
    const s = this._direction(), c = this.controls;
    if ( this.tween ) return s;
    const dt = this._gapMs, share = 1 - Math.pow( 0.86, dt / 16.7 ); // (frames as they come now)
    let left = c._sphericalDelta.theta, down = c._sphericalDelta.phi, sign = this.flipped ? - 1 : 1;
    // a frame's share k of what is left; past a pole as makeSafe() takes it
    const step = ( k ) => {
      s.theta += left * k; s.phi += down * k; left *= 1 - k; down *= 1 - k;
      if ( s.phi < 0 || s.phi > PI ) { s.phi = s.phi < 0 ? - s.phi : 2 * PI - s.phi; s.theta += PI; left *= - 1; down *= - 1; sign *= - 1; }
    };
    if ( this._glide ) {
      const g = { ...this._glide }, k = Math.exp( - dt / GLIDE.tau ), kz = Math.exp( - dt / GLIDE.tauZoom ), m = GLIDE.tau * ( 1 - k );
      do {
        left -= sign * g.l * m; down -= sign * g.u * m;
        g.l *= k; g.u *= k; g.px *= k; g.py *= k; g.z *= kz;
        step( share );
      } while ( this._glideSpeed( g ) >= GLIDE.stop );
    }
    for ( let i = 0; i < 660 / dt; i ++ ) step( share );
    step( 1 );
    return s;
  }

  // The camera was turned to the selected part right after it was selected (a pick from the
  // list): the others go aside for that view, unless she has moved something by hand since.
  // turned: she turned the model herself; the others go aside again only when they cover more than
  // a little (seeAgain) of the selected part from there (at once: the page goes by _turnSoon).
  _apartLook( turned = false ) {
    const a = this._ap;
    if ( ! this._apartFollows() || ( turned && ( a.anim || this.tween ) ) ) return;
    const W = this._world( null, a.id ), dir = this._endDir();
    if ( W.eyeOf( dir, a.eye ) === a.eye || ( turned && W.covered( ...this._coverArgs( dir ) ) <= this._coverMost() ) ) return;
    this._apartAgain( a.anim ? a.anim.ms : this._apartMs( APART_MS ) );
  }
  // The spread is made again for another view: only around the part selected now (one just picked waits for its outline
  // frame), or with none selected (apartAround), and while no part was moved by hand since it was picked. (One layer: nor
  // around a part whose spread is kept from before a slide by hand, as that is laid out once.)
  _apartFollows() {
    const a = this._ap;
    return !! ( a.on && a.id && ! a.hand && ( ! a.base || this._layered || ! a.base.applied.has( a.id ) ) && a.plan?.aside && ( ! this.selected || a.id === this.selected ) );
  }
  // ... and is aimed so: what was moved by hand before that part was picked stays where it was put. The others stand as the
  // new plan has them (several layers, SpreadWorld._frontFrom), or it is laid on them as they stood before the pick
  // (one layer: anew, see _apartNext).
  _apartAgain( ms ) {
    const a = this._ap;
    if ( a.base && this._layered ) a.applied.delete( a.id );
    a.anew = !! a.base && ! this._layered;
    this._apartAim( a.id, ms, !! a.base );
  }
  // what SpreadWorld.covered asks, for the parts as they stand spread; and how much of the selected part they may cover
  _coverArgs( dir ) {
    const a = this._ap;
    // (several layers: what is drawn see-through hides nothing, and nothing goes aside for it)
    return [ a.id, dir, new Map( [ ...a.to ].map( ( [ k, v ] ) => [ k, v.toArray() ] ) ), ( k ) => { const p = this.parts.get( k ), m = p.mesh; return ! m || ! m.visible || ( p.away && this._layered ); } ];
  }
  _coverMost() { return this._world().R.seeAgain + ( this._ap.plan.over || 0 ); }

  // She turned the model, or asked for a view: where others cover the selected part from there, they go aside again,
  // SPREAD_PAUSE after the turn's end. (Until 2026-12-23 the page waited for the rest, looked, planned and then moved
  // them: up to four seconds after a flick with everything on, and once for every stop between two turns.)
  // Where a turn ends is known as soon as the fingers let go (_endDir), so the look and the plan are made while the view
  // still glides, in turns that leave the frames their time (_spareMs). The parts set off once, when the second is over,
  // the plan is there and the view stands still to the eye. Another turn begins the second again; while a finger is on the
  // model nothing is worked out and nothing sets off. Whatever aims the spread itself (another pick, "Put back", a Play)
  // ends this (_apartAim). Called at the end of every turn, and at rest for what else changed the view.
  // _turn: { id, W, dir, eye: the view it is made for, seen: the parts drawn (_shownSeq), q: the question the worker has, or,
  // on the page, g: its steps, busy: a turn of them is on its way, still: they wait until the view stands still to the eye;
  // go: they are done and the parts are to set off, timer }
  _turnSoon() {
    const a = this._ap;
    if ( this.testing || this.suspended || ! this.level || ! this._apartFollows() ) { this._turnOff(); return; }
    const W = this._world( null, a.id ), dir = this._endDir(), l = a.looked, t = this._turn, seen = this._shownSeq || 0;
    if ( W.eyeOf( dir, a.eye ) === a.eye || ( l && l.seen === seen && W.eyeOf( dir, l.eye ) === l.eye ) ) { this._turnOff(); return; }
    if ( t && t.id === a.id && t.seen === seen && W.eyeOf( dir, t.eye ) === t.eye ) { if ( t.go ) this._turnDue( t ); else this._turnNext( t ); return; }
    this._turnOff();
    this._turn = { id: a.id, W, dir, eye: W.eyeOf( dir, null ), seen, g: null, q: 0, busy: false, still: false, go: false, timer: 0 };
    this._turnNext( this._turn );
  }
  _turnOff() { if ( this._turn ) { clearTimeout( this._turn.timer ); stopPlan( this._turn.q ); this._turn = null; } }
  // still wanted: the same part is spread around, and the page shows the model
  _turnHolds( t ) {
    if ( this._turn !== t ) return false;
    if ( ! this.testing && ! this.suspended && this.level && this._ap.id === t.id && t.seen === ( this._shownSeq || 0 ) && this._apartFollows() ) return true;
    this._turnOff();
    return false;
  }
  // its work as steps; true: the parts have to go aside for that view, and the plan is there
  *_turnSteps( t, W, dir ) {
    if ( ( yield* W.coveredSteps( ...this._coverArgs( dir ) ) ) <= this._coverMost() ) return false;
    // (one layer: a step of its planner can take as long as three frames, so it waits for the end of the glide)
    if ( ! ( W.R.front > 0 ) ) { t.still = true; yield; for ( const k of W.missing() ) { W.solid( k ); yield; } }
    W.look( dir ); t.eye = W.eye;
    yield* W.plannedSteps( t.id );
    return true;
  }
  // the same asked of the worker, in one question
  _turnBeside( t ) {
    if ( planOpen( t.q ) ) return;
    const { W, dir } = t;
    if ( this._sendShapes( W ) ) { nextTurn( () => { if ( this._turnHolds( t ) ) this._turnNext( t ); } ); return; }
    if ( ! this._beside( W ) ) { this._turnNext( t ); return; }
    const eye = W.eyeOf( dir ), eyeKey = W._keyOf( eye ), key = W._planKey( eyeKey ), [ , , pos, skip ] = this._coverArgs( dir );
    const more = this._ap.base && { ...this._moreAsk( W, t.id, this._ap ), again: false }; // (as _apartAgain will have it asked)
    t.q = askPlan( W, { id: t.id, eye, eyeKey, key, ...this._drawnNow( W ), cover: { dir, pos, skip: [ ...W.parts.keys() ].filter( skip ), most: this._coverMost() }, more }, ( r ) => {
      if ( ! this._turnHolds( t ) ) return;
      if ( r && ! r.plan && r.cover !== null ) { this._ap.looked = { eye: t.eye, seen: t.seen }; this._turnOff(); return; }
      if ( ! r || ! r.plan ) { t.g = this._turnSteps( t, W, dir ); this._turnNext( t ); return; }
      W.look( dir );
      if ( ! W.take( t.id, key, r.plan, more, r.more ) ) { this._turnNext( t ); return; }
      t.eye = W.eye; t.go = true;
      this._turnDue( t );
    } );
  }
  // the next turn of its work: right after the next drawn frame, while frames are drawn; else now
  _turnNext( t ) {
    if ( ! t.g && this._beside( t.W ) ) { this._turnBeside( t ); return; }
    if ( t.busy ) return;
    t.busy = true;
    t.g ||= this._turnSteps( t, t.W, t.dir );
    const work = () => { t.busy = false; this._turnWork( t ); };
    if ( t.still && this._gliding ) setTimeout( work, 30 );
    else if ( this._raf ) ( this._drawnQ ||= [] ).push( work ); else setTimeout( work, 0 );
  }
  get _fingerOn() { return !! this._held && ! this._held.end; }
  _turnWork( t ) {
    if ( ! this._turnHolds( t ) || t.go || this._fingerOn ) return;
    const t0 = performance.now(), ms = this._raf ? this._spareMs() : PLAN_SLICE_MS;
    if ( ! ms ) { this._turnNext( t ); return; } // (the frame just drawn left no room for it)
    try {
      do {
        if ( t.still && this._gliding ) break;
        const r = t.g.next();
        if ( ! r.done ) continue;
        if ( r.value ) { t.go = true; this._turnDue( t ); }
        else { this._ap.looked = { eye: t.eye, seen: t.seen }; this._turnOff(); }
        return;
      } while ( performance.now() - t0 < ms );
    } catch ( e ) { this._turnOff(); console.error( e ); return; }
    this._turnNext( t );
  }
  // the parts set off, once it is time
  _turnDue( t ) {
    clearTimeout( t.timer );
    if ( ! this._turnHolds( t ) || this._fingerOn ) return;
    const left = this._turnedAt + SPREAD_PAUSE - performance.now();
    if ( left > 5 || this._gliding ) { t.timer = setTimeout( () => this._turnDue( t ), left > 5 ? left : 30 ); return; }
    // (the view stands elsewhere than foretold: once more, for where it stands)
    if ( this._world().eyeOf( this._eyeDir(), t.eye ) !== t.eye ) { this._turnSoon(); return; }
    this._apartAgain( this._apartMs( APART_MS ) );
  }

  // one step of the animation (in the frame loop); false when it has ended
  _stepApart( now ) {
    const a = this._ap, an = a.anim;
    if ( ! an ) return false;
    const k = Math.min( 1, ( now - an.t0 ) / an.ms );
    const e = k >= 1 ? 1 : ease( k );
    this._apartShow( e, an.from, an.u0 );
    // the zoom limit follows (a camera closer than the new limit eases back with the parts)
    if ( an.minTo !== undefined ) this.controls.minDistance = an.minFrom + ( an.minTo - an.minFrom ) * e;
    if ( k >= 1 ) {
      a.anim = null;
      if ( a.on && ! a.settled ) { a.settled = true; this.emit( 'rails', this.railState ); }
      // the end of a spread or of a slide: the camera keeps the part and its arrows in view
      if ( a.on && a.id ) this._kivSoon( 0 );
      return false;
    }
    return true;
  }

  // the largest target offset of a part shown (metres; 0 while not spread)
  _apartReach() {
    if ( ! this._ap.on ) return 0;
    let m = 0;
    for ( const [ id, o ] of this._ap.to ) {
      const p = this.parts.get( id );
      if ( p.mesh && p.mesh.visible ) m = Math.max( m, o.length() * this._spreadK( id ) );
    }
    return m;
  }

  // The offsets on screen at the fraction e (eased) of the way from `from` (the offsets on screen
  // when the animation began; u0 the shading value then) to the targets; at 1 exactly the targets,
  // and the identity for every part without one. The see-through overlay copies the selected
  // part's matrix in the same step. (cur and from are the offsets as drawn, the slider's factor in them: a part's
  // factor changes when it is picked or let go, and it goes there on its way instead of jumping in the first step.)
  _apartShow( e, from, u0 ) {
    const a = this._ap, done = e >= 1;
    const next = new Map();
    for ( const id of new Set( [ ...from.keys(), ...a.to.keys() ] ) ) {
      const p = this.parts.get( id ), t = a.to.get( id );
      if ( ! p ) continue; // (a sheet's share of a bone's way: riders)
      let v = t ? t.clone().multiplyScalar( this._spreadK( id ) ) : null;
      if ( ! done ) v = ( from.get( id ) || new THREE.Vector3() ).clone().lerp( v || _zero, e );
      if ( v ) next.set( id, v );
      if ( ! p.mesh ) continue;
      if ( v ) p.mesh.matrix.makeTranslation( v.x, v.y, v.z ); else p.mesh.matrix.identity();
      p.hullMesh.matrix.copy( p.mesh.matrix );
      p.mesh.matrixWorldNeedsUpdate = p.hullMesh.matrixWorldNeedsUpdate = true;
    }
    a.cur = next;
    this.riders.show( from, e, done, next );
    const u1 = a.on ? 1 : 0;
    a.u = done ? u1 : u0 + ( u1 - u0 ) * e;
    shared.uApart.value = a.u;
    this._marksFollow();
    // picking right after (before the next frame) finds the parts where they are drawn
    this.root.updateMatrixWorld();
  }

  // The target offsets around the part id (model space, metres): only of the parts that move.
  // Worked out by the region's solid model (js/spread.js, SpreadWorld.plan): the parts that touch
  // id step back by the gap, what stands in id's way out moves out of it, and what those would
  // run into goes with them. The plan is kept (_ap.plan: units, rails, way out), with each
  // moved part's kind in _ap.paths ('near', 'out', 'way', 'pushed') and the times in computeMs
  // (the plan) and solidMs (solids that were not made yet, see _solidsSoon).
  _apartTargets( id ) {
    const a = this._ap, W = this._world( this._byKind ? this._spreadKind( id ) : null, id );
    const t0 = performance.now();
    if ( ! ( W.R.front > 0 ) ) for ( const k of W.missing() ) W.solid( k ); // (several layers: the plan asks for the solids it needs)
    const t1 = performance.now();
    const plan = W.planned( id ); // (kept: made ahead by _solidsSoon, or here the first time)
    a.solidMs = t1 - t0;
    a.computeMs = performance.now() - t1;
    a.plan = plan;
    a.near = !! plan.near; // (only what hides the selected part went, as far as it has to, see SpreadWorld._aside: drawn where it is)
    a.paths = plan.kind;
    a.rails = plan.rails.map( ( r ) => ( { dir: new THREE.Vector3().fromArray( r.dir ), len: r.len } ) );
    a.rest = new THREE.Vector3();
    a.applied = new Set( [ id ] );
    a.slid = new Map();
    const out = new Map();
    for ( const [ k, v ] of plan.to ) out.set( k, new THREE.Vector3().fromArray( v ) );
    // the anchor (plan.shift): the piece that made room stays instead, and every other part,
    // the selected one too, goes the other way
    if ( plan.shift ) {
      const sh = new THREE.Vector3().fromArray( plan.shift );
      for ( const k of this.parts.keys() ) {
        if ( k !== id && this.riders.on.has( k ) ) continue; // (it goes with its bone)
        const o = ( out.get( k ) || new THREE.Vector3() ).add( sh );
        if ( o.lengthSq() < 1e-18 ) out.delete( k ); else out.set( k, o );
      }
      a.rest.copy( sh );
    }
    this._apartPull( id, plan, out );
    return out;
  }

  // The pull (plan.pull): a part in its socket (a tooth) stands out on its first rail at once,
  // as far as takes it out of its base: the same place a slide by hand to there would give, so
  // the arrow at its end sends it back in. Not her own move: nothing is noted as moved by hand.
  _apartPull( id, plan, out ) {
    const a = this._ap;
    a.back = null; a.backId = null;
    if ( ! ( plan.pull > 0 ) || ! a.rails.length || ! plan.rails.length || a.rails[ 0 ].dir.distanceTo( _v1.fromArray( plan.rails[ 0 ].dir ) ) > 1e-6 ) return;
    const s = a.rails.map( ( r, k ) => ( k === 0 ? Math.min( plan.pull, r.len ) : 0 ) );
    if ( ! ( s[ 0 ] > 0 ) ) return;
    out.set( id, a.rest.clone().addScaledVector( a.rails[ 0 ].dir, s[ 0 ] ) );
    a.back = s; a.backId = id;
    a.slid.set( id, { s: s.slice(), dirs: a.rails.map( ( x ) => x.dir.clone() ) } );
  }

  // The same while spread already: the plan around id is added to the offsets the parts have
  // now (once for each part selected until "Put back"), id stays where it stands (also out on
  // its rail), and what comes to collide is moved on. _ap.more: { left, rounds, fell, ms }.
  _apartMore( id ) {
    const a = this._ap, W = this._world( null, id );
    if ( ! ( W.R.front > 0 ) ) for ( const k of W.missing() ) W.solid( k );
    const again = a.applied.has( id ), ask = this._moreAsk( W, id, a ), r = W.more( id, ask ); // (her hand moves stay put)
    // A part that was slid out before is still on its rails (SpreadWorld.more), where the place it slid from is free.
    let was = a.slid.get( id );
    if ( was && ! r.back ) { was = null; a.slid.delete( id ); }
    if ( W.R.front > 0 && r.fell ) a.applied.clear(); // (laid out anew, without what was laid out before)
    a.applied.add( id );
    a.computeMs = r.ms;
    a.plan = Object.assign( {}, r.base, { rails: r.rails, left: r.left, from: true, fell: r.fell, more: r.rounds } );
    a.paths = r.base.kind;
    a.rails = r.rails.map( ( x ) => ( { dir: new THREE.Vector3().fromArray( x.dir ), len: x.len, home: !! x.home } ) );
    a.rest = new THREE.Vector3().fromArray( r.rest );
    const out = new Map();
    for ( const [ k, v ] of r.to ) out.set( k, new THREE.Vector3().fromArray( v ) );
    for ( const [ k, v ] of a.to ) if ( ! W.parts.has( k ) && a.handAt.has( k ) ) out.set( k, v.clone() ); // (a sheet of cartilage she slid out)
    a.back = null; a.backId = null;
    // (a part in its socket comes out here too, the first time, unless she has put it somewhere)
    if ( ! was && ! again && ! a.handAt.has( id ) ) this._apartPull( id, r.base, out );
    if ( was ) {
      // back on its rails, each share as it was (no further than the rail is long now)
      const s = a.rails.map( ( x ) => { const j = was.dirs.findIndex( ( d ) => d.distanceTo( x.dir ) < 1e-6 ); return j >= 0 ? Math.min( was.s[ j ], x.len ) : 0; } );
      const at = a.rest.clone();
      s.forEach( ( x, k ) => at.addScaledVector( a.rails[ k ].dir, x ) );
      const i = s.findIndex( ( x ) => x > 0 );
      if ( i >= 0 && a.rails[ i ].home && s[ i ] >= a.rails[ i ].len - 1e-9 && s.every( ( x, k ) => k === i || x === 0 ) ) at.set( 0, 0, 0 );
      for ( const k of [ id, ...ask.own ] ) if ( at.lengthSq() < 1e-18 ) out.delete( k ); else out.set( k, at.clone() );
      if ( i >= 0 ) { a.back = s; a.backId = id; a.slid.set( id, { s: s.slice(), dirs: a.rails.map( ( x ) => x.dir.clone() ) } ); } else a.slid.delete( id );
    }
    return out;
  }

  // what SpreadWorld.more is asked for the part id, with the parts as the state s (_ap, or a base of it) has them: a part
  // that was slid out before (slid: its shares along its rails then) may count from the place it slid from
  _moreAsk( W, id, s ) {
    const pos = new Map(), was = s.slid.get( id );
    for ( const [ k, v ] of s.to ) if ( W.parts.has( k ) ) pos.set( k, v.toArray() );
    const p = was && ( s.to.get( id ) || new THREE.Vector3() ).clone();
    if ( was ) was.s.forEach( ( x, k ) => p.addScaledVector( was.dirs[ k ], - x ) );
    // (kin: id only went along with the part it belongs to; that and what else went along may open up around it now)
    const g = W.R.front > 0 ? W.groupOf.get( id ) : null, kin = g && g.base !== id && s.handAt.has( id ) && s.handAt.get( id ) === s.handAt.get( g.base ) ? [ g.base, ...this._withIt( W, g.base, s ) ].filter( ( k ) => k !== id ) : [];
    return { pos, back: p ? p.toArray() : null, again: s.applied.has( id ), hold: [ ...s.handAt.keys() ].filter( ( k ) => ! kin.includes( k ) ), own: this._withIt( W, id, s ), kin };
  }
  // What goes along when the part id is slid by hand: the members of the group it is the base of that stand with it, the
  // teeth of a lower jaw or of a maxilla, the ear bones in a temporal bone. (A stored view from before, spreadThen: there
  // they went off it with the others.)
  _withIt( W, id, s ) {
    const g = W.R.front > 0 ? W.groupOf.get( id ) : null, o = s.to.get( id ), zero = new THREE.Vector3();
    return g && g.base === id ? g.members.filter( ( k ) => this.parts.has( k ) && ( s.to.get( k ) || zero ).distanceTo( o || zero ) < 1e-7 ) : [];
  }
  // the same as _apartNext will ask it (null: the spread around id is laid out from home)
  _moreFor( W, id, keep ) {
    const a = this._ap, s = ! keep || ! a.on ? null : ! a.hand && a.baseId !== id ? a.base : a;
    return s && this._moreAsk( W, id, s );
  }

  // A selection's own spread is temporary, her own moves are kept (owner, 2026-12-07): the state
  // before a selection's spread is kept as its base. When the next part is selected and she slid
  // nothing since (no rail slide, no plane drag), that spread is undone first (everything back to
  // the base; with no base, home: the new part's plan is then laid out from home); when she did,
  // what stands now becomes the next base. The same part selected again (after the card's X)
  // changes nothing. The id's targets.
  _apartNext( id ) {
    const a = this._ap, anew = a.anew;
    a.anew = false;
    if ( ! a.hand && a.baseId === id && ! anew ) return this._apartMore( id );
    if ( ! a.hand ) {
      if ( ! a.base ) { const to = this._apartTargets( id ); this._apartFresh( id ); return to; }
      this._apartRestore( a.base );
    } else { const prev = a.base; a.base = this._apartSnap(); a.base.prev = prev; } // (prev: see _forgetHand)
    a.baseId = id; a.hand = false; a.selSeq = ++ a.seq;
    return this._apartMore( id );
  }

  // a spread laid out from home around id (null: off): no base, no moves of hers
  _apartFresh( id ) {
    const a = this._ap;
    a.base = null; a.baseId = id; a.anew = a.hand = false; a.selSeq = ++ a.seq; a.handAt = new Map(); a.slideBase = new Map();
  }

  // the state of the parts (offsets and what goes with them), and back to it
  _apartSnap() {
    const a = this._ap, to = new Map();
    for ( const [ k, v ] of a.to ) to.set( k, v.clone() );
    return { to, applied: new Set( a.applied ), slid: new Map( a.slid ), handAt: new Map( a.handAt ), slideBase: new Map( a.slideBase ) };
  }

  _apartRestore( s ) {
    const a = this._ap;
    a.to = new Map(); for ( const [ k, v ] of s.to ) a.to.set( k, v.clone() );
    a.applied = new Set( s.applied ); a.slid = new Map( s.slid ); a.handAt = new Map( s.handAt ); a.slideBase = new Map( s.slideBase );
  }

  // The region's own description for the spread: { midline, groups, out } (see js/spread.js;
  // null: none, every part is then its own unit and nothing has a set way out). A spread that is
  // on is worked out again at once, also one with no part selected any more.
  setSpreadData( data ) {
    this._spreadData = data && typeof data === 'object' ? data : null;
    this._spreadWorld = null; this._spreadWorlds = null;
    this._prepDone = false;
    this._plansDone = false;
    if ( this._ap.on ) {
      const free = this.selected ? null : this.apart.around;
      this._apartAim( this.canApart() ? this.selected : null, 0 );
      if ( free ) this.apartAround( free );
    }
    if ( this.treesReady ) this._solidsSoon(); // the solids are made again, ahead
  }

  // one right after the other, each in a task of its own. One that takes several (it gives back a promise) has the rest wait for it.
  // (Each asked for only when the one before was done, a frame came in between, and the spread set off that much later than the card.)
  _inTurn( q ) {
    let busy = false;
    const all = () => { for ( let i = q.length; i > 0; i -- ) setTimeout( next, 0 ); }, on = () => { busy = false; all(); };
    const next = () => {
      if ( busy || ! q.length ) return;
      const r = q.shift()();
      if ( r?.then ) { busy = true; r.then( on, on ); }
    };
    all();
  }
  // a search written in steps goes on for SIDE_SLICE_MS at a time, for as long as waits() is true (js/turns.js)
  inSteps( steps, waits ) { return inTurns( steps, waits, SIDE_SLICE_MS ); }
  // The picture stays as it is while something is put together on the model over several turns (a question of the review:
  // parts come back, others go), so that it is never seen half done. Gives the function that ends it.
  holdPicture() {
    const end = () => { if ( this._still !== mine ) return; clearTimeout( mine ); this._still = 0; this.requestRender(); };
    const mine = this._still = setTimeout( end, STILL_MOST );
    return end;
  }
  // fn once the next frame has been drawn, in a task of its own (the frame is on screen before fn's work starts)
  _afterDrawn( fn ) {
    if ( this.testing || this.suspended || ! this.level ) { setTimeout( fn, 0 ); return; }
    ( this._drawnQ ||= [] ).push( fn );
    this.requestRender();
  }

  // the region as solids (made on first use; the solids come from the geometry on screen then,
  // and stay as they are when the level changes)
  // Soft tissue (2026-12-17): a view with a soft layer (the leg's muscles) spreads one kind at a time: the
  // selected part's kind (the bones and teeth together, or that soft layer) is spread as any region is, and the
  // parts of the other kinds are not drawn while it is spread (a bone is inside its muscles: moving them apart
  // would only tear the limb). A region of one kind has one world, as before.
  _spreadKind( id ) {
    const d = this.parts.get( id )?.def;
    // (bones, teeth and cartilage are one kind: the ribcage's cartilages spread with its ribs)
    return SOFT_LAYERS.has( d?.layer ) ? d.layer : 'hard';
  }
  get _spreadKinds() {
    if ( ! this._kinds ) this._kinds = new Set( [ ...this.parts.keys() ].map( ( k ) => this._spreadKind( k ) ) );
    return this._kinds;
  }
  // (Person, 2026-12-22, of the whole body with every layer on: "The spread was never correct", "all regions should
  // spread correctly when everything is all toggled on". One kind at a time, a picked bone moved the bones of its
  // region under a haze of see-through muscles, and a picked muscle sent its region's muscles flying one by one.)
  // _layered: a view of several kinds of parts is one world for the spread (SpreadWorld's rules front and frontOpen).
  // (Person, 2026-12-23, shown "only what is in the way moves" and "everything around the part opens up" on the same
  // six picks: "I think b look better".) Everything of the selected part's own region opens up around it, each part a
  // little way on its own line; what then still stands in front of it goes aside, bone, muscle or nerve, of any
  // region, as far as it has to; the other regions stay where they are, and nothing is drawn see-through for the
  // spread. _byKind: the way of 2026-12-17 (spreadTogether = false).
  // (Person, 2026-12-23, asked whether a view with only one layer on should open up around the picked part as well:
  // "Open up there too". So every view does. spreadThen: a view stored with a note before that, of one kind of parts,
  // is drawn again the way it stood then (js/still.js), so what was written on its picture stays on its part.)
  get _layered() { return this.spreadTogether && ( this._spreadKinds.size > 1 || ! this.spreadThen ); }
  get _byKind() { return ! this.spreadTogether && this._spreadKinds.size > 1; }
  // a part not drawn while the spread is on: another kind than the spread's centre part
  _apartAway( id ) {
    const a = this._ap;
    return this._byKind && a.on && !! a.id && this._spreadKind( id ) !== this._spreadKind( a.id );
  }
  // sel: the part the spread is around (a sheet of cartilage is in the world only then, see SpreadWorld.around)
  _world( kind, sel = null ) {
    const W = this._worldOf( kind );
    return sel ? ( this._spreadWorld = W.around( sel ) ) : W;
  }
  _worldOf( kind ) {
    const many = this._byKind, layered = this._layered;
    const key = ! many ? ( layered ? 'all' : 'then' ) : kind || this._spreadKind( this._apartWait || this.selected || this._ap.id );
    this._spreadWorlds ||= new Map();
    if ( this._spreadWorlds.has( key ) ) return ( this._spreadWorld = this._spreadWorlds.get( key ) );
    const all = [ ...this.parts ].filter( ( [ id, p ] ) => ! p.aux && ( ! many || this._spreadKind( id ) === key ) )
      .map( ( [ id, p ] ) => ( { id, c: p.def.center, min: p.def.bbox.min, max: p.def.bbox.max } ) );
    // (a sheet of cartilage goes with the bone it lies on, js/riders.js: it is planned for only when it is picked)
    const rides = ( p ) => layered && this.riders.on.has( p.id ), parts = all.filter( ( p ) => ! rides( p ) );
    const up = [ 0, 0, 0 ];
    up[ Math.max( 0, [ 'X', 'Y', 'Z' ].indexOf( this.manifest.up ) ) ] = 1;
    // (every region with a description has its parts go aside for the view, unless its rules say aside: 0)
    // (person 2026-12-18: the muscles' spread must be as plain as the bones'. Every muscle touches its neighbours, so
    // "what hangs together goes as one piece" moved the whole limb as one block: soft layers spread part by part)
    const soft = many && SOFT_LAYERS.has( key );
    const rules = ( r ) => ( { aside: 1, ...r, ...( soft ? { seePieces: 0 } : {} ), ...( layered ? { front: 1, frontOpen: SPREAD_OPEN } : {} ) } );
    const data = ( this._spreadData || layered ) && { ...this._spreadData, rules: rules( this._spreadData?.rules ) };
    // (several layers as one world: which of its parts are soft)
    if ( layered ) {
      data.soft = [ ...this.parts ].filter( ( [ , p ] ) => ! p.aux && SOFT_LAYERS.has( p.def.layer ) ).map( ( [ id ] ) => id );
      data.riders = all.filter( rides ).map( ( p ) => ( { ...p, on: this.riders.on.get( p.id )[ 0 ] } ) );
    }
    // (a view of several regions: each one's parts with its own rules; its side plane only where the mirror image
    // is drawn, which most of these views have not)
    if ( data && data.homes ) {
      const partsOf = new Map( ( this.manifest.members || [] ).map( ( m ) => [ m.id, m.parts ] ) );
      data.homes = data.homes.map( ( h ) => ( { ...h, parts: h.members.flatMap( ( m ) => partsOf.get( m ) || [] ), rules: rules( h.rules ), side: this.ghostModel ? h.side : null } ) );
    }
    const W = new SpreadWorld( parts, data, ( id ) => this._solidOf( id ), up ), riders = this.riders;
    W.spec = { parts, data: data && { ...data, solids: null }, up }; // (what the worker makes the same world of)
    if ( layered ) {
      const drawn = ( id ) => { const p = this.parts.get( id ); return !! p && !! p.mesh && p.mesh.visible && ! p.away; };
      // (a bone that is not drawn while a sheet of cartilage on it is: it has to go aside for that)
      W.shown = function ( id ) { return drawn( id ) || riders.of( id ).some( ( k ) => k !== this.sel && drawn( k ) ); };
      W.shownKey = () => this._shownSeq || 0;
    }
    this._spreadWorlds.set( key, W );
    return ( this._spreadWorld = W );
  }

  _solidOf( id ) {
    const s = this._shapeOf( id );
    return s && ( solidOfShape( s ) || solidOfShape( this._shapeOf( id, true ) ) );
  }
  // the part's shape for its solid: the region's stored one ( { runs, lo, n, min, max, h } ), else the mesh on screen
  // ( { pos, index } ); null: none yet
  _shapeOf( id, mesh = false ) {
    const p = this.parts.get( id );
    if ( ! p || ! p.mesh || p.missing ) return null;
    const kept = this._spreadData && this._spreadData.solids, rec = ! mesh && kept && kept.parts && kept.parts[ id ];
    if ( rec ) return { ...rec, h: kept.h };
    const g = p.mesh.geometry, pos = g.getAttribute( 'position' );
    if ( ! pos || pos.count < 3 ) return null;
    let arr = restOf( g );
    if ( pos.isInterleavedBufferAttribute || pos.normalized || pos.itemSize !== 3 ) {
      arr = new Float32Array( pos.count * 3 );
      for ( let i = 0; i < pos.count; i ++ ) { arr[ 3 * i ] = pos.getX( i ); arr[ 3 * i + 1 ] = pos.getY( i ); arr[ 3 * i + 2 ] = pos.getZ( i ); }
    }
    return { pos: arr, index: g.index ? g.index.array : null };
  }

  // The solids, and then each part's list of touching parts, made ahead in small slices while
  // nothing moves (after the bounds trees), so that the first "Spread apart" finds them ready;
  // what is still missing then is made at once.
  // While a "Spread apart" waits for them (setApartSoon), the slices are longer and do not wait
  // for the movement to stop; the spread starts when they are done.
  _solidsSoon() {
    if ( this._solidsBusy ) return;
    this._solidsBusy = true;
    const step = () => {
      const rush = !! this._apartWait, ms = rush ? 12 : 6;
      if ( ! this.level || this.suspended ) { this._solidsBusy = false; this._apartGo(); return; }
      if ( this.moving && ! rush ) { setTimeout( step, 300 ); return; }
      // (2026-12-18, perf) a view of several kinds (bones + muscles): the solids and lists of the kinds nobody has
      // picked yet are made too, at rest, so the first pick of a muscle does not make all of them at once
      const side = ! rush && this._prepKind ? this._quietWorld( this._prepKind ) : null;
      const W = side || this._world(), s = performance.now(), todo = W.missing();
      // (several layers as one world: the worker makes them, and gets the shapes; a few milliseconds of copying)
      if ( this._beside( W ) ) {
        if ( this._sendShapes( W ) ) { setTimeout( step, 0 ); return; }
        // (a part picked before the bounds trees were there, by the address say: its spread has waited for this)
        if ( this._beside( W ) ) { this._prepDone = this._plansDone = true; this._solidsBusy = false; this._apartGo(); return; }
      }
      let i = 0;
      while ( i < todo.length && performance.now() - s < ms ) W.solid( todo[ i ++ ] );
      // a part with no shape at this level stays missing: stop when a slice made nothing new
      if ( i < todo.length && W.missing().length < todo.length ) { setTimeout( step, 0 ); return; }
      // then the lists of touching parts, one part at a time (as many as fit while rushed)
      const lists = W.unlisted();
      let j = 0;
      while ( j < lists.length && performance.now() - s < ms && ( rush || j < 1 ) ) W.near( lists[ j ++ ] );
      if ( lists.length > j ) { setTimeout( step, 0 ); return; }
      if ( side ) { side._prepTried = true; this._prepKind = this._nextPrepKind(); setTimeout( step, this._prepKind ? 30 : 0 ); if ( ! this._prepKind ) this._solidsBusy = false; return; }
      // then the plans, one part a slice: the one a "Spread apart" waits for first; the others
      // while nothing moves, so that a selection finds its spread ready
      this._prepDone = true;
      if ( ! ( W.R.front > 0 ) ) this._planOnce( W );
      // (2026-12-18, perf pass 2: no plans are made ahead any more, of any layer. Each one is a single task of 0.1 to
      // 1 s, and the whole body's 190 bones kept the page stuttering for some 40 s after it opened; and a plan made
      // ahead is for the view of that moment: the first turn of the model makes it stale. A plan is made when its
      // part is picked, in a task after the frame that shows the pick.)
      const wait = this._apartWait, plans = [];
      if ( wait && plans.includes( wait ) ) { W.planned( wait ); setTimeout( step, 0 ); return; }
      if ( wait ) setTimeout( () => this._apartGo(), 0 );
      if ( plans.length ) {
        if ( this.moving || wait ) { setTimeout( step, wait ? 60 : 300 ); return; }
        W.planned( plans[ 0 ] );
        setTimeout( step, 0 );
        return;
      }
      this._plansDone = true;
      // (the other kinds' solids and lists, no plans: a plan of a soft part is made when it is picked)
      this._prepKind = this._nextPrepKind();
      if ( this._prepKind ) { setTimeout( step, 30 ); return; }
      this._solidsBusy = false;
    };
    setTimeout( step, this._apartWait ? 0 : 30 );
  }

  // a kind's world without making it the one in use (this._spreadWorld stays)
  _quietWorld( kind ) {
    const keep = this._spreadWorld, W = this._world( kind );
    if ( keep ) this._spreadWorld = keep;
    return W;
  }
  // the next kind whose solids or lists are still to be made (null: none, or a view of one kind)
  _nextPrepKind() {
    if ( ! this._byKind || ! this.level ) return null;
    for ( const k of this._spreadKinds ) {
      const W = this._spreadWorlds?.get( k );
      if ( ! W ) return k;
      const miss = W.missing();
      if ( miss.length && ! W._prepTried ) return k;
      if ( W.unlisted().length ) return k;
    }
    return null;
  }

  // "Spread apart" from the card: at once when the preparation above is done; pressed before
  // that (the first seconds), the rest of it is made first in slices of about a frame, and the
  // spread starts then if the same part is still selected (the page does not freeze for the
  // whole preparation in one task). True when the spread started or will start.
  setApartSoon() {
    if ( this._prepDone || ! this.treesReady || this._ap.on ) return this.setApart( true );
    if ( ! this.canApart() ) return false;
    // (several layers as one world: the plan asks for the solids it needs, in turns, see _planLater; the solids of
    // the whole body would be many seconds)
    if ( this._layered ) { this._apartWait = null; return this.setApart( true ); }
    this._apartWait = this.selected;
    this._solidsSoon();
    return true;
  }

  // a "Spread apart" waits for the preparation (the card's button reads "Put back" meanwhile);
  // cancelApartSoon: pressed again before it started
  get apartPending() { return !! this._apartWait; }

  cancelApartSoon() { this._apartWait = null; }

  _apartGo() {
    const id = this._apartWait;
    this._apartWait = null;
    if ( id && this.selected === id && ! this._ap.on && this.setApart( true ) ) return;
    if ( id ) this.emit( 'apart', { on: this._ap.on, id: this._ap.id } ); // (the button reads its state again)
  }

  // One plan thrown away, around the smallest part (a few milliseconds): the planner's code has
  // run once and its grid is made before the first real plan is asked for.
  _planOnce( W ) {
    if ( W.warmed ) return;
    W.warmed = true;
    let best = null, m = Infinity;
    for ( const id of W.parts.keys() ) { const S = W.solid( id ); if ( S && S.m < m ) { m = S.m; best = id; } }
    if ( best ) W.plan( best );
  }

  // ---- rails: the selected part slides along its way out --------------
  // rails: [ { dir: a unit (model space), len: metres } ], none while not spread, while the
  // spread's own animation runs, and for a part that is boxed in. railState: { on: rails are
  // offered, n: how many, i: the rail the part is out on (-1: at home), t: how far (metres) }.
  get rails() { const a = this._ap; return a.on && a.settled ? a.rails : []; }

  // s: how far along each rail (with two rails the part may stand anywhere in their plane).
  get railState() { const a = this._ap; return { on: this.rails.length > 0, n: this.rails.length, i: a.rail.i, t: a.rail.t, s: this.rails.map( ( r, k ) => ( a.rail.s && a.rail.s[ k ] ) || 0 ) }; }

  // Slide the selected part to t metres along rail i (clamped to the rail; under half a
  // millimetre is home, exactly). ms: animated, else at once. False when there is no such rail
  // or the part is out on another one (it goes home first).
  railTo( i, t, ms = 0 ) {
    const a = this._ap, r = this.rails[ i ], s = this.railState.s;
    // (out on another rail alone: false; out in the plane of both: this rail's share changes)
    if ( ! r || ( a.rail.i >= 0 && a.rail.i !== i && ! ( s[ i ] > 0 ) ) ) return false;
    s[ i ] = t;
    return this.railMove( s, i, ms );
  }

  // Slide the selected part in the plane of its rails: s[ k ] metres along rail k, each clamped
  // to its own rail (under half a millimetre is none). With more than one share the part is
  // asked against the other parts as they stand: when it would be in one, the share of the
  // other rail (not `lead`, the rail whose arrow is held) gives way, as far as needed. ms:
  // animated, else at once. False when there are no rails.
  railMove( s, lead = 0, ms = 0 ) {
    const a = this._ap, R = this.rails;
    if ( ! R.length || ! a.id ) return false;
    const c = R.map( ( r, k ) => { const x = Math.min( r.len, Math.max( 0, + ( s && s[ k ] ) || 0 ) ); return x < 0.0005 ? 0 : x; } );
    const place = () => { const p = a.rest.clone(); c.forEach( ( x, k ) => { if ( x > 0 ) p.addScaledVector( R[ k ].dir, x ); } ); return p; };
    if ( c.filter( ( x ) => x > 0 ).length > 1 ) {
      const W = this._world( null, a.id ), pos = new Map();
      for ( const [ k, v ] of a.to ) if ( k !== a.id ) pos.set( k, v.toArray() );
      if ( ! W.free( a.id, place().toArray(), pos ) ) {
        const k = c.findIndex( ( x, j ) => j !== lead && x > 0 );
        let lo = 0, hi = c[ k ];
        for ( let n = 0; n < 5; n ++ ) { c[ k ] = ( lo + hi ) / 2; if ( W.free( a.id, place().toArray(), pos ) ) lo = c[ k ]; else hi = c[ k ]; }
        c[ k ] = lo < 0.0005 ? 0 : lo;
      }
    }
    // (the part slides from where it stood when it was selected: _ap.rest, its home as a rule)
    const i = c[ lead ] > 0 ? lead : c.findIndex( ( x ) => x > 0 );
    // her own move, of the part and of what goes along with it: kept across later selections (see _apartNext); leaving
    // its place, every offset as it stands is noted for the return button (_railReturn)
    const all = [ a.id, ...this._withIt( this._world( null, a.id ), a.id, a ) ];
    if ( i >= 0 && a.rail.i < 0 ) a.slideBase.set( a.id, { to: this._apartSnap().to, seq: ++ a.seq } );
    if ( i < 0 ) a.slideBase.delete( a.id );
    a.hand = true; a.seq ++; for ( const k of all ) a.handAt.set( k, a.seq );
    this.placed = null; // (she moves the part: keepInView follows it again)
    a.rail = { i, t: i < 0 ? 0 : c[ i ], s: c };
    if ( i < 0 ) a.slid.delete( a.id ); else a.slid.set( a.id, { s: c.slice(), dirs: R.map( ( r ) => r.dir.clone() ) } );
    const at = place();
    if ( i >= 0 && R[ i ].home && c[ i ] >= R[ i ].len - 1e-9 && c.every( ( x, k ) => k === i || x === 0 ) ) at.set( 0, 0, 0 ); // the rail back ends at home, exactly
    for ( const k of all ) if ( at.lengthSq() < 1e-18 ) a.to.delete( k ); else a.to.set( k, at.clone() );
    ms = this._apartMs( ms );
    if ( ms > 0 ) {
      const from = new Map();
      for ( const [ k, v ] of a.cur ) from.set( k, v.clone() );
      a.anim = { t0: performance.now(), ms, from, u0: a.u };
      this.requestRender( true );
    } else {
      a.anim = null;
      this._apartShow( 1, a.cur, a.u );
      this.requestRender();
    }
    // the part out on its rail reaches further: the zoom limit follows (eased with the slide),
    // so the near plane never cuts it
    this._zoomLimit();
    this.emit( 'rails', this.railState );
    // a drag (no animation) has its end when it stops: the camera looks then (keepInView)
    if ( ms <= 0 ) this._kivSoon( 250 );
    return true;
  }

  // "Back in place" (the round button, the arrow at the end of its rail): as if the part had
  // never been moved. It goes back to where it stood before its slide, and every part that
  // moved since that slide began goes back to where it stood then, except a part she slid by
  // hand since (kept where it is). With no slide noted (none since the selection), the part
  // goes back to the place it slid from, as before.
  _railReturn( ms ) {
    const a = this._ap, id = a.id, sb = id && a.slideBase.get( id );
    if ( ! sb ) return this.railMove( [], 0, ms );
    const to = new Map(), all = [ id, ...this._withIt( this._world( null, id ), id, a ) ]; // (with what went along)
    for ( const k of new Set( [ ...sb.to.keys(), ...a.to.keys() ] ) ) {
      let v;
      if ( all.includes( k ) ) v = a.rest;
      else if ( ( a.handAt.get( k ) || 0 ) > sb.seq ) v = a.to.get( k );
      else v = sb.to.get( k );
      if ( v && v.lengthSq() >= 1e-18 ) to.set( k, v.clone() );
    }
    a.to = to;
    a.rail = { i: - 1, t: 0, s: this.rails.map( () => 0 ) };
    a.slid.delete( id ); a.slideBase.delete( id ); for ( const k of all ) a.handAt.delete( k );
    this._forgetHand( all, sb.to );
    a.hand = [ ...a.handAt.values() ].some( ( s ) => s > a.selSeq );
    this.placed = null;
    ms = this._apartMs( ms );
    if ( ms > 0 ) {
      const from = new Map();
      for ( const [ k, v ] of a.cur ) from.set( k, v.clone() );
      a.anim = { t0: performance.now(), ms, from, u0: a.u };
      this.requestRender( true );
    } else {
      a.anim = null;
      this._apartShow( 1, a.cur, a.u );
      this.requestRender();
    }
    this._zoomLimit();
    this.emit( 'rails', this.railState );
    return true;
  }

  // After "Back in place" the part counts as never moved by her (owner, 2026-12-07): every kept
  // base forgets her moves of it (the part stands there where it stood before her first move of
  // it: home, the place it slid from), and a base that only her moves of this part had made is
  // dropped for the one before it (none: home). So the next selection undoes the spreads she did
  // not touch, as if this part had never been slid; parts she slid by hand keep their places.
  // ids: the part and what went along with it; before: the offsets of that moment.
  _forgetHand( ids, before ) {
    const a = this._ap;
    let b = a.base;
    while ( b && ! [ ...b.handAt.keys() ].some( ( k ) => ! ids.includes( k ) ) ) b = b.prev || null;
    a.base = b;
    for ( let s = b; s; s = s.prev || null ) for ( const k of ids ) {
      const v = before.get( k );
      s.handAt.delete( k ); s.slideBase.delete( k ); s.slid.delete( k );
      if ( v && v.lengthSq() >= 1e-18 ) s.to.set( k, v.clone() ); else s.to.delete( k );
    }
  }

  // a tap on the arrow: one step further out (a third of the rail), animated
  railStep( i ) {
    const r = this.rails[ i ];
    if ( ! r ) return false;
    return this.railTo( i, this.railState.s[ i ] + r.len * RAIL_STEP, RAIL_MS );
  }

  // back in place
  railHome( ms = RAIL_MS ) {
    const a = this._ap;
    if ( a.rail.i < 0 ) return false;
    return this._railReturn( ms );
  }

  // ---- the camera keeps the spread in view ------------------------------
  // At the end of a spread's animation and of a slide (not every frame), when the selected part
  // or the places of its arrows would be outside the free area: the camera eases (its target
  // and its distance only, never its direction) just as far as brings them in. Never while a
  // finger (or a pressed mouse button) is on the page: then once it lifts. Not during a flight
  // (then at its end), not while testing, not with stress copies.
  _kivSoon( ms ) {
    if ( ! this.keepView ) return;
    this._kivWant = true;
    clearTimeout( this._kivTimer );
    this._kivTimer = setTimeout( () => this.keepInView(), ms );
  }

  // The move it would make now: { target, radius, dx, dy, back } (null: none needed or possible).
  keepInViewMove() {
    const a = this._ap, id = a.id;
    // (not in a view of a few pixels: a note page over the window shrinks it to 1 x 1, where no
    // move can ever keep the part in view and the camera would be moved again and again)
    if ( ! a.on || ! id || this.stressCount !== 1 || this.width < 8 || this.height < 8 ) return null;
    const pts = this._partPoints( id );
    if ( ! pts ) return null;
    const cam = this.camera, c = this.controls, m = this.root.matrixWorld;
    cam.updateMatrixWorld();
    const e = cam.matrixWorld.elements;
    const right = new THREE.Vector3( e[ 0 ], e[ 1 ], e[ 2 ] ).normalize(), up = new THREE.Vector3( e[ 4 ], e[ 5 ], e[ 6 ] ).normalize();
    const fwd = new THREE.Vector3( - e[ 8 ], - e[ 9 ], - e[ 10 ] ).normalize();
    const W = this.width, H = this.height, ins = this.insets, off = this.offsetGoal;
    const tanV = Math.tan( THREE.MathUtils.degToRad( FOV ) / 2 ), tanH = tanV * cam.aspect;
    const kx = W / 2 / tanH, ky = H / 2 / tanV, cx = W / 2 + off.x, cy = H / 2 + off.y;
    // [ view x, view y, depth, margin px ] of each point
    const list = [], v = new THREE.Vector3();
    const add = ( p, px ) => { v.copy( p ).sub( cam.position ); list.push( [ v.dot( right ), v.dot( up ), v.dot( fwd ), px ] ); };
    const n = pts.length / 3, stride = Math.max( 1, Math.floor( n / 600 ) );
    for ( let i = 0; i < n; i += stride ) add( _v1.set( pts[ 3 * i ], pts[ 3 * i + 1 ], pts[ 3 * i + 2 ] ).applyMatrix4( m ), KIV_PART_PX );
    // the arrows stand at the part's far side along each rail (as js/rails.js places them)
    const P = this.parts.get( id ), box = P.def.bbox, half = [ 0, 1, 2 ].map( ( k ) => 0.5 * ( box.max[ k ] - box.min[ k ] ) ), here = this.partCenter( id );
    for ( const r of this.rails ) {
      const reach = Math.abs( r.dir.x ) * half[ 0 ] + Math.abs( r.dir.y ) * half[ 1 ] + Math.abs( r.dir.z ) * half[ 2 ];
      add( here.clone().addScaledVector( r.dir.clone().transformDirection( m ), reach + 0.006 ), KIV_ARROW_PX );
    }
    if ( list.some( ( q ) => q[ 2 ] <= 0.001 ) ) return null; // behind the camera: not this rule's business
    const dist = cam.position.distanceTo( c.target );
    // pan (dx, dy, metres) and step back (back) that bring every point inside: for a given step
    // back each point allows an interval of pan; the pan nearest to none in all of them
    const solve = ( back ) => {
      let x0 = - Infinity, x1 = Infinity, y0 = - Infinity, y1 = Infinity;
      for ( const [ x, y, z, px ] of list ) {
        const d = z + back;
        const ax = ( ins.left + px - cx ) / kx, bx = ( W - ins.right - px - cx ) / kx;
        const ay = ( cy - ( H - ins.bottom - px ) ) / ky, by = ( cy - ( ins.top + px ) ) / ky;
        if ( ax > bx || ay > by ) return null;
        x0 = Math.max( x0, x - bx * d ); x1 = Math.min( x1, x - ax * d );
        y0 = Math.max( y0, y - by * d ); y1 = Math.min( y1, y - ay * d );
      }
      if ( x0 > x1 || y0 > y1 ) return null;
      return { dx: Math.min( Math.max( 0, x0 ), x1 ), dy: Math.min( Math.max( 0, y0 ), y1 ) };
    };
    let back = 0, s = solve( 0 );
    while ( ! s && dist + back < c.maxDistance ) { back = Math.min( c.maxDistance - dist, back + Math.max( 0.005, 0.08 * ( dist + back ) ) ); s = solve( back ); }
    if ( ! s ) return null;
    if ( Math.abs( s.dx ) < 1e-5 && Math.abs( s.dy ) < 1e-5 && back === 0 ) return null;
    const target = c.target.clone().addScaledVector( right, s.dx ).addScaledVector( up, s.dy );
    return { target, radius: dist + back, dx: s.dx, dy: s.dy, back };
  }

  // Ease the camera as keepInViewMove says. True when it started a flight.
  keepInView( ms = KIV_MS ) {
    this._kivWant = false;
    clearTimeout( this._kivTimer );
    if ( ! this.keepView || this.testing || ! this.level ) return false;
    if ( this._fingers.size || ( this.controls._pointers && this.controls._pointers.length ) ) { this._kivWant = true; return false; }
    if ( this._gliding || this._ap.anim ) { this._kivSoon( 120 ); return false; }
    if ( this.placed && this.placed.part === this._ap.id ) { // (the view is on a landmark of it: that is what stays in view)
      const went = this.placed.follow( ms, true );
      if ( went !== null ) return went;
    }
    const mv = this.keepInViewMove();
    if ( ! mv ) return false;
    const d = this._direction();
    this.flyTo( { theta: d.theta, phi: d.phi, radius: mv.radius, target: mv.target, keepRoll: true }, ms );
    this.kivCount = ( this.kivCount || 0 ) + 1;
    return true;
  }

  // the parts' points (a cache of _outlinePoints) with their target offsets added while spread
  _movedPoints( fit ) {
    if ( ! this._ap.on || ! this._ap.to.size ) return fit.pts;
    const out = fit.pts.slice();
    for ( const [ id, from, to ] of fit.ranges ) addOffset( out, from, to, this._apOff( id ) );
    return out;
  }

  // ---- camera ---------------------------------------------------------

  fitDistance() {
    const w = Math.max( 1, this.width - this.insets.left - this.insets.right );
    const h = Math.max( 1, this.height - this.insets.top - this.insets.bottom );
    const tanV = Math.tan( THREE.MathUtils.degToRad( FOV ) / 2 );
    const dv = this.fitRadius / ( tanV * ( h / this.height ) * this.section.fitFill );
    const dh = this.fitRadiusH / ( tanV * this.camera.aspect * ( w / this.width ) * this.section.fitFill );
    return Math.max( dv, dh );
  }

  // How far away the camera may go: at least so far that the whole model is in the free area, whichever way it is turned,
  // with the point looked at in its middle (a jaw picked in the whole body: the feet too), the parts where they stand or
  // will stand while spread. So the limit goes with that point (target; the end of a flight in progress), the free area and
  // the spread. A limit that gets smaller (the card closed, the parts back together) does not pull the camera in: where it
  // stands (stands: that distance, or the one a view that is put back was looked at from) is always allowed.
  _updateMaxDistance( target = this.tween ? this.tween.b.target : this.controls.target, stands = this.camera.position.distanceTo( this.controls.target ) ) {
    if ( this.width < 8 || this.height < 8 ) return; // (a note page covers the view: a canvas without a size says nothing)
    const c = this.controls, one = this.stressCount === 1, factor = one ? 1.3 : this.stressScale * 2;
    const r = this._reachFrom( target );
    // (reach: how far back a Play had to go to hold the arm overhead, js/play_view.js)
    const max = Math.max( this.section.maxDistance, this.fitDistance() * factor, this.reach || 0, one ? this.ballDistance( r, this.section.homeFill ) : 0 );
    c.maxDistance = Math.max( max, stands );
    ( this._maxAt ||= new THREE.Vector3() ).copy( target );
    // nothing is cut off at the back from there
    const far = Math.max( FAR, Math.ceil( c.maxDistance + r + 1 ) );
    if ( far !== this.camera.far ) {
      this.camera.far = far;
      this.camera.updateProjectionMatrix();
      if ( this.ink ) this.ink.far.value = far;
    }
  }

  // The farthest any part reaches from a point (metres; the corners of the parts' boxes, hidden parts too, and a limb's
  // opposite one, unless it is switched off): the radius of the ball round the point that holds the whole model.
  _reachFrom( point ) {
    const at = _v1.copy( point ).applyMatrix4( _m4.copy( this.root.matrixWorld ).invert() ), a = this._ap;
    let most = 0;
    for ( const [ id, p ] of this.parts ) {
      const b = ! p.aux && ! this._unshaped( p ) && p.def.bbox;
      if ( ! b ) continue;
      const o = a?.on && a.to.get( id ), k = o ? this._spreadK( id ) : 0;
      const x = o ? o.x * k : 0, y = o ? o.y * k : 0, z = o ? o.z * k : 0;
      const dx = Math.max( Math.abs( b.min[ 0 ] + x - at.x ), Math.abs( b.max[ 0 ] + x - at.x ) );
      const dy = Math.max( Math.abs( b.min[ 1 ] + y - at.y ), Math.abs( b.max[ 1 ] + y - at.y ) );
      const dz = Math.max( Math.abs( b.min[ 2 ] + z - at.z ), Math.abs( b.max[ 2 ] + z - at.z ) );
      most = Math.max( most, dx * dx + dy * dy + dz * dz );
    }
    return Math.sqrt( most );
  }

  view( name, ms = 350 ) {
    this._markView( name );
    const v = this.section.views[ name ] || this.section.views.home;
    const { theta, phi } = v;
    this.focusId = null;
    // kept parts, or one part shown on its own: the views frame the parts shown
    if ( ( this.keeping || this._soloPart() ) && this._frameShownFrom( theta, phi, ms ) ) return;
    this.framed = false;
    if ( v === this.section.views.home && this.stressCount === 1 ) {
      const fit = this.fitOutline( theta, phi, this.section.homeFill );
      if ( fit ) { this.flyTo( { theta, phi, radius: fit.radius, target: fit.target }, ms ); return; }
    }
    const grid = this.stressCount > 1 ? this.stressScale : 1;
    // (a part picked in a view of the skull with other regions: seen from this side as a pick sees it, see poseOf; from
    // where the whole body fits it would be a dot, and the turn round it would push the feet out of the picture)
    const part = this.stressCount === 1 && this.selected && this.section.focusFrame === 'model' && this.fitDistance() > this.section.maxDistance && this.parts.get( this.selected );
    if ( part && part.mesh && ! part.hidden && v !== this.section.views.home ) { this.flyTo( { theta, phi, radius: this.section.maxDistance, target: this._pivotPoint( this.selected ) }, ms ); return; }
    this.flyTo( { theta, phi, radius: this.fitDistance() * grid, target: this.homeTarget() }, ms );
  }

  // The view whose button is marked ('front', 'back', 'right', 'left', 'top', 'below'), else null.
  // Set by view( name ) for one of those six (the flight it starts counts as being there
  // already); the home view and Reset give null. It goes when the camera's orientation is more
  // than VIEW_MARK_RAD away from that view's, measured on drawn frames (renderNow), whatever moved
  // the camera: a zoom, a pan or a tap keep it, a real turn (by hand, by keys, by a flight to
  // another side) ends it. It never comes back by itself. 'viewname' ( name or null ) is emitted
  // only when it changes.
  viewName() { return this._viewName; }

  _markView( name ) {
    const n = VIEW_NAMES.includes( name ) ? name : null;
    if ( n ) {
      const view = this.section.views[ n ];
      this._viewQ = this._orientFor( view.theta, view.phi, this._viewQ || new THREE.Quaternion() );
    }
    this._setViewName( n );
  }

  _setViewName( n ) {
    if ( n === this._viewName ) return;
    this._viewName = n;
    this.emit( 'viewname', n );
  }

  // the camera's orientation when it looks from (theta, phi) in the Frankfurt frame (as lookAt sets it)
  _orientFor( theta, phi, out ) {
    _v1.setFromSpherical( _sph.set( 1, phi, theta ) ).applyQuaternion( this.frameQi );
    _m4.lookAt( _v1, _zero, this.section.frame );
    return out.setFromRotationMatrix( _m4 );
  }

  // How far (radians) the camera's orientation is from the marked view's: at the end of a flight
  // in progress, else now. A gesture that began during a flight and is still going on (it may yet
  // prove a tap, which puts the flight back: see tap) counts as the end of that flight plus
  // what the gesture itself has turned. That turn is measured from the pose the flight last
  // drew (kept by _stepTween), not from the camera at the press: the flight goes on drawing
  // between the press and the first movement, and that part of it is not the user's turn (a
  // tap that slipped 2 px took the mark off although the camera ended exactly at the view).
  _viewMarkOff() {
    if ( this.tween ) return this._orientFor( this.tween.b.theta, this.tween.b.phi, _q1 ).angleTo( this._viewQ );
    const h = this._held;
    if ( h && ! h.end && h.tween ) {
      const atEnd = this._orientFor( h.tween.b.theta, h.tween.b.phi, _q1 ).angleTo( this._viewQ );
      _m4.lookAt( h.markPos || h.pos, h.markTarget || h.target, this.camera.up );
      return atEnd + _q2.setFromRotationMatrix( _m4 ).angleTo( this.camera.quaternion );
    }
    return this.camera.quaternion.angleTo( this._viewQ );
  }

  // on every drawn frame while a view is marked: the mark goes once the camera has turned away
  _checkViewName() {
    if ( this._viewName && this._viewMarkOff() > VIEW_MARK_RAD ) this._setViewName( null );
  }

  homeTarget() {
    return this.center.clone();
  }

  // Offset from the target to the camera (world) <-> spherical angles in the Frankfurt frame.
  _toFrame( offset ) { return new THREE.Spherical().setFromVector3( offset.clone().applyQuaternion( this.frameQ ) ); }
  _fromFrame( s ) { return new THREE.Vector3().setFromSpherical( s ).applyQuaternion( this.frameQi ); }

  // A few thousand surface points of the whole skull (all parts, hidden ones too), for fitting.
  // The cache holds the unmoved points, with each part's range in it; while spread the parts'
  // target offsets are added at fit time (see _movedPoints).
  _outlinePoints() {
    if ( this._fitPts && this._fitPts.level === this.level ) return this._movedPoints( this._fitPts );
    const list = [ ...this.parts.entries() ].filter( ( [ , p ] ) => p.mesh && ! p.missing && ! p.aux );  // (not the hidden bones a Play needs)
    let total = 0;
    for ( const [ , p ] of list ) total += p.mesh.geometry.getAttribute( 'position' ).count;
    if ( ! total ) return null;
    const stride = Math.max( 1, Math.floor( total / 6000 ) );
    const pts = [], ranges = [];
    for ( const [ id, p ] of list ) {
      const a = restOf( p.mesh.geometry );
      const from = pts.length;
      for ( let i = 0; i < a.length / 3; i += stride ) pts.push( a[ 3 * i ], a[ 3 * i + 1 ], a[ 3 * i + 2 ] );
      ranges.push( [ id, from, pts.length ] );
    }
    this._fitPts = { level: this.level, pts: new Float32Array( pts ), ranges };
    return this._movedPoints( this._fitPts );
  }

  // the one part shown, if exactly one is (and no stress copies)
  _soloPart() {
    if ( this.stressCount !== 1 ) return null;
    let one = null;
    for ( const [ k, p ] of this.parts ) {
      if ( ! p.mesh || ! p.mesh.visible || p.away ) continue;
      if ( one ) return null;
      one = k;
    }
    return one;
  }

  // up to about 3000 surface points of one part, for framing it on its own
  _partPoints( id ) {
    const p = this.parts.get( id );
    if ( ! p || ! p.mesh || p.missing ) return null;
    const a = restOf( p.mesh.geometry );
    const n = a.length / 3, stride = Math.max( 1, Math.floor( n / 3000 ) );
    const pts = [];
    for ( let i = 0; i < n; i += stride ) pts.push( a[ 3 * i ], a[ 3 * i + 1 ], a[ 3 * i + 2 ] );
    const out = new Float32Array( pts );
    addOffset( out, 0, out.length, this._apOff( id ) ); // while spread: where it will be
    return out;
  }

  // the same for several parts together, up to about 3000 in all, each part thinned alike
  _pointsOf( ids ) {
    const lists = ids.map( ( id ) => this._partPoints( id ) || [] );
    const stride = Math.max( 1, Math.ceil( lists.reduce( ( n, a ) => n + a.length / 3, 0 ) / 3000 ) );
    const pts = [];
    for ( const a of lists ) for ( let i = 0; i < a.length; i += 3 * stride ) pts.push( a[ i ], a[ i + 1 ], a[ i + 2 ] );
    return new Float32Array( pts );
  }

  // surface points of the parts shown, for framing them together: one part as _partPoints, several
  // up to about 6000 in all (every part thinned by the same stride, so in proportion to its size)
  _shownPoints() {
    const shown = [ ...this.parts.entries() ].filter( ( [ , p ] ) => p.mesh && p.mesh.visible && ! p.away && ! p.missing );
    if ( ! shown.length ) return null;
    if ( shown.length === 1 ) return this._partPoints( shown[ 0 ][ 0 ] );
    let total = 0;
    for ( const [ , p ] of shown ) total += p.mesh.geometry.getAttribute( 'position' ).count;
    const stride = Math.max( 1, Math.ceil( total / 6000 ) );
    const pts = [], ranges = [];
    for ( const [ id, p ] of shown ) {
      const a = p.mesh.geometry.getAttribute( 'position' ).array;
      const from = pts.length;
      for ( let i = 0; i < a.length / 3; i += stride ) pts.push( a[ 3 * i ], a[ 3 * i + 1 ], a[ 3 * i + 2 ] );
      ranges.push( [ id, from, pts.length ] );
    }
    const out = new Float32Array( pts );
    for ( const [ id, from, to ] of ranges ) addOffset( out, from, to, this._apOff( id ) ); // while spread
    return out;
  }

  // Camera distance and target for which the skull's outline (or that of the points given),
  // seen from (theta, phi), fills `fill` of the free area (the tighter of width and height)
  // and sits in its middle.
  // One part (points given) is framed about its own middle: starting from the skull's centre,
  // a small part far in front of that centre was thrown further off with every re-centring step
  // (that step is exact only for points in the target's own plane), and the camera then turned
  // about a point off the part. So the target starts at the middle of the part's own extent
  // along the view axes, and the step is the exact one for the two extreme points.
  fitOutline( theta, phi, fill, points ) {
    const pts = points || this._outlinePoints();
    if ( ! pts ) return null;
    const one = !! points;
    const m = this.root.matrixWorld;
    const z = this._fromFrame( new THREE.Spherical( 1, phi, theta ) ); // target -> camera
    const x = new THREE.Vector3().crossVectors( this.section.frame, z ).normalize(); // (flights end upright)
    const y = new THREE.Vector3().crossVectors( z, x );
    const fw = Math.max( 0.05, ( this.width - this.insets.left - this.insets.right ) / this.width );
    const fh = Math.max( 0.05, ( this.height - this.insets.top - this.insets.bottom ) / this.height );
    const tanV = Math.tan( THREE.MathUtils.degToRad( FOV ) / 2 ), tanH = tanV * this.camera.aspect;
    const target = this.center.clone().applyMatrix4( m );
    const n = pts.length / 3, A = new Float32Array( n ), B = new Float32Array( n ), C = new Float32Array( n );
    const v = new THREE.Vector3();
    let left = n; // the points that can still be the outermost ones (narrow)
    if ( one ) {
      // the middle of the part's own extent along the three view axes
      let x0 = Infinity, x1 = - Infinity, y0 = Infinity, y1 = - Infinity, z0 = Infinity, z1 = - Infinity;
      for ( let i = 0; i < n; i ++ ) {
        v.set( pts[ 3 * i ], pts[ 3 * i + 1 ], pts[ 3 * i + 2 ] ).applyMatrix4( m );
        const a = v.dot( x ), b = v.dot( y ), c = v.dot( z );
        if ( a < x0 ) x0 = a; if ( a > x1 ) x1 = a;
        if ( b < y0 ) y0 = b; if ( b > y1 ) y1 = b;
        if ( c < z0 ) z0 = c; if ( c > z1 ) z1 = c;
      }
      target.set( 0, 0, 0 ).addScaledVector( x, ( x0 + x1 ) / 2 ).addScaledVector( y, ( y0 + y1 ) / 2 ).addScaledVector( z, ( z0 + z1 ) / 2 );
    }
    // outline extent in free-area units (1 = the free area's half size), and its middle; sx, sy:
    // the exact step that brings the middle of the two extreme points to the middle of the view
    const extent = ( d ) => {
      let x0 = Infinity, x1 = - Infinity, y0 = Infinity, y1 = - Infinity;
      let kx0 = 0, kx1 = 0, ky0 = 0, ky1 = 0;
      for ( let i = 0; i < left; i ++ ) {
        const k = 1 / ( ( d - C[ i ] ) );
        const px = A[ i ] * k / tanH, py = B[ i ] * k / tanV;
        if ( px < x0 ) { x0 = px; kx0 = k; } if ( px > x1 ) { x1 = px; kx1 = k; }
        if ( py < y0 ) { y0 = py; ky0 = k; } if ( py > y1 ) { y1 = py; ky1 = k; }
      }
      return { size: Math.max( ( x1 - x0 ) / 2 / fw, ( y1 - y0 ) / 2 / fh ), cx: ( x0 + x1 ) / 2, cy: ( y0 + y1 ) / 2,
        sx: ( x0 + x1 ) * tanH / ( kx0 + kx1 ), sy: ( y0 + y1 ) * tanV / ( ky0 + ky1 ) };
    };
    // With the camera's distance between lo and hi a point's place in the picture lies between its places from there and
    // there: one that another passes on each side for certain is never outermost and is left out from here on. (Of 3000
    // points some hundred are left after a few halvings: the search took 2.4 ms, and a landmark's ways ask for 27 of them.)
    const narrow = ( lo, hi ) => {
      let x0 = Infinity, x1 = - Infinity, y0 = Infinity, y1 = - Infinity;
      for ( let i = 0; i < left; i ++ ) {
        const p = 1 / ( lo - C[ i ] ), q = 1 / ( hi - C[ i ] ), a = A[ i ], b = B[ i ];
        x0 = Math.min( x0, Math.max( a * p, a * q ) ); x1 = Math.max( x1, Math.min( a * p, a * q ) );
        y0 = Math.min( y0, Math.max( b * p, b * q ) ); y1 = Math.max( y1, Math.min( b * p, b * q ) );
      }
      const e = 1e-6;
      let k = 0;
      for ( let i = 0; i < left; i ++ ) {
        const p = 1 / ( lo - C[ i ] ), q = 1 / ( hi - C[ i ] ), a = A[ i ], b = B[ i ];
        if ( Math.min( a * p, a * q ) > x0 + e && Math.max( a * p, a * q ) < x1 - e && Math.min( b * p, b * q ) > y0 + e && Math.max( b * p, b * q ) < y1 - e ) continue;
        A[ k ] = a; B[ k ] = b; C[ k ++ ] = C[ i ];
      }
      left = k;
    };
    let d = this.fitDistance();
    for ( let pass = 0; pass < ( one ? 6 : 3 ); pass ++ ) {
      let nearest = 0;
      left = n;
      for ( let i = 0; i < n; i ++ ) {
        v.set( pts[ 3 * i ], pts[ 3 * i + 1 ], pts[ 3 * i + 2 ] ).applyMatrix4( m ).sub( target );
        A[ i ] = v.dot( x ); B[ i ] = v.dot( y ); C[ i ] = v.dot( z );
        if ( C[ i ] > nearest ) nearest = C[ i ];
      }
      // the outline shrinks as the camera moves away: halve the interval (camera always outside the
      // skull). Points given: never closer than the zoom limit (the flight would stop there), so
      // the centring below is done for the distance the camera will really use.
      let lo = one ? Math.max( nearest + 0.02, this.controls.minDistance ) : nearest + 0.01;
      let hi = Math.max( 4, this.controls.maxDistance );
      for ( let it = 0; it < 40; it ++ ) {
        if ( it === 4 || it === 8 || it === 14 ) narrow( lo, hi );
        const mid = ( lo + hi ) / 2;
        if ( extent( mid ).size > fill ) lo = mid; else hi = mid;
      }
      d = hi;
      // move the target so the outline's middle comes to the middle of the free area
      const e = extent( d );
      if ( one ) target.addScaledVector( x, e.sx ).addScaledVector( y, e.sy );
      else target.addScaledVector( x, e.cx * tanH * d ).addScaledVector( y, e.cy * tanV * d );
    }
    return { radius: d, target };
  }

  // The part's bounding sphere (where it stands or will stand while spread), and the camera
  // distance at which that sphere takes section.focusSphereFill of the free area's smaller half
  // size (the view offset puts the free area's middle on the target), clamped to
  // [ focusMinDistance, focusMaxDistance ] and to the zoom limits (a part smaller than
  // focusMinRadius counts as that big). Null without points.
  fitSphere( id ) {
    const pts = this._partPoints( id );
    if ( ! pts || ! pts.length ) return null;
    const m = this.root.matrixWorld, v = new THREE.Vector3(), box = new THREE.Box3();
    const n = pts.length / 3;
    for ( let i = 0; i < n; i ++ ) box.expandByPoint( v.set( pts[ 3 * i ], pts[ 3 * i + 1 ], pts[ 3 * i + 2 ] ).applyMatrix4( m ) );
    // a part spread over several pieces (inside bone: spongy bone at both ends of the femur and in
    // the block) can be framed on one place of it: view.partBox[ id ], [ x0, y0, z0, x1, y1, z1 ] in model space
    const pb = this.section.partBox?.[ id ];
    const inBox = ( i ) => ! pb || ( pts[ 3 * i ] >= pb[ 0 ] && pts[ 3 * i ] <= pb[ 3 ] && pts[ 3 * i + 1 ] >= pb[ 1 ] && pts[ 3 * i + 1 ] <= pb[ 4 ] && pts[ 3 * i + 2 ] >= pb[ 2 ] && pts[ 3 * i + 2 ] <= pb[ 5 ] );
    if ( pb ) {
      box.makeEmpty();
      for ( let i = 0; i < n; i ++ ) if ( inBox( i ) ) box.expandByPoint( v.set( pts[ 3 * i ], pts[ 3 * i + 1 ], pts[ 3 * i + 2 ] ).applyMatrix4( m ) );
      if ( box.isEmpty() ) return null;
    }
    const target = box.getCenter( new THREE.Vector3() );
    let r = 0;
    for ( let i = 0; i < n; i ++ ) if ( inBox( i ) ) r = Math.max( r, v.set( pts[ 3 * i ], pts[ 3 * i + 1 ], pts[ 3 * i + 2 ] ).applyMatrix4( m ).distanceTo( target ) );
    // the whole place is framed (the part may fill only some of it: red marrow in the neck)
    if ( pb ) {
      const pbox = new THREE.Box3( new THREE.Vector3( pb[ 0 ], pb[ 1 ], pb[ 2 ] ), new THREE.Vector3( pb[ 3 ], pb[ 4 ], pb[ 5 ] ) ).applyMatrix4( m );
      pbox.getCenter( target );
      const sz = pbox.getSize( v );
      r = Math.hypot( sz.x, sz.y ) / 2;
    }
    const c = this.controls, S = this.section;
    const lo = Math.max( S.focusMinDistance || 0, c.minDistance, r + 0.02 );
    const hi = Math.max( lo, Math.min( S.focusMaxDistance || Infinity, c.maxDistance ) );
    // a small bone is framed as if it were focusMinRadius big, so its neighbours stay in view
    const rf = Math.max( r, S.focusMinRadius || 0 );
    return { radius: THREE.MathUtils.clamp( this.ballDistance( rf, S.focusSphereFill ), lo, hi ), target, r };
  }

  // the camera's distance at which a ball of radius r takes `fill` of the free area's smaller half size
  ballDistance( r, fill ) {
    const fw = Math.max( 0.05, ( this.width - this.insets.left - this.insets.right ) / this.width );
    const fh = Math.max( 0.05, ( this.height - this.insets.top - this.insets.bottom ) / this.height );
    const tanV = Math.tan( THREE.MathUtils.degToRad( FOV ) / 2 ), tanH = tanV * this.camera.aspect;
    return r / Math.sin( Math.atan( Math.min( tanV * fh, tanH * fw ) * fill ) );
  }

  // Turn the camera so the part faces the viewer. In a view of several regions (keepAngle) the angle stays where the part
  // shows from it, and the camera only moves to the part; it turns for a part that others cover there, a muscle of the back
  // seen from the front, to the side where it shows (js/side.js. Person, 2026-12-23: "turn it so it's visible"). (The way
  // from the middle of the view to the part is no guide there: with the arm on, the jaw was looked at from behind and
  // above.) Without the spread (a review question) the view turns to the part as before.
  // side: { theta, phi } to look from (else the part's own side); had: several regions on, the angle that stays where the part
  // shows from it (else the one the view has now)
  focusPart( id, ms = 350, side = null, had = null ) {
    // (several regions on, or a pick by her finger that the page is not told of yet: the search for the side takes as long as
    // a few frames. The outline of the part just picked is drawn first, and the page told; then the side is looked for, a
    // little at a time, and the camera goes, and then the spread is worked out for where it goes: select() put that into the
    // same queue. Another flight, a hand on the model or another pick meanwhile calls this one off.)
    if ( id && ! side && this._focusWait === id && this.focusId === id ) return;
    if ( ms > 0 && ! side && id && id === this.selected && id !== this.focusId && ( this.keepAngle || this._untold ) && this.spreadOnSelect && this.level && ! this.testing && ! this.suspended ) {
      this._focusWait = this.focusId = id;
      this.framed = false;
      const q = ( this._drawnQ ||= [] ), waits = () => this._focusWait === id && this.focusId === id;
      q.splice( this._untold ? q.indexOf( this._untold.tell ) + 1 : 0, 0, () => {
        if ( ! waits() ) return;
        this.focusId = null; // (just picked: the side is looked for)
        return this.inSteps( this._focusSteps( id, ms, null, had ), waits ).then( ( found ) => {
          if ( this._focusWait === id ) this._focusWait = null;
          if ( found ) this._apartLook();
        } );
      } );
      this.requestRender();
      return;
    }
    this._focusPart( id, ms, side, had );
    if ( id === this.selected ) this._apartLook();
  }

  // the same for any look for where the camera goes (steps: a generator, whose end is the flight): after the next picture, a
  // little at a time, called off in the same way
  lookSoon( steps ) {
    const mine = this._focusWait = { steps }, waits = () => this._focusWait === mine;
    this._afterDrawn( () => waits() && this.inSteps( steps, waits ).then( () => { if ( waits() ) this._focusWait = null; } ) );
  }
  // (what the look itself does on its way, a flight that comes with it too, does not call it off)
  keepLooking( fn ) {
    const wait = this._focusWait;
    fn();
    this._focusWait = wait;
  }

  _focusPart( ...a ) { allNow( this._focusSteps( ...a ) ); }
  * _focusSteps( id, ms, side = null, had = null ) {
    if ( ! this.parts.has( id ) ) return;
    // while parts are kept, the parts shown are framed (the whole skull is not on screen)
    if ( this.keeping && this.frameShown( ms ) ) return;
    // The camera stands on this part already (the window was turned, a panel opened): it is framed again from the side
    // found for it then, or from the one the view had and kept. What is drawn may have changed since (a layer switched
    // off, the review's own rules), and the view would turn for it.
    const s = this.focusSide, on = ! side && id === this.focusId, found = on && s && s.id === id ? s : null;
    const now = ! side && this.keepAngle && ( this.spreadOnSelect || on && ! found ) ? had || this._direction() : null, again = now ? null : found;
    this.focusId = id;
    this.framed = false;
    const pose = yield* now && ! on ? this._poseSteps( [ id ], null, { usual: now } ) : this._poseSteps( [ id ], now || side || again );
    this.focusSide = side || now ? null : { id, theta: pose.theta, phi: pose.phi };
    this.flyTo( { ...pose, keepRoll: !! now && pose.theta === now.theta && pose.phi === now.phi }, ms );
  }

  // Where the camera goes for a part, or for several looked at together (a group a question asks about), seen from
  // side ({ theta, phi }; without it the side they can be seen from, js/side.js, or with open: false the side they lie on,
  // whatever covers them there; usual: the side that stays where they show well enough from it, whichever they lie on):
  // { theta, phi, radius, target }
  poseOf( ...a ) { return allNow( this._poseSteps( ...a ) ); }
  * _poseSteps( ids, side = null, { open = true, usual = null } = {} ) {
    const id = ids[ 0 ], one = ids.length === 1, p = this.parts.get( id );
    // (an arm or a leg: its own middle, the left one's for a left part)
    const limb = ! usual && !! this.limbMid, center = ( limb ? this.limbMid : this.center ).clone();
    if ( limb && p.def.mirror_of ) center.x *= - 1;
    center.applyMatrix4( this.root.matrixWorld );
    const all = one ? null : this._pointsOf( ids );
    const pc = one ? this.partCenter( id ) : new THREE.Box3().setFromArray( all ).getCenter( new THREE.Vector3() ).applyMatrix4( this.root.matrixWorld );
    let { theta, phi } = side || usual || {};
    if ( ! side ) {
      const fixed = one && ! usual && this.section.partView[ id ];
      // (by where it lies at rest, as js/side.js has it: with the parts spread around another one it may stand on the other side)
      const dir = ( one ? new THREE.Vector3( ...p.def.center ).applyMatrix4( this.root.matrixWorld ) : pc.clone() ).sub( center );
      if ( usual ) { /* (as given) */ }
      else if ( fixed || dir.length() < 0.018 ) {
        const view = this.section.views[ fixed || 'front' ];
        ( { theta, phi } = view );
      } else {
        dir.normalize().applyQuaternion( this.frameQ );
        theta = Math.atan2( dir.x, dir.z );
        // from level or a little above: a view from below the jaw is hard to read
        phi = THREE.MathUtils.clamp( Math.acos( dir.y ), ...this.section.phiClamp );
      }
      // In a view of both halves of the body the way from its middle to the part is the side the part lies on: it is left
      // only where others cover the part from there. In a limb's it says nothing: a kneecap was looked at from behind. There
      // it stays only for a part that cannot be seen from any side.
      const seen = open && ! fixed && ( yield* sideSteps( this, ids, { theta, phi }, ! limb, !! usual ) );
      if ( seen ) ( { theta, phi } = seen );
    }
    // A section with focusFit 'sphere' (the lower limb) frames the part by its own bounding
    // sphere: a set share of the free area, the distance kept within the section's limits, so a
    // small bone keeps its neighbours and rail arrows in view and a long one keeps a margin.
    const sphere = one && this.section.focusFit === 'sphere' && this.stressCount === 1 ? this.fitSphere( id ) : null;
    if ( sphere ) return { theta, phi, radius: sphere.radius, target: sphere.target };
    // a part of a few millimetres deep in the head (the ear bones: manifest "close", the share of the free area it
    // takes) is looked at from close by, with the bone round it; the whole skull would leave it a dot. Shown
    // on its own it fills the view as any part does
    const near = one && p.def.close && this.stressCount === 1 && ! this.keeping && ! this._soloPart() ? this.fitOutline( theta, phi, p.def.close, this._partPoints( id ) ) : null;
    if ( near ) return { theta, phi, radius: near.radius, target: near.target };
    const small = one && this.section.smallPartRule( p.def );
    // A section can keep the full assembly in view or fill the free area with the selected part.
    const points = all || ( this.section.focusFrame === 'part' ? this._partPoints( id ) : null );
    const fit = this.stressCount === 1 ? this.fitOutline( theta, phi, all ? this.section.homeFill : small ? this.section.focusFillSmall : this.section.focusFill, points ) : null;
    // (the skull's rule, the whole model in view with the part, in a view of the whole body: a part would be a dot. No further
    // away than a skull is looked at, the part in the middle)
    if ( fit && ! points && fit.radius > this.section.maxDistance ) return { theta, phi, radius: this.section.maxDistance, target: pc };
    if ( fit ) return { theta, phi, radius: fit.radius, target: fit.target };
    return { theta, phi, radius: this.fitDistance() * ( small ? 0.75 : 0.95 ), target: center.lerp( pc, 0.55 ) };
  }

  // The camera's roll about its view axis (radians, -PI to PI): 0 upright (its up towards the
  // Frankfurt up), PI turned over.
  rollNow() {
    const cam = this.camera;
    _m4.lookAt( cam.position, this.controls.target, this.section.frame );
    _q2.setFromRotationMatrix( _m4 ).invert().multiply( cam.quaternion );
    const r = 2 * Math.atan2( _q2.z, _q2.w );
    const w = Math.atan2( Math.sin( r ), Math.cos( r ) );
    return Math.abs( w ) < 1e-6 ? 0 : w;
  }

  // Keyboard: turn by an angle, or zoom by a factor.
  nudge( dTheta, dPhi, zoom = 1 ) {
    const c = this.controls;
    const s = this._toFrame( this.camera.position.clone().sub( c.target ) );
    this.focusId = null;
    this.framed = false;
    // (turned over: the keys turn the model the way they do upright, and it stays turned over)
    const f = this.flipped ? - 1 : 1;
    this.flyTo( { theta: s.theta + f * dTheta, phi: THREE.MathUtils.clamp( s.phi + f * dPhi, POLE, PI - POLE ), radius: s.radius * zoom, target: c.target.clone(), keepRoll: true }, 160 );
  }

  // (to.placed: see placed)
  flyTo( to, ms = 350 ) {
    const c = this.controls;
    this._focusWait = null;
    this.placed = to.placed || null;
    // drop any damping still in flight; this step must not clamp the distance (the zoom limit of
    // a part shown alone may just have changed: the camera would jump before it flies). The end
    // of the flight is clamped below.
    this._updateMaxDistance( to.target, to.back ? to.radius : undefined ); // (back: a view she had is put back, however far away it was)
    const lim = [ c.minDistance, c.maxDistance ];
    c.minDistance = 0; c.maxDistance = Infinity;
    this._ownUpdate = true; // not the user's gesture (see the controls' 'change')
    c.enableDamping = false; c.update(); c.enableDamping = true;
    this._ownUpdate = false;
    [ c.minDistance, c.maxDistance ] = lim;
    const s0 = this._toFrame( this.camera.position.clone().sub( c.target ) );
    let dTheta = to.theta - s0.theta;
    dTheta = Math.atan2( Math.sin( dTheta ), Math.cos( dTheta ) );
    const radius = THREE.MathUtils.clamp( to.radius, c.minDistance, c.maxDistance );
    const roll = this.rollNow();
    this.tween = {
      t0: performance.now(), ms: Math.max( 1, ms ),
      a: { theta: s0.theta, phi: s0.phi, radius: s0.radius, target: c.target.clone() },
      b: { theta: s0.theta + dTheta, phi: to.phi, radius, target: to.target.clone() },
      // the camera's roll about its view axis (0: upright): from now to upright, or kept (keepRoll)
      roll: { a: roll, b: to.keepRoll ? roll : 0, up: to.keepRoll ? this.camera.up.clone() : this.section.frame.clone() },
    };
    // a flight that starts while a gesture is under way (a resize that frames again, a key) is the
    // one a tap puts back, not the one it replaced, and so are its markers (every caller sets them
    // before it calls flyTo): an arrow key during a press clears them, and the tap must not bring
    // the old ones back beside the new flight
    if ( this._held && ! this._held.end ) {
      this._held.tween = this.tween;
      this._held.focusId = this.focusId;
      this._held.framed = this.framed;
      this._held.placed = this.placed;
      // the pose this flight starts from, until it draws (see _stepTween and _viewMarkOff)
      this._held.markPos = this.camera.position.clone();
      this._held.markTarget = c.target.clone();
    }
    if ( ms <= 0 ) this._stepTween( Infinity );
    this.requestRender( true );
    // (a flight that turns the view: a view button, a key)
    if ( Math.hypot( dTheta * Math.sin( to.phi ), to.phi - s0.phi ) > 0.03 ) this._turnedAt = performance.now();
    this._turnSoon();
  }

  _stepTween( now ) {
    const tw = this.tween;
    if ( ! tw ) return false;
    tw.at = now; // where the flight stands is its pose at this time (see the controls' 'change')
    const k = Math.min( 1, ( now - tw.t0 ) / tw.ms );
    const e = ease( k );
    const lerp = THREE.MathUtils.lerp;
    const s = new THREE.Spherical( lerp( tw.a.radius, tw.b.radius, e ), lerp( tw.a.phi, tw.b.phi, e ), lerp( tw.a.theta, tw.b.theta, e ) );
    const target = tw.a.target.clone().lerp( tw.b.target, e );
    this.controls.target.copy( target );
    this.camera.position.copy( this._fromFrame( s ) ).add( target );
    const rl = tw.roll;
    if ( rl && ( rl.a || rl.b ) ) {
      // upright, then turned about the view axis by the roll of this moment; the up vector
      // follows the picture (a gesture that stops the flight goes on from it without a jump)
      const r = k >= 1 ? rl.b : lerp( rl.a, rl.b, e );
      _m4.lookAt( this.camera.position, target, this.section.frame );
      this.camera.quaternion.setFromRotationMatrix( _m4 ).multiply( _q1.setFromAxisAngle( _zAxis, r ) );
      if ( k >= 1 ) this.camera.up.copy( rl.up );
      else this.camera.up.set( 0, 1, 0 ).applyQuaternion( this.camera.quaternion );
      this.flipped = this.camera.up.dot( this.section.frame ) < 0;
    } else {
      if ( this.flipped || this.camera.up.distanceToSquared( this.section.frame ) > 1e-12 ) { this.camera.up.copy( this.section.frame ); this.flipped = false; }
      this.camera.lookAt( target );
    }
    // a gesture that began during this flight and has not moved the camera yet: the pose the
    // flight last drew is where the gesture's own turn is measured from (see _viewMarkOff)
    const h = this._held;
    if ( h && ! h.end && h.tween === tw ) {
      ( h.markPos || ( h.markPos = new THREE.Vector3() ) ).copy( this.camera.position );
      ( h.markTarget || ( h.markTarget = new THREE.Vector3() ) ).copy( target );
    }
    if ( k >= 1 ) {
      this.tween = null;
      this._ownUpdate = true;
      this.controls.update();
      this._ownUpdate = false;
      return false;
    }
    return true;
  }

  // Shift the picture so the skull sits in the middle of the free area.
  // Does nothing (and draws nothing) when the shift does not change.
  setInsets( insets, animate = true ) {
    this.insets = { ...this.insets, ...insets };
    this._updateMaxDistance();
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
    if ( n > 1 ) this._apartAim( null, 0 ); // the copies share no offsets: a spread goes back at once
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
        m.userData.idMat = p.mesh.userData.idMat;
        m.layers.enable( ID_LAYER );
        g.add( m );
        if ( p.hullMesh.visible ) {
          const h = new THREE.Mesh( p.hullMesh.geometry, p.hullMat );
          h.raycast = noRaycast;
          h.renderOrder = 1;
          h.layers.set( HULL_LAYER );
          g.add( h );
        }
      }
      g.position.copy( cell( i ) );
      this.scene.add( g );
      this.stressGroups.push( g );
    }
    this.scene.updateMatrixWorld( true );
    this.stressScale = n > 1 ? Math.max( cols * sx / 0.2, rows * sy / 0.24 ) * 1.05 : 1;
    this._updateMaxDistance();
    if ( moveCamera ) {
      const s = this._toFrame( this.camera.position.clone().sub( this.controls.target ) );
      this.flyTo( { theta: s.theta, phi: s.phi, radius: this.fitDistance() * this.stressScale, target: this.homeTarget() }, 350 );
      if ( n > 1 ) this.controls.maxDistance = Math.max( this.section.maxDistance, this.fitDistance() * this.stressScale * 2 );
    }
    // the close limit of a part shown alone does not hold with copies on (and comes back without)
    this._zoomLimit();
    // nor is a selected part shown alone drawn plain with copies on: when that flips, the colours
    // and the outlines follow (applyVisibility calls this again, which then finds nothing to do)
    if ( this._isPlain() !== !! this._plain ) { this.applyColours(); this.applyVisibility(); }
    this.requestRender();
  }

  // ---- drawing --------------------------------------------------------

  resize() {
    if ( this.lent ) return; // (in a window of the notes, which sizes it: js/pic_view.js)
    const w = Math.max( 1, this.canvas.clientWidth ), h = Math.max( 1, this.canvas.clientHeight );
    if ( w === this.width && h === this.height ) return;
    this.width = w; this.height = h;
    this.camera.aspect = w / h;
    this._updateMaxDistance();
    shared.uViewport.value.set( w, h );
    this.setRatioNow( this._ratioNow(), true );
    this._applyOffset();
    this.camera.updateProjectionMatrix();
    // draw at once so the cleared canvas never shows (not while a level is being swapped)
    if ( this.level && ! this.testing && ! this.suspended ) this.renderNow();
  }

  _ratioNow() {
    if ( this.forcedRatio ) return this.forcedRatio;
    return ( this._moving || this._restTimer ) ? this.lowRatio : this.highRatio;
  }

  // a logged move in screen pixels (about): a turn by its finger travel, a zoom as a pinch of two
  // fingers 300 px apart
  _glidePx( k, v ) {
    const h = this.controls.domElement.clientHeight || 1;
    if ( k === 'p' ) return Math.hypot( v[ 0 ], v[ 1 ] );
    if ( k === 'z' ) return v * 300;
    return v * h / ( 2 * Math.PI );
  }
  // the speed of the fingers as they let go (per ms), or null: no flick (they stopped first, a
  // tap, too slow)
  _flickOf() {
    const F = this._flick, log = F.log, now = performance.now();
    this._flick = { log: [], dist: 0 };
    if ( this.testing || log.length < 2 || F.dist < GLIDE.minTravel ) return null;
    const last = log[ log.length - 1 ];
    // a slow page (an old iPad drawing at 15 frames a second) gets its moves further apart: the
    // limits grow with the time between the last moves
    const ts = [ ...new Set( log.map( ( e ) => e.t ) ) ].slice( - 4 );
    const gap = ts.length > 1 ? ( ts[ ts.length - 1 ] - ts[ 0 ] ) / ( ts.length - 1 ) : 16;
    if ( now - last.t > Math.max( GLIDE.lastMs, 1.5 * gap ) ) return null;
    // the moves since the fingers last changed (two to one finger), in the last window
    const win = Math.max( GLIDE.windowMs, 2.5 * gap );
    let i = log.length - 1;
    while ( i > 0 && log[ i - 1 ].n === last.n && last.t - log[ i - 1 ].t <= win ) i --;
    if ( log.length - i < 2 ) return null;
    const g = { l: 0, u: 0, px: 0, py: 0, z: 0 };
    // the first move of the window is the step into it: left out
    for ( let j = i + 1; j < log.length; j ++ ) {
      const e = log[ j ];
      if ( e.t === log[ i ].t ) continue;
      if ( e.k === 'p' ) { g.px += e.v[ 0 ]; g.py += e.v[ 1 ]; } else g[ e.k ] += e.v;
    }
    const dt = Math.max( 16, last.t - log[ i ].t );
    for ( const k in g ) g[ k ] /= dt;
    const speed = this._glideSpeed( g );
    if ( speed < GLIDE.start ) return null;
    if ( speed > GLIDE.max ) for ( const k in g ) g[ k ] *= GLIDE.max / speed;
    return g;
  }
  _glideSpeed( g ) {
    return Math.max( Math.hypot( this._glidePx( 'l', g.l ), this._glidePx( 'u', g.u ) ), Math.hypot( g.px, g.py ), Math.abs( this._glidePx( 'z', g.z ) ) );
  }
  // one frame of the glide: what the speed covers in dt as it falls away; false once it is over
  _stepGlide( dt ) {
    const g = this._glide, c = this.controls;
    const k = Math.exp( - dt / GLIDE.tau ), m = GLIDE.tau * ( 1 - k );
    const kz = Math.exp( - dt / GLIDE.tauZoom ), mz = GLIDE.tauZoom * ( 1 - kz );
    if ( g.l ) c._rotateLeft( g.l * m );
    if ( g.u ) c._rotateUp( g.u * m );
    if ( g.px || g.py ) c._pan( g.px * m, g.py * m );
    if ( g.z ) c._dollyIn( Math.exp( g.z * mz ) );
    g.l *= k; g.u *= k; g.px *= k; g.py *= k; g.z *= kz;
    if ( this._glideSpeed( g ) < GLIDE.stop ) this._glide = null;
    return true;
  }
  // How far (CSS px, about) the damping's rest still takes the corner of the picture: of a turn, of a sideways move.
  _leftPx() {
    const c = this.controls, d = c._sphericalDelta;
    const px = 2 * this.camera.position.distanceTo( c.target ) * Math.tan( this.camera.fov * PI / 360 ) / this.height; // (metres, at the target)
    return Math.hypot( d.theta, d.phi ) * Math.hypot( this.width, this.height ) / 2 + c._panOffset.length() / px;
  }
  // the view still turns or moves so that it is seen: a flight, a glide, the end of a turn (the parts' own moves do not
  // count: see moving)
  get _gliding() { return !! ( this.tween || this._glide || this._leftPx() > SEEN_PX ); }
  // The end of a turn. The damping takes the same share of the rest every frame, so the rest never ends. The controls call
  // too small a step a standstill, so the view waited for its sharp frame, found there that the small steps had added up,
  // moved again and waited again: a pixel's creep three times over, and the rest half a second late. So the last few
  // pixels, once nothing adds to them, are covered in a fixed time, slowing as evenly as before, and nothing is left.
  // Sets this frame's damping; true while there is a rest after it.
  _land( dt ) {
    const c = this.controls, d = c._sphericalDelta, o = c._panOffset, L = this._landing;
    if ( ! d.theta && ! d.phi && ! o.x && ! o.y && ! o.z ) { L.ms = 0; return false; }
    // (added to since the last frame: by a finger, the glide)
    if ( d.theta !== L.theta || d.phi !== L.phi || ! o.equals( L.pan ) ) L.ms = 0;
    else if ( ! L.ms && this._leftPx() <= LAND_PX ) L.ms = LAND_MS;
    if ( ! L.ms ) return true;
    const k = Math.max( 0, L.ms - dt ) / L.ms;
    c.dampingFactor = 1 - k * k;
    L.ms = Math.max( 0, L.ms - dt );
    return L.ms > 0;
  }

  // view: nothing but the view has changed (js/together.js then need not ask every part anew)
  requestRender( moving = false, view = false ) {
    if ( ! view && this.together ) this.together.news = true;
    if ( moving ) this._moving = true;
    if ( this.testing || this._raf ) return;
    this._askedAt = performance.now();
    this._raf = requestAnimationFrame( this._frame );
    // some hosts (headless browsers with virtual time) stall animation frames: draw anyway
    clearTimeout( this._rafGuard );
    this._rafGuard = setTimeout( () => {
      if ( this._raf && ! document.hidden ) { cancelAnimationFrame( this._raf ); this.rafStalls = ( this.rafStalls || 0 ) + 1; this._frame(); }
    }, 250 );
  }

  // How long (ms) one turn of other work on the page may take right after a drawn frame while the model moves, so that the
  // next frame is on time: a third of what the page's own work leaves of a frame at 60 a second, at least 3. 0: too little
  // for any (a step of such work takes 3 to 4, now and then 6), so none after this frame. The time is counted in a frame at
  // 60 also where the last one took longer: frames that come at 30 a second because of such work looked half empty, and
  // that work kept them there. One such turn per drawn frame (_afterDrawn).
  _spareMs() {
    const left = Math.min( 16.7, this._gapMs ) - this._workMs;
    return left < 5 ? 0 : Math.max( 3, left / 3 );
  }

  _frame = ( ts ) => {
    this._raf = 0;
    clearTimeout( this._rafGuard );
    // drawn back to back with the moving frame before it (see FpsMeter): asked for while that
    // one was being drawn, or within about one screen refresh after it was finished
    const follows = this._wasMoving && this.fpsMeter.follows( this._askedAt - this._endAt, ts, this._endAt );
    const wasMoving = this._wasMoving;
    this._wasMoving = false;
    if ( this.suspended || this.testing || ! this.level || this._still ) { this.fpsMeter.settle(); return; }
    this.together.seen.comes();   // (what waits for the chip comes before anything is asked of it)
    const now = performance.now();
    // The glide after a drag lasts a fixed time, not a fixed number of frames: the damping of a
    // frame is what 0.14 per frame at 60 frames a second takes in the time since the frame before
    // (on a slow page a frame-counted glide went on for seconds, and nothing waiting for rest
    // could run). The first frame after a rest counts as one at 60 a second, as before.
    const t = ts || now;
    const sinceFrame = wasMoving && this._frameAt ? t - this._frameAt : 0; // (as measured: for the moving picture's steps)
    const dt = wasMoving && this._frameAt ? Math.min( 250, Math.max( 4, t - this._frameAt ) ) : 16.7;
    this._frameAt = t;
    this.controls.dampingFactor = 1 - Math.pow( 0.86, dt / 16.7 );
    let again = false;
    let moving = this._moving;
    this._moving = false;
    if ( this.tween ) { this._glide = null; again = this._stepTween( now ) || again; moving = true; }
    else {
      if ( this._glide && this._stepGlide( dt ) ) { again = true; moving = true; }
      const rest = this._land( dt );
      if ( this.controls.update() || rest ) { again = true; moving = true; }
      this._landing.theta = this.controls._sphericalDelta.theta; this._landing.phi = this.controls._sphericalDelta.phi; this._landing.pan.copy( this.controls._panOffset );
    }
    if ( ! this.tween && this._stepPivot( dt ) ) { again = true; moving = true; }
    if ( this._stepOffset( now ) ) { again = true; moving = true; }
    if ( this._ap.anim ) { again = this._stepApart( now ) || again; moving = this.together.news = true; }
    // the selection's pulse: drawn sharp (not a movement)
    const pulsing = !! this._pulse && this._stepPulse( now );
    if ( moving ) {
      clearTimeout( this._restTimer );
      this._restTimer = setTimeout( () => { this._restTimer = 0; this.requestRender(); }, 150 );
    }
    // Which ladder of the moving picture this frame belongs to. A Play makes a new set of its parts at every pose
    // (MuscleMotion.set: viewer._motionParts): a frame that finds a new one, or found one a moment ago, is a
    // Play's frame, and the page's own work for it is the engine's. (A Play that stands still, turned by hand, is
    // plain turning; the moment's grace keeps the two from taking turns frame by frame, each with its own size.)
    const pose = this._motionParts || null;
    if ( pose && pose !== this._poseSeen ) this._poseAt = now;
    this._poseSeen = pose;
    if ( moving ) this._dynKind = pose && now - this._poseAt < 300 ? 'play' : 'turn';
    if ( moving && wasMoving && follows ) this._dynFrame( sinceFrame );
    this._dyn = this.moveSize[ this._dynKind ].step;
    const ratio = this.forcedRatio || ( ( moving || this._restTimer ) ? this.lowRatio : this.highRatio );
    this.setRatioNow( ratio );
    this.together.onTheMove = moving || !! this._restTimer; // (the finished picture is made of the full lists)
    if ( moving || this._restTimer || pulsing || this._fingers.size ) this.renderNow();
    else this.ahead.drawWith( () => this.renderNow() );
    this.together.onTheMove = false;
    if ( again ) this.requestRender( true, true );
    else if ( pulsing ) this.requestRender();
    this._wasMoving = moving;
    this._endAt = performance.now();
    this._gapMs = dt; this._workMs = this._endAt - now;
    // frame rate of motion, after the drawing, so that nothing here can cost a drawn frame;
    // nothing is counted while the context is lost (nothing is drawn then)
    const meter = this.fpsMeter;
    if ( this.contextLost > this.contextRestored ) meter.settle();
    else if ( moving ) meter.frame( ts, follows );
    else if ( this._restTimer ) meter.skip(); // an odd frame inside a movement (a colour change)
    else meter.settle(); // the sharp frame: the movement is over
    // a frame drawn at rest (the sharp frame after a movement included): work that waits for rest
    // (the pulse's frames: only the first one counts as the frame at rest, as one frame drawn for
    // a colour change did; the rest of them are quiet frames)
    if ( ! moving && ! this._restTimer && ! ( pulsing && this._pulse.rested ) ) {
      if ( pulsing ) this._pulse.rested = true;
      if ( this._keptTreesLater ) { this._keptTreesLater = false; this._keptTreesSoon(); }
      this.picture.ahead();
      this.together.seen.restSoon();
      this.emit( 'rest' );
      this._turnSoon();
      this._learnAtRest();
    }
  };

  // The pivot (pivotOnSelect): each frame the orbit's target and the camera move together (a
  // glide of the view, its direction and distance kept) a share of the way to the selected part's
  // centre (where it stands or will stand when spread), so turning goes round the part. After a
  // deselection the same glide takes the target back to the middle of the model, once. Nothing
  // while a flight runs (the flight sets the target; the glide finishes the centring after it).
  // the point turned round for the selected part: its centre, or the middle of its framed place
  // (view.partBox: a part spread over several pieces), worked out once per part
  _pivotPoint( id ) {
    if ( ! this.section.partBox?.[ id ] ) return this.partCenter( id );
    if ( this._pbPivot?.id !== id ) this._pbPivot = { id, at: this.fitSphere( id )?.target || null };
    return this._pbPivot.at ? this._pbPivot.at.clone() : this.partCenter( id );
  }

  _stepPivot( dt ) {
    if ( ! this.pivotOnSelect ) { this._pivotBack = false; return false; }
    const id = this.selected, p = id && this.parts.get( id );
    if ( id && this._pivotHold === id ) return false; // moved sideways by her: left where she put it
    let want = null;
    if ( p && p.mesh && ! p.hidden && this.stressCount === 1 ) { want = this._pivotPoint( id ); this._pivotBack = true; }
    else if ( ! id && this._pivotBack ) want = this.center.clone().applyMatrix4( this.root.matrixWorld );
    if ( ! want ) return false;
    const target = this.controls.target, d = want.sub( target ), far = d.length();
    if ( far < 1e-5 ) { if ( ! id ) this._pivotBack = false; return false; }
    // about 90 % of the way in a quarter of a second, whatever the frame rate; the last tenth of a
    // millimetre at once
    const k = far < 1e-4 ? 1 : 1 - Math.pow( 0.1, dt / 250 );
    d.multiplyScalar( k );
    target.add( d );
    this.camera.position.add( d ); // the same step for both: the camera's direction is kept as it is
    if ( this._held ) this._held.target.add( d ); // (the glide's own step is not a sideways move of hers)
    return true;
  }

  // (those of a picture; the ones of the picture before when only the view has changed since)
  _meshes( together ) {
    const order = this._order = together ? together.order : null;
    if ( ! order || order !== this._meshesOf ) { this._meshesOf = order; this._meshesNow = this._surfaces(); }
    return this._meshesNow;
  }

  // every surface mesh drawn: the parts', and their copies (see setStress)
  _surfaces() {
    const out = [];
    for ( const p of this.parts.values() ) if ( p.mesh ) out.push( p.mesh );
    for ( const g of this.stressGroups ) for ( const m of g.children ) if ( m.userData.idMat ) out.push( m );
    return out;
  }

  // the outlines' map of the parts alone, as the next frame would draw it (js/selftime.js times it)
  mapNow() { this.ink.prepass( this._surfaces(), this._begin() ); }

  // the parts that are drawn together, sorted for this frame (js/together.js); null: every part on its own (and then each
  // with its own points, also those that a Play bends: js/muscle_motion.js _light)
  _begin( hulls = false ) {
    if ( this.together.begin( this.camera, hulls ) ) return this.together;
    this._motionFresh?.();
    return null;
  }

  renderNow() {
    if ( this._viewName ) this._checkViewName();
    this.camera.updateProjectionMatrix();
    shared.uPx.value = this.renderer.getPixelRatio(); // suture lines keep their CSS width
    const t0 = performance.now(), ink = this.ink;
    let inkOn = false;
    try { inkOn = this._draw(); } finally { this.picture.end(); this._order = null; }
    this.lastRenderMs = performance.now() - t0;
    const info = this.renderer.info.render;
    // (the off-screen picture of the ink outlines counts: it is drawn for every frame)
    this.lastInfo = { calls: info.calls + ( inkOn ? ink.lastCalls : 0 ), triangles: info.triangles + ( inkOn ? ink.lastTriangles : 0 ) };
    this.together.seen.goesOn();
    this.frameCount ++;
    this.emit( 'frame' );
    if ( ! this.firstFrameAt ) {
      this.firstFrameAt = performance.now();
      this.emit( 'firstframe', this.firstFrameAt );
      // the refresh is learned once the start work is over (see _learnOnce); this timer is only
      // for a page whose bounds trees are never built (it waits while they are being built)
      let waits = 0;
      const later = () => {
        if ( this._treesBuilding && ++ waits < 4 ) this._learnTimer = setTimeout( later, 5000 );
        else this._learnOnce( 'timer' );
      };
      this._learnTimer = setTimeout( later, 5000 );
    }
    if ( this._needTrees ) this.buildTreesSoon();
    if ( this.afterRender ) { const f = this.afterRender; this.afterRender = null; f(); }
    if ( this._drawnQ?.length ) { const q = this._drawnQ; this._drawnQ = []; this._inTurn( q ); }
  }

  // the picture itself; returns whether the ink outlines are in it
  _draw() {
    const renderer = this.renderer;
    // the ink outlines: the parts' off-screen picture first; the hulls only when the ink is off
    const ink = this.ink, ghost = this._ghosted();
    let inkOn = ink.active;
    let together = this._begin( ! inkOn );
    // (while the model moves: the parts go into both pictures at once, js/once.js)
    const once = inkOn && this.once.begins( together );
    if ( ! once ) this.picture.begin();
    if ( inkOn ) {
      try { ink.prepass( this._meshes( together ), together, once ? ( map ) => this.once.parts( together, map ) : null ); }
      catch ( e ) {
        if ( once ) { this.once.fail( e ); return this._draw(); }
        ink.failed = true; inkOn = false; console.error( 'ink outlines failed, using the hull outlines: ' + ( e && e.message ) );
        together = this._begin( true );
      }
    }
    if ( together?.onTheMove && ! together.sparing ) together.seen.moving( together, this.camera );   // (now and then: which parts are seen)
    const drawScene = () => { if ( once ) together.forRest( () => renderer.render( this.scene, this.camera ) ); else if ( together ) together.forPicture( () => renderer.render( this.scene, this.camera ) ); else renderer.render( this.scene, this.camera ); };
    ink.mesh.visible = inkOn && ! this._noInkPass; // (_noInkPass: js/selftime.js times a frame without the pass)
    this.camera.layers.set( 0 );
    if ( ! inkOn ) this.camera.layers.enable( HULL_LAYER );
    const autoClear = renderer.autoClear;
    if ( once ) renderer.autoClear = false;
    try {
      if ( ghost ) { renderer.render( this.ghostScene, this.camera ); renderer.autoClear = false; }   // (behind the parts, before or after them)
      drawScene();
    } finally { renderer.autoClear = autoClear; }
    return inkOn;
  }
  // is the comparison drawn behind the model?
  _ghosted() { return this.ghostOn && !! this.ghostScene && ! this._motionGhostOff && this._shownCount > 1 && ! this.keeping && this.stressCount === 1; }

  // Learning the screen's refresh. At the first frame the page is at its busiest (the bounds
  // trees are built in slices right after it), and on a slow processor empty frames then come
  // every second refresh, so twice the real interval was learned (and with it the governor's lines
  // for a screen of half the rate); in a drag the frames are the drag's own. So the refresh is
  // learned only from EMPTY frames at rest: a sample is eight animation frames in a row during
  // which nothing moves, nothing is drawn and no model file is parsed and no bounds trees are
  // built. The first sample is armed when the bounds trees of the first level are built (from
  // 'trees'), or by the timer of renderNow when they never are ('timer'); it starts then if the
  // page is at rest, else at the next rest. Start work the viewer cannot see can still make one
  // sample two or three times too long, so one sample is not believed: the shortest completed
  // sample is kept as the candidate, and a value is learned only when a later sample agrees with
  // it within 10 % (the shorter of the two). Until then the page works with the start value of
  // 60 a second. The next sample does not start right after the one that completed (the busy
  // stretch may still run) but at the next frame drawn at rest, at the end of busy work, or by
  // one one-off timer 1.5 s later (it starts nothing while the model moves or work runs; the
  // next rest or the end of the work does). Once a value is learned, a later sample replaces it
  // only when it is shorter (busy work can only make empty frames late, never early), and later
  // samples start only at later rests. At most 4 completed samples and 12 counted starts per
  // visit: a sample thrown away only because a frame was drawn at rest is not counted (only a
  // frame drawn at rest can start a sample, and a sample draws nothing, so this cannot keep
  // itself going). After the last one nothing of this runs any more; no timer is left once a
  // value is learned or the limits are reached.
  _learnOnce( from ) {
    if ( this._learnFrom ) return;
    this._learnFrom = from;
    clearTimeout( this._learnTimer );
    this._learn.want = true;
    this._learnTry();
  }

  // the visit's samples are used up
  _learnSpent( L ) { return L.done >= 4 || L.started >= 12; }

  // the one-off timer after a sample that left nothing learned (see _learnOnce)
  _learnWake( L ) {
    L.timer = 0;
    if ( this._learn === L ) this._learnTry();
  }

  // A frame was drawn at rest (see _frame): a sample is owed.
  _learnAtRest() {
    const L = this._learn;
    if ( ! this._learnFrom || L.sampling || this._learnSpent( L ) ) return;
    L.want = true;
    this._learnTry();
  }

  // a model file is being parsed or bounds trees are being built: empty frames come late then
  _learnBusy() { return !! ( this._parsing || this._treesBuilding || this._keptTrees ); }

  // Starts the sample that is owed, when the page is at rest and not busy; otherwise the next
  // frame drawn at rest, or the end of the busy work, comes back here.
  _learnTry() {
    const L = this._learn;
    if ( ! this._learnFrom || ! L.want || L.sampling || this._learnSpent( L ) ) return;
    if ( this.moving || this._learnBusy() ) return;
    clearTimeout( L.timer );
    L.timer = 0;
    L.want = false;
    L.started ++;
    L.sampling = true;
    this._learnPeriod();
  }

  // One sample: eight empty animation frames; the median of their seven intervals. Thrown away
  // (not counted as done, nothing of it used) when a frame is drawn, a movement starts or busy
  // work begins while it is taken.
  _learnPeriod() {
    const L = this._learn, f0 = this.frameCount;
    const times = [];
    const step = ( t ) => {
      if ( this.frameCount !== f0 || this.moving || this._learnBusy() ) {
        L.sampling = false;
        L.thrown = ( L.thrown || 0 ) + 1;
        // thrown only by a frame drawn at rest: that start is not counted (see _learnOnce)
        if ( ! this.moving && ! this._learnBusy() ) L.started --;
        L.want = true;
        this._learnTry();
        return;
      }
      times.push( t );
      if ( times.length < 8 ) { requestAnimationFrame( step ); return; }
      L.sampling = false;
      L.done ++;
      const d = [];
      for ( let i = 1; i < times.length; i ++ ) d.push( times[ i ] - times[ i - 1 ] );
      const med = median( d ), m = this.fpsMeter;
      L.last = med;
      if ( m.learned ) {
        if ( med < m.refresh ) m.learn( med );
      } else if ( L.cand != null && Math.abs( med - L.cand ) <= 0.1 * Math.max( med, L.cand ) && m.learn( Math.min( med, L.cand ) ) ) {
        L.cand = null;
      } else {
        // not believed yet: the shortest so far waits for a sample that agrees
        L.cand = L.cand == null ? med : Math.min( L.cand, med );
        L.want = true;
        if ( ! this._learnSpent( L ) && ! L.timer ) L.timer = setTimeout( () => this._learnWake( L ), 1500 );
      }
      if ( m.learned || this._learnSpent( L ) ) {
        clearTimeout( L.timer );
        L.timer = 0;
        if ( ! m.learned ) L.want = false;
      }
    };
    requestAnimationFrame( step );
  }

  // Turn the camera about the skull's vertical axis through the target (speed test).
  spin( angle ) {
    const c = this.controls;
    const off = this.camera.position.clone().sub( c.target ).applyAxisAngle( this.camera.up, angle );
    this.camera.position.copy( c.target ).add( off );
    this.camera.lookAt( c.target );
  }

  // The viewer's own picture is drawn with r pixels to a point of the page. The canvas keeps the size of the sharp picture
  // meanwhile (js/picture.js). anew: the view has another size.
  setRatioNow( r, anew = false ) {
    const R = this.renderer, most = Math.max( this.highRatio, r );
    this.picture.alone( () => {
      if ( R.getPixelRatio() !== r ) R.setPixelRatio( r );
      if ( anew ) R.setSize( this.width, this.height, false );
    }, Math.floor( this.width * most ), Math.floor( this.height * most ) );
  }

  gpuString() {
    const gl = this.renderer.getContext();
    try {
      const ext = gl.getExtension( 'WEBGL_debug_renderer_info' );
      if ( ext ) return gl.getParameter( ext.UNMASKED_RENDERER_WEBGL );
    } catch ( e ) { /* not revealed */ }
    return gl.getParameter( gl.RENDERER ) || 'not revealed';
  }
}

// (2026-12-22) the mirror image of a geometry (left for right): its own points and normals the other way round in x, and
// every triangle turned round so that its front stays its front
function mirrorGeometry( g ) {
  const o = new THREE.BufferGeometry();
  for ( const k in g.attributes ) {
    const from = g.attributes[ k ];
    // (what is the same on both sides, shades and colours, is there once in memory)
    if ( ! [ 'position', 'normal', 'snormal' ].includes( k ) ) { o.setAttribute( k, from.isInterleavedBufferAttribute ? from.clone() : new THREE.BufferAttribute( from.array, from.itemSize, from.normalized ) ); continue; }
    const a = from.clone();
    // (from its shape at rest: a movement or the spread may be bending it just now, js/follow.js)
    if ( k === 'position' ) a.array.set( restOf( g ) );
    if ( k === 'normal' && g.userData.bent && g.userData.atRest?.nrm ) a.array.set( g.userData.atRest.nrm );
    for ( let i = 0; i < a.count; i ++ ) a.setX( i, - a.getX( i ) );
    o.setAttribute( k, a );
  }
  const ix = g.index ? g.index.array.slice() : Uint32Array.from( { length: g.getAttribute( 'position' ).count }, ( _, i ) => i );
  for ( let i = 0; i < ix.length; i += 3 ) { const t = ix[ i + 1 ]; ix[ i + 1 ] = ix[ i + 2 ]; ix[ i + 2 ] = t; }
  o.setIndex( new THREE.BufferAttribute( ix, 1 ) );
  if ( g.userData.follow ) o.userData.follow = mirrorShares( g.userData.follow );
  o.computeBoundingBox(); o.computeBoundingSphere();
  return o;
}

// The baked attributes come from GLTFLoader as '_snormal' and '_aux' (glTF custom
// attributes, lower-cased); they are renamed (no copy) to plain shader names. COLOR_0
// ('color', grey AO) stays for the fallback toon material. Nothing is computed per vertex.
function prepGeometry( g ) {
  takeShares( g );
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
