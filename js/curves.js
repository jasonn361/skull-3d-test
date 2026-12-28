// Drawn lines (the temporal and the nuchal lines of the skull): a thin tube through the way points of the
// landmark record (record.curve[ level ]: a list of polylines in the bone's own frame, metres, already snapped to
// the outer surface and lifted 0.4 mm along its normal by tools/lm_tables_skull_23.py). The tube is a child of
// the bone's mesh, so it follows a spread and a rail slide. The name and the pin of such a landmark sit on its
// middle (its region is only an invisible dot, see js/regions.js). Colour and selection as the regions: the
// landmark's own colour, a dark ink edge, the selected one inked black, the others paled while one is selected.
import * as THREE from 'three';
import { shared } from './cel-material.js';
import { FADES, nearness } from './far.js';

const RADIUS = 0.0009;       // 0.9 mm
const INK = 0.0015;          // the dark edge under it
const PICK = 0.0030;         // an invisible tube a finger can hit
const RADIAL = 6;
const PALE = new THREE.Color( '#EDE5D6' );
const noRaycast = () => {};
const _at = new THREE.Vector3();

const segmentsFor = ( curve ) => Math.max( 64, Math.min( 120, Math.round( curve.getLength() * 700 ) ) );

export class LandmarkCurves {

  // records: the landmark entries ( { id, part, curve } ); colourOf( id ): the landmark's colour
  constructor( viewer, records, colourOf ) {
    this.viewer = viewer;
    this.colourOf = colourOf;
    this.byId = new Map();
    for ( const record of records ) {
      if ( record.curve && viewer.parts.has( record.part ) ) this.byId.set( record.id, record );
    }
    this.shown = new Map();   // id -> { group, mat, ink, level, picks, marks, middle }
    this.display = { part: null, ids: [], selected: null, colours: null };
    this.ray = new THREE.Raycaster();
    // every line is drawn with one plain program, which went with the last line shown: this material keeps it
    if ( this.byId.size ) viewer.ahead?.add( new THREE.MeshBasicMaterial( { toneMapped: false, ...FADES } ), { normal: 3, uv: 2 } );
    viewer.on( 'level', () => this._rebuild() );
    const prev = viewer.scene.onBeforeRender;
    if ( this.byId.size ) viewer.scene.onBeforeRender = ( ...args ) => { prev.apply( viewer.scene, args ); this._fade( args[ 2 ] ); };
  }

  get size() { return this.byId.size; }

  setDisplay( { part, ids, selected, colours = null, lines = false } ) {
    this.display = { part, ids: part ? ids.filter( ( id ) => this.byId.get( id )?.part === part ) : [], selected, colours, lines };
    this._rebuild();
  }

  // (the lines step back while their muscle plays in red: js/feat_landmarks.js)
  setQuiet( on ) {
    if ( !! this.quiet === !! on ) return;
    this.quiet = !! on;
    this.viewer.requestRender?.();
  }

  // before a picture is drawn: from far off the lines go (js/far.js), but for the picked landmark's and where they are asked for (lines)
  _fade( camera ) {
    for ( const [ id, item ] of this.shown ) {
      const near = id === this.display.selected || this.display.lines ? 1 : nearness( camera, _at.copy( item.middle ).applyMatrix4( item.group.matrixWorld ), shared.uViewport.value.y );
      item.group.visible = ! this.quiet && near > 0;
      item.mat.opacity = item.ink.opacity = near;
    }
  }

  _clear() {
    for ( const item of this.shown.values() ) {
      item.group.removeFromParent();
      item.group.traverse( ( o ) => o.geometry?.dispose() );
      item.mat.dispose();
      item.ink.dispose();
    }
    this.shown.clear();
  }

  _rebuild() {
    this._clear();
    const { part, ids } = this.display;
    const mesh = part && this.viewer.parts.get( part )?.mesh;
    if ( ! mesh || ! ids.length ) { this.viewer.requestRender?.(); return; }
    const level = this.viewer.level ? this.viewer.levelOf( part ) : 'full';
    for ( const id of ids ) {
      const record = this.byId.get( id );
      if ( ! record ) continue;
      const lines = record.curve[ level ] || record.curve.full;
      const group = new THREE.Group();
      group.name = 'landmark curve ' + id;
      const mat = new THREE.MeshBasicMaterial( { toneMapped: false, ...FADES } );
      const ink = new THREE.MeshBasicMaterial( { toneMapped: false, depthWrite: false, ...FADES } );   // drawn first and writing no depth: a dark rim round the tube, not a lid over it
      const picks = [], marks = [];
      for ( const line of lines ) {
        const curve = new THREE.CatmullRomCurve3( line.map( ( p ) => new THREE.Vector3( p[ 0 ], p[ 1 ], p[ 2 ] ) ), !! record.closed, 'centripetal' );
        const r = record.curve_r || RADIUS, r2 = r * INK / RADIUS;   // a record may ask for a thinner tube (the teeth: 0.4 mm)
        const n = segmentsFor( curve );
        const inkMesh = new THREE.Mesh( new THREE.TubeGeometry( curve, n, r2, RADIAL, !! record.closed ), ink );
        const tube = new THREE.Mesh( new THREE.TubeGeometry( curve, n, r, RADIAL, !! record.closed ), mat );
        inkMesh.renderOrder = 7; tube.renderOrder = 8;
        marks.push( { ink: inkMesh, tube } );
        inkMesh.raycast = noRaycast; tube.raycast = noRaycast;
        const pick = new THREE.Mesh( new THREE.TubeGeometry( curve, Math.round( n / 2 ), Math.max( PICK * r / RADIUS, 0.0015 ), 4, !! record.closed ), mat );
        pick.visible = false;
        pick.userData.curveId = id;
        picks.push( pick );
        group.add( inkMesh, tube, pick );
      }
      group.userData.landmarkCurve = id;
      mesh.add( group );
      this.shown.set( id, { group, mat, ink, level, picks, marks, middle: new THREE.Vector3().fromArray( lines[ 0 ][ lines[ 0 ].length >> 1 ] ) } );
    }
    this._paint();
    this.viewer.requestRender?.();
  }

  _paint() {
    const { selected, colours } = this.display;
    const c = new THREE.Color();
    for ( const [ id, item ] of this.shown ) {
      c.set( colours?.get( id ) || this.colourOf( id ) || '#cccccc' );
      const sel = id === selected;
      if ( selected ) {
        if ( sel ) c.lerp( new THREE.Color( 1, 1, 1 ), 0.1 ); else c.lerp( PALE, 0.4 );
      }
      for ( const m of item.marks ) { m.ink.renderOrder = sel ? 10 : 7; m.tube.renderOrder = sel ? 11 : 8; }   // the selected curve over the other curves and over the regions
      item.mat.color.copy( c );
      item.ink.color.copy( sel ? new THREE.Color( 0.015, 0.012, 0.02 ) : c.clone().multiplyScalar( 0.5 ) );
    }
  }

  // the curve under a client point (nearer than the bone there), or null
  hit( x, y ) {
    const picks = [];
    for ( const item of this.shown.values() ) if ( item.group.visible ) picks.push( ...item.picks );
    if ( ! picks.length ) return null;
    const viewer = this.viewer;
    const rect = viewer.canvas.getBoundingClientRect();
    const ndc = new THREE.Vector2( ( x - rect.left ) / rect.width * 2 - 1, - ( y - rect.top ) / rect.height * 2 + 1 );
    this.ray.near = 0; this.ray.far = Infinity;
    this.ray.setFromCamera( ndc, viewer.camera );
    for ( const p of picks ) p.parent.updateWorldMatrix( true, true );
    const own = this.ray.intersectObjects( picks, false )[ 0 ];
    if ( ! own ) return null;
    const bone = this.ray.intersectObjects( viewer.pickables(), false )[ 0 ];
    return ! bone || own.distance <= bone.distance + 0.004 ? own.object.userData.curveId : null;
  }
}
