// The point that turning and zooming go round (person, 2026-12-28: "everytime i make changes to the viewport like hiding
// specific parts regions layers, the viewport anchorpoint should readjust and update so that interacting with the model is
// seamless").
//
// The controls turn the camera round their own target, which always lies in the middle of the picture. With the whole body
// on that is its middle; with everything but an arm hidden the arm swung round an empty place, and a zoom went past it.
// Now the turn goes round what is seen. The picture does not move for it (a view and its angle stay as they are when parts,
// layers or regions come and go): the point is looked for when the next turn, zoom or key begins, and may lie anywhere in
// the picture. From then on it keeps its place on the screen while the model turns.
//
// Which point (_find):
//   a part is picked            its own middle, in the middle of the picture (the viewer's pivot, _stepPivot, as before);
//                               moved sideways by her since: the part's middle where it stands, or, so near that the part
//                               does not fit, what she has put in the middle of the picture
//   a landmark is open, a Play, the place that the view was put on (spot), as before; moved sideways since: that place where
//   a question's part           it stands
//   all that is shown is in     its middle (nothing hidden: the model's own middle, as before)
//   the picture
//   only some of it is          what stands in the middle of the picture, or, with nothing there, the middle of what is in the
//                               picture; no deeper in it than it is thick: close up on a hand the hand, not the belly
//
// A zoom goes to the middle of the picture, as it always has: what she has moved there stays there. Two things are added
// (_pull), and both only as far as she comes nearer or goes further away than she has been in this gesture (the two fingers
// of a sideways move are told of one after the other, so it is full of tiny zooms, in and out: those may not add up):
//   coming nearer               with nothing in the middle of the picture, because what stood there is hidden, what is left
//                               comes to the middle on the way, instead of going out of the picture
//   going further away          turned close up, the whole model stands beside the middle: it comes back to it on the way out,
//                               or to where she had moved it (own)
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
const MOVED = 30;           // px: moved so far sideways she has put the model where she wants it (two fingers never zoom quite straight)
const MIDDLE = 0.08;        // so much of the picture's half round its middle must hold something for something to stand there
const NEAREST = 0.05;       // metres from the surface with nothing picked: nearer it is one patch of colour
const v1 = new THREE.Vector3(), v2 = new THREE.Vector3(), v3 = new THREE.Vector3(), v4 = new THREE.Vector3(), v5 = new THREE.Vector3(), q1 = new THREE.Quaternion(), q2 = new THREE.Quaternion(), m1 = new THREE.Matrix4();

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
    this.inward = false;    // nothing stands in the middle of the picture: the point comes there as she comes nearer
    this.home = null;       // { at, far }: what stands in the middle (but for own) when all of it is in the picture, from that far on
    this.own = new THREE.Vector2();   // how far beside the middle she has moved that herself, metres to the right and up
    this.panned = new THREE.Vector2(); // and by how many px, since what is shown has changed or the camera went somewhere by itself
    this.fresh = false;     // what is shown has changed since the point was looked for
    this.low = this.high = 0; // the nearest and the farthest she has been in this gesture
    this._target = new THREE.Vector3(); // where the target was left: moved by someone else, the point is no longer meant
    const c = viewer.controls, step = c.update.bind( c );
    c.update = ( dt ) => this._step( step, dt );
  }

  ask( why = 'shown' ) { if ( this.asked !== 'moved' ) this.asked = why; }
  // other parts are drawn than before
  changed() {
    this.fresh = true;
    if ( this.spot && ! this.spot.id && ! this.v._asked?.size ) this.spot = null; // (a region framed, then hidden)
    this.ask();
  }
  _forget() { this.at = this.home = null; this.own.set( 0, 0 ); this.panned.set( 0, 0 ); this.inward = false; }

  // Another part is picked, or none. The target goes back to the distance it had before the point was looked for: the view goes
  // to a picked part at the distance of the target, and with the point's own, deeper one every pick stood further back
  leave() {
    const v = this.v, c = v.controls, cam = v.camera;
    this._forget(); this.spot = null;
    if ( this.scale !== 1 && ! v.tween ) {
      const to = v1.copy( c.target ).sub( cam.position ).multiplyScalar( this.scale - 1 );
      this.scale = 1;
      c.target.add( to );
      c._lastTargetPosition?.copy( c.target );
      v._held?.target.add( to ); // (no sideways move of hers)
    }
    this.ask();
  }
  // a flight puts the view on a place (world), null: not on any. (With nothing picked: a region from the list, the part a
  // question asks about)
  put( place ) {
    const v = this.v, id = v.selected;
    if ( ! place ) this.spot = null;
    else if ( id ) this.spot = v.parts.get( id )?.mesh ? { id, off: place.clone().sub( v._pivotPoint( id ) ) } : null;
    else this.spot = { id: null, off: place.clone() };
  }
  // the camera goes somewhere by itself. ask: to a view of the whole, where some parts may be hidden
  drop( ask = false ) {
    this._forget();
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
    this.panned.set( MOVED + 1, 0 ); // (as she had put it; other parts may be shown than then)
    this.fresh = true;
    this.ask( 'moved' );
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
    const v = this.v, c = v.controls, cam = v.camera;
    this.low = this.high = cam.position.distanceTo( c.target );
    if ( ! this.asked || v.tween || ! v.level || v.width < 8 || v.height < 8 ) return;
    const at = this._find();
    this.asked = null;
    this.fresh = false;
    this.at = null;
    this.zoomed = 1;
    this._target.copy( c.target );
    if ( ! at ) return;
    const depth = v1.copy( at ).sub( cam.position ).dot( cam.getWorldDirection( v2 ) );
    if ( ! ( depth > 0.005 ) ) return;
    // (as near as to a part shown alone, and never further than where the camera stands. Not under 3.4 cm: the near plane would
    // come along, see _zoomLimit)
    this.near = Math.min( depth, this.low, Math.max( 0.034, this._thick + ( v.selected ? 0.02 : NEAREST ) ) );
    if ( at.distanceTo( c.target ) < NEAR_IT ) { v._zoomLimit(); return; }
    // the target goes to the point's own depth, along the line of sight: nothing moves in the picture, and a sideways move
    // follows the finger there
    this.scale *= this.low / depth;
    c.target.copy( cam.position ).addScaledVector( v2, depth );
    this.at = at;
    this.low = this.high = depth;
    this._target.copy( c.target );
    c._lastTargetPosition?.copy( c.target ); // (no move that the controls should tell of)
    v._zoomLimit();
  }

  _find() {
    const v = this.v, id = v.selected, p = id && v.parts.get( id ), spot = this.spot?.id === ( id || null ) ? this.spot : null;
    this._thick = 0;
    this.inward = false;
    if ( v.stressCount !== 1 || ! v.pivotOnSelect || v.placed ) { this.home = null; return null; }
    // (a region she has moved aside is looked at like the rest; the part a question asks about stays what it is about)
    if ( id ? p?.mesh?.visible : spot && ( v._asked?.size || this.panned.length() <= MOVED ) ) {
      if ( id && v._pivotHold !== id || ! this.at && this.asked !== 'moved' ) { this.home = null; return null; } // (where the view was put for it: by a pick, a Play)
      const mid = id ? v._pivotPoint( id ) : spot.off.clone();
      if ( id && spot ) mid.add( spot.off );
      const near = id && ! this._fitsIn( id, p ) ? this.seen() : null;
      if ( near?.middle ) return this._goHome( near.at, near.at, 'middle' );
      if ( this._inFree( mid ) ) { this._thick = id && v.fitSphere( id )?.r || 0; return this._goHome( mid, mid, 'here' ); }
      if ( near ) return this._goHome( near.at, near.at && this.middle(), 'here' );
    }
    const s = this.seen(), all = s.share >= ALL_IN;
    if ( ! s.at ) { this.home = null; return null; }
    // (what she had moved to the middle is hidden: no longer where she wants it)
    if ( this.fresh && ! s.middle ) { this.panned.set( 0, 0 ); this.own.set( 0, 0 ); }
    const moved = this.panned.length() > MOVED;
    this.inward = ! s.middle && ! moved;
    if ( ! moved ) return this._goHome( s.at, all ? s.at : this.middle() );
    if ( all ) return this._goHome( s.at, s.at, 'here' );
    if ( this.asked === 'moved' || this.fresh || ! this.home ) return s.middle ? this._goHome( s.at, s.at, 'middle' ) : this._goHome( s.at, this.middle(), 'here' );
    return s.at;
  }
  // home: what is to be in the middle of the picture from further away. place: 'middle': right there; 'here': where it stands
  // now, she has put it there; else but for the little that she has moved it
  _goHome( at, home, place ) {
    const v = this.v;
    this.home = home ? { at: home.clone(), far: v.ballDistance( this._radius(), v.section.homeFill ) } : null;
    if ( home && place === 'here' ) this.own.copy( this._local( home, v1 ) );
    else if ( place ) this.own.set( 0, 0 );
    return at;
  }
  // a point in the camera's own axes (metres to the right, up, and behind it)
  _local( point, out ) { const cam = this.v.camera; return out.copy( point ).sub( cam.position ).applyQuaternion( q1.copy( cam.quaternion ).invert() ); }
  // half the size of all that is shown
  _radius() {
    const whole = new THREE.Box3();
    for ( const [ id, p ] of this._shown() ) whole.union( this._box( id, p ) );
    return whole.isEmpty() ? 0 : whole.getSize( v1 ).length() / 2;
  }
  // is all of a part in the free area (the corners of its box, which stand out a little)?
  _fitsIn( id, p ) {
    const v = this.v, f = this._frame(), b = this._box( id, p ), m = v.root.matrixWorld;
    for ( let i = 0; i < 8; i ++ ) {
      const q = this._local( v2.set( i & 1 ? b.max.x : b.min.x, i & 2 ? b.max.y : b.min.y, i & 4 ? b.max.z : b.min.z ).applyMatrix4( m ), v1 ), x = - q.x / q.z * f.k, y = - q.y / q.z * f.k;
      if ( q.z >= 0 || x < f.x0 * 1.1 || x > f.x1 * 1.1 || y < f.y0 * 1.1 || y > f.y1 * 1.1 ) return false;
    }
    return true;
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

  // What of the shown parts is in the free area: { at: the point (world) or null, share: how much of it all, middle: does
  // something stand in the middle of the picture }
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
    if ( ! list.length ) return { at: null, share: 0, middle: false };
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
    // what stands in the middle of the picture, where the camera looks: how deep its surface lies, or null
    const by = ( x, y, r ) => { const out = []; for ( let i = 0; i < pts.length; i += 3 ) if ( Math.hypot( pts[ i ] - x, pts[ i + 1 ] - y ) < r * half ) out.push( pts[ i + 2 ] ); return out.sort( ( a, b ) => a - b ); };
    const mid = v.treesReady ? this._front( f, 0, 0, MIDDLE * half ) : by( 0, 0, 1.5 * MIDDLE )[ 0 ] ?? null, middle = mid !== null;
    if ( share >= ALL_IN ) {
      const at = this.middle();
      this._thick = this._radius();
      return { at, share, middle };
    }
    // close up: along the line of sight through it, half as deep in it as it is thick there (its points one behind the other,
    // up to a gap: behind a hand the thigh)
    if ( middle ) {
      const wide = half * mid / f.k;
      let back = mid;
      for ( const d of by( 0, 0, 0.35 ) ) if ( d > back ) { if ( d - back > 0.25 * wide ) break; back = d; }
      const deep = Math.min( ( mid + back ) / 2, mid + wide / Math.max( 0.02, 1 - share ) );
      this._thick = deep - mid;
      return { at: new THREE.Vector3( 0, 0, - deep ).applyMatrix4( cam.matrixWorld ), share, middle };
    }
    // nothing there: along the one through the middle of what is in the picture, no deeper behind the surface there than the
    // picture is wide (the more of the whole is in it, the deeper)
    const at = count >= FEW ? box.getCenter( new THREE.Vector3() ).applyMatrix4( toCam ) : null;
    const sx = at ? - at.x / at.z * f.k : ( f.x0 + f.x1 ) / 2, sy = at ? - at.y / at.z * f.k : ( f.y0 + f.y1 ) / 2;
    let front = this._front( f, sx, sy, 0.35 * half );
    if ( ! front && ! at ) return { at: count ? box.getCenter( new THREE.Vector3() ).applyMatrix4( m ) : null, share, middle };
    if ( ! front ) { // (the surface cannot be asked yet: the nearest of those points)
      let all = by( sx, sy, 0.4 );
      if ( all.length < FEW ) all = by( 0, 0, Infinity );
      front = all[ Math.floor( all.length * 0.1 ) ];
    }
    const deep = Math.min( at ? Math.max( front, - at.z ) : Infinity, front + half * front / f.k / Math.max( 0.02, 1 - share ) );
    this._thick = deep - front;
    return { at: new THREE.Vector3( sx / f.k * deep, sy / f.k * deep, - deep ).applyMatrix4( cam.matrixWorld ), share, middle };
  }

  // How deep the surface lies that is seen round a point of the picture: of nine looks the third nearest (a tendon in front of
  // the foot is what she looks at, not the foot), or null: nothing there, or the parts cannot be asked quickly yet
  _front( f, sx, sy, round ) {
    const v = this.v, cam = v.camera, depths = [], meshes = v.treesReady ? this._shown().map( ( [ , p ] ) => p.mesh ) : [];
    if ( ! meshes.length ) return null;
    for ( const i of [ 0, - 1, 1 ] ) for ( const j of [ 0, - 1, 1 ] ) {
      const x = Math.min( f.x1, Math.max( f.x0, sx + i * round ) ), y = Math.min( f.y1, Math.max( f.y0, sy + j * round ) );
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
    if ( ! v.tween && ( this.at || this.home ) && c.target.distanceToSquared( this._target ) > 1e-14 ) this.at = this.home = null; // (the camera was put somewhere else)
    const held = ! v.tween && ( this.at || this.home ), at = held && this.at, was = at && this._local( at, v3 );
    const turn = q2.copy( cam.quaternion ), old = v4.copy( c.target );
    const moved = step( dt ), by = cam.position.distanceTo( c.target ) / far, zoom = Math.abs( by - 1 ) > 1e-9 && by > 0;
    if ( zoom && ! v.tween ) {
      if ( this.scale !== 1 ) this.scale **= Math.min( by, 1 / by ) ** 2;
      this.came( by );
    }
    if ( ! held || v.tween || at !== this.at || ! this.home && ! at ) return moved; // (someone who heard of the move sent the camera elsewhere)
    // her sideways move: how far the target went
    const pan = v5.copy( c.target ).sub( old );
    v2.set( 0, 0, 0 );
    // the camera goes where the point is seen in the place it had in the picture, nearer by the zoom. (What a sideways move did stays)
    if ( at && ( zoom || ! turn.equals( cam.quaternion ) ) ) this._place( at, was, by, cam.quaternion, v2 ).add( pan ).sub( cam.position );
    if ( pan.lengthSq() > 0 ) {
      pan.applyQuaternion( q1.copy( cam.quaternion ).invert() );
      this.own.x -= pan.x; this.own.y -= pan.y;
      const k = this._frame().k / ( far * by );
      this.panned.x += pan.x * k; this.panned.y += pan.y * k;
    }
    if ( zoom ) {
      cam.position.add( v2 );
      const to = this._pull( far * by, this.low, this.high, at && this._local( at, v1 ), this.home && this._local( this.home.at, v5 ), this.own, this.home, v3 ).applyQuaternion( cam.quaternion );
      cam.position.sub( v2 );
      v2.add( to );
      this.low = Math.min( this.low, far * by ); this.high = Math.max( this.high, far * by );
    }
    if ( v2.lengthSq() > 0 ) {
      cam.position.add( v2 ); c.target.add( v2 );
      this.turned.add( v2 );
      v._maxAt?.add( v2 ); // (nor does the farthest distance change with it)
      c._lastPosition?.copy( cam.position ); c._lastTargetPosition?.copy( c.target ); // (else the next step tells of a move)
    }
    this._target.copy( c.target );
    return moved;
  }
  // where the camera stands with the turn quat, for the point at that was at `was` in its own axes, its distance times `by`: a
  // zoom to the middle of the picture
  _place( at, was, by, quat, out ) { return out.set( was.x, was.y, was.z * by ).applyQuaternion( quat ).negate().add( at ); }
  // How far the camera goes sideways (its own axes) with a zoom to the distance d, from between low and high, where it does
  // not. at, home: where those two are seen now, or null
  _pull( d, low, high, at, home, own, to, out ) {
    out.set( 0, 0, 0 );
    if ( d < low && this.inward && at ) { const less = 1 - ( d / low ) ** 2; out.x += at.x * less; out.y += at.y * less; }
    // (there when all of it is in the picture, but not much faster than the picture gets smaller)
    if ( d > high && home ) { const less = 1 - Math.max( ( high / d ) ** 4, high < to.far ? ( to.far - d ) / ( to.far - high ) : 0 ); out.x += ( home.x - own.x ) * less; out.y += ( home.y - own.y ) * less; }
    return out;
  }

  // ---- held: during a flight of the keys (viewer.nudge) ----
  // what the flight needs (of its own: a pick during the flight ends the anchor's)
  hold() {
    if ( ! this.at && ! this.home ) return null;
    const cam = this.v.camera, at = ( this.at || this.v.controls.target ).clone();
    return { at, was: this._local( at, new THREE.Vector3() ), far: cam.position.distanceTo( this.v.controls.target ), home: this.home && this._local( this.home.at, new THREE.Vector3() ), to: this.home, own: this.own.clone() };
  }
  // the target that goes with a turn and a distance on that flight
  target( held, quat, radius ) {
    const side = this._pull( radius, held.far, held.far, held.was, held.home, held.own, held.to, v1 );
    side.z -= radius;
    return this._place( held.at, held.was, radius / held.far, quat, new THREE.Vector3() ).add( side.applyQuaternion( quat ) );
  }
  // the target stands where the flight, or a tap that took back what it had turned, has put it
  keep() { this._target.copy( this.v.controls.target ); }
}
