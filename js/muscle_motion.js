// Muscle motion (soft tissue, 2026-12-17): a muscle's action played on the model. The bones past the
// joint turn about the joint's axis; the muscles that cross the joint bend with them (each point turns by
// a weight that runs from 0 before the joint to 1 past it); the muscles that do the action (the acting one
// and the others with the same action) shorten and thicken, and the muscles with the opposite action are
// stretched thinner. Options: highlight them (the shortening ones a deeper red, the stretched ones paler)
// and show only them (with the bones). The drawn lines on the parts (js/inner-lines.js) move the same way.
// Data: content/<pack>/motions.json (tools/muscles/build_motions.py):
//   joints:   { id: { pivot: [x,y,z], axis, along (towards the moving side), band, order (0: furthest out) } }
//   motions:  { id: { joint, axis, from, to (degrees about the axis: the muscle at rest length, fully
//               shortened), moving: [bones that turn whole], opposite: motion id, name: { vi, en } } }
//   muscles:  { muscle part id: [ motion ids ] }
// Nothing is saved: stop() puts every point, matrix, colour and hidden part back as it was.
import * as THREE from 'three';

const smooth = ( a, b, x ) => { const t = Math.min( 1, Math.max( 0, ( x - a ) / ( b - a ) ) ); return t * t * ( 3 - 2 * t ); };
// (2026-12-18, the person: contracting and stretching must be obvious) shortening: a strong red; stretched:
// amber (not blue: blue is the selection's outline). The colour grows with the action, from the muscle's own red
// at rest, and arrows at each end of an affected muscle point in (it shortens) or out (it is stretched).
export const SHORT_COLOUR = '#D4231B', LONG_COLOUR = '#F0A92E';
const REST_COLOUR = '#C9675C';
const THICKEN = 0.3, THIN = 0.16; // at the full action, a share of each point's distance from the muscle's long axis
const mixHex = ( a, b, k ) => '#' + new THREE.Color( a ).lerp( new THREE.Color( b ), k ).getHexString();
const ARROW_GEO = new THREE.ConeGeometry( 0.5, 1, 14 ).translate( 0, 0.5, 0 ); // a unit cone, tip at +Y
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
    const p = new THREE.Vector3( ...j.pivot ), axis = new THREE.Vector3( ...( m.axis || j.axis ) ).normalize();
    const deg = ( m.from ?? 0 ) + ( ( m.to ?? 0 ) - ( m.from ?? 0 ) ) * t;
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
    const get = ( id ) => plan.get( id ) || plan.set( id, { M: null, bends: [], k: 0 } ).get( id );
    for ( const m of this.motions ) {
      const j = this.data.joints[ m.joint ];
      const M = this._turn( m, t );
      const whole = ( id ) => { const e = get( id ); e.M = e.M ? M.clone().multiply( e.M ) : M; };
      for ( const id of m.moving || [] ) if ( this.v.parts.has( id ) ) whole( id );
      for ( const [ id, part ] of this.v.parts ) {
        if ( part.def.layer !== 'muscle' ) continue;
        const { lo, hi } = this._span( part, j );
        if ( hi <= 0 ) continue;
        if ( lo >= 0 ) whole( id );
        else get( id ).bends.push( { j, M, band: j.band || 0.02 } );
      }
    }
    for ( const c of this.contracts ) get( c.muscle ).contract = { c, t };
    // a muscle across three joints or more (the back's long muscles along the spine, a sheet between the ribs): each
    // point follows the bones nearest to it (blended), not the cut of one joint plane after another
    for ( const [ id, e ] of plan ) {
      if ( new Set( e.bends.map( ( b ) => b.j ) ).size < 3 ) continue;
      const part = this.v.parts.get( id );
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
      const k = e.k * Math.cos( u * Math.PI / 2 ) ** 2;
      P.addScaledVector( _v2.copy( tmp ).addScaledVector( ax.d, - along ), k );
    }
    if ( e.contract ) {
      const { c, t } = e.contract, F = _v1.set( ...c.fixed ), a = ( c.amount ?? 0.2 ) * t;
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
      const s = _v1.set( ...j.pivot ).sub( R0 ).negate().dot( _v2.set( ...j.along ).normalize() );
      const w = smooth( - band, band * 0.2, s ); // (fully turned just past the joint: the tendons on the top of the foot run close to its level)
      if ( w > 0 ) P.lerp( _v3.copy( P ).applyMatrix4( M ), w );
    }
    return P;
  }

  // a contract motion without an axis: from the fixed end toward the muscle's centre
  _axisFrom( part, F ) {
    const c = part.def.center;
    return [ c[ 0 ] - F.x, c[ 1 ] - F.y, c[ 2 ] - F.z ];
  }

  // the bones a chain muscle follows: every bone within 3 cm of its box, with points sampled from their meshes
  _skinBones( part ) {
    if ( part._skinBones ) return part._skinBones;
    const b = part.def.bbox, pad = 0.03, out = [];
    for ( const [ id, q ] of this.v.parts ) {
      if ( q.def.layer && q.def.layer !== 'bone' ) continue;
      if ( ( q.def.class && q.def.class !== 'bone' ) || ! q.mesh || ! q.def.bbox ) continue;
      const c = q.def.bbox;
      if ( c.min[ 0 ] > b.max[ 0 ] + pad || c.max[ 0 ] < b.min[ 0 ] - pad || c.min[ 1 ] > b.max[ 1 ] + pad || c.max[ 1 ] < b.min[ 1 ] - pad ||
           c.min[ 2 ] > b.max[ 2 ] + pad || c.max[ 2 ] < b.min[ 2 ] - pad ) continue;
      const pos = q.mesh.geometry.getAttribute( 'position' ), step = Math.max( 1, Math.floor( pos.count / 96 ) ), pts = [];
      for ( let i = 0; i < pos.count; i += step ) pts.push( pos.getX( i ), pos.getY( i ), pos.getZ( i ) );
      out.push( { id, pts } );
    }
    return ( part._skinBones = out );
  }

  // a point's weights over those bones: inverse distance to the 4th power, the three nearest (cached by point)
  _skinWeights( part, bones, R0 ) {
    const cache = part._skinW || ( part._skinW = new Map() );
    const key = R0.x.toFixed( 5 ) + ',' + R0.y.toFixed( 5 ) + ',' + R0.z.toFixed( 5 );
    let w = cache.get( key );
    if ( w ) return w;
    const ds = bones.map( ( b, i ) => {
      let m = Infinity;
      for ( let k = 0; k < b.pts.length; k += 3 ) {
        const dx = b.pts[ k ] - R0.x, dy = b.pts[ k + 1 ] - R0.y, dz = b.pts[ k + 2 ] - R0.z;
        const d = dx * dx + dy * dy + dz * dz;
        if ( d < m ) m = d;
      }
      return [ i, Math.sqrt( m ) ];
    } ).sort( ( a, b ) => a[ 1 ] - b[ 1 ] ).slice( 0, 3 );
    const raw = ds.map( ( [ i, d ] ) => [ i, 1 / Math.pow( Math.max( d, 0.002 ), 4 ) ] );
    const sum = raw.reduce( ( a, [ , x ] ) => a + x, 0 ) || 1;
    w = raw.map( ( [ i, x ] ) => [ i, x / sum ] );
    cache.set( key, w );
    return w;
  }

  // t: 0 rest .. 1 the full action
  set( t ) {
    this.t = t;
    const v = this.v;
    const plan = this._plan( t );
    for ( const id of this.plan.keys() ) if ( ! plan.has( id ) ) this._reset( id );
    this.plan = plan;
    for ( const [ id, e ] of plan ) {
      const part = v.parts.get( id );
      if ( ! part?.mesh ) continue;
      if ( e.M ) part.mesh.matrix.copy( e.M ); else part.mesh.matrix.identity();
      part.hullMesh.matrix.copy( part.mesh.matrix );
      part.mesh.matrixWorldNeedsUpdate = part.hullMesh.matrixWorldNeedsUpdate = true;
      if ( e.bends.length || e.k || e.contract ) this._bendMesh( id, part, e );
      else this._restoreMesh( id );
    }
    // the lines drawn on the parts go along (js/inner-lines.js: no offset of their own for these)
    v._motionParts = new Set( plan.keys() );
    this._lines( plan );
    this.look();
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
    this._arrows();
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

  // the two ends of a muscle at rest (the mean of its points furthest along its long axis), cached
  _ends( id, part ) {
    if ( part._motionEnds ) return part._motionEnds;
    const ax = this._axis( part ), s = this.saved.get( id );
    const arr = s ? s.pos : part.mesh.geometry.getAttribute( 'position' ).array;
    const proj = [];
    for ( let i = 0; i < arr.length; i += 3 ) proj.push( ( arr[ i ] - ax.c.x ) * ax.d.x + ( arr[ i + 1 ] - ax.c.y ) * ax.d.y + ( arr[ i + 2 ] - ax.c.z ) * ax.d.z );
    const sorted = [ ...proj ].sort( ( a, b ) => a - b ), n = sorted.length, q = Math.max( 1, Math.floor( n * 0.03 ) );
    const lo = sorted[ q ], hi = sorted[ n - 1 - q ];
    const a = new THREE.Vector3(), b = new THREE.Vector3(); let na = 0, nb = 0;
    for ( let i = 0; i < proj.length; i ++ ) {
      if ( proj[ i ] <= lo ) { a.x += arr[ i * 3 ]; a.y += arr[ i * 3 + 1 ]; a.z += arr[ i * 3 + 2 ]; na ++; }
      else if ( proj[ i ] >= hi ) { b.x += arr[ i * 3 ]; b.y += arr[ i * 3 + 1 ]; b.z += arr[ i * 3 + 2 ]; nb ++; }
    }
    return ( part._motionEnds = [ a.divideScalar( Math.max( 1, na ) ), b.divideScalar( Math.max( 1, nb ) ) ] );
  }

  // arrows at both ends of each affected muscle, along it: pointing in while it shortens, out while it is
  // stretched (the acting muscles and the two longest stretched ones); they grow in with the action and move with the parts (drawn over everything)
  _arrows() {
    const v = this.v;
    const want = this.highlight && this.t > 0.02;
    if ( ! this._arrowGroup ) {
      if ( ! want ) return;
      this._arrowGroup = new THREE.Group();
      this._arrowGroup.renderOrder = 999;
      v.root.add( this._arrowGroup );
      this._arrowMats = {
        in: new THREE.MeshBasicMaterial( { color: SHORT_COLOUR, depthTest: false, transparent: true } ),
        out: new THREE.MeshBasicMaterial( { color: LONG_COLOUR, depthTest: false, transparent: true } ),
      };
      this._arrowMeshes = new Map();
    }
    this._arrowGroup.visible = want;
    if ( ! want ) { v.requestRender?.( true ); return; }
    const a = smooth( 0.02, 0.3, this.t );
    this._arrowMats.in.opacity = this._arrowMats.out.opacity = 0.95 * a;
    const P = new THREE.Vector3(), Q = new THREE.Vector3(), dir = new THREE.Vector3(), up = new THREE.Vector3( 0, 1, 0 );
    const only = this.only ? this.affected : null;
    // (arrows on every affected muscle crowd the joint: the muscles that act, and the two longest stretched)
    if ( ! this._arrowIds ) {
      const len = ( id ) => { const b = v.parts.get( id )?.def.bbox; return b ? Math.max( ...[ 0, 1, 2 ].map( ( i ) => b.max[ i ] - b.min[ i ] ) ) : 0; };
      this._arrowIds = { in: [ ...this.acting ].filter( ( id ) => this.shortening.has( id ) ),
        out: [ ...this.stretched ].sort( ( x, y ) => len( y ) - len( x ) ).slice( 0, 2 ) };
    }
    for ( const [ ids, kind ] of [ [ this._arrowIds.in, 'in' ], [ this._arrowIds.out, 'out' ] ] ) {
      for ( const id of ids ) {
        const part = v.parts.get( id );
        if ( ! part?.mesh ) continue;
        let pair = this._arrowMeshes.get( id );
        if ( ! pair ) {
          pair = [ 0, 1 ].map( () => { const m = new THREE.Mesh( ARROW_GEO, this._arrowMats[ kind ] ); m.renderOrder = 999; m.raycast = () => {}; this._arrowGroup.add( m ); return m; } );
          this._arrowMeshes.set( id, pair );
        }
        const e = this.plan.get( id ) || { M: null, bends: [], k: 0 };
        const ends = this._ends( id, part ).map( ( r ) => { const out = new THREE.Vector3(); this._bendPoint( part, { ...e, k: 0 }, r, out ); if ( e.M ) out.applyMatrix4( e.M ); return out; } );
        const len = ends[ 0 ].distanceTo( ends[ 1 ] );
        const size = Math.min( 0.04, Math.max( 0.02, len * 0.14 ) ) * ( 0.6 + 0.4 * a );
        const hidden = part.hidden || ( only && ! only.has( id ) ) || ! part.mesh.visible;
        for ( let i = 0; i < 2; i ++ ) {
          const m = pair[ i ];
          P.copy( ends[ i ] ); Q.copy( ends[ 1 - i ] );
          dir.copy( Q ).sub( P ).normalize();
          // in: from just outside the end towards the middle; out: from just inside the end, away from it
          if ( kind === 'in' ) { m.position.copy( P ).addScaledVector( dir, - size * 1.1 ); m.quaternion.setFromUnitVectors( up, dir ); }
          else { m.position.copy( P ).addScaledVector( dir, size * 0.1 ); m.quaternion.setFromUnitVectors( up, dir.clone().negate() ); }
          m.scale.set( size * 0.8, size, size * 0.8 );
          m.visible = ! hidden;
        }
      }
    }
  }

  _bendMesh( id, part, e ) {
    const g = part.mesh.geometry;
    let s = this.saved.get( id );
    if ( ! s || s.g !== g ) {
      s = { g, pos: g.getAttribute( 'position' ).array.slice(), nrm: g.getAttribute( 'normal' )?.array.slice() };
      this.saved.set( id, s );
    }
    const pos = g.getAttribute( 'position' ), nrm = g.getAttribute( 'normal' );
    const R0 = new THREE.Vector3(), P = new THREE.Vector3(), N = new THREE.Vector3(), Q = new THREE.Vector3();
    const nr = new THREE.Matrix3();
    for ( let i = 0; i < pos.count; i ++ ) {
      R0.fromArray( s.pos, i * 3 );
      this._bendPoint( part, e, R0, P );
      pos.setXYZ( i, P.x, P.y, P.z );
      if ( nrm && s.nrm ) {
        N.fromArray( s.nrm, i * 3 );
        if ( e.skin ) {   // (the normal follows the nearest bone's turn)
          const w = this._skinWeights( part, e.skin.bones, R0 ), M = e.skin.M.get( e.skin.bones[ w[ 0 ][ 0 ] ].id );
          if ( M ) { nr.setFromMatrix4( M ); N.applyMatrix3( nr ).normalize(); }
        } else for ( const { j, M, band } of e.bends ) {
          const sd = _v1.set( ...j.pivot ).sub( R0 ).negate().dot( _v2.set( ...j.along ).normalize() );
          const w = smooth( - band, band * 0.2, sd );
          if ( w > 0 ) { nr.setFromMatrix4( M ); Q.copy( N ).applyMatrix3( nr ); N.lerp( Q, w ).normalize(); }
        }
        nrm.setXYZ( i, N.x, N.y, N.z );
      }
    }
    pos.needsUpdate = true;
    if ( nrm ) nrm.needsUpdate = true;
    g.computeBoundingSphere();
  }

  _restoreMesh( id ) {
    const part = this.v.parts.get( id ), s = this.saved.get( id );
    if ( part?.mesh && s && s.g === part.mesh.geometry ) { // (another level's geometry was never changed)
      const g = s.g;
      g.getAttribute( 'position' ).array.set( s.pos ); g.getAttribute( 'position' ).needsUpdate = true;
      if ( s.nrm ) { g.getAttribute( 'normal' ).array.set( s.nrm ); g.getAttribute( 'normal' ).needsUpdate = true; }
      g.computeBoundingSphere();
    }
    this.saved.delete( id );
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
          for ( let i = 0; i < n; i ++ ) {
            R0.fromArray( src, i * 3 );
            this._bendPoint( part, e, R0, P );
            if ( e.M ) P.applyMatrix4( e.M );
            const o = ( start + i ) * 3;
            dst.array[ o ] = P.x; dst.array[ o + 1 ] = P.y; dst.array[ o + 2 ] = P.z;
          }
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
    if ( this._arrowGroup ) {
      this._arrowGroup.removeFromParent();
      for ( const m of Object.values( this._arrowMats ) ) m.dispose();
      this._arrowGroup = null; this._arrowMeshes = null;
    }
    for ( const id of this.plan.keys() ) this._reset( id );
    for ( const id of [ ...this.saved.keys() ] ) this._restoreMesh( id );
    this._linesBack();
    this.plan = new Map();
    this.v._motionParts = null;
    // (the colours put back: none, then whatever the Relations tab paints)
    if ( this._tinted ) { this.v.setTints?.( null ); this._tinted = false; window.skullApp?.relations?.sync?.(); }
    if ( this.v._motionOnly ) { this.v._motionOnly = null; this._onlyKey = ''; this.v.applyVisibility?.(); }
    this.v.requestRender?.( true );
  }
}
