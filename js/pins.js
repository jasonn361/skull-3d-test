import * as THREE from 'three';

export const PIN_SIZE_CSS = 6;
export const PIN_LIFT = 0.0015;
export const PIN_TAP_CSS = 22;
export const LANDMARK_POLE = 0.15;

const BLUE = '#2876C4';
const OCCLUSION_MARGIN = 0.00001;

const PIN_VERTEX = /* glsl */ `
uniform float uSize;
attribute float hollow;
attribute float shown;
varying float vHollow;
void main() {
  vHollow = hollow;
  gl_PointSize = uSize;
  gl_Position = shown > 0.5
    ? projectionMatrix * modelViewMatrix * vec4( position, 1.0 )
    : vec4( 2.0, 2.0, 2.0, 1.0 );
}`;

const PIN_FRAGMENT = /* glsl */ `
uniform vec3 uColor;
uniform float uSize;
varying float vHollow;
void main() {
  float r = length( gl_PointCoord - vec2( 0.5 ) );
  float aa = 1.0 / uSize;
  float edge = 1.0 - smoothstep( 0.5 - aa * 0.75, 0.5 + aa * 0.25, r );
  float inside = smoothstep( 0.27 - aa * 0.5, 0.27 + aa * 0.5, r );
  float alpha = edge * mix( 1.0, inside, vHollow );
  if ( alpha <= 0.0 ) discard;
  gl_FragColor = vec4( uColor, alpha );
  #include <colorspace_fragment>
}`;

const isVector = ( value ) => Array.isArray( value ) && value.length === 3 && value.every( Number.isFinite );

export class LandmarkPins {

  constructor( viewer, landmarks, { depthOf = () => 'core' } = {} ) {
    this.viewer = viewer;
    this.byId = new Map();
    this.byPart = new Map();
    this.points = new Map();
    this.tint = null;
    this.display = { global: false, part: null, depth: 'core', selected: null };
    for ( const record of landmarks ) {
      if ( ! record || ! viewer.parts.has( record.part ) || this.byId.has( record.id ) ||
        typeof record.id !== 'string' || ! isVector( record.p ) || ! isVector( record.n ) ) continue;
      const normal = new THREE.Vector3().fromArray( record.n ).normalize();
      if ( ! normal.lengthSq() ) continue;
      const local = new THREE.Vector3().fromArray( record.p ).addScaledVector( normal, PIN_LIFT );
      const pin = { record, local, normal, hollow: depthOf( record.id ) === 'all', shown: false };
      this.byId.set( record.id, pin );
      if ( ! this.byPart.has( record.part ) ) this.byPart.set( record.part, [] );
      this.byPart.get( record.part ).push( pin );
    }

    this.material = new THREE.ShaderMaterial( {
      name: 'landmark pins',
      uniforms: { uSize: { value: PIN_SIZE_CSS }, uColor: { value: new THREE.Color( BLUE ) } },
      vertexShader: PIN_VERTEX,
      fragmentShader: PIN_FRAGMENT,
      transparent: true,
      depthTest: true,
      depthWrite: false,
      toneMapped: false,
    } );
    this.tintMaterial = new THREE.MeshBasicMaterial( {
      name: 'landmark area', color: BLUE, opacity: 0.45, transparent: true,
      depthTest: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: - 1, polygonOffsetUnits: - 1,
      toneMapped: false,
    } );
    this.ray = new THREE.Raycaster();
    this.ray.firstHitOnly = true;
    this._attach();
    viewer.on( 'level', () => {
      this._attach();
      this._syncDisplay();
      this._syncTint();
    } );
  }

  _attach() {
    for ( const [ id, pins ] of this.byPart ) {
      const mesh = this.viewer.parts.get( id ).mesh;
      if ( ! mesh ) continue;
      let points = this.points.get( id );
      if ( ! points ) {
        const geometry = new THREE.BufferGeometry();
        geometry.setAttribute( 'position', new THREE.Float32BufferAttribute( pins.flatMap( ( pin ) => pin.local.toArray() ), 3 ) );
        geometry.setAttribute( 'hollow', new THREE.Float32BufferAttribute( pins.map( ( pin ) => Number( pin.hollow ) ), 1 ) );
        geometry.setAttribute( 'shown', new THREE.Float32BufferAttribute( new Float32Array( pins.length ), 1 ) );
        points = new THREE.Points( geometry, this.material );
        points.visible = false;
        points.renderOrder = 7;
        points.frustumCulled = false;
        points.onBeforeRender = ( renderer ) => { this.material.uniforms.uSize.value = PIN_SIZE_CSS * renderer.getPixelRatio(); };
        this.points.set( id, points );
      }
      if ( points.parent !== mesh ) mesh.add( points );
    }
  }

  setDisplay( options ) {
    const old = this.display;
    const next = { ...old, ...options };
    if ( next.global === old.global && next.part === old.part && next.depth === old.depth && next.selected === old.selected ) return;
    this.display = next;
    this._syncDisplay();
    if ( next.selected !== old.selected ) this._syncTint();
    this.viewer.requestRender();
  }

  _syncDisplay() {
    const { global, part, depth, selected } = this.display;
    for ( const [ id, points ] of this.points ) {
      const attr = points.geometry.getAttribute( 'shown' );
      const pins = this.byPart.get( id );
      let any = false;
      pins.forEach( ( pin, index ) => {
        pin.shown = ( global || part === id ) && ( ! pin.hollow || depth === 'all' || pin.record.id === selected );
        attr.setX( index, Number( pin.shown ) );
        any ||= pin.shown;
      } );
      attr.needsUpdate = true;
      points.visible = any;
    }
  }

  _syncTint() {
    if ( this.tint ) {
      this.tint.removeFromParent();
      this.tint.geometry.dispose();
      this.tint = null;
    }
    const pin = this.byId.get( this.display.selected );
    const viewer = this.viewer;
    const triangles = pin?.record.kind === 'area' && pin.record.tris?.[ viewer.level ];
    if ( ! triangles?.length ) return;
    const mesh = viewer.parts.get( pin.record.part ).mesh;
    const source = mesh?.geometry.getAttribute( 'position' );
    if ( ! source?.count ) return;

    // Use this level's original index order. Owning the smaller attribute lets a tint be freed
    // without disposing a GPU buffer that still belongs to the bone.
    const index = mesh.geometry.index;
    const triangleCount = Math.floor( ( index ? index.count : source.count ) / 3 );
    const vertices = new Float32Array( triangles.length * 9 );
    let out = 0;
    for ( const triangle of triangles ) {
      if ( ! Number.isInteger( triangle ) || triangle < 0 || triangle >= triangleCount ) continue;
      for ( let corner = 0; corner < 3; corner++ ) {
        const offset = triangle * 3 + corner;
        const i = index ? index.getX( offset ) : offset;
        vertices[ out++ ] = source.getX( i );
        vertices[ out++ ] = source.getY( i );
        vertices[ out++ ] = source.getZ( i );
      }
    }
    if ( ! out ) return;
    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute( 'position', new THREE.BufferAttribute( vertices.subarray( 0, out ), 3 ) );
    this.tint = new THREE.Mesh( geometry, this.tintMaterial );
    this.tint.renderOrder = 6;
    this.tint.userData = { landmarkId: pin.record.id, level: viewer.level };
    mesh.add( this.tint );
  }

  worldPoint( id ) {
    const pin = this.byId.get( id );
    const mesh = pin && this.viewer.parts.get( pin.record.part ).mesh;
    if ( ! mesh ) return null;
    mesh.updateWorldMatrix( true, false );
    return pin.local.clone().applyMatrix4( mesh.matrixWorld );
  }

  project( id ) {
    const point = this.worldPoint( id );
    return point && this._project( point, this.viewer.canvas.getBoundingClientRect() );
  }

  _project( point, rect ) {
    const clip = point.clone().project( this.viewer.camera );
    if ( ! Number.isFinite( clip.z ) || Math.abs( clip.z ) > 1 || Math.abs( clip.x ) > 1 || Math.abs( clip.y ) > 1 ) return null;
    return { x: rect.left + ( clip.x + 1 ) * rect.width / 2, y: rect.top + ( 1 - clip.y ) * rect.height / 2 };
  }

  // Run only after the regular part hit, while the viewer still has the same camera and insets.
  pickAt( x, y, partHit ) {
    const viewer = this.viewer;
    if ( ! partHit || ! viewer.parts.has( partHit ) ) return null;
    const rect = viewer.canvas.getBoundingClientRect();
    const near = [];
    for ( const [ part, points ] of this.points ) {
      const mesh = points.parent;
      if ( ! points.visible || ! mesh?.visible ) continue;
      mesh.updateWorldMatrix( true, false );
      for ( const pin of this.byPart.get( part ) ) {
        if ( ! pin.shown ) continue;
        const world = pin.local.clone().applyMatrix4( mesh.matrixWorld );
        const pos = this._project( world, rect );
        if ( ! pos ) continue;
        const distance = ( x - pos.x ) ** 2 + ( y - pos.y ) ** 2;
        if ( distance <= PIN_TAP_CSS ** 2 ) near.push( { pin, world, distance } );
      }
    }
    if ( ! near.length ) return null;
    near.sort( ( a, b ) => a.distance - b.distance );
    const meshes = viewer.pickables();
    const origin = viewer.camera.getWorldPosition( new THREE.Vector3() );
    const front = viewer.camera.getWorldDirection( new THREE.Vector3() );
    for ( const { pin, world } of near ) {
      if ( ! this._blocked( origin, world, meshes, front ) ) return pin.record.id;
    }
    return null;
  }

  _blocked( origin, point, meshes, cameraFront = null ) {
    const direction = point.clone().sub( origin );
    const length = direction.length();
    if ( length <= OCCLUSION_MARGIN ) return false;
    direction.divideScalar( length );
    this.ray.set( origin, direction );
    this.ray.near = cameraFront ? this.viewer.camera.near / direction.dot( cameraFront ) : 0;
    this.ray.far = length - OCCLUSION_MARGIN;
    return this.ray.intersectObjects( meshes, false ).length > 0;
  }

  focusPose( id ) {
    const pin = this.byId.get( id );
    const viewer = this.viewer;
    const part = pin && viewer.parts.get( pin.record.part );
    const mesh = part?.mesh;
    const vertices = mesh?.geometry.getAttribute( 'position' );
    if ( ! vertices?.count ) return null;
    mesh.updateWorldMatrix( true, false );

    const normalMatrix = new THREE.Matrix3().getNormalMatrix( mesh.matrixWorld );
    const facing = pin.normal.clone().applyNormalMatrix( normalMatrix ).applyQuaternion( viewer.frameQ );
    const theta = Math.atan2( facing.x, facing.z );
    const phi = THREE.MathUtils.clamp( Math.acos( THREE.MathUtils.clamp( facing.y, - 1, 1 ) ), LANDMARK_POLE, Math.PI - LANDMARK_POLE );
    const stride = Math.max( 1, Math.ceil( vertices.count / 3000 ) );
    const points = new Float32Array( ( Math.ceil( vertices.count / stride ) + 1 ) * 3 );
    const sample = new THREE.Vector3();
    let offset = 0;
    for ( let i = 0; i < vertices.count; i += stride ) {
      sample.fromBufferAttribute( vertices, i ).applyMatrix4( mesh.matrix ).toArray( points, offset );
      offset += 3;
    }
    // fitOutline expects model-space points. Use current spread and slide matrices of the bone.
    sample.copy( pin.local ).applyMatrix4( mesh.matrix ).toArray( points, offset );
    // A section that frames a part by its bounding sphere (the lower limb) frames the landmark's
    // bone the same way, so the margin and the rail arrows stay as for a plain selection.
    const sphere = viewer.section.focusFit === 'sphere' && viewer.stressCount === 1 ? viewer.fitSphere( pin.record.part ) : null;
    if ( sphere ) return { theta, phi, radius: sphere.radius, target: sphere.target };
    const fill = viewer.section.smallPartRule( part.def ) ? viewer.section.focusFillSmall : viewer.section.focusFill;
    const fit = viewer.fitOutline( theta, phi, fill, points );
    if ( ! fit ) return null;
    const radius = THREE.MathUtils.clamp( fit.radius, viewer.controls.minDistance, viewer.controls.maxDistance );
    return { theta, phi, radius, target: fit.target };
  }

  covered( id, pose ) {
    const pin = this.byId.get( id );
    const point = pin && this.worldPoint( id );
    if ( ! point || ! pose ) return false;
    const viewer = this.viewer;
    const origin = viewer._fromFrame( new THREE.Spherical( pose.radius, pose.phi, pose.theta ) ).add( pose.target );
    const meshes = viewer.pickables().filter( ( mesh ) => mesh.userData.partId !== pin.record.part );
    return this._blocked( origin, point, meshes );
  }
}
