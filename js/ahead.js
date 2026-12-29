// The graphics chip's programs, made before anything needs them.
//
// A program is made when something is drawn with it for the first time, and the page stands still for that: Safari on an
// iPad links it on the spot and builds the rest at that first draw, for the very blending and point layout of it
// (bugs.webkit.org 251514). The marks of a pick and the paint of its landmarks were first drawn by the first tap of a
// visit, the moment that must not wait; the program of the drawn lines went with the last line on screen and was made
// again at the next pick of a bone that has some (32 of the skull's 57 parts).
//
// So each is drawn once ahead: one triangle of no size, behind the camera, which no pixel sees. Always in a frame at
// rest with no finger down, one program a frame; the frames that an opening draws anyway do for most of them, and
// where none comes one is asked for. A material given here stays, and its program with it.
//
// The picture of a movement has a memory of another kind (one sample a point: js/once.js), and the chip builds a program anew
// for that: what is drawn over the parts is drawn once into that one too.
import * as THREE from 'three';
import { asRuns } from './together.js';

const SOON_MS = 150;   // no frame came by itself for so long: one is asked for (some thirty programs: all there 5 s after opening, on a Mac; with 500 it took 12)
const BEHIND = 50;     // metres

export class DrawnAhead {

  constructor( viewer ) {
    this.viewer = viewer;
    this.left = [];    // { material, points, later, layer, runs, once; moves: drawn into the picture of a movement too }: still to be drawn
    this.done = [];
    this.timer = 0;
  }

  // material: the one something will be drawn with, or one just like it; points: what each point of that thing has
  // besides its place ( name: how many numbers, or [ kind of array, how many, normalized, 'each': one for the whole
  // triangle, as each line has ] ), or none given: the points of a part; later: nothing a first tap needs;
  // layer: the picture it is for (0: what one sees; the outlines' map: edge-ink.js ID_LAYER); runs: it draws parts
  // together (js/together.js), which three.js makes a program of its own for; once: for a picture that takes the outlines'
  // map along (js/once.js, which calls it so)
  add( material, points = null, later = false, { layer = 0, runs = false, once = '' } = {} ) {
    this.left.push( { material, points, later, layer, runs, once } );
    this.left.sort( ( a, b ) => a.later - b.later );
    this._soon();
  }

  // the chip has lost all it had: from the start again
  again() {
    this.left.push( ...this.done.splice( 0 ) );
    for ( const job of this.left ) job.moves = false;
    this.left.sort( ( a, b ) => a.later - b.later );
    this._soon();
  }

  // A frame at rest with the next one of them in it (draw: the frame)
  drawWith( draw ) {
    const next = this.left[ 0 ], job = next || this._still(), geometry = job && this._triangle( job.points );
    if ( ! geometry ) { draw(); return; } // (none left, or no part is there yet)
    if ( next ) { this.left.shift(); this.done.push( job ); }
    const { camera, scene, once } = this.viewer, mesh = new THREE.Mesh( geometry, job.material );
    camera.updateMatrixWorld();
    const e = camera.matrixWorld.elements; // (its third column looks backwards, the fourth is its place)
    mesh.matrix.makeTranslation( e[ 12 ] + e[ 8 ] * BEHIND, e[ 13 ] + e[ 9 ] * BEHIND, e[ 14 ] + e[ 10 ] * BEHIND );
    mesh.matrixAutoUpdate = false;
    mesh.matrixWorldNeedsUpdate = true;
    mesh.frustumCulled = false;
    mesh.raycast = () => {};
    mesh.layers.set( job.layer );
    if ( job.runs ) { asRuns( mesh, 1 ); mesh._multiDrawCounts[ 0 ] = 3; mesh._multiDrawCount = 1; }
    mesh.matrixWorld.copy( mesh.matrix );
    if ( next && ! job.once ) scene.add( mesh );
    try {
      draw();
      mesh.removeFromParent();
      if ( job.once || job.layer === 0 && once.can ) { job.moves = true; once.warm( mesh, job.once ); }   // (after the picture that stays)
    } finally { mesh.removeFromParent(); geometry.dispose(); this._soon(); }
  }
  // one that the picture of a movement has not had yet (its memory was not there then)
  _still() { return this.viewer.once.can ? this.done.find( ( job ) => ! job.moves && ! job.once && job.layer === 0 ) : undefined; }

  _soon() {
    clearTimeout( this.timer );
    if ( ! this.left.length && ! this._still() ) return;
    this.timer = setTimeout( () => {
      const v = this.viewer;
      if ( ! v.moving && ! v._fingers.size && ! document.hidden ) v.requestRender();
      this._soon();
    }, SOON_MS );
  }

  // One triangle whose points are laid out as those it stands for (a chip's program is made for one layout)
  _triangle( points ) {
    const like = [];
    if ( points ) for ( const [ name, n ] of Object.entries( { position: 3, ...points } ) ) like.push( Array.isArray( n ) ? [ name, ...n ] : [ name, Float32Array, n, false ] );
    else {
      const part = [ ...this.viewer.parts.values() ].find( ( p ) => p.mesh )?.mesh.geometry;
      if ( ! part ) return null;
      for ( const [ name, a ] of Object.entries( part.attributes ) ) like.push( [ name, a.array.constructor, a.itemSize, a.normalized ] );
    }
    const each = like.some( ( l ) => l[ 4 ] ), geometry = each ? new THREE.InstancedBufferGeometry() : new THREE.BufferGeometry();
    for ( const [ name, Kind, n, normalized, one ] of like ) geometry.setAttribute( name, one ? new THREE.InstancedBufferAttribute( new Kind( n ).fill( 1 ), n, normalized ) : new THREE.BufferAttribute( new Kind( 3 * n ).fill( 1 ), n, normalized ) );
    if ( each ) geometry.instanceCount = 1;
    geometry.boundingSphere = new THREE.Sphere();
    return geometry;
  }

}
