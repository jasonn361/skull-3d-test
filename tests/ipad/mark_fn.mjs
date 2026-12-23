// The page side of the iPad check "showmark": where an open landmark is on the screen now.
// Gives { in, px, seen, pressed }: in, the share of its points (an item over several bones: of all its pieces) that lie in
// the free part of the picture, under no bar, panel or card; px, CSS px2 of its paint there that its own bone does not
// hide; seen, the share of that which no other part hides either (null: nothing of it can be seen from here, two joint
// surfaces that face each other); pressed, whether its "Show on model" button reads as pressed.
export const markNow = async () => {
  const THREE = await import( 'three' );
  const app = window.skullApp, v = app.viewer, lm = app.landmarks, entry = lm.byId.get( lm.active );
  if ( ! entry ) return null;
  const cam = v.camera, eye = cam.position, box = v.canvas.getBoundingClientRect(), ray = new THREE.Raycaster();
  cam.updateMatrixWorld(); ray.firstHitOnly = true;
  const bars = [ '#topbar', '#layer-bar', '#cut-bar', '#card' ].map( ( s ) => document.querySelector( s )?.getBoundingClientRect() ).filter( ( b ) => b?.width && b.height );
  const scale = v.height / 2 / Math.tan( THREE.MathUtils.degToRad( cam.fov ) / 2 ), others = v.pickables();
  const at = new THREE.Vector3(), way = new THREE.Vector3(), normal = new THREE.Vector3();
  let n = 0, free = 0, own = 0, all = 0;
  const pieces = entry.card.whole === true ? lm.byCard.get( entry.card.id ) : [ entry ];
  for ( const piece of pieces ) {
    const mesh = v.parts.get( piece.part )?.mesh, paint = lm.regions.paintOf( piece.id );
    if ( ! mesh || ! paint?.points.length ) continue;
    mesh.updateWorldMatrix( true, false );
    const turn = new THREE.Matrix3().getNormalMatrix( mesh.matrixWorld ), step = Math.max( 1, Math.floor( paint.points.length / ( pieces.length > 1 ? 30 : 150 ) ) );
    for ( let i = 0; i < paint.points.length; i += step ) {
      const q = paint.points[ i ];
      n ++;
      at.copy( q.at ).applyMatrix4( mesh.matrixWorld ); way.subVectors( at, eye );
      const far = way.length(), faces = - normal.copy( q.normal ).applyMatrix3( turn ).normalize().dot( way ) / far;
      const c = at.clone().project( cam ), x = box.left + ( c.x + 1 ) / 2 * v.width, y = box.top + ( 1 - c.y ) / 2 * v.height;
      if ( Math.abs( c.x ) > 1 || Math.abs( c.y ) > 1 || Math.abs( c.z ) > 1 || bars.some( ( b ) => x > b.left && x < b.right && y > b.top && y < b.bottom ) ) continue;
      free ++;
      if ( faces <= 0 ) continue;
      ray.set( eye, way.divideScalar( far ) ); ray.near = 0; ray.far = far - 0.0002;
      if ( ray.intersectObject( mesh, false ).length ) continue;
      const px = paint.area * step * faces * ( scale / far / 1000 ) ** 2;
      own += px;
      ray.far = far - 0.00001;
      if ( ! ray.intersectObjects( others.filter( ( m ) => m !== mesh ), false ).length ) all += px;
    }
  }
  return { id: entry.id, in: n ? + ( free / n ).toFixed( 2 ) : 0, px: Math.round( own ), seen: own > 1 ? + ( all / own ).toFixed( 2 ) : null, shown: v.shownCount(),
    pressed: document.querySelector( '.landmark-show' )?.getAttribute( 'aria-pressed' ) === 'true' };
};

// until the camera, the spread and what follows them have come to rest
export const markRest = async () => {
  const v = window.skullApp.viewer, wait = ( ms ) => new Promise( ( r ) => setTimeout( r, ms ) );
  await wait( 60 );
  for ( let i = 0, n = 0; i < 400 && n < 5; i ++ ) { await wait( 50 ); n = v.tween || v._ap.anim || v._planJob || v._turn || v._apartWait || v._offT || v._kivWant || v._moving ? 0 : n + 1; }
};
