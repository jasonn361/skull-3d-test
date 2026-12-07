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
import { apartOffset, APART_BITE } from './viewer.js';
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
      const counts = {}, notSurface = [];
      for ( const id of allIds ) {
        v._apartTargets( id );
        for ( const [ k, p ] of v._ap.paths ) { counts[ p ] = ( counts[ p ] || 0 ) + 1; if ( p !== 'surface' ) notSurface.push( id + '>' + k + ':' + p ); }
      }
      f.counts = counts;
      f.notSurface = notSurface;
      // surface: mandible > maxilla_r, from the nearest point of the mandible towards the maxilla's centre
      v.select( 'mandible' );
      v.setApart( true, 0 );
      const g = v.parts.get( 'mandible' ).mesh.geometry, cen = ( id ) => new THREE.Vector3().fromArray( v.parts.get( id ).def.center );
      const near = g.boundsTree.closestPointToPoint( cen( 'maxilla_r' ), {} ).point;
      const wantS = cen( 'maxilla_r' ).sub( near ).normalize();
      const gotS = v.apart.offsets.get( 'maxilla_r' ).clone().normalize();
      f.surface = { path: v._ap.paths.get( 'maxilla_r' ), angle: r6( gotS.angleTo( wantS ) ) };
      // centre: mandible > tooth_31 (its centre is within 1 mm of the mandible's surface)
      const nearT = g.boundsTree.closestPointToPoint( cen( 'tooth_31' ), {} );
      const wantC = cen( 'tooth_31' ).sub( cen( 'mandible' ) ).normalize();
      f.centre = { path: v._ap.paths.get( 'tooth_31' ), surfaceGapMm: mm( nearT.distance ), angle: r6( v.apart.offsets.get( 'tooth_31' ).clone().normalize().angleTo( wantC ) ) };
      v.setApart( false, 0 );
      // model and up: taken by no pair of parts on this skull (no two centres lie within 1 mm):
      // the rule itself, with made-up points
      const P = ( x, y, z ) => new THREE.Vector3( x, y, z );
      const m1 = apartOffset( P( 0.0103, 1.6, 0 ), P( 0.0105, 1.6, 0 ), P( 0.0101, 1.6, 0 ), P( 0, 1.6, 0 ), 0.012 );
      const u1 = apartOffset( P( 0, 1.6, 0 ), P( 0, 1.6005, 0 ), P( 0, 1.6003, 0 ), P( 0.0002, 1.6, 0 ), 0.012 );
      const s1 = apartOffset( P( 0.05, 1.6, 0 ), P( 0.03, 1.6, 0 ), P( 0, 1.6, 0 ), P( 0, 1.6, 0 ), 0.012 );
      f.model = { path: m1.path, v: m1.v.toArray().map( r6 ), dist: r6( m1.dist ) };
      f.up = { path: u1.path, v: u1.v.toArray().map( r6 ) };
      f.surfaceMade = { path: s1.path, v: s1.v.toArray().map( r6 ) };
      check( 'apart: direction from the nearest surface point (mandible > maxilla_r), from the centre when that is under 1 mm (mandible > tooth_31)',
        f.surface.path === 'surface' && f.surface.angle < 1e-5 && f.centre.path === 'centre' && f.centre.surfaceGapMm < 1 && f.centre.angle < 1e-5 && counts.surface > 2000 && counts.centre >= 1, J( f ) );
      // model: 0.0103 - 0 = 10.3 mm along x -> 0.12 x 10.3 mm = 1.236 mm, raised to 1.5 mm;
      // up: every distance under 1 mm -> the model's up, 1.5 mm; surface: 20 mm -> 2.4 mm along x
      check( 'apart: from the model\'s centre when both are under 1 mm, then the model\'s up (made-up points; no pair takes these paths here)',
        m1.path === 'model' && J( f.model.v ) === J( [ 0.0015, 0, 0 ] ) && Math.abs( m1.dist - 0.0103 ) < 1e-9 && u1.path === 'up' && J( f.up.v ) === J( [ 0, 0.0015, 0 ] )
        && s1.path === 'surface' && J( f.surfaceMade.v ) === J( [ 0.0024, 0, 0 ] ), J( f ) );
    }

    // ---- the distance by hand for five pairs ----
    // cap = clamp( 0.12 R, 2 mm, 12 mm ), R half the diagonal of the selected part's bbox (manifest):
    //   frontal_bone  0.5 sqrt( 0.122378^2 + 0.10658^2 + 0.069099^2 ) = 0.0881906 -> cap 0.0105829
    //   sphenoid_bone 0.5 sqrt( 0.108838^2 + 0.069937^2 + 0.053202^2 ) = 0.0699417 -> cap 0.0083930
    //   maxilla_r     0.5 sqrt( 0.046245^2 + 0.067775^2 + 0.053813^2 ) = 0.0490609 -> cap 0.0058873
    //   tooth_36      0.5 sqrt( 0.012067^2 + 0.019244^2 + 0.014752^2 ) = 0.0135422 -> 0.0016251 -> cap 0.002
    //   nasal_bone_r  0.5 sqrt( 0.0084^2 + 0.031373^2 + 0.020936^2 )   = 0.0193206 -> cap 0.0023185
    // d = clamp( 0.12 dist, 0.0015, cap ), dist from the selected part's nearest surface point to the
    // other part's centre (measured here on the level on screen)
    {
      const pairs = [ [ 'frontal_bone', 'occipital_bone', 0.0105829 ], [ 'sphenoid_bone', 'vomer', 0.0083930 ], [ 'maxilla_r', 'occipital_bone', 0.0058873 ],
        [ 'tooth_36', 'tooth_37', 0.002 ], [ 'nasal_bone_r', 'nasal_bone_l', 0.0023185 ] ];
      const rows = [];
      for ( const [ s, p, cap ] of pairs ) {
        v.select( s );
        v.setApart( true, 0 );
        const g = v.parts.get( s ).mesh.geometry, pc = new THREE.Vector3().fromArray( v.parts.get( p ).def.center );
        const dist = pc.distanceTo( g.boundsTree.closestPointToPoint( pc, {} ).point );
        const want = Math.min( cap, Math.max( 0.0015, 0.12 * dist ) );
        const got = v.apart.offsets.get( p ).length();
        const kind = want === cap ? 'cap' : want === 0.0015 ? 'min' : 'between';
        rows.push( { s, p, kind, path: v._ap.paths.get( p ), distMm: mm( dist ), wantMm: mm( want ), gotMm: mm( got ), err: Math.abs( got - want ) } );
        v.setApart( false, 0 );
      }
      o.distance = rows;
      check( 'apart: distance = clamp( 0.12 dist, 1.5 mm, cap ) for five pairs (caps worked out by hand, within 0.0002 mm; at the cap, at 1.5 mm and in between)',
        rows.every( ( r ) => r.path === 'surface' && r.err < 2e-7 ) && [ 'cap', 'min', 'between' ].every( ( k ) => rows.some( ( r ) => r.kind === k ) ), J( rows ) );
      v.select( null );
    }

    // ---- teeth and their jaw ----
    // with the mandible and each maxilla selected and spread, no tooth ends closer to that bone
    // than it began: the nearest distance from about 300 of the tooth's points (the smallest, with
    // 0.01 mm for surfaces in contact, and the mean of the points' nearest distances)
    {
      const rows = {}, fails = [];
      for ( const jaw of [ 'mandible', 'maxilla_r', 'maxilla_l' ] ) {
        v.select( jaw );
        v.setApart( true, 0 );
        const g = v.parts.get( jaw ).mesh.geometry, hit = {}, q = new THREE.Vector3();
        rows[ jaw ] = [];
        for ( const id of allIds.filter( ( k ) => v.parts.get( k ).def.material === 'tooth' ) ) {
          const a = v.parts.get( id ).mesh.geometry.getAttribute( 'position' ).array, n = a.length / 3, st = Math.max( 1, Math.floor( n / 300 ) );
          const off = v.apart.offsets.get( id );
          let b0 = Infinity, b1 = Infinity, s0 = 0, s1 = 0, c = 0;
          for ( let i = 0; i < n; i += st ) {
            q.set( a[ 3 * i ], a[ 3 * i + 1 ], a[ 3 * i + 2 ] );
            const d0 = g.boundsTree.closestPointToPoint( q, hit ).distance;
            const d1 = g.boundsTree.closestPointToPoint( q.add( off ), hit ).distance;
            b0 = Math.min( b0, d0 ); b1 = Math.min( b1, d1 ); s0 += d0; s1 += d1; c ++;
          }
          const bad = b1 < b0 - 0.00001 || s1 < s0;
          if ( bad ) fails.push( jaw + '|' + id );
          if ( b0 < 0.003 ) rows[ jaw ].push( [ id, v._ap.paths.get( id ), mm( b0 ), mm( b1 ), mm( s0 / c ), mm( s1 / c ) ] );
        }
        v.setApart( false, 0 );
      }
      o.teeth = { level: v.level, fails, bite: [ ...APART_BITE ], rows };
      check( 'apart: teeth and jaw: no tooth ends closer to the mandible or a maxilla than it began (pairs on the bite: ' + ( [ ...APART_BITE ].join( ' ' ) || 'none' ) + ')',
        ! fails.length, J( { fails, level: v.level } ) );
      // the bite rule itself (no pair needs it on this skull: see the report): a pair put on the
      // bite moves along the model's up, the tooth away from its jaw and the jaw away from the tooth
      const pairs = [ 'mandible|tooth_36', 'maxilla_r|tooth_16' ];
      pairs.forEach( ( p ) => APART_BITE.add( p ) );
      const got = {};
      try {
        for ( const [ s, p ] of [ [ 'mandible', 'tooth_36' ], [ 'tooth_36', 'mandible' ], [ 'maxilla_r', 'tooth_16' ], [ 'tooth_16', 'maxilla_r' ], [ 'maxilla_r', 'tooth_17' ] ] ) {
          v.select( s );
          v.setApart( true, 0 );
          const x = v.apart.offsets.get( p );
          got[ s + '>' + p ] = { path: v._ap.paths.get( p ), dir: x.clone().normalize().toArray().map( r6 ), mm: mm( x.length() ) };
          v.setApart( false, 0 );
        }
      } finally { pairs.forEach( ( p ) => APART_BITE.delete( p ) ); }
      o.bite = got;
      const up = ( k, s ) => got[ k ].path === 'bite' && J( got[ k ].dir ) === J( [ 0, s, 0 ] );
      check( 'apart: the bite rule: a lower tooth up from the mandible and the mandible down from it, an upper tooth down from its maxilla and the maxilla up from it; other pairs unchanged',
        up( 'mandible>tooth_36', 1 ) && up( 'tooth_36>mandible', - 1 ) && up( 'maxilla_r>tooth_16', - 1 ) && up( 'tooth_16>maxilla_r', 1 ) && got[ 'maxilla_r>tooth_17' ].path === 'surface', J( got ) );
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
