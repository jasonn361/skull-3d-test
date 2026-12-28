// "Spread apart" (the local exploded view): the self-test's cases for the solid model that plans
// it (js/spread.js, with made-up shapes and on the region shown), for the viewer's part of it
// (viewer.canApart, viewer.setApart, viewer.apart, the event 'apart', the offsets on the part
// matrices, the fitting at the target offsets, the shading value uApart), and for the rails and
// their arrows (viewer.rails, railTo, railStep, railHome; js/rails.js).
// Nothing here names a part for the rules themselves: units, ways out and the midline come from
// the region's own description (app.spreadReady); a few cases name parts of the skull as
// examples and skip themselves where those are not there.
//
// export async function runApartCases( app, h )
//   app: window.skullApp (viewer, manifest, setLevel, pickFromList, detail)
//   h:   { check( name, pass, detail ), out (the results go into out.apart), wait( ms ),
//          nextFrame() (an animation frame, or 100 ms if the host stalls them) }
// It drives the viewer directly and taps the canvas with synthetic pointer events (the page's
// own tap rule; OrbitControls is switched off for them, as in the self-test's 'picks' stage).
// It ends with the spread off, nothing selected, every part shown, the home view and the level
// (and the automatic detail) it found.
import * as THREE from 'three';
import { SpreadWorld, RULES, buildSolid, overlap, touching, into } from './spread.js';
import { t } from './i18n.js';
import { shared } from './cel-material.js';
import { runSpeedTest } from './speedtest.js';

const J = JSON.stringify;
const r6 = ( x ) => + Number( x ).toFixed( 6 );
const mm = ( v ) => + ( v * 1000 ).toFixed( 3 );

export async function runApartCases( app, h ) {
  const { viewer: v, manifest } = app;
  const { check, wait, nextFrame } = h;
  const o = h.out.apart = {};
  const $ = ( id ) => document.getElementById( id );
  const allIds = manifest.parts.map( ( d ) => d.id );
  const levelAtStart = v.level, autoAtStart = app.detail ? app.detail.auto : null;
  // the spread, the flights and the picture shift taken to their end at once, and one frame drawn
  const land = () => { v._stepTween( Infinity ); v._stepOffset( Infinity ); v._stepApart( Infinity ); v.renderNow(); };
  // real frames until the spread's animation and any flight have ended
  const settle = async () => {
    for ( let i = 0; i < 200 && ( v._ap.anim || v.tween || v._offT ); i ++ ) await wait( 10 );
    await nextFrame();
  };
  const isI = ( m ) => m.elements.every( ( x, i ) => x === ( i % 5 === 0 ? 1 : 0 ) );
  const ident = ( id ) => { const p = v.parts.get( id ); return isI( p.mesh.matrix ) && isI( p.hullMesh.matrix ); };
  const allIdent = () => allIds.every( ident ) && isI( v.xray.matrix );
  const shift = ( id ) => new THREE.Vector3().setFromMatrixPosition( v.parts.get( id ).mesh.matrix );
  // only a translation, the same on the mesh and on its outline hull
  const pureMove = ( id ) => {
    const p = v.parts.get( id ), e = p.mesh.matrix.elements;
    return e.slice( 0, 12 ).every( ( x, i ) => x === ( i % 5 === 0 ? 1 : 0 ) ) && e[ 15 ] === 1 && p.hullMesh.matrix.equals( p.mesh.matrix );
  };
  // the matrices on screen are exactly the target offsets
  const atTargets = () => {
    const to = v.apart.offsets;
    return allIds.every( ( id ) => ( to.has( id ) ? shift( id ).equals( to.get( id ) ) && pureMove( id ) : ident( id ) ) );
  };
  const offsetsCopy = () => new Map( [ ...v.apart.offsets ].map( ( [ k, x ] ) => [ k, x.clone() ] ) );
  const sameOffsets = ( a, b ) => a.size === b.size && [ ...a ].every( ( [ k, x ] ) => b.has( k ) && b.get( k ).equals( x ) );
  const events = [];
  let listening = true;
  v.on( 'apart', ( e ) => { if ( listening ) events.push( e ); } );
  const take = () => events.splice( 0 ).map( ( e ) => ( e.on ? 'on:' + e.id : 'off' ) );
  const rests = { n: 0 };
  v.on( 'rest', () => { rests.n ++; } );
  const cam = () => ( { pos: v.camera.position.clone(), target: v.controls.target.clone() } );
  const camSame = ( a ) => v.camera.position.distanceTo( a.pos ) < 1e-9 && v.controls.target.distanceTo( a.target ) < 1e-9;
  const clean = () => { v.setApart( false, 0 ); v.select( null ); v.reset( 0 ); land(); take(); };
  const onSelectAtStart = v.spreadOnSelect;
  v.cancelApartSoon(); v.setApart( false, 0 );
  v.spreadOnSelect = false; // the cases below spread with the button's call; the default has its own cases at the end
  // the older cases expect the camera to stay while spread; the camera that keeps the spread in
  // view (keepInView) has its own cases at the end
  const keepViewAtStart = v.keepView;
  v.keepView = false;
  // the region's `aside` (the others go aside for the camera's view, see SpreadWorld.aside): the
  // cases below were written for the plain rule, so they run with the region's description
  // without it; aside has its own cases at the end, with the description as the page has it
  const regionData = app.spreadReady ? await app.spreadReady : null;
  const plainData = regionData && regionData.rules && regionData.rules.aside > 0
    ? { ...regionData, rules: { ...regionData.rules, aside: 0 } } : regionData;
  if ( plainData !== regionData ) v.setSpreadData( plainData );
  // a tap on the canvas with the page's own rule (pointer down and up at one spot)
  const tap = ( x, y ) => {
    v.controls.enabled = false;
    try {
      for ( const type of [ 'pointerdown', 'pointerup' ] ) {
        v.canvas.dispatchEvent( new PointerEvent( type, { pointerId: 71, pointerType: 'touch', isPrimary: true, clientX: x, clientY: y, button: 0,
          buttons: type === 'pointerup' ? 0 : 1, bubbles: true, cancelable: true, composed: true } ) );
      }
    } finally { v.controls.enabled = true; }
  };
  // what a pick at (x, y) would find with every part back in its place (the matrices are put back after)
  const pickUnmoved = ( x, y ) => {
    const kept = allIds.map( ( id ) => v.parts.get( id ).mesh.matrix.clone() );
    allIds.forEach( ( id ) => v.parts.get( id ).mesh.matrix.identity() );
    v.root.updateMatrixWorld( true );
    try { return v.pick( x, y ); } finally {
      allIds.forEach( ( id, i ) => v.parts.get( id ).mesh.matrix.copy( kept[ i ] ) );
      v.root.updateMatrixWorld( true );
    }
  };
  // a point of part id on screen (client px) where a ray hits that part as it is drawn now, and
  // (when there is one) where it would hit something else if the parts were not moved
  const screenPointOn = ( id ) => {
    const p = v.parts.get( id ), a = p.mesh.geometry.getAttribute( 'position' ).array;
    const r = v.canvas.getBoundingClientRect();
    let any = null;
    p.mesh.updateMatrixWorld();
    for ( let i = 0; i < a.length; i += 3 * 7 ) {
      const w = new THREE.Vector3( a[ i ], a[ i + 1 ], a[ i + 2 ] ).applyMatrix4( p.mesh.matrixWorld );
      // a little inside the part's outline: towards its moved centre
      w.lerp( v.partCenter( id ), 0.08 );
      const s = v.toClient( w );
      if ( ! s.inFront || s.x < r.left + 20 || s.x > r.right - 20 || s.y < r.top + 20 || s.y > r.bottom - 20 ) continue;
      if ( v.pick( s.x, s.y ) !== id ) continue;
      const before = pickUnmoved( s.x, s.y );
      if ( before !== id ) return { x: s.x, y: s.y, unmoved: before };
      any ||= { x: s.x, y: s.y, unmoved: before };
    }
    return any;
  };
  const cardHidden = () => { const c = $( 'card' ); return ! c || c.hidden; };
  // the part that moves furthest when the parts are spread around sel
  const furthest = ( sel ) => { let best = null, d = 0; for ( const [ k, x ] of v._apartTargets( sel ) ) if ( k !== sel && x.length() > d ) { d = x.length(); best = k; } return best; };
  // ---- measuring whether one part lies inside another (sampled points) ----
  const none = new THREE.Vector3();
  const geo = ( id ) => {
    const g = v.parts.get( id ).mesh.geometry;
    if ( ! g.boundsTree ) g.computeBoundsTree();
    if ( ! g.boundingBox ) g.computeBoundingBox();
    return g;
  };
  // about n of a part's points, evenly through its list
  const samplePts = ( id, n ) => {
    const pos = v.parts.get( id ).mesh.geometry.getAttribute( 'position' ), st = Math.max( 1, Math.floor( pos.count / n ) ), out = [];
    for ( let i = 0; i < pos.count; i += st ) out.push( new THREE.Vector3().fromBufferAttribute( pos, i ) );
    return out;
  };
  // a point is inside a part when rays from it cross the part's surface an odd number of times
  // (two of three rays agree: the meshes are not perfectly closed)
  const RAYS = [ new THREE.Vector3( 0.57735, 0.57735, 0.57735 ), new THREE.Vector3( - 0.3, 0.8, - 0.52 ).normalize(), new THREE.Vector3( 0.1, - 0.6, 0.79 ).normalize() ];
  const ray = new THREE.Ray();
  const within = ( g, q ) => {
    let n = 0;
    for ( const d of RAYS ) { ray.origin.copy( q ); ray.direction.copy( d ); if ( g.boundsTree.raycast( ray, THREE.DoubleSide ).length % 2 === 1 ) n ++; }
    return n >= 2;
  };
  // how many of the points pts, moved by rel, lie inside the part id (in its own place) and more
  // than `deep` metres from its surface
  const insideCount = ( pts, id, rel, deep ) => {
    const g = geo( id ), q = new THREE.Vector3(), hit = {};
    let c = 0;
    for ( const p of pts ) {
      q.copy( p ).add( rel );
      if ( ! g.boundingBox.containsPoint( q ) ) continue;
      if ( deep > 0 && g.boundsTree.closestPointToPoint( q, hit ).distance <= deep ) continue;
      if ( within( g, q ) ) c ++;
    }
    return c;
  };

  try {
    clean();

    // ---- canApart in every state ----
    {
      const f = o.canApart = {};
      f.none = v.canApart();
      v.select( 'mandible' );
      f.selected = v.canApart();
      v.setPartsHidden( [ 'mandible' ], true ); // deselects it (as Hide does)
      f.selectedHidden = ( v.select( 'mandible' ), v.canApart() ); // selected while hidden
      v.setPartsHidden( [ 'mandible' ], false );
      v.isolate( 'mandible' );
      f.alone = v.canApart();
      v.showAll();
      land();
      v.setStress( 2, false );
      f.stress2 = v.canApart();
      v.setStress( 1, false );
      f.stress1 = v.canApart();
      check( 'apart: canApart false with nothing selected, a hidden selected part, one part shown, stress copies; true otherwise',
        f.none === false && f.selected === true && f.selectedHidden === false && f.alone === false && f.stress2 === false && f.stress1 === true, J( f ) );
      clean();
    }

    // ---- on, the animation, uApart, the events; off, the identity ----
    {
      v.select( 'mandible' );
      land();
      take();
      const c0 = cam(), geo = v.parts.get( 'maxilla_r' ).mesh.geometry, ver = geo.getAttribute( 'position' ).version, arr0 = geo.getAttribute( 'position' ).array[ 0 ];
      const far = furthest( 'mandible' ); // the part that moves furthest around the mandible
      v.setPartsHidden( [ far ], true ); // a hidden part gets its offset too
      const r0 = rests.n;
      const ret = v.setApart( true );
      const a = v._ap.anim;
      const start = { ret, on: v.apart.on, id: v.apart.id, t: v.apart.t, moving: v.moving, ms: a && a.ms, offsets: v.apart.offsets.size, u: shared.uApart.value };
      // a quarter of the time: eased in (4 k^3 = 0.0625); half way (eased 0.5 at k 0.5): the offsets
      // and uApart follow
      v._stepApart( a.t0 + 70 );
      const quarter = r6( v.apart.t );
      v._stepApart( a.t0 + 140 );
      const half = { t: r6( v.apart.t ), u: r6( shared.uApart.value ), maxR: r6( shift( far ).length() / v.apart.offsets.get( far ).length() ) };
      await settle();
      const restsDuring = rests.n - r0;
      const end = { t: v.apart.t, u: shared.uApart.value, atTargets: atTargets(), cam: camSame( c0 ), geoSame: v.parts.get( 'maxilla_r' ).mesh.geometry === geo && geo.getAttribute( 'position' ).version === ver && geo.getAttribute( 'position' ).array[ 0 ] === arr0 };
      await wait( 250 );
      const restAfter = rests.n - r0;
      const ev = take();
      const hiddenToo = v.apart.offsets.has( far ) && v.apart.offsets.get( far ).length() >= 0.004 && shift( far ).equals( v.apart.offsets.get( far ) );
      v.setPartsHidden( [ far ], false );
      const f = o.on = { start, quarter, half, end, restsDuring, restAfter, events: ev, hiddenToo };
      check( 'apart: setApart( true ) animates 280 ms (moving, uApart and the offsets follow it, eased: half at 140 ms), ends exactly at the targets with uApart 1; one event',
        ret === true && start.on && start.id === 'mandible' && start.t === 0 && start.moving && start.ms === 280 && start.offsets >= 2 && start.offsets < allIds.length && start.u === 0
        && Math.abs( quarter - 0.0625 ) < 1e-6 && Math.abs( half.t - 0.5 ) < 1e-6 && Math.abs( half.u - 0.5 ) < 1e-6 && Math.abs( half.maxR - 0.5 ) < 1e-6
        && end.t === 1 && end.u === 1 && end.atTargets && f.hiddenToo && J( ev ) === J( [ 'on:mandible' ] ), J( f ) );
      check( 'apart: the animation counts as movement (no rest event before it ends, one after); the camera and the geometry do not change',
        restsDuring === 0 && restAfter >= 1 && end.cam && end.geoSame, J( f ) );
      // again: nothing changes
      const again = v.setApart( true );
      const c1 = cam();
      const off = v.setApart( false );
      const mid = { on: v.apart.on, anim: !! v._ap.anim, t: v.apart.t };
      await settle();
      const g = o.off = { again, off, mid, t: v.apart.t, u: shared.uApart.value, ident: allIdent(), offsets: v.apart.offsets.size, cam: camSame( c1 ), events: take() };
      check( 'apart: setApart( false ) animates back; afterwards every mesh, hull and the overlay matrix is exactly the identity, uApart 0; a second setApart( true ) changes nothing',
        again === false && off === true && mid.on === false && mid.anim && mid.t === 1 && g.t === 0 && g.u === 0 && g.ident && g.offsets === 0 && g.cam && J( g.events ) === J( [ 'off' ] ), J( g ) );
    }

    // ---- reduce motion jumps ----
    {
      const mm0 = window.matchMedia;
      window.matchMedia = ( q ) => ( /prefers-reduced-motion:\s*reduce/.test( q ) ? { matches: true, media: q, addEventListener() {}, removeEventListener() {} } : mm0.call( window, q ) );
      let f;
      try {
        v.setApart( true );
        f = { on: { anim: !! v._ap.anim, t: v.apart.t, at: atTargets() } };
        v.setApart( false );
        f.off = { anim: !! v._ap.anim, t: v.apart.t, ident: allIdent() };
      } finally { window.matchMedia = mm0; }
      o.reduce = f;
      check( 'apart: with "reduce motion" it jumps both ways', ! f.on.anim && f.on.t === 1 && f.on.at && ! f.off.anim && f.off.t === 0 && f.off.ident, J( f ) );
      take();
    }

    // ---- a second press in mid-animation starts from the offsets on screen ----
    {
      const far = furthest( 'mandible' );
      v.setApart( true );
      const a = v._ap.anim;
      v._stepApart( a.t0 + 100 );
      const before = shift( far ), uB = shared.uApart.value;
      v.setApart( false );
      const b = v._ap.anim;
      v._stepApart( b.t0 ); // the first step of the new animation
      const first = shift( far ), uF = shared.uApart.value;
      v._stepApart( b.t0 + 140 );
      const half = shift( far ).length() / before.length();
      land();
      const f = o.reverse = { jumpMm: mm( first.distanceTo( before ) ), uB: r6( uB ), uF: r6( uF ), half: r6( half ), ident: allIdent(), events: take() };
      check( 'apart: put back in mid-animation starts from the offsets on screen (no jump), the shading value too',
        first.distanceTo( before ) < 1e-12 && uB === uF && uB > 0 && uB < 1 && Math.abs( half - 0.5 ) < 1e-6 && f.ident && J( f.events ) === J( [ 'on:mandible', 'off' ] ), J( f ) );
    }

    // ---- the solid model by itself (js/spread.js), with made-up shapes ----
    // Boxes, in millimetres; every box is set 1 mm off along x, y and z so that its faces lie in
    // the middle of the 2 mm cubes or on their edges as worked out below.
    {
      const tri = [ 0, 1, 3, 0, 3, 2, 4, 6, 7, 4, 7, 5, 0, 4, 5, 0, 5, 1, 2, 3, 7, 2, 7, 6, 0, 2, 6, 0, 6, 4, 1, 5, 7, 1, 7, 3 ];
      const box = ( id, x0, x1, y0, y1, z0, z1 ) => {
        const a = [ x0, y0, z0 ].map( ( x ) => ( x + 1 ) / 1000 ), b = [ x1, y1, z1 ].map( ( x ) => ( x + 1 ) / 1000 ), pos = [];
        for ( const q of tri ) pos.push( q & 1 ? b[ 0 ] : a[ 0 ], q & 2 ? b[ 1 ] : a[ 1 ], q & 4 ? b[ 2 ] : a[ 2 ] );
        return { id, min: a, max: b, c: a.map( ( x, k ) => ( x + b[ k ] ) / 2 ), pos };
      };
      const world = ( list, data ) => { const m = new Map( list.map( ( p ) => [ p.id, p ] ) ); return new SpreadWorld( list, data, ( id ) => buildSolid( m.get( id ).pos, null ) ); };
      const vmm = ( p, k ) => ( p.to.has( k ) ? p.to.get( k ).map( mm ) : null );
      const f = o.solid = {};
      // a cube from 0 to 8 mm: 5 x 5 x 5 cubes of 2 mm (set 1 mm off it runs from 1 to 9 mm, cubes
      // 0 to 4), 98 of them on the surface
      const A = buildSolid( box( 'a', 0, 8, 0, 8, 0, 8 ).pos, null ), B = buildSolid( box( 'b', 8.5, 16.5, 0, 8, 0, 8 ).pos, null ), C = buildSolid( box( 'c', 13, 21, 0, 8, 0, 8 ).pos, null );
      // moved 4 mm (two cubes) along x into itself: the surface cubes of its layers 0, 1 and 2
      // (25 + 16 + 16) land in the solid; moved 10 mm: none
      f.cube = { cells: A.cells.length, surface: A.m, self: overlap( A, A ), by4: overlap( A, A, 0.004 ), by10: overlap( A, A, 0.010 ), stop: overlap( A, A, 0, 0, 0, 10 ),
        touchNear: touching( A, B ), touchFar: touching( A, C ) };
      check( 'apart: the solid model: a cube of 8 mm is 125 small cubes, 98 on its surface; moved 4 mm into a copy of itself 57 of them are inside, moved 10 mm none; a box half a millimetre away touches, one 5 mm away does not',
        f.cube.cells === 125 && f.cube.surface === 98 && f.cube.self === 98 && f.cube.by4 === 57 && f.cube.by10 === 0 && f.cube.stop === 11 && f.cube.touchNear === true && f.cube.touchFar === false, J( f.cube ) );

      // a row along x: S (the selected part, a cube of 20 mm), N half a millimetre from it, P 2 mm
      // behind N, Q 14 mm behind P, and F 30 mm away on the other side.
      //   gap = 0.5 x half the diagonal of the smaller box = 0.5 x 0.5 x sqrt( 3 ) x 20 = 8.660 mm
      //   N leaves S by 8.660 mm along x; P stands within a cube of N (they touch), so it hangs
      //   on N and goes with it as one piece (its tail); Q (14 mm away) and F (touching nothing) stay.
      //   rail = 1.2 x 17.32 = 20.785 mm, in a direction with nothing in it up to the edge.
      const row = [ box( 'S', - 10, 10, - 10, 10, - 10, 10 ), box( 'N', 10.5, 30.5, - 10, 10, - 10, 10 ), box( 'P', 32.5, 52.5, - 10, 10, - 10, 10 ), box( 'Q', 66.5, 86.5, - 10, 10, - 10, 10 ), box( 'F', - 60, - 40, - 10, 10, - 10, 10 ) ];
      const W1 = world( row, null ), p1 = W1.plan( 'S' );
      const end1 = p1.rails[ 0 ] ? p1.rails[ 0 ].dir.map( ( x ) => x * p1.rails[ 0 ].len ) : [ 0, 0, 0 ];
      const clear1 = [ 'N', 'P', 'Q', 'F' ].map( ( k ) => { const u = p1.to.get( k ) || [ 0, 0, 0 ]; return overlap( W1.solid( 'S' ), W1.solid( k ), end1[ 0 ] - u[ 0 ], end1[ 1 ] - u[ 1 ], end1[ 2 ] - u[ 2 ] ); } );
      f.row = { moved: [ ...p1.to.keys() ].sort(), N: vmm( p1, 'N' ), P: vmm( p1, 'P' ), kinds: [ p1.kind.get( 'N' ), p1.kind.get( 'P' ) ], rails: p1.rails.map( ( r ) => [ r.dir.map( r6 ), mm( r.len ) ] ), boxed: p1.boxed, left: p1.left, atRailEnd: clear1 };
      check( 'apart: made-up row: only the part that touches the selected one (8.660 mm away from it, the gap worked out by hand) and the part that hangs on it (its tail, by the very same offset) move; the part 14 mm further and the part on the far side stay; the rail is 20.785 mm long, leads away from them and ends clear of every part',
        J( f.row.moved ) === J( [ 'N', 'P' ] ) && J( f.row.N ) === J( [ 8.66, 0, 0 ] ) && J( f.row.P ) === J( [ 8.66, 0, 0 ] ) && J( f.row.kinds ) === J( [ 'near', 'tail' ] ) && ! p1.boxed && ! p1.left.length
        && p1.rails.length >= 1 && p1.rails.length <= 2 && Math.abs( p1.rails[ 0 ].len - 0.0207846 ) < 1e-6 && p1.rails[ 0 ].dir[ 0 ] <= 0 && clear1.every( ( x ) => x === 0 ), J( f.row ) );

      // closed in: the same cube inside six plates (4 mm thick, half a millimetre away, the box
      // closed all round). Every straight line from the cube meets a plate first: it is wholly
      // enclosed (1), so every plate leaves along its own axis by 3 x the gap: 3 x 8.660 =
      // 25.981 mm (the cube is the smaller box), and 3 x 7.141 = 21.424 mm for the two smallest
      // plates (20 x 20 x 4 mm: half diagonal 14.283 mm, half of it). No direction is free; the
      // least work is to clear one of the two smallest plates. Rail = 1.2 x 17.32 = 20.785 mm;
      // with 2 mm to spare that plate must go 22.785 mm along the way, in steps of 2 mm: 24 mm
      // (more than its gap). The cube then slides its whole rail clear of every plate.
      const shell = [ box( 'S', - 10, 10, - 10, 10, - 10, 10 ), box( 'X+', 10.5, 14.5, - 20, 20, - 20, 20 ), box( 'X-', - 14.5, - 10.5, - 20, 20, - 20, 20 ),
        box( 'Y+', - 10, 10, 10.5, 14.5, - 20, 20 ), box( 'Y-', - 10, 10, - 14.5, - 10.5, - 20, 20 ), box( 'Z+', - 10, 10, - 10, 10, 10.5, 14.5 ), box( 'Z-', - 10, 10, - 10, 10, - 14.5, - 10.5 ) ];
      const Wb = world( shell, null ), p2 = Wb.plan( 'S' );
      const r2 = p2.rails[ 0 ] || { dir: [ 0, 0, 0 ], len: 0 }, s2 = r2.dir[ 2 ] > 0 ? 1 : - 1, zk = s2 > 0 ? 'Z+' : 'Z-';
      const end2 = r2.dir.map( ( x ) => x * r2.len );
      const clear2 = shell.slice( 1 ).map( ( b ) => { const u = p2.to.get( b.id ) || [ 0, 0, 0 ]; return overlap( Wb.solid( 'S' ), Wb.solid( b.id ), end2[ 0 ] - u[ 0 ], end2[ 1 ] - u[ 1 ], end2[ 2 ] - u[ 2 ] ); } );
      f.shell = { hidden: Wb.hidden( 'S' ), wide: p2.wide, boxed: p2.boxed, rails: p2.rails.map( ( r ) => [ r.dir.map( r6 ), mm( r.len ) ] ), way: p2.way, left: p2.left, to: Object.fromEntries( [ ...p2.to ].map( ( [ k, x ] ) => [ k, x.map( mm ) ] ) ), atRailEnd: clear2,
        walls: Wb.walls( 'S' ).map( ( w ) => [ w[ 0 ], r6( w[ 1 ] ) ] ) };
      const axis = { 'X+': [ 25.981, 0, 0 ], 'X-': [ - 25.981, 0, 0 ], 'Y+': [ 0, 25.981, 0 ], 'Y-': [ 0, - 25.981, 0 ], 'Z+': [ 0, 0, 21.424 ], 'Z-': [ 0, 0, - 21.424 ] };
      axis[ zk ] = [ 0, 0, 24 * s2 ];
      check( 'apart: made-up box: a part closed in on every side is wholly enclosed, so its six neighbours each leave it along their own axis by three times the gap; it still gets a way out, through one of the two lightest plates, which moves 24 mm along the way (the rail of 20.785 mm and 2 mm to spare, in 2 mm steps); the part slides its whole rail clear of every plate',
        p2.boxed === false && f.shell.hidden === 1 && p2.wide === 3 && p2.rails.length === 1 && Math.abs( r2.dir[ 2 ] ) === 1 && Math.abs( r2.len - 0.0207846 ) < 1e-6 && !! p2.way && ! p2.way.given && J( p2.way.blockers ) === J( [ zk ] ) && p2.kind.get( zk ) === 'way'
        && ! p2.left.length && Object.keys( axis ).every( ( k ) => J( f.shell.to[ k ] ) === J( axis[ k ] ) ) && clear2.every( ( x ) => x === 0 ), J( f.shell ) );
      // the row above again: S lies open (N covers one face of six), so nothing is widened
      f.open = { hidden: r6( W1.hidden( 'S' ) ), wide: p1.wide, walls: W1.walls( 'S' ).map( ( w ) => [ w[ 0 ], r6( w[ 1 ] ) ] ) };
      check( 'apart: made-up row: the selected part lies open (well under four fifths of its lines meet a part), so the gap is not widened and only the part that touches it leaves',
        f.open.hidden > 0.05 && f.open.hidden < 0.5 && p1.wide === 1 && f.open.walls.length >= 1 && f.open.walls[ 0 ][ 0 ] === 'N', J( f.open ) );
      // hooked: a peg H in a hole right through a block K (K: a 40 mm cube with a hole of 12 x 12 mm
      // along z; H: 10 x 10 x 60 mm, standing out 10 mm at both ends). Along z the peg is free; the
      // other directions are shut by K itself, which cannot move out of the way (it would cut the
      // peg). The way out is along the hole, and K does not count as cleared.
      const ring = ( id ) => {
        const q = [ box( id, - 20, 20, - 20, - 6, - 20, 20 ), box( id, - 20, 20, 6, 20, - 20, 20 ), box( id, - 20, - 6, - 6, 6, - 20, 20 ), box( id, 6, 20, - 6, 6, - 20, 20 ) ];
        return { id, min: [ - 19, - 19, - 19 ].map( ( x ) => x / 1000 ), max: [ 21, 21, 21 ].map( ( x ) => x / 1000 ), c: [ 0.001, 0.001, 0.001 ], pos: q.flatMap( ( b ) => b.pos ) };
      };
      const hook = [ box( 'H', - 5, 5, - 5, 5, - 30, 30 ), ring( 'K' ) ];
      const p5 = world( hook, null ).plan( 'H' ), r5 = p5.rails[ 0 ] || { dir: [ 0, 0, 0 ], len: 0 };
      f.hook = { rails: p5.rails.map( ( r ) => [ r.dir.map( r6 ), mm( r.len ) ] ), way: p5.way, K: vmm( p5, 'K' ), left: p5.left, boxed: p5.boxed };
      check( 'apart: made-up peg in a hole: the peg\'s way out runs along the hole (the one direction in which nothing has to move), the block around it is not sent anywhere to clear it',
        ! p5.boxed && p5.rails.length >= 1 && Math.abs( r5.dir[ 2 ] ) === 1 && r5.len >= 0.006 && ! p5.way.blockers.length && ! p5.left.length, J( f.hook ) );

      // the midline: S on it, M on it above S, L and R to the sides (R 2 mm taller than L's
      // mirror image, so without the rule the two would not move as mirror images)
      const sym = [ box( 'S', - 10, 10, - 10, 10, - 10, 10 ), box( 'M', - 10, 10, 10.5, 20.5, - 10, 10 ), box( 'L', 10.5, 30.5, 0, 20, - 10, 10 ), box( 'R', - 30.5, - 10.5, 0, 22, - 10, 10 ) ];
      const p3 = world( sym, { midline: { axis: 'x', at: 0.001 } } ).plan( 'S' ), p3n = world( sym, null ).plan( 'S' );
      const mir = ( p ) => { const l = p.to.get( 'L' ), r = p.to.get( 'R' ); return !! l && !! r && l[ 0 ] === - r[ 0 ] && l[ 1 ] === r[ 1 ] && l[ 2 ] === r[ 2 ]; };
      f.midline = { M: vmm( p3, 'M' ), L: vmm( p3, 'L' ), R: vmm( p3, 'R' ), mirrored: mir( p3 ), noData: { L: vmm( p3n, 'L' ), R: vmm( p3n, 'R' ), mirrored: mir( p3n ) } };
      check( 'apart: made-up midline: around a part on the midline a part on the midline moves with no sideways share and a mirrored pair moves as exact mirror images; with no midline in the data the same pair does not',
        !! p3.to.get( 'M' ) && p3.to.get( 'M' )[ 0 ] === 0 && p3.to.get( 'M' )[ 1 ] > 0.004 && mir( p3 ) && p3.to.get( 'L' )[ 0 ] > 0.004 && ! mir( p3n ) && ! p3.left.length, J( f.midline ) );

      // groups and ways out: a lower block J with its peg T standing on it, an upper block O
      // 4 mm above the peg with its own peg OT hanging beside. T's way out is up, OT's is down.
      //   T selected: nothing leaves T by the gap (J stays). O stands in T's way (rail 10 mm + 2 mm
      //   to spare): it moves up, as one unit with OT, far enough for the whole rail.
      //   J selected: T leaves it upwards by gap = 0.5 x half diagonal of T (8 x 12 x 8 mm) = 4.123 mm.
      const jaw = [ box( 'J', - 20, 20, - 30, - 10, - 10, 10 ), box( 'T', - 4, 4, - 9.5, 2.5, - 4, 4 ), box( 'O', - 20, 20, 6.5, 26.5, - 10, 10 ), box( 'OT', 8, 16, 0.5, 6, - 4, 4 ) ];
      const jd = { groups: [ { base: 'J', members: [ 'T' ] }, { base: 'O', members: [ 'OT' ] } ], out: { T: [ 0, 1, 0 ], OT: [ 0, - 1, 0 ] } };
      const W4 = world( jaw, jd ), p4 = W4.plan( 'T' ), p4j = W4.plan( 'J' ), p4n = world( jaw, null ).plan( 'T' );
      const r4 = p4.rails[ 0 ] || { dir: [ 0, 0, 0 ], len: 0 }, o4 = p4.to.get( 'O' ) || [ 0, 0, 0 ];
      const sweep = ( up ) => { let c = 0; for ( let s = 0.002; s <= r4.len + 1e-9; s += 0.002 ) for ( const k of [ 'O', 'OT' ] ) c += overlap( W4.solid( 'T' ), W4.solid( k ), 0, s - up, 0 ); return c; };
      f.groups = { T: { moved: [ ...p4.to.keys() ].sort(), O: vmm( p4, 'O' ), OT: vmm( p4, 'OT' ), kind: p4.kind.get( 'O' ), way: p4.way, rails: p4.rails.map( ( r ) => [ r.dir.map( r6 ), mm( r.len ) ] ), inTheWayMoved: sweep( o4[ 1 ] ), inTheWayAtHome: sweep( 0 ) },
        J: { T: vmm( p4j, 'T' ), kind: p4j.kind.get( 'T' ), O: vmm( p4j, 'O' ), OT: vmm( p4j, 'OT' ) }, noData: { moved: [ ...p4n.to.keys() ].sort(), J: vmm( p4n, 'J' ), given: !! ( p4n.way && p4n.way.given ) } };
      check( 'apart: made-up jaws: around a part with its own way out nothing leaves by the gap; the unit standing in the way moves along it as a whole (the block with its own peg), far enough for the whole rail (10 mm) and no further than 12 mm; with it left at home the same slide runs into it',
        J( f.groups.T.moved ) === J( [ 'O', 'OT' ] ) && J( f.groups.T.O ) === J( f.groups.T.OT ) && o4[ 0 ] === 0 && o4[ 2 ] === 0 && o4[ 1 ] >= 0.008 - 1e-9 && o4[ 1 ] <= 0.012 + 1e-9 && p4.kind.get( 'O' ) === 'way'
        && p4.way.given === true && J( p4.way.blockers ) === J( [ 'O' ] ) && p4.rails.length === 1 && J( f.groups.T.rails[ 0 ] ) === J( [ [ 0, 1, 0 ], 10 ] ) && f.groups.T.inTheWayMoved === 0 && f.groups.T.inTheWayAtHome > 0, J( f.groups ) );
      check( 'apart: made-up jaws: around its own base a member leaves along the way out given in the data, by the gap (4.123 mm, by hand); with no data the same part has no set way out and its base leaves it by the gap like any neighbour',
        J( f.groups.J.T ) === J( [ 0, 4.123, 0 ] ) && f.groups.J.kind === 'out' && J( f.groups.J.O ) === J( f.groups.J.OT ) && f.groups.noData.moved.includes( 'J' ) && ! f.groups.noData.given, J( f.groups ) );
    }

    // ---- the spread on this region: local, collision-free, symmetric ----
    const data = plainData; // the region's own description (null: none; without popOut, see above)
    const groups = ( data && data.groups || [] ).filter( ( g ) => allIds.includes( g.base ) );
    const baseOf = new Map();
    for ( const g of groups ) for ( const k of g.members ) baseOf.set( k, g.base );
    const outOf = ( k ) => ( data && data.out && data.out[ k ] ? new THREE.Vector3().fromArray( data.out[ k ] ).normalize() : null );
    const midAxis = data && data.midline ? [ 'x', 'y', 'z' ].indexOf( data.midline.axis ) : - 1, midAt = data && data.midline ? + data.midline.at || 0 : 0;
    const halfDiag = ( id ) => { const b = v.parts.get( id ).def.bbox; return 0.5 * Math.hypot( b.max[ 0 ] - b.min[ 0 ], b.max[ 1 ] - b.min[ 1 ], b.max[ 2 ] - b.min[ 2 ] ); };
    const ptsOf = new Map();
    const pts = ( id ) => { if ( ! ptsOf.has( id ) ) ptsOf.set( id, samplePts( id, 200 ) ); return ptsOf.get( id ); };
    // the plan around a part, without switching the spread on
    // (the offsets as the plan has them, around a selected part that does not move; what the page
    // adds for a socket, the anchor's shift and the pull, has its own cases)
    const planOf = ( id ) => { v._apartTargets( id ); const plan = v._ap.plan; return { to: new Map( [ ...plan.to ].map( ( [ k, x ] ) => [ k, new THREE.Vector3().fromArray( x ) ] ) ), plan, kind: v._ap.paths }; };
    const offOf = ( to, k ) => to.get( k ) || none;
    const rel = new THREE.Vector3();
    // the points of A inside B plus those of B inside A, with A moved by oa and B by ob (rays on
    // the meshes, not the small cubes the viewer plans with)
    const inside2 = ( A, B, oa, ob, deep = 0 ) => insideCount( pts( A ), B, rel.subVectors( oa, ob ), deep ) + insideCount( pts( B ), A, rel.subVectors( ob, oa ), deep );
    const limit2 = ( A, B ) => Math.ceil( 0.03 * ( pts( A ).length + pts( B ).length ) );
    // the boxes of two parts, moved, are within 1 mm of each other
    const boxesNear = ( A, B, oa, ob ) => {
      const p = v.parts.get( A ).def.bbox, q = v.parts.get( B ).def.bbox, a = oa.toArray(), b = ob.toArray();
      return [ 0, 1, 2 ].every( ( k ) => p.min[ k ] + a[ k ] - 0.001 <= q.max[ k ] + b[ k ] && q.min[ k ] + b[ k ] - 0.001 <= p.max[ k ] + a[ k ] );
    };
    const manyOf = new Map();
    const many = ( id ) => { if ( ! manyOf.has( id ) ) manyOf.set( id, samplePts( id, 1500 ) ); return manyOf.get( id ); };
    // the smallest distance between the surfaces of two parts at home (sampled points of each to the other's surface)
    const surfaceGap = ( A, B ) => {
      let d = Infinity;
      const hit = {};
      for ( const [ X, Y ] of [ [ A, B ], [ B, A ] ] ) { const g = geo( Y ); for ( const p of many( X ) ) d = Math.min( d, g.boundsTree.closestPointToPoint( p, hit ).distance ); }
      return d;
    };

    // Around every part:
    //  - nothing is left colliding by the plan's own count;
    //  - a part that moves is one that touches the selected part or, around an enclosed part, one
    //    of its walls ('near', 'out'), one that stands in its way out ('way'), one that a moving
    //    part would run into ('pushed'), or one that hangs on a moving part ('tail'); every other
    //    part has no offset at all;
    //  - 'tail': the pieces keep together. Every set of parts with one offset is joined by
    //    contact (the planner's own touching) all the way to a part of it that is not a tail: no
    //    tail moves with a piece it does not hang on;
    //  - 'near' and 'out': the two surfaces are under 4 mm apart at home, measured here on the
    //    meshes (around a part on the midline the mirror image of such a part counts too); a wall
    //    is only taken around a part whose gap is widened, and at least the share RULES.wall of the
    //    selected part's lines meets it first (or its mirror image);
    //  - 'pushed': with that unit put back and everything else left where it is, a moving unit is
    //    in it, or the selected part is as it slides along its way out (the solid model's own
    //    test; around a part on the midline, in it or in its mirror image);
    //  - a selected part never has an offset of its own.
    {
      const Wd = v._world(), zero = [ 0, 0, 0 ];
      const bad = [], counts = {}, far = [], idle = [], thin = [], loose = [];
      let worstNear = 0, pushed = 0, near = 0, way = 0, walls = 0, tails = 0, most = 0;
      for ( const id of allIds ) {
        const { to, plan, kind } = planOf( id );
        counts[ id ] = to.size;
        if ( plan.left.length ) bad.push( id + ': left ' + J( plan.left.slice( 0, 3 ) ) );
        if ( to.has( id ) ) bad.push( id + ': the selected part moves' );
        for ( const [ k ] of to ) if ( ! [ 'near', 'out', 'way', 'pushed', 'tail' ].includes( kind.get( k ) ) ) bad.push( id + '>' + k + ': moves as ' + kind.get( k ) );
        const units = plan.units.filter( ( U ) => U.v.some( ( x ) => x !== 0 ) );
        // the pieces: by offset; from the parts that are no tails, through contact, every tail is reached
        const pieces = new Map();
        for ( const U of units ) { const key = U.v.map( ( x ) => x.toFixed( 6 ) ).join(); if ( ! pieces.has( key ) ) pieces.set( key, [] ); pieces.get( key ).push( U ); }
        most = Math.max( most, [ ...pieces.values() ].filter( ( P ) => P.some( ( U ) => U.kind !== 'out' ) ).length );
        for ( const P of pieces.values() ) {
          const inP = new Set( P.flatMap( ( U ) => U.ids ) ), seen = new Set( P.filter( ( U ) => U.kind !== 'tail' ).flatMap( ( U ) => U.ids ) ), q = [ ...seen ];
          while ( q.length ) for ( const n of Wd.near( q.pop() ) ) if ( inP.has( n ) && ! seen.has( n ) ) { seen.add( n ); q.push( n ); }
          for ( const U of P ) if ( U.kind === 'tail' ) { tails ++; if ( ! U.ids.some( ( k ) => seen.has( k ) ) ) loose.push( id + '>' + U.key ); }
        }
        const me = { ids: [ id ], v: zero };
        // (a plan taken in the mirror from the twin: its walls are the twin's, mirrored)
        const twinOf = ( k ) => Wd.twin.get( k ) || k;
        const share = plan.mirrored ? new Map( [ ...Wd.walls( twinOf( id ) ) ].map( ( [ k, x ] ) => [ twinOf( k ), x ] ) ) : new Map( Wd.walls( id ) ), rail = plan.rails[ 0 ];
        for ( const U of units ) {
          const tw = Wd.twin.get( U.key ), TU = Wd.onMid( id ) && tw && plan.units.find( ( X ) => X.key === tw );
          if ( U.wall ) {
            walls ++;
            const most = ( ids ) => Math.max( ...ids.map( ( k ) => share.get( k ) || 0 ) );
            if ( ! ( plan.wide > 1 ) || Math.max( most( U.ids ), TU ? most( TU.ids ) : 0 ) < RULES.wall ) thin.push( id + '>' + U.key );
          } else if ( U.kind === 'near' || U.kind === 'out' ) {
            near ++;
            const reach = ( ids ) => Math.min( ...ids.map( ( k ) => surfaceGap( id, k ) ) );
            let d = reach( U.ids );
            if ( d > 0.004 && TU ) d = Math.min( d, reach( TU.ids ) );
            if ( d > worstNear ) worstNear = d;
            // (a unit that does not touch but lies within the radius, pushed on its own: up to the radius)
            if ( d > ( U.far ? RULES.radMax + 0.002 : 0.004 ) ) far.push( id + '>' + U.key + ' ' + mm( d ) );
          } else if ( U.kind === 'pushed' ) {
            pushed ++;
            // (around a part on the midline a unit may move only to mirror its twin)
            const PU = TU && units.includes( TU ) ? TU : null;
            const slid = ( X ) => { if ( ! rail ) return false; for ( let s = 0.002; s <= rail.len + 0.002 + 1e-9; s += 0.002 ) if ( Wd.unitsHit( me, rail.dir.map( ( x ) => x * s ), X, zero ) ) return true; return false; };
            const needed = ( X ) => [ me, ...units ].some( ( H ) => H !== X && Wd.unitsHit( H, H.v, X, zero ) ) || slid( X );
            if ( ! needed( U ) && ! ( PU && needed( PU ) ) ) idle.push( id + '>' + U.key );
          } else if ( U.kind === 'way' ) way ++;
        }
      }
      const f = o.local = { level: v.level, units: { near, walls, way, pushed, tails }, mostPieces: most, worstNearMm: mm( worstNear ), far, thin, idle: idle.slice( 0, 12 ), idleCount: idle.length, loose: loose.slice( 0, 12 ), looseCount: loose.length, bad: bad.slice( 0, 12 ),
        fewest: Math.min( ...Object.values( counts ) ), most: Math.max( ...Object.values( counts ) ), moved: counts };
      check( 'apart: around every part only these parts move: those that touch it (surfaces under 4 mm apart, measured on the meshes), around an enclosed part its walls too (the parts its lines meet first), those that stand in its way out, those a moving part or the part on its rail would run into (put back alone, each of them is run into), and those that hang on one of these (its tails): every piece that moves is joined by contact right up to such a part, in 12 pieces at most; the plan leaves no collision and the selected part has no offset',
        ! bad.length && ! far.length && ! thin.length && ! idle.length && ! loose.length && near > 60 && tails > 200 && most <= 12 && ( ! allIds.includes( 'vomer' ) || walls > 0 ), J( f ).slice( 0, 1800 ) );
    }

    // ---- the rest of the model keeps together ----
    // What touches the selected part steps back and takes along what hangs on it. That rest is not
    // pulled apart: around every part all that moves (but the teeth coming out of a selected jaw,
    // each along its own way) does so in a few pieces (at most 12 different offsets, whatever the
    // number of parts), and no part moves further than the gap (10 mm x the factor of an enclosed
    // part, 30 mm at most), or than the rail's length and 2 mm to spare (26 mm) where a way out
    // had to be cleared, and once more that where the way needed its last push. Where a socket is
    // opened (a tooth, a jaw with its teeth) what makes room goes straight along the up axis, up
    // to twice as far as along the slanted way itself: 52 mm at most. Around a part that touches
    // little, nothing or only a handful of parts move.
    {
      const rows = {}, wrong = [];
      let most = 0, fewest = Infinity, mostBlocks = 0, furthest = 0;
      for ( const id of allIds ) {
        const { to, plan, kind } = planOf( id );
        const blocks = new Set(), cleared = !! ( plan.way && plan.way.blockers.length ), socket = !! ( plan.way && plan.way.given ) || [ ...kind.values() ].includes( 'out' );
        let far = 0;
        for ( const [ k, x ] of to ) { far = Math.max( far, x.length() ); if ( kind.get( k ) !== 'out' ) blocks.add( x.toArray().map( ( n ) => n.toFixed( 6 ) ).join() ); }
        rows[ id ] = [ to.size, blocks.size, mm( far ) ];
        most = Math.max( most, to.size ); fewest = Math.min( fewest, to.size ); mostBlocks = Math.max( mostBlocks, blocks.size ); furthest = Math.max( furthest, far );
        const limit = socket ? 0.052 : Math.max( 0.010 * plan.wide, cleared ? 0.026 : 0 ) + ( plan.pushes.length ? 0.026 : 0 );
        if ( blocks.size > 12 || far > limit + 1e-6 || plan.wide > RULES.wide + 1e-9 ) wrong.push( id + ' ' + J( rows[ id ] ) + ' limit ' + mm( limit ) );
      }
      o.together = { most, fewest, mostBlocks, furthestMm: mm( furthest ), wrong, rows };
      check( 'apart: the rest of the model keeps together: around every part all that moves (but teeth on their own ways out of a selected jaw) does so in 12 pieces or fewer, and no part moves further than the gap (10 mm, up to three times that around an enclosed part), or 26 mm where a way out is cleared, and 26 mm more where the way needed its last push, or 52 mm where a socket is opened; some spreads move 5 parts or fewer',
        ! wrong.length && fewest <= 5 && mostBlocks >= 2, J( o.together ).slice( 0, 1800 ) );
    }

    // ---- no part ends inside another (measured on the meshes, not with the planner's cubes) ----
    // Around eighteen parts: every pair of parts that do not move as one and whose moved boxes are
    // within 1 mm: the points of the one inside the other, both ways (200 points each), at home
    // and spread. A pair fails when it gains more than 3 % of its points. A member leaving its own
    // selected base (a tooth out of its jaw) is measured 0.3 mm under the surface, against the base
    // and against the other members leaving with it: the root sits against the bone, and
    // neighbouring teeth against each other, before and after.
    {
      const centres = [ 'mandible', 'maxilla_l', 'maxilla_r', 'sphenoid_bone', 'frontal_bone', 'temporal_bone_l', 'zygomatic_bone_r', 'occipital_bone', 'parietal_bone_l', 'ethmoid_bone', 'vomer',
        'nasal_bone_l', 'palatine_bone_r', 'tooth_16', 'tooth_26', 'tooth_36', 'tooth_11', 'tooth_47' ].filter( ( k ) => allIds.includes( k ) );
      const fails = [], gains = [], home = new Map();
      let measured = 0, worst = 0;
      const homeOf = ( A, B, deep ) => { const k = A + '|' + B + '|' + deep; if ( ! home.has( k ) ) home.set( k, inside2( A, B, none, none, deep ) ); return home.get( k ); };
      for ( const id of centres ) {
        const { to, kind } = planOf( id );
        for ( const A of to.keys() ) {
          for ( const B of allIds ) {
            if ( B === A || ( to.has( B ) && B < A ) ) continue; // every pair once
            const oa = to.get( A ), ob = offOf( to, B );
            if ( oa.equals( ob ) || ! boxesNear( A, B, oa, ob ) ) continue;
            const deep = kind.get( A ) === 'out' && ( B === id || kind.get( B ) === 'out' ) ? 0.0003 : 0;
            measured ++;
            const before = homeOf( A, B, deep ), after = inside2( A, B, oa, ob, deep ), gain = after - before;
            if ( gain > worst ) worst = gain;
            if ( gain > 0 ) gains.push( id + ':' + A + '/' + B + ' ' + before + '>' + after );
            if ( gain > limit2( A, B ) ) fails.push( id + ':' + A + '/' + B + ' ' + before + '>' + after );
          }
        }
      }
      o.noGain = { level: v.level, centres, measured, worstGain: worst, limit: Math.ceil( 0.03 * 400 ), fails: fails.slice( 0, 20 ), failCount: fails.length, gains: gains.slice( 0, 40 ) };
      check( 'apart: no part is pushed into another: around eighteen parts no pair of parts gains more than 3 % of its sampled points inside each other (rays on the meshes)',
        centres.length >= 15 && measured > 300 && ! fails.length, J( o.noGain ).slice( 0, 1800 ) );
    }

    // ---- around a part on the midline the spread is the same on both sides ----
    if ( midAxis >= 0 ) {
      const ax = [ 'x', 'y', 'z' ][ midAxis ];
      const onMid = ( k ) => Math.abs( v.parts.get( k ).def.center[ midAxis ] - midAt ) <= 0.001;
      const Wd = v._world();
      const mids = allIds.filter( onMid ), pairs = [ ...Wd.twin ].filter( ( [ a ] ) => v.parts.get( a ).def.center[ midAxis ] > midAt );
      const sideways = [], uneven = [], rows = {};
      for ( const id of mids ) {
        const { to, kind } = planOf( id );
        for ( const k of mids ) if ( to.has( k ) && to.get( k )[ ax ] !== 0 ) sideways.push( id + '>' + k + ' ' + mm( to.get( k )[ ax ] ) );
        let w = 0;
        for ( const [ L, R ] of pairs ) {
          if ( kind.get( L ) === 'out' || kind.get( R ) === 'out' ) continue; // along their own ways out, from the data
          const a = offOf( to, L ).clone(), b = offOf( to, R ).clone();
          b[ ax ] = - b[ ax ];
          const d = a.distanceTo( b );
          w = Math.max( w, d );
          if ( d > 0.0005 ) uneven.push( id + ':' + L + '/' + R + ' ' + mm( d ) );
        }
        rows[ id ] = mm( w );
      }
      o.midlineRegion = { mids, pairs: pairs.length, sideways, uneven: uneven.slice( 0, 12 ), unevenMm: rows };
      check( 'apart: around each part on the midline every other part on the midline moves with no sideways share, and every mirrored pair moves as mirror images (within 0.5 mm)',
        mids.length >= 3 && pairs.length >= 10 && ! sideways.length && ! uneven.length, J( o.midlineRegion ) );
    }

    // ---- the gap ----
    // gap = 0.5 x the half diagonal of the smaller of the two boxes, between 4 and 10 mm, times
    // the factor of the selected part (1 for a part that lies open, up to 3 for an enclosed one;
    // the plan says which). By hand, from the manifest's boxes, around parts that lie open:
    //   frontal_bone (half diagonal 88 mm) and nasal_bone_r (19.3206 mm): 9.660 mm;
    //   temporal_bone_l (68 mm) and zygomatic_bone_l (36.942 mm): 18.5 mm -> 10 mm;
    //   mandible and tooth_36: a member in its socket comes right out of its base instead: as far
    //   as takes it out (the planner's exit, in 2 mm steps) and 2 mm more, never less than the gap
    //   (6.771 mm); side by side neighbours that share a way go equally far.
    // A unit goes less far only where it would run into something, and further only where it
    // stands in the way out, was sent on by the last push, or (around a base whose members come
    // out) went along with what makes room for them.
    {
      const want = ( a, b ) => THREE.MathUtils.clamp( 0.5 * Math.min( halfDiag( a ), halfDiag( b ) ), 0.004, 0.010 );
      let exact = 0, less = 0, more = 0, smallest = Infinity, all = 0, widened = 0, widest = 1, outs = 0;
      const over = [], factors = {}, short = [];
      for ( const id of allIds ) {
        const { plan } = planOf( id );
        if ( plan.wide > 1 ) { widened ++; factors[ id ] = [ r6( plan.hidden ), r6( plan.wide ) ]; widest = Math.max( widest, plan.wide ); }
        const wantWide = 1 + ( RULES.wide - 1 ) * THREE.MathUtils.clamp( ( plan.hidden - RULES.hide0 ) / ( RULES.hide1 - RULES.hide0 ), 0, 1 );
        if ( Math.abs( plan.wide - wantWide ) > 1e-9 ) over.push( id + ': factor ' + plan.wide + ' for ' + plan.hidden );
        const sockets = plan.units.some( ( U ) => U.kind === 'out' );
        const plain = ! ( plan.way && plan.way.blockers.length ) && ! plan.pushes.length && ! sockets;
        const Wg = v._world();
        for ( const U of plan.units ) {
          if ( U.kind !== 'near' && U.kind !== 'out' ) continue;
          const d = Math.hypot( ...U.v );
          if ( d === 0 ) continue;
          all ++;
          let w = Math.round( plan.wide * want( id, U.key ) * 1e6 ) / 1e6;
          if ( U.kind === 'out' ) {
            // out of its socket: its own exit and 2 mm, or as far as a neighbour that goes the same way
            const x = Wg.exit( U.key, id, outOf( U.key ).toArray(), 0.03 );
            w = Math.max( w, x > 0 ? x + RULES.popClear : 0 );
            if ( d + 1e-9 < w ) short.push( id + '>' + U.key + ' ' + mm( d ) + ' < ' + mm( w ) );
            if ( d > 0.03 + RULES.popClear + 1e-9 ) over.push( id + '>' + U.key + ' ' + mm( d ) );
            outs ++;
            if ( Math.abs( d - w ) < 1e-9 ) exact ++; else more ++;
          } else if ( U.far ) { if ( d > w + 1e-9 ) over.push( id + '>' + U.key + ' ' + mm( d ) ); less ++; }
          else if ( Math.abs( d - w ) < 1e-9 ) exact ++; else if ( d < w ) less ++; else { more ++; if ( plain && d > 0.010 * plan.wide + 1e-9 ) over.push( id + '>' + U.key + ' ' + mm( d ) ); }
          smallest = Math.min( smallest, d );
        }
      }
      const hand = {};
      if ( allIds.includes( 'frontal_bone' ) && allIds.includes( 'temporal_bone_l' ) ) {
        hand.nasal = mm( offOf( planOf( 'frontal_bone' ).to, 'nasal_bone_r' ).length() ); hand.zygomatic = mm( offOf( planOf( 'temporal_bone_l' ).to, 'zygomatic_bone_l' ).length() );
        hand.tooth = mm( offOf( planOf( 'mandible' ).to, 'tooth_36' ).length() );
        hand.factors = [ 'frontal_bone', 'temporal_bone_l', 'mandible' ].map( ( k ) => planOf( k ).plan.wide );
      }
      o.gap = { units: all, exact, less, more, outs, over, short, smallestMm: mm( smallest ), hand, widened, widest: r6( widest ), factors };
      check( 'apart: the gap: a part that touches the selected one leaves it by half the half-diagonal of the smaller box, between 4 and 10 mm (by hand: nasal around the frontal 9.660 mm, zygomatic around a temporal 10 mm), times the selected part\'s factor: 1 for a part that lies open, more for an enclosed one, 3 at most, by the rule from how enclosed it is; most take exactly that, none more unless it stands in the way out or goes with what makes room for a jaw\'s teeth; a tooth leaves its selected jaw by no less than takes it right out of the bone and 2 mm (a lower molar: 12 mm or more, where the gap alone was 6.771 mm), none by more than 32 mm',
        all > 60 && exact >= all * 0.4 && ! over.length && ! short.length && ( ! groups.length || outs >= 20 ) && ( ! hand.factors || ( hand.zygomatic === 10 && hand.nasal === 9.66 && hand.tooth >= 12 && hand.factors.every( ( x ) => x === 1 ) ) )
        && ( ! allIds.includes( 'vomer' ) || ( widened >= 4 && widest > 2 && factors.vomer && factors.vomer[ 1 ] > 1.5 ) ), J( o.gap ) );
    }

    // ---- units: members move with their base; around its own base a member leaves along its way out ----
    if ( groups.length ) {
      const members = [ ...baseOf.keys() ];
      // (1) around every part that is not their base, the members of a group have exactly their base's offset
      const loose = [];
      for ( const id of allIds ) {
        const { to } = planOf( id );
        for ( const k of members ) {
          const base = baseOf.get( k );
          if ( k === id || base === id ) continue;
          if ( ! offOf( to, k ).equals( offOf( to, base ) ) ) loose.push( id + '>' + k );
        }
      }
      o.unitsTogether = { members: members.length, loose: loose.length, first: loose.slice( 0, 8 ) };
      check( 'apart: around every other part each member of a unit moves exactly as its base does (a jaw keeps its teeth)', members.length > 0 && ! loose.length, J( o.unitsTogether ) );

      // (2) the base selected: each member leaves along the data's way out (the tooth's long axis:
      // within 15 degrees of the axis found here another way, from the middle of the half of its
      // points towards the root to the middle of the half towards the crown; side by side
      // neighbours whose ways lean together take the mean of their ways, still within 15 degrees
      // of each one's own), gains no points inside the base, 0.3 mm under the surface (limit 3 %),
      // and comes right out of its socket: where it ends, none of it is in the base any more (the
      // planner's cubes: two at most), so the whole root shows
      const DEEP = 0.0003, rows = {}, fails = [], offAxis = [], stay = [], inSocket = [];
      let onAxis = 0;
      for ( const g of groups ) {
        const { to, kind } = planOf( g.base );
        rows[ g.base ] = [];
        for ( const k of g.members ) {
          const want = outOf( k ), a = offOf( to, k );
          if ( ! want ) continue;
          if ( a.length() === 0 ) { stay.push( k ); continue; }
          const ang = THREE.MathUtils.radToDeg( a.clone().normalize().angleTo( want ) );
          const q = samplePts( k, 300 ).sort( ( m, n ) => m.dot( want ) - n.dot( want ) ), half = q.length >> 1, lo = new THREE.Vector3(), hi = new THREE.Vector3();
          q.forEach( ( p, i ) => ( i < half ? lo : hi ).add( p ) );
          const rough = THREE.MathUtils.radToDeg( hi.divideScalar( q.length - half ).sub( lo.divideScalar( half ) ).normalize().angleTo( want ) );
          const before = insideCount( pts( k ), g.base, none, DEEP ), after = insideCount( pts( k ), g.base, a, DEEP );
          if ( kind.get( k ) !== 'out' || ang > 15 || rough > 15 ) offAxis.push( k + ' ' + kind.get( k ) + ' ' + ang.toFixed( 3 ) + ' ' + rough.toFixed( 1 ) );
          if ( ang <= 1e-3 ) onAxis ++;
          if ( after > before + Math.ceil( 0.03 * pts( k ).length ) ) fails.push( k + ' ' + before + '>' + after );
          const Wo = v._world(), still = overlap( Wo.solid( k ), Wo.solid( g.base ), a.x, a.y, a.z );
          if ( still > 2 ) inSocket.push( k + ' ' + still );
          rows[ g.base ].push( [ k, mm( a.length() ), + rough.toFixed( 1 ), before, after ] );
        }
      }
      o.unitsOut = { level: v.level, fails, offAxis, stay, inSocket, onAxis, rows };
      check( 'apart: a base selected: each of its members leaves it along its own way out from the data (a tooth along its long axis, checked against the axis found from its points; most exactly, side by side neighbours along the mean of theirs, within 15 degrees), ends with no more points inside the base than it began with, and stands right out of its socket (none of it in the base any more)',
        ! fails.length && ! offAxis.length && ! stay.length && ! inSocket.length && onAxis >= members.length * 0.5 && Object.values( rows ).reduce( ( n, r ) => n + r.length, 0 ) >= members.length - 2, J( o.unitsOut ).slice( 0, 1800 ) );

      // (3) a member selected: its own base does not leave it (it comes out along its rail), the
      // first rail is the data's way out, and whatever moves stands in that way. The plan's pull
      // takes it right out of its base along that rail (none of it in the base any more, 2 mm to
      // spare, within the rail), and on the page it stands there at once: at its rest place (the
      // anchor's shift, none for an upper tooth) and the pull along its way, its base at the rest
      // place, the rail's state saying so, nothing noted as moved by hand
      const wrong = [], noRail = [], pulls = [];
      let shifted = 0;
      for ( const k of members ) {
        const want = outOf( k );
        if ( ! want ) continue;
        const { to, plan, kind } = planOf( k );
        if ( to.has( baseOf.get( k ) ) ) wrong.push( k + ': its base moves' );
        if ( [ ...kind.values() ].some( ( x ) => x === 'near' || x === 'out' ) ) wrong.push( k + ': a part leaves by the gap' );
        if ( ! plan.way || ! plan.way.given || new THREE.Vector3().fromArray( plan.way.dir ).angleTo( want ) > 1e-6 ) wrong.push( k + ': way' );
        if ( ! plan.rails.length ) noRail.push( k ); else if ( new THREE.Vector3().fromArray( plan.rails[ 0 ].dir ).angleTo( want ) > 1e-6 ) wrong.push( k + ': rail' );
        if ( ! plan.rails.length ) continue;
        const Wm = v._world(), pd = want.clone().multiplyScalar( plan.pull || 0 );
        if ( ! ( plan.pull >= 0.006 ) || plan.pull > plan.rails[ 0 ].len + 1e-9 ) wrong.push( k + ': pull ' + mm( plan.pull || 0 ) );
        else if ( plan.pull < plan.rails[ 0 ].len - 1e-9 && overlap( Wm.solid( k ), Wm.solid( baseOf.get( k ) ), pd.x, pd.y, pd.z ) > 2 ) wrong.push( k + ': still in its socket' );
        // on the page
        const page = v._apartTargets( k ), rest = v._ap.rest.clone(), at = page.get( k ) || none, b = page.get( baseOf.get( k ) ) || none;
        if ( at.distanceTo( rest.clone().add( pd ) ) > 1e-9 || b.distanceTo( rest ) > 1e-9 || ! v._ap.back || v._ap.backId !== k || Math.abs( v._ap.back[ 0 ] - plan.pull ) > 1e-12 || v._ap.handAt.size ) wrong.push( k + ': on the page' );
        if ( ( plan.shift ? new THREE.Vector3().fromArray( plan.shift ) : none ).distanceTo( rest ) > 1e-12 ) wrong.push( k + ': rest' );
        pulls.push( mm( plan.pull || 0 ) );
        if ( plan.shift ) shifted ++;
      }
      o.memberSelected = { wrong: wrong.slice( 0, 12 ), noRail, pullsMm: pulls, shifted };
      check( 'apart: a member selected (a tooth): its base stays, nothing leaves by the gap, its way out and its first rail are the data\'s; every member has room to come out, and comes out: pulled along its own axis right out of its socket (6 mm or more, within its rail), standing there at once on the page with its base at its rest place',
        ! wrong.length && ! noRail.length && pulls.length >= members.length - 2 && Math.min( ...pulls ) >= 6, J( o.memberSelected ) );
    }

    // ---- what stands in the way out moves as a whole ----
    // The members whose way out runs into another unit (an upper tooth: the lower jaw with all its
    // teeth stands under it). Around each of them:
    //  - every part of the unit in the way has one and the same offset (the mandible keeps its
    //    teeth), straight along the region's up axis (the jaws open; not along the tooth's slant),
    //    the same way round as the way out;
    //  - sliding the part along its rail, a third at a time, puts none of its points inside any
    //    part of that unit, nor any of theirs inside it;
    //  - with that unit left at home the same slide does (so it had to move).
    if ( groups.length ) {
      const rows = {}, wrong = [];
      let tried = 0, needed = 0;
      for ( const k of [ ...baseOf.keys() ] ) {
        const { to, plan, kind } = planOf( k );
        if ( ! plan.way || ! plan.way.blockers.length || ! plan.rails.length ) continue;
        const dir = new THREE.Vector3().fromArray( plan.rails[ 0 ].dir ), len = plan.rails[ 0 ].len;
        for ( const key of plan.way.blockers ) {
          const U = plan.units.find( ( X ) => X.key === key ), g = groups.find( ( x ) => x.base === key );
          if ( ! g || U.ids.length < 2 ) continue; // a unit of one part
          tried ++;
          const off = offOf( to, key );
          const upAxis = new THREE.Vector3( 0, 0, 0 ).setComponent( Math.max( 0, [ 'X', 'Y', 'Z' ].indexOf( manifest.up ) ), 1 );
          const whole = U.ids.length === g.members.length + 1 && U.ids.every( ( x ) => offOf( to, x ).equals( off ) && kind.get( x ) === 'way' ) && off.length() > 0
            && off.clone().normalize().angleTo( dir ) < Math.PI / 3 + 1e-5 && Math.abs( Math.abs( off.clone().normalize().dot( upAxis ) ) - 1 ) < 1e-9;
          let moved = 0, home = 0;
          const slide = new THREE.Vector3();
          for ( const s of [ 1 / 3, 2 / 3, 1 ] ) {
            slide.copy( dir ).multiplyScalar( len * s );
            for ( const x of U.ids ) {
              if ( boxesNear( k, x, slide, off ) ) moved += inside2( k, x, slide, off );
              if ( boxesNear( k, x, slide, none ) ) home += inside2( k, x, slide, none );
            }
          }
          if ( home > 0 ) needed ++;
          rows[ k + '>' + key ] = { parts: U.ids.length, offMm: mm( off.length() ), railMm: mm( len ), insideMoved: moved, insideAtHome: home, whole };
          if ( ! whole || moved > 0 ) wrong.push( k + '>' + key );
        }
      }
      const molars = [ 'tooth_16', 'tooth_17', 'tooth_26', 'tooth_27' ].filter( ( k ) => allIds.includes( k ) );
      o.wayUnit = { tried, needed, wrong, rows };
      check( 'apart: a part\'s way out is cleared by the whole unit that stands in it: around each upper tooth the mandible and all its teeth move together, by one offset straight along the up axis (the jaws open), and the tooth slides its whole rail without a point inside any of them; left at home, they would be in its way',
        tried >= 8 && ! wrong.length && needed >= tried * 0.5 && molars.every( ( k ) => rows[ k + '>mandible' ] && rows[ k + '>mandible' ].parts === 15 && rows[ k + '>mandible' ].insideAtHome > 0 && rows[ k + '>mandible' ].railMm >= 10 ), J( o.wayUnit ).slice( 0, 1800 ) );
    }
    clean();

    // ---- rails: the selected part slides, stops before it touches, and snaps home ----
    // Every part in turn, spread around it. For each of its rails (three at most):
    //  - a slide past the end stops at the end; the offset is exactly the rail's direction x the length;
    //  - at the end and half way, no pair (the part, another part where it stands now) gains more
    //    than 3 % of its sampled points inside each other (a member on its own way out against
    //    its base: 0.3 mm under the surface);
    //  - a slide to under half a millimetre is home exactly (no offset, the identity), "back in
    //    place" too; while out on one rail the other rails refuse.
    // Every part has a rail: none is listed as without one.
    // All of it from the part's rest place: home, but for a part that goes with the anchor's shift
    // (a lower tooth, the mandible: the cranium stays), which rests where the shift puts it. A
    // tooth starts pulled out along its first rail; the slides below take it from there.
    {
      const fails = [], wrong = [], none0 = [], lens = {}, homeIn = new Map();
      let railsAll = 0, most = 0, railEvents = 0, pulled = 0, rested = 0;
      let counting = true;
      v.on( 'rails', () => { if ( counting ) railEvents ++; } );
      for ( const id of allIds ) {
        v.setApart( false, 0 );
        v.select( id );
        if ( ! v.setApart( true, 0 ) ) { wrong.push( id + ': no spread' ); continue; }
        const rails = v.rails, to = v.apart.offsets, plan = v._ap.plan;
        most = Math.max( most, rails.length );
        if ( ! rails.length ) { none0.push( id + ( plan.boxed ? '' : ' (short)' ) ); continue; }
        lens[ id ] = rails.map( ( r ) => mm( r.len ) );
        const given = plan.way && plan.way.given, base = baseOf.get( id ), rest = v._ap.rest.clone(), atRest = () => ( rest.lengthSq() ? shift( id ).distanceTo( rest ) < 1e-12 && pureMove( id ) : ! v.apart.offsets.has( id ) && ident( id ) );
        if ( rest.lengthSq() ) rested ++;
        if ( plan.pull > 0 ) { if ( v.railState.i !== 0 || Math.abs( v.railState.t - plan.pull ) > 1e-12 || shift( id ).distanceTo( rest.clone().addScaledVector( rails[ 0 ].dir, plan.pull ) ) > 1e-12 ) wrong.push( id + ': not pulled out ' + J( v.railState ) ); pulled ++; v.railTo( 0, 0 ); }
        for ( let i = 0; i < rails.length; i ++ ) {
          railsAll ++;
          const r = rails[ i ];
          const ok = v.railTo( i, r.len + 0.05 );
          const st = v.railState, at = shift( id ), wantAt = rest.clone().addScaledVector( r.dir, r.len );
          if ( ! ok || st.i !== i || st.t !== r.len || at.distanceTo( wantAt ) > 1e-12 || ! pureMove( id ) || ! isFinite( r.len ) || r.len < 0.006 - 1e-9 || r.len > 0.024 + 1e-9 ) wrong.push( id + ' rail ' + i + ': end ' + J( st ) );
          if ( rails.length > 1 && v.railTo( 1 - i, 0.004 ) !== false ) wrong.push( id + ' rail ' + i + ': the other rail answers' );
          for ( const s of [ 1, 0.5 ] ) {
            const slide = rest.clone().addScaledVector( r.dir, r.len * s );
            for ( const k of allIds ) {
              if ( k === id ) continue;
              const ob = offOf( to, k );
              if ( ! boxesNear( id, k, slide, ob ) ) continue;
              const deep = given && i === 0 && k === base ? 0.0003 : 0, key = id + '|' + k + '|' + deep;
              if ( ! homeIn.has( key ) ) homeIn.set( key, inside2( id, k, none, none, deep ) );
              const after = inside2( id, k, slide, ob, deep );
              if ( after > homeIn.get( key ) + limit2( id, k ) ) fails.push( id + ' rail ' + i + ' x' + s + ' / ' + k + ' ' + homeIn.get( key ) + '>' + after );
            }
          }
          // under half a millimetre: home, exactly
          v.railTo( i, 0.0004 );
          if ( v.railState.i !== - 1 || v.railState.t !== 0 || ! atRest() || ! v.xray.matrix.equals( v.parts.get( id ).mesh.matrix ) ) wrong.push( id + ' rail ' + i + ': not home ' + J( v.railState ) );
          v.railTo( i, r.len * 0.5 );
          const out = v.railState.i === i && ! ident( id ) && v.xray.matrix.equals( v.parts.get( id ).mesh.matrix );
          v.railHome( 0 );
          if ( ! out || v.railState.i !== - 1 || ! atRest() ) wrong.push( id + ' rail ' + i + ': back in place' );
        }
      }
      counting = false;
      v.setApart( false, 0 );
      v.select( null );
      o.rails = { level: v.level, parts: Object.keys( lens ).length, rails: railsAll, most, none: none0, pulled, rested, wrong: wrong.slice( 0, 12 ), fails: fails.slice( 0, 12 ), failCount: fails.length, events: railEvents, lensMm: lens };
      check( 'apart: rails: every part has a rail; it slides to its end and no further, exactly along the rail from its rest place; at the end and half way it is inside no other part (3 % of the sampled points at most, on the meshes); under half a millimetre and "back in place" are the rest place exactly (home, or where the anchor\'s shift puts a lower tooth and the mandible); a tooth starts pulled out on its first rail; three rails at most, 6 to 24 mm long',
        railsAll >= allIds.length && ! none0.length && most <= 3 && ! wrong.length && ! fails.length && railEvents > railsAll && ( ! groups.length || ( pulled >= 20 && rested >= 10 ) ), J( o.rails ).slice( 0, 1800 ) );
      clean();
    }

    // ---- every part has a way out, the enclosed ones too ----
    // No part is boxed in. For the parts that are enclosed (their gap is widened), and up to four
    // named ones of the skull that had no rail before:
    //  - the way out was not free: the plan names what stood in it, or sent a part on by the last
    //    push, or it is the way with nothing in its length (what stands further on does not count);
    //  - measured on the meshes: with every part at home, sliding the part along its rail puts its
    //    points inside another part (so something had to move), and spread, the same slide at a
    //    third, two thirds and the whole rail gains no pair more than 3 % of its points;
    //  - what stood in the way moved along the way out, all of it by one offset.
    // On the page such a part, selected and spread, shows its arrow, and the rail calls answer.
    // A mirrored pair spreads as mirror images: the same rails mirrored, every part's offset mirrored (the near side takes its twin's plan in the mirror).
    {
      const Wd = v._world();
      const boxed = [], rows = {}, wrong = [], enclosed = [];
      for ( const id of allIds ) { const { plan } = planOf( id ); if ( plan.boxed || ! plan.rails.length || ! plan.way ) boxed.push( id ); if ( plan.wide > 1 ) enclosed.push( id ); }
      const probe = [ ...new Set( [ ...enclosed, ...[ 'sphenoid_bone', 'ethmoid_bone', 'vomer', 'palatine_bone_l' ].filter( ( k ) => allIds.includes( k ) ) ] ) ].filter( ( k ) => ! boxed.includes( k ) );
      let hadToMove = 0;
      for ( const id of probe ) {
        const { to, plan, kind } = planOf( id );
        if ( ! plan.way || ! plan.rails.length ) continue;
        const r = plan.rails[ 0 ], dir = new THREE.Vector3().fromArray( r.dir ), slide = new THREE.Vector3();
        let home = 0, spread = 0;
        for ( const s3 of [ 1 / 3, 2 / 3, 1 ] ) {
          slide.copy( dir ).multiplyScalar( r.len * s3 );
          for ( const k of allIds ) {
            if ( k === id ) continue;
            const ob = offOf( to, k );
            if ( boxesNear( id, k, slide, none ) ) home += Math.max( 0, inside2( id, k, slide, none ) - inside2( id, k, none, none ) );
            if ( boxesNear( id, k, slide, ob ) && inside2( id, k, slide, ob ) > inside2( id, k, none, none ) + limit2( id, k ) ) { spread ++; wrong.push( id + ' x' + s3.toFixed( 2 ) + ' / ' + k ); }
          }
        }
        if ( home > 0 ) hadToMove ++;
        const train = plan.way.blockers.map( ( k ) => offOf( to, k ) );
        // (one offset for all of them; after a last push some have gone further along the same way)
        const one = train.every( ( x ) => x.length() > 0 && x.clone().normalize().angleTo( dir ) < 1e-5 ) && plan.way.blockers.every( ( k ) => kind.get( k ) === 'way' )
          && ( plan.pushes.length > 0 || train.every( ( x ) => x.distanceTo( train[ 0 ] ) < 1e-9 ) );
        if ( ! one ) wrong.push( id + ': what stood in the way did not move along it as one' );
        rows[ id ] = { hidden: r6( plan.hidden ), wide: r6( plan.wide ), railMm: mm( r.len ), dir: r.dir.map( ( x ) => + x.toFixed( 2 ) ), blockers: plan.way.blockers, tried: plan.way.tried, pushes: plan.pushes.length, insideAtHome: home, pairsOverSpread: spread };
      }
      const pairs = [ ...Wd.twin ].filter( ( [ a, b ] ) => a < b ), uneven = [];
      for ( const [ a, b ] of pairs ) {
        const pa = planOf( a ).plan, pb = planOf( b ).plan;
        // the rails, and every part's offset: the twin's, mirrored (a part on the midline its own)
        const gap3 = ( x, y ) => Math.hypot( x[ 0 ] - y[ 0 ], x[ 1 ] - y[ 1 ], x[ 2 ] - y[ 2 ] );
        if ( pa.rails.length !== pb.rails.length || pa.rails.some( ( r, i ) => gap3( r.dir, Wd.mirror( pb.rails[ i ].dir ) ) > 1e-6 || Math.abs( r.len - pb.rails[ i ].len ) > 1e-6 ) ) { uneven.push( a + ' rails' ); continue; }
        const tw = ( k ) => Wd.twin.get( k ) || k;
        const keys = new Set( [ ...pa.to.keys(), ...[ ...pb.to.keys() ].map( tw ) ] );
        for ( const k of keys ) { const x = pa.to.get( k ) || [ 0, 0, 0 ], y = pb.to.get( tw( k ) ); if ( gap3( x, y ? Wd.mirror( y ) : [ 0, 0, 0 ] ) > 1e-6 ) { uneven.push( a + ' ' + k ); break; } }
      }
      // on the page
      const shown = () => [ ...document.querySelectorAll( '#rails .rail-arrow' ) ].filter( ( b ) => ! b.hidden ).length;
      let page = null;
      if ( probe.length ) {
        const id = probe.includes( 'sphenoid_bone' ) ? 'sphenoid_bone' : probe[ 0 ];
        v.select( id );
        v.setApart( true, 0 );
        land();
        const n = v.rails.length, arrows = shown(), len = n ? v.rails[ 0 ].len : 0;
        const stepped = v.railStep( 0 );
        land();
        const t1 = v.railState.t, moved = ! ident( id );
        const to = v.railTo( 0, 1 ), end = v.railState.t, home = v.railHome( 0 );
        page = { id, n, arrows, state: v.railState, stepped, third: Math.abs( t1 - len / 3 ) < 1e-9, moved, to, end: end === len, home, ident: ident( id ) };
      }
      o.wayOut = { level: v.level, boxed, enclosed, probe, hadToMove, rows, wrong: wrong.slice( 0, 12 ), pairs: pairs.length, uneven, page };
      check( 'apart: every part has a way out: none is boxed in; an enclosed part (the sphenoid, the ethmoid, the vomer, a palatine and the others whose gap is widened) slides its whole rail with no pair gaining points inside each other (on the meshes), while with everything at home the same slide runs into its neighbours; what stood in the way moved along the way; on the page its arrow is shown and the rail calls answer; mirrored parts spread as exact mirror images (rails and every offset)',
        ! boxed.length && ! wrong.length && ( ! allIds.includes( 'sphenoid_bone' ) || ( probe.length >= 4 && hadToMove >= probe.length - 2 ) ) && ! uneven.length
        && ( ! page || ( page.n >= 1 && page.arrows === page.n && page.stepped && page.third && page.moved && page.to && page.end && page.home && page.ident && page.state.i === - 1 ) ), J( o.wayOut ).slice( 0, 2400 ) );
      // the plans are kept: asked for again, the same plan comes back; a changed rule makes them anew
      {
        const first = allIds[ 0 ], a = Wd.planned( first ), b = Wd.planned( first ), left0 = Wd.unplanned().length;
        const was = RULES.gapMax;
        RULES.gapMax = was + 0.001;
        const c = Wd.planned( first );
        RULES.gapMax = was;
        const d = Wd.planned( first ), again = Wd.plan( first );
        const sameTo = ( x, y ) => x.to.size === y.to.size && [ ...x.to ].every( ( [ k, u ] ) => y.to.has( k ) && J( u ) === J( y.to.get( k ) ) ) && J( x.rails ) === J( y.rails );
        o.kept = { same: a === b, anew: c !== a, back: d !== c, equal: sameTo( a, d ) && sameTo( d, again ), unplannedBefore: left0, parts: allIds.length };
        check( 'apart: a plan is worked out once and kept: asked for again the same plan comes back, a changed rule works it out anew, and worked out afresh it is the same plan',
          o.kept.same && o.kept.anew && o.kept.back && o.kept.equal && left0 < allIds.length, J( o.kept ) );
      }
      clean();
    }

    // ---- the arrows on the page ----
    // A part with a rail, spread: one round arrow per rail (three at most), each 44 px or more,
    // inside the view, clear of the card and of the parts tab. A tap takes the part a third of
    // the rail out (animated); "back in place" appears, a round button of the arrow's size right
    // beside the arrow, named in the page's language (no text on it), and the other arrows go; a
    // drag along the arrow slides the part with the finger, a drag across it does not; a long drag
    // stops at the rail's end, where a tap on the arrow sends the part home; a long drag back ends
    // at home exactly. Picking another part, Reset and "Put back" each put the part home.
    {
      const layer = $( 'rails' );
      const arrows = () => [ ...layer.querySelectorAll( '.rail-arrow' ) ].filter( ( b ) => ! b.hidden );
      const pill = () => layer.querySelector( '.rail-home' );
      const centre = ( b ) => { const r = b.getBoundingClientRect(); return [ r.left + r.width / 2, r.top + r.height / 2 ]; };
      const fire = ( b, type, x, y, id = 81, kind = 'touch' ) => b.dispatchEvent( new PointerEvent( type, { pointerId: id, pointerType: kind, isPrimary: true, clientX: x, clientY: y, button: 0, buttons: type === 'pointerup' ? 0 : 1, bubbles: true, cancelable: true, composed: true } ) );
      const turn = ( b ) => { const m = /rotate\(([-\d.]+)deg\)/.exec( b.firstElementChild.style.transform ), a = ( m ? + m[ 1 ] : 0 ) * Math.PI / 180; return [ Math.cos( a ), Math.sin( a ) ]; };
      const drag = ( b, dx, dy, kind ) => { const [ x, y ] = centre( b ); fire( b, 'pointerdown', x, y, 82, kind ); for ( let s = 1; s <= 4; s ++ ) fire( b, 'pointermove', x + dx * s / 4, y + dy * s / 4, 82, kind ); fire( b, 'pointerup', x + dx, y + dy, 82, kind ); land(); };
      const railCount = ( k ) => { v.select( k ); v.setApart( true, 0 ); const n = v.rails.length; v.setApart( false, 0 ); return n; };
      // (a part with one rail: with two, a drag moves the part in the plane of both; see the two-rail case below)
      const withRail = [ 'vomer', 'maxilla_l', ...allIds ].find( ( k ) => allIds.includes( k ) && railCount( k ) === 1 ) || allIds.find( ( k ) => railCount( k ) > 0 );
      const f = o.arrows = { part: withRail };
      v.select( withRail );
      v.setApart( true );
      const during = { rails: v.rails.length, shown: arrows().length }; // while the spread animates: none
      await settle();
      v.renderNow();
      const rails = v.rails, list = arrows();
      const C = v.canvas.getBoundingClientRect(), keep = [ 'card', 'parts-tab' ].map( $ ).filter( ( e ) => e && ! e.hidden ).map( ( e ) => e.getBoundingClientRect() );
      const boxes = list.map( ( b ) => b.getBoundingClientRect() );
      f.during = during;
      f.shown = { rails: rails.length, arrows: list.length, sizes: boxes.map( ( r ) => [ Math.round( r.width ), Math.round( r.height ) ] ), label: list.map( ( b ) => b.getAttribute( 'aria-label' ) ), pill: ! pill().hidden,
        inside: boxes.every( ( r ) => r.left >= C.left && r.right <= C.right && r.top >= C.top && r.bottom <= C.bottom ),
        clear: boxes.every( ( r ) => keep.every( ( k ) => r.right <= k.left || r.left >= k.right || r.bottom <= k.top || r.top >= k.bottom ) ),
        onTop: list.every( ( b ) => { const [ x, y ] = centre( b ); return b.contains( document.elementFromPoint( x, y ) ); } ) };
      check( 'arrows: no arrow while the spread animates; then one per rail (three at most), 44 px or more each way, named in the page\'s language, inside the view, clear of the card and the parts tab, on top of the model; no "back in place" while the part is home',
        during.rails === 0 && during.shown === 0 && rails.length >= 1 && rails.length <= 3 && list.length === rails.length && f.shown.sizes.every( ( s ) => s[ 0 ] >= 44 && s[ 1 ] >= 44 ) && f.shown.label.every( ( s ) => s === t( 'rail_out' ) && s.length > 0 )
        && f.shown.inside && f.shown.clear && f.shown.onTop && ! f.shown.pill, J( f ) );
      // a tap: one third of the rail, animated
      const b0 = list[ 0 ], r0 = rails[ 0 ];
      { const [ x, y ] = centre( b0 ); fire( b0, 'pointerdown', x, y ); fire( b0, 'pointerup', x + 2, y + 1 ); }
      const tapNow = { anim: !! v._ap.anim, moving: v.moving, state: v.railState };
      await settle();
      v.renderNow();
      const pr = pill().getBoundingClientRect(), ar = arrows()[ 0 ].getBoundingClientRect();
      const [ hx, hy ] = centre( pill() ), [ ax, ay ] = centre( arrows()[ 0 ] );
      f.tap = { ...tapNow, t: mm( v.railState.t ), wantMm: mm( r0.len / 3 ), at: mm( shift( withRail ).distanceTo( r0.dir.clone().multiplyScalar( r0.len / 3 ) ) ), arrows: arrows().length, pill: ! pill().hidden, pillText: pill().textContent, pillName: pill().getAttribute( 'aria-label' ), pillTitle: pill().title,
        pillBox: [ Math.round( pr.width ), Math.round( pr.height ) ], arrowBox: [ Math.round( ar.width ), Math.round( ar.height ) ], round: getComputedStyle( pill() ).borderRadius, fromArrow: + Math.hypot( hx - ax, hy - ay ).toFixed( 1 ),
        apart: + Math.max( Math.abs( hx - ax ) - ( pr.width + ar.width ) / 2, Math.abs( hy - ay ) - ( pr.height + ar.height ) / 2 ).toFixed( 1 ), onTop: pill().contains( document.elementFromPoint( hx, hy ) ), icon: !! pill().querySelector( 'svg' ),
        pillClear: keep.every( ( k ) => pr.right <= k.left || pr.left >= k.right || pr.bottom <= k.top || pr.top >= k.bottom ) && pr.left >= C.left && pr.right <= C.right && pr.top >= C.top && pr.bottom <= C.bottom };
      check( 'arrows: a tap on an arrow slides the part one third of its rail out, animated; "back in place" appears as a small round button with a return arrow and no text, the same size as the arrow (48 px), right beside it (their middles under 100 px apart, the two not overlapping), named in the page\'s language for screen readers and as a tooltip, clear of the card and the parts tab; only that rail\'s arrow stays',
        tapNow.anim && tapNow.moving && Math.abs( v.railState.t - r0.len / 3 ) < 1e-9 && f.tap.at < 1e-6 && f.tap.arrows === 1 && f.tap.pill && f.tap.pillText === '' && f.tap.icon && f.tap.pillName === t( 'rail_home' ) && f.tap.pillTitle === t( 'rail_home' )
        && J( f.tap.pillBox ) === J( f.tap.arrowBox ) && f.tap.pillBox[ 0 ] >= 44 && f.tap.pillBox[ 1 ] >= 44 && f.tap.round === '50%' && f.tap.fromArrow < 100 && f.tap.apart >= 0 && f.tap.onTop && f.tap.pillClear, J( f.tap ) );
      // drags
      const [ ex, ey ] = turn( arrows()[ 0 ] );
      const t1 = v.railState.t;
      drag( arrows()[ 0 ], - ey * 60, ex * 60 ); // across the arrow
      const across = v.railState.t;
      drag( arrows()[ 0 ], ex * 30, ey * 30, 'pen' ); // along it, with a pencil
      const along = v.railState.t, onRail = shift( withRail ).clone().cross( r0.dir ).length();
      v.renderNow();
      const [ ex2, ey2 ] = turn( arrows()[ 0 ] ); // the arrow has not turned with the part out
      drag( arrows()[ 0 ], ex * 3000, ey * 3000, 'mouse' );
      v.renderNow();
      const end = { t: v.railState.t, cls: arrows()[ 0 ].classList.contains( 'end' ), name: arrows()[ 0 ].getAttribute( 'aria-label' ) };
      // at the end of the rail a tap on the arrow sends the part home (animated), and so does Enter
      { const b = arrows()[ 0 ], [ x, y ] = centre( b ); fire( b, 'pointerdown', x, y ); fire( b, 'pointerup', x + 1, y + 1 ); }
      const endTap = { anim: !! v._ap.anim, to: v.railState.i };
      await settle();
      v.renderNow();
      endTap.home = ident( withRail ) && v.railState.i === - 1 && v.railState.t === 0; endTap.pill = ! pill().hidden; endTap.arrows = arrows().length; endTap.name = arrows()[ 0 ].getAttribute( 'aria-label' );
      v.railTo( 0, r0.len ); land();
      arrows()[ 0 ].dispatchEvent( new KeyboardEvent( 'keydown', { key: 'Enter', bubbles: true, cancelable: true } ) );
      await settle();
      endTap.key = ident( withRail ) && v.railState.i === - 1;
      f.endTap = endTap;
      await wait( 450 ); // (the page lets no second tap through where a tap has just sent the part home)
      check( 'arrows: at the end of its rail the arrow is named "back in place", and a tap on it (or Enter) sends the part home, animated; then every arrow is back, named as before, and "back in place" is gone',
        end.t === r0.len && end.name === t( 'rail_home' ) && endTap.anim && endTap.to === - 1 && endTap.home && ! endTap.pill && endTap.arrows === rails.length && endTap.name === t( 'rail_out' ) && endTap.key, J( f.endTap ) );
      v.railTo( 0, r0.len ); land(); v.renderNow();
      drag( arrows()[ 0 ], - ex * 6000, - ey * 6000 );
      v.renderNow();
      const back = { state: v.railState, ident: ident( withRail ), has: v.apart.offsets.has( withRail ), pill: ! pill().hidden, arrows: arrows().length };
      f.drag = { t1: mm( t1 ), acrossMm: mm( across ), alongMm: mm( along ), onRail: r6( onRail ), endMm: mm( end.t ), endMark: end.cls, railMm: mm( r0.len ), arrowTurned: r6( Math.hypot( ex2 - ex, ey2 - ey ) ), back };
      check( 'arrows: a drag across the arrow does not move the part, a drag along it (pencil) slides it out along the rail and the arrow keeps its direction, a long drag (mouse) stops at the rail\'s end, a long drag back (finger) ends at home exactly; then every arrow is back and "back in place" is gone',
        Math.abs( across - t1 ) < 0.0005 && along > across + 0.0005 && onRail < 1e-12 && Math.hypot( ex2 - ex, ey2 - ey ) < 1e-3 && end.t === r0.len && end.cls && back.state.i === - 1 && back.state.t === 0 && back.ident && ! back.has && ! back.pill && back.arrows === rails.length, J( f.drag ) );
      // "back in place", the keyboard, and the three ways everything goes home
      arrows()[ 0 ].dispatchEvent( new KeyboardEvent( 'keydown', { key: 'Enter', bubbles: true, cancelable: true } ) );
      await settle();
      const key = v.railState.t;
      pill().click();
      const homing = !! v._ap.anim;
      await settle();
      const home1 = ident( withRail ) && v.railState.i === - 1;
      const outAgain = () => { v.select( withRail ); v.setApart( true, 0 ); v.railTo( 0, 0.006 ); land(); return ! ident( withRail ) && v.railState.i === 0; };
      const other = allIds.find( ( k ) => k !== withRail && ! baseOf.has( k ) && ! groups.some( ( g ) => g.base === k ) );
      const a1 = outAgain();
      v.select( other );
      await settle();
      const slid = r0.dir.clone().multiplyScalar( 0.006 );
      const byPick = { out: a1, home: shift( withRail ).distanceTo( slid ) > 1e-6, state: v.railState, on: v.apart.on, id: v.apart.id };
      v.setApart( false, 0 );
      const a2 = outAgain();
      v.reset();
      await settle();
      const byReset = { out: a2, ident: allIdent(), on: v.apart.on, shown: arrows().length + ( pill().hidden ? 0 : 1 ) };
      const a3 = outAgain();
      v.setApart( false );
      await settle();
      const byOff = { out: a3, ident: allIdent(), shown: arrows().length + ( pill().hidden ? 0 : 1 ) };
      f.home = { keyMm: mm( key ), homing, home1, byPick, byReset, byOff };
      check( 'arrows: Enter on an arrow steps the part out, "back in place" brings it home (animated); picking another part, Reset and "Put back" each end with the part off its rail and no arrow left from it',
        Math.abs( key - r0.len / 3 ) < 1e-9 && homing && home1 && byPick.out && byPick.home && byPick.state.i === - 1 && byPick.on && byPick.id === other && byReset.out && byReset.ident && ! byReset.on && byReset.shown === 0 && byOff.out && byOff.ident && byOff.shown === 0, J( f.home ) );
      clean();
    }

    // ---- with no description of the region: the same rules, nothing region-specific ----
    // The data is taken away (as for a region that has none): every part is its own unit, no way
    // out is given, no midline. The spread must still be sane: around every part nothing is left
    // colliding and not every part moves; around six parts no pair gains points inside each other
    // (but see the hollows below); a member of a unit is now free of its base. Then the data is
    // put back.
    if ( data ) {
      v.setSpreadData( null );
      let f;
      try {
        const bad = [], counts = {};
        let givenWays = 0, railParts = 0, apartFromBase = 0, pieces = 0;
        for ( const id of allIds ) {
          const { to, plan } = planOf( id );
          counts[ id ] = to.size;
          if ( plan.left.length ) bad.push( id + ': left ' + J( plan.left.slice( 0, 2 ) ) );
          if ( to.has( id ) ) bad.push( id + ': the selected part moves' );
          if ( plan.way && plan.way.given ) givenWays ++;
          if ( plan.rails.length ) railParts ++;
          if ( plan.rails.length > 3 ) bad.push( id + ': rails' );
          for ( const [ k, b ] of baseOf ) if ( k !== id && b !== id && ! offOf( to, k ).equals( offOf( to, b ) ) ) { apartFromBase ++; break; }
          pieces = Math.max( pieces, new Set( [ ...to.values() ].map( ( x ) => x.toArray().map( ( n ) => n.toFixed( 6 ) ).join() ) ).size );
          if ( plan.shift || plan.pull ) bad.push( id + ': a socket without the description' );
        }
        const centres = [ 'mandible', 'sphenoid_bone', 'frontal_bone', 'zygomatic_bone_r', 'tooth_16', 'tooth_36' ].filter( ( k ) => allIds.includes( k ) ), fails = [];
        const hollow = [];
        let measured = 0, hollowAll = 0;
        for ( const id of centres ) {
          const { to } = planOf( id );
          for ( const A of to.keys() ) {
            for ( const B of allIds ) {
              if ( B === A || ( to.has( B ) && B < A ) ) continue;
              const oa = to.get( A ), ob = offOf( to, B );
              if ( oa.equals( ob ) || ! boxesNear( A, B, oa, ob ) ) continue;
              // A part that sits in a hollow of another (a tooth in its socket; the data names them:
              // member and base) is the one thing the general rules cannot do right alone: the thin
              // wall of the hollow is finer than the planner's cubes. Counted apart, not failed.
              const hollowPair = baseOf.get( A ) === B || baseOf.get( B ) === A;
              const before = inside2( A, B, none, none ), after = inside2( A, B, oa, ob );
              if ( hollowPair ) { hollowAll ++; if ( after > before + limit2( A, B ) ) hollow.push( id + ':' + A + '/' + B + ' ' + before + '>' + after ); continue; }
              measured ++;
              if ( after > before + limit2( A, B ) ) fails.push( id + ':' + A + '/' + B + ' ' + before + '>' + after );
            }
          }
        }
        f = o.noData = { mostPieces: pieces, most: Math.max( ...Object.values( counts ) ), small: allIds.filter( ( k ) => counts[ k ] <= 15 ).length, bad: bad.slice( 0, 12 ), givenWays, railParts, apartFromBase, measured, fails: fails.slice( 0, 12 ), failCount: fails.length, hollowPairs: hollowAll, hollowInTheWall: hollow.length, hollowFirst: hollow.slice( 0, 6 ) };
      } finally { v.setSpreadData( data ); }
      check( 'apart: with the region\'s description taken away the spread still works by the general rules alone: nothing is left colliding by the plan, 99 in 100 pairs or more gain no points inside each other (six centres, on the meshes; a part in a hollow of another, which only the description can name, counted apart), what moves keeps together in pieces (24 different offsets at most around any part), parts still get rails, no way out is given, nothing is pulled or shifted, and members move free of their base',
        ! f.bad.length && f.fails.length <= f.measured * 0.01 && f.measured > 100 && f.mostPieces <= 24 && f.givenWays === 0 && f.railParts >= 10 && f.apartFromBase > 0, J( f ).slice( 0, 1800 ) );
      clean();
    }

    // ---- 7.3: the card's X / Escape (select null), Hide, the eye of the selected part or its group ----
    {
      const f = o.backRows = {};
      const run = async ( name, sel, act ) => {
        v.select( sel );
        v.setApart( true, 0 );
        land();
        take();
        const c0 = cam();
        act();
        const r = { on: v.apart.on, anim: !! v._ap.anim, t: v.apart.t, selected: v.selected, card: cardHidden() };
        await settle();
        r.ident = allIdent();
        r.cam = camSame( c0 );
        r.events = take();
        f[ name ] = r;
        v.showAll();
        land();
        return r;
      };
      await run( 'x', 'maxilla_r', () => v.select( null ) );
      await run( 'hide', 'maxilla_r', () => v.hide( 'maxilla_r' ) );
      await run( 'eye', 'maxilla_r', () => v.setPartsHidden( [ 'maxilla_r' ], true ) );
      await run( 'groupEye', 'tooth_36', () => v.setPartsHidden( allIds.filter( ( k ) => /^tooth_3\d$/.test( k ) ), true ) );
      const ok = ( r ) => r.on === false && r.anim && r.t === 1 && r.selected === null && r.card && r.ident && r.cam && J( r.events ) === J( [ 'off' ] );
      check( 'apart: the card\'s X, Hide on the selected part, its eye and its group\'s eye: everything goes back, animated from at once; the card closes; the camera stays',
        ok( f.x ) && ok( f.hide ) && ok( f.eye ) && ok( f.groupEye ), J( f ) );
    }

    // ---- Reset: back (animated), hidden parts return, the camera flies home, the selection stays ----
    {
      v.select( 'sphenoid_bone' );
      v.setApart( true, 0 );
      v.setPartsHidden( [ 'parietal_bone_l', 'vomer' ], true );
      v.view( 'front', 0 );
      land();
      take();
      v.reset();
      const r = { on: v.apart.on, anim: !! v._ap.anim, flying: !! v.tween, selected: v.selected, shown: v.shownCount() };
      await settle();
      r.ident = allIdent();
      r.events = take();
      r.selectedAfter = v.selected;
      o.reset = r;
      check( 'apart: Reset puts everything back (animated) while hidden parts return and the camera flies home; the selection stays',
        r.on === false && r.anim && r.flying && r.selected === 'sphenoid_bone' && r.shown === allIds.length && r.ident && r.selectedAfter === 'sphenoid_bone' && J( r.events ) === J( [ 'off' ] ), J( r ) );
      clean();
    }

    // ---- a tap on empty space: nothing ----
    {
      v.select( 'mandible' );
      v.setApart( true, 0 );
      land();
      take();
      const r = v.canvas.getBoundingClientRect();
      let ex = r.left + 30, ey = r.top + r.height - 30;
      for ( const [ x, y ] of [ [ r.left + 30, r.top + r.height - 30 ], [ r.left + 30, r.top + 80 ], [ r.right - 30, r.top + r.height - 30 ] ] ) if ( v.pick( x, y ) === null ) { ex = x; ey = y; break; }
      const before = offsetsCopy(), c0 = cam();
      tap( ex, ey );
      await settle();
      const f = o.emptyTap = { empty: v.pick( ex, ey ) === null, on: v.apart.on, id: v.apart.id, same: sameOffsets( before, v.apart.offsets ) && atTargets(), selected: v.selected, card: ! cardHidden(), cam: camSame( c0 ), events: take() };
      check( 'apart: a tap on empty space changes nothing (selection, card, spread, camera)',
        f.empty && f.on && f.id === 'mandible' && f.same && f.selected === 'mandible' && f.card && f.cam && ! f.events.length, J( f ) );
    }

    // ---- the eye of another part, or of a group without the selected part ----
    {
      const before = offsetsCopy(), c0 = cam();
      const rf = v.reframe;
      let reframes = 0;
      v.reframe = function () { reframes ++; return rf.apply( this, arguments ); };
      let f;
      try {
        v.setPartsHidden( [ 'parietal_bone_l' ], true );
        const a = { hidden: ! v.parts.get( 'parietal_bone_l' ).mesh.visible, on: v.apart.on, anim: !! v._ap.anim };
        v.setPartsHidden( allIds.filter( ( k ) => /^tooth_1\d$/.test( k ) ), true );
        v.setPartsHidden( allIds.filter( ( k ) => /^tooth_1\d$/.test( k ) ).concat( [ 'parietal_bone_l' ] ), false );
        f = o.otherEye = { a, on: v.apart.on, same: sameOffsets( before, v.apart.offsets ) && atTargets(), cam: camSame( c0 ), anim: !! v._ap.anim, flying: !! v.tween };
      } finally { delete v.reframe; }
      // while parts are kept and the framing is the page's own: still no re-framing while spread
      v.setApart( false, 0 );
      v.isolate( 'tooth_11' );
      land();
      app.pickFromList( 'tooth_12' );
      land();
      app.pickFromList( 'tooth_21' );
      land();
      app.pickFromList( 'tooth_22' );
      land();
      const kept = { keeping: v.keeping, framed: v.framed, shown: v.shownCount() };
      v.setApart( true, 0 );
      const c1 = cam();
      let rk = 0;
      v.reframe = function () { rk ++; return rf.apply( this, arguments ); };
      try {
        v.setPartsHidden( [ 'tooth_12' ], true );
        v.hide( 'tooth_21' );
        v.setPartsHidden( [ 'tooth_12', 'tooth_21' ], false );
      } finally { delete v.reframe; }
      f.kept = { ...kept, reframes: rk, cam: camSame( c1 ), flying: !! v.tween, on: v.apart.on };
      f.reframes = reframes;
      f.events = take();
      check( 'apart: the eye of another part or of a group without the selected part: they go and come back in their spread places, nothing else moves, nothing is re-framed (also while parts are kept)',
        f.a.hidden && f.a.on && ! f.a.anim && f.on && f.same && f.cam && ! f.anim && ! f.flying && reframes === 0
        && kept.keeping && kept.framed && kept.shown === 4 && rk === 0 && f.kept.cam && ! f.kept.flying && f.kept.on, J( f ) );
      clean();
    }

    // ---- fewer than two parts shown: off at once (eyes, a group eye, hide=, Hide on the selected part with two shown) ----
    {
      const f = o.fewer = {};
      const keepTwo = ( sel, other ) => allIds.filter( ( k ) => k !== sel && k !== other );
      const run = ( name, sel, other, act ) => {
        v.select( sel );
        v.setApart( true, 0 );
        v.setPartsHidden( keepTwo( sel, other ), true );
        land();
        take();
        const can2 = v.canApart();
        act( sel, other );
        f[ name ] = { can2, on: v.apart.on, anim: !! v._ap.anim, t: v.apart.t, u: shared.uApart.value, ident: allIdent(), can: v.canApart(), shown: v.shownCount(), events: take() };
        v.select( null );
        v.showAll();
        land();
      };
      run( 'eye', 'frontal_bone', 'nasal_bone_l', ( s, p ) => v.setPartsHidden( [ p ], true ) );
      run( 'groupEye', 'frontal_bone', 'tooth_11', () => v.setPartsHidden( allIds.filter( ( k ) => /^tooth_1\d$/.test( k ) ), true ) );
      run( 'hideOption', 'frontal_bone', 'vomer', ( s ) => v.setHidden( allIds.filter( ( k ) => k !== s ) ) );
      // Hide on the selected part when two were shown: animated back would start, but one part is left
      run( 'hideSelected', 'frontal_bone', 'vomer', ( s ) => v.hide( s ) );
      const ok = ( r ) => r.can2 && r.on === false && ! r.anim && r.t === 0 && r.u === 0 && r.ident && ! r.can && r.shown === 1 && J( r.events ) === J( [ 'off' ] );
      check( 'apart: fewer than two parts shown ends the spread at once (offsets 0, shading back, canApart false): an eye, a group eye, hide=, Hide on the selected part',
        ok( f.eye ) && ok( f.groupEye ) && ok( f.hideOption ) && ok( f.hideSelected ), J( f ) );
      clean();
    }

    // ---- Only this: back at once, then "Only this" as today ----
    {
      v.select( 'maxilla_r' );
      v.setApart( true, 0 );
      land();
      take();
      v.isolate( 'maxilla_r' );
      const f = o.isolate = { anim: !! v._ap.anim, on: v.apart.on, t: v.apart.t, ident: allIdent(), alone: v._soloPart(), keeping: v.keeping, flying: !! v.tween, events: take() };
      land();
      const p = v.parts.get( 'maxilla_r' );
      f.plain = p.mat.uniforms.uFx.value === 1 && ! v.xray.visible && p.mat.stencilRef === 0;
      check( 'apart: "Only this" puts everything back at once, then shows the part alone, drawn plain, framed as today',
        ! f.anim && f.on === false && f.t === 0 && f.ident && f.alone === 'maxilla_r' && f.keeping && f.flying && f.plain && J( f.events ) === J( [ 'off' ] ), J( f ) );
      clean();
    }

    // ---- Show all: hidden parts return in their spread places; the spread stays ----
    {
      v.select( 'mandible' );
      v.setApart( true, 0 );
      v.setPartsHidden( [ 'parietal_bone_r', 'hyoid_bone', 'tooth_17' ], true );
      land();
      take();
      const before = offsetsCopy();
      v.showAll();
      const flyingShowAll = !! v.tween;
      land();
      const f = o.showAll = { on: v.apart.on, shown: v.shownCount(), same: sameOffsets( before, v.apart.offsets ), atTargets: atTargets(), back: [ 'parietal_bone_r', 'hyoid_bone', 'tooth_17' ].map( ( id ) => mm( shift( id ).distanceTo( before.get( id ) || none ) ) ), events: take(), flyingShowAll };
      check( 'apart: Show all brings hidden parts back in their spread places; the spread stays on',
        f.on && f.shown === allIds.length && f.same && f.atTargets && f.back.every( ( x ) => x === 0 ) && ! f.events.length, J( f ) );
    }

    // ---- a pick on the model (a tap on a moved part) re-centres; the camera does not move ----
    {
      v.select( allIds.includes( 'sphenoid_bone' ) ? 'sphenoid_bone' : 'mandible' ); // (around the sphenoid the maxilla moves; around the mandible the cranium is the anchor and stays)
      v.setApart( true, 0 );
      v.view( 'front', 0 );
      land();
      take();
      const s = screenPointOn( 'maxilla_r' );
      // the same screen point with the parts unmoved would hit something else (or nothing)
      const c0 = cam();
      let f = { found: !! s };
      if ( s ) {
        tap( s.x, s.y );
        const an = v._ap.anim;
        f = { found: true, unmoved: s.unmoved, selected: v.selected, on: v.apart.on, id: v.apart.id, anim: !! an, fromMandible: an ? mm( v.parts.get( 'mandible' ).mesh.matrix.elements[ 12 ] ) : null, flying: !! v.tween };
        // mid-animation the overlay follows the new part as it slides home
        if ( an ) { v._stepApart( an.t0 + 100 ); f.xrayFollows = v.xray.matrix.equals( v.parts.get( 'maxilla_r' ).mesh.matrix ) && ! isI( v.xray.matrix ); }
        await settle();
        f.home = ident( 'maxilla_r' ) && isI( v.xray.matrix );
        f.atTargets = atTargets();
        f.cam = camSame( c0 );
        f.events = take();
        f.mandibleMoved = shift( 'mandible' ).length() > 0;
      }
      o.pickModel = f;
      check( 'apart: a tap on a moved part selects it; the spread re-centres on it (every part animates from where it is, the overlay follows the part home); the camera does not move',
        f.found && f.unmoved !== 'maxilla_r' && f.selected === 'maxilla_r' && f.on && f.id === 'maxilla_r' && f.anim && ! f.flying && f.xrayFollows && f.home && f.atTargets && f.cam && f.mandibleMoved && J( f.events ) === J( [ 'on:maxilla_r' ] ), J( f ) );
    }

    // ---- a pick from the list: the same, and the camera moves as a list pick does ----
    {
      take();
      app.pickFromList( 'zygomatic_bone_l' );
      const f = o.pickList = { selected: v.selected, on: v.apart.on, id: v.apart.id, anim: !! v._ap.anim, flying: !! v.tween };
      await settle();
      // the part faces the camera, measured where it will be: the point the camera turns about lies
      // between the skull's centre and the part's moved centre (focusPart)
      f.center = v.partCenter( 'zygomatic_bone_l' ).toArray().map( r6 );
      f.centerMoved = v.partCenter( 'zygomatic_bone_l' ).distanceTo( new THREE.Vector3().fromArray( v.parts.get( 'zygomatic_bone_l' ).def.center ) ) === 0
        ? 0 : mm( v.partCenter( 'zygomatic_bone_l' ).distanceTo( new THREE.Vector3().fromArray( v.parts.get( 'zygomatic_bone_l' ).def.center ) ) );
      v.select( 'mandible' ); // re-centred: the zygomatic now has an offset
      land();
      const pc = v.partCenter( 'zygomatic_bone_l' ), want = new THREE.Vector3().fromArray( v.parts.get( 'zygomatic_bone_l' ).def.center ).add( v.apart.offsets.get( 'zygomatic_bone_l' ) || none );
      f.partCenterOffset = pc.distanceTo( want ) < 1e-12;
      f.events = take();
      check( 'apart: a pick from the list re-centres the spread and the camera turns as a list pick does; partCenter is where the part will be',
        f.selected === 'zygomatic_bone_l' && f.on && f.id === 'zygomatic_bone_l' && f.anim && f.flying && f.centerMoved === 0 && f.partCenterOffset && J( f.events ) === J( [ 'on:zygomatic_bone_l', 'on:mandible' ] ), J( f ) );
    }

    // ---- a view button: camera only; the marked view stays with the spread ----
    {
      take();
      const before = offsetsCopy();
      const btn = document.querySelector( '#views button[data-view="right"]' );
      if ( btn ) btn.click(); else v.view( 'right' );
      const flying = !! v.tween;
      await settle();
      const name = v.viewName();
      v.setApart( false );
      await settle();
      const nameOff = v.viewName();
      v.setApart( true );
      await settle();
      const f = o.viewButton = { flying, same: sameOffsets( before, v.apart.offsets ), on: v.apart.on, name, nameOff, nameOn: v.viewName(), events: take() };
      check( 'apart: a view button moves the camera only (the spread stays); switching the spread off and on keeps the view marked (the camera does not move)',
        flying && f.same && f.on && name === 'right' && nameOff === 'right' && f.nameOn === 'right' && J( f.events ) === J( [ 'off', 'on:mandible' ] ), J( f ) );
    }

    // ---- the free area changes; the language changes: the spread stays ----
    {
      take();
      const before = offsetsCopy();
      const ins = { ...v.insets };
      v.setInsets( { right: ins.right + 200 }, false );
      land();
      v.setInsets( ins, false );
      land();
      const lang = [ ...document.querySelectorAll( '#lang-seg button' ) ];
      const was = document.documentElement.lang;
      lang.find( ( b ) => b.dataset.lang !== was )?.click();
      lang.find( ( b ) => b.dataset.lang === was )?.click();
      const f = o.areaAndLanguage = { on: v.apart.on, same: sameOffsets( before, v.apart.offsets ) && atTargets(), langBack: document.documentElement.lang === was, events: take() };
      check( 'apart: a change of the free area and of the language leave the spread as it is', f.on && f.same && f.langBack && ! f.events.length, J( f ) );
    }

    // ---- 7.4: every fitting helper measures the parts at their target offsets ----
    {
      v.setApart( false, 0 );
      v.select( 'mandible' );
      v.reset( 0 );
      land();
      const plain = Float32Array.from( v._outlinePoints() );
      const cache = v._fitPts;
      const rad0 = v._shownRadius();
      v.setApart( true, 0 );
      const moved = v._outlinePoints();
      let err = 0, n = 0;
      for ( const [ id, from, to ] of cache.ranges ) {
        const off = v.apart.offsets.get( id ) || new THREE.Vector3();
        for ( let i = from; i < to; i += 3 ) { err = Math.max( err, Math.abs( moved[ i ] - plain[ i ] - off.x ), Math.abs( moved[ i + 1 ] - plain[ i + 1 ] - off.y ), Math.abs( moved[ i + 2 ] - plain[ i + 2 ] - off.z ) ); n ++; }
      }
      const sameCache = v._fitPts === cache && Float32Array.from( cache.pts ).every( ( x, i ) => x === plain[ i ] );
      // a part's points, the shown points, the shown radius, a part's centre
      const pp = v._partPoints( 'frontal_bone' );
      const offF = v.apart.offsets.get( 'frontal_bone' ) || new THREE.Vector3(); // (none: the cranium is the anchor around the mandible)
      const pp0 = v.parts.get( 'frontal_bone' ).mesh.geometry.getAttribute( 'position' ).array;
      const partOk = Math.abs( pp[ 0 ] - pp0[ 0 ] - offF.x ) < 1e-6 && Math.abs( pp[ 1 ] - pp0[ 1 ] - offF.y ) < 1e-6;
      v.setPartsHidden( allIds.filter( ( k ) => ! [ 'mandible', 'frontal_bone' ].includes( k ) ), true );
      const sp = v._shownPoints();
      // the shown points of frontal and mandible: the frontal's come with its offset
      let sOk = true;
      { const ids = [ 'frontal_bone', 'mandible' ].filter( ( k ) => v.parts.get( k ).mesh.visible ); let at = 0;
        let total = 0; for ( const k of ids ) total += v.parts.get( k ).mesh.geometry.getAttribute( 'position' ).count;
        const stride = Math.max( 1, Math.ceil( total / 6000 ) );
        for ( const k of [ ...v.parts.keys() ].filter( ( x ) => ids.includes( x ) ) ) {
          const a = v.parts.get( k ).mesh.geometry.getAttribute( 'position' ).array, off = v.apart.offsets.get( k ) || new THREE.Vector3();
          if ( Math.abs( sp[ at ] - a[ 0 ] - off.x ) > 1e-6 || Math.abs( sp[ at + 2 ] - a[ 2 ] - off.z ) > 1e-6 ) sOk = false;
          at += 3 * Math.ceil( a.length / 3 / stride );
        } }
      const radSpread = v._shownRadius();
      const g = v.parts.get( 'frontal_bone' ).mesh.geometry, gm = v.parts.get( 'mandible' ).mesh.geometry;
      const want = gm.boundingSphere.clone().translate( v.apart.offsets.get( 'mandible' ) || new THREE.Vector3() ).union( g.boundingSphere.clone().translate( offF ) ).radius; // (the mandible with the anchor's shift)
      v.setPartsHidden( allIds, false );
      // in mid-animation the helpers measure the targets, not the offsets on screen
      // (a part that the spread moves: the frontal bone, or where the cranium is what stays, the first that goes)
      const mk = [ 'frontal_bone', ...v.apart.offsets.keys() ].find( ( k ) => k !== v.selected && v.apart.offsets.has( k ) && v.apart.offsets.get( k ).lengthSq() > 1e-12 ) || 'frontal_bone';
      v.setApart( false, 0 );
      const pc0 = v.partCenter( mk ).clone();
      v.setApart( true ); // animated, not one step drawn yet: nothing has moved on screen
      const offA = v.apart.offsets.get( mk );
      const midOk = !! ( v._ap.anim && offA && offA.lengthSq() > 1e-12 && v.partCenter( mk ).distanceTo( pc0.clone().add( offA ) ) < 1e-9 );
      v.setApart( true, 0 ); // the same part: no change
      v._stepApart( Infinity );
      const f = o.fitting = { points: n / 3, errMm: mm( err ), sameCache, partOk, shownOk: sp.length > 0 && sOk, midOk, radiusMm: [ mm( rad0 ), mm( radSpread ), mm( want ) ] };
      check( 'apart: fitting helpers measure the target offsets: the outline points (cache unmoved, offsets added per part range), a part\'s points, the shown points, the shown radius, also in mid-animation',
        err < 1e-6 && sameCache && partOk && f.shownOk && midOk && Math.abs( radSpread - want ) < 1e-9, J( f ) );
      // the home view while spread fills about 80 % of the free area with the moved outline
      v.view( 'home', 0 );
      land();
      const box = ( pts ) => {
        const W = v.width, H = v.height, q = new THREE.Vector3();
        v.camera.updateMatrixWorld(); v.camera.updateProjectionMatrix();
        let x0 = Infinity, x1 = - Infinity, y0 = Infinity, y1 = - Infinity;
        for ( let i = 0; i < pts.length; i += 3 ) {
          q.set( pts[ i ], pts[ i + 1 ], pts[ i + 2 ] ).applyMatrix4( v.root.matrixWorld ).project( v.camera );
          const px = ( q.x + 1 ) / 2 * W, py = ( 1 - q.y ) / 2 * H;
          x0 = Math.min( x0, px ); x1 = Math.max( x1, px ); y0 = Math.min( y0, py ); y1 = Math.max( y1, py );
        }
        const ins = v.insets, fw = W - ins.left - ins.right, fh = H - ins.top - ins.bottom;
        return { fill: + Math.max( ( x1 - x0 ) / fw, ( y1 - y0 ) / fh ).toFixed( 3 ), dx: + ( ( ( x0 + x1 ) / 2 - ( ins.left + fw / 2 ) ) / fw ).toFixed( 3 ), dy: + ( ( ( y0 + y1 ) / 2 - ( ins.top + fh / 2 ) ) / fh ).toFixed( 3 ) };
      };
      const home = box( v._outlinePoints() ), dHome = v.camera.position.distanceTo( v.controls.target );
      v.setApart( false, 0 );
      v.view( 'home', 0 );
      land();
      const dPlain = v.camera.position.distanceTo( v.controls.target );
      f.home = { ...home, spreadDist: r6( dHome ), plainDist: r6( dPlain ) };
      check( 'apart: the home view while spread frames the moved outline (about 80 % of the free area, centred; the camera further out than without the spread)',
        home.fill > 0.76 && home.fill < 0.84 && Math.abs( home.dx ) < 0.03 && Math.abs( home.dy ) < 0.03 && dHome > dPlain + 1e-4, J( f.home ) );
      clean();
    }

    // ---- 7.4: the zoom limit, and nothing clipped at any view at the closest zoom ----
    {
      const depthMin = () => {
        const c = v.camera; c.updateMatrixWorld();
        const fwd = c.getWorldDirection( new THREE.Vector3() ), cp = c.position, q = new THREE.Vector3();
        let m = Infinity;
        for ( const p of v.parts.values() ) {
          if ( ! p.mesh.visible ) continue;
          p.mesh.updateMatrixWorld();
          const a = p.mesh.geometry.getAttribute( 'position' ).array;
          for ( let i = 0; i < a.length; i += 6 ) { const d = q.set( a[ i ], a[ i + 1 ], a[ i + 2 ] ).applyMatrix4( p.mesh.matrixWorld ).sub( cp ).dot( fwd ); if ( d < m ) m = d; }
        }
        return m;
      };
      const rows = {};
      let worst = Infinity;
      for ( const centre of [ 'mandible', 'sphenoid_bone', 'maxilla_r', 'maxilla_l', 'tooth_36' ] ) {
        v.setApart( false, 0 );
        v.select( centre );
        v.setApart( true, 0 );
        const reach = Math.max( ...[ ...v.apart.offsets.values() ].map( ( x ) => x.length() ) );
        const row = rows[ centre ] = { minDist: r6( v.controls.minDistance ), want: r6( 0.12 + reach ) };
        for ( const name of [ 'home', 'front', 'back', 'right', 'left', 'top', 'below' ] ) {
          v.view( name, 0 );
          land();
          const t = v.controls.target, dir = v.camera.position.clone().sub( t ).normalize();
          const atView = depthMin();
          v.camera.position.copy( t ).addScaledVector( dir, v.controls.minDistance );
          v.camera.lookAt( t );
          v.controls.update();
          const close = depthMin();
          row[ name ] = [ mm( atView ), mm( close ) ];
          worst = Math.min( worst, atView, close );
        }
      }
      v.setApart( false, 0 );
      const offMin = v.controls.minDistance;
      o.clip = { near: v.camera.near, worstMm: mm( worst ), offMin, rows };
      check( 'apart: the zoom limit grows by the largest offset while spread (back to 0.12 m after); at every view, framed and at the closest zoom, nothing is nearer than the near plane (centres: mandible, sphenoid, both maxillae, tooth 36)',
        Object.values( rows ).every( ( r ) => Math.abs( r.minDist - r.want ) < 1e-6 ) && offMin === 0.12 && worst > v.camera.near + 0.0005, J( o.clip ).slice( 0, 900 ) );
      clean();
    }

    // ---- a level change keeps the offsets (Low, Medium, Full and back) ----
    {
      const lv0 = v.level;
      v.select( 'sphenoid_bone' );
      v.setApart( true, 0 );
      land();
      take();
      const before = offsetsCopy();
      let computes = 0;
      const tg = v._apartTargets;
      v._apartTargets = function () { computes ++; return tg.apply( this, arguments ); };
      const seen = [];
      try {
        for ( const lv of [ 'low', 'medium', 'full', 'medium', 'low', lv0 ] ) {
          if ( v.level !== lv ) await app.setLevel( lv );
          seen.push( [ v.level, sameOffsets( before, v.apart.offsets ) && atTargets() && v.apart.on && shared.uApart.value === 1 ] );
        }
      } finally { delete v._apartTargets; }
      const f = o.levels = { seen, computes, events: take() };
      check( 'apart: a change of level (Low, Medium, Full and back) keeps the offsets and the directions (nothing computed again)',
        seen.every( ( s ) => s[ 1 ] ) && seen.some( ( s ) => s[ 0 ] === 'full' ) && seen.some( ( s ) => s[ 0 ] === 'low' ) && computes === 0 && ! f.events.length, J( f ) );
    }

    // ---- the stress copies and the speed test switch the spread off first, at once ----
    {
      take();
      v.setStress( 2, false );
      const s = { on: v.apart.on, anim: !! v._ap.anim, ident: allIdent(), t: v.apart.t, can: v.canApart() };
      v.setStress( 1, false );
      v.setApart( true, 0 );
      land();
      // the speed test (a short run): off at its start
      const r = await runSpeedTest( v, { moveSec: 0.1, restSec: 0.05 } );
      const sp = { on: v.apart.on, ident: allIdent(), frames: r.phases.every( ( p ) => p.frames > 0 ) };
      const f = o.stressAndSpeed = { s, sp, events: take() };
      check( 'apart: the stress copies and the speed test end the spread at once',
        ! s.on && ! s.anim && s.ident && s.t === 0 && ! s.can && ! sp.on && sp.ident && sp.frames && J( f.events ) === J( [ 'off', 'on:sphenoid_bone', 'off' ] ), J( f ) );
      clean();
    }

    // ---- the shading while apart (7.5): uApart takes the fine shadow to the part's own and fades the
    // suture lines; measured on pixels with the parts unmoved and the uniform set by hand ----
    if ( ! v.fallback ) {
      v.select( null );
      v.view( 'front', 0 );
      land();
      const grab = () => new Promise( ( resolve ) => {
        v.afterRender = () => {
          const src = v.renderer.domElement, c = document.createElement( 'canvas' );
          c.width = src.width; c.height = src.height;
          const ctx = c.getContext( '2d', { willReadFrequently: true } );
          ctx.drawImage( src, 0, 0 );
          resolve( ctx.getImageData( 0, 0, c.width, c.height ).data );
        };
        v.renderNow();
      } );
      const sutK = shared.uSutK.value;
      let A, B, C, D;
      try {
        shared.uApart.value = 0; A = await grab(); // as today
        shared.uSutK.value = 0; B = await grab(); // as today without suture lines
        shared.uApart.value = 1; D = await grab(); // apart, without suture lines: the fine shadow alone
        shared.uSutK.value = sutK; C = await grab(); // apart
      } finally { shared.uSutK.value = sutK; shared.uApart.value = 0; v.renderNow(); }
      const diff = ( x, y, i ) => Math.abs( x[ i ] - y[ i ] ) + Math.abs( x[ i + 1 ] - y[ i + 1 ] ) + Math.abs( x[ i + 2 ] - y[ i + 2 ] );
      let sut = 0, sutGone = 0, fine = 0, opaque = 0;
      for ( let i = 0; i < A.length; i += 4 ) {
        if ( A[ i + 3 ] < 200 ) continue;
        opaque ++;
        // a suture pixel (it changes when the lines are switched off): apart, it looks as without lines
        if ( diff( A, B, i ) > 24 ) { sut ++; if ( diff( C, D, i ) <= 6 ) sutGone ++; }
        // the fine shadow: apart without lines differs from today without lines
        if ( diff( B, D, i ) > 24 ) fine ++;
      }
      const f = o.shading = { opaque, suturePx: sut, sutureGone: sut ? + ( sutGone / sut ).toFixed( 3 ) : 0, finePx: fine, fineShare: + ( fine / opaque ).toFixed( 4 ) };
      check( 'apart: uApart fades the suture lines out (with uApart 1 the suture pixels look as with no lines)', sut > 200 && f.sutureGone > 0.95, J( f ) );
      // (only while the baked crease shadow is drawn: with uAoShow 0 there is none to blend)
      if ( shared.uAoShow.value > 0.5 ) check( 'apart: uApart blends the fine shadow to that of the part alone (pixels change where the contact shadow of the whole skull was)', f.fineShare > 0.002, J( f ) );
    }

    // ---- the fallback shader (shader=toon): the parts move; no shading change ----
    if ( v.fallback ) {
      v.select( 'mandible' );
      v.setApart( true, 0 );
      land();
      const toon = [ ...v.parts.values() ].every( ( p ) => p.mesh.material.isMeshToonMaterial && ! ( p.mesh.material.uniforms && p.mesh.material.uniforms.uApart ) );
      const f = o.fallback = { toon, moved: ! ident( 'maxilla_r' ) && atTargets() };
      check( 'apart: with the fallback shader the parts move, and nothing in its shading changes', toon && f.moved, J( f ) );
      clean();
    } else {
      // the cel materials share the one uApart value (the selected part included)
      const f = o.uniform = { shared: [ ...v.parts.values() ].every( ( p ) => p.mat.uniforms.uApart === shared.uApart ), hull: ! v.parts.get( 'mandible' ).hullMat.uniforms.uApart };
      check( 'apart: every cel material shares the one uApart value', f.shared && f.hull, J( f ) );
    }

    // ---- the view mark and the eyes' batch still work while spread ----
    {
      v.select( 'mandible' );
      v.setApart( true, 0 );
      v.view( 'front', 0 );
      land();
      take();
      const a = v.viewName();
      v.setApart( false, 0 );
      v.setApart( true, 0 );
      land();
      const b = v.viewName();
      const avs = { n: 0 };
      const av = v.applyVisibility;
      v.applyVisibility = function () { avs.n ++; return av.apply( this, arguments ); };
      let ret;
      try { ret = v.setPartsHidden( [ 'nasal_bone_l', 'nasal_bone_r' ], true ); } finally { delete v.applyVisibility; }
      const f = o.markAndBatch = { a, b, ret, av: avs.n, on: v.apart.on, events: take() };
      v.setPartsHidden( [ 'nasal_bone_l', 'nasal_bone_r' ], false );
      check( 'apart: while spread the front view stays marked and an eye batch is one applyVisibility',
        a === 'front' && b === 'front' && ret === true && f.av === 1 && f.on && J( f.events ) === J( [ 'off', 'on:mandible' ] ), J( f ) );
      clean();
    }

    // ---- "moving" is true for as long as the animation runs ----
    // also when nothing else says so: the frame's own flag down and the 150 ms rest timer run
    // out, as when two frames of the animation are drawn more than 150 ms apart; a frame drawn
    // that late fires no 'rest', and the animation still ends where it should
    {
      v.select( 'mandible' );
      land();
      await settle();
      await wait( 200 );
      take();
      // the viewer waits: no frame asked for, no flag, no rest timer
      const hold = () => { cancelAnimationFrame( v._raf ); v._raf = 0; clearTimeout( v._rafGuard ); v._moving = false; clearTimeout( v._restTimer ); v._restTimer = 0; };
      v.setApart( true, 1000 );
      hold();
      const r0 = rests.n;
      const f = o.movingGetter = { start: { anim: !! v._ap.anim, tween: !! v.tween, moving: v.moving } };
      await wait( 60 );
      v._frame( performance.now() ); // one frame of the animation
      hold();
      await wait( 170 ); // and none for more than 150 ms
      f.gap = { anim: !! v._ap.anim, t: r6( v.apart.t ), moving: v.moving, rests: rests.n - r0 };
      v._frame( performance.now() ); // the late frame
      f.late = { anim: !! v._ap.anim, t: r6( v.apart.t ), moving: v.moving, rests: rests.n - r0 };
      await settle();
      f.end = { t: v.apart.t, atTargets: atTargets(), restsBefore: f.late.rests };
      await wait( 250 );
      f.after = { moving: v.moving, rests: rests.n - r0 };
      check( 'apart: moving stays true while the animation runs, with no frame flag and no rest timer (two frames more than 150 ms apart); no rest fires before the animation ends, one after',
        f.start.anim && ! f.start.tween && f.start.moving === true && f.gap.anim && f.gap.moving === true && f.gap.rests === 0 && f.gap.t > 0 && f.gap.t < 1
        && f.late.anim && f.late.moving === true && f.late.rests === 0 && f.late.t > f.gap.t && f.late.t < 1 && f.end.t === 1 && f.end.atTargets && f.after.moving === false && f.after.rests >= 1, J( f ) );
      clean();
    }

    // ---- the view mark and a finger that slips during the view's flight ----
    // The press lands 60 ms into the flight of a view button and rests while the flight draws on
    // to 200 ms; then it slips (the controls turn the camera 0.02 rad and stop the flight), and
    // the tap rule puts the flight back. The camera ends exactly at the view, so the mark stays
    // all the way. A real turn (0.3 rad) made the same way still takes the mark off.
    {
      await settle();
      const r = v.canvas.getBoundingClientRect();
      const press = ( name, turn ) => {
        v.view( name );
        const tw = v.tween;
        v._stepTween( tw.t0 + 60 );
        v.renderNow();
        v.controls.dispatchEvent( { type: 'start' } );
        v._stepTween( tw.t0 + 200 );
        v.renderNow();
        const during = v.viewName();
        const t = v.controls.target;
        v.camera.position.sub( t ).applyAxisAngle( v.camera.up, turn ).add( t );
        v.camera.lookAt( t );
        v.controls.dispatchEvent( { type: 'change' } );
        const stopped = ! v.tween;
        v.renderNow();
        const slipped = v.viewName();
        v.controls.dispatchEvent( { type: 'end' } );
        return { during, stopped, slipped };
      };
      const a = press( 'top', 0.02 );
      v.tap( r.left + 3, r.bottom - 3 ); // the page's tap rule: the flight comes back
      a.back = !! v.tween;
      land();
      a.name = v.viewName();
      a.off = r6( v.camera.quaternion.angleTo( v._viewQ ) );
      const b = press( 'front', 0.3 );
      land();
      b.name = v.viewName();
      o.markSlip = { slip: a, turn: b };
      check( 'view mark: a press that slips during the view\'s flight (the flight drawn on under it, then put back by the tap rule) keeps the mark, and the camera ends at the view; a real turn during the flight takes it off',
        a.during === 'top' && a.stopped && a.slipped === 'top' && a.back && a.name === 'top' && a.off < 1e-6 && b.during === 'front' && b.stopped && b.slipped === null && b.name === null, J( o.markSlip ) );
      clean();
    }

    // ---- the time of a plan (the page keeps it; the solids are made ahead, in idle slices) ----
    {
      const rows = {};
      let worst = 0;
      for ( const id of [ 'mandible', 'sphenoid_bone', 'frontal_bone', 'tooth_16', 'zygomatic_bone_l' ].filter( ( k ) => allIds.includes( k ) ) ) {
        v.select( id );
        v.setApart( true, 0 );
        rows[ id ] = { planMs: + v._ap.computeMs.toFixed( 2 ), solidsMs: + v._ap.solidMs.toFixed( 2 ), moved: v.apart.offsets.size, rails: v.rails.length };
        worst = Math.max( worst, v._ap.computeMs + v._ap.solidMs );
        v.setApart( false, 0 );
      }
      o.planTime = { level: v.level, rows };
      check( 'apart: working out a spread takes under 100 ms here (five parts; the solids were made ahead)', worst < 100, J( o.planTime ) );
      clean();
    }

    // ---- two rails: the part slides in the plane of both ----
    {
      clean();
      const W = v._world(), two = [], o = { parts: 0, gaveWay: 0, wrong: [] };
      for ( const id of v.parts.keys() ) {
        v.setApart( false, 0 ); v.select( id );
        if ( ! v.setApart( true, 0 ) || v.rails.length !== 2 ) continue;
        two.push( id );
        const [ r0, r1 ] = v.rails, pos = new Map( [ ...v.apart.offsets ].filter( ( [ k ] ) => k !== id ).map( ( [ k, x ] ) => [ k, x.toArray() ] ) );
        const here = () => ( v.apart.offsets.get( id ) || new THREE.Vector3() ).clone();
        const want = ( s ) => r0.dir.clone().multiplyScalar( s[ 0 ] ).addScaledVector( r1.dir, s[ 1 ] );
        const bad = ( why ) => { if ( o.wrong.length < 12 ) o.wrong.push( id + ': ' + why ); };
        // a little along both: exactly the sum of the two shares (when the place is free)
        const a = Math.min( 0.004, r0.len ), b = Math.min( 0.003, r1.len );
        v.railMove( [ a, b ], 0 ); land();
        let st = v.railState;
        if ( W.free( id, want( [ a, b ] ).toArray(), pos ) ) { if ( here().distanceTo( want( [ a, b ] ) ) > 1e-9 || st.s[ 0 ] !== a || st.s[ 1 ] !== b || st.i !== 0 ) bad( 'a little along both: not the sum of the shares ' + J( st ) ); }
        // far beyond both ends: each share clamped to its own rail; the part is in no other part (the other rail's share gave way when needed)
        v.railMove( [ 1, 1 ], 0 ); land();
        st = v.railState;
        if ( st.s[ 0 ] > r0.len + 1e-12 || st.s[ 1 ] > r1.len + 1e-12 || st.s[ 0 ] !== r0.len ) bad( 'beyond the ends: not clamped, or the held rail gave way ' + J( st ) );
        if ( here().distanceTo( want( st.s ) ) > 1e-9 ) bad( 'beyond the ends: not at the shares' );
        if ( st.s[ 1 ] > 0 && ! W.free( id, here().toArray(), pos ) ) bad( 'beyond the ends: in another part' );
        if ( st.s[ 1 ] < r1.len ) o.gaveWay ++;
        // the keyboard's way: one rail at a time still works from here, and "back" is home
        v.railTo( 1, 0 ); land();
        st = v.railState;
        if ( st.s[ 1 ] !== 0 || st.s[ 0 ] !== r0.len || st.i !== 0 || here().distanceTo( want( [ r0.len, 0 ] ) ) > 1e-9 ) bad( 'one share taken back: ' + J( st ) );
        v.railMove( [ 0.002, 0.002 ], 1 ); land();
        v.railHome( 0 ); land();
        if ( v.railState.i !== - 1 || v.apart.offsets.has( id ) || ! ident( id ) ) bad( 'back: not home' );
        // from one rail alone the other rail's own call is still refused (the part goes home first)
        v.railTo( 0, 0.004 ); land();
        if ( v.railTo( 1, 0.004 ) !== false ) bad( 'out on one rail: the other was not refused' );
        v.railHome( 0 ); land();
      }
      o.parts = two.length; o.ids = two;
      check( 'rails: a part with two rails slides in the plane of both (railMove): a little along both is exactly the sum of the two shares; each share is clamped to its own rail; where the corner would be in another part the other rail\'s share gives way and the held one stays; one share alone can be taken back; "back" is home exactly',
        two.length >= 3 && ! o.wrong.length, J( o ) );
      clean();
    }

    // ---- the default: a selection spreads at once, and the spread goes on from part to part ----
    {
      clean();
      v.spreadOnSelect = true;
      const W = v._world(), z = [ 0, 0, 0 ];
      for ( let i = 0; i < 300 && ! v._plansDone; i ++ ) await wait( 100 );
      const at = ( k ) => ( v.apart.offsets.get( k ) ? v.apart.offsets.get( k ).toArray() : z );
      // an independent count: every pair of parts as they stand (left out: a tooth and its own bone, and two teeth: the data vouches
      // for the sockets and for the ways the teeth leave along)
      const member = ( k ) => { const g = W.groupOf.get( k ); return !! g && g.base !== k; };
      const vouch = ( a, b ) => ( W.groupOf.get( a ) || 1 ) === ( W.groupOf.get( b ) || 2 ) || member( a ) && member( b );
      const hitsNow = () => { const ids = [ ...v.parts.keys() ], bad = []; for ( let i = 0; i < ids.length; i ++ ) for ( let j = i + 1; j < ids.length; j ++ ) if ( ! vouch( ids[ i ], ids[ j ] ) && W.hits( ids[ i ], at( ids[ i ] ), ids[ j ], at( ids[ j ] ) ) ) bad.push( ids[ i ] + '|' + ids[ j ] ); return bad; };
      const rest = async () => { for ( let i = 0; i < 200 && ( v.moving || v.apartPending ); i ++ ) await wait( 25 ); };
      const btn = () => { const b = document.getElementById( 'btn-apart' ); return b ? b.getAttribute( 'aria-pressed' ) : null; };
      const o = {};
      // 1. one selection: spread at once, animated, the plan was ready (no work at the tap)
      take();
      const t0 = performance.now();
      v.select( 'vomer' );
      o.selectMs = + ( performance.now() - t0 ).toFixed( 1 );
      o.first = { on: v.apart.on, id: v.apart.id, moving: v.moving, events: take(), pressed: btn(), computeMs: + v._ap.computeMs.toFixed( 2 ) };
      await rest();
      o.first.rails = v.rails.length; o.first.moved = v.apart.offsets.size; o.first.hits = hitsNow().length;
      check( 'apart, default: selecting a part spreads around it at once (animated, one event, the card\'s button pressed), with its plan made ahead (under 5 ms at the tap), a rail and no collision',
        o.first.on && o.first.id === 'vomer' && o.first.moving && o.first.events.join() === 'on:vomer' && o.first.pressed === 'true' && o.first.computeMs < 5 && o.first.rails >= 1 && o.first.moved > 0 && o.first.hits === 0, J( o ) );
      // 2. part after part: nothing goes home, the offsets stay or grow, no collision, a rail each time
      const order = [ 'sphenoid_bone', 'maxilla_l', 'mandible', 'tooth_36', 'ethmoid_bone', 'vomer', 'palatine_bone_l', 'inferior_nasal_concha_l', 'frontal_bone', 'tooth_11', 'temporal_bone_r', 'zygomatic_bone_l', 'occipital_bone', 'tooth_47', 'hyoid_bone' ].filter( ( k ) => v.parts.has( k ) );
      const seq = [];
      let slidKept = true, wentHome = 0, worst = 0, far = 0;
      for ( const id of order ) {
        // the part selected now slides out on its first rail, and must stay there afterwards
        const prevId = v.apart.id;
        if ( v.rails.length ) { v.railTo( 0, v.rails[ 0 ].len / 2 ); }
        const before = offsetsCopy(), prevAt = prevId && before.get( prevId ) ? before.get( prevId ).clone() : null;
        const t = performance.now();
        v.select( id );
        const ms = performance.now() - t;
        worst = Math.max( worst, ms );
        await rest();
        const now = v.apart.offsets;
        let home = 0;
        for ( const k of before.keys() ) if ( ! now.has( k ) ) home ++;
        wentHome += home;
        if ( prevAt && ! ( now.get( prevId ) && now.get( prevId ).distanceTo( prevAt ) < 1e-9 ) && ! ( v._ap.plan.left || [] ).length ) {
          // (it may be moved on only when it came to collide; then it is not nearer to its home)
          if ( ! now.get( prevId ) ) slidKept = false;
        }
        for ( const x of now.values() ) far = Math.max( far, x.length() );
        seq.push( { id, on: v.apart.on, at: v.apart.id, rails: v.rails.length, left: ( v._ap.plan.left || [] ).length, fell: !! v._ap.plan.fell, hits: hitsNow().length, home, ms: + ms.toFixed( 1 ), pressed: btn() } );
      }
      o.seq = seq; o.wentHome = wentHome; o.farMm = + ( far * 1000 ).toFixed( 1 ); o.worstMs = + worst.toFixed( 1 );
      check( 'apart, default: selecting part after part keeps the spread on and every moved part off its home (also the one slid out on its rail); each selection has a rail, leaves no collision (the plan\'s own count and an independent count of all pairs), is worked out in under 50 ms, and nothing wanders further than 150 mm',
        seq.length >= 10 && seq.every( ( r ) => r.on && r.at === r.id && r.rails >= 1 && r.rails <= 2 && r.left === 0 && r.hits === 0 && r.pressed === 'true' ) && wentHome === 0 && slidKept && worst < 50 && far < 0.15, J( o ) );
      // 3. the rail back home: a part that stands off its home has one, and its end is the home exactly
      {
        let found = null;
        for ( const id of order ) {
          v.select( id ); await rest();
          const i = v.rails.findIndex( ( r ) => r.home );
          // (a part that was slid out before is back on its rail: first to the place it slid from)
          if ( i >= 0 ) { v.railHome( 0 ); land(); found = { id, i, len: v.rails[ i ].len, off: v.apart.offsets.get( id ) ? v.apart.offsets.get( id ).length() : 0 }; break; }
        }
        o.back = found;
        let ok = false;
        if ( found ) {
          v.railTo( found.i, found.len ); land();
          found.atHome = ! v.apart.offsets.has( found.id ) && ident( found.id );
          found.state = v.railState;
          v.railHome( 0 ); land();
          found.again = v.apart.offsets.get( found.id ) ? Math.abs( v.apart.offsets.get( found.id ).length() - found.off ) < 1e-9 : false;
          ok = found.atHome && found.again && Math.abs( found.len - found.off ) < 1e-9;
        }
        check( 'apart, default: a part that stands off its home has a rail straight back to it, as long as the way (clear to the end); at its end the part is exactly at home, and "back" returns it to where it stood', ok, J( found ) );
      }
      // 4. no part selected: everything stays; the same part again adds nothing; "Put back" alone sends all home
      {
        const before = offsetsCopy(), last = v.selected;
        take();
        v.select( null );
        land();
        const kept = sameOffsets( before, v.apart.offsets ), on = v.apart.on, ev = take();
        v.select( last ); await rest();
        const again = [ ...before ].every( ( [ k, x ] ) => v.apart.offsets.has( k ) && v.apart.offsets.get( k ).distanceTo( x ) < 1e-9 );
        const pressed = btn();
        const off = v.setApart( false, 0 );
        land();
        let home = v.apart.offsets.size === 0 && ! v.apart.on;
        for ( const k of v.parts.keys() ) if ( ! ident( k ) ) home = false;
        o.none = { kept, on, ev, again, pressed, off, home, selected: v.selected, last, after: btn() };
        check( 'apart, default: with no part selected every part stays where it is (spread still on, no rails); selecting a part that was selected before moves nothing; only "Put back" sends every part home (exactly), and the part stays selected',
          kept && on && ev.join() === 'on:null' && again && pressed === 'true' && off && home && v.selected === last && btn() === 'false', J( o.none ) );
        // and the next selection spreads again
        const nx = order.find( ( k ) => k !== last );
        v.select( nx );
        const next = v.apart.on && v.apart.id === nx;
        await rest();
        check( 'apart, default: after "Put back" the next selection spreads again, from home (the plan as it is worked out at home)', next && v._ap.plan && ! v._ap.plan.from && hitsNow().length === 0, J( { next } ) );
      }
      // 5. back and forth between two parts, each slid to the end of its rail every time: no rail grows, no part goes further
      {
        v.setApart( false, 0 ); v.select( null );
        const A = 'vomer', B = 'sphenoid_bone', rounds = [];
        const end = async ( id ) => {
          v.select( id ); await rest();
          const i = v.rails.findIndex( ( r ) => ! r.home ), r = v.rails[ i ];
          const before = v.railState.s[ i ];
          v.railTo( i, 1 ); land(); // as far as it goes
          v.railStep( i ); land(); // and a tap further
          const st = v.railState, off = v.apart.offsets.get( id );
          return { len: r.len, was: before, s: st.s[ i ], off: off ? off.length() : 0, at: off ? off.toArray() : [ 0, 0, 0 ], hits: hitsNow().length };
        };
        for ( let n = 0; n < 5; n ++ ) rounds.push( { a: await end( A ), b: await end( B ) } );
        const same = ( x, y ) => Math.hypot( x.at[ 0 ] - y.at[ 0 ], x.at[ 1 ] - y.at[ 1 ], x.at[ 2 ] - y.at[ 2 ] );
        const grow = Math.max( ...rounds.slice( 2 ).map( ( r ) => Math.max( same( r.a, rounds[ 1 ].a ), same( r.b, rounds[ 1 ].b ) ) ) );
        const ok = rounds.every( ( r ) => [ r.a, r.b ].every( ( x ) => x.s <= x.len + 1e-12 && x.len <= 0.024 + 1e-9 && x.hits === 0 ) )
          && rounds.slice( 1 ).every( ( r ) => Math.abs( r.a.was - r.a.len ) < 1e-9 && Math.abs( r.b.was - r.b.len ) < 1e-9 ) && grow < 1e-9
          && rounds[ 4 ].a.len <= rounds[ 0 ].a.len + 1e-9 && rounds[ 4 ].b.len <= rounds[ 0 ].b.len + 1e-9;
        o.backForth = { grow, rounds: rounds.map( ( r ) => [ mm( r.a.len ), mm( r.a.was ), mm( r.a.s ), mm( r.a.off ), mm( r.b.len ), mm( r.b.was ), mm( r.b.s ), mm( r.b.off ) ] ) };
        check( 'apart, default: two parts selected in turn five times, each slid to the end of its rail and a tap further every time: a part selected again is still at the end of the same rail (its share kept, the rail no longer than before, 24 mm at most), from the second round on neither part moves any further (to the nanometre), no collision',
          ok, J( o.backForth ) );
        v.setApart( false, 0 ); v.select( null );
      }
      // 6. the arrow shows the ways the part can still go: out at the rail's start, both ways in between, back at its end
      {
        v.spreadOnSelect = false;
        const layer = $( 'rails' ), shownArrows = () => [ ...layer.querySelectorAll( '.rail-arrow' ) ].filter( ( b ) => ! b.hidden );
        const face = ( b ) => ( { way: b.dataset.way, d: b.querySelector( 'path' ).getAttribute( 'd' ) } );
        const res = {}, heads = ( d ) => ( d.match( /M/g ) || [] ).length - 1; // (the shaft, then one stroke per head)
        let ok = true;
        const pick = ( n ) => [ ...v.parts.keys() ].find( ( k ) => { v.setApart( false, 0 ); v.select( k ); return v.setApart( true, 0 ) && v.rails.length === n; } );
        for ( const n of [ 1, 2 ] ) {
          const id = pick( n );
          if ( ! id ) { ok = false; res[ n ] = 'no such part'; continue; }
          v.setApart( false, 0 ); v.select( id ); v.setApart( true, 0 ); land(); v.renderNow();
          const r0 = v.rails[ 0 ], home = shownArrows().map( face );
          v.railTo( 0, r0.len / 2 ); land(); v.renderNow();
          const mid = shownArrows().map( face );
          v.railTo( 0, r0.len ); land(); v.renderNow();
          const endF = shownArrows().map( face );
          v.railHome( 0 ); land(); v.renderNow();
          const again = shownArrows().map( face );
          res[ n ] = { id, home: home.map( ( f ) => f.way ), mid: mid.map( ( f ) => f.way ), end: endF.map( ( f ) => f.way ), again: again.map( ( f ) => f.way ) };
          ok = ok && home.length === n && home.every( ( f ) => f.way === 'out' && heads( f.d ) === 1 ) && mid.length === 1 && mid[ 0 ].way === 'both' && heads( mid[ 0 ].d ) === 2
            && endF.length === 1 && endF[ 0 ].way === 'back' && heads( endF[ 0 ].d ) === 1 && endF[ 0 ].d !== home[ 0 ].d && again.length === n && again.every( ( f ) => f.way === 'out' );
        }
        // and a part that stands off its home (the default, going on): the arrow of its rail back points out along it
        v.setApart( false, 0 ); v.select( null ); v.spreadOnSelect = true;
        // (each part slid a little by hand: a selection's own spread is undone when nothing was moved)
        const byHand = () => { if ( v.rails.length ) { v.railTo( 0, v.rails[ 0 ].len / 3 ); land(); } };
        v.select( 'vomer' ); await rest(); v.select( 'sphenoid_bone' ); await rest(); byHand(); v.select( 'maxilla_l' ); await rest(); byHand(); v.select( 'ethmoid_bone' ); await rest(); byHand();
        // (a part that those spreads left off its home with the way back clear: pieces go whole now,
        // so the vomer's own place is taken by the piece it went with; the back of the head is free)
        let backId = null;
        for ( const k of [ 'vomer', 'occipital_bone', 'temporal_bone_l', 'temporal_bone_r', 'zygomatic_bone_r' ] ) { v.select( k ); await rest(); if ( v.rails.some( ( r ) => r.home ) ) { backId = k; break; } }
        v.renderNow();
        const hi = v.rails.findIndex( ( r ) => r.home );
        res.back = { id: backId, rails: v.rails.length, home: hi, ways: shownArrows().map( ( b ) => b.dataset.way ) };
        if ( hi >= 0 ) {
          v.railTo( hi, v.rails[ hi ].len ); land(); v.renderNow();
          res.back.atHome = shownArrows().map( ( b ) => b.dataset.way ); res.back.ident = ident( backId );
          ok = ok && res.back.ways.length === v.rails.length && res.back.ways.every( ( w ) => w === 'out' ) && res.back.atHome.join() === 'back' && res.back.ident;
        } else ok = false;
        o.faces = res;
        check( 'arrows: the arrow shows the ways the part can still go along its rail: outwards at the start (one head), both ways in between (two heads), back at the rail\'s end (one head, the other way); for a part with one rail and a part with two; a part off its home has an arrow along its rail back, which reads "back" when the part is home',
          ok, J( res ) );
        v.setApart( false, 0 ); v.select( null );
      }
      // 7. a selection's own spread is temporary, her own moves are kept (owner, 2026-12-07)
      {
        const res = o.temporary = {};
        const planAt = ( id ) => W.planned( id ).to; // the plan laid out from home
        // (with what the page adds to the plan: the anchor's shift on every part, the pull on a part in its socket)
        const exactlyPlan = ( id ) => { const P = W.planned( id ), p = P.to, sh = P.shift || z, pl = P.pull > 0 && P.way ? P.way.dir.map( ( x ) => x * P.pull ) : z; let worst = 0, extra = [];
          for ( const k of v.parts.keys() ) { const q = p.get( k ) || z, e = k === id ? pl : z, want = [ q[ 0 ] + sh[ 0 ] + e[ 0 ], q[ 1 ] + sh[ 1 ] + e[ 1 ], q[ 2 ] + sh[ 2 ] + e[ 2 ] ], got = at( k ); worst = Math.max( worst, Math.hypot( want[ 0 ] - got[ 0 ], want[ 1 ] - got[ 1 ], want[ 2 ] - got[ 2 ] ) ); if ( ! p.has( k ) && ! P.shift && k !== id && v.apart.offsets.has( k ) ) extra.push( k ); }
          return { worstMm: mm( worst ), extra }; };
        // a. A then B with nothing moved, also through the card's X: every part not in B's spread is home, B's spread is its plan from home
        v.setApart( false, 0 ); v.select( null );
        v.select( 'vomer' ); await rest(); v.select( 'sphenoid_bone' ); await rest();
        res.ab = exactlyPlan( 'sphenoid_bone' );
        v.select( 'maxilla_l' ); await rest(); v.select( null ); await rest(); v.select( 'tooth_36' ); await rest();
        res.abX = exactlyPlan( 'tooth_36' );
        res.abOn = v.apart.on && v.apart.id === 'tooth_36' && v.rails.length > 0;
        check( 'apart, default: a part selected after another with nothing moved by hand (also after the card\'s X): the first part\'s spread is undone, every part that is not in the new part\'s spread is exactly home, the new spread is exactly its plan from home',
          res.ab.worstMm === 0 && ! res.ab.extra.length && res.abX.worstMm === 0 && ! res.abX.extra.length && res.abOn, J( { ab: res.ab, abX: res.abX, on: res.abOn } ) );
        // b. A, slide A, then B: A keeps its slide (B chosen so that its own spread does not move A)
        v.setApart( false, 0 ); v.select( null );
        const A = 'tooth_11', B = [ 'occipital_bone', 'temporal_bone_r', 'parietal_bone_r', 'hyoid_bone' ].find( ( k ) => v.parts.has( k ) && ! planAt( k ).has( 'tooth_11' ) );
        v.select( A ); await rest();
        v.railTo( 0, v.rails[ 0 ].len / 2 ); land();
        const slidAt = v.apart.offsets.get( A ).clone(), others = offsetsCopy();
        v.select( B ); await rest();
        const nowA = v.apart.offsets.get( A );
        res.slide = { B, keptMm: nowA ? mm( nowA.distanceTo( slidAt ) ) : 'home', othersKept: [ ...others ].filter( ( [ k ] ) => k !== A && ! planAt( B ).has( k ) ).every( ( [ k, x ] ) => v.apart.offsets.has( k ) ) };
        // and B untouched, then C: B's spread is undone, A's slide (and the spread it was slid in) stay
        v.select( 'zygomatic_bone_r' ); await rest();
        const nowA2 = v.apart.offsets.get( A );
        res.slide.afterC = nowA2 ? mm( nowA2.distanceTo( slidAt ) ) : 'home';
        check( 'apart, default: a part slid on its rail by hand keeps its place when other parts are selected later (the spread it was slid in stays too); only "Put back" sends it home',
          !! B && res.slide.keptMm === 0 && res.slide.othersKept && ( res.slide.afterC === 0 || planAt( 'zygomatic_bone_r' ).has( A ) ), J( res.slide ) );
        // c. ten alternating selections with nothing moved: no drift
        v.setApart( false, 0 ); v.select( null );
        const seen = [], key = () => J( [ ...v.apart.offsets ].map( ( [ k, x ] ) => [ k, x.toArray() ] ).sort() );
        let drift = 0;
        for ( let n = 0; n < 10; n ++ ) { v.select( n % 2 ? 'sphenoid_bone' : 'maxilla_l' ); await rest(); const s = key(); if ( n < 2 ) seen.push( s ); else if ( s !== seen[ n % 2 ] ) drift ++; }
        res.alternate = { drift, last: exactlyPlan( 'sphenoid_bone' ) };
        check( 'apart, default: ten selections back and forth with nothing moved: the parts stand exactly as after the first two (no drift), and each time exactly as the plan from home', drift === 0 && res.alternate.last.worstMm === 0, J( res.alternate ) );
        // d. the round "back in place" button: as if the part had never been moved
        v.setApart( false, 0 ); v.select( null );
        const P = 'vomer';
        v.select( P ); await rest();
        const before = offsetsCopy();
        v.railTo( 0, v.rails[ 0 ].len ); land();
        // while it is out: another part selected and slid out and back by hand (its spread stays: her move), then the part again
        v.select( 'maxilla_l' ); await rest();
        v.railTo( 0, v.rails[ 0 ].len / 2 ); land(); v.railTo( 0, 0 ); land();
        const moved = [ ...v.apart.offsets ].filter( ( [ k, x ] ) => k !== P && ! ( before.get( k ) && before.get( k ).equals( x ) ) ).length;
        v.select( P ); await rest(); v.renderNow();
        const btn = $( 'rails' ).querySelector( '.rail-home' ), shown = !! btn && ! btn.hidden;
        if ( shown ) btn.click(); else v.railHome( 0 );
        await rest();
        let worst = 0; const off = [];
        for ( const k of v.parts.keys() ) { const a0 = before.get( k ) || new THREE.Vector3(), b0 = v.apart.offsets.get( k ) || new THREE.Vector3(); const d = a0.distanceTo( b0 ); if ( d > 1e-12 ) off.push( k ); worst = Math.max( worst, d ); }
        res.back = { shown, moved, worstMm: mm( worst ), off: off.slice( 0, 8 ), rail: v.railState.i };
        // and a part slid by hand while the first was out stays where she put it
        v.setApart( false, 0 ); v.select( null );
        v.select( P ); await rest(); const before2 = offsetsCopy(); v.railTo( 0, v.rails[ 0 ].len ); land();
        v.select( 'tooth_11' ); await rest(); v.railTo( 0, v.rails[ 0 ].len / 2 ); land();
        const t11 = v.apart.offsets.get( 'tooth_11' ).clone();
        v.select( P ); await rest(); v.railHome( 0 ); land();
        res.back.handKept = v.apart.offsets.get( 'tooth_11' ) ? mm( v.apart.offsets.get( 'tooth_11' ).distanceTo( t11 ) ) : 'home';
        res.back.partHome = ( v.apart.offsets.get( P ) || new THREE.Vector3() ).distanceTo( before2.get( P ) || new THREE.Vector3() ) < 1e-12;
        check( 'apart, default: the round "back in place" button acts as if the part had never been moved: it and every part that moved while it was out (here: the spread of another part selected meanwhile) stand exactly where they stood before its slide; a part slid by hand meanwhile stays where she put it',
          shown && moved > 0 && res.back.worstMm === 0 && res.back.rail === - 1 && res.back.handKept === 0 && res.back.partHome, J( res.back ) );
        // e. the owner's steps (2026-12-07): select A, slide A out, select B, select A again, press
        // A's round button, select C: A counts as never moved, so the untouched spreads are undone
        // and every part is exactly home except the own spread of C (its plan from home)
        {
          const A = 'vomer', B = 'maxilla_l';
          const C = [ 'zygomatic_bone_r', 'occipital_bone', 'parietal_bone_r', 'hyoid_bone' ].find( ( k ) => v.parts.has( k ) && ! planAt( k ).has( B ) && ! planAt( k ).has( A ) );
          const pressHome = async () => { v.renderNow(); const h = $( 'rails' ).querySelector( '.rail-home' ); const ok = !! h && ! h.hidden; if ( ok ) h.click(); else v.railHome( 0 ); await rest(); land(); return ok; };
          v.setApart( false, 0 ); v.select( null );
          v.select( A ); await rest(); v.railTo( 0, v.rails[ 0 ].len ); land();
          v.select( B ); await rest();
          v.select( A ); await rest();
          const shown1 = await pressHome();
          v.select( C ); await rest();
          res.never = { C, shown: shown1, ...exactlyPlan( C ), aOff: v.apart.offsets.get( A ) ? mm( v.apart.offsets.get( A ).length() ) : 0, on: v.apart.on && v.apart.id === C };
          // the same with B slid by hand while A was out: B keeps its place
          v.setApart( false, 0 ); v.select( null );
          v.select( A ); await rest(); v.railTo( 0, v.rails[ 0 ].len ); land();
          v.select( B ); await rest(); v.railTo( 0, v.rails[ 0 ].len / 2 ); land();
          const bAt = v.apart.offsets.get( B ).clone();
          v.select( A ); await rest();
          const shown2 = await pressHome();
          v.select( C ); await rest();
          const bNow = v.apart.offsets.get( B );
          res.never.handB = { shown: shown2, keptMm: bNow ? mm( bNow.distanceTo( bAt ) ) : 'home', aSlid: !! v._ap.slid.get( A ) };
          check( 'apart, default: select A, slide A out, select B, select A again, its round "back in place" button, then C: A counts as never moved, every part is exactly home except the own spread of C (exactly its plan from home); with B slid by hand meanwhile, B keeps its place',
            !! C && shown1 && res.never.worstMm === 0 && ! res.never.extra.length && res.never.on && shown2 && res.never.handB.keptMm === 0 && ! res.never.handB.aSlid, J( res.never ) );
          v.setApart( false, 0 ); v.select( null );
        }
        v.setApart( false, 0 ); v.select( null );
      }
      // 8. the floating "Put back": shown while parts are off home and the card shows no "Put back" of its own
      {
        const res = o.putBack = {}, b = $( 'btn-putback' ), seen = ( el ) => !! el && ! el.hidden && el.getClientRects().length > 0;
        const boxOf = ( el ) => el.getBoundingClientRect();
        const apart = ( r, s ) => r.right <= s.left || r.left >= s.right || r.bottom <= s.top || r.top >= s.bottom;
        v.setApart( false, 0 ); v.select( null ); await rest();
        res.none = seen( b );
        v.select( 'zygomatic_bone_l' ); await rest(); land();
        res.cardOpen = seen( b );
        v.select( null ); await rest(); land(); await nextFrame();
        res.closed = seen( b );
        const r = boxOf( b );
        res.size = [ Math.round( r.width ), Math.round( r.height ) ];
        res.inView = r.left >= 0 && r.top >= 0 && r.right <= innerWidth && r.bottom <= innerHeight;
        // (the stage's strips: #topbar itself is a see-through row, what counts is what stands in it)
        res.clear = [ ...[ 'rail', 'parts-drawer', 'card', 'hint', 'notice', 'views' ].map( $ ), ...$( 'topbar' ).children ].filter( ( el ) => seen( el ) && el.offsetHeight > 0 ).every( ( el ) => apart( r, boxOf( el ) ) );
        res.name = b.getAttribute( 'aria-label' ); res.word = b.textContent.trim(); res.focusable = b.tabIndex >= 0 && ! b.disabled;
        res.nameOk = res.name === t( 'together_all' ) && res.word === t( 'together' ) && res.name.startsWith( res.word );
        // with a part selected again (the card shows "Put back"): gone; the card closed: back
        v.select( 'nasal_bone_l' ); await rest(); land();
        res.withCard = seen( b );
        const arrows = [ ...$( 'rails' ).querySelectorAll( 'button' ) ].filter( seen );
        v.select( null ); await rest(); land();
        b.focus(); res.focused = document.activeElement === b;
        b.click(); land(); await nextFrame();
        res.after = { on: v.apart.on, moved: v.apart.offsets.size, shown: seen( b ), focus: document.activeElement && document.activeElement.id };
        res.home = [ ...v.parts.keys() ].every( ident );
        o.putBack = res;
        check( 'put back (floating): shown only while parts are off their home and the card shows no "Put back" (none at rest, none with the card open; there once the card is closed), 44 px or more high, inside the window and clear of the panels, named "' + t( 'together_all' ) + '" with the word "' + t( 'together' ) + '", reachable by keyboard; a press sends every part home exactly, it goes and the focus moves to the model',
          ! res.none && ! res.cardOpen && res.closed && res.size[ 1 ] >= 44 && res.inView && res.clear && res.nameOk && res.focusable && ! res.withCard && res.focused
          && ! res.after.on && res.after.moved === 0 && ! res.after.shown && res.after.focus === 'view' && res.home && arrows.length > 0, J( res ) );
      }
      // 9. the camera keeps the selected part and its arrows in view: at the end of the spread and of a slide, never while a finger is down
      {
        const res = o.keepView = [];
        v.keepView = true;
        const closeIn = async ( dt, r ) => {
          v.setApart( false, 0 ); v.select( null ); v.reset( 0 ); land();
          const s = v._toFrame( v.camera.position.clone().sub( v.controls.target ) );
          v.flyTo( { theta: s.theta + dt, phi: s.phi, radius: r, target: v.controls.target.clone() }, 0 ); land();
        };
        const restK = async () => { await wait( 60 ); for ( let i = 0; i < 300 && ( v.moving || v.apartPending || v._kivWant ); i ++ ) await wait( 25 ); };
        for ( const [ id, dt, r ] of [ [ 'mandible', 0.5, 0.2 ], [ 'vomer', 0.5, 0.16 ], [ 'zygomatic_bone_l', 0.5, 0.2 ] ] ) {
          if ( ! v.parts.has( id ) ) continue;
          await closeIn( dt, r );
          const dir0 = v._direction(), k0 = v.kivCount || 0;
          v.select( id );
          const atOnce = ( v.kivCount || 0 ) - k0; // nothing during the animation
          await restK();
          const k1 = v.kivCount || 0, dir1 = v._direction();
          const row = { id, atOnce, eased: k1 - k0, left: v.keepInViewMove(), turned: + Math.hypot( dir1.theta - dir0.theta, dir1.phi - dir0.phi ).toFixed( 6 ) };
          // a slide to the end of the rail while a finger is down: nothing until it lifts
          v._fingers.add( 9901 );
          const kd = v.kivCount || 0;
          v.railTo( 0, v.rails[ 0 ].len, 0 ); await wait( 500 );
          // (the zoom limit may still move the camera in as the part slides: that is not this rule)
          row.whileDown = ( v.kivCount || 0 ) === kd && ! v.tween && v._kivWant;
          const k2 = v.kivCount || 0;
          window.dispatchEvent( new PointerEvent( 'pointerup', { pointerId: 9901, pointerType: 'touch' } ) );
          await restK();
          row.lifted = { eased: ( v.kivCount || 0 ) - k2, left: v.keepInViewMove() };
          res.push( row );
        }
        v.keepView = false;
        check( 'keep in view: a spread or a slide that takes the selected part or its arrows out of the free area eases the camera (its target and distance only, the direction unchanged) once at the end, so that they are inside it afterwards; nothing during the animation, nothing while a finger is down, once when it lifts',
          res.length >= 2 && res.every( ( x ) => x.atOnce === 0 && x.eased >= 1 && x.left === null && x.turned < 1e-6 && x.whileDown && x.lifted.left === null ), J( res ) );
        v.setApart( false, 0 ); v.select( null ); v.reset( 0 ); land();
      }
      // 10. free turning: over the top and under the bottom without a stop (the controls' own turn, step by step)
      {
        const res = o.freeTurn = {}, c = v.controls, U = v.camera.up.clone();
        const turn = ( a, n ) => { let worst = 0; for ( let i = 0; i < n; i ++ ) { const q = v.camera.quaternion.clone(), d0 = v.camera.position.clone().sub( c.target ).normalize();
          c._rotateUp( a ); c.enableDamping = false; c.update(); c.enableDamping = true;
          worst = Math.max( worst, q.angleTo( v.camera.quaternion ), d0.angleTo( v.camera.position.clone().sub( c.target ).normalize() ) ); } return worst; };
        v.reset( 0 ); land();
        const f0 = v.flips || 0, d0 = v.camera.position.clone().sub( c.target ).normalize();
        res.over = { worstStep: + turn( 0.15, 24 ).toFixed( 4 ), flips: ( v.flips || 0 ) - f0, flipped: v.flipped, roll: + v.rollNow().toFixed( 4 ), dist: + v.camera.position.distanceTo( c.target ).toFixed( 6 ) };
        // 24 steps of 0.15 rad = 3.6 rad: past the top and on down the back
        res.over.turned = + d0.angleTo( v.camera.position.clone().sub( c.target ).normalize() ).toFixed( 3 );
        v.view( 'front', 0 ); land();
        res.front = { roll: v.rollNow(), flipped: v.flipped, up: + v.camera.up.dot( U ).toFixed( 9 ), view: v.viewName() };
        turn( - 0.15, 20 );
        res.under = { flips: ( v.flips || 0 ) - f0, flipped: v.flipped };
        // the keys and a finger while upside down: a point of the model on the near side of the axis it turns
        // about moves the same way on screen as upright, and the model stays upside down
        const nearPt = () => { const d = v.camera.position.clone().sub( c.target ); d.addScaledVector( U, - d.dot( U ) ).setLength( 0.05 ); return c.target.clone().add( d ); };
        const moveX = ( fn ) => { const p = nearPt(), x0 = v.toClient( p ).x; fn(); land(); v.camera.updateMatrixWorld(); return + ( v.toClient( p ).x - x0 ).toFixed( 1 ); };
        const finger = () => { c._rotateLeft( 0.1 ); c.enableDamping = false; c.update(); c.enableDamping = true; };
        res.keys = { dx: moveX( () => v.nudge( 0.26, 0 ) ), fdx: moveX( finger ) };
        res.keys.flipped = v.flipped; res.keys.roll = + Math.abs( v.rollNow() ).toFixed( 4 );
        v.reset( 0 ); land();
        const p1 = v.camera.position.clone();
        v.view( 'home', 0 ); land();
        res.reset = { roll: v.rollNow(), flipped: v.flipped, same: v.camera.position.distanceTo( p1 ) < 1e-9 };
        // upright, the same key turns the model the same way on screen
        res.keysUpright = { dx: moveX( () => v.nudge( 0.26, 0 ) ), fdx: moveX( finger ) };
        v.reset( 0 ); land();
        check( 'free turning: the turn goes on over the top (more than 180 degrees, no step larger than asked, the distance kept), then upside down; a view button and Reset bring the model back upright; under the bottom too; the arrow keys turn the model the same way on screen upside down as upright',
          res.over.turned > 2.5 && res.over.flips === 1 && res.over.flipped && res.over.worstStep < 0.2 && Math.abs( res.over.roll ) > 3 && res.front.roll === 0 && ! res.front.flipped && res.front.up > 0.999999 && res.front.view === 'front'
          && res.under.flips >= 2 && res.under.flipped && res.keys.flipped && Math.abs( res.keys.roll - Math.PI ) < 0.01 && res.reset.roll === 0 && ! res.reset.flipped && res.reset.same
          && Math.sign( res.keys.dx ) === Math.sign( res.keysUpright.dx ) && Math.abs( res.keysUpright.dx ) > 5 && Math.sign( res.keys.fdx ) === Math.sign( res.keysUpright.fdx ) && Math.abs( res.keysUpright.fdx ) > 5, J( res ) );
      }
      v.spreadOnSelect = false;
      clean();
    }

    // ---- aside: the selected part stays, every other part goes back on its own line until the view is clear ----
    if ( plainData !== regionData ) {
      v.setSpreadData( regionData );
      const W = v._world(), f = { moved: [], covered: [], least: [], twins: [], torn: [], left: [], pieces: 0, slow: 0 }, zero = [ 0, 0, 0 ];
      for ( const k of W.missing() ) W.solid( k );
      const eyes = [ [ 0, 0, 1 ], [ - 0.63, 0.21, 0.75 ], [ 1, 0, 0 ], [ 0, 0, - 1 ] ];
      for ( const e of eyes ) {
        W.look( e );
        for ( const id of allIds ) {
          if ( ! W.solid( id ) ) continue;
          const t0 = performance.now(), p = W.planned( id );
          f.slow = Math.max( f.slow, performance.now() - t0 );
          if ( p.to.has( id ) || p.pull > 0 ) f.moved.push( id );
          const c = W.covered( id, W.eye, p.to );
          if ( c > ( W.groups.some( ( g ) => g.base === id ) ? 0.27 : 0.15 ) ) f.covered.push( id + ' ' + e.join() + ' ' + r6( c ) );
          // the parts of a group have one offset; nothing is left in another part
          for ( const g of p.pieces || [] ) if ( g.some( ( k ) => ! p.to.has( k ) || p.to.get( k ).some( ( x, i ) => x !== p.to.get( g[ 0 ] )[ i ] ) ) ) f.torn.push( id + ':' + g[ 0 ] );
          f.pieces = Math.max( f.pieces, ( p.pieces || [] ).length );
          if ( p.left.length ) f.left.push( id + ' ' + p.left[ 0 ].join( '|' ) );
          // what touches the selected part has left it
          for ( const k of W.near( id ) ) if ( ! p.to.has( k ) ) f.least.push( id + '|' + k + ' ' + e.join() );
          const tw = W.twin.get( id );
          if ( tw ) {
            // (a part on the outside is cleared from the side it is seen from: its twin from the mirrored one)
            if ( W.outer( id ) ) W.look( W.mirror( e ) );
            const q = W.planned( tw );
            W.look( e );
            for ( const [ k, o ] of p.to ) { const m = W.mirror( q.to.get( W.twin.get( k ) || k ) || zero ); if ( Math.hypot( m[ 0 ] - o[ 0 ], m[ 1 ] - o[ 1 ], m[ 2 ] - o[ 2 ] ) > 1e-9 ) f.twins.push( id + ':' + k ); }
          }
        }
      }
      f.slow = r6( f.slow );
      o.aside = f;
      check( 'apart, aside: whichever part is selected, from the front, the side, behind and half way: it stays where it is, what touches it leaves it, the others cover no more than 15 % of it from there (a jaw with its row of teeth lifted out: 27 %), the parts of a group move by one offset, nothing is pushed into another part, and a left and a right part spread as exact mirror images',
        ! f.moved.length && ! f.covered.length && ! f.least.length && ! f.twins.length && ! f.torn.length && ! f.left.length, J( { ...f, covered: f.covered.slice( 0, 12 ), least: f.least.slice( 0, 12 ), twins: f.twins.slice( 0, 6 ) } ) );
      await asideWhole( app, { check, out: h.out, wait } );
      await railButtonsClear( app, { check, out: h.out, wait, ids: [ 'maxilla_l', 'frontal_bone', 'mandible', 'tooth_36' ] } );
      land();
      // turned until the others cover it: they go aside again for the new view; a small turn moves nothing
      v.spreadOnSelect = true; v.view( 'front', 0 ); land();
      const id = allIds.includes( 'inferior_nasal_concha_l' ) ? 'inferior_nasal_concha_l' : 'fibula_r';
      v.select( id );
      for ( let i = 0; i < 100 && ! ( v._ap.on && ! v._ap.anim ); i ++ ) { await wait( 50 ); land(); }
      const first = offsetsCopy();
      v._apartLook( true ); land();
      const stays = sameOffsets( first, v.apart.offsets );
      v.nudge( allIds.includes( 'fibula_r' ) ? Math.PI / 2 : - Math.PI / 2, 0 ); land();
      const cov = () => W.covered( id, v._eyeDir(), new Map( [ ...v.apart.offsets ].map( ( [ k, x ] ) => [ k, x.toArray() ] ) ) );
      const before = cov();
      v._apartLook( true ); land();
      const after = cov();
      check( 'apart, aside: at rest nothing moves again while the selected part is in view; turned until others cover it, they go aside for the new view',
        stays && after <= 0.15 && ( before <= 0.15 || after < before ), J( { id, stays, before, after } ) );
      v.spreadOnSelect = false;
      v.setSpreadData( plainData );
      clean();
    }
  } finally {
    if ( plainData !== regionData ) v.setSpreadData( regionData );
    listening = false;
    v.spreadOnSelect = onSelectAtStart;
    v.keepView = keepViewAtStart;
    v.setApart( false, 0 );
    v.select( null );
    v.showAll();
    if ( v.level !== levelAtStart ) await app.setLevel( levelAtStart );
    if ( app.detail && autoAtStart !== null && app.detail.auto !== autoAtStart ) app.detail.setAuto( autoAtStart );
    v.reset( 0 );
    land();
    await settle();
  }
}

// A group of the data moves as one piece, also on the way, and no part passes through the
// selected part on its straight way from home (see the comment inside). Used by the skull's
// cases above and by the leg's (js/cases_spread_leg.js). The spread data must be the page's own.
export async function asideWhole( app, { check, out, wait } ) {
  const v = app.viewer, W = v._world(), zero = [ 0, 0, 0 ], allIds = [ ...v.parts.keys() ];
  for ( const k of W.missing() ) W.solid( k );
  const land = () => { v._stepTween( Infinity ); v._stepOffset( Infinity ); v._stepApart( Infinity ); v.renderNow(); };
  const shift = ( id ) => new THREE.Vector3().setFromMatrixPosition( v.parts.get( id ).mesh.matrix );
  const keep = { on: v.spreadOnSelect, view: v.keepView };
  const o = out.apart = out.apart || {};
  // A group of the data moves as one piece, also on the way (the lower teeth with their jaw,
  // the upper teeth with their maxilla, when another part is selected), and on the straight
  // way from home no part passes through the selected part: a jaw does not slide through its
  // selected tooth, a selected jaw's teeth leave their sockets without cutting through it.
  // (Passing through: more cubes in each other than at home, by the tolerance of hits, or
  // more cubes inside than seeSweep beyond those at home. In the first 4 mm two bones that lie on each
  // other at home, the bases of the metatarsals, brush by a little more.) Examples: a cranial bone, a
  // maxilla, the frontal bone, the jaw, lower and upper teeth; in the leg a mid-foot bone.
  {
    const R = W.R || RULES, sw = R.seeSweep || 6, tol = ( n ) => n + R.tolAbs + Math.min( n * R.tolRel, R.tolCap ) + sw;
    const sweeps = ( a, va, b ) => {
      const P = W.solid( a ), Q = W.solid( b );
      if ( ! P || ! Q ) return false;
      let hm = W.home( a, b, P.stride );
      if ( into( P, Q, va[ 0 ], va[ 1 ], va[ 2 ], tol( hm[ 0 ] ), hm[ 1 ] + sw, P.stride ) ) return true;
      hm = W.home( b, a, Q.stride );
      return into( Q, P, - va[ 0 ], - va[ 1 ], - va[ 2 ], tol( hm[ 0 ] ), hm[ 1 ] + sw, Q.stride );
    };
    const sels = [ 'parietal_bone_l', 'maxilla_l', 'frontal_bone', 'mandible', 'tooth_41', 'tooth_36', 'tooth_46', 'tooth_21', 'tooth_26', 'intermediate_cuneiform_r', 'navicular_r', 'metatarsal_3_r', 'vertebra_t8', 'vertebra_l3', 'axis', 'sacrum', 'rib_6_r', 'rib_1_l', 'sternum_body', 'cartilage.costal_7_r' ].filter( ( k ) => allIds.includes( k ) && W.solid( k ) );
    const g = { sels, through: [], torn: [], tornOnWay: [], rowAngle: [], tried: 0 };
    for ( const e of [ [ - 0.63, 0.21, 0.75 ], [ 0, 0, 1 ] ] ) {
      W.look( e );
      for ( const id of sels ) {
        const p = W.planned( id ), vs = p.to.get( id ) || zero;
        for ( const [ k, x ] of p.to ) {
          if ( k === id ) continue;
          const d = x.map( ( y, i ) => y - vs[ i ] ), n = Math.ceil( Math.hypot( ...d ) / 0.002 );
          for ( let i = R.front > 0 ? 3 : 1; i < n; i ++ ) if ( sweeps( k, d.map( ( y ) => y * i / n ), id ) ) { g.through.push( id + '>' + k + '@' + ( i / n ).toFixed( 2 ) + ' ' + e.join() ); break; }
        }
        // a selected base: its members (the teeth) leave it within about 20 degrees of their
        // way out in the data (the mean of theirs; on the midline without its sideways share)
        for ( const G of W.groups ) if ( G.base === id ) {
          let m = zero;
          for ( const k of G.members ) { const u = W.out.get( k ); if ( u ) m = m.map( ( y, i ) => y + u[ i ] ); }
          if ( W.mid && W.onMid( id ) ) m[ W.mid.axis ] = 0;
          const ml = Math.hypot( ...m );
          for ( const k of G.members ) {
            const x = ( p.to.get( k ) || zero ).map( ( y, i ) => y - vs[ i ] ), xl = Math.hypot( ...x );
            const c = ml && xl ? x.reduce( ( n, y, i ) => n + y * m[ i ], 0 ) / ( ml * xl ) : 1;
            if ( xl && c < 0.94 ) { g.rowAngle.push( id + ':' + k + ' ' + Math.round( Math.acos( Math.min( 1, c ) ) * 180 / Math.PI ) + 'deg ' + e.join() ); break; }
          }
        }
        for ( const G of W.groups ) {
          if ( G.base === id ) continue;
          const b = p.to.get( G.base ) || zero;
          for ( const m of G.members ) if ( m !== id && ( p.to.get( m ) || zero ).some( ( y, i ) => Math.abs( y - b[ i ] ) > 1e-12 ) ) g.torn.push( id + ':' + G.base + '/' + m );
        }
        g.tried ++;
      }
    }
    // on the page, on the way: the teeth keep their offset to their base in every frame
    v.spreadOnSelect = true; v.keepView = false;
    for ( const id of sels.filter( ( k ) => ! W.groups.some( ( G ) => G.base === k ) ) ) {
      v.setApart( false, 0 ); v.select( null ); v.view( 'home', 0 ); land();
      v.select( id );
      for ( let i = 0; i < 100 && ! v._ap.anim && ! v._ap.on; i ++ ) await wait( 20 );
      const an = v._ap.anim;
      if ( ! an ) continue;
      for ( const k of [ 0.2, 0.5, 0.8, 1 ] ) {
        v._stepApart( an.t0 + an.ms * k );
        if ( k < 1 ) v._ap.anim = an;
        for ( const G of W.groups ) {
          if ( G.base === id ) continue;
          const b = shift( G.base );
          for ( const m of G.members ) if ( m !== id && shift( m ).distanceTo( b ) > 1e-9 ) { g.tornOnWay.push( id + ':' + G.base + '/' + m + '@' + k ); break; }
        }
      }
      v._ap.anim = null; land();
    }
    v.spreadOnSelect = false; v.setApart( false, 0 ); v.select( null ); land();
    o.asideWhole = g;
    check( 'apart, aside: a group of the region (the lower teeth with the jaw, the upper teeth with their maxilla) moves as one piece, in every frame on the way and at the end, when another part is selected (a skull bone, the jaw, a tooth; in the leg a mid-foot bone); on the straight way from home no part passes through the selected part (a jaw does not slide through its tooth: it draws back along the tooth\'s way out); a selected jaw or maxilla lets its teeth go within about 20 degrees of their way out in the data, not forward through it',
      g.tried > 0 && ! g.through.length && ! g.torn.length && ! g.tornOnWay.length && ! g.rowAngle.length, J( { ...g, through: g.through.slice( 0, 12 ) } ) );
  }
}

// Brief 58: the round buttons of "Spread apart" (the arrow and "back in place") never sit on the
// selected part: for a few parts of the region, selected (spread on select, the card's Landmarks
// tab open so the names show) and slid half way out, each shown button is clear of the part's box
// on screen (its eight corners where it stands; its drawn regions lie inside it) and of every
// landmark name shown, inside the view and 44 px or more each way. Used by the skull's cases,
// the leg's and the arm's (js/cases_spread_leg.js) and the spine's (js/cases_spread_spine.js).
export async function railButtonsClear( app, { check, out, wait, ids } ) {
  const v = app.viewer, allIds = [ ...v.parts.keys() ], $ = ( id ) => document.getElementById( id );
  const land = () => { v._stepTween( Infinity ); v._stepOffset( Infinity ); v._stepApart( Infinity ); v.renderNow(); };
  const keep = { on: v.spreadOnSelect };
  const picks = ( ids || [] ).filter( ( k ) => allIds.includes( k ) ).slice( 0, 4 );
  const rows = [], bad = [];
  const over = ( a, b ) => a.left < b.right - 1 && a.right > b.left + 1 && a.top < b.bottom - 1 && a.bottom > b.top + 1;
  const R = ( r ) => [ r.left, r.top, r.right, r.bottom ].map( Math.round );
  try {
    v.spreadOnSelect = true;
    for ( const id of picks ) {
      v.cancelApartSoon?.(); v.setApart( false, 0 ); v.select( null ); v.view( 'home', 0 ); land();
      v.select( id );
      for ( let i = 0; i < 150 && ! ( v.apart.on && v.apart.id === id && v.rails.length && ! v._ap.anim ); i ++ ) { await wait( 30 ); land(); }
      if ( ! v.rails.length ) { rows.push( { id, rails: 0 } ); continue; }
      const tab = $( 'card-tab-landmarks' );
      if ( tab && ! tab.hidden && tab.getClientRects().length ) tab.click();
      v.railTo( 0, v.rails[ 0 ].len / 2, 0 );
      land();
      for ( let i = 0; i < 40 && v.moving; i ++ ) await wait( 30 );
      await wait( 250 ); v.renderNow(); await wait( 30 );
      const C = v.canvas.getBoundingClientRect(), P = v.parts.get( id ), box = P.def.bbox;
      const off = new THREE.Vector3().setFromMatrixPosition( P.mesh.matrix );
      const pb = { left: Infinity, right: - Infinity, top: Infinity, bottom: - Infinity }, c = new THREE.Vector3();
      for ( let k = 0; k < 8; k ++ ) {
        c.set( k & 1 ? box.max[ 0 ] : box.min[ 0 ], k & 2 ? box.max[ 1 ] : box.min[ 1 ], k & 4 ? box.max[ 2 ] : box.min[ 2 ] ).add( off ).applyMatrix4( v.root.matrixWorld ).project( v.camera );
        const x = C.left + ( c.x + 1 ) / 2 * C.width, y = C.top + ( 1 - c.y ) / 2 * C.height;
        pb.left = Math.min( pb.left, x ); pb.right = Math.max( pb.right, x ); pb.top = Math.min( pb.top, y ); pb.bottom = Math.max( pb.bottom, y );
      }
      const names = [ ...document.querySelectorAll( '#landmark-labels .lm-label.on' ) ].map( ( e ) => e.getBoundingClientRect() ).filter( ( r ) => r.width > 0 );
      const buttons = [ ...document.querySelectorAll( '#rails .rail-arrow, #rails .rail-home' ) ].filter( ( b ) => ! b.hidden ).map( ( b ) => ( { kind: b.classList.contains( 'rail-home' ) ? 'home' : 'arrow', r: b.getBoundingClientRect() } ) );
      const row = { id, part: R( pb ), names: names.length, buttons: buttons.map( ( b ) => b.kind + ':' + R( b.r ).join( ',' ) ) };
      for ( const b of buttons ) {
        const r = b.r;
        if ( r.width < 44 || r.height < 44 ) bad.push( id + ' ' + b.kind + ' small' );
        if ( r.left < C.left - 1 || r.right > C.right + 1 || r.top < C.top - 1 || r.bottom > C.bottom + 1 ) bad.push( id + ' ' + b.kind + ' outside the view' );
        if ( over( r, pb ) ) bad.push( id + ' ' + b.kind + ' on the part ' + R( r ) + ' / ' + R( pb ) );
        for ( const n of names ) if ( over( r, n ) ) bad.push( id + ' ' + b.kind + ' on a name ' + R( n ) );
      }
      if ( buttons.length < 2 ) bad.push( id + ' buttons shown: ' + buttons.length );
      rows.push( row );
    }
  } finally {
    v.cancelApartSoon?.(); v.setApart( false, 0 ); v.select( null ); land();
    v.spreadOnSelect = keep.on;
  }
  ( out.apart = out.apart || {} ).buttonsClear = { rows, bad };
  check( 'apart, buttons (brief 58): for ' + picks.length + ' parts of the region, selected, spread and slid half way out, the round arrow and "back in place" are each clear of the selected part\'s box on screen (so of its drawn landmark regions) and of every landmark name shown, inside the view, 44 px or more',
    picks.length > 0 && rows.length === picks.length && ! bad.length, J( { bad: bad.slice( 0, 10 ), rows } ) );
}
