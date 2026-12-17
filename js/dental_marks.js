// The tooth numbering and occlusion cards on the model (2026-12-17; thread "Add tooth numbering and occlusion
// cards"). Person's rule (2026-12-16): anything a card refers to shows on the model. When one of these cards is
// open (topic cards of the Teeth region: content/skull/cards.json "topic": true), this paints what it is about:
// - tooth numbering: every tooth coloured by its quadrant with its number on it, in the system chosen on the
//   card (FDI, Universal or Palmer);
// - occlusion: the two arches in two colours, the FDI numbers;
// - the curve of Spee and the curve of Wilson: a line through the model's own cusp tips (lower arch);
// - Angle's classes: the upper first molar's mesiobuccal cusp and the lower first molar's buccal groove,
//   both sides, joined by a short line;
// - overjet and overbite: the horizontal and the vertical overlap of the central incisors, drawn as on the model.
// The points come from models/skull/occlusion_marks.json (tools/teeth_occlusion/build.py), in each part's own
// frame, so the lines are children of the part's mesh and follow a spread and a rail slide. Closing the card
// takes everything away again (tints, focus, lines, numbers). Nothing is shown during a review or a test (the
// card cannot open then: main.js openGroupCard).
import * as THREE from 'three';
import { getLang, nameOf } from './i18n.js';

const SYSTEMS = [ 'fdi', 'universal', 'palmer' ];
const SYSTEM_NAMES = { fdi: 'FDI', universal: 'Universal', palmer: 'Palmer' };
const CHOOSER_LABEL = { vi: 'Hiện số răng theo', en: 'Show tooth numbers in' };
const ARCH_COLOURS = { upper: '#4F8FE0', lower: '#3FAE7A' };
const LINE = '#D9480F';
const RADIUS = 0.00035, THIN = 0.00022, DOT = 0.0006;
const noRaycast = () => {};

export class DentalMarks {

  constructor( app, data ) {
    this.app = app;
    this.viewer = app.viewer;
    this.data = data;
    this.cardId = null;
    this.system = 'fdi';
    this.objects = [];
    this.labels = [];
    this.box = document.createElement( 'div' );
    this.box.className = 'dental-labels';
    this.box.setAttribute( 'aria-hidden', 'true' );
    this.viewer.canvas.parentElement.append( this.box );
    this.ray = new THREE.Raycaster();
    // the numbers follow every drawn frame; which are hidden behind other parts is looked at again now and then
    this.viewer.on( 'frame', () => {
      const now = performance.now();
      if ( this.labels.length && now - ( this.checked || 0 ) > 300 ) { this.checked = now; this._hideCovered(); } else this._place();
      clearTimeout( this.later );
      if ( this.labels.length ) this.later = setTimeout( () => { this.checked = performance.now(); this._hideCovered(); }, 150 );
    } );
    this.viewer.on( 'rest', () => this._hideCovered() );
    this.viewer.on( 'apart', () => this._sync() );
  }

  has( id ) { return !! this.data.cards[ id ]; }

  // the card shown now: a topic card id, or null (a part's card, another group's card, or none)
  show( id, panel ) {
    if ( id && ! this.has( id ) ) id = null;
    if ( id && panel ) this._chooser( id, panel );
    if ( id === this.cardId ) return;
    this._clear();
    this.cardId = id;
    if ( ! id ) return;
    const spec = this.data.cards[ id ];
    const v = this.viewer;
    if ( spec.tints === 'quadrants' ) v.setTints( new Map( Object.entries( this.data.teeth ).map( ( [ t, d ] ) => [ t, this.data.quadrant_colours[ d.q ] ] ) ) );
    else if ( spec.tints === 'arches' ) v.setTints( new Map( Object.entries( this.data.teeth ).map( ( [ t, d ] ) => [ t, ARCH_COLOURS[ d.q < '3' ? 'upper' : 'lower' ] ] ) ) );
    if ( spec.focus ) v.setFocus( spec.focus );
    if ( spec.close ) v.setCloseLook?.( spec.close );
    // on a narrow screen the parts list lies over the model: it closes, so what the card shows is seen
    if ( this.app.WIDE && ! matchMedia( this.app.WIDE ).matches ) this.app.setPartsOpen?.( false );
    this._lines( id );
    this._numberLabels();
    this._frame( spec );
    v.requestRender();
  }

  _clear() {
    for ( const o of this.objects ) {
      o.removeFromParent();
      o.traverse( ( x ) => { x.geometry?.dispose(); x.material?.dispose(); } );
    }
    this.objects = [];
    this.box.textContent = '';
    this.labels = [];
    if ( this.cardId ) {
      this.viewer.setTints( null );
      this.viewer.setFocus( null );
      this.viewer.setCloseLook?.( 0 );
      this.viewer.requestRender();
    }
  }

  // FDI | Universal | Palmer on the numbering card (the numbers on the model follow it)
  _chooser( id, panel ) {
    if ( this.data.cards[ id ].labels !== 'numbering' || panel.querySelector( '.dental-system' ) ) return;
    const lang = getLang();
    const row = document.createElement( 'div' );
    row.className = 'dental-system';
    row.setAttribute( 'role', 'group' );
    const label = document.createElement( 'span' );
    label.textContent = CHOOSER_LABEL[ lang ] || CHOOSER_LABEL.en;
    const seg = document.createElement( 'div' );
    seg.className = 'seg';
    row.append( label, seg );
    for ( const s of SYSTEMS ) {
      const b = document.createElement( 'button' );
      b.type = 'button';
      b.dataset.system = s;
      b.textContent = SYSTEM_NAMES[ s ];
      b.setAttribute( 'aria-pressed', String( s === this.system ) );
      b.addEventListener( 'click', () => {
        this.system = s;
        for ( const x of row.querySelectorAll( 'button' ) ) x.setAttribute( 'aria-pressed', String( x.dataset.system === s ) );
        this._numberLabels();
        this.viewer.requestRender();
      } );
      seg.append( b );
    }
    panel.prepend( row );
  }

  _numberLabels() {
    for ( const l of this.labels.filter( ( x ) => x.number ) ) l.el.remove();
    this.labels = this.labels.filter( ( x ) => ! x.number );
    const spec = this.data.cards[ this.cardId ];
    if ( ! spec?.labels ) return;
    const system = spec.labels === 'numbering' ? this.system : 'fdi';
    for ( const [ t, d ] of Object.entries( this.data.teeth ) ) {
      const lift = new THREE.Vector3().fromArray( d.n ).multiplyScalar( 0.0015 );
      this._label( t, new THREE.Vector3().fromArray( d.p ).add( lift ), d[ system ], 'dental-num q' + d.q, true );
    }
    this._place();
    this._hideCovered();
  }

  _label( part, local, text, cls, number = false, anchor = null, dot = null ) {
    const el = document.createElement( 'span' );
    el.className = cls + ( anchor ? ' at-' + anchor : '' );
    el.textContent = text;
    this.box.append( el );
    const item = { part, local, el, number, covered: false, dot };
    this.labels.push( item );
    return item;
  }

  _lines( id ) {
    const lang = getLang();
    const name = nameOf( this.app.sectionCard?.content?.cards.get( id )?.names );
    for ( const c of this.data.curves.filter( ( x ) => x.card === id ) ) {
      const mesh = this.viewer.parts.get( c.part )?.mesh;
      if ( ! mesh ) continue;
      const pts = c.points.map( ( p ) => new THREE.Vector3().fromArray( p ) );
      const group = new THREE.Group();
      group.name = 'dental mark ' + c.id;
      const mat = new THREE.MeshBasicMaterial( { color: LINE, toneMapped: false, depthTest: false, depthWrite: false, transparent: true } );
      const curve = pts.length > 2 ? new THREE.CatmullRomCurve3( pts, false, 'centripetal' ) : new THREE.LineCurve3( pts[ 0 ], pts[ 1 ] );
      const r = c.thin || c.ticks ? THIN : RADIUS;
      const tube = new THREE.Mesh( new THREE.TubeGeometry( curve, Math.max( 8, pts.length * 16 ), r, 6, false ), mat );
      tube.renderOrder = 30;
      tube.raycast = noRaycast;
      group.add( tube );
      if ( c.ticks ) {
        for ( const p of [ pts[ 0 ], pts[ pts.length - 1 ] ] ) {
          const end = new THREE.Mesh( new THREE.SphereGeometry( r * 1.7, 10, 8 ), mat.clone() );
          end.position.copy( p ); end.renderOrder = 30; end.raycast = noRaycast;
          group.add( end );
        }
      }
      mesh.add( group );
      this.objects.push( group );
      // the curve's own name at its middle (the Angle lines are named by their two ends)
      if ( ! c.thin && name && ( c.id.endsWith( '_r' ) || c.id === 'wilson' || c.id.endsWith( '_1' ) ) ) {
        this._label( c.part, curve.getPoint( 0.5 ), name.charAt( 0 ).toUpperCase() + name.slice( 1 ), 'dental-name', false, c.anchor );
      }
    }
    for ( const d of this.data.dots.filter( ( x ) => x.card === id ) ) {
      const mesh = this.viewer.parts.get( d.part )?.mesh;
      if ( ! mesh ) continue;
      const dot = new THREE.Mesh( new THREE.SphereGeometry( DOT, 14, 10 ),
        new THREE.MeshBasicMaterial( { color: d.colour, toneMapped: false, depthTest: false, depthWrite: false, transparent: true } ) );
      dot.position.fromArray( d.p );
      dot.renderOrder = 31;
      dot.raycast = noRaycast;
      mesh.add( dot );
      this.objects.push( dot );
      this._label( d.part, new THREE.Vector3().fromArray( d.p ), d.label[ lang ] || d.label.en, 'dental-name', false, d.anchor, dot );
    }
    this._sync();
  }

  // the incisor overlaps and the Angle line join two jaws: not drawn while the parts are spread apart
  _sync() {
    const apart = !! this.viewer._ap?.on;
    for ( const o of this.objects ) o.visible = ! apart;
    this.apart = apart;
    this._place();
    this.viewer.requestRender();
  }

  _frame( spec ) {
    const v = this.viewer;
    const view = v.section?.views?.[ spec.view ];
    if ( ! view || typeof v.fitOutline !== 'function' ) return;
    // a small thing (the incisor overlaps, the molar cusp and groove): the box round its points, else the parts
    const chunks = spec.box ? [ this._box( spec.box, spec.margin || 0.005 ) ] : spec.frame.map( ( id ) => v._partPoints?.( id ) ).filter( Boolean );
    if ( ! chunks.length ) return;
    const points = new Float32Array( chunks.reduce( ( n, c ) => n + c.length, 0 ) );
    let at = 0;
    for ( const c of chunks ) { points.set( c, at ); at += c.length; }
    const theta = v._viewTheta ? v._viewTheta( view ) : view.theta;
    const fit = v.fitOutline( theta, view.phi, v.section.homeFill, points );
    if ( ! fit ) return;
    v.focusId = null;
    v.framed = false;
    v.flyTo( { theta, phi: view.phi, radius: fit.radius, target: fit.target }, 450 );
  }

  // the corners of the box round the points (manifest frame) grown by the margin, in the frame _partPoints uses
  _box( points, margin ) {
    const box = new THREE.Box3();
    for ( const p of points ) box.expandByPoint( new THREE.Vector3().fromArray( p ) );
    box.expandByScalar( margin );
    const out = new Float32Array( 24 );
    let i = 0;
    for ( const x of [ box.min.x, box.max.x ] ) for ( const y of [ box.min.y, box.max.y ] ) for ( const z of [ box.min.z, box.max.z ] ) { out[ i ++ ] = x; out[ i ++ ] = y; out[ i ++ ] = z; }
    return out;
  }

  _world( item ) {
    const mesh = this.viewer.parts.get( item.part )?.mesh;
    if ( ! mesh ) return null;
    mesh.updateWorldMatrix( true, false );
    return item.local.clone().applyMatrix4( mesh.matrixWorld );
  }

  _place() {
    if ( ! this.labels.length ) return;
    const v = this.viewer;
    const rect = v.canvas.getBoundingClientRect();
    const host = this.box.parentElement.getBoundingClientRect();
    const taken = [];   // numbers already placed (nearest first): a farther one too close to one of them is left out
    const order = this.labels.map( ( l ) => ( { l, w: this._world( l ) } ) );
    const eye = v.camera.position;
    order.sort( ( a, b ) => ( a.w ? a.w.distanceToSquared( eye ) : 1 ) - ( b.w ? b.w.distanceToSquared( eye ) : 1 ) );
    for ( const { l } of order ) {
      const w = this._world( l );
      const mesh = v.parts.get( l.part )?.mesh;
      const clip = w && w.clone().project( v.camera );
      const off = ! clip || ! mesh?.visible || Math.abs( clip.x ) > 1 || Math.abs( clip.y ) > 1 || Math.abs( clip.z ) > 1 || l.covered || ( this.apart && ! l.number );
      if ( l.dot ) l.dot.visible = ! off;
      const x = ! off && rect.left - host.left + ( clip.x + 1 ) * rect.width / 2;
      const y = ! off && rect.top - host.top + ( 1 - clip.y ) * rect.height / 2;
      const crowded = ! off && l.number && taken.some( ( t ) => Math.hypot( t[ 0 ] - x, t[ 1 ] - y ) < 20 );
      l.el.hidden = off || crowded;
      if ( off || crowded ) continue;
      if ( l.number ) taken.push( [ x, y ] );
      l.el.style.left = x.toFixed( 1 ) + 'px';
      l.el.style.top = y.toFixed( 1 ) + 'px';
    }
  }

  // a number whose tooth face is behind another part (seen from here) is not shown
  _hideCovered() {
    const v = this.viewer;
    const meshes = v.pickables();
    const eye = v.camera.getWorldPosition( new THREE.Vector3() );
    for ( const l of this.labels ) {
      if ( ! l.number && ! l.dot ) continue;
      const w = this._world( l );
      if ( ! w ) continue;
      const dir = w.clone().sub( eye );
      const far = dir.length();
      this.ray.set( eye, dir.normalize() );
      this.ray.near = 0; this.ray.far = far - 0.0004;
      const hit = this.ray.intersectObjects( meshes, false )[ 0 ];
      // (a dot sits on its own tooth; the other side's dot is behind the teeth in front of it)
      l.covered = !! hit && ( l.dot ? hit.distance < far - 0.0015 : hit.object !== v.parts.get( l.part )?.mesh );
      // a dot on the far side of the head (a sight line through the gap between the teeth meets nothing)
      if ( l.dot && v.controls?.target ) {
        const toEye = eye.clone().sub( v.controls.target ).normalize();
        if ( w.clone().sub( v.controls.target ).dot( toEye ) < - 0.01 ) l.covered = true;
      }
    }
    this._place();
  }
}

// mounted once for the skull (main.js): the marks file is asked for when the content is there
export async function mountDentalMarks( app, url ) {
  try {
    const r = await fetch( url, { cache: 'no-cache' } );
    if ( ! r.ok ) return null;
    const data = await r.json();
    if ( ! data || data.version !== 1 || ! data.cards || ! data.teeth ) return null;
    return new DentalMarks( app, data );
  } catch ( e ) { return null; }
}
