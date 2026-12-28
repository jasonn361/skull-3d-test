import * as THREE from 'three';
import { followLocal } from './follow.js';
import { between, meets } from './rays.js';
import { allNow } from './turns.js';

// The landmark points themselves (no drawing: the regions of js/regions.js show them). Kept for
// the camera pose that looks at a landmark and for the test whether another bone covers it.
export const PIN_LIFT = 0.0015;
export const LANDMARK_POLE = 0.15;

const OCCLUSION_MARGIN = 0.00001;
const OWN_MARGIN = 0.0002;       // metres: the bone's own surface under the paint does not hide it
export const LANDMARK_ENOUGH = 1500;  // CSS px2 of a landmark's paint on the screen: about 40 by 40, enough to make it out
const PIECE_STEP = 4;             // of an item over several bones every so many points of its paint are looked at (shareShown)
const PLENTY = 4000;             // with this much on the screen no other side is looked for
const GAP_ROUND = 0.025, GAP_DEPTH = 0.02, GAP_RAYS = 24;   // metres: the disc round a place, and how far in front of it a part must be
const BETTER = 10;               // another side is taken only if it shows this many times more
// the ways a landmark may be looked at when its own normal does not show it: the faces, edges and corners of a cube
const WAYS = [ - 1, 0, 1 ].flatMap( ( x ) => [ - 1, 0, 1 ].flatMap( ( y ) => [ - 1, 0, 1 ].map( ( z ) => [ x, y, z ] ) ) )
  .filter( ( w ) => w.some( Boolean ) ).map( ( w ) => new THREE.Vector3( ...w ).normalize() );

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
    return meets( this.ray, meshes ) >= 0;
  }

  // The view that shows a landmark: from the way it faces, its bone framed. When its own bone hides nearly all of its
  // paint from there (the internal acoustic meatus opens on the far side of the temporal bone, the obturator foramen's
  // rim faces away from its pin), from the nearest way that shows it. asked: for a question about it, also when it is
  // small from there and lies on edge (the shoulder blade's medial border). way: looked at from this way instead.
  focusPose( ...a ) { return allNow( this.focusSteps( ...a ) ); }
  * focusSteps( id, { asked = false, way = null } = {} ) {
    const pin = this.byId.get( id ), pose = pin && this._poseFrom( id, way || pin.normal );
    const better = pose && ! way && ( yield* this._betterWays( id, pose ) )[ asked ? 'asked' : 'card' ];
    return better && this._poseFrom( id, better ) || pose || null;
  }

  // the camera's place for a pose
  eyeOf( pose ) {
    return this.viewer._fromFrame( new THREE.Spherical( pose.radius, pose.phi, pose.theta ) ).add( pose.target );
  }

  // How much of a landmark's paint shows from a point, in CSS px2 on the screen: what of it faces the point and nothing
  // hides (seen aslant it counts less). own: with only its own bone (mesh) in the way; all: with these other parts in the
  // way too; points, free: the points that show then (the bone's own frame). null when there is no paint to look at.
  // step: only every so many of its points are looked at.
  _seen( id, eye, mesh, others = [], step = 1 ) {
    const paint = mesh && this.regions?.paintOf( id );
    if ( ! paint ) return null;
    mesh.updateWorldMatrix( true, false );
    const turn = new THREE.Matrix3().getNormalMatrix( mesh.matrixWorld ), way = new THREE.Vector3(), n = new THREE.Vector3(), ray = this.ray, bone = [ mesh ];
    const px = this.viewer.height / ( 2 * Math.tan( THREE.MathUtils.degToRad( this.viewer.camera.fov ) / 2 ) );
    const out = { own: 0, all: 0, points: [], free: [] }, front = [];
    ray.near = 0;
    for ( let i = 0; i < paint.points.length; i += step ) {
      const q = paint.points[ i ], at = q.at.clone().applyMatrix4( mesh.matrixWorld ), far = way.subVectors( at, eye ).length();
      const faces = - n.copy( q.normal ).applyMatrix3( turn ).normalize().dot( way ) / far;
      if ( faces > 0 ) front.push( { q, at, far, worth: paint.area * step * faces * ( px / far / 1000 ) ** 2 } );
    }
    // (the paint is a small place: most of the 900 parts of a whole body are nowhere near the lines to it)
    const beside = others.length && front.length ? between( others, eye, front.map( ( f ) => f.at ) ) : [];
    for ( const { q, at, far, worth } of front ) {
      ray.set( eye, way.subVectors( at, eye ).divideScalar( far ) );
      ray.far = far - OWN_MARGIN;
      if ( meets( ray, bone ) >= 0 ) continue;
      out.own += worth;
      out.points.push( q.at );
      ray.far = far - OCCLUSION_MARGIN;
      const hid = meets( ray, beside );
      if ( hid < 0 ) { out.all += worth; out.free.push( q.at ); }
      else if ( hid ) beside.unshift( ...beside.splice( hid, 1 ) ); // (mostly it hides the next point too: asked first)
    }
    return out;
  }

  // What shows of a landmark from a pose: own, with only its own bone in the way; all, with these parts in the way too
  // (every part drawn now; null while their search trees are being built); ball, round what shows of it, world space (of
  // a landmark on both sides of a bone, the jaw's lingulae, the side that shows more; both: of both).
  shown( id, pose, others = null, both = false ) {
    const mesh = pose && this._boneOf( id ), ready = this.viewer.treesReady;
    const meshes = mesh ? ( others || this.viewer.pickables() ).filter( ( m ) => m !== mesh ) : [];
    const seen = mesh && this._seen( id, this.eyeOf( pose ), mesh, ready ? meshes : [] );
    if ( ! seen ) return null;
    return { own: seen.own, all: ready || ! meshes.length ? seen.all : null, ball: this._ballOf( seen.free.length ? seen.free : seen.points, mesh, both ) };
  }

  // the same for an item over several bones, all of its pieces together: the share of what its own bones leave in sight
  // that shows with these parts in the way too (null: nothing to look at). Of a joint whose surfaces face each other, so
  // that nothing of them shows from outside (the atlas under the skull): the share of its points.
  shareShown( ids, pose, meshes ) {
    if ( ! meshes.length || ! this.viewer.treesReady ) return null;
    const eye = this.eyeOf( pose );
    let own = 0, all = 0;
    for ( const id of ids ) {
      const seen = this._seen( id, eye, this._boneOf( id ), meshes, PIECE_STEP );
      own += seen?.own || 0;
      all += seen?.all || 0;
    }
    if ( own ) return all / own;
    const at = ids.map( ( id ) => this.worldPoint( id ) ).filter( Boolean );
    return at.length ? at.filter( ( p ) => ! this._blocked( eye, p, meshes ) ).length / at.length : null;
  }

  // round all of its pieces, world space
  ballAround( ids ) {
    const at = [];
    for ( const id of ids ) {
      const mesh = this._boneOf( id ), points = mesh && this.regions?.paintOf( id )?.points;
      if ( ! mesh ) continue;
      mesh.updateWorldMatrix( true, false );
      if ( points?.length ) at.push( ...points.map( ( q ) => q.at.clone().applyMatrix4( mesh.matrixWorld ) ) );
      else at.push( this.worldPoint( id ) );
    }
    return at.length ? new THREE.Sphere().setFromPoints( at ) : null;
  }

  _ballOf( points, mesh, both = false ) {
    return points.length ? new THREE.Sphere().setFromPoints( both ? points : this._oneSide( points ) ).applyMatrix4( mesh.matrixWorld ) : null;
  }
  // of them, the point nearest their middle (a place on the bone: the middle itself may lie inside the jaw's arch)
  _middleOf( points, mesh ) {
    const side = this._oneSide( points ), mid = side.reduce( ( m, q ) => m.add( q ), new THREE.Vector3() ).divideScalar( side.length );
    return side.reduce( ( a, b ) => ( b.distanceToSquared( mid ) < a.distanceToSquared( mid ) ? b : a ) ).clone().applyMatrix4( mesh.matrixWorld );
  }
  _oneSide( points ) {
    const right = points.filter( ( q ) => q.x < 0 ), left = points.filter( ( q ) => q.x >= 0 );
    return left.length > right.length ? left : right;
  }

  // the landmark's bone, with its search tree (many rays are sent at it)
  _boneOf( id ) {
    const mesh = this.viewer.parts.get( this.byId.get( id )?.record.part )?.mesh;
    if ( mesh && ! mesh.geometry.boundsTree ) mesh.geometry.computeBoundsTree( { indirect: true } );
    return mesh;
  }

  // The ways to look at a landmark when its own normal shows little of it, of WAYS the one nearest that normal (a sacral
  // foramen of the front is not looked at from behind). card: its normal shows (almost) none, this one enough and at
  // least a quarter of what the best one does. asked: also when its normal shows too little and this one twice as much.
  // null: its normal does. Found once for each landmark.
  * _betterWays( id, pose ) {
    this._ways ||= new Map();
    if ( ! this._ways.has( id ) ) {
      const none = { card: null, asked: null };
      if ( ! this.regions?.paintOf( id ) ) return none;   // (its paint is not read yet)
      const now = this._seen( id, this.eyeOf( pose ), this._boneOf( id ) )?.own ?? 0;
      if ( now < PLENTY ) {
        const all = yield* this._fromAll( id ), most = Math.max( ...all.map( ( a ) => a.seen ) );
        const nearest = ( least ) => all.find( ( a ) => a.seen >= least )?.way || null;
        if ( most > BETTER * now ) none.card = nearest( Math.max( BETTER * now, most / 4, Math.min( most, LANDMARK_ENOUGH / 2 ) ) );
        none.asked = none.card || ( now < LANDMARK_ENOUGH ? nearest( Math.max( 2 * now, LANDMARK_ENOUGH ) ) || nearest( 2 * now ) : null );
      }
      this._ways.set( id, none );
    }
    return this._ways.get( id );
  }

  // what shows of a landmark from each of WAYS, with these parts in the way too, the way nearest its normal first:
  // [ { way, pose, seen, points } ]. near: no closer than this.
  * _fromAll( id, meshes = [], near = 0 ) {
    const mesh = this._boneOf( id ), normal = this.byId.get( id ).normal, out = [];
    // (the views themselves are the costly part, and a question asks for them twice within one picture: with only its own
    // bone in the way, then past the others)
    const now = [ id, this.viewer.frameCount, ...mesh.matrixWorld.elements ].join();
    if ( this._views?.now !== now ) this._views = { now, poses: new Map(), points: this._outlineOf( id ) };
    const { poses, points } = this._views;
    for ( const way of WAYS.slice().sort( ( a, b ) => b.dot( normal ) - a.dot( normal ) ) ) {
      yield;
      if ( ! poses.has( way ) ) poses.set( way, this._poseFrom( id, way, points ) );
      const pose = poses.get( way ) && { ...poses.get( way ) };
      if ( pose ) pose.radius = Math.max( pose.radius, near );
      const seen = pose && this._seen( id, this.eyeOf( pose ), mesh, meshes, 3 );
      out.push( { way, pose, points: seen?.free || [], seen: seen?.all || 0 } );
    }
    return out;
  }

  // The way to look at a landmark past these parts: of the ways that leave at least half as much of it in sight as its own
  // bone alone does from this pose, enough of it (least, CSS px2) once come closer to (closest( radius ): how near), and
  // not through a gap, the nearest to its normal that shows about as much as the best of them. near: framed no closer
  // than this. null: there is none.
  wayPast( ...a ) { return allNow( this.wayPastSteps( ...a ) ); }
  * wayPastSteps( id, pose, meshes, { near = 0, closest, least = LANDMARK_ENOUGH / 2 } ) {
    if ( ! this.regions?.paintOf( id ) || ! this.viewer.treesReady ) return null;
    const mesh = this._boneOf( id ), own = this._seen( id, this.eyeOf( { ...pose, radius: Math.max( pose.radius, near ) } ), mesh )?.own, all = meshes.concat( mesh );
    const good = [];
    for ( const a of yield* this._fromAll( id, meshes, near ) ) {
      if ( ! ( a.seen > 0 && a.seen >= own / 2 && a.seen * ( a.pose.radius / closest( a.pose.radius ) ) ** 2 >= least ) ) continue;
      if ( ! this._throughGap( this._middleOf( a.points, mesh ), this.eyeOf( a.pose ), all ) ) good.push( a );
      yield;
    }
    const most = Math.max( ...good.map( ( a ) => a.seen ) );
    return good.find( ( a ) => a.seen >= 0.6 * most )?.way || null;
  }

  // a place is looked at through a gap: parts well in front of it cover almost half or more of what is round it (the
  // opening of the inner ear's canal, seen from below through the foramen magnum)
  _throughGap( at, eye, meshes ) {
    const line = at.clone().sub( eye ).normalize(), u = new THREE.Vector3( 0, 1, 0 ).cross( line ).normalize(), v = line.clone().cross( u ), way = new THREE.Vector3();
    let hid = 0;
    for ( let i = 0; i < GAP_RAYS; i ++ ) {
      const r = GAP_ROUND * Math.sqrt( ( i + 0.5 ) / GAP_RAYS ), a = i * 2.39996;   // (spread evenly over a disc)
      way.copy( at ).addScaledVector( u, r * Math.cos( a ) ).addScaledVector( v, r * Math.sin( a ) ).sub( eye );
      const far = way.length();
      this.ray.set( eye, way.divideScalar( far ) );
      this.ray.near = 0; this.ray.far = far - GAP_DEPTH;
      if ( meets( this.ray, meshes ) >= 0 ) hid ++;
    }
    return hid > 0.45 * GAP_RAYS;
  }

  // the points its bone is framed by, as it stands now, and the landmark's own, model space (Viewer.fitOutline)
  _outlineOf( id ) {
    const pin = this.byId.get( id ), mesh = pin && this.viewer.parts.get( pin.record.part )?.mesh, vertices = mesh?.geometry.getAttribute( 'position' );
    if ( ! vertices?.count ) return null;
    mesh.updateWorldMatrix( true, false );
    const stride = Math.max( 1, Math.ceil( vertices.count / 3000 ) );
    const points = new Float32Array( ( Math.ceil( vertices.count / stride ) + 1 ) * 3 );
    const sample = new THREE.Vector3();
    let offset = 0;
    for ( let i = 0; i < vertices.count; i += stride ) {
      sample.fromBufferAttribute( vertices, i ).applyMatrix4( mesh.matrix ).toArray( points, offset );
      offset += 3;
    }
    followLocal( mesh, pin.local, this._follow ||= new Map(), sample ).applyMatrix4( mesh.matrix ).toArray( points, offset );
    return points;
  }

  _poseFrom( id, normal, points = this._outlineOf( id ) ) {
    const pin = this.byId.get( id );
    const viewer = this.viewer;
    const part = pin && viewer.parts.get( pin.record.part );
    const mesh = part?.mesh;
    if ( ! points ) return null;

    const normalMatrix = new THREE.Matrix3().getNormalMatrix( mesh.matrixWorld );
    const facing = normal.clone().applyNormalMatrix( normalMatrix ).applyQuaternion( viewer.frameQ );
    const theta = Math.atan2( facing.x, facing.z );
    const phi = THREE.MathUtils.clamp( Math.acos( THREE.MathUtils.clamp( facing.y, - 1, 1 ) ), LANDMARK_POLE, Math.PI - LANDMARK_POLE );
    // A section that frames a part by its bounding sphere (the lower limb) frames the landmark's
    // bone the same way, so the margin and the rail arrows stay as for a plain selection.
    const sphere = viewer.section.focusFit === 'sphere' && viewer.stressCount === 1 ? viewer.fitSphere( pin.record.part ) : null;
    // (it stands where the spread puts the bone; this is where the bone is drawn now, as everything measured here)
    if ( sphere ) return { theta, phi, radius: sphere.radius, target: sphere.target.sub( viewer._fromDrawn( pin.record.part, viewer._apOff( pin.record.part ) ) ) };
    const fill = viewer.section.smallPartRule( part.def ) ? viewer.section.focusFillSmall : viewer.section.focusFill;
    const fit = viewer.fitOutline( theta, phi, fill, points );
    if ( ! fit ) return null;
    const radius = THREE.MathUtils.clamp( fit.radius, viewer.controls.minDistance, viewer.controls.maxDistance );
    return { theta, phi, radius, target: fit.target };
  }

  // others: the parts that may cover it (every part drawn now)
  covered( id, pose, others = null ) {
    const pin = this.byId.get( id );
    const point = pin && this.worldPoint( id );
    if ( ! point || ! pose ) return false;
    const viewer = this.viewer;
    const origin = viewer._fromFrame( new THREE.Spherical( pose.radius, pose.phi, pose.theta ) ).add( pose.target );
    const meshes = ( others || viewer.pickables() ).filter( ( mesh ) => mesh.userData.partId !== pin.record.part );
    return this._blocked( origin, point, meshes );
  }
}
