// 2026-12-15 (his ask): the view of a 3D picture on a note page changed in place. Loaded only when
// "Đổi góc nhìn" is tapped (note_page.js imports it then). Nothing here makes a second WebGL context
// (an old iPad has room for few): the app's own viewer draws, at the picture's size, while the note
// page covers the 3D view. Its canvas is lent to the picture's frame meanwhile (lend, below), under a plain
// 2D canvas that takes the touches and carries the landmarks' names. When the edit ends, the canvas goes
// home and the viewer gets back its camera, size, scene (hidden parts, selection, spread) and look.
//
// meta (stored with the picture's JPEG, note_page.js picMeta): { v: 1, kind: 'part' | 'view', section,
// part, selected, hidden, apart: { on, id, way } (way: js/still.js), look: { mode, theme, outlines },
// cam: { p, t, up (3 numbers each), fov (degrees), aspect } }: a camera with no view offset whose whole
// picture at that aspect is the stored still.
import * as THREE from 'three';
import { shared } from './cel-material.js';
import { canTakeStill, currentView, showView, freeViewer, showAlone, noPale } from './still.js';
import { KEEP } from './far.js';
import { okPicView as okMeta } from './notes_store.js';
import { PLACES, castThen } from './places.js';
import { nowId } from './content.js';

const DEG = Math.PI / 180;

// The viewer's own canvas in a window of the notes, right under the window's canvas (over) and always of its
// size: what is drawn on it is on the screen, nothing is copied. (Each frame used to be copied into the
// window's canvas. For a copy the page has to wait until the chip has finished the frame: in the tests' browser
// 229 of a frame's 232 ms, 2026-12-23.) Returns { follow(), home() }.
function lend( v, over ) {
  const c = v.canvas, at = { parent: c.parentNode, next: c.nextSibling, tab: c.getAttribute( 'tabindex' ), hidden: c.getAttribute( 'aria-hidden' ) };
  const was = {}, set = ( k, x ) => { if ( ! ( k in was ) ) was[ k ] = c.style[ k ]; c.style[ k ] = x; };
  const css = getComputedStyle( over ), loose = css.position === 'absolute', o = over.style;
  let size = '';
  // (a canvas of the window that is placed by its style alone keeps its percentages, so the two change size together)
  const follow = () => {
    const now = o.top + '|' + o.width + '|' + o.height;
    if ( now === size ) return;
    size = now;
    const w = over.offsetWidth, h = over.offsetHeight;
    set( 'left', loose ? '0' : over.offsetLeft + 'px' ); set( 'top', loose ? o.top || '0' : over.offsetTop + 'px' );
    set( 'width', loose ? o.width || '100%' : w + 'px' ); set( 'height', loose ? o.height || '100%' : h + 'px' );
    // the window's background, as paint() makes it for a still (in the page's own colours: light and dark are followed)
    set( 'backgroundImage', `radial-gradient(circle ${ Math.round( Math.max( w, h ) * 0.6 ) }px at 50% 45%, rgba(120,136,160,0.30), rgba(120,136,160,0) 70%), linear-gradient(180deg, var(--bg1, #1d222b), var(--bg2, #11151b))` );
  };
  v.lent = true; // (Viewer.resize: the window sizes it now)
  for ( const [ k, x ] of [ [ 'position', 'absolute' ], [ 'right', 'auto' ], [ 'bottom', 'auto' ], [ 'pointerEvents', 'none' ], [ 'visibility', 'visible' ], [ 'borderRadius', css.borderRadius ] ] ) set( k, x );
  if ( css.position === 'static' ) o.position = 'relative'; // (so it lies above)
  o.background = 'none';
  c.tabIndex = - 1; c.setAttribute( 'aria-hidden', 'true' );
  over.before( c );
  c.hidden = false;
  follow();
  return {
    follow,
    home() {
      if ( ! v.lent ) return;
      v.lent = false;
      for ( const [ k, x ] of Object.entries( was ) ) c.style[ k ] = x;
      for ( const [ k, x ] of [ [ 'tabindex', at.tab ], [ 'aria-hidden', at.hidden ] ] ) if ( x === null ) c.removeAttribute( k ); else c.setAttribute( k, x );
      // (under a note page the 3D view is hidden, js/note_page.js)
      c.hidden = document.documentElement.classList.contains( 'np-open' );
      if ( at.parent ) at.parent.insertBefore( c, at.next && at.next.parentNode === at.parent ? at.next : at.parent.firstChild );
    },
  };
}

// One edit. canvas: the 2D canvas in the frame (its pixel size is set here). aspect: the frame's
// width over its height. Returns the session, or null when the 3D view cannot draw now.
// 2026-12-16 (his ask: the model beside the notes): a view of one part alone, from the way the 3D
// view looks at it now, the part filling the frame (the small model in a note page's corner)
// ids: a part, or the parts of a preset group (2026-12-17): shown together, alone, round all of them
export function partMeta( app, ids ) {
  const v = app.viewer, list = ( Array.isArray( ids ) ? ids : [ ids ] ).filter( ( id ) => v && v.parts.get( id )?.mesh );
  if ( ! list.length ) return null;
  const box = new THREE.Box3();
  for ( const id of list ) box.expandByObject( v.parts.get( id ).mesh );
  const sphere = box.getBoundingSphere( new THREE.Sphere() );
  if ( ! isFinite( sphere.radius ) || sphere.radius <= 0 ) return null;
  const cam = v.camera, dir = cam.position.clone().sub( v.controls.target ).normalize();
  const fov = 30, dist = sphere.radius / Math.sin( fov * DEG / 2 ) * 1.08;
  const p = sphere.center.clone().add( dir.multiplyScalar( dist ) );
  const cv = currentView( app );
  const r5 = ( a ) => a.toArray().map( ( x ) => Math.round( x * 1e5 ) / 1e5 );
  return { v: 1, kind: 'part', section: app.section.id, part: list[ 0 ], selected: cv.selected || null, hidden: cv.hidden || [], ...( cv.only ? { only: cv.only } : {} ),
    apart: cv.apart, look: cv.look || null, solo: list[ 0 ], ...( list.length > 1 ? { soloParts: list } : {} ), keep: true, places: PLACES,
    cam: { p: r5( p ), t: r5( sphere.center ), up: r5( cam.up ), fov, aspect: 1 } };
}
// opts (2026-12-16, notes pinned in 3D): onFrame( cam ) after each frame (the page moves its pins);
// pinPart: the one part a pin may go on (the page's own part: no other part takes a pin, his ask);
// onPin( { p, n } | null ) after a tap while pinning is on (null: the tap missed that part)
export function openViewEdit( app, meta, canvas, aspect, cssSize, long = 480, opts = {} ) {
  if ( ! okMeta( meta ) || ! canTakeStill( app ) || meta.section !== app.section.id ) return null;
  freeViewer( app );
  const v = app.viewer, r = v.renderer, cam = v.camera, ctl = v.controls;
  const size = new THREE.Vector2();
  r.getSize( size );
  const was = {
    ratio: r.getPixelRatio(), w: size.x, h: size.y, vp: shared.uViewport.value.clone(),
    pos: cam.position.clone(), quat: cam.quaternion.clone(), up: cam.up.clone(), fov: cam.fov, aspect: cam.aspect, near: cam.near,
    view: cam.view && cam.view.enabled ? { ...cam.view } : null, target: ctl.target.clone(),
    scene: currentView( app ), spread: v.spreadOnSelect, suspended: v.suspended, theme: v.theme, look: v.lookMode, outlines: v.outlines, asked: v.outlinesAsked !== false,
  };
  // the viewer's own frames stop (its orbit, pivot and damping would move this camera)
  v.suspended = true;
  clearTimeout( v._restTimer ); clearTimeout( v._rafGuard );
  if ( v._raf ) { cancelAnimationFrame( v._raf ); v._raf = 0; }
  const finish = () => { try { if ( v._ap && v._ap.anim ) v._stepApart( performance.now() + 1e6 ); } catch ( e ) { /* as it is */ } };
  // the scene as it was when the picture was taken (no spread starts by itself meanwhile)
  v.spreadOnSelect = false;
  try {
    // keep: the scene as it is now (a landmark of a label page shown in place)
    if ( ! meta.keep ) showView( app, { section: meta.section, hidden: Array.isArray( meta.hidden ) ? meta.hidden : [], only: meta.only, selected: meta.selected || null,
      apart: meta.apart || { on: false }, look: null } );
    finish();
    const look = meta.look || {};
    if ( look.mode && look.mode !== v.lookMode ) v.setLook( look.mode );
    // (a picture's `outlines` is the user's switch when it was taken; a cut view draws no ink either way, as in js/main.js)
    if ( typeof look.outlines === 'boolean' && look.outlines !== ( v.outlinesAsked !== false ) ) v.setOutlines( look.outlines && ! app.section.cutOf, look.outlines );
    if ( look.theme && look.theme !== v.theme ) v.setTheme( look.theme );
  } catch ( e ) { /* drawn as the scene is */ }
  // solo: that part alone (no other part, no selection outline or x-ray, no comparison model), as a
  // part picture is drawn (note_page.js withFigure); lm: { id, colour }: that landmark's region painted
  // on it in that colour, with no name
  const solo = [];
  let soloWas = null, alone = null, pale = null;
  if ( meta.solo && v.parts.has( meta.solo ) ) {
    soloWas = { ghost: v.ghostOn, iso: shared.uIso.value, viewName: v._viewName };
    const keepIds = new Set( Array.isArray( meta.soloParts ) ? meta.soloParts : [ meta.solo ] );
    v.cover( keepIds );
    pale = noPale( v );
    for ( const p of v.parts.values() ) {
      if ( ! p.mesh ) continue;
      solo.push( [ p.mesh, p.mesh.visible ] );
      if ( p.hullMesh ) solo.push( [ p.hullMesh, p.hullMesh.visible ] );
    }
    alone = () => showAlone( v, keepIds );
    for ( const m of v.marks ) { solo.push( [ m, m.visible ] ); m.visible = false; }
    v.ghostOn = false; shared.uIso.value = 1; v._viewName = null;
  }
  const regions = app.landmarks && app.landmarks.regions;
  let lmWas = null;
  const lmId = meta.lm && meta.lm.id && nowId( meta.lm.id ); // (the landmark as it is called now)
  const lmPart = lmId && ( ( regions && regions.byId && regions.byId.get( lmId ) || {} ).part || meta.solo || meta.part );
  if ( lmPart && regions && typeof regions.setDisplay === 'function' ) {
    lmWas = regions.display;
    try {
      regions.setDisplay( { part: lmPart, ids: [ lmId ], selected: null, lang: lmWas && lmWas.lang, names: false, lines: true,
        colours: new Map( [ [ lmId, meta.lm.colour || '#d1343a' ] ] ) } );
    } catch ( e ) { lmWas = null; }
  }
  // the camera of the picture
  const st = {
    p: new THREE.Vector3().fromArray( meta.cam.p ), t: new THREE.Vector3().fromArray( meta.cam.t ),
    up: new THREE.Vector3().fromArray( meta.cam.up ).normalize(), fov: meta.cam.fov,
  };
  const d0 = st.p.distanceTo( st.t ) || 0.3;
  // 2026-12-17 (his ask: small parts as a tooth could not be looked at closely): the closest look is
  // a twelfth of the part's framing distance, whatever the main view's limit
  const near = Math.max( d0 / 12, 0.006 ), far = Math.max( d0, Math.min( Math.max( d0 * 6, v.section.maxDistance, v.fitDistance() * 1.3 ), 9 ) ); // (never nearer than the picture was taken from)
  // the live size: drawn as the still is (its CSS size, long px on its long side, so the lines have
  // the still's weight), with as many pixels as the frame has on the screen, but not past what an old
  // iPad keeps up with (1100 on the long side)
  const cw = aspect >= 1 ? long : Math.max( 24, Math.round( long * aspect ) ), ch = aspect >= 1 ? Math.max( 24, Math.round( long / aspect ) ) : long;
  // 2026-12-17 (his ask: the full and split views were "very pixelated"): those pass maxPx and get the
  // main view's own sharpness (its pixel ratio on the screen, up to maxPx on the long side)
  const dpr = Math.min( window.devicePixelRatio || 1, 2 ), sharp = opts.maxPx ? Math.min( dpr, v.highRatio || dpr ) : dpr;
  const px = Math.min( opts.maxPx || 1100, Math.max( cssSize.w, cssSize.h ) * sharp );
  const ratio = Math.max( 0.25, Math.min( opts.maxPx ? 4 : 2, px / Math.max( cw, ch ) ) );
  // (the window's own canvas has only the names on it, and the last picture once the 3D is gone from there)
  const full = () => { canvas.width = Math.round( cw * ratio ); canvas.height = Math.round( ch * ratio ); };
  if ( opts.names ) full(); else canvas.width = canvas.height = 1;
  const ctx = canvas.getContext( '2d' );
  const lent = lend( v, canvas );
  let raf = 0, closed = false, frames = 0, named = false;
  // One picture, high CSS px high. The window beside a page is a view like the main one: its lines go from far off. A part's picture
  // that is turned keeps them, as when it was taken; a picture of the view has those the main view shows from there (js/far.js)
  const lines = meta.keep ? 1 : meta.kind === 'part' ? KEEP : ( was.h > 100 ? was.h : 800 ) * Math.tan( meta.cam.fov * Math.PI / 360 ) / ( ch * Math.tan( was.fov * Math.PI / 360 ) );
  const render = ( high = ch ) => {
    if ( alone ) alone(); // (what is painted or loaded meanwhile sets every part's visibility again)
    shared.uNearer.value = lines * ch / high;
    try { v.renderNow(); } finally { shared.uNearer.value = 1; }
  };
  const place = ( w, h, k ) => {
    r.setPixelRatio( k );
    r.setSize( w, h, false );
    shared.uViewport.value.set( w, h );
  };
  const aim = ( asp ) => {
    // the up is kept square to the line of sight (a turn over the top goes on: no pole stops it)
    const f = st.t.clone().sub( st.p ).normalize();
    const right = f.clone().cross( st.up );
    if ( right.lengthSq() < 1e-10 ) right.set( 1, 0, 0 );
    right.normalize();
    st.up.copy( right.clone().cross( f ).normalize() );
    cam.position.copy( st.p );
    cam.up.copy( st.up );
    cam.lookAt( st.t );
    cam.fov = st.fov;
    cam.aspect = asp;
    cam.near = Math.max( 0.001, Math.min( 0.01, st.p.distanceTo( st.t ) * 0.25 ) );
    cam.clearViewOffset();
    cam.updateProjectionMatrix();
    cam.updateMatrixWorld( true );
    ctl.target.copy( st.t );
  };
  // 2026-12-17 (his asks): the notes' own 3D view (corner, split, full) has the main 3D view's background,
  // read from the page's colours each frame (a theme change follows); since the pictures were white
  // under a dark view, a picture taken (and one being turned) has that same background
  const appBg = () => {
    const cs = getComputedStyle( document.documentElement );
    return [ cs.getPropertyValue( '--bg1' ).trim() || '#1d222b', cs.getPropertyValue( '--bg2' ).trim() || '#11151b' ];
  };
  const paint = ( c2, w, h ) => {
    const [ a, b ] = appBg(), g = c2.createLinearGradient( 0, 0, 0, h );
    g.addColorStop( 0, a ); g.addColorStop( 1, b );
    c2.fillStyle = g; c2.fillRect( 0, 0, w, h );
    const s = c2.createRadialGradient( w / 2, h * 0.45, 0, w / 2, h * 0.45, Math.max( w, h ) * 0.6 );
    s.addColorStop( 0, 'rgba(120,136,160,0.30)' ); s.addColorStop( 0.7, 'rgba(120,136,160,0)' );
    c2.fillStyle = s; c2.fillRect( 0, 0, w, h );
  };
  const names = () => drawNames( ctx, canvas.width, canvas.height, canvas.width / Math.max( 1, cssSize.w ), Math.min( cssSize.w, cssSize.h ) );
  const draw = () => {
    raf = 0;
    if ( closed ) return;
    if ( ! canTakeStill( app ) ) return;
    try {
      const s = new THREE.Vector2();
      r.getSize( s );
      if ( s.x !== cw || s.y !== ch || r.getPixelRatio() !== ratio ) place( cw, ch, ratio );
      aim( cw / ch );
      lent.follow();
      render();
      if ( named ) ctx.clearRect( 0, 0, canvas.width, canvas.height );
      if ( opts.names ) named = names();
      frames ++;
      if ( opts.onFrame ) opts.onFrame( camNow() );
    } catch ( e ) { /* the next frame tries again */ }
  };
  // 2026-12-17 (his ask): the landmarks' names in the notes' own 3D views and 3D pictures, as on the main
  // view: each name in a column at the frame's left or right edge (always wholly inside the frame),
  // joined to its landmark by a line in its colour; a landmark that faces away or lies behind the bone
  // has no name. opts.names() gives the landmark ids to name (Core or All, as the switch is), or null
  const nameRay = new THREE.Raycaster();
  nameRay.firstHitOnly = true;
  const drawNames = ( ctx, W, H, k, side ) => {
    let ids = null;
    try { ids = opts.names(); } catch ( e ) { ids = null; }
    const reg = app.landmarks && app.landmarks.regions;
    if ( ! ids || ! ids.length || ! reg || ! reg.byId ) return false;
    // a small frame (the corner model) has no room for names
    if ( side < 240 ) return false;
    const eye = cam.position.clone(), seen = [], pick = v.pickables ? v.pickables() : [];
    const nm = new THREE.Matrix3(), w = new THREE.Vector3(), n = new THREE.Vector3(), d = new THREE.Vector3();
    for ( const id of ids ) {
      const rec = reg.byId.get( id ), part = rec && v.parts.get( rec.part ), mesh = part && part.mesh;
      if ( ! mesh || ! mesh.visible ) continue;
      mesh.updateWorldMatrix( true, false );
      nm.getNormalMatrix( mesh.matrixWorld );
      let best = null, bf = 0.08;
      for ( const sp of rec.spots ) {
        w.copy( sp.at ).applyMatrix4( mesh.matrixWorld );
        d.copy( eye ).sub( w );
        const f = n.copy( sp.normal ).applyMatrix3( nm ).normalize().dot( d ) / d.length();
        if ( f > bf ) { bf = f; best = w.clone(); }
      }
      if ( ! best ) continue;
      d.copy( best ).sub( eye );
      const dist = d.length();
      nameRay.set( eye, d.normalize() );
      nameRay.near = 0; nameRay.far = dist - Math.max( 0.0015, dist * 0.01 );
      if ( pick.length && nameRay.intersectObjects( pick, false ).length ) continue;
      const c = best.clone().project( cam );
      if ( Math.abs( c.z ) > 1 ) continue;
      const x = ( c.x + 1 ) * W / 2, y = ( 1 - c.y ) * H / 2;
      if ( x < 0 || x > W || y < 0 || y > H ) continue;
      let name = String( ( reg.nameOf && reg.nameOf( id ) ) || '' ).trim();
      if ( ! name ) continue;
      name = name.charAt( 0 ).toLocaleUpperCase() + name.slice( 1 );
      seen.push( { x, y, name, colour: rec.colour || '#2f6fdf', core: ! rec.extra, under: !! rec.under, size: rec.size || 0 } );
    }
    if ( ! seen.length ) return false;
    // the part's box on the screen: the names stand just beside it (not at the far edges of a wide frame)
    let bl = W, br = 0;
    for ( const pid of new Set( ids.map( ( id ) => reg.byId.get( id )?.part ).filter( Boolean ) ) ) {
      const m = v.parts.get( pid )?.mesh;
      if ( ! m || ! m.visible ) continue;
      const bb = new THREE.Box3().setFromObject( m );
      for ( const x of [ bb.min.x, bb.max.x ] ) for ( const y of [ bb.min.y, bb.max.y ] ) for ( const z of [ bb.min.z, bb.max.z ] ) {
        const c = new THREE.Vector3( x, y, z ).project( cam ), px = ( c.x + 1 ) * W / 2;
        bl = Math.min( bl, px ); br = Math.max( br, px );
      }
    }
    const fs = Math.round( 12.5 * k ), padX = Math.round( 6 * k ), boxH = Math.round( fs * 1.55 ), gap = Math.round( 4 * k ), edge = Math.round( 6 * k );
    const maxW = Math.round( W * 0.34 );
    ctx.save();
    ctx.font = '600 ' + fs + 'px ' + getComputedStyle( document.body ).fontFamily;
    ctx.textBaseline = 'middle';
    // a name too long for its column loses its words in brackets (an other name), then takes as many lines as it
    // needs (person, 2026-12-22: the text fits its box): the fewest that fit, about equally long; it is never cut
    const wide = ( t ) => Math.ceil( ctx.measureText( t ).width ) + padX * 2;
    const fit = ( t ) => {
      if ( wide( t ) <= maxW ) return [ t ];
      const bare = t.replace( /\s*\([^)]*\)\s*/g, ' ' ).trim();
      if ( bare && wide( bare ) <= maxW ) return [ bare ];
      const words = ( bare || t ).split( ' ' );
      // the lines when none may be wider than `room` (a word alone may)
      const into = ( room ) => { const lines = [ words[ 0 ] ]; for ( const w of words.slice( 1 ) ) { const next = lines[ lines.length - 1 ] + ' ' + w; if ( wide( next ) <= room ) lines[ lines.length - 1 ] = next; else lines.push( w ); } return lines; };
      let best = into( maxW );
      for ( let room = maxW - 2 * k; room > maxW / 2; room -= 2 * k ) { const l = into( room ); if ( l.length > best.length ) break; best = l; }
      return best;
    };
    const lineH = Math.round( fs * 1.2 );
    // as many names as the frame's height has room for in its two columns: the core ones, those of
    // what shows and the larger ones first
    seen.sort( ( a, b ) => Number( b.core ) - Number( a.core ) || Number( a.under ) - Number( b.under ) || b.size - a.size );
    const mid = br > bl ? ( bl + br ) / 2 : W / 2, cols = { l: [], r: [] }, used = { l: 0, r: 0 };
    const near = Math.round( 18 * k );
    for ( const q of seen ) {
      q.text = fit( q.name ); q.h = boxH + ( q.text.length - 1 ) * lineH; q.w = Math.max( ...q.text.map( wide ) );
      const want = q.x < mid ? 'l' : 'r', side = [ want, want === 'l' ? 'r' : 'l' ].find( ( s ) => ! cols[ s ].length || used[ s ] + gap + q.h <= H - edge * 2 );
      if ( side ) { used[ side ] += q.h + ( cols[ side ].length ? gap : 0 ); cols[ side ].push( q ); }
    }
    for ( const side of [ 'l', 'r' ] ) {
      const col = cols[ side ].sort( ( a, b ) => a.y - b.y );
      if ( ! col.length ) continue;
      // each name's end of its line
      for ( const q of col ) {
        q.lx = side === 'l' ? Math.max( edge, Math.min( W - edge - q.w, bl - near - q.w ) ) : Math.min( W - edge - q.w, Math.max( edge, br + near ) );
        q.ex = side === 'l' ? q.lx + q.w : q.lx;
      }
      // the names from top to bottom in this order: each level with its own spot as far as the ones above and
      // below it leave room
      const place = () => {
        const n = col.length, step = ( j ) => ( col[ j - 1 ].h + col[ j ].h ) / 2 + gap;
        const ys = col.map( ( q ) => Math.min( H - edge - q.h / 2, Math.max( edge + q.h / 2, q.y ) ) );
        for ( let j = 1; j < n; j ++ ) ys[ j ] = Math.max( ys[ j ], ys[ j - 1 ] + step( j ) );
        ys[ n - 1 ] = Math.min( ys[ n - 1 ], H - edge - col[ n - 1 ].h / 2 );
        for ( let j = n - 2; j >= 0; j -- ) ys[ j ] = Math.min( ys[ j ], ys[ j + 1 ] - step( j + 1 ) );
        col.forEach( ( q, j ) => { q.ey = ys[ j ]; } );
      };
      place();
      // no two lines cross: while two do, their names swap places (each swap makes the two lines shorter
      // together, so it ends)
      const turn = ( ax, ay, bx, by, cx, cy ) => Math.sign( ( bx - ax ) * ( cy - ay ) - ( by - ay ) * ( cx - ax ) );
      const cross = ( a, b ) => turn( a.x, a.y, a.ex, a.ey, b.x, b.y ) * turn( a.x, a.y, a.ex, a.ey, b.ex, b.ey ) < 0 && turn( b.x, b.y, b.ex, b.ey, a.x, a.y ) * turn( b.x, b.y, b.ex, b.ey, a.ex, a.ey ) < 0;
      const long = () => col.reduce( ( s, q ) => s + Math.hypot( q.x - q.ex, q.y - q.ey ), 0 );
      for ( let pass = 0, moved = true; moved && pass < 30; pass ++ ) {
        moved = false;
        for ( let i = 0; i < col.length; i ++ ) for ( let j = i + 1; j < col.length; j ++ ) {
          if ( ! cross( col[ i ], col[ j ] ) ) continue;
          const was = long(), a = col[ i ], b = col[ j ];
          col[ i ] = b; col[ j ] = a; place();
          if ( long() < was - 1e-6 ) moved = true; else { col[ i ] = a; col[ j ] = b; place(); }
        }
      }
      col.forEach( ( q ) => {
        const text = q.text, tw = q.w, bh = q.h, bx = q.lx, by = Math.round( q.ey - bh / 2 ), ax = q.ex, ay = q.ey;
        // the line (a thin dark edge under it, so a pale colour shows on the bone and on a light page too)
        ctx.lineCap = 'round';
        ctx.beginPath(); ctx.moveTo( ax, ay ); ctx.lineTo( q.x, q.y );
        ctx.strokeStyle = 'rgba(30,27,36,0.6)'; ctx.lineWidth = 2.8 * k; ctx.stroke();
        ctx.strokeStyle = q.colour; ctx.lineWidth = 1.6 * k; ctx.stroke();
        // the mark and the name as on the main model (css/landmarks.css .lm-label), in the light and in the dark look
        ctx.beginPath(); ctx.arc( q.x, q.y, 4.5 * k, 0, Math.PI * 2 ); ctx.fillStyle = 'rgba(30,27,36,0.55)'; ctx.fill();
        ctx.beginPath(); ctx.arc( q.x, q.y, 3.6 * k, 0, Math.PI * 2 );
        ctx.fillStyle = q.colour; ctx.fill(); ctx.lineWidth = 1.4 * k; ctx.strokeStyle = '#ffffff'; ctx.stroke();
        const pill = ( y ) => { ctx.beginPath(); if ( ctx.roundRect ) ctx.roundRect( bx, y, tw, bh, Math.min( boxH, bh ) / 2 ); else ctx.rect( bx, y, tw, bh ); };
        pill( by + 1.5 * k ); ctx.fillStyle = 'rgba(30,27,36,0.14)'; ctx.fill(); // (its shadow, without a blur: this is drawn at every turn)
        pill( by ); ctx.fillStyle = '#ffffff'; ctx.fill();
        if ( ! q.core ) ctx.setLineDash( [ 3.6 * k, 2.6 * k ] );
        ctx.lineWidth = 1.5 * k; ctx.strokeStyle = q.colour; ctx.lineCap = 'butt'; ctx.stroke(); ctx.setLineDash( [] );
        ctx.fillStyle = '#1e1b24'; ctx.textAlign = 'left';
        text.forEach( ( line, i ) => ctx.fillText( line, bx + padX, by + boxH / 2 + i * lineH + 0.5 * k ) );
      } );
    }
    ctx.restore();
    return true;
  };
  const ask = () => { if ( ! raf && ! closed ) raf = requestAnimationFrame( draw ); };
  // ---- the moves: one finger turns round the picture's centre, two fingers zoom and move it
  // 2026-12-17 (his ask: "the part gets cropped inside of that picture frame" when it is turned): while
  // she only turns (no zoom or move of her own yet), the part alone is framed again at each step, round
  // its box's centre and as close as it fits, so no side of it leaves the frame at any angle
  const soloIds = ( Array.isArray( meta.soloParts ) ? meta.soloParts : meta.solo ? [ meta.solo ] : [] ).filter( ( id ) => v.parts.get( id )?.mesh );
  let fitting = soloIds.length > 0;
  const corners = () => {
    const box = new THREE.Box3();
    for ( const id of soloIds ) box.expandByObject( v.parts.get( id ).mesh );
    if ( box.isEmpty() ) return null;
    const c = box.getCenter( new THREE.Vector3() ), out = [];
    for ( const x of [ box.min.x, box.max.x ] ) for ( const y of [ box.min.y, box.max.y ] ) for ( const z of [ box.min.z, box.max.z ] ) out.push( new THREE.Vector3( x, y, z ).sub( c ) );
    return { c, out };
  };
  let box0 = null;
  const fit = () => {
    if ( ! fitting ) return;
    box0 = box0 || corners();
    if ( ! box0 ) { fitting = false; return; }
    const f = st.t.clone().sub( st.p ).normalize(), u = st.up.clone().normalize(), rt = f.clone().cross( u ).normalize();
    const tv = Math.tan( st.fov * DEG / 2 ) * 0.9, th = tv * ( cw / ch );
    let d = 0;
    for ( const q of box0.out ) {
      const x = Math.abs( q.dot( rt ) ), y = Math.abs( q.dot( u ) ), z = q.dot( f );
      d = Math.max( d, x / th - z, y / tv - z );
    }
    d = Math.max( near * 1.5, Math.min( far * 0.9, d ) );
    st.t.copy( box0.c );
    st.p.copy( box0.c ).sub( f.multiplyScalar( d ) );
  };
  const turn = ( dx, dy ) => {
    const off = st.p.clone().sub( st.t );
    const f = off.clone().negate().normalize();
    const right = f.clone().cross( st.up ).normalize();
    const a = - dx * 2 * Math.PI / Math.max( 200, cw ) * 0.9, b = - dy * Math.PI / Math.max( 200, ch ) * 0.9;
    const q = new THREE.Quaternion().setFromAxisAngle( st.up, a ).multiply( new THREE.Quaternion().setFromAxisAngle( right, b ) );
    off.applyQuaternion( q );
    st.up.applyQuaternion( q ).normalize();
    st.p.copy( st.t ).add( off );
    fit();
    ask();
  };
  const zoom = ( k ) => {
    fitting = false;
    const off = st.p.clone().sub( st.t ), d = off.length();
    const nd = Math.max( near, Math.min( far, d * k ) );
    st.p.copy( st.t ).add( off.multiplyScalar( nd / d ) );
    ask();
  };
  const pan = ( dx, dy ) => {
    fitting = false;
    const d = st.p.distanceTo( st.t ), hh = 2 * d * Math.tan( st.fov * DEG / 2 ), k = hh / ch;
    const f = st.t.clone().sub( st.p ).normalize(), right = f.clone().cross( st.up ).normalize();
    const m = right.multiplyScalar( - dx * k ).add( st.up.clone().multiplyScalar( dy * k ) );
    st.p.add( m ); st.t.add( m );
    ask();
  };
  const r5 = ( a ) => a.toArray().map( ( x ) => Math.round( x * 1e5 ) / 1e5 );
  const camNow = () => ( { p: r5( st.p ), t: r5( st.t ), up: r5( st.up ), fov: Math.round( st.fov * 1e3 ) / 1e3, aspect: Math.round( aspect * 1e4 ) / 1e4 } );
  // a pin: the spot of the page's own part under the tap (other parts are passed through), with the
  // way its surface faces, in the picture's scene
  let pinning = false, tapAt = null;
  const pinAt = ( cx, cy ) => {
    const meshes = ( Array.isArray( opts.pinPart ) ? opts.pinPart : [ opts.pinPart ] ).map( ( id ) => id && v.parts.get( id )?.mesh ).filter( ( m ) => m && m.visible );
    if ( ! meshes.length ) return null;
    const q = canvas.getBoundingClientRect();
    if ( ! q.width || ! q.height ) return null;
    aim( cw / ch );
    const rc = new THREE.Raycaster();
    rc.setFromCamera( new THREE.Vector2( ( cx - q.left ) / q.width * 2 - 1, - ( cy - q.top ) / q.height * 2 + 1 ), cam );
    const hit = rc.intersectObjects( meshes, false )[ 0 ];
    if ( ! hit ) return null;
    const n = hit.face ? hit.face.normal.clone().transformDirection( hit.object.matrixWorld ) : st.p.clone().sub( hit.point ).normalize();
    if ( n.dot( st.p.clone().sub( hit.point ) ) < 0 ) n.negate();
    return { p: r5( hit.point ), n: r5( n ) };
  };
  // 2026-12-17 (his ask: what she drew on the 3D picture turns with the model): the spot of the model
  // under a point of the frame (fx, fy: 0..1); a point off the model: on the plane through the middle of
  // the view, facing her. { p, n, on } in the picture's scene
  const anchorAt = ( fx, fy ) => {
    aim( cw / ch );
    const ids = soloIds.length ? soloIds : ( Array.isArray( opts.pinPart ) ? opts.pinPart : [ opts.pinPart ] );
    let meshes = ids.map( ( id ) => id && v.parts.get( id )?.mesh ).filter( ( m ) => m && m.visible );
    if ( ! meshes.length ) meshes = [ ...v.parts.values() ].map( ( x ) => x.mesh ).filter( ( m ) => m && m.visible );
    const rc = new THREE.Raycaster();
    rc.setFromCamera( new THREE.Vector2( fx * 2 - 1, - fy * 2 + 1 ), cam );
    const hit = meshes.length ? rc.intersectObjects( meshes, false )[ 0 ] : null;
    if ( hit ) {
      const n = hit.face ? hit.face.normal.clone().transformDirection( hit.object.matrixWorld ) : st.p.clone().sub( hit.point ).normalize();
      if ( n.dot( st.p.clone().sub( hit.point ) ) < 0 ) n.negate();
      return { p: r5( hit.point ), n: r5( n ), on: true };
    }
    const f = st.t.clone().sub( st.p ).normalize(), o = rc.ray.origin, d = rc.ray.direction;
    const k = st.t.clone().sub( o ).dot( f ) / ( d.dot( f ) || 1 );
    return { p: r5( o.clone().add( d.clone().multiplyScalar( k ) ) ), n: r5( f.clone().negate() ), on: false };
  };
  // 2026-12-17: the spot under ( fx, fy ) of another view m ({ p, t, up, fov, aspect }: a picture's own
  // camera), on the part as anchorAt finds it
  const anchorFor = ( m, fx, fy ) => {
    if ( ! m || ! Array.isArray( m.p ) || ! Array.isArray( m.t ) ) return null;
    const c = new THREE.PerspectiveCamera( m.fov || 30, m.aspect || 1, 0.001, 1000 );
    const eye = new THREE.Vector3().fromArray( m.p ), at = new THREE.Vector3().fromArray( m.t );
    c.position.copy( eye ); if ( Array.isArray( m.up ) ) c.up.fromArray( m.up ); c.lookAt( at ); c.updateMatrixWorld(); c.updateProjectionMatrix();
    const ids = soloIds.length ? soloIds : ( Array.isArray( opts.pinPart ) ? opts.pinPart : [ opts.pinPart ] );
    let meshes = ids.map( ( id ) => id && v.parts.get( id )?.mesh ).filter( ( x ) => x && x.visible );
    if ( ! meshes.length ) meshes = [ ...v.parts.values() ].map( ( x ) => x.mesh ).filter( ( x ) => x && x.visible );
    const rc = new THREE.Raycaster();
    rc.setFromCamera( new THREE.Vector2( fx * 2 - 1, - fy * 2 + 1 ), c );
    const hit = meshes.length ? rc.intersectObjects( meshes, false )[ 0 ] : null;
    if ( hit ) {
      const n = hit.face ? hit.face.normal.clone().transformDirection( hit.object.matrixWorld ) : eye.clone().sub( hit.point ).normalize();
      if ( n.dot( eye.clone().sub( hit.point ) ) < 0 ) n.negate();
      return { p: r5( hit.point ), n: r5( n ), on: true };
    }
    const f = at.clone().sub( eye ).normalize(), o = rc.ray.origin, d = rc.ray.direction;
    const k = at.clone().sub( o ).dot( f ) / ( d.dot( f ) || 1 );
    return { p: r5( o.clone().add( d.clone().multiplyScalar( k ) ) ), n: r5( f.clone().negate() ), on: false };
  };
  // the same for an older picture, whose parts stood elsewhere (js/places.js; m: the camera it was taken with, meta: what
  // is stored with it): the spot of the part it shows there, where that is now, and z: how far it was from the camera.
  // Beside the bones of a group: with the nearest of them. null: off the model
  const anchorThen = ( m, fx, fy, meta ) => {
    const c = new THREE.PerspectiveCamera( m.fov || 30, m.aspect || 1, 0.001, 1000 ), rc = new THREE.Raycaster();
    c.position.fromArray( m.p ); c.up.fromArray( m.up ); c.lookAt( ...m.t ); c.updateMatrixWorld();
    const f = c.getWorldDirection( new THREE.Vector3() ), ids = soloIds.length ? soloIds : [ opts.pinPart ].flat();
    const rayAt = ( x, y ) => { rc.setFromCamera( new THREE.Vector2( x * 2 - 1, - y * 2 + 1 ), c ); return rc.ray.clone(); };
    const seen = ( ray ) => {
      let best = null;
      for ( const id of ids ) {
        const mesh = v.parts.get( id )?.mesh;
        const hit = mesh && mesh.visible && castThen( id, meta, app, ( M ) => {
          rc.ray.copy( ray ).applyMatrix4( M );
          const h = rc.intersectObject( mesh, false )[ 0 ];
          return h && { point: h.point, distance: h.distance, n: h.face.normal.clone().transformDirection( mesh.matrixWorld ), way: rc.ray.direction.clone(), M };
        } );
        if ( hit && ( ! best || hit.distance < best.distance ) ) best = hit;
      }
      return best;
    };
    const ray = rayAt( fx, fy );
    let hit = seen( ray );
    if ( hit ) {
      if ( hit.n.dot( hit.way ) > 0 ) hit.n.negate();
      return { p: r5( hit.point ), n: r5( hit.n ), on: true, z: hit.distance * ray.direction.dot( f ) };
    }
    for ( let k = 0; k < 32 && ids.length > 1 && ! hit; k ++ ) { const a = k * Math.PI / 4, r = [ 0.01, 0.03, 0.06, 0.1 ][ k >> 3 ]; hit = seen( rayAt( fx + r * Math.cos( a ) / c.aspect, fy + r * Math.sin( a ) ) ); }
    if ( ! hit ) return null;
    const z = new THREE.Vector3().fromArray( m.t ).sub( c.position ).dot( f );
    return { p: r5( ray.at( z / ray.direction.dot( f ), new THREE.Vector3() ).applyMatrix4( hit.M ) ), n: r5( f.clone().negate().transformDirection( hit.M ) ), on: false, z };
  };
  // pointers on the frame (the note page does not take them: no ink, no move of the page)
  const pts = new Map();
  let pinch = null;
  const two = () => { const [ a, b ] = [ ...pts.values() ]; return { d: Math.hypot( a.x - b.x, a.y - b.y ), x: ( a.x + b.x ) / 2, y: ( a.y + b.y ) / 2 }; };
  const scaleOf = () => { const q = canvas.getBoundingClientRect(); return q.width > 0 ? cw / q.width : 1; }; // screen px to frame px
  const stop = ( e ) => { e.stopPropagation(); if ( e.cancelable ) e.preventDefault(); };
  const down = ( e ) => {
    stop( e );
    if ( closed ) return;
    try { canvas.setPointerCapture( e.pointerId ); } catch ( err ) { /* the moves come while over it */ }
    tapAt = pts.size === 0 ? { id: e.pointerId, x: e.clientX, y: e.clientY } : null;
    pts.set( e.pointerId, { x: e.clientX, y: e.clientY, pan: e.pointerType === 'mouse' && ( e.button === 2 || e.button === 1 || e.shiftKey ) } );
    if ( pts.size === 2 ) pinch = two();
    try { canvas.focus( { preventScroll: true } ); } catch ( err ) { /* no focus */ }
  };
  const move = ( e ) => {
    const p = pts.get( e.pointerId );
    if ( ! p ) return;
    stop( e );
    const k = scaleOf();
    if ( pts.size >= 2 ) {
      p.x = e.clientX; p.y = e.clientY;
      const n = two();
      if ( pinch && n.d > 4 && pinch.d > 4 ) zoom( pinch.d / n.d );
      if ( pinch ) pan( ( n.x - pinch.x ) * k, ( n.y - pinch.y ) * k );
      pinch = n;
      return;
    }
    if ( tapAt && Math.hypot( e.clientX - tapAt.x, e.clientY - tapAt.y ) < 8 ) return; // a tap may wobble
    if ( tapAt && tapAt.id === e.pointerId && ! tapAt.moved ) { tapAt.moved = true; p.x = tapAt.x; p.y = tapAt.y; }
    const dx = ( e.clientX - p.x ) * k, dy = ( e.clientY - p.y ) * k;
    p.x = e.clientX; p.y = e.clientY;
    if ( p.pan ) pan( dx, dy ); else turn( dx, dy );
  };
  const up = ( e ) => {
    if ( ! pts.has( e.pointerId ) ) return;
    stop( e );
    pts.delete( e.pointerId );
    pinch = pts.size === 2 ? two() : null;
    const tp = tapAt;
    if ( tp && tp.id === e.pointerId && ! tp.moved && e.type === 'pointerup' && pinning && opts.onPin ) { tapAt = null; opts.onPin( pinAt( e.clientX, e.clientY ) ); }
    else if ( tp && tp.id === e.pointerId && ! tp.moved && e.type === 'pointerup' && opts.onTap ) { tapAt = null; opts.onTap(); }
    if ( pts.size === 0 ) tapAt = null;
  };
  const wheel = ( e ) => {
    stop( e );
    if ( e.ctrlKey || e.metaKey || ! e.shiftKey ) zoom( Math.exp( Math.max( - 60, Math.min( 60, e.deltaY ) ) * ( e.ctrlKey ? 0.01 : 0.0025 ) ) );
    else pan( - e.deltaX * scaleOf(), - e.deltaY * scaleOf() );
  };
  const key = ( e ) => {
    const s = 24;
    const map = { ArrowLeft: [ - s, 0 ], ArrowRight: [ s, 0 ], ArrowUp: [ 0, - s ], ArrowDown: [ 0, s ] };
    if ( map[ e.key ] ) { stop( e ); turn( ...map[ e.key ] ); }
    else if ( e.key === '+' || e.key === '=' ) { stop( e ); zoom( 0.85 ); }
    else if ( e.key === '-' || e.key === '_' ) { stop( e ); zoom( 1 / 0.85 ); }
  };
  const gesture = ( e ) => { e.preventDefault(); e.stopPropagation(); };
  const touch = ( e ) => { e.stopPropagation(); if ( e.cancelable ) e.preventDefault(); };
  const ons = [ [ 'pointerdown', down ], [ 'pointermove', move ], [ 'pointerup', up ], [ 'pointercancel', up ], [ 'lostpointercapture', up ],
    [ 'wheel', wheel ], [ 'keydown', key ], [ 'contextmenu', gesture ], [ 'gesturestart', gesture ], [ 'gesturechange', gesture ],
    [ 'touchstart', touch ], [ 'touchmove', touch ] ];
  for ( const [ n, f ] of ons ) canvas.addEventListener( n, f, { passive: false } );
  place( cw, ch, ratio );
  draw();
  // the landmark's patches come in once they are built: a few more frames at the start
  const later = [ 120, 400, 900, 1600 ].map( ( ms ) => setTimeout( () => { if ( ! closed ) ask(); }, ms ) );
  // (redesign) light or dark is switched beside the page: the background and the see-through parts follow at once
  const lookWatch = new MutationObserver( ask );
  lookWatch.observe( document.documentElement, { attributes: true, attributeFilter: [ 'data-theme' ] } );
  return {
    get frames() { return frames; },
    get closed() { return closed; },
    get cam() { return camNow(); },
    get pinning() { return pinning; },
    set pinning( on ) { pinning = !! on; canvas.classList.toggle( 'pinning', pinning ); },
    pinAt, anchorAt, anchorFor, anchorThen,
    turn, zoom, pan,
    redraw() { ask(); },
    follow() { lent.follow(); }, // (its window has another size)
    // the still of the view as it is now: a canvas of long side `long` CSS px at `k` (the caller makes
    // the JPEG and lets the canvas go). m: as this camera ({ p, t, up, fov }) sees it; the view itself stays
    still( long, k, m = null ) {
      const w = aspect >= 1 ? long : Math.max( 24, Math.round( long * aspect ) ), h = aspect >= 1 ? Math.max( 24, Math.round( long / aspect ) ) : long;
      const out = document.createElement( 'canvas' ), own = { ...st };
      try {
        if ( m ) Object.assign( st, { p: new THREE.Vector3().fromArray( m.p ), t: new THREE.Vector3().fromArray( m.t ), up: new THREE.Vector3().fromArray( m.up ).normalize(), fov: m.fov } );
        place( w, h, k );
        aim( w / h );
        render( h );
        out.width = Math.round( w * k ); out.height = Math.round( h * k );
        const x = out.getContext( '2d' );
        paint( x, out.width, out.height );
        x.drawImage( v.canvas, 0, 0, out.width, out.height );
        if ( opts.names ) drawNames( x, out.width, out.height, k, Math.min( w, h ) );
      } catch ( e ) { out.width = 1; out.height = 1; return null; } finally { Object.assign( st, own ); place( cw, ch, ratio ); if ( ! closed ) draw(); } // (the window's picture again)
      return out;
    },
    // the viewer as it was: camera, size, scene, look; its own frames again. keep: the window stays a
    // moment longer (it fades, or its new picture is being stored) and shows the picture it had
    close( keep = false ) {
      if ( closed ) return;
      closed = true;
      if ( keep ) {
        try {
          aim( cw / ch );
          render();
          full(); paint( ctx, canvas.width, canvas.height );
          ctx.drawImage( v.canvas, 0, 0, canvas.width, canvas.height );
          if ( opts.names ) names();
        } catch ( e ) { /* the window goes without it */ }
      }
      lent.home();
      if ( raf ) cancelAnimationFrame( raf );
      for ( const t of later ) clearTimeout( t );
      lookWatch.disconnect();
      if ( lmWas ) { try { regions.setDisplay( lmWas ); } catch ( e ) { /* the next sync puts it right */ } }
      for ( let i = solo.length - 1; i >= 0; i -- ) solo[ i ][ 0 ].visible = solo[ i ][ 1 ];
      pale?.();
      if ( soloWas ) { v.ghostOn = soloWas.ghost; shared.uIso.value = soloWas.iso; v._viewName = soloWas.viewName; }
      for ( const [ n, f ] of ons ) canvas.removeEventListener( n, f, { passive: false } );
      try {
        r.setPixelRatio( was.ratio );
        r.setSize( was.w, was.h, false );
        shared.uViewport.value.copy( was.vp );
        cam.position.copy( was.pos ); cam.quaternion.copy( was.quat ); cam.up.copy( was.up );
        cam.fov = was.fov; cam.aspect = was.aspect; cam.near = was.near;
        cam.clearViewOffset();
        if ( was.view ) cam.setViewOffset( was.view.fullWidth, was.view.fullHeight, was.view.offsetX, was.view.offsetY, was.view.width, was.view.height );
        cam.updateProjectionMatrix();
        cam.updateMatrixWorld( true );
        ctl.target.copy( was.target );
        if ( ! meta.keep ) showView( app, { ...was.scene, cam: null, target: null, look: null } );
        finish();
        if ( was.look !== v.lookMode ) v.setLook( was.look );
        if ( !! was.outlines !== !! v.outlines || was.asked !== ( v.outlinesAsked !== false ) ) v.setOutlines( was.outlines, was.asked );
        const theme = app.state?.theme || was.theme; // (switched meanwhile: the view is drawn for the page's look)
        if ( theme !== v.theme ) v.setTheme( theme );
      } catch ( e ) { /* as much as could be put back */ } finally {
        v.spreadOnSelect = was.spread;
        v.suspended = was.suspended;
        // the camera exactly as it was (showView's tween stopped; nothing moved it)
        cam.position.copy( was.pos ); cam.quaternion.copy( was.quat ); cam.up.copy( was.up );
        ctl.target.copy( was.target );
        cam.updateMatrixWorld( true );
        v.requestRender();
      }
    },
  };
}

