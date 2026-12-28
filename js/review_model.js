// The model during the review: what the
// asked item looks like on the model for each kind, the tap of a "tap it" question judged in the
// part's own frame, and the view she had put back when the panel closes.
//   - name_it: a landmark painted alone on its selected bone (the review's paint); a bone, or a
//     group's members, tinted in the selection blue with nothing selected (the parts list would
//     show the name of a selected bone);
//   - point_it: the part shown and framed, nothing painted, nothing selected; after the answer the
//     right place is shown as in name_it;
//   - while the panel is open the spread is off, and a part she had hidden is shown when asked; a
//     landmark another bone covers gets its bone alone for that question (the notice once a visit).
//     When the panel closes: hidden parts, the spread, the camera and the selection come back.
import * as THREE from 'three';
import { fill, nameOf, t } from './i18n.js';
import { notice } from './ui.js';
import { wordsFor } from './feat_landmarks.js';
import { LANDMARK_ENOUGH } from './pins.js';
import { paintValue } from './regions.js';
import { partLayer } from './viewer.js';
import { between, meets } from './rays.js';
import { allNow, FRESH } from './turns.js';

export const BLUE = '#6EC1FF';      // the viewer's selection blue
const SEEN_MIN_DISTANCE = 0.42;  // metres: the camera's least distance for a part asked on the model, its neighbours in view
const SEEN_SIZE = 0.15;          // a part asked by name takes at least this share of the free area (a small ligament comes closer)
const SEEN_NEAREST = 0.2;        // metres: but never closer than this
const CLOSE_LOOK = 0.0251;        // metres: how close the camera may come to the ear bones shown on their own
const PLACE_MIN_DISTANCE = 0.22; // metres: the same for a landmark (a tubercle of a rib: closer than a part, its bone is known)
const ALONE_ENOUGH = 1000;       // CSS px2: a landmark on a bone shown alone is come closer to only this far (the bone tells where it is)
const BESIDE_DISTANCE = 0.15;    // metres: a place looked at past its bone's neighbours is not come closer to than this, or they are out of view
const TOO_LITTLE = 500;          // CSS px2: a landmark that shows less than this even from near is looked at from another side
const CLEAR_PX = 12;             // CSS px: a place stays this far from the bars and the panel
const SEEN_THROUGH = 0.15;       // what shows through the parts that cover it counts this much of what nothing covers
const WHOLE_RAYS = 6;            // parts of a whole whose visibility is asked (frameWhole)
export const TAP_UNIT_MM = 1000;    // the model is in metres; the engine judges taps in mm
// brief 62 (the ribcage: both sides are real parts): a landmark of a side part carries its side in its id
// (rib_6_r.tubercle) while its card and its questions use the content id (rib_6.tubercle). The tap answers
// with the content id, and the asked content id finds the region of the tapped side. Only the side is
// mapped: a pin copied from another bone (the spine's T5 pins on the T8 card) keeps its own id.
const cardOfSide = ( id ) => id.replace( /^([^.]+)_[rl]\./, '$1.' );
// an entry that names its card ('tooth.crown@tooth_11', a suture on each bone, the left hip's copy):
// that card, when the entry lies on the card's own part or its side twin (a crown of another tooth is
// not the asked tooth's crown); null for an entry that is its own card
const cardOn = ( lm, id, part ) => {
  const c = lm.byId.get( id )?.card;
  return c && c.id !== id && part.replace( /_[rl]$/, '' ) === c.part ? c.id : null;
};
const sideIdOf = ( target, part ) => {
  const dot = target.indexOf( '.' );
  return dot > 0 && part.replace( /_[rl]$/, '' ) === target.slice( 0, dot ) && part !== target.slice( 0, dot ) ? part + target.slice( dot ) : null;
};

export class ReviewModel {
  constructor( app, host ) {
    this.app = app;
    this.host = host;
    this.viewer = app.viewer;
    this.saved = null;       // the view before the panel opened
    this.alone = null;       // parts hidden for one question (a covered landmark)
    this.way = null;         // the way it is looked at when its neighbours cover it from its own side
    this.shown = new Set();  // parts she had hidden that a question showed
    this.sacs = [];          // the sacs (pleura, pericardium) taken off the organs while the panel is open
    this.noticed = false;
    this.ray = new THREE.Raycaster();
    this.ray.firstHitOnly = true;
  }

  // ---- the view before and after the panel ----
  save() {
    const v = this.viewer, lm = this.app.landmarks;
    const before = {
      whole: v.isWhole(), insets: { ...v.insets }, framed: v.framed,
      part: v.selected,
      // the landmark she had open on its card (put back when the panel closes), and what stepped aside for it (all of it
      // is there for the questions)
      landmark: lm && lm.active || null, stand: lm && lm.active && lm.stand ? lm.stand() : null,
    };
    // the pleura and the pericardium would cover every question on the lungs and the heart: away, but for their own
    const sacs = [ ...v.parts ].filter( ( [ , p ] ) => p.def.sac && ! p.hidden && ! p.aux ).map( ( [ id ] ) => id );
    this.sacs = sacs.filter( ( id ) => id !== v._lent ); // (one that only came with its pick comes with it again)
    if ( sacs.length ) v.setPartsHidden( sacs, true );
    this.saved = {
      ...before,
      hidden: [ ...v.parts ].filter( ( [ , p ] ) => p.hidden ).map( ( [ id ] ) => id ),
      // a spread still being prepared counts as on (it would start under the questions)
      apart: v.apart.on || v.apartPending,
      spreadOnSelect: v.spreadOnSelect,
      pos: v.camera.position.clone(), target: v.controls.target.clone(), hold: v._pivotHold,
    };
    this.shown = new Set();
    v.spreadOnSelect = false;
    if ( v.apartPending ) v.cancelApartSoon();
    if ( v.apart.on ) v.setApart( false, 0 );
  }
  restore() {
    const s = this.saved;
    const v = this.viewer;
    this.endQuestion();
    if ( ! s ) return;
    this.saved = null;
    v.setTints( null );
    if ( this.shown.size ) v.setPartsHidden( [ ...this.shown ], true );
    this.shown = new Set();
    if ( this.sacs.length ) v.setPartsHidden( this.sacs, false );
    this.sacs = [];
    // the selection comes back without spreading by itself: the spread is put back below only if
    // it was on ("Put back" before the panel stays put back)
    if ( s.part !== v.selected ) {
      const p = v.parts.get( s.part );
      if ( p && ( ! p.hidden || p.def.sac ) ) this.host.selectPart( s.part );
      else v.select( null );
    }
    v.spreadOnSelect = s.spreadOnSelect;
    const lm = this.app.landmarks;
    if ( lm && s.landmark && s.part && v.selected === s.part && lm.active !== s.landmark ) lm.select( s.landmark, { source: 'pin', ms: 0 } );
    const stand = lm && lm.active === s.landmark && s.stand;
    if ( stand ) lm.standAgain( stand );
    // the spread put back at once; if the viewer cannot yet (its preparation still running), the
    // way the card's button waits for it
    if ( s.apart && s.part && v.selected === s.part && ! v.apart.on && ! v.setApart( true, 0 ) && ! v.apartPending ) v.setApartSoon();
    v._pivotHold = s.hold;
    v.framed = s.framed;
    const sph = v._toFrame( s.pos.clone().sub( s.target ) );
    v.flyTo( { theta: sph.theta, phi: sph.phi, radius: sph.radius, target: s.target.clone(), placed: stand && stand.placed, back: true }, 0 );
    // (the spread put back may leave the bone somewhere else than where the camera was put)
    if ( stand && stand.placed ) { stand.placed.at = stand.at; stand.placed.follow( 0 ); }
  }
  // The dashboard: a model that stood whole on the screen stands whole in the part the panel leaves free too, from the
  // side it was seen from. (Where the panel covers the whole screen, a phone, nothing moves.)
  standWhole() {
    const s = this.saved, v = this.viewer;
    if ( s?.whole && v.areaMoved( s.insets ) ) v.frameWhole( v._toFrame( s.pos.clone().sub( s.target ) ) );
  }

  // parts shown for one question are hidden again when it ends
  endQuestion() {
    const v = this.viewer;
    // the "shown alone" notice belongs to its question
    const n = document.getElementById( 'notice' );
    if ( this.alone && n ) n.hidden = true;
    if ( this.alone ) { v.setPartsHidden( this.alone, false ); this.alone = null; }
    // (a sac shown for its question goes at once: it would lie over the next one)
    const sacs = [ ...this.shown ].filter( ( id ) => v.parts.get( id )?.def.sac );
    if ( sacs.length ) { v.setPartsHidden( sacs, true ); for ( const id of sacs ) this.shown.delete( id ); }
    this.way = null;
    if ( v.closeLook === CLOSE_LOOK ) v.setCloseLook( 0 );
    v.setAsked( null );
  }

  // a part she had hidden is shown for the question (and hidden again when the panel closes); so is a part whose layer
  // she turned off or that "Only this" faded, for as long as the question asks about it (the layer stays off)
  showParts( ids, asked = ids ) {
    const v = this.viewer;
    v.setAsked( asked );
    const hidden = ids.filter( ( id ) => v.parts.get( id )?.hidden );
    if ( ! hidden.length ) return;
    if ( this.saved ) for ( const id of hidden ) if ( this.saved.hidden.includes( id ) ) this.shown.add( id );
    v.setPartsHidden( hidden, false );
  }

  // What covers an asked landmark goes away for its question: while less than half of the paint its own bone leaves in
  // sight shows (its pin alone told too little: a tendon or a capsule lies over the rest of it). The other layers go
  // first, the bones beside it stay. If a neighbour covers it, the view turns to where the neighbours leave the place in
  // sight (they tell which end or side it is); if there is no such side, its bone is shown alone (as "Only this" shows
  // it). turn: false for a "tap it" question, whose view is not turned to the place.
  aloneIfCovered( ...a ) { return allNow( this.aloneSteps( ...a ) ); }
  * aloneSteps( entry, turn = true ) {
    const pins = this.app.landmarks.pins, v = this.viewer, id = entry.id, pose = yield* pins.focusSteps( id, { asked: true } ), def = v.parts.get( entry.part ).def;
    this.way = null;
    if ( ! pose ) return false;
    const others = [ ...v.parts ].filter( ( [ part, p ] ) => part !== entry.part && ! p.hidden && p.mesh );
    const drawn = ( list ) => list.map( ( [ , p ] ) => p.mesh ).filter( ( m ) => m.visible );
    const closest = ( near ) => ( r ) => Math.max( near, Math.min( PLACE_MIN_DISTANCE, r / 2 ) );
    const clear = ( x ) => x.all >= x.own / 2;
    // in sight, but next to nothing of it even from near (the hook of the sphenoid's pterygoid process from below):
    // another side may show half as much again
    const elsewhere = function* ( x, list ) {
      const near = turn && x.all * ( pose.radius / closest( 0 )( pose.radius ) ) ** 2;
      return near && near < TOO_LITTLE ? yield* pins.wayPastSteps( id, pose, drawn( list ), { closest: closest( 0 ), least: 1.5 * near } ) : null;
    };
    yield;
    const now = pins.shown( id, pose, drawn( others ) ), known = now && now.all !== null;
    if ( known ? clear( now ) : ! pins.covered( id, pose ) ) { if ( known ) this.way = yield* elsewhere( now, others ); return false; }
    // (the teeth stay with the skull's bones; the vessels on an organ are a layer beside it, the heart's own ones too)
    const layer = ( d ) => partLayer( d ).replace( 'tooth', 'bone' ) + ( d.material === 'organ' ? ' organ' : '' );
    const beside = others.filter( ( [ , p ] ) => layer( p.def ) === layer( def ) ), left = known && beside.length < others.length && pins.shown( id, pose, drawn( beside ) );
    let keep = left && clear( left ) ? beside : [];
    yield;
    if ( keep.length ) this.way = yield* elsewhere( left, beside );
    else if ( def.material === 'organ' ) {   // (the rest of its organ stays round it: one lung without the other)
      const organ = this.app.landmarks.organOf( entry, pose )?.ids || [];
      keep = beside.filter( ( [ part ] ) => organ.includes( part ) );
    }
    if ( ! keep.length && turn && ! def.close ) {   // (an ear bone: no way past the bone it lies in)
      const near = this.beside( entry.part );
      this.way = yield* pins.wayPastSteps( id, pose, drawn( beside ), { near, closest: closest( near ) } );
      if ( this.way ) keep = beside;
    }
    const gone = others.filter( ( o ) => ! keep.includes( o ) ).map( ( [ part ] ) => part );
    if ( ! gone.length ) return false;   // (turned only)
    yield FRESH;
    if ( ! v.setPartsHidden( gone, true ) ) return false;
    this.alone = ( this.alone || [] ).concat( gone );
    if ( ! keep.length && ! this.noticed ) {
      this.noticed = true;
      notice( () => fill( t( wordsFor( 'landmark_alone', def ) ), { name: nameOf( def ) } ), 5000 );
    }
    return true;
  }

  // the camera's distance from which a tooth or a small bone of the skull still has its neighbours round it
  beside( part ) { return Math.min( BESIDE_DISTANCE, this.viewer.ballDistance( this.viewer.fitSphere( part )?.r || 0, 0.5 ) ); }

  // The view of an asked landmark: the side that shows it, its bone framed; a place too small to make out from there
  // (the pit of the femur's head) is come closer to, its end of the bone still around it. whole: the bone stays framed.
  // both: of a landmark on both sides of a bone (a vertebra's tubercles) both stay in view, unless it is too small then.
  // way: how far its part has still to go (viewer.wayLeft): seen from there
  showLandmark( entry, { ms = 350, whole = false, both = false, way = null } = {} ) {
    const pins = this.app.landmarks.pins, v = this.viewer, id = entry.id, pose = pins.focusPose( id, { asked: true, way: this.way } );
    if ( ! pose ) return;
    if ( this.way ) pose.radius = Math.max( pose.radius, this.beside( entry.part ) );
    const shown = pins.shown( id, pose, null, both ), seen = ! whole && shown && ( shown.all ?? shown.own );
    const enough = v.shownCount() === 1 ? ALONE_ENOUGH : LANDMARK_ENOUGH;
    let ball = shown?.ball;
    if ( both && ball && seen * ( pose.radius / Math.min( pose.radius, v.ballDistance( ball.radius, 0.6 ) ) ) ** 2 < TOO_LITTLE ) ball = pins.shown( id, pose ).ball;
    if ( ball && seen && seen < enough ) {
      // straight along the line of sight: from another side its bone may hide it
      const line = v._toFrame( pins.eyeOf( pose ).sub( ball.center ) );
      const near = Math.max( this.way ? this.beside( entry.part ) : 0, Math.min( PLACE_MIN_DISTANCE, line.radius / 2 ), v.ballDistance( ball.radius, 0.6 ), line.radius * Math.sqrt( seen / enough ) );
      if ( near < line.radius ) {
        Object.assign( pose, { theta: line.theta, phi: line.phi, radius: near, target: ball.center } );
        v._pivotHold = entry.part;   // (the view stays on the place, not glided back to the middle of the bone)
      }
    }
    if ( ball && this.clearOfBars( pose, ball ) ) v._pivotHold = entry.part;
    if ( way ) pose.target = pose.target.clone().add( way );
    v.focusId = null;
    if ( v.framed === 'whole' ) v.framed = false;
    v.flyTo( pose, ms );
  }

  // the part of the picture that no bar and not the panel covers, in CSS px of the canvas
  freeBox() {
    const v = this.viewer, ins = v.insets, canvas = v.canvas.getBoundingClientRect();
    // (they lie over the model only in its top strip: the open parts list holds the layer buttons meanwhile, and a round
    // of questions puts the strip away)
    const strip = document.body.classList.contains( 'rv-focus' ) ? null : document.getElementById( 'topbar' );
    const bars = [ '#layer-bar', '#cut-bar' ].map( ( s ) => strip?.querySelector( s )?.getBoundingClientRect() ).filter( ( b ) => b?.height );
    return { left: ins.left, right: v.width - ins.right, top: Math.max( ins.top, ...bars.map( ( b ) => b.bottom - canvas.top ) ), bottom: v.height - ins.bottom };
  }
  // The same for whole parts: a thigh muscle framed as a selection frames it had its upper end under the layer buttons,
  // and "which bone does it arise from?" is about that end. The pose moves over, and back where the parts are larger than
  // the free area. True when it changed.
  intoFree( pose, ids ) {
    const v = this.viewer, ins = v.insets, box = this.freeBox(), root = v.root.matrixWorld, points = v._pointsOf( ids );
    const free = { left: box.left + CLEAR_PX, right: box.right - CLEAR_PX, top: box.top + CLEAR_PX, bottom: box.bottom - CLEAR_PX };
    const px = v.height / 2 / Math.tan( THREE.MathUtils.degToRad( v.camera.fov ) / 2 ); // CSS px of a metre seen from a metre
    const midX = ( ins.left + v.width - ins.right ) / 2, midY = ( ins.top + v.height - ins.bottom ) / 2;
    const x = new THREE.Vector3(), y = new THREE.Vector3(), z = new THREE.Vector3(), p = new THREE.Vector3();
    // (a flight stops at the view's farthest distance: the pose is moved over for where it ends)
    const most = v.controls.maxDistance;
    let changed = pose.radius > most;
    if ( changed ) pose.radius = most;
    for ( let pass = 0; pass < 4 && points.length; pass ++ ) {
      const eye = v._fromFrame( new THREE.Spherical( pose.radius, pose.phi, pose.theta ) ).add( pose.target );
      new THREE.Matrix4().lookAt( eye, pose.target, v.section.frame ).extractBasis( x, y, z ); // (a flight ends upright)
      let left = Infinity, right = - Infinity, top = Infinity, bottom = - Infinity, far = 0;
      for ( let i = 0; i < points.length; i += 3 ) {
        p.fromArray( points, i ).applyMatrix4( root ).sub( eye );
        const d = - p.dot( z ), sx = midX + p.dot( x ) * px / d, sy = midY - p.dot( y ) * px / d;
        left = Math.min( left, sx ); right = Math.max( right, sx ); top = Math.min( top, sy ); bottom = Math.max( bottom, sy ); far = Math.max( far, d );
      }
      const size = Math.max( ( right - left ) / ( free.right - free.left ), ( bottom - top ) / ( free.bottom - free.top ) );
      if ( size > 1.001 && pose.radius < most ) { pose.radius = Math.min( most, pose.radius * size ); changed = true; continue; } // (measured again from there)
      const over = ( a, b, from, to ) => ( a < from ? from - a : b > to ? to - b : 0 );
      const dx = over( left, right, free.left, free.right ), dy = over( top, bottom, free.top, free.bottom );
      if ( Math.abs( dx ) < 0.5 && Math.abs( dy ) < 0.5 ) break;
      pose.target = pose.target.clone().addScaledVector( x, - dx * far / px ).addScaledVector( y, dy * far / px );
      changed = true;
    }
    return changed;
  }
  // A place that would lie under a bar or the panel (the upper end of a bone framed whole, under the layer buttons on an
  // upright iPad): the pose moves over by what is missing. True when it moved.
  clearOfBars( pose, ball ) {
    const v = this.viewer, ins = v.insets, free = this.freeBox();
    const eye = this.app.landmarks.pins.eyeOf( pose ), x = new THREE.Vector3(), y = new THREE.Vector3(), z = new THREE.Vector3(), way = ball.center.clone().sub( eye );
    new THREE.Matrix4().lookAt( eye, pose.target, v.camera.up ).extractBasis( x, y, z );
    const px = - v.height / 2 / Math.tan( THREE.MathUtils.degToRad( v.camera.fov ) / 2 ) / way.dot( z );   // CSS px per metre at the place
    // how far it has to move on the screen (the pose's own target stands in the middle between the insets)
    const over = ( at, from, to ) => { const edge = CLEAR_PX + Math.min( ball.radius * px, ( to - from ) / 3 ); return THREE.MathUtils.clamp( at, from + edge, to - edge ) - at; };
    const right = over( ( ins.left + v.width - ins.right ) / 2 + way.dot( x ) * px, free.left, free.right );
    const down = over( ( ins.top + v.height - ins.bottom ) / 2 - way.dot( y ) * px, free.top, free.bottom );
    if ( ! right && ! down ) return false;
    pose.target = pose.target.clone().addScaledVector( x, - right / px ).addScaledVector( y, down / px );
    return true;
  }

  // a bone or a group's members in the selection blue, framed, nothing selected
  * tintSteps( parts ) {
    this.showParts( parts );
    yield FRESH;
    this.deselect();
    yield FRESH;
    this.paintAsked( parts, BLUE );
    yield* this.frameSteps( parts, { closer: true } );
  }
  // the asked parts in one colour, seen through whatever covers them (coordinator, 2026-12-22: an anterior cruciate
  // ligament asked by name lay unseen inside the knee's capsule)
  paintAsked( parts, colour ) {
    this.viewer.setTints( new Map( parts.map( ( id ) => [ id, colour ] ) ), { through: true } );
  }
  // The asked part framed as a selection frames it (a group: all of its parts together), but from a side where its
  // neighbours do not hide it (a question keeps the spread off: the patella seen from behind is all femur and tibia)
  // and where it does not lie edge-on (the nuchal ligament from behind is a line). Tries the usual side first, then
  // the six views; keeps the first that shows most of it. closer: a part too small to make out is come closer to
  // (not for a "tap it" question, where that would point at the answer).
  frameSeen( ...a ) { allNow( this.frameSteps( ...a ) ); }
  * frameSteps( ids, { ms = 350, closer = false } = {} ) {
    const v = this.viewer, cut = v.section.selectFocus; // a cut view: framed and turned as its builder set for each part
    // (the way from the middle of the view to the part, not the side a pick finds, js/side.js: the six views are tried from
    // here, and a part deep in a joint is asked from the side it lies on)
    const usual = v.poseOf( ids, null, { open: false } );
    // a small bone is asked with its neighbours in view (a selection frames it closer)
    const far = ( pose ) => ( cut ? pose : { ...pose, radius: Math.max( pose.radius, SEEN_MIN_DISTANCE ) } );
    const eyeOf = ( pose ) => v._fromFrame( new THREE.Spherical( pose.radius, pose.phi, pose.theta ) ).add( pose.target );
    // the side found once is kept (the rays are the costly part on an old iPad), for the level and the number of parts shown
    if ( ! this.seenCache ) this.seenCache = new Map();
    const key = [ ids, v.level, v.pickables().length ].join( '|' );
    let best = this.seenCache.get( key );
    if ( ! best ) {
      const from = far( usual ), open = this.openTo( ids ), meshes = ids.map( ( id ) => v.parts.get( id ).mesh );
      // what a side shows: how much of the part nothing covers there, plus a little for what is covered (it shows through,
      // see paintAsked; not from the top or from below, through the whole body); less the more edge-on the part lies
      const look = ( side, level = true ) => {
        const eye = eyeOf( { ...from, ...side } ), seen = this.seenShare( ids, from.target, eye ), own = level && seen < 1 ? this.seenShare( ids, from.target, eye, meshes ) : seen;
        const broad = Math.min( 1, 3 * open( eye.sub( from.target ) ) );
        return { seen: seen * broad, share: ( seen + SEEN_THROUGH * Math.max( 0, own - seen ) ) * broad };
      };
      best = { side: null, ...look( {} ) };
      for ( const name of cut ? [] : [ 'front', 'right', 'left', 'back', 'top', 'below' ] ) {
        yield;
        if ( best.seen >= 0.5 ) break;
        const view = v.section.views[ name ];
        if ( ! view ) continue;
        const side = { theta: v._viewTheta( view ), phi: view.phi }, at = look( side, name !== 'top' && name !== 'below' );
        if ( at.share > best.share + 0.05 ) best = { side, ...at };
      }
      this.seenCache.set( key, best );
    }
    yield;
    let pose = far( best.side ? v.poseOf( ids, best.side ) : usual );
    if ( closer && ! cut ) {
      const ball = this.ballOf( ids ), near = Math.max( SEEN_NEAREST, v.ballDistance( ball.radius, SEEN_SIZE ) );
      if ( near < eyeOf( pose ).distanceTo( ball.center ) ) pose = { ...pose, radius: near, target: ball.center };
    }
    if ( ! cut ) {
      pose = { ...pose };
      if ( this.intoFree( pose, ids ) && v.selected === ids[ 0 ] ) v._pivotHold = ids[ 0 ]; // (not glided back to the part's middle)
    }
    this.lastFrame = { theta: pose.theta, phi: pose.phi, share: best.share };
    v.focusId = null;
    if ( v.framed === 'whole' ) v.framed = false;
    v.flyTo( pose, ms );
    // nothing is hidden for her (person, 2026-12-17): the part controls, the spread and turning the model are
    // there when something covers the asked part
  }
  // several parts framed together, by the same rule (a whole: js/feat_relations.js openWhole): from the side the
  // model is seen from now when half of them shows from there, else the first of the six views that shows most.
  // At most WHOLE_RAYS parts are asked, spread over the whole (the ribs' cartilages are twenty).
  frameWhole( ids, ms = 350 ) {
    const v = this.viewer, step = Math.max( 1, ids.length / WHOLE_RAYS );
    const asked = [];
    for ( let i = 0; i < ids.length; i += step ) asked.push( ids[ Math.floor( i ) ] );
    const share = ( side ) => {
      const fit = v.regionFit( ids, side );
      if ( ! fit ) return 0;
      return this.seenShare( asked, fit.target, v._fromFrame( new THREE.Spherical( fit.radius, side.phi, side.theta ) ).add( fit.target ) );
    };
    let best = { ...v._direction(), share: 0 };
    best.share = share( best );
    for ( const name of best.share < 0.5 ? [ 'front', 'right', 'left', 'back', 'top', 'below' ] : [] ) {
      const view = v.section.views[ name ];
      if ( ! view ) continue;
      const side = { theta: v._viewTheta( view ), phi: view.phi }, seen = share( side );
      if ( seen > best.share + 0.05 ) best = { ...side, share: seen };
      if ( best.share >= 0.5 ) break;
    }
    this.lastFrame = best;
    return v.frameRegion( ids, ms, best );
  }
  // about 60 surface points (world space) of the asked parts, as [ mesh, point ], each part with its share of them
  pointsOf( ids ) {
    const out = [], each = Math.max( 6, Math.round( 60 / ids.length ) );
    for ( const id of ids ) {
      const mesh = this.viewer.parts.get( id )?.mesh, pos = mesh && mesh.geometry.getAttribute( 'position' );
      if ( ! pos ) continue;
      mesh.updateWorldMatrix( true, false );
      for ( let i = 0, step = Math.max( 1, Math.floor( pos.count / each ) ); i < pos.count; i += step ) out.push( [ mesh, new THREE.Vector3().fromBufferAttribute( pos, i ).applyMatrix4( mesh.matrixWorld ) ] );
    }
    return out;
  }
  // the share of those points with no other part in front of them, seen from the camera point (only: of these meshes)
  seenShare( ids, target, eye, only = null ) {
    const points = this.pointsOf( [].concat( ids ) ), dir = new THREE.Vector3(), ray = this.ray;
    const meshes = points.length ? between( only || this.viewer.pickables(), eye, points.map( ( [ , p ] ) => p ), 0.001 ) : [];
    const others = new Map( [ ...new Set( points.map( ( [ m ] ) => m ) ) ].filter( ( m ) => meshes.includes( m ) ).map( ( m ) => [ m, meshes.filter( ( x ) => x !== m ) ] ) );
    let n = 0, hit = 0;
    for ( const [ mesh, pt ] of points ) {
      dir.copy( pt ).sub( eye );
      const len = dir.length(), before = others.get( mesh );
      ray.set( eye, dir.divideScalar( len ) );
      ray.near = 0; ray.far = len + 0.001;
      n ++;
      // (where the part itself is met; then whether anything is met before that: what covered the last point is tried first)
      const own = before && ray.intersectObject( mesh, false )[ 0 ];
      if ( ! own ) continue;
      ray.far = own.distance;
      const i = meets( ray, before );
      if ( i < 0 ) hit ++; else if ( i ) before.unshift( ...before.splice( i, 1 ) );
    }
    return n ? hit / n : 1;
  }
  // how broad the parts lie to a direction: 1 seen on their broadest side, 0 edge-on. (The area of a cloud of points
  // seen along d grows with the root of d . adj(C) . d, C its covariance; the broadest side is adj(C)'s main axis.)
  openTo( ids ) {
    const pts = this.pointsOf( ids ).map( ( [ , p ] ) => p ), mid = new THREE.Vector3();
    for ( const p of pts ) mid.addScaledVector( p, 1 / pts.length );
    let xx = 0, xy = 0, xz = 0, yy = 0, yz = 0, zz = 0;
    for ( const p of pts ) { const x = p.x - mid.x, y = p.y - mid.y, z = p.z - mid.z; xx += x * x; xy += x * y; xz += x * z; yy += y * y; yz += y * z; zz += z * z; }
    const adj = new THREE.Matrix3().set( yy * zz - yz * yz, xz * yz - xy * zz, xy * yz - xz * yy, xz * yz - xy * zz, xx * zz - xz * xz, xy * xz - xx * yz, xy * yz - xz * yy, xy * xz - xx * yz, xx * yy - xy * xy );
    const size = ( d ) => d.dot( d.clone().applyMatrix3( adj ) );
    const axis = new THREE.Vector3( 1, 1.1, 1.2 ).normalize();
    for ( let i = 0; i < 24; i ++ ) { axis.applyMatrix3( adj ); if ( ! axis.lengthSq() ) return () => 1; axis.normalize(); }
    const most = size( axis );
    return ( d ) => Math.sqrt( Math.max( 0, size( d.clone().normalize() ) / most ) );
  }
  // a ball around the parts (world space)
  ballOf( ids ) {
    const v = this.viewer, box = new THREE.Box3(), ball = new THREE.Sphere();
    for ( const [ , p ] of this.pointsOf( ids ) ) box.expandByPoint( p );
    box.getBoundingSphere( ball );
    if ( ids.length === 1 ) {
      const g = v.parts.get( ids[ 0 ] ).mesh.geometry;
      if ( ! g.boundingSphere ) g.computeBoundingSphere();
      ball.copy( g.boundingSphere ).applyMatrix4( v.parts.get( ids[ 0 ] ).mesh.matrixWorld );
    }
    return ball;
  }
  // the part shown and framed, nothing painted or selected (a "tap it" question). among: the part itself is to be
  // found, so all of its layer is drawn while that layer is off (the asked one alone would give the answer away)
  * bareSteps( parts, among = false ) {
    const v = this.viewer;
    const layers = new Set( parts.map( ( id ) => partLayer( v.parts.get( id )?.def ) ) );
    this.showParts( parts, among ? [ ...v.parts ].filter( ( [ , p ] ) => layers.has( partLayer( p.def ) ) ).map( ( [ id ] ) => id ) : parts );
    v.setTints( null );
    yield FRESH;
    this.deselect();
    yield FRESH;
    if ( ! this.closeSet( parts[ 0 ], among ) ) yield* this.frameSteps( [ parts[ 0 ] ] );
    // the regions of this detail level, for the tap on an area landmark
    const r = this.app.landmarks?.regions;
    if ( r && v.level && ! r.loaded.has( v.level ) && r.load ) r.loadLevel( v.level ).catch( () => {} );
  }
  // "Tap the malleus": no tap reaches an ear bone through the bone round it, so the small bones of its side (manifest
  // "close") are shown without the rest until the question ends, and framed together. "Tap the neck of the malleus"
  // (among false): that bone alone fills the view (aloneIfCovered takes the others away)
  closeSet( part, among ) {
    const v = this.viewer, def = v.parts.get( part )?.def;
    if ( ! def?.close ) return false;
    const all = [ ...v.parts ].filter( ( [ , p ] ) => ! p.hidden ), set = all.filter( ( [ , p ] ) => p.def.close && p.def.side === def.side && ( among || p.def === def ) ).map( ( [ id ] ) => id );
    const gone = all.map( ( [ id ] ) => id ).filter( ( id ) => ! set.includes( id ) );
    if ( among && gone.length && v.setPartsHidden( gone, true ) ) this.alone = ( this.alone || [] ).concat( gone );
    v.setCloseLook( CLOSE_LOOK );
    v.flyTo( v.poseOf( set.length > 1 ? set : [ part, part ], null, { open: false } ), 350 );   // (the review keeps its side: frameSeen)
    return true;
  }
  // nothing selected, and the pivot's glide back to the model's middle (after a deselection) is
  // dropped: it would undo the framing of the asked part (viewer._stepPivot)
  deselect() {
    const v = this.viewer;
    if ( v.selected ) v.select( null );
    v._pivotBack = false;
  }
  clearTints() { this.viewer.setTints( null ); }

  // ---- the tap of a "tap it" question, judged in the part's own frame (Spread apart offsets
  // removed by the mesh's own matrix). Returns the engine's tap: { part, landmark, dist, anchor,
  // area }, or null off the model. Called inside the viewer's tap pose (main.js tap()).
  tapAt( x, y, target ) {
    const v = this.viewer;
    const rect = v.canvas.getBoundingClientRect();
    const ndc = new THREE.Vector2( ( x - rect.left ) / rect.width * 2 - 1, - ( y - rect.top ) / rect.height * 2 + 1 );
    this.ray.near = 0; this.ray.far = Infinity;
    this.ray.setFromCamera( ndc, v.camera );
    const hit = this.ray.intersectObjects( v.pickables(), false )[ 0 ];
    const part = hit && hit.object.userData.partId;
    if ( ! part ) return null;
    const mesh = hit.object;
    mesh.updateWorldMatrix( true, false );
    const local = mesh.worldToLocal( hit.point.clone() );
    const lm = this.app.landmarks;
    let landmark = null, dist = null, anchor = null, area = null;
    if ( lm ) {
      let best = Infinity;
      for ( const pin of lm.pins.byPart.get( part ) || [] ) {
        const d = pin.local.distanceTo( local );
        if ( d < best ) { best = d; landmark = pin.record.id; }
      }
      if ( landmark ) {
        dist = best * TAP_UNIT_MM;
        const rec = lm.regions.byId.get( landmark );
        anchor = rec ? rec.anchor.distanceTo( local ) * TAP_UNIT_MM : null;
        landmark = cardOn( lm, landmark, part ) || cardOfSide( landmark );
      }
      area = this.areaHit( target, part, mesh, hit.faceIndex, local );
    }
    return { part: part.replace( /_[rl]$/, '' ), landmark, dist, anchor, area };
  }

  // the asked area landmark when the tap is on its triangles (inside its painted edge), else null. It may have an area on
  // several parts (the right and the left one, each bone of a suture or round a hollow): that of the tapped part counts.
  // Only the crown, root or neck of another tooth is not the one that is asked for
  areaHit( target, part, mesh, face, local ) {
    const lm = this.app.landmarks, own = target && lm.entryFor?.( target, part ), home = own?.card?.part || '';
    const rec = target && [ target, sideIdOf( target, part ), ! home.startsWith( 'tooth' ) || home === part ? own?.id : null ]
      .map( ( id ) => lm.regions.byId.get( id ) ).find( ( r ) => r?.part === part );
    if ( ! rec || ! Number.isInteger( face ) || ! this.viewer.level ) return null;
    const cut = lm.regions._cut( rec, this.viewer.level, mesh.geometry );
    const g = cut ? paintValue( cut, mesh.geometry, face, local ) : null;
    return g !== null && g < 0 ? target : null;
  }
}
