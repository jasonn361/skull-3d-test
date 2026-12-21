// Muscle motion (soft tissue, 2026-12-17): a muscle's action played on the model. The bones past the
// joint turn about the joint's axis; the muscles that cross the joint bend with them (each point turns by
// a weight that runs from 0 before the joint to 1 past it); the muscles that do the action (the acting one
// and the others with the same action) shorten and thicken, and the muscles with the opposite action are
// stretched thinner. Options: highlight them (the shortening ones a deeper red, the stretched ones paler)
// and show only them (with the bones). The drawn lines on the parts (js/inner-lines.js) move the same way.
// Data: content/<pack>/motions.json (tools/muscles/build_motions.py):
//   joints:   { id: { pivot: [x,y,z], axis, along (towards the moving side), band, order (0: furthest out) } }
//   motions:  { id: { joint, axis, from, to (degrees about the axis: the muscle at rest length, fully
//               shortened), moving: [bones that turn whole; else the joint's own list], opposite: motion id,
//               pivot (its own, else the joint's), slide: [x,y,z] (no turn: from/to are shares of this way),
//               name: { vi, en } } }
//   muscles:  { muscle part id: [ motion ids ] }
// Nothing is saved: stop() puts every point, matrix, colour and hidden part back as it was.
import * as THREE from 'three';

const smooth = ( a, b, x ) => { const t = Math.min( 1, Math.max( 0, ( x - a ) / ( b - a ) ) ); return t * t * ( 3 - 2 * t ); };
// a bone (or a cartilage) a muscle can lie on: the skull's parts carry their own classes (cranial, facial, hyoid), teeth never count
const SOFT_CARRIED = new Set( [ 'ligament', 'nerve', 'vessel' ] ); // (the layers that move with the bones, not by acting)
const isBone = ( q ) => ( ! q.def.layer || q.def.layer === 'bone' || q.def.layer === 'cartilage' ) && ! /^(teeth|tooth|muscle|ligament|nerve|vessel)/.test( q.def.class || '' );
// (2026-12-18, the person: contracting and stretching must be obvious) shortening: a strong red; stretched:
// amber (not blue: blue is the selection's outline). The colour grows with the action, from the muscle's own red
// at rest. (Arrows on the muscles were removed at the person's ask, 2026-12-18.)
export const SHORT_COLOUR = '#D4231B', LONG_COLOUR = '#F0A92E';
const REST_COLOUR = '#C9675C';
const THICKEN = 0.75, THIN = 0.4; // (person 2026-12-18: exaggerated, so it is plain to see) at the full action, a share of each point's distance from the muscle's long axis
const mixHex = ( a, b, k ) => '#' + new THREE.Color( a ).lerp( new THREE.Color( b ), k ).getHexString();
const _v1 = new THREE.Vector3(), _v2 = new THREE.Vector3(), _v3 = new THREE.Vector3();

export class MuscleMotion {
  // viewer: the Viewer; data: motions.json; muscleIds: the acting part, or a list (a group acts together)
  constructor( viewer, data, muscleIds ) {
    this.v = viewer;
    this.data = data;
    this.acting = new Set( Array.isArray( muscleIds ) ? muscleIds : [ muscleIds ] );
    const mine = ( id ) => data.muscles?.[ id ] || [];
    // a group: the action most of its members have (the quadriceps: knee extension)
    const count = new Map();
    for ( const id of this.acting ) for ( const m of mine( id ) ) count.set( m, ( count.get( m ) || 0 ) + 1 );
    const top = Math.max( 0, ...count.values() );
    const ids = [ ...count ].filter( ( [ , n ] ) => n === top ).map( ( [ m ] ) => m );
    const all = ids.map( ( id ) => ( { id, ...data.motions[ id ] } ) );
    this.motions = all.filter( ( m ) => data.joints?.[ m.joint ] )
      // the joint furthest out first: its turn is made in the resting frame, then the ones nearer the body carry it
      .sort( ( a, b ) => ( a.order ?? data.joints[ a.joint ].order ?? 0 ) - ( b.order ?? data.joints[ b.joint ].order ?? 0 ) );
    // (2026-12-18) a muscle that moves no joint (the diaphragm, a sphincter, the face's muscles): it shortens toward
    // its fixed end, {kind: "contract", muscle, fixed: [x, y, z], axis?: [x, y, z], radial?: true, amount?: 0.2}
    this.contracts = all.filter( ( m ) => m.kind === 'contract' && viewer.parts.has( m.muscle ) );
    // every muscle with the same action shortens with it; every one with the opposite action is stretched
    const on = new Set( [ ...this.motions, ...this.contracts ].map( ( m ) => m.id ) );
    const off = new Set( this.motions.map( ( m ) => m.opposite ).filter( Boolean ) );
    this.shortening = new Set( [ ...this.acting ].filter( ( id ) => viewer.parts.has( id ) ) );
    this.stretched = new Set();
    for ( const [ id, list ] of Object.entries( data.muscles || {} ) ) {
      if ( ! viewer.parts.has( id ) ) continue;
      if ( list.some( ( m ) => on.has( m ) ) ) this.shortening.add( id );
      else if ( list.some( ( m ) => off.has( m ) ) ) this.stretched.add( id );
    }
    this.highlight = true;
    this.only = false;
    this.saved = new Map(); // part id -> the rest geometry's points and normals
    this.lineRest = new Map(); // line geometry -> its parts' runs and their resting end points
    this.t = 0;
    this.plan = new Map();
  }

  get ok() { return this.motions.length > 0 || this.contracts.length > 0; }
  get affected() { return new Set( [ ...this.shortening, ...this.stretched ] ); }

  _turn( m, t ) {
    const j = this.data.joints[ m.joint ];
    // (a motion may turn about its own point: the jaw opens about the line through its two foramina)
    const p = new THREE.Vector3( ...( m.pivot || j.pivot ) ), axis = new THREE.Vector3( ...( m.axis || j.axis ) ).normalize();
    const at = ( m.from ?? 0 ) + ( ( m.to ?? 0 ) - ( m.from ?? 0 ) ) * t;
    // a slide (the jaw pushed forward): no turn, the share `at` (0..1) of the way m.slide
    if ( m.slide ) return new THREE.Matrix4().makeTranslation( m.slide[ 0 ] * at, m.slide[ 1 ] * at, m.slide[ 2 ] * at );
    const deg = at;
    const R = new THREE.Matrix4().makeRotationAxis( axis, THREE.MathUtils.degToRad( deg ) );
    return new THREE.Matrix4().makeTranslation( p.x, p.y, p.z ).multiply( R ).multiply( new THREE.Matrix4().makeTranslation( - p.x, - p.y, - p.z ) );
  }

  // where a muscle lies along a joint's long axis: before it (hi <= 0), past it (lo >= 0), or across it
  _span( part, j ) {
    const p = new THREE.Vector3( ...j.pivot ), along = new THREE.Vector3( ...j.along ).normalize();
    const b = part.def.bbox;
    let lo = Infinity, hi = - Infinity;
    for ( const x of [ b.min[ 0 ], b.max[ 0 ] ] ) for ( const y of [ b.min[ 1 ], b.max[ 1 ] ] ) for ( const z of [ b.min[ 2 ], b.max[ 2 ] ] ) {
      const s = along.dot( new THREE.Vector3( x, y, z ).sub( p ) );
      lo = Math.min( lo, s ); hi = Math.max( hi, s );
    }
    return { lo, hi };
  }

  // the plan at t: part id -> { M: its whole turn (or null), bends: [ { j, M, band } ], k: thicker (+) or thinner (-) }
  _plan( t ) {
    const plan = new Map();
    // (perf rule, worst view) the first look at a part (which bones it touches, which it lies near) is done for as many
    // parts as fit in 50 ms; the rest wait for the next frame (this._planLate), still at rest
    const t0 = performance.now(), fresh = ( part ) => part._touch == null && part._skinBones == null;
    const wait = ( part ) => { if ( fresh( part ) && performance.now() - t0 > 50 ) { this._planLate = true; return true; } return false; };
    this._planLate = false;
    const get = ( id ) => plan.get( id ) || plan.set( id, { M: null, bends: [], k: 0 } ).get( id );
    for ( const m of this.motions ) {
      const j = this.data.joints[ m.joint ];
      const M = this._turn( m, t );
      const whole = ( id ) => { const e = get( id ); e.M = e.M ? M.clone().multiply( e.M ) : M; };
      const moving = m.moving || j.moving;
      for ( const id of moving || [] ) if ( this.v.parts.has( id ) ) whole( id ); // (content/joints.json keeps the list on the joint)
      // (perf, worst view: whole body, every layer) a part whose box comes nowhere near a moving bone's box cannot
      // touch or ride on one: it is passed by before any point search (_touching, _skinBones)
      const mvBoxes = ( m._mvBoxes ||= ( moving || [] ).map( ( b ) => this.v.parts.get( b )?.def.bbox ).filter( Boolean ) );
      const nearMoving = ( part ) => { const b = part.def.bbox; if ( ! b ) return true; return mvBoxes.some( ( c ) => [ 0, 1, 2 ].every( ( k ) => c.min[ k ] < b.max[ k ] + 0.02 && b.min[ k ] < c.max[ k ] + 0.02 ) ); };
      for ( const [ id, part ] of this.v.parts ) {
        // (person 2026-12-19: "the animation should apply to all layers") a ligament, nerve or vessel near a
        // moving bone goes with it: each point follows the bones nearest to it (as a muscle across two joints)
        if ( SOFT_CARRIED.has( part.def.layer ) && part.mesh ) {
          if ( ! nearMoving( part ) || wait( part ) ) continue;
          const mv = moving || [];
          if ( this._skinBones( part ).some( ( b ) => mv.includes( b.id ) ) ) get( id ).bends.push( { j, M, band: j.band || 0.02 } );
          continue;
        }
        if ( part.def.layer !== 'muscle' ) continue;
        if ( ! this.shortening.has( id ) && ! this.stretched.has( id ) && ! nearMoving( part ) ) continue;
        if ( ! this.shortening.has( id ) && ! this.stretched.has( id ) && wait( part ) ) continue;   // (the acting muscles always)
        const { lo, hi } = this._span( part, j );
        // (2026-12-18) which side of the joint's plane decides only for a muscle that touches no bone on the other
        // side: a short hip rotator lies wholly below the hip's centre yet starts on the pelvis, so it bends too
        const touch = this._touching( id, part ), mv = moving || [];
        const onMoving = [ ...touch ].some( ( b ) => mv.includes( b ) ), onStill = [ ...touch ].some( ( b ) => ! mv.includes( b ) );
        // (person 2026-12-18: "some animations move entire muscle sections that aren't used or affected") only the
        // muscles that act, are stretched, or ride on a moving bone move; the rest stay put whichever side of the
        // joint's plane they lie (the serratus and the pectoralis minor went round with the arm)
        if ( ! onMoving && ! this.shortening.has( id ) && ! this.stretched.has( id ) ) continue;
        if ( hi <= 0 && ! onMoving ) continue;
        if ( lo >= 0 && ! onStill ) whole( id );
        else get( id ).bends.push( { j, M, band: j.band || 0.02 } );
      }
    }
    for ( const c of this.contracts ) get( c.muscle ).contract = { c, t };
    // a muscle across two joints or more (the back's long muscles along the spine, a sheet between the ribs, the
    // trapezius over the clavicle's two joints): each point follows the bones nearest to it (blended), not the cut
    // of one joint plane after another (which tore a broad sheet such as the trapezius)
    for ( const [ id, e ] of plan ) {
      if ( ! e.bends.length ) continue;
      const part = this.v.parts.get( id );
      if ( part && part._skinBones == null && performance.now() - t0 > 50 && ! this.shortening.has( id ) && ! this.stretched.has( id ) ) { plan.delete( id ); this._planLate = true; continue; }   // (next frame)
      if ( ! part || ! this._skinBones( part ).length ) continue;
      e.skin = { bones: this._skinBones( part ), M: new Map() };
      e.M = null; // (the bones' own turns carry it)
      for ( const b of e.skin.bones ) e.skin.M.set( b.id, plan.get( b.id )?.M || null );
    }
    const u = this.motions.length || this.contracts.length ? t : 0;
    for ( const id of this.shortening ) get( id ).k = THICKEN * u;
    for ( const id of this.stretched ) get( id ).k = - THIN * u;
    return plan;
  }

  // a muscle's long axis: through its centre, along the longest side of its box
  _axis( part ) {
    if ( part._motionAxis ) return part._motionAxis;
    const b = part.def.bbox;
    const size = [ 0, 1, 2 ].map( ( i ) => b.max[ i ] - b.min[ i ] );
    const i = size.indexOf( Math.max( ...size ) );
    const d = new THREE.Vector3(); d.setComponent( i, 1 );
    return ( part._motionAxis = { c: new THREE.Vector3( ...part.def.center ), d, half: size[ i ] / 2 } );
  }

  // one resting point of a part to where it is drawn now, before its whole turn (the mesh's matrix)
  _bendPoint( part, e, R0, P ) {
    P.copy( R0 );
    if ( e.k ) {
      // thicker or thinner: out from (or in to) the muscle's long axis, most in its middle
      const ax = this._axis( part );
      const tmp = _v1.copy( R0 ).sub( ax.c );
      const along = tmp.dot( ax.d );
      const u = Math.min( 1, Math.abs( along / ax.half ) );
      // (the ends stay on their bones; 2026-12-18: so does every point that lies on a bone, the broad origins
      // such as the gluteus medius on the ilium: no swelling within 3 mm of a bone, all of it from 20 mm)
      const k = e.k * Math.cos( u * Math.PI / 2 ) ** 1.5 * this._free( part, R0 );
      _v2.copy( tmp ).addScaledVector( ax.d, - along ).multiplyScalar( k );
      // (2026-12-18, the person: neighbouring muscles clipped into each other) a swelling point goes at most a
      // little under half the room to the nearest other muscle (that one may swell towards it too)
      if ( k > 0 ) { const room = this._room( part, R0 ) * 0.45, len = _v2.length(); if ( len > room ) _v2.multiplyScalar( room / len ); }
      P.add( _v2 );
    }
    if ( e.contract ) {
      const { c, t } = e.contract, a = ( c.amount ?? 0.2 ) * t * this._free( part, R0, 0.0025, 0.008 ), F = _v1.set( ...c.fixed ); // (rim on its bones stays: trunk + head/neck threads 2026-12-18)
      const d = _v2.copy( P ).sub( F );
      if ( c.radial ) P.copy( F ).addScaledVector( d, 1 - a );
      else {
        const ax = _v3.set( ...( c.axis || this._axisFrom( part, F ) ) ).normalize();
        P.addScaledVector( ax, - d.dot( ax ) * a );
      }
    }
    if ( e.skin ) {
      const w = this._skinWeights( part, e.skin.bones, R0 );
      _v3.set( 0, 0, 0 );
      for ( const [ i, wi ] of w ) { const M = e.skin.M.get( e.skin.bones[ i ].id ); _v3.addScaledVector( M ? _v1.copy( P ).applyMatrix4( M ) : _v1.copy( P ), wi ); }
      return P.copy( _v3 );
    }
    for ( const { j, M, band } of e.bends ) {
      const w = this._bendW( j, band, R0 );
      if ( w > 0 ) P.lerp( _v3.copy( P ).applyMatrix4( M ), w );
    }
    return P;
  }

  // how far a resting point turns with a joint: 0 before it .. 1 just past it (fully turned just past the joint: the
  // tendons on the top of the foot run close to its level). (perf pass 2: the same for a point on every frame, so it
  // is kept by the point's index while a mesh or a run of lines is bent)
  _bendW( j, band, R0 ) {
    const vx = this._vx;
    let a = null;
    if ( vx?.ix ) {
      const all = vx.ix.bw || ( vx.ix.bw = new Map() );
      a = all.get( j );
      if ( ! a || a.band !== band ) { all.set( j, a = new Float32Array( vx.n ).fill( -1 ) ); a.band = band; a.max = 0; a.left = vx.n; }
      if ( a[ vx.i ] >= 0 ) return a[ vx.i ];
    }
    const s = _v1.set( j.pivot[ 0 ], j.pivot[ 1 ], j.pivot[ 2 ] ).sub( R0 ).negate().dot( _v2.set( j.along[ 0 ], j.along[ 1 ], j.along[ 2 ] ).normalize() );
    const w = smooth( - band, band * 0.2, s );
    if ( a ) { a[ vx.i ] = w; if ( w > a.max ) a.max = w; a.left --; }
    return w;
  }

  // the bones a muscle lies on at rest: one of its points within 4 mm of the bone's surface
  _touching( id, part ) {
    if ( part._touch ) return part._touch;
    const out = new Set(), rest = this.saved.get( id )?.pos || part.mesh?.geometry.getAttribute( 'position' )?.array;
    if ( ! rest ) return out;
    const H = 0.008, hash = new Map();
    for ( let i = 0; i < rest.length; i += 3 ) {
      const key = ( Math.floor( rest[ i ] / H ) + 512 ) * 1048576 + ( Math.floor( rest[ i + 1 ] / H ) + 512 ) * 1024 + ( Math.floor( rest[ i + 2 ] / H ) + 512 );
      let l = hash.get( key ); if ( ! l ) hash.set( key, l = [] );
      l.push( i );
    }
    const b = part.def.bbox, pad = 0.01, R = 0.004;
    for ( const [ bid, q ] of this.v.parts ) {
      if ( ! isBone( q ) || ! q.mesh || ! q.def.bbox ) continue;
      const c = q.def.bbox;
      if ( c.min[ 0 ] > b.max[ 0 ] + pad || c.max[ 0 ] < b.min[ 0 ] - pad || c.min[ 1 ] > b.max[ 1 ] + pad || c.max[ 1 ] < b.min[ 1 ] - pad ||
           c.min[ 2 ] > b.max[ 2 ] + pad || c.max[ 2 ] < b.min[ 2 ] - pad ) continue;
      let hit = false;
      this._bonePointsIn( q, b, R, ( i, x, y, z ) => {
        if ( hit ) return;
        const cx = Math.floor( x / H ), cy = Math.floor( y / H ), cz = Math.floor( z / H );
        for ( let a = - 1; a <= 1 && ! hit; a ++ ) for ( let e = - 1; e <= 1 && ! hit; e ++ ) for ( let d = - 1; d <= 1 && ! hit; d ++ ) {
          const l = hash.get( ( cx + a + 512 ) * 1048576 + ( cy + e + 512 ) * 1024 + ( cz + d + 512 ) );
          if ( l ) for ( const k of l ) { const dx = rest[ k ] - x, dy = rest[ k + 1 ] - y, dz = rest[ k + 2 ] - z; if ( dx * dx + dy * dy + dz * dz < R * R ) { hit = true; break; } }
        }
      } );
      if ( hit ) out.add( bid );
    }
    return ( part._touch = out );
  }

  // the room around a resting point: the distance to the nearest point of another muscle shown, up to 30 mm (cached)
  _room( part, R0 ) {
    if ( ! part._muscleHash ) {
      const H = 0.01, hash = new Map(), b = part.def.bbox, pad = 0.03;
      for ( const [ id, q ] of this.v.parts ) {
        if ( q === part || q.def.layer !== 'muscle' || ! q.mesh || ! q.def.bbox ) continue;
        { const c = q.def.bbox; if ( [ 0, 1, 2 ].some( ( k ) => c.min[ k ] > b.max[ k ] + pad || c.max[ k ] < b.min[ k ] - pad ) ) continue; }   // (perf: far muscles passed by whole)
        const s = this.saved.get( id ), arr = s?.pos || q.mesh.geometry.getAttribute( 'position' )?.array;
        if ( ! arr ) continue;
        for ( let i = 0; i < arr.length; i += 3 ) {
          const x = arr[ i ], y = arr[ i + 1 ], z = arr[ i + 2 ];
          if ( x < b.min[ 0 ] - pad || x > b.max[ 0 ] + pad || y < b.min[ 1 ] - pad || y > b.max[ 1 ] + pad || z < b.min[ 2 ] - pad || z > b.max[ 2 ] + pad ) continue;
          const key = ( Math.floor( x / H ) + 512 ) * 1048576 + ( Math.floor( y / H ) + 512 ) * 1024 + ( Math.floor( z / H ) + 512 );
          let l = hash.get( key ); if ( ! l ) hash.set( key, l = [] );
          l.push( x, y, z );
        }
      }
      part._muscleHash = { H, hash };
      part._roomW = new Map();
    }
    // (perf) a point of the bent mesh is cached by its index, like _free; other points by their place
    const vx = this._vx, ix = vx && this._ix( part, vx );
    if ( ix && ix.r[ vx.i ] >= 0 ) return ix.r[ vx.i ];
    const key = ix ? null : R0.x.toFixed( 5 ) + ',' + R0.y.toFixed( 5 ) + ',' + R0.z.toFixed( 5 );
    let r = key && part._roomW.get( key );
    if ( r != null ) return r;
    const { H, hash } = part._muscleHash, cx = Math.floor( R0.x / H ), cy = Math.floor( R0.y / H ), cz = Math.floor( R0.z / H );
    let m = 0.03 * 0.03;
    for ( let a = - 3; a <= 3; a ++ ) for ( let c = - 3; c <= 3; c ++ ) for ( let d = - 3; d <= 3; d ++ ) {
      const l = hash.get( ( cx + a + 512 ) * 1048576 + ( cy + c + 512 ) * 1024 + ( cz + d + 512 ) );
      if ( l ) for ( let k = 0; k < l.length; k += 3 ) {
        const dx = l[ k ] - R0.x, dy = l[ k + 1 ] - R0.y, dz = l[ k + 2 ] - R0.z, dd = dx * dx + dy * dy + dz * dz;
        if ( dd < m ) m = dd;
      }
    }
    r = Math.sqrt( m );
    if ( ix ) ix.r[ vx.i ] = r; else part._roomW.set( key, r );
    return r;
  }

  // how free a resting point is to swell or thin: 0 on a bone (an attachment) .. 1 from 20 mm away (cached by point)
  _free( part, R0, lo = 0.003, hi = 0.02 ) {   // (a contract, which slides along the muscle, frees its points within 8 mm: a face muscle lies on bone all along)
    if ( ! part._boneHash ) {
      const H = 0.01, hash = new Map(), b = part.def.bbox, pad = 0.025;
      for ( const [ , q ] of this.v.parts ) {
        if ( ! isBone( q ) || ! q.mesh || ! q.def.bbox ) continue;
        { const c = q.def.bbox; if ( [ 0, 1, 2 ].some( ( k ) => c.min[ k ] > b.max[ k ] + pad || c.max[ k ] < b.min[ k ] - pad ) ) continue; }   // (perf: far bones passed by whole)
        this._bonePointsIn( q, b, pad, ( i, x, y, z ) => {
          const key = ( Math.floor( x / H ) + 512 ) * 1048576 + ( Math.floor( y / H ) + 512 ) * 1024 + ( Math.floor( z / H ) + 512 );
          let l = hash.get( key ); if ( ! l ) hash.set( key, l = [] );
          l.push( x, y, z );
        } );
      }
      part._boneHash = { H, hash };
      part._freeW = new Map();
    }
    // (2026-12-18, perf) a point of the mesh being bent: cached by its index (a text key for every point on every
    // frame cost more than the bending itself); other points (the drawn lines) by their place
    const vx = this._vx, ix = vx && this._ix( part, vx );
    if ( ix && ix.d[ vx.i ] >= 0 ) return smooth( lo, hi, ix.d[ vx.i ] );
    const key = ix ? null : R0.x.toFixed( 5 ) + ',' + R0.y.toFixed( 5 ) + ',' + R0.z.toFixed( 5 );
    let f = key && part._freeW.get( key );
    if ( f != null ) return smooth( lo, hi, f );
    const { H, hash } = part._boneHash, cx = Math.floor( R0.x / H ), cy = Math.floor( R0.y / H ), cz = Math.floor( R0.z / H );
    let m = 0.02 * 0.02;
    for ( let a = - 2; a <= 2; a ++ ) for ( let c = - 2; c <= 2; c ++ ) for ( let d = - 2; d <= 2; d ++ ) {
      const l = hash.get( ( cx + a + 512 ) * 1048576 + ( cy + c + 512 ) * 1024 + ( cz + d + 512 ) );
      if ( l ) for ( let k = 0; k < l.length; k += 3 ) {
        const dx = l[ k ] - R0.x, dy = l[ k + 1 ] - R0.y, dz = l[ k + 2 ] - R0.z, dd = dx * dx + dy * dy + dz * dz;
        if ( dd < m ) m = dd;
      }
    }
    f = Math.sqrt( m );   // (cached: the distance to the nearest bone point, up to 20 mm)
    if ( ix ) ix.d[ vx.i ] = f; else part._freeW.set( key, f );
    return smooth( lo, hi, f );
  }

  // the caches by point index of one array of points (a mesh's geometry, a run of drawn lines): the distance to the
  // nearest bone (d, -1: not yet) and the bone weights (w)
  _ix( part, vx ) {
    if ( vx.part === part && vx.ix ) return vx.ix; // (the one in use, found once per mesh or run)
    const all = part._ixs || ( part._ixs = new WeakMap() );
    let ix = all.get( vx.g );
    if ( ! ix ) all.set( vx.g, ix = { d: new Float32Array( vx.n ).fill( -1 ), r: new Float32Array( vx.n ).fill( -1 ), w: new Array( vx.n ), bones: null } );
    return ix;
  }

  // a contract motion without an axis: from the fixed end toward the muscle's centre
  _axisFrom( part, F ) {
    const c = part.def.center;
    return [ c[ 0 ] - F.x, c[ 1 ] - F.y, c[ 2 ] - F.z ];
  }

  // the bones a chain muscle follows: every bone within 3 cm of its box, with points sampled from their meshes
  // a bone's points in 2 cm cells, once per bone (shared by every part): the points of a bone inside a box, without
  // looking at all of them (perf, worst view: every muscle, ligament and nerve near a moving bone looked at every point
  // of every bone near it)
  _bonePointsIn( q, b, pad, fn ) {
    const pos = q.mesh.geometry.getAttribute( 'position' );
    if ( ! pos ) return;
    const a = pos.array, n = pos.count, S = 256;
    // runs of 256 points in the file's own order (which keeps near points together) with each run's box: one quick
    // pass to make, and a box far from the run passes the whole run by
    let C = q._runs;
    if ( ! C || C.g !== q.mesh.geometry ) {
      const box = new Float32Array( Math.ceil( n / S ) * 6 );
      for ( let r = 0; r * S < n; r ++ ) {
        let x0 = Infinity, y0 = Infinity, z0 = Infinity, x1 = - Infinity, y1 = - Infinity, z1 = - Infinity;
        for ( let i = r * S, e = Math.min( n, i + S ); i < e; i ++ ) { const x = a[ i * 3 ], y = a[ i * 3 + 1 ], z = a[ i * 3 + 2 ]; if ( x < x0 ) x0 = x; if ( x > x1 ) x1 = x; if ( y < y0 ) y0 = y; if ( y > y1 ) y1 = y; if ( z < z0 ) z0 = z; if ( z > z1 ) z1 = z; }
        box.set( [ x0, y0, z0, x1, y1, z1 ], r * 6 );
      }
      C = q._runs = { g: q.mesh.geometry, box };
    }
    const lx = b.min[ 0 ] - pad, ly = b.min[ 1 ] - pad, lz = b.min[ 2 ] - pad, hx = b.max[ 0 ] + pad, hy = b.max[ 1 ] + pad, hz = b.max[ 2 ] + pad, B = C.box;
    for ( let r = 0; r * S < n; r ++ ) {
      const o = r * 6;
      if ( B[ o ] > hx || B[ o + 3 ] < lx || B[ o + 1 ] > hy || B[ o + 4 ] < ly || B[ o + 2 ] > hz || B[ o + 5 ] < lz ) continue;
      for ( let i = r * S, e = Math.min( n, i + S ); i < e; i ++ ) {
        const px = a[ i * 3 ], py = a[ i * 3 + 1 ], pz = a[ i * 3 + 2 ];
        if ( px < lx || px > hx || py < ly || py > hy || pz < lz || pz > hz ) continue;
        fn( i, px, py, pz );
      }
    }
  }

  _skinBones( part ) {
    if ( part._skinBones ) return part._skinBones;
    const b = part.def.bbox, pad = 0.03, out = [];
    for ( const [ id, q ] of this.v.parts ) {
      if ( ! isBone( q ) || ! q.mesh || ! q.def.bbox ) continue;
      const c = q.def.bbox;
      if ( c.min[ 0 ] > b.max[ 0 ] + pad || c.max[ 0 ] < b.min[ 0 ] - pad || c.min[ 1 ] > b.max[ 1 ] + pad || c.max[ 1 ] < b.min[ 1 ] - pad ||
           c.min[ 2 ] > b.max[ 2 ] + pad || c.max[ 2 ] < b.min[ 2 ] - pad ) continue;
      // (2026-12-18) the bone's points near the muscle, up to 4000 of them (400 left the rotator cuff nearer the humerus than the scapula it lies on): a coarse sample of the whole bone (96 points
      // over a femur) left an attachment nearer the other bone's sample, so it slid off its own bone
      const pos = q.mesh.geometry.getAttribute( 'position' ), near = [], pts = [];
      if ( ! pos ) continue;
      this._bonePointsIn( q, b, pad, ( i ) => near.push( i ) );
      if ( ! near.length ) continue;
      const step = Math.max( 1, near.length / 4000 );
      for ( let k = 0; k < near.length; k += step ) { const i = near[ Math.floor( k ) ]; pts.push( pos.getX( i ), pos.getY( i ), pos.getZ( i ) ); }
      out.push( { id, pts } );
    }
    return ( part._skinBones = out );
  }

  // a point's weights over those bones: inverse distance to the 4th power, the three nearest (cached by point)
  _skinWeights( part, bones, R0 ) {
    const cache = part._skinW || ( part._skinW = new Map() );
    // (perf: by the point's index while a mesh is bent, see _free)
    const vx = this._vx, ix = vx && this._ix( part, vx );
    if ( ix && ix.bones !== bones ) { ix.bones = bones; ix.w = new Array( vx.n ); }
    if ( ix && ix.w[ vx.i ] ) return ix.w[ vx.i ];
    const key = ix ? null : R0.x.toFixed( 5 ) + ',' + R0.y.toFixed( 5 ) + ',' + R0.z.toFixed( 5 );
    let w = key && cache.get( key );
    if ( w ) return w;
    const ds = this._nearestBones( bones, R0 );
    // a point lying on a bone (within 2.5 mm, as tests/motion_attach.mjs counts it) goes with that bone alone: a
    // tendon pressed between two bones (the rotator cuff under the acromion, over the head of the humerus) was
    // dragged halfway by the other one (arm thread 2026-12-18)
    if ( ds[ 0 ][ 1 ] < 0.0025 ) { w = [ [ ds[ 0 ][ 0 ], 1 ] ]; if ( ix ) ix.w[ vx.i ] = w; else cache.set( key, w ); return w; }
    const raw = ds.map( ( [ i, d ] ) => [ i, 1 / Math.pow( Math.max( d, 0.002 ), 4 ) ] );
    const sum = raw.reduce( ( a, [ , x ] ) => a + x, 0 ) || 1;
    w = raw.map( ( [ i, x ] ) => [ i, x / sum ] );
    if ( ix ) ix.w[ vx.i ] = w; else cache.set( key, w );
    return w;
  }

  // the three nearest bones to a point and their distances, [ [ bone index, metres ] ...], nearest first. (perf, worst
  // view: the nerves' 3000 points each against every point of ten bones took 150 ms a part) each bone's points are
  // put in 2 cm cells once, with each cell's box; a cell (or a whole bone) whose box is farther than the best found
  // so far is passed by, so the answer is the same as looking at every point
  _nearestBones( bones, R0 ) {
    const H = 0.02;
    if ( ! bones._cells ) bones._cells = bones.map( ( b ) => {
      const m = new Map();
      for ( let k = 0; k < b.pts.length; k += 3 ) {
        const key = ( Math.floor( b.pts[ k ] / H ) + 512 ) * 1048576 + ( Math.floor( b.pts[ k + 1 ] / H ) + 512 ) * 1024 + ( Math.floor( b.pts[ k + 2 ] / H ) + 512 );
        let c = m.get( key ); if ( ! c ) m.set( key, c = { lo: [ Infinity, Infinity, Infinity ], hi: [ - Infinity, - Infinity, - Infinity ], k: [] } );
        c.k.push( k ); for ( let q = 0; q < 3; q ++ ) { c.lo[ q ] = Math.min( c.lo[ q ], b.pts[ k + q ] ); c.hi[ q ] = Math.max( c.hi[ q ], b.pts[ k + q ] ); }
      }
      const cells = [ ...m.values() ], lo = [ Infinity, Infinity, Infinity ], hi = [ - Infinity, - Infinity, - Infinity ];
      for ( const c of cells ) for ( let q = 0; q < 3; q ++ ) { lo[ q ] = Math.min( lo[ q ], c.lo[ q ] ); hi[ q ] = Math.max( hi[ q ], c.hi[ q ] ); }
      return { cells, lo, hi };
    } );
    const x = R0.x, y = R0.y, z = R0.z;
    const boxD = ( lo, hi ) => { const dx = Math.max( lo[ 0 ] - x, 0, x - hi[ 0 ] ), dy = Math.max( lo[ 1 ] - y, 0, y - hi[ 1 ] ), dz = Math.max( lo[ 2 ] - z, 0, z - hi[ 2 ] ); return dx * dx + dy * dy + dz * dz; };
    const order = bones._cells.map( ( c, i ) => [ i, boxD( c.lo, c.hi ) ] ).sort( ( a, b ) => a[ 1 ] - b[ 1 ] );
    const found = [];   // [ bone index, squared distance ], the nearest three so far
    for ( const [ bi, lb ] of order ) {
      if ( found.length === 3 && lb >= found[ 2 ][ 1 ] ) break;
      const cap = found.length === 3 ? found[ 2 ][ 1 ] : Infinity, pts = bones[ bi ].pts;
      const cs = bones._cells[ bi ].cells.map( ( c ) => [ c, boxD( c.lo, c.hi ) ] ).filter( ( [ , d ] ) => d < cap ).sort( ( a, b ) => a[ 1 ] - b[ 1 ] );
      let m = cap;
      for ( const [ c, d ] of cs ) {
        if ( d >= m ) break;
        for ( const k of c.k ) { const dx = pts[ k ] - x, dy = pts[ k + 1 ] - y, dz = pts[ k + 2 ] - z, dd = dx * dx + dy * dy + dz * dz; if ( dd < m ) m = dd; }
      }
      if ( m < cap ) { found.push( [ bi, m ] ); found.sort( ( a, b ) => a[ 1 ] - b[ 1 ] ); if ( found.length > 3 ) found.pop(); }
    }
    return found.map( ( [ i, d ] ) => [ i, Math.sqrt( d ) ] );
  }

  // t: 0 rest .. 1 the full action
  set( t ) {
    this.t = t;
    const v = this.v;
    const plan = this._plan( t );
    if ( t > 0 && ! this._corr && ! this._planLate ) this._settle();   // (once every part has been looked at)
    for ( const id of this.plan.keys() ) if ( ! plan.has( id ) ) this._reset( id );
    this.plan = plan;
    // (perf rule, worst view: the first pose works out every point's weights, up to a second for the biceps with every
    // layer on) past 60 ms the rest of the bending waits for the next frame (or a moment later when nothing plays);
    // the weights already found are kept, so each frame gets further and later frames are quick
    const t0 = performance.now();
    let late = false;
    clearTimeout( this._catch );
    for ( const [ id, e ] of plan ) {
      const part = v.parts.get( id );
      if ( ! part?.mesh ) continue;
      if ( e.M ) part.mesh.matrix.copy( e.M ); else part.mesh.matrix.identity();
      part.hullMesh.matrix.copy( part.mesh.matrix );
      part.mesh.matrixWorldNeedsUpdate = part.hullMesh.matrixWorldNeedsUpdate = true;
      if ( e.bends.length || e.k || e.contract || ( t > 0 && this._corr?.has( id ) ) ) {
        if ( ! late && performance.now() - t0 > 60 ) late = true;
        if ( late ) continue;
        this._bendMesh( id, part, e );
      }
      else this._restoreMesh( id );
    }
    // the lines drawn on the parts go along (js/inner-lines.js: no offset of their own for these)
    v._motionParts = new Set( plan.keys() );
    v._motionRelines = () => { if ( this.plan === plan ) { this._lines( plan ); v.requestRender?.( true ); } };
    this._lines( plan );
    this.look();
    this._late = late || this._planLate;   // (more to come on the next frame: the checks wait for it)
    if ( this._late && ! this._dead ) this._catch = setTimeout( () => { if ( ! this._dead && this.plan === plan ) { this.set( this.t ); this.v.requestRender?.( true ); } }, 16 );
  }

  // the options: highlight the affected muscles; show only them (and the bones)
  look() {
    const v = this.v;
    const tints = new Map();
    if ( this.highlight ) {
      // (in steps of a tenth: a handful of tones, not a new one every frame)
      const k = Math.round( smooth( 0, 0.6, this.t ) * 10 ) / 10;
      for ( const id of this.shortening ) tints.set( id, mixHex( REST_COLOUR, SHORT_COLOUR, 0.35 + 0.65 * k ) );
      for ( const id of this.stretched ) tints.set( id, mixHex( REST_COLOUR, LONG_COLOUR, 0.35 + 0.65 * k ) );
    }
    if ( tints.size || this._tinted ) v.setTints?.( tints.size ? tints : null );
    this._tinted = tints.size > 0;
    const only = this.only ? this.affected : null;
    const key = only ? [ ...only ].sort().join() : '';
    if ( key !== ( this._onlyKey || '' ) ) {
      this._onlyKey = key;
      v._motionOnly = only;
      v.applyVisibility?.();
    }
    v.requestRender?.( true );
  }

  _bendMesh( id, part, e ) {
    const g = part.mesh.geometry;
    let s = this.saved.get( id );
    if ( ! s || s.g !== g ) {
      s = { g, pos: g.getAttribute( 'position' ).array.slice(), nrm: g.getAttribute( 'normal' )?.array.slice() };
      this.saved.set( id, s );
      ( this.v._motionRest ||= new Map() ).set( g, s ); // (js/inner-lines.js finds lines on the resting shape)
    }
    const pos = g.getAttribute( 'position' ), nrm = g.getAttribute( 'normal' );
    const R0 = new THREE.Vector3(), P = new THREE.Vector3(), N = new THREE.Vector3(), Q = new THREE.Vector3();
    const nr = new THREE.Matrix3();
    const vx = this._vx = { g, n: pos.count, i: 0, part: null, ix: null };
    vx.ix = this._ix( part, vx ); vx.part = part;
    const c0 = this._corr?.get( id ), corr = c0 && c0.g === g ? c0.c : null;
    // (perf pass 2) a muscle that only lies across a joint's plane, none of its points past it (the face's muscles
    // for the jaw's joint: 100 of them, all still): nothing to bend, once its weights are known
    // (and one that follows bones none of which turns in this motion: the face's muscles over the still skull)
    if ( ! corr && ! e.k && ! e.contract && e.skin && e.skin.bones.every( ( b ) => ! e.skin.M.get( b.id ) ) ) {
      this._vx = null;
      if ( s.bent ) { pos.array.set( s.pos ); pos.needsUpdate = true; if ( nrm && s.nrm ) { nrm.array.set( s.nrm ); nrm.needsUpdate = true; } s.bent = false; g.userData.bent = false; }
      return;
    }
    if ( ! corr && ! e.k && ! e.contract && ! e.skin && e.bends.length && e.bends.every( ( b ) => { const a = vx.ix.bw?.get( b.j ); return a && a.left <= 0 && a.max === 0; } ) ) {
      this._vx = null;
      if ( s.bent ) { pos.array.set( s.pos ); pos.needsUpdate = true; if ( nrm && s.nrm ) { nrm.array.set( s.nrm ); nrm.needsUpdate = true; } s.bent = false; g.userData.bent = false; }
      return;
    }
    s.bent = true;
    for ( let i = 0; i < pos.count; i ++ ) {
      vx.i = i;
      R0.fromArray( s.pos, i * 3 );
      this._bendPoint( part, e, R0, P );
      if ( corr && corr[ i * 3 ] + corr[ i * 3 + 1 ] + corr[ i * 3 + 2 ] !== 0 ) { P.x += corr[ i * 3 ] * this.t; P.y += corr[ i * 3 + 1 ] * this.t; P.z += corr[ i * 3 + 2 ] * this.t; }
      pos.setXYZ( i, P.x, P.y, P.z );
      if ( nrm && s.nrm ) {
        N.fromArray( s.nrm, i * 3 );
        if ( e.skin ) {   // (the normal follows the nearest bone's turn)
          const w = this._skinWeights( part, e.skin.bones, R0 ), M = e.skin.M.get( e.skin.bones[ w[ 0 ][ 0 ] ].id );
          if ( M ) { nr.setFromMatrix4( M ); N.applyMatrix3( nr ).normalize(); }
        } else for ( const b of e.bends ) {
          const w = this._bendW( b.j, b.band, R0 );
          if ( w > 0 ) { Q.copy( N ).applyMatrix3( b.nr || ( b.nr = new THREE.Matrix3().setFromMatrix4( b.M ) ) ); N.lerp( Q, w ).normalize(); }
        }
        nrm.setXYZ( i, N.x, N.y, N.z );
      }
    }
    this._vx = null;
    pos.needsUpdate = true;
    if ( nrm ) nrm.needsUpdate = true;
    g.userData.restPos = s.pos; g.userData.bent = true;   // (the landmarks follow: js/follow.js)
    // (perf: the bounds a few times a second, not on every frame; the mesh is not culled while it is bent)
    const now = performance.now();
    if ( ! s.boundsAt || now - s.boundsAt > 250 ) { s.boundsAt = now; g.computeBoundingSphere(); }
    part.mesh.frustumCulled = false;
  }

  _restoreMesh( id ) {
    const s = this.saved.get( id );
    // (2026-12-18) the geometry that was bent, whether or not it is still on screen: the first Play turns the view
    // in, the detailed level replaces the light one mid-motion, and the light one stayed bent (seen on zooming out)
    if ( s?.g?.getAttribute( 'position' ) ) {
      const g = s.g;
      g.getAttribute( 'position' ).array.set( s.pos ); g.getAttribute( 'position' ).needsUpdate = true; g.userData.bent = false;
      if ( s.nrm ) { g.getAttribute( 'normal' ).array.set( s.nrm ); g.getAttribute( 'normal' ).needsUpdate = true; }
      g.computeBoundingSphere();
    }
    if ( s?.g ) this.v._motionRest?.delete( s.g );
    const m = this.v.parts.get( id )?.mesh;
    if ( m ) m.frustumCulled = true;
    this.saved.delete( id );
  }

  // (person 2026-12-18: "the newly added muscles are clipping each other") once per motion: the pose at the full
  // action is worked out, and every point of a moved muscle that ends inside a neighbouring muscle (and was not
  // inside it at rest) gets a push back out along that muscle's surface normal, spread over the points around it;
  // each frame adds that push times t. Kept per geometry (a new level of detail works it out again).
  * _settleGen() {
    const v = this.v, plan = this._plan( 1 ), H = 0.008, R = 0.016;
    const corr = new Map();
    const rest = ( id, q ) => this.saved.get( id )?.pos || q.mesh.geometry.getAttribute( 'position' ).array;
    const restN = ( id, q ) => this.saved.get( id )?.nrm || q.mesh.geometry.getAttribute( 'normal' )?.array;
    const box = ( q, pad ) => { const b = q.def.bbox; return b && { min: b.min.map( ( x ) => x - pad ), max: b.max.map( ( x ) => x + pad ) }; };
    const over = ( a, b ) => a && b && [ 0, 1, 2 ].every( ( k ) => a.min[ k ] < b.max[ k ] && b.min[ k ] < a.max[ k ] );
    const moved = [ ...plan ].filter( ( [ id ] ) => v.parts.get( id )?.mesh && v.parts.get( id ).def.layer === 'muscle' );
    if ( ! moved.length ) { this._corr = corr; return; }
    const movedBoxes = moved.map( ( [ id ] ) => box( v.parts.get( id ), 0.03 ) );
    // (person 2026-12-19: "muscles are still clipping through bones") the bones near them are obstacles too
    const near = [ ...v.parts ].filter( ( [ id, q ] ) => ( q.def.layer === 'muscle' || isBone( q ) ) && q.mesh && q.mesh.visible !== false && q.def.bbox && ( plan.has( id ) || movedBoxes.some( ( b ) => over( b, box( q, 0 ) ) ) ) );
    // every near muscle at the full action (points and normals) and at rest
    const P = new THREE.Vector3(), R0 = new THREE.Vector3(), all = [];
    for ( const [ id, q ] of near ) {
      const r = rest( id, q ), e = plan.get( id ), n = r.length / 3, out = new Float32Array( r.length );
      if ( e ) {
        this._vx = { g: q.mesh.geometry, n, i: 0 };
        for ( let i = 0; i < n; i ++ ) { this._vx.i = i; R0.fromArray( r, i * 3 ); this._bendPoint( q, e, R0, P ); if ( e.M ) P.applyMatrix4( e.M ); P.toArray( out, i * 3 ); }
        this._vx = null;
      } else out.set( r );
      let nrm = restN( id, q );
      if ( e && q.mesh.geometry.index ) { const tg = new THREE.BufferGeometry(); tg.setAttribute( 'position', new THREE.BufferAttribute( out, 3 ) ); tg.setIndex( q.mesh.geometry.index ); tg.computeVertexNormals(); nrm = tg.getAttribute( 'normal' ).array; }
      // (parts that move as one block with the same turn, or stay still together, cannot go into each other: skipped)
      const sig = ! e ? 'still' : ( ! e.bends.length && ! e.k && ! e.contract && ! e.skin && e.M ) ? 'M' + Array.from( e.M.elements, ( x ) => x.toFixed( 4 ) ).join() : 'own' + id;
      all.push( { id, q, e, p: out, n: nrm, r, rn: restN( id, q ), sig, bone: isBone( q ), mv: !! e && ! isBone( q ) } );
      yield;
    }
    // who can meet whom: a part with another way of moving whose box (posed) comes within 16 mm
    const pbox = all.map( ( a ) => { const mn = [ 1e9, 1e9, 1e9 ], mx = [ - 1e9, - 1e9, - 1e9 ]; for ( let i = 0; i < a.p.length; i += 3 ) for ( let k = 0; k < 3; k ++ ) { mn[ k ] = Math.min( mn[ k ], a.p[ i + k ] ); mx[ k ] = Math.max( mx[ k ], a.p[ i + k ] ); } return { min: mn.map( ( x ) => x - R ), max: mx.map( ( x ) => x + R ) }; } );
    const partners = all.map( ( a, ai ) => all.map( ( o, oi ) => oi ).filter( ( oi ) => oi !== ai && all[ oi ].sig !== a.sig && ( a.mv || all[ oi ].mv ) && over( pbox[ ai ], pbox[ oi ] ) ) );
    const meets = partners.map( ( l ) => l.length > 0 );
    const inBox = ( bx, x, y, z ) => x > bx.min[ 0 ] && x < bx.max[ 0 ] && y > bx.min[ 1 ] && y < bx.max[ 1 ] && z > bx.min[ 2 ] && z < bx.max[ 2 ];
    const hashOf = ( key ) => { const h = new Map(); all.forEach( ( a, ai ) => { if ( ! meets[ ai ] ) return; const arr = a[ key ]; for ( let i = 0; i < arr.length; i += 3 ) { const k = ( Math.floor( arr[ i ] / H ) + 512 ) * 1048576 + ( Math.floor( arr[ i + 1 ] / H ) + 512 ) * 1024 + ( Math.floor( arr[ i + 2 ] / H ) + 512 ); let l = h.get( k ); if ( ! l ) h.set( k, l = [] ); l.push( ai, i ); } } ); return h; };
    // the depth of a point inside the nearest other muscle (along that muscle's normal there; 0: outside or none near)
    const depthIn = ( h, key, nkey, self, x, y, z ) => {
      const cx = Math.floor( x / H ), cy = Math.floor( y / H ), cz = Math.floor( z / H );
      let bd = R * R, ba = - 1, bi = 0;
      for ( let a = - 2; a <= 2; a ++ ) for ( let c = - 2; c <= 2; c ++ ) for ( let d = - 2; d <= 2; d ++ ) {
        const l = h.get( ( cx + a + 512 ) * 1048576 + ( cy + c + 512 ) * 1024 + ( cz + d + 512 ) );
        if ( l ) for ( let j = 0; j < l.length; j += 2 ) { if ( l[ j ] === self || all[ l[ j ] ].sig === all[ self ].sig ) continue; const o = all[ l[ j ] ][ key ], q = l[ j + 1 ], dx = o[ q ] - x, dy = o[ q + 1 ] - y, dz = o[ q + 2 ] - z, dd = dx * dx + dy * dy + dz * dz; if ( dd < bd ) { bd = dd; ba = l[ j ]; bi = q; } }
      }
      if ( ba < 0 || ! all[ ba ][ nkey ] ) return null;
      const o = all[ ba ][ key ], nn = all[ ba ][ nkey ];
      return { d: - ( ( x - o[ bi ] ) * nn[ bi ] + ( y - o[ bi + 1 ] ) * nn[ bi + 1 ] + ( z - o[ bi + 2 ] ) * nn[ bi + 2 ] ), a: ba, i: bi };
    };
    let hr = null;
    const inv = new THREE.Matrix3(), V = new THREE.Vector3();
    const C = all.map( ( a ) => a.mv ? new Float32Array( a.p.length ) : null ), base = all.map( ( a ) => a.p.slice() );
    let D = null;
    const push = ( ai, i, nx, ny, nz, k ) => { const c = D[ ai ]; if ( k * k > c[ i ] ** 2 + c[ i + 1 ] ** 2 + c[ i + 2 ] ** 2 ) { c[ i ] = nx * k; c[ i + 1 ] = ny * k; c[ i + 2 ] = nz * k; } };
    // (three rounds: a muscle pushed out of one neighbour may end in another)
    for ( let round = 0; round < 3; round ++ ) {
    if ( round ) all.forEach( ( a, ai ) => { if ( ! C[ ai ] ) return; for ( let i = 0; i < a.p.length; i ++ ) a.p[ i ] = base[ ai ][ i ] + C[ ai ][ i ];
      if ( a.q.mesh.geometry.index ) { const tg = new THREE.BufferGeometry(); tg.setAttribute( 'position', new THREE.BufferAttribute( a.p, 3 ) ); tg.setIndex( a.q.mesh.geometry.index ); tg.computeVertexNormals(); a.n = tg.getAttribute( 'normal' ).array; } } );
    const hp = hashOf( 'p' );
    D = all.map( ( a ) => a.mv ? new Float32Array( a.p.length ) : null );
    
    const wasIn = ( ai, i ) => { hr ||= hashOf( 'r' ); const a = all[ ai ], h0 = depthIn( hr, 'r', 'rn', ai, a.r[ i ], a.r[ i + 1 ], a.r[ i + 2 ] ); return h0 && h0.d > 0.001; };
    for ( let ai = 0; ai < all.length; ai ++ ) {
      const a = all[ ai ];
      if ( ! meets[ ai ] ) continue;
      yield;
      const pl = partners[ ai ].map( ( oi ) => pbox[ oi ] );
      for ( let i = 0; i < a.p.length; i += 3 ) {
        if ( ! pl.some( ( bx ) => inBox( bx, a.p[ i ], a.p[ i + 1 ], a.p[ i + 2 ] ) ) ) continue;
        const h = depthIn( hp, 'p', 'n', ai, a.p[ i ], a.p[ i + 1 ], a.p[ i + 2 ] );
        if ( ! h || h.d < 0.001 || wasIn( ai, i ) ) continue;   // (inside at rest too: the models already touch there)
        const o = all[ h.a ], k = h.d + 0.0005;
        if ( a.mv && o.mv ) push( ai, i, o.n[ h.i ], o.n[ h.i + 1 ], o.n[ h.i + 2 ], k * 0.5 );   // (two moving muscles: each gives way half)
        else if ( a.mv ) push( ai, i, o.n[ h.i ], o.n[ h.i + 1 ], o.n[ h.i + 2 ], k );   // (a moving muscle inside a still one or a bone: it comes out)
        else if ( o.mv ) push( h.a, h.i, - o.n[ h.i ], - o.n[ h.i + 1 ], - o.n[ h.i + 2 ], k );   // (a still muscle or a bone inside a moving muscle: the moving surface steps back past it)
      }
    }
    for ( let ai = 0; ai < all.length; ai ++ ) {
      const a = all[ ai ], c = D[ ai ]; if ( ! c || ! c.some( ( x ) => x !== 0 ) ) continue;
      yield;
      const n = c.length / 3;
      // spread over the points around (three rings, fading), so the push is a smooth dent, not a spike
      const idx = a.q.mesh.geometry.index?.array;
      if ( idx ) for ( let pass = 0; pass < 3; pass ++ ) {
        const sum = new Float32Array( c.length ), cnt = new Uint16Array( n );
        for ( let f = 0; f < idx.length; f += 3 ) for ( let s = 0; s < 3; s ++ ) {
          const i = idx[ f + s ], j = idx[ f + ( s + 1 ) % 3 ];
          sum[ i * 3 ] += c[ j * 3 ]; sum[ i * 3 + 1 ] += c[ j * 3 + 1 ]; sum[ i * 3 + 2 ] += c[ j * 3 + 2 ]; cnt[ i ] ++;
          sum[ j * 3 ] += c[ i * 3 ]; sum[ j * 3 + 1 ] += c[ i * 3 + 1 ]; sum[ j * 3 + 2 ] += c[ i * 3 + 2 ]; cnt[ j ] ++;
        }
        for ( let i = 0; i < n; i ++ ) {
          if ( ! cnt[ i ] ) continue;
          const mx = sum[ i * 3 ] / cnt[ i ] * 0.7, my = sum[ i * 3 + 1 ] / cnt[ i ] * 0.7, mz = sum[ i * 3 + 2 ] / cnt[ i ] * 0.7;
          if ( mx * mx + my * my + mz * mz > c[ i * 3 ] ** 2 + c[ i * 3 + 1 ] ** 2 + c[ i * 3 + 2 ] ** 2 ) { c[ i * 3 ] = mx; c[ i * 3 + 1 ] = my; c[ i * 3 + 2 ] = mz; }
        }
      }
      for ( let i = 0; i < c.length; i ++ ) C[ ai ][ i ] += c[ i ];
    }
    }
    for ( let ai = 0; ai < all.length; ai ++ ) {
      const a = all[ ai ], c = C[ ai ]; if ( ! c || ! c.some( ( x ) => x !== 0 ) ) continue;
      yield;
      const n = c.length / 3;
      // (a point on a bone stays on it: no push within 3 mm of a bone, all of it from 12 mm; the attachments hold)
      this._vx = { g: a.q.mesh.geometry, n, i: 0 };
      for ( let i = 0; i < n; i ++ ) { if ( c[ i * 3 ] === 0 && c[ i * 3 + 1 ] === 0 && c[ i * 3 + 2 ] === 0 ) continue; this._vx.i = i; const f = this._free( a.q, R0.fromArray( a.r, i * 3 ), 0.003, 0.012 ); c[ i * 3 ] *= f; c[ i * 3 + 1 ] *= f; c[ i * 3 + 2 ] *= f; }
      this._vx = null;
      // (the push is worked out where the muscle is drawn; a whole turn (the mesh's matrix) comes after it)
      if ( a.e.M ) { inv.setFromMatrix4( a.e.M ).invert(); for ( let i = 0; i < n; i ++ ) { V.fromArray( c, i * 3 ).applyMatrix3( inv ); V.toArray( c, i * 3 ); } }
      corr.set( a.id, { g: a.q.mesh.geometry, c } );
    }
    this._corr = corr;
  }

  // (perf rule: no long task in the worst view; the lag thread asks for <200 ms) the work above runs in slices of
  // about 12 ms between frames; until it is done the motion plays without the push, then the push comes in
  _settle() {
    if ( this._job ) return;
    const job = this._job = this._settleGen();
    const run = () => {
      if ( this._job !== job ) return;
      const end = performance.now() + 12;
      let r;
      do r = job.next(); while ( ! r.done && performance.now() < end );
      if ( ! r.done ) { this._timer = setTimeout( run, 0 ); return; }
      this._job = null;
      if ( this._dead ) return;
      if ( this.t > 0 ) { this.set( this.t ); this.v.requestRender?.( true ); }
    };
    this._timer = setTimeout( run, 0 );
  }

  // another level of detail came on screen: every bent geometry back to rest, then this pose again on the new one
  relevel() {
    for ( const id of [ ...this.saved.keys() ] ) this._restoreMesh( id );
    this._linesBack();
    for ( const id of this.plan.keys() ) { const part = this.v.parts.get( id ); if ( part ) part._skinBones = part._skinW = part._boneHash = part._freeW = part._touch = part._ixs = part._muscleHash = part._roomW = null; }
    this.plan = new Map();
    this._corr = null; this._job = null;
    this.set( this.t );
  }

  _reset( id ) {
    const part = this.v.parts.get( id );
    this._restoreMesh( id );
    if ( part?.mesh ) { part.mesh.matrix.identity(); part.hullMesh.matrix.identity(); part.mesh.matrixWorldNeedsUpdate = part.hullMesh.matrixWorldNeedsUpdate = true; }
  }

  // the crease and named lines of the moved parts: each end point moved as the surface under it
  _lines( plan ) {
    const L = this.v.innerLines;
    if ( ! L ) return;
    for ( const mesh of [ L.mesh, L.namedMesh ] ) {
      const g = mesh?.geometry, A = g?.getAttribute( 'aA' ), B = g?.getAttribute( 'aB' ), S = g?.getAttribute( 'aPart' );
      if ( ! A || ! B || ! S ) continue;
      let rest = this.lineRest.get( g );
      if ( ! rest ) {
        // each part's lines lie one after the other in the buffers (js/inner-lines.js merge)
        rest = { runs: new Map(), saved: new Map() };
        const s = S.array;
        for ( let i = 0; i < s.length; ) { let k = i; while ( k < s.length && s[ k ] === s[ i ] ) k ++; rest.runs.set( s[ i ], [ i, k - i ] ); i = k; }
        this.lineRest.set( g, rest );
      }
      const P = new THREE.Vector3(), R0 = new THREE.Vector3();
      for ( const [ id, e ] of plan ) {
        const slot = L.slot.get( id ), run = rest.runs.get( slot ), part = this.v.parts.get( id );
        if ( ! run || ! part ) continue;
        const [ start, n ] = run;
        if ( ! rest.saved.has( slot ) ) rest.saved.set( slot, [ A.array.slice( start * 3, ( start + n ) * 3 ), B.array.slice( start * 3, ( start + n ) * 3 ) ] );
        const [ a0, b0 ] = rest.saved.get( slot );
        for ( const [ src, dst ] of [ [ a0, A ], [ b0, B ] ] ) {
          // (perf: the end points' weights cached by index, as a mesh's points; src is this run's own resting copy)
          const vx = this._vx = { g: src, n, i: 0, part: null, ix: null };
          vx.ix = this._ix( part, vx ); vx.part = part;
          for ( let i = 0; i < n; i ++ ) {
            vx.i = i;
            R0.fromArray( src, i * 3 );
            this._bendPoint( part, e, R0, P );
            if ( e.M ) P.applyMatrix4( e.M );
            const o = ( start + i ) * 3;
            dst.array[ o ] = P.x; dst.array[ o + 1 ] = P.y; dst.array[ o + 2 ] = P.z;
          }
          this._vx = null;
          dst.addUpdateRange( start * 3, n * 3 );
          dst.needsUpdate = true;
        }
      }
    }
  }

  _linesBack() {
    for ( const [ g, rest ] of this.lineRest ) {
      const A = g.getAttribute( 'aA' ), B = g.getAttribute( 'aB' );
      if ( ! A || ! B ) continue;
      for ( const [ slot, [ a0, b0 ] ] of rest.saved ) {
        const [ start, n ] = rest.runs.get( slot );
        A.array.set( a0, start * 3 ); B.array.set( b0, start * 3 );
        A.addUpdateRange( start * 3, n * 3 ); B.addUpdateRange( start * 3, n * 3 );
      }
      A.needsUpdate = B.needsUpdate = true;
    }
    this.lineRest.clear();
  }

  stop() {
    this._dead = true; this._job = null; clearTimeout( this._timer ); clearTimeout( this._catch );
    for ( const id of this.plan.keys() ) this._reset( id );
    for ( const id of [ ...this.saved.keys() ] ) this._restoreMesh( id );
    this._linesBack();
    this.plan = new Map();
    this.v._motionParts = null;
    this.v._motionRelines = null;
    // (the colours put back: none, then whatever the Relations tab paints)
    if ( this._tinted ) { this.v.setTints?.( null ); this._tinted = false; window.skullApp?.relations?.sync?.(); }
    if ( this.v._motionOnly ) { this.v._motionOnly = null; this._onlyKey = ''; this.v.applyVisibility?.(); }
    this.v.requestRender?.( true );
  }
}
