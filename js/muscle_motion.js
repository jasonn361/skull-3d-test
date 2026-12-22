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
// a part of another layer that the bones carry along in a motion (a ligament, a nerve, and any later layer)
const carried = ( q ) => !! q.def.layer && ! [ 'bone', 'cartilage', 'tooth', 'muscle' ].includes( q.def.layer ) && ! /^(teeth|tooth)/.test( q.def.class || '' );
const isBone = ( q ) => ( ! q.def.layer || q.def.layer === 'bone' || q.def.layer === 'cartilage' ) && ! /^(teeth|tooth|muscle|ligament|nerve|vessel)/.test( q.def.class || '' );
// (2026-12-18, the person: contracting and stretching must be obvious) shortening: a strong red; stretched:
// amber (not blue: blue is the selection's outline). The colour grows with the action, from the muscle's own red
// at rest. (Arrows on the muscles were removed at the person's ask, 2026-12-18.)
export const SHORT_COLOUR = '#D4231B', LONG_COLOUR = '#F0A92E';
const REST_COLOUR = '#C9675C';
const THICKEN = 0.75, THIN = 0.4; // (person 2026-12-18: exaggerated, so it is plain to see) at the full action, a share of each point's distance from the muscle's long axis
const mixHex = ( a, b, k ) => '#' + new THREE.Color( a ).lerp( new THREE.Color( b ), k ).getHexString();
const _v1 = new THREE.Vector3(), _v2 = new THREE.Vector3(), _v3 = new THREE.Vector3(), _v4 = new THREE.Vector3();

const STERNUM = [ 'manubrium', 'sternum_body', 'xiphoid_process' ];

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
    // (2026-12-19, the person: a muscle plays its primary movement only; its other actions are "helps", and it joins
    // the Play of the muscle whose primary movement that is, squeezing as a helper)
    const lists = {};
    for ( const src of [ data.muscles || {}, data.helps || {} ] ) for ( const [ id, l ] of Object.entries( src ) ) lists[ id ] = [ ...( lists[ id ] || [] ), ...l ];
    for ( const [ id, list ] of Object.entries( lists ) ) {
      if ( ! viewer.parts.has( id ) ) continue;
      if ( list.some( ( m ) => on.has( m ) ) ) this.shortening.add( id );
      else if ( list.some( ( m ) => off.has( m ) ) ) this.stretched.add( id );
    }
    // (2026-12-18) a muscle whose action plays several movements at full range at once (the sternocleidomastoid:
    // the neck's whole tilt and turn) plays a share of each: motions.json "scale": { muscle id: share }
    const sc = [ ...this.acting ].map( ( id ) => data.scale?.[ id ] ).filter( ( x ) => x > 0 );
    this.scale = sc.length ? Math.min( ...sc ) : 1;
    this.highlight = true;
    this.only = false;
    this.saved = new Map(); // part id -> the rest geometry's points and normals
    this.lineRest = new Map(); // line geometry -> its parts' runs and their resting end points
    this.t = 0;
    // (2026-12-22) a Play may start away from rest (the arm overhead): how far it is on its way there, 0 rest .. 1 there
    this.lead = 1;
    // ... and its muscles may have their own worked-out shapes (js/muscle_drape.js), set once their file is there
    this.drape = null;
    this.plan = new Map();
  }

  get ok() { return this.motions.length > 0 || this.contracts.length > 0; }
  get affected() { return new Set( [ ...this.shortening, ...this.stretched ] ); }

  _turn( m, t ) {
    const j = this.data.joints[ m.joint ];
    // (a motion may turn about its own point: the jaw opens about the line through its two foramina)
    const p = new THREE.Vector3( ...( m.pivot || j.pivot ) ), axis = new THREE.Vector3( ...( m.axis || j.axis ) ).normalize();
    const at = ( ( m.from ?? 0 ) + ( ( m.to ?? 0 ) - ( m.from ?? 0 ) ) * t ) * ( this.scale ?? 1 ) * this.lead;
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
  // What the Play's picture has to hold (js/play_view.js): the corners of the acting muscles' boxes, and of the moving
  // bones' on their way, as points in the model's own frame
  extent() {
    const out = [], c = new THREE.Vector3(), parts = this.v.parts, lead = this.lead;
    this.lead = 1;
    const corners = ( b, M ) => {
      for ( let k = 0; b && k < 8; k ++ ) {
        c.set( b[ k & 1 ? 'max' : 'min' ][ 0 ], b[ k & 2 ? 'max' : 'min' ][ 1 ], b[ k & 4 ? 'max' : 'min' ][ 2 ] );
        if ( M ) c.applyMatrix4( M );
        out.push( c.x, c.y, c.z );
      }
    };
    for ( const id of this.acting ) corners( parts.get( id )?.def.bbox );
    for ( const t of [ 0, 0.25, 0.5, 0.75, 1 ] ) {
      const at = new Map();
      for ( const m of this.motions ) {
        const M = this._turn( m, t );
        for ( const id of m.moving || this.data.joints[ m.joint ].moving || [] ) if ( parts.has( id ) ) at.set( id, at.has( id ) ? M.clone().multiply( at.get( id ) ) : M );
      }
      for ( const [ id, M ] of at ) corners( parts.get( id ).def.bbox, M );
    }
    this.lead = lead;
    return new Float32Array( out );
  }

  _plan( t ) {
    const plan = new Map();
    const get = ( id ) => plan.get( id ) || plan.set( id, { M: null, bends: [], k: 0 } ).get( id );
    for ( const m of this.motions ) {
      const j = this.data.joints[ m.joint ];
      const M = this._turn( m, t );
      const whole = ( id ) => { const e = get( id ); e.M = e.M ? M.clone().multiply( e.M ) : M; };
      const moving = m.moving || j.moving;
      for ( const id of moving || [] ) if ( this.v.parts.has( id ) ) whole( id ); // (content/joints.json keeps the list on the joint)
      // (person 2026-12-19 and 2026-12-22: "all layers should animate when they are turned on. The ligaments on fingers
      // are static when playing animation") every other layer's part that lies by a moving bone goes with the bones:
      // each of its points follows the bones nearest to it (as a muscle across two joints does, below). The rule is
      // by what a part is not (not a bone, a cartilage, a tooth, a muscle), so a new layer (vessels, organs) is carried
      // with no change here. A part whose box comes nowhere near a moving bone's box is passed by at once.
      let mvBoxes = null;   // (made only when another layer is in the view)
      const boxes = () => ( mvBoxes ||= ( moving || [] ).map( ( b ) => this.v.parts.get( b )?.def.bbox ).filter( Boolean ) );
      const nearMoving = ( part ) => { const b = part.def.bbox; return !! b && boxes().some( ( c ) => [ 0, 1, 2 ].every( ( k ) => c.min[ k ] < b.max[ k ] + 0.03 && b.min[ k ] < c.max[ k ] + 0.03 ) ); };
      for ( const [ id, part ] of this.v.parts ) {
        if ( this.drape?.has( id ) ) continue;   // (its shape comes ready made, below)
        if ( carried( part ) ) {
          if ( ! part.mesh || ! nearMoving( part ) ) continue;
          const mv = moving || [];
          if ( this._skinBones( part ).some( ( b ) => mv.includes( b.id ) ) ) get( id ).bends.push( { j, M, band: j.band || 0.02 } );
          continue;
        }
        if ( part.def.layer !== 'muscle' ) continue;
        const { lo, hi } = this._span( part, j );
        // (2026-12-18) which side of the joint's plane decides only for a muscle that touches no bone on the other
        // side: a short hip rotator lies wholly below the hip's centre yet starts on the pelvis, so it bends too
        const touch = this._touching( id, part ), mv = moving || [];
        const onMoving = [ ...touch ].some( ( b ) => mv.includes( b ) ), onStill = [ ...touch ].some( ( b ) => ! mv.includes( b ) );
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
      if ( ! part || ! this._skinBones( part ).length ) continue;
      e.skin = { bones: this._skinBones( part ), M: new Map() };
      e.M = null; // (the bones' own turns carry it)
      for ( const b of e.skin.bones ) e.skin.M.set( b.id, plan.get( b.id )?.M || null );
    }
    // (2026-12-21, the person: everything moves as in life) a costal cartilage bends between its rib and the sternum
    // (ribs 8-10: the cartilage above), as the living cartilage does (its elasticity lets the chest move: Wikipedia
    // "Costal cartilage"): each point follows the nearest of those bones, blended (the muscles' skinning above), so
    // its ends stay on its rib and on the sternum (tools/motions/sternum.py carries the sternum with the ribs)
    // from the 6th, the cartilage joins the one above (interchondral joints; ribs 8-10 reach the sternum only through it), which bends too; a point that follows it follows that one's own
    // blend there, so each point's weights come down to ribs and sternum (clip check: 2 mm apart otherwise)
    for ( const [ id, part ] of this.v.parts ) {
      const r = /^cartilage\.costal_(\d+)_([rl])$/.exec( id );
      if ( ! r || ! part.mesh ) continue;
      const ids = this._cartRigid( id );
      if ( ! ids.some( ( b ) => plan.get( b )?.M ) && ! plan.get( id )?.M ) continue;
      const e = get( id );
      e.skin = { bones: ids.map( ( b ) => ( { id: b } ) ), M: new Map(), cart: id };
      e.M = null;
      for ( const b of ids ) e.skin.M.set( b, plan.get( b )?.M || null );
    }
    const u = this.motions.length || this.contracts.length ? t : 0;
    for ( const id of this.shortening ) get( id ).k = THICKEN * u;
    for ( const id of this.stretched ) get( id ).k = - THIN * u;
    if ( this.drape ) {
      this.drape.pose( this.lead < 1 ? this.lead - 1 : t );
      for ( const id of this.drape.parts.keys() ) if ( this.v.parts.has( id ) ) plan.set( id, { M: null, bends: [], k: 0, drape: this.drape } );
    }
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
    if ( e.drape ) return e.drape.point( part.def.id, this._vx, R0, P );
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
      const w = e.skin.cart ? this._cartW( part, e.skin, R0 ) : this._skinWeights( part, e.skin.bones, R0 );
      _v3.set( 0, 0, 0 );
      for ( const [ i, wi ] of w ) {
        const b = e.skin.bones[ i ].id, ck = ! e.skin.cart && b.startsWith( 'cartilage.costal_' ) && this.plan?.get( b )?.skin;
        // (a muscle on a costal cartilage, the rectus abdominis on the 5th-7th: it goes as the bent cartilage's point there)
        if ( ck ) { for ( const [ rb, u ] of this._onCart( part, b, R0 ) ) { const M = ck.M.get( rb ); _v3.addScaledVector( M ? _v4.copy( P ).applyMatrix4( M ) : _v4.copy( P ), wi * u ); } continue; }
        const M = e.skin.M.get( b ); _v3.addScaledVector( M ? _v1.copy( P ).applyMatrix4( M ) : _v1.copy( P ), wi );
      }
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
      const key = Math.floor( rest[ i ] / H ) + ',' + Math.floor( rest[ i + 1 ] / H ) + ',' + Math.floor( rest[ i + 2 ] / H );
      let l = hash.get( key ); if ( ! l ) hash.set( key, l = [] );
      l.push( i );
    }
    const b = part.def.bbox, pad = 0.01, R = 0.004;
    for ( const [ bid, q ] of this.v.parts ) {
      if ( ! isBone( q ) || ! q.mesh || ! q.def.bbox ) continue;
      const c = q.def.bbox;
      if ( c.min[ 0 ] > b.max[ 0 ] + pad || c.max[ 0 ] < b.min[ 0 ] - pad || c.min[ 1 ] > b.max[ 1 ] + pad || c.max[ 1 ] < b.min[ 1 ] - pad ||
           c.min[ 2 ] > b.max[ 2 ] + pad || c.max[ 2 ] < b.min[ 2 ] - pad ) continue;
      const pos = q.mesh.geometry.getAttribute( 'position' );
      if ( ! pos ) continue;
      search: for ( let i = 0; i < pos.count; i ++ ) {
        const x = pos.getX( i ), y = pos.getY( i ), z = pos.getZ( i );
        if ( x < b.min[ 0 ] - R || x > b.max[ 0 ] + R || y < b.min[ 1 ] - R || y > b.max[ 1 ] + R || z < b.min[ 2 ] - R || z > b.max[ 2 ] + R ) continue;
        const cx = Math.floor( x / H ), cy = Math.floor( y / H ), cz = Math.floor( z / H );
        for ( let a = - 1; a <= 1; a ++ ) for ( let e = - 1; e <= 1; e ++ ) for ( let d = - 1; d <= 1; d ++ ) {
          const l = hash.get( ( cx + a ) + ',' + ( cy + e ) + ',' + ( cz + d ) );
          if ( l ) for ( const k of l ) if ( Math.hypot( rest[ k ] - x, rest[ k + 1 ] - y, rest[ k + 2 ] - z ) < R ) { out.add( bid ); break search; }
        }
      }
    }
    return ( part._touch = out );
  }

  // the room around a resting point: the distance to the nearest point of another muscle shown, up to 30 mm (cached)
  _room( part, R0 ) {
    if ( ! part._muscleHash ) {
      const H = 0.01, hash = new Map(), b = part.def.bbox, pad = 0.03;
      for ( const [ id, q ] of this.v.parts ) {
        if ( q === part || q.def.layer !== 'muscle' || ! q.mesh || ! q.def.bbox ) continue;
        const s = this.saved.get( id ), arr = s?.pos || q.mesh.geometry.getAttribute( 'position' )?.array;
        if ( ! arr ) continue;
        for ( let i = 0; i < arr.length; i += 3 ) {
          const x = arr[ i ], y = arr[ i + 1 ], z = arr[ i + 2 ];
          if ( x < b.min[ 0 ] - pad || x > b.max[ 0 ] + pad || y < b.min[ 1 ] - pad || y > b.max[ 1 ] + pad || z < b.min[ 2 ] - pad || z > b.max[ 2 ] + pad ) continue;
          const key = Math.floor( x / H ) + ',' + Math.floor( y / H ) + ',' + Math.floor( z / H );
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
      const l = hash.get( ( cx + a ) + ',' + ( cy + c ) + ',' + ( cz + d ) );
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
        const pos = q.mesh.geometry.getAttribute( 'position' );
        if ( ! pos ) continue;
        for ( let i = 0; i < pos.count; i ++ ) {
          const x = pos.getX( i ), y = pos.getY( i ), z = pos.getZ( i );
          if ( x < b.min[ 0 ] - pad || x > b.max[ 0 ] + pad || y < b.min[ 1 ] - pad || y > b.max[ 1 ] + pad || z < b.min[ 2 ] - pad || z > b.max[ 2 ] + pad ) continue;
          const key = Math.floor( x / H ) + ',' + Math.floor( y / H ) + ',' + Math.floor( z / H );
          let l = hash.get( key ); if ( ! l ) hash.set( key, l = [] );
          l.push( x, y, z );
        }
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
      const l = hash.get( ( cx + a ) + ',' + ( cy + c ) + ',' + ( cz + d ) );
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
      for ( let i = 0; i < pos.count; i ++ ) {
        const x = pos.getX( i ), y = pos.getY( i ), z = pos.getZ( i );
        if ( x < b.min[ 0 ] - pad || x > b.max[ 0 ] + pad || y < b.min[ 1 ] - pad || y > b.max[ 1 ] + pad || z < b.min[ 2 ] - pad || z > b.max[ 2 ] + pad ) continue;
        near.push( i );
      }
      if ( ! near.length ) continue;
      const step = Math.max( 1, near.length / 4000 );
      for ( let k = 0; k < near.length; k += step ) { const i = near[ Math.floor( k ) ]; pts.push( pos.getX( i ), pos.getY( i ), pos.getZ( i ) ); }
      out.push( { id, pts } );
    }
    return ( part._skinBones = out );
  }

  // a costal cartilage's own bones (its rib, the sternum or the cartilage above): their points near it
  _cartBones( part, ids ) {
    const key = ids.join( ',' );
    if ( part._cartBones?.key === key ) return part._cartBones.out;
    const b = part.def.bbox, pad = 0.03, out = [];
    for ( const id of ids ) {
      const q = this.v.parts.get( id );
      if ( ! q?.mesh ) continue;
      const a = this._restOf( q ), pts = [];
      for ( let i = 0; i < a.length; i += 3 ) {
        const x = a[ i ], y = a[ i + 1 ], z = a[ i + 2 ];
        if ( x < b.min[ 0 ] - pad || x > b.max[ 0 ] + pad || y < b.min[ 1 ] - pad || y > b.max[ 1 ] + pad || z < b.min[ 2 ] - pad || z > b.max[ 2 ] + pad ) continue;
        pts.push( x, y, z );
      }
      if ( pts.length ) out.push( { id, pts } );
    }
    part._cartBones = { key, out };
    return out;
  }

  // a part's points at rest (a bent mesh keeps them aside)
  _restOf( q ) {
    const g = q.mesh.geometry;
    return g.userData.bent && g.userData.restPos ? g.userData.restPos : g.getAttribute( 'position' ).array;
  }

  // a costal cartilage's own bones: its rib, the sternum (ribs 1-7) and, from the 6th, the cartilage above, which it
  // meets at an interchondral joint (Wikipedia "Costal cartilage", interchondral articulations, from Gray's Anatomy:
  // the 6th to 8th, sometimes the 5th, 9th and 10th)
  _cartIds( id ) {
    const r = /^cartilage\.costal_(\d+)_([rl])$/.exec( id ), n = + r[ 1 ];
    return [ `rib_${ n }_${ r[ 2 ] }`, ...( n <= 7 ? STERNUM : [] ), ...( n >= 6 ? [ `cartilage.costal_${ n - 1 }_${ r[ 2 ] }` ] : [] ) ];
  }

  // the bones its points come down to
  _cartRigid( id, out = new Set() ) {
    for ( const b of this._cartIds( id ) ) if ( b.startsWith( 'cartilage.' ) ) this._cartRigid( b, out ); else out.add( b );
    return [ ...out ];
  }

  // a costal cartilage's point: its weights over its own bones (inverse distance^4, the three nearest; on a bone,
  // within 2.5 mm, that bone alone), the cartilage above's share passed on by that one's weights at the same point
  _cartAt( cid, x, y, z, depth = 0 ) {
    const q = this.v.parts.get( cid ), out = new Map();
    if ( ! q?.mesh ) return out;
    const ds = this._cartBones( q, this._cartIds( cid ) ).map( ( b ) => {
      let m = Infinity;
      for ( let k = 0; k < b.pts.length; k += 3 ) { const dx = b.pts[ k ] - x, dy = b.pts[ k + 1 ] - y, dz = b.pts[ k + 2 ] - z; m = Math.min( m, dx * dx + dy * dy + dz * dz ); }
      return [ b.id, Math.sqrt( m ) ];
    } ).sort( ( a, b ) => a[ 1 ] - b[ 1 ] ).slice( 0, 3 );
    if ( ! ds.length ) return out;
    const w = ds[ 0 ][ 1 ] < 0.0025 ? [ [ ds[ 0 ][ 0 ], 1 ] ] : ds.map( ( [ b, d ] ) => [ b, 1 / Math.pow( Math.max( d, 0.002 ), 4 ) ] );
    const sum = w.reduce( ( a, [ , v ] ) => a + v, 0 ) || 1;
    for ( const [ b, v ] of w ) {
      if ( b.startsWith( 'cartilage.' ) && depth < 10 ) for ( const [ c, u ] of this._cartAt( b, x, y, z, depth + 1 ) ) out.set( c, ( out.get( c ) || 0 ) + u * v / sum );
      else out.set( b, ( out.get( b ) || 0 ) + v / sum );
    }
    return out;
  }

  // a point of another part (a muscle) as it rides on costal cartilage cid: that cartilage's weights there, as rigid
  // bone ids (cached by point: per mesh or line array, by index)
  _onCart( part, cid, R0 ) {
    const vx = this._vx;
    let arr = null;
    if ( vx ) {
      const wm = part._onCartG || ( part._onCartG = new WeakMap() );
      arr = wm.get( vx.g );
      if ( ! arr || arr.length !== vx.n ) { arr = new Array( vx.n ); wm.set( vx.g, arr ); }
      const hit = arr[ vx.i ]?.[ cid ];
      if ( hit ) return hit;
    }
    let w = [ ...this._cartAt( cid, R0.x, R0.y, R0.z ) ];
    if ( ! w.length ) w = [ [ cid, 1 ] ];
    if ( arr ) ( arr[ vx.i ] || ( arr[ vx.i ] = {} ) )[ cid ] = w;
    return w;
  }

  // the same as indices into the skin's bones, heaviest first (cached by point: per mesh or line array, by index)
  _cartW( part, sk, R0 ) {
    const vx = this._vx;
    let arr = null;
    if ( vx ) {
      const wm = part._cartWg || ( part._cartWg = new WeakMap() );
      arr = wm.get( vx.g );
      if ( ! arr || arr.length !== vx.n ) { arr = new Array( vx.n ); wm.set( vx.g, arr ); }
      if ( arr[ vx.i ] ) return arr[ vx.i ];
    }
    const m = this._cartAt( sk.cart, R0.x, R0.y, R0.z );
    let w = [ ...m ].map( ( [ b, v ] ) => [ sk.bones.findIndex( ( o ) => o.id === b ), v ] ).filter( ( [ i ] ) => i >= 0 ).sort( ( a, b ) => b[ 1 ] - a[ 1 ] );
    if ( ! w.length ) w = [ [ 0, 1 ] ];
    if ( arr ) arr[ vx.i ] = w;
    return w;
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
    const ds = bones.map( ( b, i ) => {
      let m = Infinity;
      for ( let k = 0; k < b.pts.length; k += 3 ) {
        const dx = b.pts[ k ] - R0.x, dy = b.pts[ k + 1 ] - R0.y, dz = b.pts[ k + 2 ] - R0.z;
        const d = dx * dx + dy * dy + dz * dz;
        if ( d < m ) m = d;
      }
      return [ i, Math.sqrt( m ) ];
    } ).sort( ( a, b ) => a[ 1 ] - b[ 1 ] ).slice( 0, 3 );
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
      if ( e.bends.length || e.k || e.contract || e.skin || e.drape ) this._bendMesh( id, part, e );
      else this._restoreMesh( id );
    }
    // the lines drawn on the parts go along (js/inner-lines.js: no offset of their own for these)
    v._motionParts = new Set( plan.keys() );
    // (2026-12-19) the faint ghost of neighbouring bones (the other arm, the spine's neighbours) is drawn as it stands
    // and cannot follow: while bones are turned it is left out, or it hung in the air where they had been
    v._motionGhostOff = [ ...plan ].some( ( [ id, e ] ) => e.M && v.parts.get( id )?.def?.layer !== 'muscle' );
    // (2026-12-21, the person: "Only during Play") the hidden bones of other regions that this Play moves, or that
    // its joints turn on (the still pelvis under the bending spine), are shown while it plays: their whole region
    const aux = new Set();
    const touch = ( id ) => { const q = v.parts.get( id ); if ( q?.aux ) aux.add( q.aux ); };
    for ( const [ id, e ] of plan ) if ( e.M ) touch( id );
    for ( const m of this.motions ) for ( const b of [ ...( this.data.joints[ m.joint ]?.bones || [] ), ...( m.rests_on || [] ) ] ) touch( b );
    const key = [ ...aux ].sort().join( ',' );
    if ( key !== ( v.auxOn ? [ ...v.auxOn ].sort().join( ',' ) : '' ) ) { v.auxOn = aux.size ? aux : null; v.applyVisibility?.(); }
    v._motionRelines = () => { if ( this.plan === plan ) { this._lines( plan ); v.requestRender?.( true ); } };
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
    // (perf pass 2) a muscle that only lies across a joint's plane, none of its points past it (the face's muscles
    // for the jaw's joint: 100 of them, all still): nothing to bend, once its weights are known
    // (and one that follows bones none of which turns in this motion: the face's muscles over the still skull)
    if ( ! e.k && ! e.contract && e.skin && e.skin.bones.every( ( b ) => ! e.skin.M.get( b.id ) ) ) {
      this._vx = null;
      if ( s.bent ) { pos.array.set( s.pos ); pos.needsUpdate = true; if ( nrm && s.nrm ) { nrm.array.set( s.nrm ); nrm.needsUpdate = true; } s.bent = false; g.userData.bent = false; }
      return;
    }
    if ( ! e.k && ! e.contract && ! e.skin && e.bends.length && e.bends.every( ( b ) => { const a = vx.ix.bw?.get( b.j ); return a && a.left <= 0 && a.max === 0; } ) ) {
      this._vx = null;
      if ( s.bent ) { pos.array.set( s.pos ); pos.needsUpdate = true; if ( nrm && s.nrm ) { nrm.array.set( s.nrm ); nrm.needsUpdate = true; } s.bent = false; g.userData.bent = false; }
      return;
    }
    s.bent = true;
    if ( e.drape ) e.drape.mesh( id, s.pos, s.nrm, pos.array, nrm?.array );
    else for ( let i = 0; i < pos.count; i ++ ) {
      vx.i = i;
      R0.fromArray( s.pos, i * 3 );
      this._bendPoint( part, e, R0, P );
      pos.setXYZ( i, P.x, P.y, P.z );
      if ( nrm && s.nrm ) {
        N.fromArray( s.nrm, i * 3 );
        if ( e.skin ) {   // (the normal follows the nearest bone's turn)
          const w = e.skin.cart ? this._cartW( part, e.skin, R0 ) : this._skinWeights( part, e.skin.bones, R0 ), M = e.skin.M.get( e.skin.bones[ w[ 0 ][ 0 ] ].id );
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

  // another level of detail came on screen: every bent geometry back to rest, then this pose again on the new one
  relevel() {
    for ( const id of [ ...this.saved.keys() ] ) this._restoreMesh( id );
    this._linesBack();
    for ( const id of this.plan.keys() ) { const part = this.v.parts.get( id ); if ( part ) part._skinBones = part._skinW = part._boneHash = part._freeW = part._touch = part._ixs = part._muscleHash = part._roomW = null; }
    this.plan = new Map();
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
        // (2026-12-19) a part may have more than one run (its baked lines and the creases found on it): every one
        // is kept; with only the last, a turned vertebra left its other lines hanging where it had been
        for ( let i = 0; i < s.length; ) { let k = i; while ( k < s.length && s[ k ] === s[ i ] ) k ++; ( rest.runs.get( s[ i ] ) || rest.runs.set( s[ i ], [] ).get( s[ i ] ) ).push( [ i, k - i ] ); i = k; }
        this.lineRest.set( g, rest );
      }
      const P = new THREE.Vector3(), R0 = new THREE.Vector3();
      for ( const [ id, e ] of plan ) {
        const slot = L.slot.get( id ), runs = rest.runs.get( slot ), part = this.v.parts.get( id );
        if ( ! runs || ! part ) continue;
        for ( const [ start, n ] of runs ) {
        const key = slot + ':' + start;
        if ( ! rest.saved.has( key ) ) rest.saved.set( key, [ A.array.slice( start * 3, ( start + n ) * 3 ), B.array.slice( start * 3, ( start + n ) * 3 ) ] );
        const [ a0, b0 ] = rest.saved.get( key );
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
  }

  _linesBack() {
    for ( const [ g, rest ] of this.lineRest ) {
      const A = g.getAttribute( 'aA' ), B = g.getAttribute( 'aB' );
      if ( ! A || ! B ) continue;
      for ( const [ key, [ a0, b0 ] ] of rest.saved ) {
        const start = + key.split( ':' )[ 1 ], n = a0.length / 3;
        A.array.set( a0, start * 3 ); B.array.set( b0, start * 3 );
        A.addUpdateRange( start * 3, n * 3 ); B.addUpdateRange( start * 3, n * 3 );
      }
      A.needsUpdate = B.needsUpdate = true;
    }
    this.lineRest.clear();
  }

  stop() {
    for ( const id of this.plan.keys() ) this._reset( id );
    for ( const id of [ ...this.saved.keys() ] ) this._restoreMesh( id );
    this._linesBack();
    this.plan = new Map();
    this.v._motionParts = null;
    this.v._motionRelines = null;
    this.v._motionGhostOff = false;
    if ( this.v.auxOn ) { this.v.auxOn = null; this.v.applyVisibility?.(); }
    // (the colours put back: none, then whatever the Relations tab paints)
    if ( this._tinted ) { this.v.setTints?.( null ); this._tinted = false; window.skullApp?.relations?.sync?.(); }
    if ( this.v._motionOnly ) { this.v._motionOnly = null; this._onlyKey = ''; this.v.applyVisibility?.(); }
    this.v.requestRender?.( true );
  }
}
