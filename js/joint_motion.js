// The joints' movements (2026-12-18, "Add all joints to everything"): every joint of the skeleton can be moved.
// Data: content/joints.json (tools/joints/build.py): each joint's centre, axes and movements, with the normal
// range where two sources agree. A joint's card (a landmark card joint.*, or the card of one of its joint
// surfaces where the joint has no card of its own) gets a "Movements" block: one button per movement and a
// slider; the movement is played on the model itself by js/muscle_motion.js (the bones past the joint turn,
// the muscles that do the movement shorten and the opposite ones are stretched, where the view has muscles).
// Selecting another part, another landmark or another level puts everything back at rest.
import { MuscleMotion } from './muscle_motion.js';
import { getLang, t, textIn } from './i18n.js';
import * as THREE from 'three';

const PERIOD_MS = 2600;
const URL_ = new URL( '../content/joints.json', import.meta.url ).href;

function element( tag, className, text ) {
  const node = document.createElement( tag );
  if ( className ) node.className = className;
  if ( text ) node.textContent = text;
  return node;
}

// several movements of joints played together, without an acting muscle
export class JointMotion extends MuscleMotion {
  constructor( viewer, data, motionIds ) {
    super( viewer, data, [] );
    // (a movement made from a held position lists it under "with": the held turn goes first)
    motionIds = [ ...new Set( motionIds.flatMap( ( id ) => [ ...( data.motions[ id ]?.with || [] ), id ] ) ) ];
    this.motions = motionIds.map( ( id ) => ( { id, ...data.motions[ id ] } ) ).filter( ( m ) => data.joints[ m.joint ] )
      .sort( ( a, b ) => ( data.joints[ a.joint ].order || 0 ) - ( data.joints[ b.joint ].order || 0 ) );
    const on = new Set( this.motions.map( ( m ) => m.id ) );
    const off = new Set( this.motions.map( ( m ) => m.opposite ).filter( Boolean ) );
    for ( const [ id, list ] of Object.entries( data.muscles || {} ) ) {
      if ( ! viewer.parts.has( id ) ) continue;
      if ( list.some( ( m ) => on.has( m ) ) ) this.shortening.add( id );
      else if ( list.some( ( m ) => off.has( m ) ) ) this.stretched.add( id );
    }
  }
}

// the range two sources agree on, as words: "about 120–132°", "about 40°"
export function rangeText( range ) {
  const a = range?.agreed?.deg;
  if ( ! a || ! a[ 1 ] ) return ''; // (no range to show; a movement that ends at the rest position has no figure of its own)
  const unit = range.unit === 'mm' ? ' mm' : '°';
  return t( 'joint_about' ) + ' ' + ( a[ 0 ] === a[ 1 ] ? a[ 0 ] : a[ 0 ] + '–' + a[ 1 ] ) + unit;
}

export function mountJointMotion( viewer, app ) {
  let data = null, asked = false, motion = null, raf = 0, playing = null;
  const load = ( then ) => {
    if ( data || asked ) return;
    asked = true;
    fetch( URL_, { cache: 'no-cache' } ).then( ( r ) => ( r.ok ? r.json() : null ) ).then( ( d ) => {
      if ( ! d ) return;
      data = d;
      // the muscles of the view, where it has them (their motion ids are this file's). A view of several soft layers or
      // regions has a file for each of them (js/mix.js; the skull's own muscles come in two, the head's and the neck's):
      // all of them, as js/motion_ui.js takes them, a later file's entry for a muscle over an earlier one's.
      // (2026-12-22: the list was asked for as one address, which there is not, so in those views a joint moved its
      // bones and no muscle shortened or was stretched)
      const urls = [].concat( app.section?.motionsUrl || [] );
      Promise.all( urls.map( ( u ) => fetch( u, { cache: 'no-cache' } ).then( ( r ) => ( r.ok ? r.json() : null ) ).catch( () => null ) ) ).then( ( list ) => {
        const muscles = Object.assign( {}, ...list.map( ( m ) => m?.muscles ) );
        if ( Object.keys( muscles ).length ) data.muscles = muscles;
        then?.();
      } );
    } ).catch( () => {} );
  };

  const stop = () => {
    if ( raf ) cancelAnimationFrame( raf );
    raf = 0;
    if ( motion ) motion.stop();
    motion = null; playing = null;
  };
  viewer.on( 'select', stop );
  viewer.on( 'level', stop );
  // (redesign) the model is covered (the Study page): a playing movement stands still where it is, as after a
  // second tap on its button (pauseRow: the pause of the card's block that was drawn last)
  let pauseRow = null;
  const pause = () => { if ( raf && pauseRow ) pauseRow(); };

  // the joints a card stands for, on the bone it was opened from (a card of many joints: the spine's, the fingers')
  const jointsOf = ( cardId, partId ) => {
    const all = Object.entries( data.joints ).filter( ( [ , j ] ) => ( j.card === cardId || j.cards?.includes( cardId ) ) );
    const here = all.filter( ( [ , j ] ) => j.bones.includes( partId ) );
    return ( here.length ? here : all ).filter( ( [ , j ] ) => j.bones.some( ( b ) => viewer.parts.has( b ) ) );
  };

  const start = ( key, ids ) => {
    if ( ! motion || playing !== key ) {
      stop();
      motion = new JointMotion( viewer, data, ids );
      playing = key;
      if ( viewer.apart?.on ) viewer.setApart( false, 0 );
      const own = motion.motions.filter( ( m ) => m.kind !== 'follow' ), f = own[ 0 ]?.frame; // (the kneecap goes along with the knee)
      const vw = f && ( viewer.section.views[ f.view ] || viewer.section.views.home );
      if ( vw && own.length === 1 ) {
        const W = viewer.root.matrixWorld;
        const radius = f.radius * W.getMaxScaleOnAxis(), target = new THREE.Vector3( ...f.target ).applyMatrix4( W );
        viewer.flyTo( { theta: viewer._viewTheta( vw ), phi: vw.phi, radius, target }, 500 );
        viewer._pivotHold = viewer.selected;
      }
    }
    return motion;
  };

  // (right under the card's heading lines, before its text: a joint's movements are what its card is opened for)
  const place = ( card, box ) => { const meta = card.querySelector( '.landmark-meta' ); if ( meta ) meta.after( box ); else card.append( box ); };
  // the block on a landmark card (js/feat_landmarks.js landmarkCard)
  const row = ( entry, card, refresh ) => {
    const cardId = entry.card?.id || entry.id;
    if ( ! data ) { load( refresh ); return; }
    const joints = jointsOf( cardId, entry.part );
    if ( ! joints.length ) { stop(); return; }
    const lang = getLang();
    const box = element( 'section', 'joint-moves' );
    box.id = 'joint-moves';
    box.append( element( 'h4', null, t( 'joint_moves' ) ) );
    // (the kind is said only on a joint's own card: a card it shares, as the facet joints' with the discs, is another kind of joint)
    const kinds = [ ...new Set( joints.filter( ( [ , j ] ) => j.card === cardId ).map( ( [ , j ] ) => j.kind_name?.[ lang ] ).filter( Boolean ) ) ];
    if ( kinds.length ) box.append( element( 'p', 'joint-kind muted', t( 'joint_kind' ) + ': ' + kinds.join( ', ' ) ) );
    // the movements, by kind (flexion, extension...): one button plays that kind at every joint of the card here
    const groups = new Map();
    for ( const [ , j ] of joints ) for ( const id of j.motions || [] ) {
      const m = data.motions[ id ];
      if ( ! m || m.kind === 'posture' || m.kind === 'follow' ) continue; // (a held position is not a movement of its own, nor is what goes along with one)
      if ( ! groups.has( m.kind ) ) groups.set( m.kind, [] );
      groups.get( m.kind ).push( id );
    }
    if ( ! groups.size ) {
      const mobile = joints.some( ( [ , j ] ) => j.mobility === 'slight' );
      box.append( element( 'p', 'joint-none', t( mobile ? 'joint_slight' : 'joint_fixed' ) ) );
      place( card, box );
      return;
    }
    const list = element( 'div', 'joint-move-list' );
    const range = element( 'input', 'motion-range' );
    Object.assign( range, { type: 'range', min: '0', max: '1', step: '0.01', value: '0' } );
    range.id = 'joint-range';
    range.setAttribute( 'aria-label', t( 'joint_scrub' ) );
    let current = null;
    const buttons = new Map();
    const mark = () => { for ( const [ k, b ] of buttons ) { b.setAttribute( 'aria-pressed', String( k === current && !! raf ) ); b.classList.toggle( 'is-current', k === current ); } };
    const pause = () => { if ( raf ) cancelAnimationFrame( raf ); raf = 0; mark(); };
    pauseRow = pause;
    const play = ( kind ) => {
      const key = cardId + '|' + entry.part + '|' + kind;
      if ( current === kind && raf ) { pause(); return; }
      if ( raf ) { cancelAnimationFrame( raf ); raf = 0; }
      const m = start( key, groups.get( kind ) );
      current = kind;
      const t0 = performance.now() - Math.acos( 1 - 2 * Math.min( 1, Math.max( 0, m.t ) ) ) / ( 2 * Math.PI ) * PERIOD_MS;
      const step = ( now ) => {
        const k = ( ( now - t0 ) % PERIOD_MS ) / PERIOD_MS;
        const u = 0.5 - 0.5 * Math.cos( 2 * Math.PI * k );
        m.set( u );
        range.value = String( u );
        raf = requestAnimationFrame( step );
      };
      raf = requestAnimationFrame( step );
      mark();
    };
    for ( const [ kind, ids ] of groups ) {
      const first = data.motions[ ids[ 0 ] ];
      // one joint: the movement's full name; several joints of one card: the kind's own word
      const word = ids.length === 1 ? first.name[ lang ] : ( textIn( 'joint_move_' + kind, lang ) || first.name[ lang ] );
      const b = element( 'button', 'joint-move' );
      b.type = 'button';
      b.dataset.kind = kind;
      b.append( element( 'span', 'joint-move-name', word.charAt( 0 ).toLocaleUpperCase( lang ) + word.slice( 1 ) ) );
      const texts = [ ...new Set( ids.map( ( id ) => rangeText( data.motions[ id ].range ) ) ) ];
      if ( texts.length === 1 && texts[ 0 ] ) b.append( element( 'span', 'joint-move-range muted', texts[ 0 ] ) );
      b.addEventListener( 'click', () => play( kind ) );
      buttons.set( kind, b );
      list.append( b );
    }
    range.addEventListener( 'input', () => {
      if ( ! current ) current = groups.keys().next().value;
      pause();
      start( cardId + '|' + entry.part + '|' + current, groups.get( current ) ).set( + range.value );
      mark();
    } );
    box.append( list, range );
    place( card, box );
  };
  return { row, stop, pause, get data() { return data; }, load,
    // for the tests and the preview pictures: hold motions (ids or a set's id) at t
    hold( ids, at = 1 ) {
      if ( ! data ) return false;
      const list = ( Array.isArray( ids ) ? ids : [ ids ] ).flatMap( ( id ) => data.sets?.[ id ]?.motions || [ id ] );
      stop();
      motion = new JointMotion( viewer, data, list );
      playing = 'hold';
      motion.set( at );
      return motion.motions.length;
    } };
}
