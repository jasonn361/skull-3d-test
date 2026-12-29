// The point that turning and zooming go round (person, 2026-12-28: "everytime i make changes to the viewport like hiding
// specific parts regions layers, the viewport anchorpoint should readjust and update so that interacting with the model is
// seamless").
//
// The controls turn the camera round their own target, which always lies in the middle of the picture. With the whole body
// on that is its middle; with everything but an arm hidden the arm swung round an empty place, and a zoom went past it.
// Now the turn goes round what is seen. The picture does not move for it (a view and its angle stay as they are when parts,
// layers or regions come and go): the point is looked for when the next turn, zoom or key begins, and may lie anywhere in
// the picture. From then on it keeps its place on the screen while the model turns; a zoom goes towards it, and brings it
// to the middle on its way.
//
// Which point (_find):
//   a part is picked            its own middle, in the middle of the picture (the viewer's pivot, _stepPivot, as before);
//                               moved sideways by her since: the part's middle where it stands
//   a landmark is open, a Play  the place that the view was put on (spot), as before; moved sideways since: that place where
//                               it stands
//   all that is shown is in     its middle (nothing hidden: the model's own middle, as before)
//   the picture
//   only some of it is          the middle of what is in the picture, no deeper in it than the picture is wide: close up on
//                               a hand the hand, not the belly
//
// When it is looked for (ask): what is shown has changed, she moved the view sideways, or she came nearer or went further
// away (so near the elbow that the arm's middle is what fills the picture, that point would turn the bone out of it). A flight
// of the camera that goes to something (a pick, "Only this", a region) ends it: the target is on it then.
import * as THREE from 'three';

const NEAR_IT = 0.001;      // metres: a point this near to the target is the target
const ALL_IN = 0.98;        // so much of what is shown inside the free area: all of it is in the picture
const FEW = 12;             // points in the picture under which the model is asked by a ray
const MOST = 4000;          // points looked at, about
const NEARER = 1.2;         // so many times nearer or further: looked for again
const v1 = new THREE.Vector3(), v2 = new THREE.Vector3(), v3 = new THREE.Vector3(), q1 = new THREE.Quaternion(), m1 = new THREE.Matrix4();

export class Anchor {
  constructor( viewer ) {
    this.v = viewer;
    this.at = null;         // the point (world), or null: the controls' target
    this.asked = null;      // to be looked for: 'shown' (other parts are shown, or another distance), 'moved' (she moved the view sideways)
    this.zoomed = 1;        // how much nearer or further she has come since it was looked for
    this.near = Infinity;   // how near to it the camera may come, metres (viewer._zoomLimit)
    this.scale = 1;         // see reach()
    this.spot = null;       // { id, off }: the view was put on this place of the picked part (off its pivot), by a flight
    this.turned = new THREE.Vector3(); // how far this gesture's turning round it has moved the target (no sideways move of hers)
    this._target = new THREE.Vector3(); // where the target was left: moved by someone else, the point is no longer meant
    const c = viewer.controls, step = c.update.bind( c );
    c.update = ( dt ) => this._step( step, dt );
  }

  ask( why = 'shown' ) { if ( this.asked !== 'moved' ) this.asked = why; }

  // Another part is picked, or none. The target goes back to the distance it had before the point was looked for: the view goes
  // to a picked part at the distance of the target, and with the point's own, deeper one every pick stood further back
  leave() {
    const v = this.v, c = v.controls, cam = v.camera;
    this.at = this.spot = null;
    if ( this.scale !== 1 && ! v.tween ) {
      const to = v1.copy( c.target ).sub( cam.position ).multiplyScalar( this.scale - 1 );
      this.scale = 1;
      c.target.add( to );
      c._lastTargetPosition?.copy( c.target );
      v._held?.target.add( to ); // (no sideways move of hers)
    }
    this.ask();
  }
  // a flight puts the view on a place (world), null: not on any
  put( place ) {
    const v = this.v, id = v.selected;
    this.spot = place && id && v.parts.get( id )?.mesh ? { id, off: place.clone().sub( v._pivotPoint( id ) ) } : null;
  }
  // the camera goes somewhere by itself. ask: to a view of the whole, where some parts may be hidden
  drop( ask = false ) {
    this.at = null;
    this.asked = ask && ! this._all( true ) ? 'shown' : null;
    this.zoomed = 1;
    if ( this.near < Infinity ) { this.near = Infinity; this.v._zoomLimit(); }
  }

  // She has come nearer or gone further away, by so many times
  came( by ) {
    this.zoomed *= by;
    if ( this.zoomed > NEARER || this.zoomed < 1 / NEARER ) this.ask();
  }

  // A view is put back that was looked at from so near: it may be again. (The point it was turned round is not kept with a
  // view: looked for)
  back( away ) {
    const c = this.v.controls;
    this.ask();
    if ( ! ( away < c.minDistance ) ) return;
    this.near = away; this.v._zoomLimit();
    c.minDistance = Math.min( c.minDistance, away ); // (at once, also while the parts are on their way apart)
  }

  // How far away what she looks at is, metres: the width of the lines and how fine a moving model is drawn go by it. That is
  // the distance to the target, but the target goes to another depth when the point is looked for, and no line may get
  // thinner in that moment: it stays, and becomes the distance to the target during the next zoom or flight.
  reach() { return this.v.camera.position.distanceTo( this.v.controls.target ) * this.scale; }

  // The parts shown. faded: with those that stand back for the picked one, but never what stands pale round "Only this"
  _shown( faded = false ) { return [ ...this.v.parts ].filter( ( [ , p ] ) => ! p.aux && ! p.missing && this._isShown( p, faded ) ); }
  _isShown( p, faded ) { return !! p.mesh && p.mesh.visible && ( ! p.away || faded && ! this.v.isRest( p ) ); }
  // nothing is hidden, by hand or with its layer
  _all( faded = false ) { for ( const p of this.v.parts.values() ) if ( ! p.aux && ! p.missing && ! this._isShown( p, faded ) ) return false; return true; }

  // ---- looked for: at the start of a gesture or a key ----
  settle() {
    const v = this.v, c = v.controls;
    if ( ! this.asked || v.tween || ! v.level || v.width < 8 || v.height < 8 ) return;
    const at = this._find();
    this.asked = null;
    this.at = null;
    this.zoomed = 1;
    if ( ! at ) return;
    const cam = v.camera, depth = v1.copy( at ).sub( cam.position ).dot( cam.getWorldDirection( v2 ) );
    if ( ! ( depth > 0.005 ) ) return;
    // (as near as to a part shown alone, and never further than where the camera stands. Not under 3.4 cm: the near plane would
    // come along, see _zoomLimit)
    this.near = Math.min( depth, cam.position.distanceTo( c.target ), Math.max( 0.034, this._thick + 0.02 ) );
    if ( at.distanceTo( c.target ) < NEAR_IT ) { v._zoomLimit(); return; }
    // the target goes to the point's own depth, along the line of sight: nothing moves in the picture, and a sideways move
    // follows the finger there
    this.scale *= cam.position.distanceTo( c.target ) / depth;
    c.target.copy( cam.position ).addScaledVector( v2, depth );
    this.at = at;
    this._target.copy( c.target );
    c._lastTargetPosition?.copy( c.target ); // (no move that the controls should tell of)
    v._zoomLimit();
  }

  _find() {
    const v = this.v, id = v.selected, p = id && v.parts.get( id );
    this._thick = 0;
    if ( v.stressCount !== 1 || ! v.pivotOnSelect || v.placed ) return null;
    if ( p && p.mesh && p.mesh.visible ) {
      if ( v._pivotHold !== id || ! this.at && this.asked !== 'moved' ) return null; // (where the view was put for it: by a pick, a Play)
      const mid = v._pivotPoint( id );
      if ( this.spot?.id === id ) mid.add( this.spot.off );
      if ( this._inFree( mid ) ) { this._thick = v.fitSphere( id )?.r || 0; return mid; }
    }
    return this.seen().at;
  }

  // the free area on the screen (px from the picture's middle, y up) and px to a metre at a metre's distance
  _frame() {
    const v = this.v, W = v.width, H = v.height, n = v.insets, k = H / 2 / Math.tan( v.camera.fov * Math.PI / 360 );
    const all = n.left + n.right > W - 40 || n.top + n.bottom > H - 40, i = all ? { left: 0, right: 0, top: 0, bottom: 0 } : n;
    return { k, x0: i.left - W / 2 - v.offset.x, x1: W / 2 - i.right - v.offset.x, y0: i.bottom - H / 2 + v.offset.y, y1: H / 2 - i.top + v.offset.y };
  }
  _inFree( point ) {
    const cam = this.v.camera, f = this._frame();
    const p = v1.copy( point ).sub( cam.position ).applyQuaternion( q1.copy( cam.quaternion ).invert() ), x = - p.x / p.z * f.k, y = - p.y / p.z * f.k;
    return p.z < 0 && x > f.x0 && x < f.x1 && y > f.y0 && y < f.y1;
  }

  // The middle of what is shown (world), wherever the picture is; null when nothing is
  middle( faded = false ) {
    const v = this.v, m = v.root.matrixWorld;
    if ( this._all( faded ) ) return v.center.clone().applyMatrix4( m );
    const box = new THREE.Box3();
    for ( const [ id, p ] of this._shown( faded ) ) box.union( this._box( id, p ) );
    return box.isEmpty() ? null : box.getCenter( new THREE.Vector3() ).applyMatrix4( m );
  }
  // a part's box where the part stands, spread or moved by a Play (model space)
  _box( id, p ) {
    const g = p.mesh.geometry;
    if ( ! g.boundingBox ) g.computeBoundingBox();
    return new THREE.Box3().copy( g.boundingBox ).applyMatrix4( p.mesh.matrix );
  }

  // Would all that is shown fit into the free area at the camera's distance, with its middle in the middle of it?
  fits( middle ) {
    const v = this.v, f = this._frame(), cam = v.camera, inv = q1.copy( cam.quaternion ).invert(), far = cam.position.distanceTo( v.controls.target );
    const w = ( f.x1 - f.x0 ) / 2, h = ( f.y1 - f.y0 ) / 2, m = v.root.matrixWorld;
    let most = 0;
    for ( const [ id, p ] of this._shown() ) {
      const b = this._box( id, p );
      for ( let i = 0; i < 8; i ++ ) {
        v1.set( i & 1 ? b.max.x : b.min.x, i & 2 ? b.max.y : b.min.y, i & 4 ? b.max.z : b.min.z ).applyMatrix4( m ).sub( middle ).applyQuaternion( inv );
        const d = far - v1.z;
        if ( d <= 0 ) return false;
        most = Math.max( most, Math.abs( v1.x ) / d * f.k / w, Math.abs( v1.y ) / d * f.k / h );
      }
    }
    return most < 1.1; // (the corners of the boxes stand out from the parts)
  }

  // What of the shown parts is in the free area: { at: the point (world) or null, share: how much of it all }
  seen() {
    const v = this.v, cam = v.camera, m = v.root.matrixWorld, f = this._frame(), list = [], half = Math.min( f.x1 - f.x0, f.y1 - f.y0 ) / 2;
    cam.updateMatrixWorld();
    const toCam = m1.multiplyMatrices( cam.matrixWorldInverse, m ), e = toCam.elements;
    // the parts whose ball touches the free area; of the others only how large they are counts
    let all = 0, near = 0;
    for ( const [ , p ] of this._shown() ) {
      const g = p.mesh.geometry, n = g.getAttribute( 'position' ).count;
      if ( ! g.boundingSphere ) g.computeBoundingSphere();
      all += n;
      const s = g.boundingSphere, r = s.radius, d = r - v1.copy( s.center ).applyMatrix4( p.mesh.matrix ).applyMatrix4( toCam ).z;
      if ( d <= 0 || v1.x * f.k > f.x1 * d + r * f.k || v1.x * f.k < f.x0 * d - r * f.k || v1.y * f.k > f.y1 * d + r * f.k || v1.y * f.k < f.y0 * d - r * f.k ) continue;
      list.push( [ g.getAttribute( 'position' ).array, n, p.mesh.matrix.elements ] );
      near += n;
    }
    if ( ! list.length ) return { at: null, share: 0 };
    // their points that are in it, and the box round those (model space)
    const every = Math.max( 1, Math.floor( near / MOST ) ), pts = [], box = new THREE.Box3();
    let looked = 0, count = 0;
    for ( const [ a, n, o ] of list ) for ( let i = 0; i < n; i += every ) {
      const X = a[ 3 * i ], Y = a[ 3 * i + 1 ], Z = a[ 3 * i + 2 ];
      const x = o[ 0 ] * X + o[ 4 ] * Y + o[ 8 ] * Z + o[ 12 ], y = o[ 1 ] * X + o[ 5 ] * Y + o[ 9 ] * Z + o[ 13 ], z = o[ 2 ] * X + o[ 6 ] * Y + o[ 10 ] * Z + o[ 14 ];
      const d = - ( e[ 2 ] * x + e[ 6 ] * y + e[ 10 ] * z + e[ 14 ] );
      looked ++;
      if ( d <= 0.001 ) continue;
      const sx = ( e[ 0 ] * x + e[ 4 ] * y + e[ 8 ] * z + e[ 12 ] ) / d * f.k, sy = ( e[ 1 ] * x + e[ 5 ] * y + e[ 9 ] * z + e[ 13 ] ) / d * f.k;
      if ( sx < f.x0 || sx > f.x1 || sy < f.y0 || sy > f.y1 ) continue;
      count ++;
      pts.push( sx, sy, d );
      box.expandByPoint( v1.set( x, y, z ) );
    }
    const share = count / looked * near / all;
    if ( share >= ALL_IN ) {
      const at = this.middle(), whole = new THREE.Box3();
      for ( const [ id, p ] of this._shown() ) whole.union( this._box( id, p ) );
      this._thick = whole.getSize( v1 ).length() / 2;
      return { at, share };
    }
    // close up: along the line of sight through their middle, no deeper behind the surface there than the picture is wide
    // (the more of the whole is in it, the deeper)
    const at = count >= FEW ? box.getCenter( new THREE.Vector3() ).applyMatrix4( toCam ) : null;
    const sx = at ? - at.x / at.z * f.k : ( f.x0 + f.x1 ) / 2, sy = at ? - at.y / at.z * f.k : ( f.y0 + f.y1 ) / 2;
    let front = this._front( f, sx, sy, half );
    if ( ! front && ! at ) return { at: count ? box.getCenter( new THREE.Vector3() ).applyMatrix4( m ) : null, share };
    if ( ! front ) { // (the surface cannot be asked yet: the nearest of those points)
      const by = [];
      for ( let i = 0; i < pts.length; i += 3 ) if ( Math.hypot( pts[ i ] - sx, pts[ i + 1 ] - sy ) < 0.4 * half ) by.push( pts[ i + 2 ] );
      if ( by.length < FEW ) for ( let i = 2; i < pts.length; i += 3 ) by.push( pts[ i ] );
      front = by.sort( ( a, b ) => a - b )[ Math.floor( by.length * 0.1 ) ];
    }
    const deep = Math.min( at ? Math.max( front, - at.z ) : Infinity, front + half * front / f.k / Math.max( 0.02, 1 - share ) );
    this._thick = deep - front;
    return { at: new THREE.Vector3( sx / f.k * deep, sy / f.k * deep, - deep ).applyMatrix4( cam.matrixWorld ), share };
  }

  // How deep the surface lies that is seen round a point of the picture: of nine looks the third nearest (a tendon in front of
  // the foot is what she looks at, not the foot), or null: nothing there, or the parts cannot be asked quickly yet
  _front( f, sx, sy, half ) {
    const v = this.v, cam = v.camera, depths = [], meshes = v.treesReady ? this._shown().map( ( [ , p ] ) => p.mesh ) : [];
    if ( ! meshes.length ) return null;
    for ( const i of [ 0, - 1, 1 ] ) for ( const j of [ 0, - 1, 1 ] ) {
      const x = Math.min( f.x1, Math.max( f.x0, sx + i * 0.35 * half ) ), y = Math.min( f.y1, Math.max( f.y0, sy + j * 0.35 * half ) );
      v2.set( x, y, - f.k ).normalize();
      const along = - v2.z;
      v.raycaster.set( cam.position, v2.applyQuaternion( cam.quaternion ) );
      const hit = v.raycaster.intersectObjects( meshes, false )[ 0 ];
      if ( hit ) depths.push( hit.distance * along );
    }
    return depths.length ? depths.sort( ( a, b ) => a - b )[ Math.min( 2, depths.length - 1 ) ] : null;
  }

  // ---- held: at every step of the controls ----
  _step( step, dt ) {
    const v = this.v, c = v.controls, cam = v.camera, far = cam.position.distanceTo( c.target );
    const nearer = () => {
      const by = cam.position.distanceTo( c.target ) / far;
      if ( Math.abs( by - 1 ) < 1e-9 || ! ( by > 0 ) || v.tween ) return;
      if ( this.scale !== 1 ) this.scale **= Math.min( by, 1 / by ) ** 2;
      this.came( by );
    };
    if ( ! this.at || v.tween || c.target.distanceToSquared( this._target ) > 1e-14 ) {
      if ( this.at && ! v.tween ) this.at = null; // (the camera was put somewhere else)
      const moved = step( dt );
      nearer();
      return moved;
    }
    const was = v3.copy( this.at ).sub( cam.position ).applyQuaternion( q1.copy( cam.quaternion ).invert() );
    const turn = q1.copy( cam.quaternion ), x = c.target.x, y = c.target.y, z = c.target.z;
    const moved = step( dt ), by = cam.position.distanceTo( c.target ) / far;
    nearer();
    if ( ! this.at ) return moved; // (someone who heard of the move sent the camera elsewhere)
    if ( ! turn.equals( cam.quaternion ) || Math.abs( by - 1 ) > 1e-12 ) {
      // where the camera has to stand for the point to be where it was in the picture, nearer by the zoom; coming nearer
      // brings it towards the middle. (What a sideways move did to both stays)
      this._place( this.at, was, by, cam.quaternion, v2 );
      v2.x += c.target.x - x; v2.y += c.target.y - y; v2.z += c.target.z - z;
      v2.sub( cam.position );
      cam.position.add( v2 ); c.target.add( v2 );
      this.turned.add( v2 );
      v._maxAt?.add( v2 ); // (nor does the farthest distance change with it)
      c._lastPosition?.copy( cam.position ); c._lastTargetPosition?.copy( c.target ); // (else the next step tells of a move)
    }
    this._target.copy( c.target );
    return moved;
  }
  // where the camera stands with the turn quat, for the point at that was at `was` in its own axes, its distance times `by`
  _place( at, was, by, quat, out ) {
    const aside = by < 1 ? by * by : by;
    return out.set( was.x * aside, was.y * aside, was.z * by ).applyQuaternion( quat ).negate().add( at );
  }

  // ---- held: during a flight of the keys (viewer.nudge) ----
  // what the flight needs: { at, was, far } (the point itself too: a pick during the flight ends the anchor's own)
  hold() {
    const cam = this.v.camera;
    return this.at && { at: this.at.clone(), was: this.at.clone().sub( cam.position ).applyQuaternion( q1.copy( cam.quaternion ).invert() ), far: cam.position.distanceTo( this.v.controls.target ) };
  }
  // the target that goes with a turn and a distance on that flight
  target( held, quat, radius ) {
    return this._place( held.at, held.was, radius / held.far, quat, new THREE.Vector3() ).add( v2.set( 0, 0, - radius ).applyQuaternion( quat ) );
  }
  // the target stands where the flight, or a tap that took back what it had turned, has put it
  keep() { this._target.copy( this.v.controls.target ); }
}
