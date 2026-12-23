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
//   joins:    { id: { at: [x,y,z] (or a line of them: an eyelid's edge, a raphe), parts: { part id: {} }, move } }
//               where parts hold on to one another with no bone between them (see _chain and _pull below)
// Nothing is saved: stop() puts every point, matrix, colour and hidden part back as it was.
import * as THREE from 'three';
import { MeshBVH } from 'three-mesh-bvh';
import { ownShares, ownTurns } from './follow_shares.js';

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
const GLIDE = 0.012; // what is pulled slides over the bones and teeth within 12 mm of it
const JOIN_CORE = 0.005; // within 5 mm of a join everything goes whole (the knot at the corner of the mouth is about 1 cm across)
const _v1 = new THREE.Vector3(), _v2 = new THREE.Vector3(), _v3 = new THREE.Vector3(), _v4 = new THREE.Vector3(), _pw = { w: 0, s: 0 }, _gl = new THREE.Vector3(), _gp = new THREE.Vector3();
const _hit = {}, _near = new THREE.Vector3(), _t1 = new THREE.Vector3(), _t2 = new THREE.Vector3(), _t3 = new THREE.Vector3(), _bc = new THREE.Vector3(), _s1 = new THREE.Vector3(), _s2 = new THREE.Vector3(), _s3 = new THREE.Vector3();

const STERNUM = [ 'manubrium', 'sternum_body', 'xiphoid_process' ];

export class MuscleMotion {
  // viewer: the Viewer; data: motions.json; muscleIds: the acting part; group: what a group's card plays (data.plays), or none
  constructor( viewer, data, muscleIds, group = null ) {
    this.v = viewer;
    // the parts a Play reckons with: the view's own, and where the bones layer is left out its bones too, which are never
    // drawn (js/viewer.js playParts, 2026-12-22)
    this.parts = viewer.playParts ? new Map( [ ...viewer.parts, ...viewer.playParts ] ) : viewer.parts;
    this.data = data;
    // a group (muscleIds: its members): the movement its muscles share, and those that make it (tools/motions/groups.py)
    this.acting = new Set( group ? group.acting : [ muscleIds ].flat() );
    const ids = group ? group.motions : [ ...new Set( [ muscleIds ].flat().flatMap( ( id ) => data.muscles?.[ id ] || [] ) ) ];
    const all = ids.map( ( id ) => ( { id, ...data.motions[ id ] } ) );
    this.motions = all.filter( ( m ) => data.joints?.[ m.joint ] )
      // the joint furthest out first: its turn is made in the resting frame, then the ones nearer the body carry it
      .sort( ( a, b ) => ( a.order ?? data.joints[ a.joint ].order ?? 0 ) - ( b.order ?? data.joints[ b.joint ].order ?? 0 ) );
    // (2026-12-18) a muscle that moves no joint (the diaphragm, a sphincter, the face's muscles): it shortens toward
    // its fixed end, {kind: "contract", muscle, fixed: [x, y, z], axis?: [x, y, z], radial?: true, amount?: 0.2, slit?: _slitAt,
    // swell?: how much of the usual swelling it shows, 0 for a sphincter: round a ring's middle it would widen the opening}
    this.contracts = all.filter( ( m ) => m.kind === 'contract' && viewer.parts.has( m.muscle ) );
    // (the two halves of a ring or a sheet act as one: the lips, the back of the scalp: each half's list names both)
    for ( const c of this.contracts ) this.acting.add( c.muscle );
    // every muscle with the same action shortens with it; every one with the opposite action is stretched
    const on = new Set( [ ...this.motions, ...this.contracts ].map( ( m ) => m.id ) );
    const off = new Set( all.map( ( m ) => m.opposite ).filter( Boolean ) );
    this.shortening = new Set( [ ...this.acting ].filter( ( id ) => viewer.parts.has( id ) ) );
    this.stretched = new Set();
    // (2026-12-19, the person: a muscle plays its primary movement only; its other actions are "helps", and it joins
    // the Play of the muscle whose primary movement that is, squeezing as a helper)
    const lists = {};
    for ( const src of [ data.muscles || {}, data.helps || {} ] ) for ( const [ id, l ] of Object.entries( src ) ) lists[ id ] = [ ...( lists[ id ] || [] ), ...l ];
    for ( const [ id, list ] of Object.entries( lists ) ) {
      if ( ! viewer.parts.has( id ) ) continue;
      // (one that works with a part of the movement and against another does neither: the tibialis anterior turns the sole
      // inwards as the tibialis posterior does, and lifts the foot that this one lowers)
      const with_ = list.some( ( m ) => on.has( m ) ), against = list.some( ( m ) => off.has( m ) );
      if ( with_ && ! against ) this.shortening.add( id );
      else if ( against && ! with_ ) this.stretched.add( id );
    }
    // (2026-12-18) a muscle whose action plays several movements at full range at once (the sternocleidomastoid:
    // the neck's whole tilt and turn) plays a share of each: motions.json "scale": { muscle id: share }
    const sc = [ ...this.acting ].map( ( id ) => data.scale?.[ id ] ).filter( ( x ) => x > 0 );
    this.scale = sc.length ? Math.min( ...sc ) : 1;
    // (person, 2026-12-22: "If muscles pull other muscles then show it") the joins the acting muscles pull on
    this.chain = this._chain( data.joins );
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
  // (with their tendons, where such a one is a part of its own: data.tendons, { tendon: [its muscles] }; tools/motions/attached.py)
  get affected() {
    const on = new Set( [ ...this.shortening, ...this.stretched, ...this.pulled ] );
    for ( const [ id, of ] of Object.entries( this.data.tendons || {} ) ) if ( this.v.parts.has( id ) && of.some( ( m ) => on.has( m ) ) ) on.add( id );
    return on;
  }
  // the parts that others pull along by more than 1 mm at the full action: led, all of them; pulled, those that neither
  // work with the movement nor against it
  get led() {
    if ( ! this._led ) {
      const by = this.chain.some( ( j ) => j.lead.length ) ? [ ...this._planFull() ] : [];
      this._led = new Set( by.filter( ( [ id, e ] ) => ! this.acting.has( id ) && e.pull?.some( ( q ) => q.led && q.by.some( ( d ) => d.length() > 0.001 ) ) ).map( ( [ id ] ) => id ) );
    }
    return this._led;
  }
  get pulled() { return new Set( [ ...this.led ].filter( ( id ) => ! this.shortening.has( id ) && ! this.stretched.has( id ) ) ); }

  // Joins: where parts hold on to one another with no bone between them (the muscles that meet at the corner of the
  // mouth, a muscle on another one's tendon). When one of them pulls there, the others go along:
  //   at:    the place, or a line of points when they meet along a line
  //   parts: { part id: { fixed: [x,y,z] or a line of points, the end that stays (else its own contract's), reach: how far from the place the
  //            pull is felt, in metres (else to its far end; 0: it pulls here but is not pulled along), leads: false when it only goes along here
  //            (true: it pulls here although its model ends short of the place),
  //            on: the bones it is fastened to (true: all): what lies on them stays, next to them it goes less } }, or a list of ids
  //   move:  { acting muscle id: [x,y,z] or one for each point of the line } how far the place goes at the full action (else as the muscle shortens)
  //   between: [ bone, bone ] a line that hangs between two bones, the linea alba between the sternum and the pubis: when bones
  //            move it goes evenly from the one's movement to the other's, whichever rib each of its points lies nearest to
  // The order they are worked out in: first the joins of the acting muscles, then the joins of the parts those pull
  // on, and so on; last the joins no acting muscle reaches, which matter when bones carry their parts apart (the
  // corner of the mouth when the jaw opens).
  _chain( joins ) {
    const out = [], left = [];
    for ( const [ id, j ] of Object.entries( joins || {} ) ) {
      const at = ( typeof j.at?.[ 0 ] === 'number' ? [ j.at ] : j.at || [] ).map( ( a ) => new THREE.Vector3( ...a ) );
      const own = Array.isArray( j.parts ) ? Object.fromEntries( j.parts.map( ( p ) => [ p, {} ] ) ) : j.parts || {};
      const parts = Object.entries( own ).filter( ( [ p ] ) => this.parts.get( p )?.def?.bbox );
      // (the sheets that share a line between two bones go by the same bones, those near the whole of them: the rectus and the
      // transversus over one another did not count the same ribs, and slid apart)
      if ( j.between ) {
        const own = parts.map( ( [ p ] ) => this.parts.get( p ) ), of = ( far, k ) => far( ...own.map( ( q ) => q.def.bbox[ far === Math.min ? 'min' : 'max' ][ k ] ) );
        const box = { min: [ 0, 1, 2 ].map( ( k ) => of( Math.min, k ) ), max: [ 0, 1, 2 ].map( ( k ) => of( Math.max, k ) ) };
        for ( const q of own ) q._skinBox = box;
      }
      if ( at.length && parts.length > ( j.move ? 0 : 1 ) ) left.push( { id, at, parts, move: j.move || {}, between: j.between } );
    }
    const lead = new Set( this.acting );
    // (a part pulls only where it reaches, within 2 cm: one half of the lips does not pull the other half's corner by itself;
    // leads: true: it pulls here through a sheet that is not drawn, the flat belly muscles on the linea alba)
    const pulls = ( j, p ) => { const b = this.parts.get( p ).def.bbox, leads = j.parts.find( ( [ q ] ) => q === p )[ 1 ].leads; return lead.has( p ) && leads !== false && ( leads === true || j.at.some( ( a ) => Math.hypot( ...a.toArray().map( ( x, k ) => Math.max( 0, b.min[ k ] - x, x - b.max[ k ] ) ) ) < 0.02 ) ); };
    while ( left.length ) {
      const now = left.filter( ( j ) => j.parts.some( ( [ p ] ) => pulls( j, p ) ) );
      if ( ! now.length ) break;
      for ( const j of now ) { left.splice( left.indexOf( j ), 1 ); out.push( Object.assign( j, { lead: j.parts.map( ( [ p ] ) => p ).filter( ( p ) => pulls( j, p ) ) } ) ); }
      for ( const j of now ) for ( const [ p ] of j.parts ) lead.add( p );
    }
    for ( const j of left ) out.push( Object.assign( j, { lead: [] } ) );
    return out;
  }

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

  // the bones a motion moves: its own list, else its joint's (content/joints.json). Only the right arm is modelled; where its
  // left twins are in the view (js/joined.js, for the back's left muscles) they go with the trunk as the right ones do: left
  // behind, they held the left trapezius up in the air while the back bent forwards
  moving( m ) {
    const known = ( this._moving ||= new Map() ).get( m );
    if ( known ) return known;
    const l = m.moving || this.data.joints[ m.joint ].moving || [];
    const twins = l.includes( 'manubrium' ) ? l.map( ( id ) => id.replace( /_r$/, '_l' ) ).filter( ( id ) => this.parts.get( id )?.def.mirror_of && ! l.includes( id ) ) : [];
    const all = twins.length ? [ ...l, ...twins ] : l;
    this._moving.set( m, all );
    return all;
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

  // What the Play's picture has to hold (js/play_view.js): points, the corners of the acting muscles' boxes, of the places
  // they pull on and of the moving bones' on their way, in the model's own frame; and way, the longest way that any of what
  // they move goes (none: a muscle that only shortens)
  extent() {
    const out = [], c = new THREE.Vector3(), parts = this.parts, lead = this.lead, first = new Map(), way = new THREE.Vector3(), d = new THREE.Vector3();
    this.lead = 1;
    const corners = ( b, M, id ) => {
      for ( let k = 0; b && k < 8; k ++ ) {
        c.set( b[ k & 1 ? 'max' : 'min' ][ 0 ], b[ k & 2 ? 'max' : 'min' ][ 1 ], b[ k & 4 ? 'max' : 'min' ][ 2 ] );
        if ( M ) c.applyMatrix4( M );
        out.push( c.x, c.y, c.z );
        if ( ! id ) continue;
        const at = first.get( id + k );
        if ( ! at ) first.set( id + k, c.clone() ); else if ( d.copy( c ).sub( at ).length() > way.length() ) way.copy( d );
      }
    };
    for ( const id of this.acting ) corners( parts.get( id )?.def.bbox );
    // (the places it pulls on: the corner of the mouth, the eyebrow)
    for ( const j of this.chain ) {
      const ways = j.lead.filter( ( p ) => this.acting.has( p ) && j.move[ p ] ).map( ( p ) => j.move[ p ] );
      if ( ! ways.length ) continue;
      for ( const a of j.at ) corners( { min: [ a.x - 0.01, a.y - 0.01, a.z - 0.01 ], max: [ a.x + 0.01, a.y + 0.01, a.z + 0.01 ] } );
      for ( const w of ways ) for ( const q of Array.isArray( w[ 0 ] ) ? w : [ w ] ) if ( d.fromArray( q ).length() > way.length() ) way.copy( d );
    }
    for ( const t of [ 0, 0.25, 0.5, 0.75, 1 ] ) {
      const at = new Map();
      for ( const m of this.motions ) {
        const M = this._turn( m, t );
        for ( const id of this.moving( m ) ) if ( parts.has( id ) ) at.set( id, at.has( id ) ? M.clone().multiply( at.get( id ) ) : M );
      }
      for ( const [ id, M ] of at ) corners( parts.get( id ).def.bbox, M, id );
    }
    this.lead = lead;
    return { points: new Float32Array( out ), way: way.length() ? way : null };
  }

  // the plan at t: part id -> { M: its whole turn (or null), bends: [ { j, M, band } ], k: thicker (+) or thinner (-) }
  _plan( t ) {
    const plan = new Map();
    const get = ( id ) => plan.get( id ) || plan.set( id, { M: null, bends: [], k: 0 } ).get( id );
    // (a bone's turn by the motions alone, for the ligaments that bring their own shares: a bone outside the view has no plan)
    const turns = new Map(), turn = ( bone ) => {
      if ( ! turns.has( bone ) ) { let T = null; for ( const m of this.motions ) if ( this.moving( m ).includes( bone ) ) { const M = this._turn( m, t ); T = T ? M.multiply( T ) : M; } turns.set( bone, T ); }
      return turns.get( bone );
    };
    for ( const m of this.motions ) {
      const j = this.data.joints[ m.joint ];
      const M = this._turn( m, t );
      const whole = ( id ) => { const e = get( id ); e.M = e.M ? M.clone().multiply( e.M ) : M; };
      const moving = this.moving( m );
      for ( const id of moving ) if ( this.parts.has( id ) ) whole( id ); // (content/joints.json keeps the list on the joint)
      // (person 2026-12-19 and 2026-12-22: "all layers should animate when they are turned on. The ligaments on fingers
      // are static when playing animation") every other layer's part that lies by a moving bone goes with the bones:
      // each of its points follows the bones nearest to it (as a muscle across two joints does, below). The rule is
      // by what a part is not (not a bone, a cartilage, a tooth, a muscle), so a new layer (vessels, organs) is carried
      // with no change here. A part whose box comes nowhere near a moving bone's box is passed by at once.
      let mvBoxes = null;   // (made only when another layer is in the view)
      const boxes = () => ( mvBoxes ||= moving.map( ( b ) => this.parts.get( b )?.def.bbox ).filter( Boolean ) );
      const nearMoving = ( part ) => { const b = part.def.bbox; return !! b && boxes().some( ( c ) => [ 0, 1, 2 ].every( ( k ) => c.min[ k ] < b.max[ k ] + 0.03 && b.min[ k ] < c.max[ k ] + 0.03 ) ); };
      for ( const [ id, part ] of this.parts ) {
        if ( this.drape?.has( id ) ) continue;   // (its shape comes ready made, below)
        if ( carried( part ) ) {
          const own = ownShares( part );   // (a ligament that brings its own shares goes by its own bones: js/follow_shares.js)
          if ( own ) { if ( own.bones.some( ( b ) => moving.includes( b ) ) ) get( id ).bends.push( { j, M, band: 0 } ); continue; }
          if ( ! part.mesh || ! nearMoving( part ) ) continue;
          if ( this._skinBones( part ).some( ( b ) => moving.includes( b.id ) ) ) get( id ).bends.push( { j, M, band: j.band || 0.02 } );
          continue;
        }
        if ( part.def.layer !== 'muscle' ) continue;
        const { lo, hi } = this._span( part, j );
        // (2026-12-18) which side of the joint's plane decides only for a muscle that touches no bone on the other
        // side: a short hip rotator lies wholly below the hip's centre yet starts on the pelvis, so it bends too
        const touch = this._touching( id, part );
        // (2026-12-22: a bone up to 5.5 mm away that stays still holds the muscle too. The adductor brevis lies 5 mm off the
        // pubis it starts on: it turned with the thigh as one stiff piece, into the hip bone)
        const onMoving = [ ...touch ].some( ( b ) => moving.includes( b ) ), onStill = [ ...part._near || touch ].some( ( b ) => ! moving.includes( b ) );
        // (person 2026-12-18: "some animations move entire muscle sections that aren't used or affected") only the
        // muscles that act, are stretched, or ride on a moving bone move; the rest stay put whichever side of the
        // joint's plane they lie (the serratus and the pectoralis minor went round with the arm)
        // (a view without any bones gives no bone to ride on: there the side of the joint's plane decides, as before.
        // With bones in the view a muscle on no bone at all, the bulbospongiosus, stays still: it swung round with the back)
        if ( ( touch.size || ( this._bonesShown ??= [ ...this.parts.values() ].some( ( q ) => isBone( q ) && q.mesh ) ) ) && ! onMoving && ! this.shortening.has( id ) && ! this.stretched.has( id ) ) continue;
        if ( hi <= 0 && ! onMoving ) continue;
        if ( lo >= 0 && ! onStill ) whole( id );
        else get( id ).bends.push( { j, M, band: j.band || 0.02 } );
      }
    }
    for ( const c of this.contracts ) {
      const e = get( c.muscle );
      e.contract = { c, t: this._share( c, t ) };
      if ( c.over ) e.glide = Math.abs( e.contract.t );   // (a sheet that slides over the muscles under it: the platysma)
    }
    // a muscle across two joints or more (the back's long muscles along the spine, a sheet between the ribs, the
    // trapezius over the clavicle's two joints): each point follows the bones nearest to it (blended), not the cut
    // of one joint plane after another (which tore a broad sheet such as the trapezius)
    for ( const [ id, e ] of plan ) {
      if ( ! e.bends.length ) continue;
      const own = ownShares( this.parts.get( id ) );
      if ( own ) { Object.assign( e, ownTurns( own, turn ) ); if ( ! e.own ) e.bends = []; continue; }
      const part = this.parts.get( id ), bones = part && this._carriers( part );
      if ( ! bones?.length ) continue;
      e.skin = { bones, M: new Map() };
      e.M = null; // (the bones' own turns carry it)
      for ( const b of e.skin.bones ) e.skin.M.set( b.id, plan.get( b.id )?.M || null );
    }
    // (2026-12-21, the person: everything moves as in life) a costal cartilage bends between its rib and the sternum
    // (ribs 8-10: the cartilage above), as the living cartilage does (its elasticity lets the chest move: Wikipedia
    // "Costal cartilage"): each point follows the nearest of those bones, blended (the muscles' skinning above), so
    // its ends stay on its rib and on the sternum (tools/motions/sternum.py carries the sternum with the ribs)
    // from the 6th, the cartilage joins the one above (interchondral joints; ribs 8-10 reach the sternum only through it), which bends too; a point that follows it follows that one's own
    // blend there, so each point's weights come down to ribs and sternum (clip check: 2 mm apart otherwise)
    for ( const [ id, part ] of this.parts ) {
      const r = /^cartilage\.costal_(\d+)_([rl])$/.exec( id );
      if ( ! r || ! part.mesh ) continue;
      const ids = this._cartRigid( id );
      if ( ! ids.some( ( b ) => plan.get( b )?.M ) && ! plan.get( id )?.M ) continue;
      const e = get( id );
      e.skin = { bones: ids.map( ( b ) => ( { id: b } ) ), M: new Map(), cart: id };
      e.M = null;
      for ( const b of ids ) e.skin.M.set( b, plan.get( b )?.M || null );
    }
    if ( this.chain.length ) this._pull( plan, t, get );
    const u = this.motions.length || this.contracts.length ? t : 0;
    for ( const id of this.shortening ) get( id ).k = THICKEN * u;
    for ( const id of this.stretched ) get( id ).k = - THIN * u;
    for ( const c of this.contracts ) get( c.muscle ).k *= c.swell ?? 1;
    if ( this.drape ) for ( const id of this.drape.parts.keys() ) if ( this.parts.has( id ) ) plan.set( id, { M: null, bends: [], k: 0, drape: this.drape } );
    return plan;
  }

  // the plan at the full action, only to read from (whatever stands now, also on the way to a Play's start, stays)
  _planFull() {
    const lead = this.lead;
    this.lead = 1;
    const plan = this._plan( this.far );
    this.lead = lead;
    return plan;
  }

  // how much of a contraction is done at t: {from, to} (else 0 .. 1; below 0: longer than at rest, the lid's lifter with
  // the eye closed). A Play that starts away from rest eases there first (lead)
  _share( c, t ) { return ( ( c.from ?? 0 ) + ( ( c.to ?? 1 ) - ( c.from ?? 0 ) ) * t ) * this.lead; }
  // where the Play is furthest from rest: at its end, or (the eye closed, then opened) at its start
  get far() { const c = this.contracts[ 0 ]; return c && Math.abs( c.from ?? 0 ) > Math.abs( c.to ?? 1 ) ? 0 : 1; }

  // The joins at t: how far each place goes, and what each part there still lacks to go as far.
  _pull( plan, t, get ) {
    const was = this.plan;
    this.plan = plan;   // (a point on a bent cartilage asks for the cartilage's own plan)
    // where a part, moved as the plan has it so far, takes a point of the place
    const own = ( id, J ) => { const e = plan.get( id ), P = new THREE.Vector3().copy( J ); if ( ! e ) return P; this._bendOwn( this.parts.get( id ), e, J, P ); if ( e.pull ) this._pulls( this.parts.get( id ), e, J, P ); return e.M ? P.applyMatrix4( e.M ) : P; };
    for ( const j of this.chain ) for ( const [ id, o ] of j.parts ) {
      const c = j.lead.includes( id ) && plan.get( id )?.contract;
      if ( c ) ( c.joins ||= [] ).push( { key: j.id, at: j.at, ...this._hold( j, id, o, j.at[ j.at.length >> 1 ] ) } );
    }
    const ring = ( id ) => this.acting.has( id ) && !! plan.get( id )?.contract?.c.slit;
    for ( const j of this.chain ) {
      const mid = j.at[ j.at.length >> 1 ];
      // each point of the place goes with those who pull; two that pull together do not add up past the stronger one.
      // With nobody pulling, it settles between its parts (each an equal spring)
      const ends = j.between && this.motions.length && this.parts.has( j.between[ 0 ] ) ? j.between.map( ( b ) => plan.get( b )?.M ) : null;
      const to = j.at.map( ( J, i ) => {
        const D = new THREE.Vector3(); let most = 0;
        if ( ends ) {
          const s = i / ( j.at.length - 1 ), [ A, B ] = ends.map( ( M ) => ( M ? J.clone().applyMatrix4( M ) : J.clone() ) );
          return A.lerp( B, smooth( 0, 1, s ) );
        }
        const from = j.lead.length ? j.lead : j.parts.map( ( [ p ] ) => p );
        for ( const id of from ) {
          const c = plan.get( id )?.contract?.c, mv = j.move[ id ], d = new THREE.Vector3(), done = c ? this._share( c, t ) : t;
          if ( mv && this.acting.has( id ) ) d.set( ...( Array.isArray( mv[ 0 ] ) ? mv[ i ] : mv ) ).multiplyScalar( done );
          else if ( c && ! c.slit && this.acting.has( id ) ) {
            d.set( ...c.fixed ).sub( J );
            if ( ! c.radial ) { const ax = _v1.set( ...( c.axis || this._axisFrom( this.parts.get( id ), _v2.set( ...c.fixed ) ) ) ).normalize(); d.copy( ax.multiplyScalar( d.dot( ax ) ) ); }
            d.multiplyScalar( ( c.amount ?? 0.2 ) * done );
          } else d.copy( own( id, J ) ).sub( J );
          D.add( d ); most = Math.max( most, d.length() );
        }
        if ( ! j.lead.length ) D.multiplyScalar( 1 / from.length );
        else if ( D.length() > most ) D.setLength( most );
        return D.add( J );
      } );
      const add = [], c0 = this.contracts[ 0 ];
      for ( const [ id, o ] of j.parts ) {
        if ( o.reach === 0 ) continue;   // (it pulls here, but is not pulled along)
        if ( ring( id ) && j.lead.length && j.lead.every( ring ) ) continue;   // (each half of the lips closes by itself: pulled by the other half too, the middle went twice as far)
        const e = plan.get( id ), back = e?.M ? e.M.clone().invert() : null;
        const by = j.at.map( ( J, i ) => { const at = own( id, J ), T = to[ i ].clone().sub( at ); return back ? T.transformDirection( back ).multiplyScalar( to[ i ].distanceTo( at ) ) : T; } );
        if ( by.every( ( d ) => d.length() < 1e-6 ) ) continue;
        add.push( [ id, { key: j.id, led: j.lead.length > 0 && ! ends, at: j.at, by, ...this._hold( j, id, o, mid ) } ] );
      }
      if ( j.lead.length && ! this.motions.length ) for ( const [ id, o ] of j.parts ) if ( o.reach !== 0 && o.glide !== false ) get( id ).glide = c0 ? Math.abs( this._share( c0, t ) ) / Math.max( Math.abs( c0.from ?? 0 ), Math.abs( c0.to ?? 1 ) ) : t;   // (the bones stay: over them)
      // (all of them found before any is added: they share the place)
      for ( const [ id, q ] of add ) { const e = get( id ); ( e.pull ||= [] ).push( q ); }
    }
    this.plan = was;
  }

  // what keeps a part from going along whole: its own fixed end, or the distance at which the pull is no longer felt
  _hold( j, id, o, mid ) {
    const cache = ( this._holds ||= new Map() ), key = j.id + '|' + id, core = o.core ?? JOIN_CORE;
    let h = cache.get( key );
    if ( h ) return h;
    const c = ( this.data.muscles?.[ id ] || [] ).map( ( m ) => this.data.motions?.[ m ] ).find( ( m ) => m?.kind === 'contract' && ! m.radial );
    const fixed = o.fixed || ( o.reach == null && c?.fixed );
    if ( fixed ) h = { fixed: ( typeof fixed[ 0 ] === 'number' ? [ fixed ] : fixed ).map( ( p ) => new THREE.Vector3( ...p ) ), mid, core };
    else {
      // to its far end; a ring of two halves (the lips) as one, or the halves would part at the midline
      let far = o.reach;
      if ( far == null ) {
        const twin = id.replace( /_([rl])$/, ( m, x ) => ( x === 'r' ? '_l' : '_r' ) );
        far = 0;
        for ( const p of twin !== id && j.parts.some( ( [ q ] ) => q === twin ) ? [ id, twin ] : [ id ] ) { const a = this._restOf( this.parts.get( p ) ); for ( let i = 0; i < a.length; i += 3 ) far = Math.max( far, Math.hypot( a[ i ] - mid.x, a[ i + 1 ] - mid.y, a[ i + 2 ] - mid.z ) ); }
      }
      h = { reach: far, mid, core };
    }
    if ( o.on ) h.on = this._skinBones( this.parts.get( id ) ).filter( ( b ) => o.on === true || o.on.includes( b.id ) );
    cache.set( key, h );
    return h;
  }

  // a resting point's share of a pull (0 at the end that stays .. 1 at the place) and the nearest spot of the place
  // (its line's stretch and how far along it), kept by the point's index as the other weights are
  _pullAt( part, q, R0, out ) {
    const vx = this._vx, ix = vx && this._ix( part, vx );
    let a = null;
    if ( ix ) { const all = ix.pull ||= new Map(); a = all.get( q.key ); if ( ! a ) all.set( q.key, a = new Float32Array( vx.n * 2 ).fill( -1 ) ); if ( a[ vx.i * 2 ] >= 0 ) { out.w = a[ vx.i * 2 ]; out.s = a[ vx.i * 2 + 1 ]; return out; } }
    let best = Infinity, s = 0;
    const onto = ( line, near ) => {   // (the nearest spot of a line of points)
      best = Infinity;
      for ( let k = 0; k < Math.max( 1, line.length - 1 ); k ++ ) {
        const A = line[ k ], B = line[ k + 1 ] || A, L = _v2.copy( B ).sub( A ), n = L.lengthSq();
        const u = n > 0 ? Math.min( 1, Math.max( 0, _v3.copy( R0 ).sub( A ).dot( L ) / n ) ) : 0, x = _v3.copy( A ).addScaledVector( L, u ), d = x.distanceTo( R0 );
        if ( d < best ) { best = d; s = k + Math.min( u, 0.9999 ); near.copy( x ); }
      }
      return near;
    };
    const held = q.fixed && onto( q.fixed, _v4 ), near = onto( q.at, _v1 );
    let w;
    if ( held ) { const L = _v2.copy( near ).sub( held ), n = L.length(); w = n > q.core ? _v3.copy( R0 ).sub( held ).dot( L ) / ( n * ( n - q.core ) ) : 0; }
    else w = q.reach > q.core ? 1 - ( best - q.core ) / ( q.reach - q.core ) : 0;
    // (what lies on a bone stays on it, within 2.5 mm as in _skinWeights; from there it goes more and more)
    if ( w > 0 && q.on?.length ) { let d = 1; for ( const b of q.on ) d = this._nearest( b, R0.x, R0.y, R0.z, d ); w = Math.min( 1, w ) * smooth( 0.0025, 0.0025 + ( q.fixed ? 0.01 : ( q.reach - q.core ) / 2 ), Math.sqrt( d ) ); }
    out.w = Math.min( 1, Math.max( 0, w ) ); out.s = s;
    if ( a ) { a[ vx.i * 2 ] = out.w; a[ vx.i * 2 + 1 ] = s; }
    return out;
  }

  // (2026-12-22, the person: "muscles are still clipping through bones", "clipping each other") a muscle's own middle
  // line. It swelled round a line along the longest side of its box, straight up and down: a slanting muscle was
  // shifted sideways into its neighbours. Now: the long axis of its shape (from its surface), cut into slices, each
  // with its middle (m1, m2), the turn of its wide way (th) and half its thickness (thin).
  _middle( part ) {
    if ( part._middle ) return part._middle;
    const a = this._restOf( part ), ix = part.mesh.geometry.index?.array, n = ix ? ix.length : a.length / 3, T = [], c = [ 0, 0, 0 ];
    let W = 0, V = 0;
    for ( let i = 0; i < n; i += 3 ) {   // the triangles' middles, weighed by their areas
      const A = 3 * ( ix ? ix[ i ] : i ), B = 3 * ( ix ? ix[ i + 1 ] : i + 1 ), C = 3 * ( ix ? ix[ i + 2 ] : i + 2 );
      const ux = a[ B ] - a[ A ], uy = a[ B + 1 ] - a[ A + 1 ], uz = a[ B + 2 ] - a[ A + 2 ], vx = a[ C ] - a[ A ], vy = a[ C + 1 ] - a[ A + 1 ], vz = a[ C + 2 ] - a[ A + 2 ];
      const w = Math.hypot( uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx ) / 2;
      const m = [ 0, 1, 2 ].map( ( k ) => ( a[ A + k ] + a[ B + k ] + a[ C + k ] ) / 3 );
      T.push( [ m, w ] ); W += w;
      V += ( a[ A ] * ( a[ B + 1 ] * a[ C + 2 ] - a[ B + 2 ] * a[ C + 1 ] ) + a[ A + 1 ] * ( a[ B + 2 ] * a[ C ] - a[ B ] * a[ C + 2 ] ) + a[ A + 2 ] * ( a[ B ] * a[ C + 1 ] - a[ B + 1 ] * a[ C ] ) ) / 6;
      for ( let k = 0; k < 3; k ++ ) c[ k ] += m[ k ] * w;
    }
    for ( let k = 0; k < 3; k ++ ) c[ k ] /= W || 1;
    const dot = ( u, v ) => u[ 0 ] * v[ 0 ] + u[ 1 ] * v[ 1 ] + u[ 2 ] * v[ 2 ], unit = ( u ) => { const l = Math.hypot( ...u ) || 1; return u.map( ( x ) => x / l ); };
    const cross = ( u, v ) => [ u[ 1 ] * v[ 2 ] - u[ 2 ] * v[ 1 ], u[ 2 ] * v[ 0 ] - u[ 0 ] * v[ 2 ], u[ 0 ] * v[ 1 ] - u[ 1 ] * v[ 0 ] ];
    const from = ( p ) => [ p[ 0 ] - c[ 0 ], p[ 1 ] - c[ 1 ], p[ 2 ] - c[ 2 ] ];
    const S = [ [ 0, 0, 0 ], [ 0, 0, 0 ], [ 0, 0, 0 ] ];
    for ( const [ m, w ] of T ) { const r = from( m ); for ( let k = 0; k < 3; k ++ ) for ( let l = 0; l < 3; l ++ ) S[ k ][ l ] += w * r[ k ] * r[ l ]; }
    let d = unit( [ 0.3, 1, 0.2 ] );
    for ( let k = 0; k < 60; k ++ ) d = unit( S.map( ( row ) => dot( row, d ) ) );
    const e1 = unit( cross( d, Math.abs( d[ 0 ] ) < 0.8 ? [ 1, 0, 0 ] : [ 0, 1, 0 ] ) ), e2 = cross( d, e1 );
    let lo = Infinity, hi = - Infinity;
    for ( let i = 0; i < a.length; i += 3 ) { const s = dot( from( [ a[ i ], a[ i + 1 ], a[ i + 2 ] ] ), d ); lo = Math.min( lo, s ); hi = Math.max( hi, s ); }
    for ( let k = 0; k < 3; k ++ ) c[ k ] += d[ k ] * ( lo + hi ) / 2;
    const half = Math.max( 1e-6, ( hi - lo ) / 2 ), N = 24, slices = Array.from( { length: N }, () => new Float64Array( 6 ) );
    for ( const [ m, w ] of T ) {
      const r = from( m ), p = dot( r, e1 ), q = dot( r, e2 ), b = slices[ Math.min( N - 1, Math.max( 0, Math.floor( ( dot( r, d ) + half ) / ( 2 * half ) * N ) ) ) ];
      b[ 0 ] += w; b[ 1 ] += w * p; b[ 2 ] += w * q; b[ 3 ] += w * p * p; b[ 4 ] += w * p * q; b[ 5 ] += w * q * q;
    }
    // (2026-12-22) deep: how thick it is at most, from its volume and its surface: a round belly's radius and a half, a sheet's
    // half thickness and a half. A sheet that lies round the trunk has edges far from its middle line; stretched, it drew them
    // in by a share of that: the internal oblique's front edge came 30 mm off the linea alba
    const L = { c, d, e1, e2, half, N, m1: [], m2: [], th: [], thin: [], deep: 3 * Math.abs( V ) / ( W || 1 ) };
    let was = 0;
    for ( let i = 0; i < N; i ++ ) {   // (each slice together with the two on either side, so the line runs smoothly)
      const r = new Float64Array( 6 );
      for ( let k = - 2; k <= 2; k ++ ) if ( slices[ i + k ] ) for ( let l = 0; l < 6; l ++ ) r[ l ] += slices[ i + k ][ l ] * ( 3 - Math.abs( k ) );
      const w = r[ 0 ] || 1e-12, p = r[ 1 ] / w, q = r[ 2 ] / w, pp = r[ 3 ] / w - p * p, pq = r[ 4 ] / w - p * q, qq = r[ 5 ] / w - q * q;
      let th = 0.5 * Math.atan2( 2 * pq, pp - qq );
      while ( th - was > Math.PI / 2 ) th -= Math.PI;
      while ( was - th > Math.PI / 2 ) th += Math.PI;
      was = th;
      L.m1.push( p ); L.m2.push( q ); L.th.push( th );
      L.thin.push( Math.sqrt( 2 * Math.max( 0, ( pp + qq ) / 2 - Math.hypot( ( pp - qq ) / 2, pq ) ) ) );   // (a round belly: its radius)
    }
    L.mid = [ ...L.thin ].sort( ( a, b ) => a - b )[ N / 2 ];
    return ( part._middle = L );
  }

  // one resting point of a part to where it is drawn now, before its whole turn (the mesh's matrix)
  _bendPoint( part, e, R0, P ) {
    if ( e.drape ) return e.drape.point( part.def.id, this._vx, R0, P );
    this._bendOwn( part, e, R0, P );
    if ( e.pull ) this._pulls( part, e, R0, P );
    if ( e.glide ) P.addScaledVector( this._glide( part, R0 ), e.glide );
    return P;
  }

  // the pulls of others on a resting point, added to P
  _pulls( part, e, R0, P ) {
    for ( const q of e.pull ) {
      const { w, s } = this._pullAt( part, q, R0, _pw );
      if ( ! ( w > 0 ) ) continue;
      const k = Math.floor( s ), u = s - k;
      P.addScaledVector( q.by[ k ], w * ( q.by[ k + 1 ] ? 1 - u : 1 ) );
      if ( q.by[ k + 1 ] ) P.addScaledVector( q.by[ k + 1 ], w * u );
    }
    return P;
  }

  // What is pulled slides over the bones and the teeth under it (a lip drawn aside goes round the row of teeth, not
  // through it; a muscle that lies over others slides over them too: a contraction's "over"). How far a resting point
  // ends up from where it would be without them, at the full action (on the way there: its share); worked out once for
  // each point. First the way of all the parts there, evened out over about 4 mm (muscles that touch stay together),
  // then what a thin one still needs over a bump of the bone under it.
  _glide( part, R0 ) {
    const vx = this._vx;
    let a = null;
    if ( vx ) {
      const all = this._glides ||= new WeakMap();
      a = all.get( vx.g );
      if ( ! a ) all.set( vx.g, a = new Float32Array( vx.n * 3 ).fill( NaN ) );
      if ( ! Number.isNaN( a[ vx.i * 3 ] ) ) return _gl.fromArray( a, vx.i * 3 );
    }
    const e = this._full?.get( part.def.id );
    if ( e?.glide && this._own( part, e, R0, _gp ).distanceTo( R0 ) > 0.0003 ) this._lift( part, e, R0, this._glideAt( R0, _gl ) );
    else _gl.set( 0, 0, 0 );
    if ( a ) _gl.toArray( a, vx.i * 3 );
    return _gl;
  }
  _own( part, e, R0, P ) { this._bendOwn( part, e, R0, P ); if ( e.pull ) this._pulls( part, e, R0, P ); return P; }

  // One resting point led along its way in steps of about 1.5 mm: where it would come closer to the bone than it lies
  // at rest it is pushed straight out again, so it goes round an edge as it would in life.
  _slide( part, e, R0, out ) {
    const D = this._own( part, e, R0, _s1 ).sub( R0 ), way = D.length();
    out.set( 0, 0, 0 );
    if ( way <= 0.0003 ) return out;
    let h = this._height( part, R0, _v1, GLIDE );
    if ( h >= GLIDE ) return out;
    const fade = 1 - smooth( 0.007, GLIDE, h ), c = e.contract?.c;
    if ( c?.over && h > 0.002 ) h = 0.002 + ( h - 0.002 ) * 0.4;   // (a wide sheet spans the grooves between the muscles under it: over the next belly it comes closer)
    const shut = c?.slit ? _s3.copy( D ).normalize() : null;       // (the edges of the lips and the eyelids go out, never back open)
    const X = _s2.copy( R0 ), n = Math.min( 10, Math.ceil( way / 0.0015 ) ), far = Math.max( Math.abs( h ), 0.004 ) + 0.003;
    for ( let k = 1; k <= n; k ++ ) {
      X.addScaledVector( D, 1 / n );
      X.lerp( _v3.copy( D ).multiplyScalar( k / n ).add( R0 ), 0.5 );   // (past a bump it comes back to its way, by half of what is left on each step)
      const d = this._height( part, X, _v1, far );
      if ( d < h ) { X.addScaledVector( _v1, h - d ); if ( shut ) X.addScaledVector( shut, Math.max( 0, - ( h - d ) * _v1.dot( shut ) ) ); }
    }
    return out.copy( X ).sub( R0 ).sub( D ).multiplyScalar( fade );
  }

  _glideAt( X, out ) {
    const H = 0.004, key = ( x, y, z ) => ( Math.floor( x / H ) + 512 ) * 1048576 + ( Math.floor( y / H ) + 512 ) * 1024 + Math.floor( z / H ) + 512;
    if ( ! this._glideMap ) {
      const map = this._glideMap = new Map(), was = this._vx, R0 = new THREE.Vector3(), G = new THREE.Vector3();
      this._vx = null;
      for ( const [ id, e ] of this._full ) {
        const part = e.glide && this.parts.get( id );
        if ( ! part?.mesh ) continue;
        const r = this._restOf( part ), step = 3 * Math.max( 1, Math.ceil( r.length / 6000 ) );
        for ( let i = 0; i < r.length; i += step ) {
          this._slide( part, e, R0.set( r[ i ], r[ i + 1 ], r[ i + 2 ] ), G );
          const c = key( R0.x, R0.y, R0.z );
          let m = map.get( c );
          if ( ! m ) map.set( c, m = new Float64Array( 7 ) );   // (the samples' middle, their sum, how many)
          m[ 0 ] += R0.x; m[ 1 ] += R0.y; m[ 2 ] += R0.z; m[ 3 ] += G.x; m[ 4 ] += G.y; m[ 5 ] += G.z; m[ 6 ] ++;
        }
      }
      this._vx = was;
    }
    let W = 0, x = 0, y = 0, z = 0;
    for ( let a = - 2; a <= 2; a ++ ) for ( let b = - 2; b <= 2; b ++ ) for ( let c = - 2; c <= 2; c ++ ) {
      const m = this._glideMap.get( key( X.x + a * H, X.y + b * H, X.z + c * H ) );
      if ( ! m ) continue;
      const q = m[ 6 ], w = Math.exp( - ( ( m[ 0 ] / q - X.x ) ** 2 + ( m[ 1 ] / q - X.y ) ** 2 + ( m[ 2 ] / q - X.z ) ** 2 ) / 2e-5 );
      W += w * q; x += w * m[ 3 ]; y += w * m[ 4 ]; z += w * m[ 5 ];
    }
    return W > 0 ? out.set( x / W, y / W, z / W ) : out.set( 0, 0, 0 );
  }

  // what a part still lacks to lie as high over the bone as at rest, at its points and inside its larger triangles (at
  // most 3 mm), the most that is needed near there: both sides of a thin muscle by the same
  _lift( part, e, X, out ) {
    const H = 0.01, key = ( x, y, z ) => ( Math.floor( x / H ) + 512 ) * 1048576 + ( Math.floor( y / H ) + 512 ) * 1024 + Math.floor( z / H ) + 512;
    if ( ! e.lift ) {
      const map = e.lift = new Map(), was = this._vx, r = this._restOf( part ), T = part.mesh.geometry.index?.array, p = new Float32Array( r.length );
      const R0 = new THREE.Vector3(), P = new THREE.Vector3(), G = new THREE.Vector3(), n = new THREE.Vector3(), n0 = new THREE.Vector3();
      this._vx = null;
      for ( let i = 0; i < r.length; i += 3 ) { this._own( part, e, R0.fromArray( r, i ), P ); if ( P.distanceTo( R0 ) > 0.0003 ) P.add( this._glideAt( R0, G ) ); P.toArray( p, i ); }
      const at = ( A, B, C, f, u, v ) => {
        const to = ( X, q ) => X.set( q[ A ] * f + q[ B ] * u + q[ C ] * v, q[ A + 1 ] * f + q[ B + 1 ] * u + q[ C + 1 ] * v, q[ A + 2 ] * f + q[ B + 2 ] * u + q[ C + 2 ] * v );
        if ( to( P, p ).distanceTo( to( R0, r ) ) < 0.0003 ) return;
        const h = this._height( part, R0, n0, 0.005 );
        if ( h >= 0.005 ) return;
        const up = Math.min( 0.003, h - this._height( part, P, n, Math.max( 0.004, h ) + 0.001 ) );
        // (out on the side it lies on, and not back where it comes from: from the brow's edge the nearest way out was down into the orbit)
        if ( ! ( up > 0.0001 ) || n.dot( n0 ) < 0 || n.dot( G.copy( P ).sub( R0 ).normalize() ) < - 0.5 ) return;
        const c = key( R0.x, R0.y, R0.z );
        let l = map.get( c ); if ( ! l ) map.set( c, l = [] );
        l.push( R0.x, R0.y, R0.z, n.x * up, n.y * up, n.z * up, up );
      };
      for ( let i = 0; i < r.length; i += 3 ) at( i, i, i, 1, 0, 0 );
      for ( let t = 0; T && t < T.length; t += 3 ) {   // (points about 4 mm apart)
        const A = 3 * T[ t ], B = 3 * T[ t + 1 ], C = 3 * T[ t + 2 ], side = ( a, b ) => Math.hypot( r[ a ] - r[ b ], r[ a + 1 ] - r[ b + 1 ], r[ a + 2 ] - r[ b + 2 ] );
        const m = Math.min( 12, Math.ceil( Math.max( side( A, B ), side( B, C ), side( C, A ) ) / 0.004 ) );
        for ( let u = 0; m > 1 && u < m; u ++ ) for ( let v = 0; v < m && v <= m - u; v ++ ) if ( u + v > 0 ) at( A, B, C, 1 - ( u + v ) / m, u / m, v / m );
      }
      this._vx = was;
    }
    let best = 0, l0 = null, k0 = 0;
    for ( let a = - 1; a <= 1; a ++ ) for ( let b = - 1; b <= 1; b ++ ) for ( let c = - 1; c <= 1; c ++ ) {
      const l = e.lift.get( key( X.x + a * H, X.y + b * H, X.z + c * H ) );
      if ( l ) for ( let k = 0; k < l.length; k += 7 ) { const u = l[ k + 6 ] * ( 1 - smooth( 0.002, 0.01, Math.hypot( X.x - l[ k ], X.y - l[ k + 1 ], X.z - l[ k + 2 ] ) ) ); if ( u > best ) { best = u; l0 = l; k0 = k; } }
    }
    if ( l0 ) { const q = best / l0[ k0 + 6 ]; out.x += l0[ k0 + 3 ] * q; out.y += l0[ k0 + 4 ] * q; out.z += l0[ k0 + 5 ] * q; }
    return out;
  }

  // how high a point lies above the nearest bone or tooth (below 0: inside it), at most `far`, and the way out from there (into n)
  _height( part, X, n, far ) {
    if ( ! part._hard ) {
      const list = part._hard = [], b = part.def.bbox, over = this.contracts.some( ( c ) => c.over && c.muscle === part.def.id );
      const twin = part.def.id.replace( /_([rl])$/, ( m, x ) => ( x === 'r' ? '_l' : '_r' ) ), mine = new Set( this.chain.flatMap( ( j ) => j.parts.map( ( [ p ] ) => p ) ) );
      for ( const [ id, q ] of this.parts ) {
        if ( ! q.mesh || ! q.def.bbox || q.aux || mine.has( id ) || ( q.def.layer === 'muscle' && ( ! over || q === part || id === twin ) ) || carried( q ) ) continue;
        const c = q.def.bbox, g = q.mesh.geometry, N = g.getAttribute( 'normal' )?.array;
        if ( ! N || ! g.index || [ 0, 1, 2 ].some( ( k ) => c.min[ k ] > b.max[ k ] + 0.03 || c.max[ k ] < b.min[ k ] - 0.03 ) ) continue;
        list.push( { lo: c.min, hi: c.max, tree: g.boundsTree || ( g._hardTree ||= new MeshBVH( g, { indirect: true } ) ), N, P: this._restOf( q ), T: g.index.array } );
      }
    }
    let best = far, was = null;
    for ( const q of part._hard ) {
      const dx = Math.max( 0, q.lo[ 0 ] - X.x, X.x - q.hi[ 0 ] ), dy = Math.max( 0, q.lo[ 1 ] - X.y, X.y - q.hi[ 1 ] ), dz = Math.max( 0, q.lo[ 2 ] - X.z, X.z - q.hi[ 2 ] );
      if ( dx * dx + dy * dy + dz * dz >= best * best ) continue;
      const h = q.tree.closestPointToPoint( X, _hit, 0, best );
      if ( h && h.distance < best ) { best = h.distance; was = q; _near.copy( h.point ); _near.face = h.faceIndex * 3; }
    }
    if ( ! was ) return far;
    // (which side it is on: by the surface's normal there, between those of the triangle's corners)
    const { N, P, T } = was, A = T[ _near.face ] * 3, B = T[ _near.face + 1 ] * 3, C = T[ _near.face + 2 ] * 3;
    THREE.Triangle.getBarycoord( _near, _t1.fromArray( P, A ), _t2.fromArray( P, B ), _t3.fromArray( P, C ), _bc );
    n.set( N[ A ] * _bc.x + N[ B ] * _bc.y + N[ C ] * _bc.z, N[ A + 1 ] * _bc.x + N[ B + 1 ] * _bc.y + N[ C + 1 ] * _bc.z, N[ A + 2 ] * _bc.x + N[ B + 2 ] * _bc.y + N[ C + 2 ] * _bc.z ).normalize();
    _t1.copy( X ).sub( _near );
    const side = _t1.dot( n ) >= 0 ? 1 : - 1;
    if ( best > 0.0002 ) n.copy( _t1 ).multiplyScalar( side / best );   // (straight away from the nearest spot; right on the surface: its normal)
    return best * side;
  }

  // a resting point thicker or thinner by k: P moved out from (or in to) the muscle's middle line, most half way along.
  // A flat muscle grows thicker, not wider: its wide way grows no more than its thickness does
  _swell( part, k0, R0, P ) {
    const L = this._middle( part ), x = R0.x - L.c[ 0 ], y = R0.y - L.c[ 1 ], z = R0.z - L.c[ 2 ];
    const along = x * L.d[ 0 ] + y * L.d[ 1 ] + z * L.d[ 2 ], u = Math.min( 1, Math.abs( along / L.half ) );
    // (the ends stay on their bones; 2026-12-18: so does every point that lies on a bone, the broad origins
    // such as the gluteus medius on the ilium: no swelling within 3 mm of a bone, all of it from 20 mm)
    let k = k0 * Math.cos( u * Math.PI / 2 ) ** 1.5 * this._free( part, R0 );
    const f = Math.min( L.N - 1, Math.max( 0, ( along + L.half ) / ( 2 * L.half ) * L.N - 0.5 ) ), i = Math.min( L.N - 2, Math.floor( f ) ), v = f - i;
    const at = ( l ) => l[ i ] * ( 1 - v ) + l[ i + 1 ] * v;
    const p = x * L.e1[ 0 ] + y * L.e1[ 1 ] + z * L.e1[ 2 ] - at( L.m1 ), q = x * L.e2[ 0 ] + y * L.e2[ 1 ] + z * L.e2[ 2 ] - at( L.m2 );
    const cs = Math.cos( at( L.th ) ), sn = Math.sin( at( L.th ) ), thin = at( L.thin );
    const most = Math.min( thin, L.deep ), { clamp } = THREE.MathUtils;
    // (2026-12-23) a sheet that lies round the trunk has its middle line inside the trunk: stretched, it did not get thinner but sank
    // into what lies under it, and that came through (the serratus posterior inferior through the lats as the arm turns out)
    if ( k < 0 ) k *= clamp( 5 - 4 * Math.max( thin, L.mid ) / L.deep, 0, 1 );
    const wide = clamp( p * cs + q * sn, - most, most ) * k, thick = clamp( q * cs - p * sn, - L.deep, L.deep ) * k;
    const g1 = wide * cs - thick * sn, g2 = wide * sn + thick * cs;
    _v2.set( L.e1[ 0 ] * g1 + L.e2[ 0 ] * g2, L.e1[ 1 ] * g1 + L.e2[ 1 ] * g2, L.e1[ 2 ] * g1 + L.e2[ 2 ] * g2 );
    // (2026-12-18, the person: neighbouring muscles clipped into each other) a swelling point goes at most a
    // little under half the room to the nearest other muscle (that one may swell towards it too)
    if ( k > 0 ) { const room = this._room( part, R0 ) * 0.45, len = _v2.length(); if ( len > room ) _v2.multiplyScalar( room / len ); }
    P.add( _v2 );
  }

  // the same without the pulls of others: by its bones, its own shortening and swelling
  _bendOwn( part, e, R0, P ) {
    P.copy( R0 );
    if ( e.k ) this._swell( part, e.k, R0, P );
    if ( e.contract ) {
      const { c, t, joins } = e.contract;
      let free = this._free( part, R0, 0.0025, 0.008 ); // (rim on its bones stays: trunk + head/neck threads 2026-12-18)
      // (towards a join it is not held by the bone it passes over: the smile muscle's tip stayed behind by the jaw)
      if ( joins ) for ( const q of joins ) { const w = this._pullAt( part, q, R0, _pw ).w; free += ( 1 - free ) * w * w; }
      const a = ( c.amount ?? 0.2 ) * t * free, F = c.slit ? null : _v1.set( ...c.fixed );
      const d = F && _v2.copy( P ).sub( F );
      if ( c.slit ) P.addScaledVector( this._slitAt( part, c, R0, _v2 ), t );
      else if ( c.radial ) P.copy( F ).addScaledVector( d, 1 - a );
      else {
        const ax = _v3.set( ...( c.axis || this._axisFrom( part, F ) ) ).normalize();
        P.addScaledVector( ax, - d.dot( ax ) * a );
      }
    }
    if ( e.skin ) {
      const sk = e.skin, vx = this._vx, { x, y, z } = P;
      // (each bone's turn, looked up once for all the points)
      if ( ! sk.by || sk.byPlan !== this.plan ) {
        sk.byPlan = this.plan;
        sk.by = sk.bones.map( ( { id } ) => {
          const M = sk.M.get( id ), cart = ! sk.cart && id.startsWith( 'cartilage.costal_' ) && this.plan?.get( id )?.skin;
          return { id, M, m: M?.elements, cart, via: cart && this._cartRigid( id ).map( ( b ) => cart.M.get( b )?.elements ) };
        } );
      }
      const f = vx?.part === part && vx.flat?.of === ( sk.cart || sk.bones ) ? vx.flat : null;
      const w = f ? null : sk.cart ? this._cartW( part, sk, R0 ) : this._skinWeights( part, sk.bones, R0 );
      let X = 0, Y = 0, Z = 0;
      for ( let i = f ? f.at[ vx.i ] : 0, to = f ? f.at[ vx.i + 1 ] : w.length; i < to; i ++ ) {
        const b = sk.by[ f ? f.b[ i ] : w[ i ][ 0 ] ], k = f ? f.k[ i ] : w[ i ][ 1 ], m = b.m;
        // (a muscle on a costal cartilage, the rectus abdominis on the 5th-7th: it goes as the bent cartilage's point there)
        if ( b.cart && f ) {
          let a = 0, c = 0, d = 0;
          for ( let j = f.from[ i ]; j < f.from[ i + 1 ]; j ++ ) {
            const r = b.via[ f.on[ j ] ], u = f.share[ j ];
            if ( r ) { a += ( r[ 0 ] * x + r[ 4 ] * y + r[ 8 ] * z + r[ 12 ] ) * u; c += ( r[ 1 ] * x + r[ 5 ] * y + r[ 9 ] * z + r[ 13 ] ) * u; d += ( r[ 2 ] * x + r[ 6 ] * y + r[ 10 ] * z + r[ 14 ] ) * u; } else { a += x * u; c += y * u; d += z * u; }
          }
          X += a * k; Y += c * k; Z += d * k;
        } else if ( b.cart ) {
          _v3.set( 0, 0, 0 );
          for ( const [ rb, u ] of this._onCart( part, b.id, R0 ) ) { const M = b.cart.M.get( rb ); _v3.addScaledVector( M ? _v4.copy( P ).applyMatrix4( M ) : _v4.copy( P ), u ); }
          X += _v3.x * k; Y += _v3.y * k; Z += _v3.z * k;
        } else if ( m ) {
          X += ( m[ 0 ] * x + m[ 4 ] * y + m[ 8 ] * z + m[ 12 ] ) * k; Y += ( m[ 1 ] * x + m[ 5 ] * y + m[ 9 ] * z + m[ 13 ] ) * k; Z += ( m[ 2 ] * x + m[ 6 ] * y + m[ 10 ] * z + m[ 14 ] ) * k;
        } else { X += x * k; Y += y * k; Z += z * k; }
      }
      return P.set( X, Y, Z );
    }
    for ( const { j, M, band } of e.bends ) {
      const w = this._bendW( j, band, R0 );
      if ( w > 0 ) P.lerp( _v3.copy( P ).applyMatrix4( M ), w );
    }
    return P;
  }

  // A ring that closes a slit (the eyelids, the lips, a sphincter): {slit: [points of the line where its edges meet], reach,
  // across: from one edge to the other, else upwards}. Each point's way at the full action: the edge of the opening goes all the way to that line, what lies further out less,
  // and nothing from `reach` on. How far the edge is from the line, above and below, is read off the part itself.
  _slitAt( part, c, R0, out ) {
    const vx = this._vx, ix = vx && this._ix( part, vx );
    let a = null;
    if ( ix ) { a = ix.slit ||= new Float32Array( vx.n * 3 ).fill( NaN ); if ( ! Number.isNaN( a[ vx.i * 3 ] ) ) return out.fromArray( a, vx.i * 3 ); }
    const line = c.slit, N = 48, [ wx, wy, wz ] = c.across || [ 0, 1, 0 ];
    const near = ( x, y, z ) => {
      let best = Infinity, s = 0, q = null;
      for ( let k = 0; k < line.length - 1; k ++ ) {
        const A = line[ k ], B = line[ k + 1 ], L = [ B[ 0 ] - A[ 0 ], B[ 1 ] - A[ 1 ], B[ 2 ] - A[ 2 ] ];
        const u = Math.min( 1, Math.max( 0, ( ( x - A[ 0 ] ) * L[ 0 ] + ( y - A[ 1 ] ) * L[ 1 ] + ( z - A[ 2 ] ) * L[ 2 ] ) / ( L[ 0 ] ** 2 + L[ 1 ] ** 2 + L[ 2 ] ** 2 ) ) );
        const P = [ A[ 0 ] + L[ 0 ] * u, A[ 1 ] + L[ 1 ] * u, A[ 2 ] + L[ 2 ] * u ], d = Math.hypot( x - P[ 0 ], y - P[ 1 ], z - P[ 2 ] );
        if ( d < best ) { best = d; q = P; s = ( k + u ) / ( line.length - 1 ); }
      }
      return { q, d: best, s, up: ( x - q[ 0 ] ) * wx + ( y - q[ 1 ] ) * wy + ( z - q[ 2 ] ) * wz >= 0 ? 0 : 1 };
    };
    let e = part._slit;   // the opening's half width, on either side, along the line: the inner rim of the part's surface
    if ( ! e ) {
      e = part._slit = [ 0, 1 ].map( () => new Float32Array( N + 1 ).fill( Infinity ) );
      const r = this._restOf( part ), ix = part.mesh.geometry.index?.array, m = ix ? ix.length : r.length / 3, at = [];
      for ( let i = 0; i < r.length; i += 3 ) at.push( near( r[ i ], r[ i + 1 ], r[ i + 2 ] ) );
      for ( let i = 0; i < m; i ++ ) {   // (each side of each triangle, read at every step of the line it spans)
        const j = i % 3 < 2 ? i + 1 : i - 2, A = at[ ix ? ix[ i ] : i ], B = at[ ix ? ix[ j ] : j ];
        if ( A.up !== B.up ) continue;
        const [ a, b ] = A.s < B.s ? [ A, B ] : [ B, A ], w = b.s - a.s;
        for ( let k = Math.ceil( a.s * N ); k <= Math.floor( b.s * N ); k ++ ) e[ a.up ][ k ] = Math.min( e[ a.up ][ k ], w > 1e-9 ? a.d + ( b.d - a.d ) * ( k / N - a.s ) / w : Math.min( a.d, b.d ) );
      }
      for ( const l of e ) for ( let i = 0; i <= N; i ++ ) if ( l[ i ] === Infinity ) l[ i ] = 0;
    }
    const n = near( R0.x, R0.y, R0.z ), f = n.s * N, i = Math.min( N - 1, Math.floor( f ) ), edge = e[ n.up ][ i ] * ( 1 - f + i ) + e[ n.up ][ i + 1 ] * ( f - i );
    const w = n.d < 1e-6 ? 0 : Math.min( edge + 0.002, n.d ) / n.d * Math.max( 0, 1 - Math.max( 0, n.d - edge ) / Math.max( 1e-6, ( c.reach ?? 0.02 ) - edge ) );
    // (a hair past the line, or the two edges, straight between their points, leave slits between them)
    out.set( n.q[ 0 ] - R0.x, n.q[ 1 ] - R0.y, n.q[ 2 ] - R0.z ).multiplyScalar( w * ( 1 + 0.0007 / Math.max( 0.001, n.d ) ) );
    if ( a ) out.toArray( a, vx.i * 3 );
    return out;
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

  // the bones a muscle lies on at rest: one of its points within 4 mm of the bone's surface (part._near: within 5.5 mm)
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
    const b = part.def.bbox, pad = 0.01, R = 0.0055, near = part._near = new Set();
    for ( const [ bid, q ] of this.parts ) {
      if ( ! isBone( q ) || ! q.mesh || ! q.def.bbox || this._beside( id, bid ) ) continue;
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
          if ( l ) for ( const k of l ) { const d = Math.hypot( rest[ k ] - x, rest[ k + 1 ] - y, rest[ k + 2 ] - z ); if ( d < R ) near.add( bid ); if ( d < 0.004 ) { out.add( bid ); break search; } }
        }
      }
    }
    return ( part._touch = out );
  }

  // the room around a resting point: how far it is from another muscle's surface, up to 30 mm (cached). (2026-12-22:
  // to the surface at the nearest point; the distance to the point itself, on a coarse mesh, gave room that is not there)
  _room( part, R0 ) {
    const H = 0.01, key = ( x, y, z ) => ( Math.floor( x / H ) + 512 ) * 1048576 + ( Math.floor( y / H ) + 512 ) * 1024 + Math.floor( z / H ) + 512;
    if ( ! part._muscleHash ) {
      const hash = new Map(), b = part.def.bbox, pad = 0.03;
      for ( const [ id, q ] of this.parts ) {
        if ( q === part || q.def.layer !== 'muscle' || ! q.mesh || ! q.def.bbox ) continue;
        const s = this.saved.get( id ), g = q.mesh.geometry, arr = s?.pos || g.getAttribute( 'position' )?.array, nrm = s?.nrm || g.getAttribute( 'normal' )?.array;
        if ( ! arr || ! nrm ) continue;
        for ( let i = 0; i < arr.length; i += 3 ) {
          const x = arr[ i ], y = arr[ i + 1 ], z = arr[ i + 2 ];
          if ( x < b.min[ 0 ] - pad || x > b.max[ 0 ] + pad || y < b.min[ 1 ] - pad || y > b.max[ 1 ] + pad || z < b.min[ 2 ] - pad || z > b.max[ 2 ] + pad ) continue;
          const c = key( x, y, z );
          let l = hash.get( c ); if ( ! l ) hash.set( c, l = [] );
          l.push( x, y, z, nrm[ i ], nrm[ i + 1 ], nrm[ i + 2 ] );
        }
      }
      part._muscleHash = hash;
      part._roomW = new Map();
    }
    // (perf) a point of the bent mesh is cached by its index, like _free; other points by their place
    const vx = this._vx, ix = vx && this._ix( part, vx );
    if ( ix && ix.r[ vx.i ] >= 0 ) return ix.r[ vx.i ];
    const place = ix ? null : R0.x.toFixed( 5 ) + ',' + R0.y.toFixed( 5 ) + ',' + R0.z.toFixed( 5 );
    let r = place && part._roomW.get( place );
    if ( r != null ) return r;
    let m = 0.03 * 0.03;
    r = 0.03;
    for ( let a = - 3; a <= 3; a ++ ) for ( let c = - 3; c <= 3; c ++ ) for ( let d = - 3; d <= 3; d ++ ) {
      const l = part._muscleHash.get( key( R0.x + a * H, R0.y + c * H, R0.z + d * H ) );
      if ( l ) for ( let k = 0; k < l.length; k += 6 ) {
        const dx = R0.x - l[ k ], dy = R0.y - l[ k + 1 ], dz = R0.z - l[ k + 2 ], dd = dx * dx + dy * dy + dz * dz;
        if ( dd < m ) { m = dd; r = Math.max( 0, dx * l[ k + 3 ] + dy * l[ k + 4 ] + dz * l[ k + 5 ] ); }
      }
    }
    if ( ix ) ix.r[ vx.i ] = r; else part._roomW.set( place, r );
    return r;
  }

  // how free a resting point is to swell or thin: 0 on a bone (an attachment) .. 1 from 20 mm away (cached by point)
  _free( part, R0, lo = 0.003, hi = 0.02 ) {   // (a contract, which slides along the muscle, frees its points within 8 mm: a face muscle lies on bone all along)
    if ( ! part._boneHash ) {
      const H = 0.01, hash = new Map(), b = part.def.bbox, pad = 0.025;
      for ( const [ , q ] of this.parts ) {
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

  // Not every bone near a muscle carries it (motions.json "beside" and "ends", tools/motions/carry.py). The shoulder blade glides
  // over the ribs: it carries no muscle of the ribs and the spine under it.
  _beside( id, bone ) { return !! this.data.beside?.[ id ]?.includes( bone ); }

  // The bones that carry a muscle in this Play: those near it; or, for a strap between the shoulder and the spine while the
  // shoulder moves on the chest, those of its two ends alone (see _skinWeights); "also": so too while one of these bones moves
  _carriers( part ) {
    const ends = this.data.ends?.[ part.def.id ], any = ( moving, bones ) => bones.some( ( b ) => moving.includes( b ) );
    if ( ! ends || ! this.motions.some( ( m ) => { const l = this.moving( m ); return any( l, ends[ 0 ].also || [] ) || any( l, ends[ 1 ].on ) && ! any( l, ends[ 0 ].on ); } ) ) return this._skinBones( part );
    if ( part._endBones ) return part._endBones;
    const all = this._bonesNear( part, ( id ) => ends.some( ( e ) => e.on.includes( id ) ) );
    for ( const b of all ) b.end = ends.findIndex( ( e ) => e.on.includes( b.id ) );
    // (when both of its ends are in the view: "two", how far off each is told by its bones or by the places given; "pow",
    // how far along the strap the pull of the second end is felt: 1 evenly, more and the first half stays lying with the first)
    if ( ! [ 0, 1 ].every( ( e ) => all.some( ( b ) => b.end === e ) ) ) return ( part._endBones = this._skinBones( part ) );
    all.two = ends.map( ( e ) => e.at );
    all.pow = ends[ 1 ].power || 1;
    return ( part._endBones = all );
  }

  // the bones a chain muscle follows: every bone within 3 cm of its box, with points sampled from their meshes
  _skinBones( part ) { return ( part._skinBones ||= this._bonesNear( part, ( id ) => ! this._beside( part.def.id, id ) ) ); }

  _bonesNear( part, counts ) {
    const b = part._skinBox || part.def.bbox, pad = 0.03, out = [];
    for ( const [ id, q ] of this.parts ) {
      if ( ! isBone( q ) || ! q.mesh || ! q.def.bbox || ! counts( id ) ) continue;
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
      out.push( { id, pts, lots: this._lots( pts ) } );
    }
    return out;
  }

  // a bone's points in lots of 48 side by side, each with its box (from, to, least and most of x, y, z), so that the nearest
  // one is found without going through them all
  _lots( pts ) {
    const n = pts.length / 3, size = [ 0, 1, 2 ].map( ( k ) => { let lo = Infinity, hi = - Infinity; for ( let i = k; i < pts.length; i += 3 ) { lo = Math.min( lo, pts[ i ] ); hi = Math.max( hi, pts[ i ] ); } return hi - lo; } ), k = size.indexOf( Math.max( ...size ) );
    const order = Array.from( { length: n }, ( _, i ) => i ).sort( ( a, b ) => pts[ a * 3 + k ] - pts[ b * 3 + k ] ), was = pts.slice(), lots = [];
    order.forEach( ( o, i ) => { for ( let c = 0; c < 3; c ++ ) pts[ i * 3 + c ] = was[ o * 3 + c ]; } );
    for ( let i = 0; i < n; i += 48 ) {
      const l = { from: i * 3, to: Math.min( n, i + 48 ) * 3, min: [ Infinity, Infinity, Infinity ], max: [ - Infinity, - Infinity, - Infinity ] };
      for ( let j = l.from; j < l.to; j ++ ) { l.min[ j % 3 ] = Math.min( l.min[ j % 3 ], pts[ j ] ); l.max[ j % 3 ] = Math.max( l.max[ j % 3 ], pts[ j ] ); }
      lots.push( l );
    }
    return lots;
  }

  // a costal cartilage's own bones (its rib, the sternum or the cartilage above): their points near it
  _cartBones( part, ids ) {
    const key = ids.join( ',' );
    if ( part._cartBones?.key === key ) return part._cartBones.out;
    const b = part.def.bbox, pad = 0.03, out = [];
    for ( const id of ids ) {
      const q = this.parts.get( id );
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
    const q = this.parts.get( cid ), out = new Map();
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

  // the same for a point that belongs to no mesh (a join's, asked for on every frame): kept by where it is
  _cartPoint( cid, R0 ) {
    const all = this._cartPts ||= new Map(), key = cid + ',' + R0.x + ',' + R0.y + ',' + R0.z;
    let w = all.get( key );
    if ( ! w ) all.set( key, w = this._cartAt( cid, R0.x, R0.y, R0.z ) );
    return w;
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
    let w = [ ...( vx ? this._cartAt( cid, R0.x, R0.y, R0.z ) : this._cartPoint( cid, R0 ) ) ];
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
    const m = vx ? this._cartAt( sk.cart, R0.x, R0.y, R0.z ) : this._cartPoint( sk.cart, R0 );
    let w = [ ...m ].map( ( [ b, v ] ) => [ sk.bones.findIndex( ( o ) => o.id === b ), v ] ).filter( ( [ i ] ) => i >= 0 ).sort( ( a, b ) => b[ 1 ] - a[ 1 ] );
    if ( ! w.length ) w = [ [ 0, 1 ] ];
    if ( arr ) arr[ vx.i ] = w;
    return w;
  }

  // The weights of all the points of the mesh being bent (or of a run of lines) in plain lists, side by side: at[ i ] to
  // at[ i + 1 ] are point i's (b: which bone, k: how much), the heaviest first; and for each of them that is a costal
  // cartilage, from[ . ] to from[ . + 1 ], that cartilage's own weights at the point (on: which of its _cartRigid bones,
  // share). (perf 2026-12-22: five bones share a point now, not three, and a list of its own for every point took longer to
  // read than all the rest of the bending)
  _flat( part, sk, src ) {
    const vx = this._vx, of = sk.cart || sk.bones;
    if ( vx.ix.flat?.of === of ) return ( vx.flat = vx.ix.flat );
    const at = new Uint32Array( vx.n + 1 ), b = [], k = [], from = [ 0 ], on = [], share = [], R0 = new THREE.Vector3();
    const carts = sk.bones.map( ( { id } ) => ( ! sk.cart && id.startsWith( 'cartilage.costal_' ) ? this._cartRigid( id ) : null ) );
    for ( let i = 0; i < vx.n; i ++ ) {
      vx.i = i; R0.fromArray( src, i * 3 );
      for ( const [ j, x ] of sk.cart ? this._cartW( part, sk, R0 ) : this._skinWeights( part, sk.bones, R0 ) ) {
        b.push( j ); k.push( x );
        if ( carts[ j ] ) {
          const w = [ ...this._cartAt( sk.bones[ j ].id, R0.x, R0.y, R0.z ) ];
          for ( const [ rb, u ] of w.length ? w : [ [ null, 1 ] ] ) { on.push( carts[ j ].indexOf( rb ) & 255 ); share.push( u ); }   // (255: none, it stays)
        }
        from.push( on.length );
      }
      at[ i + 1 ] = b.length;
    }
    vx.ix.w = [];   // (they stand in the lists now)
    return ( vx.flat = vx.ix.flat = { of, at, b: Uint16Array.from( b ), k: Float64Array.from( k ), from: Uint32Array.from( from ), on: Uint8Array.from( on ), share: Float64Array.from( share ) } );
  }

  // how far a point is from a bone (its nearest point), squared; not below m: m
  _nearest( b, x, y, z, m ) {
    for ( const { from, to, min, max } of b.lots ) {
      const ax = Math.max( min[ 0 ] - x, 0, x - max[ 0 ] ), ay = Math.max( min[ 1 ] - y, 0, y - max[ 1 ] ), az = Math.max( min[ 2 ] - z, 0, z - max[ 2 ] );
      if ( ax * ax + ay * ay + az * az >= m ) continue;
      for ( let k = from; k < to; k += 3 ) {
        const dx = b.pts[ k ] - x, dy = b.pts[ k + 1 ] - y, dz = b.pts[ k + 2 ] - z, d = dx * dx + dy * dy + dz * dz;
        if ( d < m ) m = d;
      }
    }
    return m;
  }

  // a point's weights over those bones: the five nearest, inverse distance to the 4th power less that of the sixth (cached by
  // point). (2026-12-22: of the three nearest alone, one came in or dropped out all at once from one point to the next: a kink
  // in the belly wall as the trunk bends, spikes behind the bent knee; to the 3rd power the muscles behind the bent knee ran
  // half as much again into each other)
  _skinWeights( part, bones, R0 ) {
    const cache = bones.known || ( bones.known = new Map() );
    // (perf: by the point's index while a mesh is bent, see _free)
    const vx = this._vx, ix = vx && this._ix( part, vx );
    if ( ix && ix.bones !== bones ) { ix.bones = bones; ix.w = new Array( vx.n ); }
    if ( ix && ix.w[ vx.i ] ) return ix.w[ vx.i ];
    const key = ix ? null : R0.x.toFixed( 5 ) + ',' + R0.y.toFixed( 5 ) + ',' + R0.z.toFixed( 5 );
    let w = key && cache.get( key );
    if ( w ) return w;
    const { x, y, z } = R0;
    // the weights of the bones of one end (or of all), and how far off the nearest of them is
    const share = ( end ) => {
      const ds = [];   // the six nearest: [ bone, distance ]
      bones.forEach( ( b, i ) => {
        if ( end !== undefined && b.end !== end ) return;
        const most = ds.length < 6 ? Infinity : ds[ 5 ][ 1 ], m = this._nearest( b, x, y, z, most );
        if ( m >= most ) return;
        ds.push( [ i, m ] ); ds.sort( ( a, b ) => a[ 1 ] - b[ 1 ] ); if ( ds.length > 6 ) ds.pop();
      } );
      for ( const d of ds ) d[ 1 ] = Math.sqrt( d[ 1 ] );
      const off = ds[ 0 ][ 1 ];
      // a point lying on a bone (within 2.5 mm, as tests/motion_attach.mjs counts it) goes with that bone alone: a
      // tendon pressed between two bones (the rotator cuff under the acromion, over the head of the humerus) was
      // dragged halfway by the other one (arm thread 2026-12-18)
      if ( off < 0.0025 ) return { off, w: [ [ ds[ 0 ][ 0 ], 1 ] ] };
      const near = ( d ) => 1 / Math.pow( Math.max( d, 0.002 ), 4 ), least = ds.length > 5 ? near( ds.pop()[ 1 ] ) * 0.999 : 0;
      const raw = ds.map( ( [ i, d ] ) => [ i, near( d ) - least ] ).filter( ( [ , x ] ) => x > 0 );
      const sum = raw.reduce( ( a, [ , x ] ) => a + x, 0 ) || 1;
      return { off, w: raw.map( ( [ i, x ] ) => [ i, x / sum ] ) };
    };
    // (2026-12-22: a muscle between the shoulder and the spine shortens and lengthens evenly: a point goes by how far along it
    // lies between its two ends, the outer tenths whole with their own end. By the nearest bone alone all of the way was
    // taken up in one narrow band, which folded: the levator scapulae and the trapezius as the shoulder rises)
    if ( ! bones.two ) w = share().w;
    else {
      const a = share( 0 ), b = share( 1 ), way = ( e, off ) => {
        const at = bones.two[ e ]; let m = at ? Infinity : off * off;
        for ( let i = 0; at && i < at.length; i += 3 ) m = Math.min( m, ( at[ i ] - x ) ** 2 + ( at[ i + 1 ] - y ) ** 2 + ( at[ i + 2 ] - z ) ** 2 );
        return Math.sqrt( m );
      };
      const p = way( 0, a.off ), q = way( 1, b.off ), on = ( e, o ) => ! bones.two[ e ] && o.off < 0.0025;
      const k = on( 0, a ) ? 0 : on( 1, b ) ? 1 : Math.pow( Math.min( 1, Math.max( 0, ( p / ( p + q ) - 0.1 ) / 0.8 ) ), bones.pow );
      w = [ ...a.w.map( ( [ i, x ] ) => [ i, x * ( 1 - k ) ] ), ...b.w.map( ( [ i, x ] ) => [ i, x * k ] ) ].filter( ( [ , x ] ) => x > 0 ).sort( ( p, q ) => q[ 1 ] - p[ 1 ] );
    }
    if ( ix ) ix.w[ vx.i ] = w; else cache.set( key, w );
    return w;
  }

  // t: 0 rest .. 1 the full action
  set( t ) {
    this.t = t;
    const v = this.v;
    this.drape?.pose( this.lead < 1 ? this.lead - 1 : t );
    const plan = this._plan( t );
    for ( const id of this.plan.keys() ) if ( ! plan.has( id ) ) this._reset( id );
    this.plan = plan;
    if ( ! this._full && [ ...plan.values() ].some( ( e ) => e.glide ) ) { this._full = this._planFull(); for ( const e of this._full.values() ) e.k = 0; }
    for ( const [ id, e ] of plan ) {
      const part = v.parts.get( id );
      if ( ! part?.mesh ) continue;
      if ( e.M ) part.mesh.matrix.copy( e.M ); else part.mesh.matrix.identity();
      part.hullMesh.matrix.copy( part.mesh.matrix );
      part.mesh.matrixWorldNeedsUpdate = part.hullMesh.matrixWorldNeedsUpdate = true;
      if ( e.bends.length || e.k || e.contract || e.skin || e.pull || e.glide || e.drape ) this._bendMesh( id, part, e );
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
    const vx = this._vx = { g, n: pos.count, i: 0, part: null, ix: null };
    vx.ix = this._ix( part, vx ); vx.part = part;
    // (perf pass 2) a muscle that only lies across a joint's plane, none of its points past it (the face's muscles
    // for the jaw's joint: 100 of them, all still): nothing to bend, once its weights are known
    // (and one that follows bones none of which turns in this motion: the face's muscles over the still skull)
    if ( ! e.k && ! e.contract && ! e.pull && e.skin && e.skin.bones.every( ( b ) => ! e.skin.M.get( b.id ) ) ) {
      this._vx = null;
      if ( s.bent ) { pos.array.set( s.pos ); pos.needsUpdate = true; if ( nrm && s.nrm ) { nrm.array.set( s.nrm ); nrm.needsUpdate = true; } s.bent = false; g.userData.bent = false; }
      return;
    }
    if ( ! e.k && ! e.contract && ! e.pull && ! e.skin && e.bends.length && e.bends.every( ( b ) => { const a = vx.ix.bw?.get( b.j ); return a && a.left <= 0 && a.max === 0; } ) ) {
      this._vx = null;
      if ( s.bent ) { pos.array.set( s.pos ); pos.needsUpdate = true; if ( nrm && s.nrm ) { nrm.array.set( s.nrm ); nrm.needsUpdate = true; } s.bent = false; g.userData.bent = false; }
      return;
    }
    s.bent = true;
    const f = e.skin && ! e.drape && this._flat( part, e.skin, s.pos );
    if ( e.drape ) e.drape.mesh( id, s.pos, s.nrm, pos.array, nrm?.array );
    else if ( e.own ) e.own.move( s.pos, s.nrm, pos.array, nrm?.array );
    else for ( let i = 0; i < pos.count; i ++ ) {
      vx.i = i;
      R0.fromArray( s.pos, i * 3 );
      this._bendPoint( part, e, R0, P );
      pos.setXYZ( i, P.x, P.y, P.z );
      if ( nrm && s.nrm ) {
        N.fromArray( s.nrm, i * 3 );
        if ( e.skin ) {   // (the normal follows the nearest bone's turn)
          const b = e.skin.by[ f.b[ f.at[ i ] ] ];
          if ( b.M ) N.applyMatrix3( b.nr ||= new THREE.Matrix3().setFromMatrix4( b.M ) ).normalize();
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
    for ( const id of this.plan.keys() ) { const part = this.v.parts.get( id ); if ( part ) part._skinBones = part._endBones = part._boneHash = part._freeW = part._touch = part._near = part._ixs = part._muscleHash = part._roomW = part._hard = null; }
    this._full = this._glides = this._glideMap = this._cartPts = null;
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
          if ( e.own ) { e.own.lines( this.saved.get( id ).pos, src, dst.array, start * 3 ); dst.addUpdateRange( start * 3, n * 3 ); dst.needsUpdate = true; continue; }
          // (perf: the end points' weights cached by index, as a mesh's points; src is this run's own resting copy)
          const vx = this._vx = { g: src, n, i: 0, part: null, ix: null };
          vx.ix = this._ix( part, vx ); vx.part = part;
          if ( e.skin && ! e.drape ) this._flat( part, e.skin, src );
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
