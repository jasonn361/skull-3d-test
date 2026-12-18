// The muscle motion on a muscle's card (soft tissue, 2026-12-17): a Play button and a slider under the
// card's text. Play runs the action once there and back (rest -> full -> rest) on the model itself;
// the slider holds it at any point. Selecting another part, closing the card or changing the level
// puts everything back at rest. Data: the section's motions file (registry "motions").
import { MuscleMotion, SHORT_COLOUR, LONG_COLOUR } from './muscle_motion.js';
import { getLang, t } from './i18n.js';
import * as THREE from 'three';

const PERIOD_MS = 2600; // one contraction and back

function element( tag, className, text ) {
  const node = document.createElement( tag );
  if ( className ) node.className = className;
  if ( text ) node.textContent = text;
  return node;
}

export function mountMotion( viewer, card, url ) {
  let data = null, motion = null, raf = 0, row = null;
  const opts = { highlight: true, only: false }; // the two switches, kept while the page is open
  fetch( url, { cache: 'no-cache' } ).then( ( r ) => ( r.ok ? r.json() : null ) ).then( ( d ) => { data = d; if ( d && viewer.selected ) card.refresh?.(); } ).catch( () => {} );

  const stop = () => {
    if ( raf ) cancelAnimationFrame( raf );
    raf = 0;
    if ( motion ) motion.stop();
    motion = null;
  };
  viewer.on( 'select', stop );
  // a group's card opened or closed: whatever played goes back to rest
  for ( const name of [ 'openGroup', 'closeGroup' ] ) {
    const own = card[ name ].bind( card );
    card[ name ] = ( ...args ) => { stop(); return own( ...args ); };
  }
  viewer.on( 'level', stop );

  // key: the card's id (a muscle, or a group of them); ids: the muscles that act
  const start = ( key, ids ) => {
    if ( ! motion || motion.id !== key ) {
      stop();
      motion = new MuscleMotion( viewer, data, ids );
      motion.id = key;
      Object.assign( motion, opts );
    }
    // the spread would move the parts the motion turns: every part home first
    if ( viewer.apart?.on ) viewer.setApart( false, 0 );
    // the first time: the camera on the joint and the part that moves, from the side it moves in
    if ( ! motion.framed ) {
      motion.framed = true;
      const f = motion.motions[ 0 ]?.frame;
      const vw = f && ( viewer.section.views[ f.view ] || viewer.section.views.home );
      if ( vw ) {
        const W = viewer.root.matrixWorld; // (the model's own frame to the scene's)
        const radius = f.radius * W.getMaxScaleOnAxis(), target = new THREE.Vector3( ...f.target ).applyMatrix4( W );
        // (the view already keeps clear of the card: js/main.js updateInsets)
        viewer.flyTo( { theta: viewer._viewTheta( vw ), phi: vw.phi, radius, target }, 500 );
        viewer._pivotHold = viewer.selected; // (the view stays on the joint, not glided back onto the muscle)
      }
    }
    return motion;
  };

  // a muscle's card: its own action
  card.motionRow = ( part, box ) => {
    if ( data?.muscles?.[ part.id ]?.length ) row_( part.id, [ part.id ], box );
  };
  // a group's card (the hamstrings, the quadriceps...): its members together, in the action most of them have
  card.motionGroupRow = ( groupId, box ) => {
    const ids = ( data?.groups?.[ groupId ] || [] ).filter( ( id ) => viewer.parts.has( id ) );
    if ( ids.length ) row_( groupId, ids, box );
  };

  const row_ = ( key, ids, box ) => {
    const probe = new MuscleMotion( viewer, data, ids );
    if ( ! probe.ok ) return;
    const acts = probe.motions.map( ( m ) => m.id );
    const lang = getLang();
    row = element( 'div', 'motion-row' );
    row.id = 'motion-row';
    const names = acts.map( ( a ) => data.motions[ a ]?.name?.[ lang ] ).filter( Boolean );
    const label = element( 'span', 'motion-name', t( 'motion_label' ) + ': ' + names.join( ', ' ) );
    const play = element( 'button', 'motion-play', t( 'motion_play' ) );
    play.type = 'button';
    play.id = 'motion-play';
    const range = element( 'input', 'motion-range' );
    Object.assign( range, { type: 'range', min: '0', max: '1', step: '0.01', value: String( motion?.id === key ? motion.t : 0 ) } );
    range.id = 'motion-range';
    range.setAttribute( 'aria-label', t( 'motion_scrub' ) );
    play.addEventListener( 'click', () => {
      const m = start( key, ids );
      if ( raf ) { cancelAnimationFrame( raf ); raf = 0; play.textContent = t( 'motion_play' ); return; }
      play.textContent = t( 'motion_pause' );
      const t0 = performance.now() - Math.acos( 1 - 2 * Math.min( 1, Math.max( 0, m.t ) ) ) / ( 2 * Math.PI ) * PERIOD_MS;
      const step = ( now ) => {
        const k = ( ( now - t0 ) % PERIOD_MS ) / PERIOD_MS;
        const u = 0.5 - 0.5 * Math.cos( 2 * Math.PI * k ); // rest -> full -> rest, eased
        m.set( u );
        range.value = String( u );
        raf = requestAnimationFrame( step );
      };
      raf = requestAnimationFrame( step );
    } );
    range.addEventListener( 'input', () => {
      if ( raf ) { cancelAnimationFrame( raf ); raf = 0; play.textContent = t( 'motion_play' ); }
      start( key, ids ).set( + range.value );
    } );
    const controls = element( 'div', 'motion-controls' );
    controls.append( play, range );
    // the switches: colour the affected muscles; show only them (with the bones)
    const toggle = ( key, word ) => {
      const box = element( 'label', 'motion-switch' );
      const input = element( 'input' );
      input.type = 'checkbox';
      input.id = 'motion-' + key;
      input.checked = opts[ key ];
      input.addEventListener( 'change', () => {
        opts[ key ] = input.checked;
        if ( key === 'only' && input.checked && ! motion ) start( key, ids ).set( + range.value );
        if ( motion ) { Object.assign( motion, opts ); motion.look(); }
      } );
      box.append( input, element( 'span', null, t( word ) ) );
      return box;
    };
    const switches = element( 'div', 'motion-switches' );
    switches.append( toggle( 'highlight', 'motion_highlight' ), toggle( 'only', 'motion_only' ) );
    const legend = element( 'div', 'motion-legend' );
    for ( const [ colour, word ] of [ [ SHORT_COLOUR, 'motion_shortens' ], [ LONG_COLOUR, 'motion_stretches' ] ] ) {
      const dot = element( 'span', 'motion-dot' );
      dot.style.background = colour;
      const item = element( 'span', 'motion-key' );
      item.append( dot, t( word ) );
      legend.append( item );
    }
    row.append( label, controls, switches, legend );
    // (2026-12-18: the person could not find Play: inside the overview it sat below the fold of the peek sheet.
    // The row now stands in the card itself, just above its buttons, where it is always in sight)
    document.getElementById( 'motion-row' )?.remove();
    const actions = document.querySelector( '#card .card-actions' );
    if ( actions ) actions.before( row ); else box.append( row );
  };
  return { stop };
}
