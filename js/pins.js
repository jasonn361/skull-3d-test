import * as THREE from 'three';
import { followLocal } from './follow.js';

// The landmark points themselves (no drawing: the regions of js/regions.js show them). Kept for
// the camera pose that looks at a landmark and for the test whether another bone covers it.
export const PIN_LIFT = 0.0015;
export const LANDMARK_POLE = 0.15;

const OCCLUSION_MARGIN = 0.00001;

const isVector = ( value ) => Array.isArray( value ) && value.length === 3 && value.every( Number.isFinite );

export class LandmarkPins {

  constructor( viewer, landmarks ) {
    this.viewer = viewer;
    this.byId = new Map();
    this.byPart = new Map();
    for ( const record of landmarks ) {
      if ( ! record || ! viewer.parts.has( record.part ) || this.byId.has( record.id ) ||
        typeof record.id !== 'string' || ! isVector( record.p ) || ! isVector( record.n ) ) continue;
      const normal = new THREE.Vector3().fromArray( record.n ).normalize();
      if ( ! normal.lengthSq() ) continue;
      const local = new THREE.Vector3().fromArray( record.p ).addScaledVector( normal, PIN_LIFT );
      const pin = { record, local, normal };
      this.byId.set( record.id, pin );
      if ( ! this.byPart.has( record.part ) ) this.byPart.set( record.part, [] );
      this.byPart.get( record.part ).push( pin );
    }

    this.ray = new THREE.Raycaster();
    this.ray.firstHitOnly = true;
  }

  worldPoint( id ) {
    const pin = this.byId.get( id );
    const mesh = pin && this.viewer.parts.get( pin.record.part ).mesh;
    if ( ! mesh ) return null;
    mesh.updateWorldMatrix( true, false );
    return followLocal( mesh, pin.local, this._follow ||= new Map(), new THREE.Vector3() ).applyMatrix4( mesh.matrixWorld );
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
    followLocal( mesh, pin.local, this._follow ||= new Map(), sample ).applyMatrix4( mesh.matrix ).toArray( points, offset );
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
