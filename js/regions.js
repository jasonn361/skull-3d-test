// Landmark regions: every landmark of the selected bone as a flat colour patch on its surface,
// with its name beside it. One overlay mesh per bone and level (a child of the bone's mesh, so it
// follows a spread and a rail slide exactly); built once, freed on a level switch or deselection.
// The data (models/lower_limb/landmark_regions.json, tools/make_landmark_regions.py) gives, per
// landmark and level, the triangles a region touches and one signed value per vertex: the shader
// interpolates it and cuts at zero, so an edge is smooth on a coarse mesh. A section may keep one
// file per level (models/skull/landmark_regions_<level>.json): data.load( level ) reads another
// level's values when the page changes level, and the overlay is built once they are in.
import * as THREE from 'three';

export const REGION_OFFSET = - 1;
export const LABEL_GAP = 7;       // CSS px between a region's centre mark and its name
export const LABEL_MIN_CORE = 12; // a region smaller than this on screen (CSS px) gets no name
export const LABEL_MIN_EXTRA = 24;
const OCCLUSION_MARGIN = 0.0015;
const OCCLUSION_EVERY = 140;      // ms between cover checks while the picture moves
const PALE = '#EDE5D6';

const VERTEX = /* glsl */ `
attribute float g;
attribute vec2 mark;
attribute vec3 tint;
varying float vG;
varying vec2 vMark;
varying vec3 vTint;
varying vec3 vN;
varying vec3 vP;
void main() {
  vG = g;
  vMark = mark;
  vTint = tint;
  vP = position;
  vN = normalMatrix * normal;
  gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1.0 );
}`;

const FRAGMENT = /* glsl */ `
uniform float uSel;
uniform float uPx;
uniform vec3 uLight;
uniform vec3 uPale;
varying float vG;
varying vec2 vMark;
varying vec3 vTint;
varying vec3 vN;
varying vec3 vP;
void main() {
  float w = max( fwidth( vG ), 1e-6 );
  float px = - vG / w;                       // device pixels inside the region's edge
  float alpha = clamp( px + 0.5, 0.0, 1.0 );
  if ( alpha <= 0.0 ) discard;
  bool sel = abs( vMark.x - uSel ) < 0.5;
  vec3 c = vTint;
  float kind = vMark.y;                      // 1: an extra landmark, 2: a zone under the others
  bool zone = kind > 1.5;
  if ( zone ) kind -= 2.0;
  if ( kind > 0.5 ) {                        // an extra (not core) landmark: pale stripes
    float s = step( 0.5, fract( ( vP.x + vP.y + vP.z ) / 0.0044 ) );
    c = mix( c, mix( c, vec3( 1.0 ), 0.62 ), s );
  }
  float lit = step( 0.05, dot( normalize( vN ), uLight ) );
  c *= mix( 0.87, 1.0, lit );                // two flat tones, as the bone's own shading
  if ( uSel >= 0.0 ) c = sel ? mix( c, vec3( 1.0 ), 0.10 ) : mix( c, uPale, 0.4 );
  float lw = ( sel ? 2.0 : 1.1 ) * uPx;
  float ink = 1.0 - smoothstep( lw - 0.5, lw + 0.5, px );
  vec3 inkColour = sel ? vec3( 0.015, 0.012, 0.02 ) : vTint * 0.5;
  c = mix( c, inkColour, ink * ( sel ? 1.0 : ( uSel >= 0.0 ? 0.35 : 0.8 ) ) );
  // a zone (a whole part of the bone) is a wash the bone's own shading shows through
  gl_FragColor = vec4( c, alpha * ( zone && ! sel ? 0.5 : 1.0 ) );
  #include <colorspace_fragment>
}`;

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

export function decodeBytes( text ) {
  const raw = atob( text );
  const out = new Int8Array( raw.length );
  for ( let i = 0; i < raw.length; i++ ) out[ i ] = raw.charCodeAt( i ) << 24 >> 24;
  return out;
}

const noRaycast = () => {};

export class LandmarkRegions {

  // entries: [ { id, part, kind, depth } ]; nameOf( id ) gives the name in the current language
  constructor( viewer, data, entries, { nameOf } ) {
    this.viewer = viewer;
    this.nameOf = nameOf;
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
        colour: this.palette[ mark.c % this.palette.length ],
        // places for its name, the best first: a point well inside what shows of it, and its normal
        spots: mark.a.map( ( a ) => ( { at: new THREE.Vector3( a[ 0 ], a[ 1 ], a[ 2 ] ), normal: new THREE.Vector3( a[ 3 ], a[ 4 ], a[ 5 ] ).normalize() } ) ),
      };
      record.anchor = record.spots[ 0 ].at;
      this.byId.set( entry.id, record );
      if ( ! this.byPart.has( entry.part ) ) this.byPart.set( entry.part, [] );
      this.byPart.get( entry.part ).push( record );
    }
    for ( const list of this.byPart.values() ) list.sort( ( a, b ) => a.z - b.z );

    this.material = new THREE.ShaderMaterial( {
      name: 'landmark regions',
      uniforms: {
        uSel: { value: - 1 }, uPx: { value: 1 },
        uLight: { value: new THREE.Vector3( - 0.55, 0.62, 0.56 ).normalize() },
        uPale: { value: new THREE.Color( PALE ) },
      },
      vertexShader: VERTEX, fragmentShader: FRAGMENT,
      transparent: true, depthTest: true, depthWrite: false,
      polygonOffset: true, polygonOffsetFactor: REGION_OFFSET, polygonOffsetUnits: REGION_OFFSET,
      toneMapped: false,
    } );
    this.display = { part: null, ids: [], selected: null, lang: null };
    this.overlay = null;   // { mesh, part, level, shown: [ record ], index: Map id -> n, cuts: Map id -> { tris: Map, g } }
    this.builds = 0;
    this.labels = [];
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
  }

  colourOf( id ) { return this.byId.get( id )?.colour || null; }

  // a level change: drawn again on that level's mesh (_build reads its values first when they are
  // kept per level and not read yet)
  _level() { this._drop(); this._build(); this._labelsSoon(); }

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
  // Relations tab paints attachments by kind); names: false paints without the name labels
  setDisplay( { part, ids, selected, lang, colours = null, names = true } ) {
    const old = this.display;
    const key = ( d ) => d.part + '|' + d.ids.join() + '|' + ( d.colours ? d.ids.map( ( id ) => d.colours.get( id ) || '' ).join() : '' ) + '|' + ( d.names === false ? 0 : 1 );
    const next = { part: part && ids.length ? part : null, ids: part ? ids.filter( ( id ) => this.byId.get( id )?.part === part ) : [], selected, lang, colours, names };
    if ( ! next.ids.length ) next.part = null;
    this.display = next;
    if ( key( old ) !== key( next ) ) {
      this._drop();
      this._build();
    } else if ( old.lang !== next.lang ) this._buildLabels();
    if ( old.selected !== next.selected || key( old ) !== key( next ) ) this._syncSelected();
    this._placeLabels( true );
    this.viewer.requestRender();
  }

  _drop() {
    const o = this.overlay;
    if ( ! o ) return;
    o.mesh.removeFromParent();
    o.mesh.geometry.dispose();
    this.overlay = null;
    this.layer.replaceChildren();
    this.labels = [];
  }

  // The values of one region at the corners of its triangles, read against this level's own index.
  // kept per geometry, region and level: a bone's regions are cut once, not at every repaint
  _cut( record, level, geometry ) {
    if ( ! this._cuts ) this._cuts = new WeakMap();
    let m = this._cuts.get( geometry );
    if ( ! m ) { m = new Map(); this._cuts.set( geometry, m ); }
    const key = record.id + '|' + level;
    if ( ! m.has( key ) ) m.set( key, this._cutNow( record, level, geometry ) );
    return m.get( key );
  }
  _cutNow( record, level, geometry ) {
    const packed = record.mark[ level ];
    if ( ! packed ) return null;
    const index = geometry.index;
    const count = Math.floor( ( index ? index.count : geometry.getAttribute( 'position' ).count ) / 3 );
    const tris = decodeRuns( packed.t ).filter( ( t ) => t < count );
    const values = decodeBytes( packed.g );
    const corners = new Int32Array( tris.length * 3 );
    for ( let i = 0; i < tris.length; i++ ) {
      for ( let c = 0; c < 3; c++ ) corners[ i * 3 + c ] = index ? index.getX( tris[ i ] * 3 + c ) : tris[ i ] * 3 + c;
    }
    const verts = Int32Array.from( new Set( corners ) ).sort();
    const where = new Map();
    verts.forEach( ( v, i ) => where.set( v, i ) );
    const g = new Float32Array( corners.length );
    for ( let i = 0; i < corners.length; i++ ) g[ i ] = ( values[ where.get( corners[ i ] ) ] ?? 127 ) / 127;
    const at = new Map();
    tris.forEach( ( t, i ) => at.set( t, i ) );
    return { tris, corners, g, at };
  }

  _build() {
    const { part, ids } = this.display;
    const viewer = this.viewer;
    if ( part && ids.length && this.load && viewer.level && ! this.loaded.has( viewer.level ) ) {
      const level = viewer.level;
      this.loadLevel( level ).then( () => {
        if ( viewer.level !== level || this.overlay || ! this.display.part ) return;
        this._build();
        this._labelsSoon();
        viewer.requestRender();
      }, ( error ) => console.warn( 'landmark regions not loaded:', error.message ) );
      return;
    }
    const mesh = part && viewer.parts.get( part )?.mesh;
    const geometry = mesh?.geometry;
    const position = geometry?.getAttribute( 'position' );
    if ( ! position?.count ) return;
    const normal = geometry.getAttribute( 'normal' );
    const want = new Set( ids );
    const shown = this.byPart.get( part ).filter( ( record ) => want.has( record.id ) );
    const cuts = new Map();
    let total = 0;
    for ( const record of shown ) {
      const cut = this._cut( record, viewer.level, geometry );
      if ( ! cut?.tris.length ) continue;
      cuts.set( record.id, cut );
      total += cut.corners.length;
    }
    if ( ! total ) return;
    const P = new Float32Array( total * 3 ), N = new Float32Array( total * 3 ), C = new Float32Array( total * 3 );
    const G = new Float32Array( total ), M = new Float32Array( total * 2 );
    const colour = new THREE.Color();
    const index = new Map(), starts = new Map();
    let o = 0, n = 0;
    for ( const record of shown ) {
      const cut = cuts.get( record.id );
      if ( ! cut ) continue;
      colour.set( this.display.colours?.get( record.id ) || record.colour );
      index.set( record.id, n );
      starts.set( record.id, o );
      for ( let i = 0; i < cut.corners.length; i++, o++ ) {
        const v = cut.corners[ i ];
        P[ o * 3 ] = position.getX( v ); P[ o * 3 + 1 ] = position.getY( v ); P[ o * 3 + 2 ] = position.getZ( v );
        if ( normal ) { N[ o * 3 ] = normal.getX( v ); N[ o * 3 + 1 ] = normal.getY( v ); N[ o * 3 + 2 ] = normal.getZ( v ); }
        C[ o * 3 ] = colour.r; C[ o * 3 + 1 ] = colour.g; C[ o * 3 + 2 ] = colour.b;
        G[ o ] = cut.g[ i ];
        M[ o * 2 ] = n; M[ o * 2 + 1 ] = ( record.extra ? 1 : 0 ) + ( record.zone ? 2 : 0 );
      }
      n ++;
    }
    const overlay = new THREE.BufferGeometry();
    overlay.setAttribute( 'position', new THREE.BufferAttribute( P, 3 ) );
    overlay.setAttribute( 'normal', new THREE.BufferAttribute( N, 3 ) );
    overlay.setAttribute( 'tint', new THREE.BufferAttribute( C, 3 ) );
    overlay.setAttribute( 'g', new THREE.BufferAttribute( G, 1 ) );
    overlay.setAttribute( 'mark', new THREE.BufferAttribute( M, 2 ) );
    const paint = new THREE.Mesh( overlay, [ this.material ] );   // groups, so the selected region can be drawn last (see _order)
    paint.renderOrder = 6;
    paint.raycast = noRaycast;
    paint.userData = { landmarkRegions: part, level: viewer.level };
    paint.onBeforeRender = ( renderer ) => { this.material.uniforms.uPx.value = renderer.getPixelRatio(); };
    mesh.add( paint );
    this.overlay = { mesh: paint, part, level: viewer.level, shown: shown.filter( ( record ) => cuts.has( record.id ) ), index, starts, cuts };
    this.builds ++;
    this._buildLabels();
    this._syncSelected();
  }

  _syncSelected() {
    const o = this.overlay;
    this.material.uniforms.uSel.value = o && o.index.has( this.display.selected ) ? o.index.get( this.display.selected ) : - 1;
    for ( const label of this.labels ) label.node.classList.toggle( 'sel', label.record.id === this.display.selected );
    if ( o ) this._order( o );
  }

  // The regions of a bone are one mesh drawn in order, the later over the earlier. The selected landmark's triangles go last (the
  // same buffers cut into groups, drawn in the order of the list: no new geometry), so its region and its outline lie over every
  // region that overlaps it; with none selected the order is the normal one (by z).
  _order( o ) {
    const geometry = o.mesh.geometry, total = geometry.getAttribute( 'position' ).count;
    const id = o.index.has( this.display.selected ) ? this.display.selected : null;
    geometry.clearGroups();
    if ( id !== null ) {
      const from = o.starts.get( id ), length = o.cuts.get( id ).corners.length;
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
      node.append( dot, text );
      this.layer.append( node );
      this.labels.push( { record, node, text, w: 0, h: 0, shown: false, side: 0, box: null, covered: false, spot: null, fresh: false } );
    }
    for ( const label of this.labels ) { label.w = label.text.offsetWidth; label.h = label.text.offsetHeight; }
    this._syncSelected();
  }

  _labelsSoon() { this._placeLabels( true ); }

  // Place the names: at each region's visible centre, none for a region that faces away or is
  // covered, the selected one first, then core by size, then the extra ones; a name that would
  // overlap one already placed is left out.
  _placeLabels( checkCover ) {
    const o = this.overlay;
    if ( ! o || ! this.labels.length ) return;
    const viewer = this.viewer, camera = viewer.camera, mesh = o.mesh.parent;
    if ( ! mesh || ! mesh.visible ) { for ( const label of this.labels ) this._hide( label ); return; }
    mesh.updateWorldMatrix( true, false );
    const W = viewer.width, H = viewer.height, ins = viewer.insets;
    const free = { l: ins.left + 4, r: W - ins.right - 4, t: ins.top + 4, b: H - ins.bottom - 4 };
    const eye = camera.getWorldPosition( new THREE.Vector3() );
    const normalMatrix = new THREE.Matrix3().getNormalMatrix( mesh.matrixWorld );
    const now = performance.now();
    const cover = checkCover || now - this._occAt > OCCLUSION_EVERY;
    if ( cover ) this._occAt = now;
    const pickables = cover ? viewer.pickables() : null;
    const front = camera.getWorldDirection( new THREE.Vector3() );
    const pxPerMetre = ( distance ) => camera.isPerspectiveCamera
      ? H / ( 2 * Math.tan( THREE.MathUtils.degToRad( camera.fov ) / 2 ) * distance ) : H * camera.zoom / ( camera.top - camera.bottom );
    const centre = mesh.geometry.boundingSphere
      ? mesh.geometry.boundingSphere.center.clone().applyMatrix4( mesh.matrixWorld ).project( camera ) : new THREE.Vector3();
    const cx = ( centre.x + 1 ) * W / 2;

    const selected = this.display.selected;
    const order = this.labels.slice().sort( ( a, b ) =>
      Number( b.record.id === selected ) - Number( a.record.id === selected )
      || Number( a.record.extra ) - Number( b.record.extra ) || b.record.size - a.record.size );
    const taken = [];
    // the round arrows of "Spread apart" (rails.js): a name goes to a side clear of them when one is free
    const arrows = viewer.labelAvoid ? viewer.labelAvoid() : [];
    const world = new THREE.Vector3(), facing = new THREE.Vector3(), clip = new THREE.Vector3(), dir = new THREE.Vector3();
    for ( const label of order ) {
      const record = label.record;
      // the spot that looks at the viewer most (the one in use is kept unless another is clearly better)
      // the selected landmark's name always shows: any spot will do, and nothing in front hides it
      const isSel = record.id === selected;
      // while a landmark is selected, only its own name shows on the model (the others' names go)
      if ( selected && ! isSel ) { this._hide( label ); continue; }
      let spot = null, best = isSel ? - Infinity : 0.12;
      for ( const s of record.spots ) {
        world.copy( s.at ).applyMatrix4( mesh.matrixWorld );
        dir.copy( eye ).sub( world );
        const f = facing.copy( s.normal ).applyMatrix3( normalMatrix ).normalize().dot( dir ) / dir.length() + ( s === label.spot ? 0.25 : 0 );
        if ( f > best ) { best = f; spot = s; }
      }
      if ( ! spot ) { this._hide( label ); continue; }
      if ( spot !== label.spot ) { label.spot = spot; label.covered = false; label.fresh = true; }
      world.copy( spot.at ).applyMatrix4( mesh.matrixWorld );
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
        label.covered = this.ray.intersectObjects( pickables || viewer.pickables(), false ).length > 0;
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
    if ( ! mesh?.visible ) return null;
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
    const position = o.mesh.parent.geometry.getAttribute( 'position' );
    const a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3(), bary = new THREE.Vector3();
    for ( let i = o.shown.length - 1; i >= 0; i-- ) {
      const cut = o.cuts.get( o.shown[ i ].id );
      const n = cut.at.get( face );
      if ( n === undefined ) continue;
      a.fromBufferAttribute( position, cut.corners[ n * 3 ] );
      b.fromBufferAttribute( position, cut.corners[ n * 3 + 1 ] );
      c.fromBufferAttribute( position, cut.corners[ n * 3 + 2 ] );
      THREE.Triangle.getBarycoord( local, a, b, c, bary );
      const g = bary.x * cut.g[ n * 3 ] + bary.y * cut.g[ n * 3 + 1 ] + bary.z * cut.g[ n * 3 + 2 ];
      if ( g < 0 ) return o.shown[ i ].id;
    }
    return null;
  }

  // a point of the region's visible centre, in the world (it moves with the bone)
  worldAnchor( id ) {
    const record = this.byId.get( id );
    const mesh = record && this.viewer.parts.get( record.part ).mesh;
    if ( ! mesh ) return null;
    mesh.updateWorldMatrix( true, false );
    return record.anchor.clone().applyMatrix4( mesh.matrixWorld );
  }
}
