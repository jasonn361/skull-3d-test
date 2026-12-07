// "Spread apart" (the gentle exploded view): the self-test's cases for the viewer's part of it
// (viewer.canApart, viewer.setApart, viewer.apart, the event 'apart', the offsets on the part
// matrices, the fitting at the target offsets, the shading value uApart).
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
import { apartOffset, apartSettle, APART_BITE } from './viewer.js';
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
  // ---- measuring whether one part lies inside another (sampled points) ----
  // the bone that holds a tooth, by the first digit of the tooth's number
  const JAW = { 1: 'maxilla_r', 2: 'maxilla_l', 3: 'mandible', 4: 'mandible' };
  const teeth = allIds.filter( ( k ) => v.parts.get( k ).def.fdi );
  const jawOf = ( k ) => JAW[ Math.floor( ( v.parts.get( k ).def.fdi || 0 ) / 10 ) ] || null;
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
      v.setPartsHidden( [ 'hyoid_bone' ], true ); // a hidden part gets its offset too
      const r0 = rests.n;
      const ret = v.setApart( true );
      const a = v._ap.anim;
      const start = { ret, on: v.apart.on, id: v.apart.id, t: v.apart.t, moving: v.moving, ms: a && a.ms, offsets: v.apart.offsets.size, u: shared.uApart.value };
      // a quarter of the time: eased in (4 k^3 = 0.0625); half way (eased 0.5 at k 0.5): the offsets
      // and uApart follow
      v._stepApart( a.t0 + 70 );
      const quarter = r6( v.apart.t );
      v._stepApart( a.t0 + 140 );
      const half = { t: r6( v.apart.t ), u: r6( shared.uApart.value ), maxR: r6( shift( 'maxilla_r' ).length() / v.apart.offsets.get( 'maxilla_r' ).length() ) };
      await settle();
      const restsDuring = rests.n - r0;
      const end = { t: v.apart.t, u: shared.uApart.value, atTargets: atTargets(), cam: camSame( c0 ), geoSame: v.parts.get( 'maxilla_r' ).mesh.geometry === geo && geo.getAttribute( 'position' ).version === ver && geo.getAttribute( 'position' ).array[ 0 ] === arr0 };
      await wait( 250 );
      const restAfter = rests.n - r0;
      const ev = take();
      const hiddenToo = v.apart.offsets.has( 'hyoid_bone' ) && v.apart.offsets.get( 'hyoid_bone' ).length() >= 0.0015 && shift( 'hyoid_bone' ).equals( v.apart.offsets.get( 'hyoid_bone' ) );
      v.setPartsHidden( [ 'hyoid_bone' ], false );
      const f = o.on = { start, quarter, half, end, restsDuring, restAfter, events: ev, hiddenToo };
      check( 'apart: setApart( true ) animates 280 ms (moving, uApart and the offsets follow it, eased: half at 140 ms), ends exactly at the targets with uApart 1; one event',
        ret === true && start.on && start.id === 'mandible' && start.t === 0 && start.moving && start.ms === 280 && start.offsets === 50 && start.u === 0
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
      v.setApart( true );
      const a = v._ap.anim;
      v._stepApart( a.t0 + 100 );
      const before = shift( 'frontal_bone' ), uB = shared.uApart.value;
      v.setApart( false );
      const b = v._ap.anim;
      v._stepApart( b.t0 ); // the first step of the new animation
      const first = shift( 'frontal_bone' ), uF = shared.uApart.value;
      v._stepApart( b.t0 + 140 );
      const half = shift( 'frontal_bone' ).length() / before.length();
      land();
      const f = o.reverse = { jumpMm: mm( first.distanceTo( before ) ), uB: r6( uB ), uF: r6( uF ), half: r6( half ), ident: allIdent(), events: take() };
      check( 'apart: put back in mid-animation starts from the offsets on screen (no jump), the shading value too',
        first.distanceTo( before ) < 1e-12 && uB === uF && uB > 0 && uB < 1 && Math.abs( half - 0.5 ) < 1e-6 && f.ident && J( f.events ) === J( [ 'on:mandible', 'off' ] ), J( f ) );
    }

    // ---- the direction rules: which parts take which path on this skull, and each rule ----
    {
      const f = o.paths = {};
      const counts = {}, wrong = [], later = [];
      let shortest = Infinity;
      for ( const id of allIds ) {
        const to = v._apartTargets( id );
        for ( const [ k, p ] of v._ap.paths ) {
          counts[ p ] = ( counts[ p ] || 0 ) + 1;
          // a tooth and its own jaw bone part along the bite; every other tooth goes with its jaw
          // bone; the rest take the plain rule (the nearest surface point; a pair or two whose
          // centre lies within 1 mm of the other's surface take the next one)
          const want = jawOf( k ) ? ( jawOf( k ) === id ? 'bite' : 'jaw' ) : jawOf( id ) === k ? 'bite' : 'plain';
          const is = p === 'bite' || p === 'jaw' ? p : 'plain';
          if ( is !== want ) wrong.push( id + '>' + k + ':' + p );
          if ( is === 'plain' && p !== 'surface' ) later.push( id + '>' + k + ':' + p );
          shortest = Math.min( shortest, to.get( k ).length() );
        }
      }
      f.counts = counts;
      f.wrong = wrong.slice( 0, 12 );
      f.notSurface = later;
      f.shortestMm = mm( shortest );
      // surface: mandible > frontal_bone, from the nearest point of the mandible towards the frontal's
      // centre; both are on the midline, so without its sideways share (x)
      v.select( 'mandible' );
      v.setApart( true, 0 );
      const g = v.parts.get( 'mandible' ).mesh.geometry, cen = ( id ) => new THREE.Vector3().fromArray( v.parts.get( id ).def.center );
      const near = g.boundsTree.closestPointToPoint( cen( 'frontal_bone' ), {} ).point;
      const wantS = cen( 'frontal_bone' ).sub( near ).setX( 0 ).normalize();
      const gotS = v.apart.offsets.get( 'frontal_bone' ).clone().normalize();
      f.surface = { path: v._ap.paths.get( 'frontal_bone' ), angle: r6( gotS.angleTo( wantS ) ), held: v._ap.held.has( 'frontal_bone' ) };
      v.setApart( false, 0 );
      check( 'apart: direction from the nearest surface point (mandible > frontal_bone, no sideways share); a tooth and its own jaw bone take the bite, every other tooth goes with its jaw bone, all other pairs take the plain rule; every part moves 1.5 mm or more',
        f.surface.path === 'surface' && f.surface.angle < 1e-5 && ! f.surface.held && ! wrong.length && counts.surface > 1000 && counts.bite === 2 * teeth.length && shortest > 0.0015 - 1e-9, J( f ) );
      // centre, model and up: taken by hardly any pair of parts on this skull (f.notSurface): the
      // rule itself, with made-up points
      const P = ( x, y, z ) => new THREE.Vector3( x, y, z );
      const c1 = apartOffset( P( 0, 1.6, 0.05 ), P( 0, 1.6005, 0.05 ), P( 0, 1.6, 0 ), P( 0, 1.7, 0 ), 0.012 );
      const m1 = apartOffset( P( 0.0103, 1.6, 0 ), P( 0.0105, 1.6, 0 ), P( 0.0101, 1.6, 0 ), P( 0, 1.6, 0 ), 0.012 );
      const u1 = apartOffset( P( 0, 1.6, 0 ), P( 0, 1.6005, 0 ), P( 0, 1.6003, 0 ), P( 0.0002, 1.6, 0 ), 0.012 );
      const s1 = apartOffset( P( 0.05, 1.6, 0 ), P( 0.03, 1.6, 0 ), P( 0, 1.6, 0 ), P( 0, 1.6, 0 ), 0.012 );
      const arr = ( x ) => x.v.toArray().map( r6 );
      f.centre = { path: c1.path, v: arr( c1 ) };
      f.model = { path: m1.path, v: arr( m1 ), dist: r6( m1.dist ) };
      f.up = { path: u1.path, v: arr( u1 ) };
      f.surfaceMade = { path: s1.path, v: arr( s1 ) };
      // centre: the surface is 0.5 mm away, the centre 50 mm along z -> 0.12 x 50 mm = 6 mm;
      // model: 0.0103 - 0 = 10.3 mm along x -> 0.12 x 10.3 mm = 1.236 mm, raised to 1.5 mm;
      // up: every distance under 1 mm -> the model's up, 1.5 mm; surface: 20 mm -> 2.4 mm along x
      check( 'apart: from the selected part\'s centre when the surface is under 1 mm away, from the model\'s centre when both are, then the model\'s up (made-up points; no pair takes these paths here)',
        c1.path === 'centre' && J( f.centre.v ) === J( [ 0, 0, 0.006 ] ) && m1.path === 'model' && J( f.model.v ) === J( [ 0.0015, 0, 0 ] ) && Math.abs( m1.dist - 0.0103 ) < 1e-9
        && u1.path === 'up' && J( f.up.v ) === J( [ 0, 0.0015, 0 ] ) && s1.path === 'surface' && J( f.surfaceMade.v ) === J( [ 0.0024, 0, 0 ] ), J( f ) );
      // the midline rule, with made-up points. A part at x = +10 mm, pushed from a point at
      // x = +30 mm, z = +10 mm: the direction is ( -20, 0, -10 ) mm, its length 22.3607 mm, the
      // distance 0.12 x 22.3607 = 2.68328 mm.
      //   may not move inwards (0): x = 0, the whole 2.68328 mm goes to z;
      //   may move 1 mm inwards: x = -1 mm, z = -sqrt( 2.68328^2 - 1 ) = -2.48998 mm;
      //   no limit: ( -2.4, 0, -1.2 ) mm, as the plain rule gives;
      //   pushed straight inwards (from x = +30 mm, z = 0): 2.4 mm, all of it to the model's up;
      //   a part on the midline (x = 0) keeps a sideways direction;
      //   along the bite: 1.5 mm along the direction given, whatever the rest says.
      const pc = P( 0.01, 1.6, 0 ), far = P( 0.03, 1.6, 0.01 ), sc0 = P( 0.05, 1.6, 0 ), mc0 = P( 0, 1.6, 0 );
      const k0 = apartOffset( pc, far, sc0, mc0, 0.012 ), k1 = apartOffset( pc, far, sc0, mc0, 0.012, null, 0.001 ), k2 = apartOffset( pc, far, sc0, mc0, 0.012, null, Infinity );
      const k3 = apartOffset( pc, P( 0.03, 1.6, 0 ), sc0, mc0, 0.012 ), k4 = apartOffset( P( 0, 1.6, 0 ), P( 0.02, 1.6, 0 ), sc0, mc0, 0.012 );
      const k5 = apartOffset( pc, far, sc0, mc0, 0.012, P( 0, 0.6, 0.8 ) );
      const near6 = ( x, w ) => x.v.toArray().every( ( n, i ) => Math.abs( n - w[ i ] ) < 5e-9 );
      const g2 = o.midline = { none: arr( k0 ), one: arr( k1 ), free: arr( k2 ), straight: arr( k3 ), onMidline: arr( k4 ), bite: arr( k5 ), flags: [ k0.mid, k1.mid, k2.mid, k3.mid, k4.mid, k5.mid ], bitePath: k5.path };
      check( 'apart: the midline rule (made-up points): a part off the midline moves no further towards it than it may; the offset keeps its length, the rest goes to its other directions (to the model\'s up when it has none); a part on the midline and a pair on the bite are left alone',
        near6( k0, [ 0, 0, - 0.00268328 ] ) && near6( k1, [ - 0.001, 0, - 0.00248998 ] ) && near6( k2, [ - 0.0024, 0, - 0.0012 ] ) && near6( k3, [ 0, 0.0024, 0 ] ) && near6( k4, [ - 0.0024, 0, 0 ] )
        && near6( k5, [ 0, 0.0009, 0.0012 ] ) && k5.path === 'bite' && J( g2.flags ) === J( [ true, true, false, true, false, false ] ), J( g2 ) );
      // two parts on the midline, with made-up points. The selected part's centre at x = 0; a part
      // at x = 0 pushed from a point at x = +30 mm, z = +40 mm: the direction is ( -30, 0, -40 ) mm,
      // 50 mm long, the distance 0.12 x 50 = 6 mm, all of it along z; pushed straight sideways
      // (from x = +20 mm): 2.4 mm, all of it to the model's up; a centre 0.9 mm from the midline
      // still counts as on it; the same part around a part off the midline keeps ( -3.6, 0, -4.8 ) mm.
      const scM = P( 0, 1.6, 0.05 ), n1 = apartOffset( P( 0, 1.6, 0 ), P( 0.03, 1.6, 0.04 ), scM, mc0, 0.012 ), n2 = apartOffset( P( 0, 1.6, 0 ), P( 0.02, 1.6, 0 ), scM, mc0, 0.012 );
      const n3 = apartOffset( P( 0.0009, 1.6, 0 ), P( 0.0309, 1.6, 0.04 ), P( - 0.0009, 1.6, 0.05 ), mc0, 0.012 ), n4 = apartOffset( P( 0, 1.6, 0 ), P( 0.03, 1.6, 0.04 ), sc0, mc0, 0.012 );
      const g3 = o.midlineBoth = { slant: arr( n1 ), sideways: arr( n2 ), nearMidline: arr( n3 ), aroundOffMidline: arr( n4 ), flags: [ n1.mid, n2.mid, n3.mid, n4.mid ] };
      check( 'apart: two parts on the midline (made-up points): around a part on the midline a part on the midline has no sideways share and keeps its length (to the model\'s up when it has no other direction); around a part off the midline it keeps its sideways share',
        near6( n1, [ 0, 0, - 0.006 ] ) && near6( n2, [ 0, 0.0024, 0 ] ) && near6( n3, [ 0, 0, - 0.006 ] ) && near6( n4, [ - 0.0036, 0, - 0.0048 ] ) && n1.v.x === 0 && n2.v.x === 0
        && J( g3.flags ) === J( [ true, true, true, false ] ), J( g3 ) );

      // the neighbour rule, with made-up points (apartSettle). A lies 10 mm from the selected part, B 20 mm.
      const part = ( c, vv, dist, more ) => ( { c: P( ...c ), v: P( ...vv ), dist, fixed: false, twin: null, ...more } );
      const run = ( parts, pairs, midSel ) => { const m = new Map( Object.entries( parts ) ), ch = apartSettle( m, pairs, !! midSel ); return { ch: [ ...ch ].sort().join( ' ' ), v: ( k ) => m.get( k ).v.toArray().map( r6 ) }; };
      const AB = [ [ 'A', 'B' ] ];
      //  in a row along z, A moves 3 mm towards B and B 2 mm away: A is held back to 2 mm
      const q1 = run( { A: part( [ 0.02, 0, 0 ], [ 0, 0, 0.003 ], 0.01 ), B: part( [ 0.02, 0, 0.01 ], [ 0, 0, 0.002 ], 0.02 ) }, AB );
      //  the pair given the other way round, and B moving faster than A: nothing changes
      const q2 = run( { A: part( [ 0.02, 0, 0 ], [ 0, 0, 0.002 ], 0.01 ), B: part( [ 0.02, 0, 0.01 ], [ 0, 0, 0.003 ], 0.02 ) }, [ [ 'B', 'A' ] ] );
      //  A is on the bite (fixed): B is pushed on to 3 mm
      const q3 = run( { A: part( [ 0.02, 0, 0 ], [ 0, 0, 0.003 ], 0, { fixed: true } ), B: part( [ 0.02, 0, 0.01 ], [ 0, 0, 0.002 ], 0.02 ) }, AB );
      //  a slanting line (0.6, 0, 0.8): A (5, 1, 0) mm, B (2, 0, 0) mm: closer by (3, 1, 0).(0.6, 0, 0.8)
      //  = 1.8 mm; A loses 1.8 mm along the line only: (5 - 1.08, 1, -1.44) mm
      const q4 = run( { A: part( [ 0.02, 0, 0 ], [ 0.005, 0.001, 0 ], 0.01 ), B: part( [ 0.026, 0, 0.008 ], [ 0.002, 0, 0 ], 0.02 ) }, AB );
      //  held back to 0.3 mm: its length is made up to 1.5 mm in y and z
      const q5 = run( { A: part( [ 0.02, 0, 0 ], [ 0, 0.0003, 0.003 ], 0.01 ), B: part( [ 0.02, 0, 0.01 ], [ 0, 0.002, 0 ], 0.02 ) }, AB );
      //  mirrored parts: L (at x = +10 mm) is pushed 1.5 mm towards the midline by a fixed part; its
      //  twin R does not move away: L keeps x = 0. With R moving 1 mm away, L may go 1 mm.
      const tw = ( rx ) => run( { F: part( [ 0.03, 0, 0 ], [ - 0.0015, 0, 0 ], 0, { fixed: true } ), L: part( [ 0.01, 0, 0 ], [ 0, 0, 0.002 ], 0.01, { twin: 'R' } ), R: part( [ - 0.01, 0, 0 ], [ rx, 0, 0.002 ], 0.01, { twin: 'L' } ) }, [ [ 'F', 'L' ] ] );
      const q6 = tw( 0 ), q7 = tw( - 0.001 );
      //  a part on the midline pushed sideways by a fixed part: x stays 0 around a part on the
      //  midline, and follows the push around a part off it
      const md = ( midSel ) => run( { F: part( [ 0.02, 0, 0 ], [ - 0.0015, 0, 0 ], 0, { fixed: true } ), M: part( [ 0, 0, 0 ], [ 0, 0, 0.002 ], 0.01 ) }, [ [ 'F', 'M' ] ], midSel );
      const q8 = md( true ), q9 = md( false );
      //  two fixed parts, and a pair with a part that is not in the list: left alone
      const q10 = run( { A: part( [ 0.02, 0, 0 ], [ 0, 0, 0.003 ], 0, { fixed: true } ), B: part( [ 0.02, 0, 0.01 ], [ 0, 0, 0.002 ], 0, { fixed: true } ) }, [ [ 'A', 'B' ], [ 'A', 'Z' ] ] );
      const g4 = o.settle = { held: [ q1.v( 'A' ), q1.ch ], other: [ q2.v( 'A' ), q2.v( 'B' ), q2.ch ], fixed: [ q3.v( 'A' ), q3.v( 'B' ), q3.ch ], slant: [ q4.v( 'A' ), q4.ch ], min: [ q5.v( 'A' ), q5.ch ],
        twinStill: [ q6.v( 'L' ), q6.v( 'R' ) ], twinAway: [ q7.v( 'L' ), q7.v( 'R' ) ], midSel: q8.v( 'M' ), midFree: q9.v( 'M' ), bothFixed: [ q10.v( 'A' ), q10.v( 'B' ), q10.ch ] };
      check( 'apart: the neighbour rule (made-up points): the part nearer the selected one is held back so that it gets no closer to its neighbour along the line between their centres; a part on the bite is not changed and its neighbour is pushed on instead; then no mirrored pair gets closer, a midline part keeps x = 0 around a midline part, and no part moves less than 1.5 mm',
        J( g4.held ) === J( [ [ 0, 0, 0.002 ], 'A' ] ) && J( g4.other ) === J( [ [ 0, 0, 0.002 ], [ 0, 0, 0.003 ], '' ] ) && J( g4.fixed ) === J( [ [ 0, 0, 0.003 ], [ 0, 0, 0.003 ], 'B' ] )
        && J( g4.slant ) === J( [ [ 0.00392, 0.001, - 0.00144 ], 'A' ] ) && J( g4.min ) === J( [ [ 0, 0.0015, 0 ], 'A' ] )
        && J( g4.twinStill ) === J( [ [ 0, 0, 0.002 ], [ 0, 0, 0.002 ] ] ) && J( g4.twinAway ) === J( [ [ - 0.001, 0, 0.002 ], [ - 0.001, 0, 0.002 ] ] )
        && J( g4.midSel ) === J( [ 0, 0, 0.002 ] ) && J( g4.midFree ) === J( [ - 0.0015, 0, 0.002 ] ) && J( g4.bothFixed ) === J( [ [ 0, 0, 0.003 ], [ 0, 0, 0.002 ], '' ] ), J( g4 ) );
    }

    // ---- mirrored parts never get closer across the midline ----
    // around every bone (the mandible, the sphenoid and the vomer among them): for each pair of
    // mirrored parts (..._l and ..._r, and each tooth with the same tooth of the other side), the
    // left one's offset along x minus the right one's is never below 0. Teeth on the bite are
    // listed apart: they leave along their own sockets, and the lower molars lean inwards.
    {
      const twin = ( k ) => ( /_l$/.test( k ) ? k.replace( /_l$/, '_r' ) : jawOf( k ) ? 'tooth_' + ( { 1: 2, 2: 1, 3: 4, 4: 3 } )[ k.charAt( 6 ) ] + k.charAt( 7 ) : null );
      const pairs = allIds.filter( ( k ) => twin( k ) && allIds.includes( twin( k ) ) && v.parts.get( k ).def.center[ 0 ] > 0 ).map( ( k ) => [ k, twin( k ) ] );
      const closer = [], onBite = [], centres = allIds.filter( ( k ) => ! jawOf( k ) );
      let worstBite = 0;
      for ( const id of centres ) {
        const to = v._apartTargets( id ), x = ( k ) => ( to.has( k ) ? to.get( k ).x : 0 );
        for ( const [ L, R ] of pairs ) {
          const d = x( L ) - x( R );
          if ( d >= - 1e-9 ) continue;
          if ( v._ap.paths.get( L ) === 'bite' && v._ap.paths.get( R ) === 'bite' ) { onBite.push( id + ':' + L + '/' + R + ' ' + mm( d ) ); worstBite = Math.min( worstBite, d ); }
          else closer.push( id + ':' + L + '/' + R + ' ' + mm( d ) );
        }
      }
      v.select( 'mandible' );
      v.setApart( true, 0 );
      const nas = [ 'nasal_bone_l', 'nasal_bone_r' ].map( ( k ) => v.apart.offsets.get( k ).toArray().map( mm ) );
      v.setApart( false, 0 );
      v.select( null );
      const f = o.mirror = { pairs: pairs.length, centres: centres.length, closer, onBite, worstBiteMm: mm( worstBite ), nasalsAroundMandible: nas };
      check( 'apart: around every bone no pair of mirrored parts gets closer across the midline (the mandible, the sphenoid, the vomer; the nasal bones around the mandible keep x = 0); teeth on the bite follow their sockets (under 1.2 mm closer)',
        pairs.length >= 20 && [ 'mandible', 'sphenoid_bone', 'vomer' ].every( ( k ) => centres.includes( k ) ) && ! closer.length && worstBite > - 0.0012 && nas.every( ( n ) => n[ 0 ] === 0 && Math.hypot( n[ 1 ], n[ 2 ] ) >= 1.5 ), J( f ) );
      take();
    }

    // ---- around a part on the midline the spread is the same on both sides ----
    // around each of the parts whose centre is on the midline (the mandible, the sphenoid, the
    // frontal, the occipital, the ethmoid, the vomer, the hyoid): every other part on the midline
    // has x = 0 exactly (before, the vault and the middle bones slid up to 4.9 mm to different sides
    // around the mandible), and the two parts of every mirrored pair have mirrored offsets (within
    // 0.5 mm: the two halves of the model are not exact mirror images, 0.25 mm at most here).
    // Teeth on the bite follow their own sockets and are left out.
    {
      const cx = ( k ) => v.parts.get( k ).def.center[ 0 ];
      const mids = allIds.filter( ( k ) => ! jawOf( k ) && Math.abs( cx( k ) ) <= 0.001 );
      const twin = ( k ) => ( /_l$/.test( k ) ? k.replace( /_l$/, '_r' ) : jawOf( k ) ? 'tooth_' + ( { 1: 2, 2: 1, 3: 4, 4: 3 } )[ k.charAt( 6 ) ] + k.charAt( 7 ) : null );
      const pairs = allIds.filter( ( k ) => twin( k ) && allIds.includes( twin( k ) ) && cx( k ) > 0 ).map( ( k ) => [ k, twin( k ) ] );
      const sideways = [], uneven = [], rows = {};
      let worst = 0, short = Infinity;
      for ( const id of mids ) {
        const to = v._apartTargets( id );
        for ( const k of mids ) {
          if ( k === id ) continue;
          if ( to.get( k ).x !== 0 ) sideways.push( id + '>' + k + ' ' + mm( to.get( k ).x ) );
          short = Math.min( short, to.get( k ).length() );
        }
        let w = 0;
        for ( const [ L, R ] of pairs ) {
          if ( v._ap.paths.get( L ) === 'bite' || v._ap.paths.get( R ) === 'bite' ) continue;
          const a = to.get( L ), b = to.get( R ), d = Math.hypot( a.x + b.x, a.y - b.y, a.z - b.z );
          w = Math.max( w, d );
          if ( d > 0.0005 ) uneven.push( id + ':' + L + '/' + R + ' ' + mm( d ) );
        }
        rows[ id ] = mm( w );
        worst = Math.max( worst, w );
      }
      v.select( 'mandible' );
      v.setApart( true, 0 );
      const vault = [ 'frontal_bone', 'occipital_bone', 'ethmoid_bone', 'vomer' ].filter( ( k ) => allIds.includes( k ) ).map( ( k ) => [ k, ...v.apart.offsets.get( k ).toArray().map( mm ) ] );
      v.setApart( false, 0 );
      v.select( null );
      o.midlineSkull = { mids, sideways, uneven: uneven.slice( 0, 12 ), unevenMm: rows, shortestMm: mm( short ), aroundMandible: vault };
      check( 'apart: around each part on the midline every other part on the midline moves with x = 0 (the vault and the middle bones no longer twist around the mandible), and every mirrored pair moves as mirror images (within 0.5 mm)',
        mids.length >= 6 && mids.includes( 'mandible' ) && pairs.length >= 20 && ! sideways.length && ! uneven.length && short > 0.0015 - 1e-9, J( o.midlineSkull ) );
      take();
    }

    // ---- neighbours do not get closer (the neighbour rule on the skull) ----
    // (1) around every part: for each pair of parts that lie against each other (the viewer's
    //     list: boxes under 1 mm apart; the teeth that go with their jaw bone left out), how much
    //     closer the two get along the line between their centres. Never more than 0.3 mm (the
    //     rule leaves up to about 0.2 mm where the midline rule or the 1.5 mm rule comes first).
    // (2) five pairs that used to slide into each other, measured as the neighbouring teeth are:
    //     the points of the one inside the other, both ways, before and after. A pair fails when
    //     it gains more than 3 % of its points. The same measure on the offsets of the plain
    //     rule alone (worked out here with apartOffset) must fail for each of the five.
    {
      const cen = ( id ) => new THREE.Vector3().fromArray( v.parts.get( id ).def.center );
      const pairsV = v._apartPairs(), n = new THREE.Vector3();
      // the pairs worked out here, from the manifest's boxes and the 1 mm gap of section 7.2 (the
      // viewer's own list must be the same list, in the same order)
      const own = [];
      for ( let i = 0; i < manifest.parts.length; i ++ ) {
        for ( let j = i + 1; j < manifest.parts.length; j ++ ) {
          const p = manifest.parts[ i ].bbox, q = manifest.parts[ j ].bbox;
          if ( [ 0, 1, 2 ].every( ( k ) => p.min[ k ] - 0.001 <= q.max[ k ] && q.min[ k ] - 0.001 <= p.max[ k ] ) ) own.push( manifest.parts[ i ].id + '|' + manifest.parts[ j ].id );
        }
      }
      const theirs = pairsV.map( ( [ a, b ] ) => a + '|' + b ), ownSet = new Set( own ), theirSet = new Set( theirs );
      const pairList = { own: own.length, viewer: theirs.length, missing: own.filter( ( s ) => ! theirSet.has( s ) ).slice( 0, 8 ), extra: theirs.filter( ( s ) => ! ownSet.has( s ) ).slice( 0, 8 ) };
      check( 'apart: the viewer\'s list of parts that lie against each other equals the list worked out from the manifest boxes with a 1 mm gap (section 7.2)',
        own.length > 100 && own.length === theirs.length && ! pairList.missing.length && ! pairList.extra.length, J( pairList ) );
      let worst = 0, worstAt = '', measured = 0, held = 0;
      const over = [];
      for ( const id of allIds ) {
        const to = v._apartTargets( id ), path = ( k ) => v._ap.paths.get( k );
        held += v._ap.held.size;
        for ( const [ A, B ] of pairsV ) {
          if ( A === id || B === id || path( A ) === 'jaw' || path( B ) === 'jaw' || ( path( A ) === 'bite' && path( B ) === 'bite' ) ) continue;
          measured ++;
          const d = to.get( A ).clone().sub( to.get( B ) ).dot( n.subVectors( cen( B ), cen( A ) ).normalize() );
          if ( d > worst ) { worst = d; worstAt = id + ':' + A + '/' + B; }
          if ( d > 0.0003 ) over.push( id + ':' + A + '/' + B + ' ' + mm( d ) );
        }
      }
      const f = o.neighbourRule = { pairs: pairsV.length, measured, heldParts: held, worstMm: mm( worst ), worstAt, over: over.slice( 0, 12 ) };
      check( 'apart: around every part no two parts that lie against each other get more than 0.3 mm closer along the line between their centres',
        pairsV.length > 100 && measured > 3000 && held > 50 && ! over.length, J( f ) );

      // the offset of part k around sel by the plain rule and the midline rules only
      const plain = ( sel, k ) => {
        const S = v.parts.get( sel ).def, b = S.bbox, g = geo( sel );
        const cap = THREE.MathUtils.clamp( 0.06 * Math.hypot( b.max[ 0 ] - b.min[ 0 ], b.max[ 1 ] - b.min[ 1 ], b.max[ 2 ] - b.min[ 2 ] ), 0.002, 0.012 );
        const raw = ( q, inward ) => apartOffset( cen( q ), g.boundsTree.closestPointToPoint( cen( q ), {} ).point, cen( sel ), v.center, cap, null, inward ).v;
        const j = jawOf( k ) || k, t = j.replace( /_([lr])$/, ( m, c ) => ( c === 'l' ? '_r' : '_l' ) );
        if ( Math.abs( cen( j ).x ) <= 0.001 ) return raw( j, 0 );
        return raw( j, t !== j ? Math.max( 0, raw( t, Infinity ).x * Math.sign( cen( t ).x ) ) : 0 );
      };
      const five = [ [ 'temporal_bone_l', 'maxilla_l', 'palatine_bone_l' ], [ 'parietal_bone_r', 'occipital_bone', 'parietal_bone_l' ], [ 'mandible', 'palatine_bone_r', 'sphenoid_bone' ],
        [ 'temporal_bone_l', 'palatine_bone_l', 'tooth_27' ], [ 'temporal_bone_l', 'lacrimal_bone_l', 'maxilla_l' ] ].filter( ( r ) => r.every( ( k ) => allIds.includes( k ) ) );
      const rowsF = [], rel = new THREE.Vector3();
      for ( const [ sel, A, B ] of five ) {
        const pa = samplePts( A, 300 ), pb = samplePts( B, 300 );
        const count = ( oa, ob ) => insideCount( pa, B, rel.subVectors( oa, ob ), 0 ) + insideCount( pb, A, rel.subVectors( ob, oa ), 0 );
        v.select( sel );
        v.setApart( true, 0 );
        const before = count( none, none ), after = count( v.apart.offsets.get( A ), v.apart.offsets.get( B ) ), alone = count( plain( sel, A ), plain( sel, B ) );
        v.setApart( false, 0 );
        rowsF.push( { sel, pair: A + '/' + B, before, after, plainRule: alone, limit: Math.ceil( 0.03 * ( pa.length + pb.length ) ) } );
      }
      v.select( null );
      o.neighbourFive = { level: v.level, rows: rowsF };
      check( 'apart: five pairs that used to slide into each other gain no points inside each other (limit 3 %): maxilla / palatine, palatine / tooth 27 and lacrimal / maxilla around a temporal bone, occipital / parietal around the other parietal, palatine / sphenoid around the mandible; on the plain rule alone each of them fails the same measure',
        rowsF.length === 5 && rowsF.every( ( r ) => r.after <= r.before + r.limit && r.plainRule > r.before + r.limit ), J( o.neighbourFive ) );
      take();
    }

    // ---- the distance by hand for five pairs ----
    // cap = clamp( 0.12 R, 2 mm, 12 mm ), R half the diagonal of the selected part's bbox (manifest):
    //   frontal_bone  0.5 sqrt( 0.122378^2 + 0.10658^2 + 0.069099^2 ) = 0.0881906 -> cap 0.0105829
    //   sphenoid_bone 0.5 sqrt( 0.108838^2 + 0.069937^2 + 0.053202^2 ) = 0.0699417 -> cap 0.0083930
    //   maxilla_r     0.5 sqrt( 0.046245^2 + 0.067775^2 + 0.053813^2 ) = 0.0490609 -> cap 0.0058873
    //   tooth_36      0.5 sqrt( 0.012067^2 + 0.019244^2 + 0.014752^2 ) = 0.0135422 -> 0.0016251 -> cap 0.002
    //   nasal_bone_r  0.5 sqrt( 0.0084^2 + 0.031373^2 + 0.020936^2 )   = 0.0193206 -> cap 0.0023185
    // d = clamp( 0.12 dist, 0.0015, cap ), dist from the selected part's nearest surface point to the
    // other part's centre (measured here on the level on screen). Five pairs the neighbour rule
    // leaves alone; two of them (frontal and sphenoid with the occipital) are both on the midline,
    // where the offset loses its sideways share and keeps this length.
    {
      const pairs = [ [ 'frontal_bone', 'occipital_bone', 0.0105829 ], [ 'sphenoid_bone', 'occipital_bone', 0.0083930 ], [ 'maxilla_r', 'occipital_bone', 0.0058873 ],
        [ 'tooth_36', 'maxilla_l', 0.002 ], [ 'nasal_bone_r', 'nasal_bone_l', 0.0023185 ] ];
      const rows = [];
      for ( const [ s, p, cap ] of pairs ) {
        v.select( s );
        v.setApart( true, 0 );
        const g = v.parts.get( s ).mesh.geometry, pc = new THREE.Vector3().fromArray( v.parts.get( p ).def.center );
        const dist = pc.distanceTo( g.boundsTree.closestPointToPoint( pc, {} ).point );
        const want = Math.min( cap, Math.max( 0.0015, 0.12 * dist ) );
        const got = v.apart.offsets.get( p ).length();
        const kind = want === cap ? 'cap' : want === 0.0015 ? 'min' : 'between';
        rows.push( { s, p, kind, path: v._ap.paths.get( p ), held: v._ap.held.has( p ), distMm: mm( dist ), wantMm: mm( want ), gotMm: mm( got ), err: Math.abs( got - want ) } );
        v.setApart( false, 0 );
      }
      o.distance = rows;
      check( 'apart: distance = clamp( 0.12 dist, 1.5 mm, cap ) for five pairs that the neighbour rule leaves alone (caps worked out by hand, within 0.0002 mm; at the cap, at 1.5 mm and in between)',
        rows.every( ( r ) => r.path === 'surface' && ! r.held && r.err < 2e-7 ) && [ 'cap', 'min', 'between' ].every( ( k ) => rows.some( ( r ) => r.kind === k ) ), J( rows ) );
      v.select( null );
    }

    // ---- teeth and their jaw ----
    // A tooth's root sits in its socket, touching the bone, so the nearest distance between the
    // two is about 0 before and after, whatever the tooth does: it cannot show a root pushed
    // through the wall. Measured here instead: how many of about 300 of the tooth's points lie
    // INSIDE the jaw bone, more than 0.3 mm from its surface (see insideCount), before and after
    // the spread. A pair fails when that number grows by more than 3 % of the points. (That much
    // is the measure's own noise: on the straight way out the hooked roots of the lower second
    // molars and the three roots of the upper molars graze the bone by up to 9 points of 308 at
    // Full, whatever the direction. Off the bite a tooth gains 20 to 120 points.)
    //  - the mandible and each maxilla selected: each of its own teeth;
    //  - each tooth selected: that tooth against its own jaw bone (the bone moves, the tooth stays).
    {
      const DEEP = 0.0003;
      const pts = {}, before = {};
      for ( const k of teeth ) { pts[ k ] = samplePts( k, 300 ); before[ k ] = insideCount( pts[ k ], jawOf( k ), none, DEEP ); }
      const tol = ( k ) => Math.ceil( pts[ k ].length * 0.03 );
      const rows = {}, fails = [];
      for ( const jaw of [ 'mandible', 'maxilla_r', 'maxilla_l' ] ) {
        v.select( jaw );
        v.setApart( true, 0 );
        rows[ jaw ] = [];
        for ( const k of teeth.filter( ( t ) => jawOf( t ) === jaw ) ) {
          const after = insideCount( pts[ k ], jaw, v.apart.offsets.get( k ), DEEP );
          if ( after > before[ k ] + tol( k ) ) fails.push( jaw + '|' + k );
          rows[ jaw ].push( [ k, v._ap.paths.get( k ), before[ k ], after, pts[ k ].length ] );
        }
        v.setApart( false, 0 );
      }
      const fromTooth = [], failsTooth = [];
      for ( const k of teeth ) {
        v.select( k );
        v.setApart( true, 0 );
        const jaw = jawOf( k ), after = insideCount( pts[ k ], jaw, none.clone().sub( v.apart.offsets.get( jaw ) ), DEEP );
        if ( after > before[ k ] + tol( k ) ) failsTooth.push( k + '|' + jaw );
        fromTooth.push( [ k, v._ap.paths.get( jaw ), before[ k ], after ] );
        v.setApart( false, 0 );
      }
      o.teeth = { level: v.level, deepMm: 0.3, fails, failsTooth, bite: APART_BITE.size, rows, fromTooth };
      check( 'apart: teeth and jaw: with the mandible or a maxilla selected no tooth of its own ends with more points inside the bone (more than 0.3 mm deep) than it began with; the same for each tooth selected, against its own jaw bone',
        ! fails.length && ! failsTooth.length && Object.values( rows ).reduce( ( n, r ) => n + r.length, 0 ) === teeth.length, J( { fails, failsTooth, level: v.level, rows } ).slice( 0, 1500 ) );

      // The check can fail: a pair taken out of APART_BITE goes back to the plain rule (the
      // nearest wall of the bone, or the bone's centre), and its root then goes into the bone.
      const out2 = {};
      const proof = [ [ 'mandible', 'tooth_31' ], [ 'mandible', 'tooth_37' ], [ 'maxilla_r', 'tooth_16' ], [ 'maxilla_l', 'tooth_26' ] ];
      const had = proof.map( ( [ j, k ] ) => APART_BITE.delete( j + '|' + k ) );
      try {
        for ( const [ jaw, k ] of proof ) {
          v.select( jaw );
          v.setApart( true, 0 );
          const after = insideCount( pts[ k ], jaw, v.apart.offsets.get( k ), DEEP );
          out2[ jaw + '|' + k ] = { path: v._ap.paths.get( k ), before: before[ k ], after, tol: tol( k ), fails: after > before[ k ] + tol( k ) };
          v.setApart( false, 0 );
        }
      } finally { proof.forEach( ( [ j, k ], i ) => { if ( had[ i ] ) APART_BITE.add( j + '|' + k ); } ); }
      o.teethOffBite = out2;
      check( 'apart: teeth and jaw: the same measure fails for a pair taken off the bite (the plain rule takes the root into the bone): mandible with 31 and 37, a maxilla with 16 and 26',
        Object.values( out2 ).every( ( r ) => r.fails && r.path !== 'bite' ), J( out2 ) );

      // the bite rule itself: a tooth leaves its jaw bone 1.5 mm along its own long axis (up for a
      // lower tooth, down for an upper one, within 40 degrees of the model's up); the jaw bone seen
      // from the tooth goes the same distance the other way; every other tooth of that jaw goes
      // with the bone
      const got = {};
      const unit = ( x ) => x.clone().normalize();
      let biteOk = true;
      for ( const [ jaw, k, sign ] of [ [ 'mandible', 'tooth_36', 1 ], [ 'mandible', 'tooth_31', 1 ], [ 'maxilla_r', 'tooth_16', - 1 ], [ 'maxilla_l', 'tooth_21', - 1 ] ] ) {
        v.select( jaw );
        v.setApart( true, 0 );
        const a = v.apart.offsets.get( k ).clone(), pa = v._ap.paths.get( k );
        v.select( k ); // re-centred on the tooth
        v._stepApart( Infinity );
        const b = ( v.apart.offsets.get( jaw ) || new THREE.Vector3( NaN, 0, 0 ) ).clone(), pb = v._ap.paths.get( jaw ); // no offset (the spread did not follow the selection): fails by name
        const mates = teeth.filter( ( t ) => t !== k && jawOf( t ) === jaw );
        const withBone = mates.every( ( t ) => v.apart.offsets.get( t ).equals( b ) && v._ap.paths.get( t ) === 'jaw' );
        // the long axis by another way: from the middle of the half of the points towards the root
        // to the middle of the half towards the crown (sorted along the model's up)
        const q = samplePts( k, 300 ).sort( ( m, n ) => ( m.y - n.y ) * sign ), half = q.length >> 1, lo = new THREE.Vector3(), hi = new THREE.Vector3();
        q.forEach( ( p, i ) => ( i < half ? lo : hi ).add( p ) );
        const rough = hi.divideScalar( q.length - half ).sub( lo.divideScalar( half ) ).normalize();
        const r = got[ jaw + '>' + k ] = { paths: [ pa, pb ], mm: [ mm( a.length() ), mm( b.length() ) ], dir: unit( a ).toArray().map( ( x ) => + x.toFixed( 3 ) ),
          opposite: r6( a.clone().add( b ).length() ), fromUpDeg: + THREE.MathUtils.radToDeg( unit( a ).angleTo( new THREE.Vector3( 0, sign, 0 ) ) ).toFixed( 1 ),
          fromRoughDeg: + THREE.MathUtils.radToDeg( unit( a ).angleTo( rough ) ).toFixed( 1 ), withBone };
        biteOk = biteOk && pa === 'bite' && pb === 'bite' && Math.abs( a.length() - 0.0015 ) < 1e-9 && r.opposite < 1e-12 && r.fromUpDeg < 40 && r.fromRoughDeg < 15 && withBone;
        v.setApart( false, 0 );
      }
      o.bite = got;
      check( 'apart: the bite rule: a tooth leaves its own jaw bone 1.5 mm along the tooth\'s long axis (lower teeth upwards, upper teeth downwards), the jaw bone leaves that tooth the other way, and the jaw\'s other teeth go with the bone',
        biteOk, J( got ) );

      // around every part, a tooth that is not on the bite has exactly the offset of its own jaw
      // bone (so it cannot go into that bone, and the teeth of a jaw keep their row)
      const loose = [];
      for ( const id of allIds ) {
        const to = v._apartTargets( id );
        for ( const k of teeth ) {
          const jaw = jawOf( k );
          if ( k === id || jaw === id ) continue;
          if ( ! to.get( k ).equals( to.get( jaw ) ) ) loose.push( id + '>' + k );
        }
      }
      o.teethWithJaw = { loose: loose.length, first: loose.slice( 0, 8 ) };
      check( 'apart: around every other part each tooth moves exactly as its own jaw bone does (the teeth of a jaw keep their row and stay out of the bone)', ! loose.length, J( o.teethWithJaw ) );

      // ---- neighbouring teeth do not move into each other ----
      // each tooth and the next one along its arch, around the parts where they used to collide:
      // the points of the one inside the other (both ways, about 300 points each), before and
      // after. A pair fails when it gains more than 2 % of its points.
      const arch = ( nums ) => nums.map( ( n ) => 'tooth_' + n ).filter( ( k ) => allIds.includes( k ) );
      const rowsN = [ arch( [ 17, 16, 15, 14, 13, 12, 11, 21, 22, 23, 24, 25, 26, 27 ] ), arch( [ 47, 46, 45, 44, 43, 42, 41, 31, 32, 33, 34, 35, 36, 37 ] ) ];
      const nb = rowsN.flatMap( ( r ) => r.slice( 1 ).map( ( k, i ) => [ r[ i ], k ] ) );
      const baseN = nb.map( ( [ A, B ] ) => insideCount( pts[ A ], B, none, 0 ) + insideCount( pts[ B ], A, none, 0 ) );
      const centresN = [ 'mandible', 'maxilla_r', 'maxilla_l', 'sphenoid_bone', 'frontal_bone', 'temporal_bone_l', 'vomer', 'tooth_13', 'tooth_34', 'tooth_36', 'tooth_16' ].filter( ( k ) => allIds.includes( k ) );
      const gains = [], failsN = [], rel = new THREE.Vector3();
      let measured = 0, worst = 0;
      for ( const id of centresN ) {
        v.select( id );
        v.setApart( true, 0 );
        const off = ( k ) => v.apart.offsets.get( k ) || none;
        nb.forEach( ( [ A, B ], i ) => {
          if ( off( A ).equals( off( B ) ) ) return; // they move as one
          measured ++;
          const after = insideCount( pts[ A ], B, rel.subVectors( off( A ), off( B ) ), 0 ) + insideCount( pts[ B ], A, rel.subVectors( off( B ), off( A ) ), 0 );
          const gain = after - baseN[ i ], lim = Math.ceil( 0.02 * ( pts[ A ].length + pts[ B ].length ) );
          worst = Math.max( worst, gain );
          if ( gain > 0 ) gains.push( id + ':' + A + '/' + B + ' ' + baseN[ i ] + '>' + after );
          if ( gain > lim ) failsN.push( id + ':' + A + '/' + B + ' ' + baseN[ i ] + '>' + after );
        } );
        v.setApart( false, 0 );
      }
      o.neighbours = { level: v.level, pairs: nb.length, centres: centresN, measured, worstGain: worst, fails: failsN, gains };
      check( 'apart: no two neighbouring teeth gain points inside each other (26 pairs along the arches; around the mandible, both maxillae, the sphenoid, the frontal, a temporal, the vomer and teeth 13, 16, 34, 36)',
        nb.length === teeth.length - 2 && ! failsN.length, J( o.neighbours ).slice( 0, 1500 ) );
      v.select( null );
      take();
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
      const f = o.showAll = { on: v.apart.on, shown: v.shownCount(), same: sameOffsets( before, v.apart.offsets ), atTargets: atTargets(), back: [ 'parietal_bone_r', 'hyoid_bone', 'tooth_17' ].map( ( id ) => mm( shift( id ).distanceTo( before.get( id ) ) ) ), events: take(), flyingShowAll };
      check( 'apart: Show all brings hidden parts back in their spread places; the spread stays on',
        f.on && f.shown === allIds.length && f.same && f.atTargets && f.back.every( ( x ) => x === 0 ) && ! f.events.length, J( f ) );
    }

    // ---- a pick on the model (a tap on a moved part) re-centres; the camera does not move ----
    {
      v.select( 'mandible' );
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
      const pc = v.partCenter( 'zygomatic_bone_l' ), want = new THREE.Vector3().fromArray( v.parts.get( 'zygomatic_bone_l' ).def.center ).add( v.apart.offsets.get( 'zygomatic_bone_l' ) );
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
      const offF = v.apart.offsets.get( 'frontal_bone' );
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
      const want = gm.boundingSphere.clone().union( g.boundingSphere.clone().translate( offF ) ).radius;
      v.setPartsHidden( allIds, false );
      // in mid-animation the helpers measure the targets, not the offsets on screen
      v.setApart( false, 0 );
      const pc0 = v.partCenter( 'frontal_bone' ).clone();
      v.setApart( true ); // animated, not one step drawn yet: nothing has moved on screen
      const offA = v.apart.offsets.get( 'frontal_bone' );
      const midOk = !! ( v._ap.anim && offA && v.partCenter( 'frontal_bone' ).distanceTo( pc0.clone().add( offA ) ) < 1e-9 );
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
      check( 'apart: uApart blends the fine shadow to that of the part alone (pixels change where the contact shadow of the whole skull was)', f.fineShare > 0.002, J( f ) );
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

    // ---- the first use: the time of the 50 direction queries ----
    {
      v.select( 'mandible' );
      v.setApart( true, 0 );
      o.firstUse = { level: v.level, centre: 'mandible', queriesMs: + v._ap.computeMs.toFixed( 2 ), treeMs: + v._ap.treeMs.toFixed( 2 ) };
      check( 'apart: the 50 direction queries take under 100 ms here', v._ap.computeMs < 100, J( o.firstUse ) );
      clean();
    }
  } finally {
    listening = false;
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
