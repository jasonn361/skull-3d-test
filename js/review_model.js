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

export const BLUE = '#6EC1FF';      // the viewer's selection blue
const SEEN_MIN_DISTANCE = 0.42;  // metres: the camera's least distance for a part asked on the model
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
    this.shown = new Set();  // parts she had hidden that a question showed
    this.noticed = false;
    this.ray = new THREE.Raycaster();
    this.ray.firstHitOnly = true;
  }

  // ---- the view before and after the panel ----
  save() {
    const v = this.viewer;
    this.saved = {
      part: v.selected,
      // the landmark she had open on its card (put back when the panel closes)
      landmark: this.app.landmarks && this.app.landmarks.active || null,
      hidden: [ ...v.parts ].filter( ( [ , p ] ) => p.hidden ).map( ( [ id ] ) => id ),
      // a spread still being prepared counts as on (it would start under the questions)
      apart: v.apart.on || v.apartPending,
      spreadOnSelect: v.spreadOnSelect,
      pos: v.camera.position.clone(), target: v.controls.target.clone(),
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
    // the selection comes back without spreading by itself: the spread is put back below only if
    // it was on ("Put back" before the panel stays put back)
    if ( s.part !== v.selected ) {
      if ( s.part && ! v.parts.get( s.part )?.hidden ) this.host.selectPart( s.part );
      else v.select( null );
    }
    v.spreadOnSelect = s.spreadOnSelect;
    const lm = this.app.landmarks;
    if ( lm && s.landmark && s.part && v.selected === s.part && lm.active !== s.landmark ) lm.select( s.landmark, { source: 'pin', ms: 0 } );
    // the spread put back at once; if the viewer cannot yet (its preparation still running), the
    // way the card's button waits for it
    if ( s.apart && s.part && v.selected === s.part && ! v.apart.on && ! v.setApart( true, 0 ) && ! v.apartPending ) v.setApartSoon();
    const sph = v._toFrame( s.pos.clone().sub( s.target ) );
    v.flyTo( { theta: sph.theta, phi: sph.phi, radius: sph.radius, target: s.target.clone() }, 0 );
  }

  // parts shown for one question are hidden again when it ends
  endQuestion() {
    const v = this.viewer;
    // the "shown alone" notice belongs to its question
    const n = document.getElementById( 'notice' );
    if ( this.alone && n ) n.hidden = true;
    if ( this.alone ) { v.setPartsHidden( this.alone, false ); this.alone = null; }
  }

  // a part she had hidden is shown for the question (and hidden again when the panel closes)
  showParts( ids ) {
    const v = this.viewer;
    const hidden = ids.filter( ( id ) => v.parts.get( id )?.hidden );
    if ( ! hidden.length ) return;
    if ( this.saved ) for ( const id of hidden ) if ( this.saved.hidden.includes( id ) ) this.shown.add( id );
    v.setPartsHidden( hidden, false );
  }

  // the bone alone while another covers the asked landmark (as "Only this" shows it)
  aloneIfCovered( entry ) {
    const lm = this.app.landmarks;
    const pose = lm.pins.focusPose( entry.id );
    if ( ! pose || ! lm.pins.covered( entry.id, pose ) ) return false;
    const v = this.viewer;
    const others = [ ...v.parts ].filter( ( [ id, p ] ) => id !== entry.part && ! p.hidden && p.mesh ).map( ( [ id ] ) => id );
    if ( ! others.length || ! v.setPartsHidden( others, true ) ) return false;
    this.alone = ( this.alone || [] ).concat( others );
    if ( ! this.noticed ) {
      this.noticed = true;
      notice( () => fill( t( /^tooth_\d/.test( entry.part ) ? 'landmark_alone_tooth' : 'landmark_alone' ), { name: nameOf( v.parts.get( entry.part ).def ) } ), 5000 );
    }
    return true;
  }

  // a bone or a group's members in the selection blue, framed, nothing selected
  tintParts( parts ) {
    const v = this.viewer;
    this.showParts( parts );
    this.deselect();
    v.setTints( new Map( parts.map( ( id ) => [ id, BLUE ] ) ) );
    this.frameSeen( parts[ 0 ] );
  }
  // the part framed as a selection frames it, but from a side where its neighbours do not hide it
  // (a question keeps the spread off: the patella seen from behind is all femur and tibia). Tries
  // the usual side first, then the six views; keeps the first that shows most of the part.
  frameSeen( id, ms = 350 ) {
    const v = this.viewer;
    // the usual framing, read by framing at once and going back (the flight below starts from here)
    const was = v._toFrame( v.camera.position.clone().sub( v.controls.target ) ), wasTarget = v.controls.target.clone();
    v.focusPart( id, 0 );
    const usual = v._toFrame( v.camera.position.clone().sub( v.controls.target ) );
    const target = v.controls.target.clone();
    v.flyTo( { theta: was.theta, phi: was.phi, radius: was.radius, target: wasTarget }, 0 );
    // a small bone is asked with its neighbours in view (a selection frames it closer)
    const radius = Math.max( usual.radius, SEEN_MIN_DISTANCE );
    // the side found once per part and level is kept (the rays are the costly part on an old iPad)
    if ( ! this.seenCache ) this.seenCache = new Map();
    const key = id + '|' + v.level;
    const known = this.seenCache.get( key );
    if ( known ) {
      this.lastFrame = known;
      v.flyTo( { theta: known.theta, phi: known.phi, radius, target }, ms );
      if ( known.share < 0.5 ) this.unblock( id, target, v._fromFrame( new THREE.Spherical( radius, known.phi, known.theta ) ).add( target ) );
      return;
    }
    const seen = ( theta, phi ) => this.seenShare( id, target, v._fromFrame( new THREE.Spherical( radius, phi, theta ) ).add( target ) );
    let best = { theta: usual.theta, phi: usual.phi, share: seen( usual.theta, usual.phi ) };
    if ( best.share < 0.5 ) {
      for ( const name of [ 'front', 'right', 'left', 'back', 'top', 'below' ] ) {
        const view = v.section.views[ name ];
        if ( ! view ) continue;
        const theta = v._viewTheta( view ), share = seen( theta, view.phi );
        if ( share > best.share + 0.05 ) best = { theta, phi: view.phi, share };
        if ( best.share >= 0.5 ) break;
      }
    }
    this.seenCache.set( key, best );
    this.lastFrame = best;
    v.flyTo( { theta: best.theta, phi: best.phi, radius, target }, ms );
    // still mostly hidden from every side (a lower molar behind the upper teeth, 2026-12-17): the
    // parts in front of it from that side are hidden for this question, as a covered landmark's are
    if ( best.share < 0.5 ) this.unblock( id, target, v._fromFrame( new THREE.Spherical( radius, best.phi, best.theta ) ).add( target ) );
  }
  // the share of the part's surface points (about 60) that a ray from the camera point reaches first
  seenShare( id, target, eye ) {
    const v = this.viewer;
    const p = v.parts.get( id );
    const pos = p && p.mesh && p.mesh.geometry.getAttribute( 'position' );
    if ( ! pos ) return 1;
    p.mesh.updateWorldMatrix( true, false );
    const meshes = v.pickables();
    const step = Math.max( 1, Math.floor( pos.count / 60 ) );
    const pt = new THREE.Vector3(), dir = new THREE.Vector3();
    let n = 0, hit = 0;
    for ( let i = 0; i < pos.count; i += step ) {
      pt.fromBufferAttribute( pos, i ).applyMatrix4( p.mesh.matrixWorld );
      dir.copy( pt ).sub( eye );
      const len = dir.length();
      this.ray.set( eye, dir.divideScalar( len ) );
      this.ray.near = 0; this.ray.far = len + 0.001;
      const first = this.ray.intersectObjects( meshes, false )[ 0 ];
      n ++;
      if ( first && first.object.userData.partId === id ) hit ++;
    }
    return n ? hit / n : 1;
  }
  // the parts that first meet the rays from the eye to the asked part, hidden until the question ends
  unblock( id, target, eye ) {
    // never for a tooth (person, 2026-12-17: teeth went missing): its root is always inside its jaw and its
    // neighbours touch it, so the jaw and the teeth beside it stay; its best side is shown as it is
    if ( /^tooth_\d/.test( id ) ) return;
    const v = this.viewer;
    const p = v.parts.get( id );
    const pos = p && p.mesh && p.mesh.geometry.getAttribute( 'position' );
    if ( ! pos ) return;
    const meshes = v.pickables();
    const step = Math.max( 1, Math.floor( pos.count / 120 ) );
    const pt = new THREE.Vector3(), dir = new THREE.Vector3(), hits = new Set();
    for ( let i = 0; i < pos.count; i += step ) {
      pt.fromBufferAttribute( pos, i ).applyMatrix4( p.mesh.matrixWorld );
      dir.copy( pt ).sub( eye );
      const len = dir.length();
      this.ray.set( eye, dir.divideScalar( len ) );
      this.ray.near = 0; this.ray.far = len + 0.001;
      for ( const h of this.ray.intersectObjects( meshes, false ) ) { const pid = h.object.userData.partId; if ( pid === id ) break; if ( pid ) hits.add( pid ); }
    }
    const others = [ ...hits ].filter( ( k ) => ! v.parts.get( k )?.hidden );
    if ( ! others.length || ! v.setPartsHidden( others, true ) ) return;
    this.alone = ( this.alone || [] ).concat( others );
  }
  // the part shown and framed, nothing painted or selected (a "tap it" question)
  bare( parts ) {
    const v = this.viewer;
    this.showParts( parts );
    v.setTints( null );
    this.deselect();
    this.frameSeen( parts[ 0 ] );
    // the regions of this detail level, for the tap on an area landmark
    const r = this.app.landmarks?.regions;
    if ( r && v.level && ! r.loaded.has( v.level ) && r.load ) r.loadLevel( v.level ).catch( () => {} );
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

  // the asked area landmark when the tap is on its triangles (inside its painted edge), else null
  areaHit( target, part, mesh, face, local ) {
    const lm = this.app.landmarks;
    const own = target && lm.entryFor?.( target, part );
    const rec = target && ( lm.regions.byId.get( target ) || lm.regions.byId.get( sideIdOf( target, part ) )
      || ( own && own.card?.part === part.replace( /_[rl]$/, '' ) ? lm.regions.byId.get( own.id ) : null ) );
    if ( ! rec || rec.part !== part || ! Number.isInteger( face ) || ! this.viewer.level ) return null;
    const cut = lm.regions._cut( rec, this.viewer.level, mesh.geometry );
    const n = cut && cut.at.get( face );
    if ( n === undefined || n === null ) return null;
    const position = mesh.geometry.getAttribute( 'position' );
    const a = new THREE.Vector3().fromBufferAttribute( position, cut.corners[ n * 3 ] );
    const b = new THREE.Vector3().fromBufferAttribute( position, cut.corners[ n * 3 + 1 ] );
    const c = new THREE.Vector3().fromBufferAttribute( position, cut.corners[ n * 3 + 2 ] );
    const bary = THREE.Triangle.getBarycoord( local, a, b, c, new THREE.Vector3() );
    if ( ! bary ) return null;
    const g = bary.x * cut.g[ n * 3 ] + bary.y * cut.g[ n * 3 + 1 ] + bary.z * cut.g[ n * 3 + 2 ];
    return g < 0 ? target : null;
  }
}
