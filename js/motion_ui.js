// The muscle motion on a muscle's card (soft tissue, 2026-12-17): a Play button and a slider under the
// card's text. Play runs the action once there and back (rest -> full -> rest) on the model itself;
// the slider holds it at any point. Selecting another part, closing the card or changing the level
// puts everything back at rest. Data: the section's motions file (registry "motions").
import { MuscleMotion, SHORT_COLOUR, LONG_COLOUR } from './muscle_motion.js';
import { MuscleDrape } from './muscle_drape.js';
import { playView, ownSide, coversNow } from './play_view.js';
import { getLang, t } from './i18n.js';
import * as THREE from 'three';

const PERIOD_MS = 2600; // one contraction and back
const LEAD_MS = 900; // from rest to where a Play starts, when that is somewhere else (the arm overhead)

function element( tag, className, text ) {
  const node = document.createElement( tag );
  if ( className ) node.className = className;
  if ( text ) node.textContent = text;
  return node;
}

// the camera on Play: turned this far from the joint's axis towards the muscle; the right leg's outer side
const TURN = THREE.MathUtils.degToRad( 45 ), LATERAL = new THREE.Vector3( -1, 0, 0 );

export function mountMotion( viewer, card, url ) {
  let data = null, motion = null, raf = 0, row = null;
  const opts = { highlight: true, only: false }; // the two switches, kept while the page is open
  // (2026-12-18) a view of several soft layers or regions: every member's motions file, merged (their keys differ)
  const urls = Array.isArray( url ) ? url : [ url ];
  Promise.all( urls.map( ( u ) => fetch( u, { cache: 'no-cache' } ).then( ( r ) => ( r.ok ? r.json() : null ) ).catch( () => null ) ) ).then( ( list ) => {
    const got = list.filter( Boolean );
    if ( ! got.length ) return;
    const d = {};
    for ( const x of got ) for ( const [ k, v ] of Object.entries( x ) ) {
      if ( Array.isArray( v ) ) d[ k ] = [ ...( d[ k ] || [] ), ...v ];
      else if ( v && typeof v === 'object' ) d[ k ] = { ...( d[ k ] || {} ), ...v };
      else if ( ! ( k in d ) ) d[ k ] = v;
    }
    data = d;
    if ( viewer.selected ) card.refresh?.();
  } );
  // (2026-12-18, the person: "in the action tell what it moves and why it's important") why each muscle matters:
  // content/muscle_roles.json (tools/motions/check_roles.py: only what two publishers agree on), by the muscle's id
  // without "muscle." and its side
  let roles = null;
  fetch( 'content/muscle_roles.json', { cache: 'no-cache' } ).then( ( r ) => ( r.ok ? r.json() : null ) ).catch( () => null ).then( ( j ) => {
    roles = j?.roles || null;
    if ( roles && viewer.selected ) card.refresh?.();
  } );
  const roleOf = ( id ) => roles?.[ String( id ).replace( /^muscle\./, '' ).replace( /_[rl]$/, '' ) ] || null;

  // (2026-12-22) the worked-out muscle shapes of the Plays that have them (motions.json "drape": muscle -> file, a left
  // muscle: the right one's, mirrored), fetched with the muscle's card
  const drapes = new Map(); // muscle id -> { ready: Promise, it: MuscleDrape once there }
  const drapeOf = ( ids ) => {
    const url = ids.length === 1 && data.drape?.[ ids[ 0 ] ];
    if ( ! url ) return null;
    let d = drapes.get( ids[ 0 ] );
    if ( ! d ) {
      drapes.set( ids[ 0 ], d = { it: null, ready: null } );
      d.ready = fetch( url, { cache: 'no-cache' } ).then( ( r ) => ( r.ok ? r.json() : null ) ).then( ( j ) => { if ( j ) d.it = new MuscleDrape( j, /_l$/.test( ids[ 0 ] ) ); } ).catch( () => { drapes.delete( ids[ 0 ] ); } );
    }
    return d;
  };

  // (2026-12-22) the painted landmarks of the muscle that acts step back while its card shows it at work, so it turns red
  // (js/feat_landmarks.js; the setting "Show on model" stays as it is)
  const tell = () => { viewer.motionShown = !! motion && opts.highlight; viewer.emit( 'motion', { on: viewer.motionShown } ); };

  // What lies in front of a deep muscle goes see-through while its Play runs (js/play_view.js): the muscles that work with it
  // in a see-through red, those that are stretched in yellow, all else as the see-through layers are.
  let deep = null; // { ids, aux, keep, eye: where the eye stood at the last look, at }
  const seeThrough = ( parts ) => viewer.setSeeThrough( motion ? new Map( [ ...parts ].map( ( id ) => [ id, ! motion.highlight ? null : motion.shortening.has( id ) ? SHORT_COLOUR : motion.stretched.has( id ) ? LONG_COLOUR : null ] ) ) : null, parts.layers );
  // she turned the model: what lies in front now (at most twice a second, once she has turned it by 12 degrees)
  const lookAgain = ( now = performance.now() ) => {
    if ( ! deep || ! motion || viewer.tween || now - deep.at < 500 ) return;
    const eye = viewer._eyeDir();
    if ( eye[ 0 ] * deep.eye[ 0 ] + eye[ 1 ] * deep.eye[ 1 ] + eye[ 2 ] * deep.eye[ 2 ] > 0.978 ) return;
    deep.eye = eye; deep.at = now;
    seeThrough( coversNow( viewer, deep.ids, deep.aux, deep.keep ) );
  };
  viewer.controls?.addEventListener?.( 'end', () => { if ( deep ) setTimeout( lookAgain, 520 ); } );

  const stop = () => {
    if ( raf ) cancelAnimationFrame( raf );
    raf = 0;
    const was = motion;
    if ( motion ) motion.stop();
    motion = deep = null;
    viewer.setSeeThrough?.( null );
    if ( was ) tell();
  };
  viewer.on( 'select', stop );
  // a group's card opened or closed: whatever played goes back to rest
  for ( const name of [ 'openGroup', 'closeGroup' ] ) {
    const own = card[ name ].bind( card );
    card[ name ] = ( ...args ) => { stop(); return own( ...args ); };
  }
  // a new level of detail (the first Play's turn of the view loads the detailed level): the motion goes on, on it
  viewer.on( 'level', () => { if ( motion ) motion.relevel(); } );

  // key: the card's id (a muscle, or a group of them); ids: the muscles that act
  // glide: the spread goes home in its own animation first (a Play; see the step's wait), else at once (the scrub)
  const start = ( key, ids, glide = false ) => {
    if ( ! motion || motion.id !== key ) {
      stop();
      motion = new MuscleMotion( viewer, data, ids );
      motion.id = key;
      Object.assign( motion, opts );
      const m = motion, d = drapeOf( ids );
      if ( d ) { m.drape = d.it; if ( ! d.it ) d.ready.then( () => { if ( d.it && motion === m ) { m.drape = d.it; if ( m.plan.size ) m.set( m.t ); } } ); }
      tell();
    }
    // the spread would move the parts the motion turns: every part home first
    // (a spread still waiting for its preparation would start mid-motion; the card's button reads its state again)
    if ( viewer.apartPending ) { viewer.cancelApartSoon(); viewer.emit( 'apart', { on: false, id: null } ); }
    // (person, 2026-12-18 "a quick geometry explosion when playing for the first time": selecting a muscle spreads
    // the others, and the first Play put them all back in one frame; now they glide home, then the motion starts)
    if ( viewer.apart?.on ) viewer.setApart( false, glide ? undefined : 0 );
    // (person, 2026-12-18) on Play the view turns to the side where the muscle is: looking along the joint's
    // axis (the movement is seen flat on), turned 45 degrees towards the acting muscles, framing the joint and
    // the part that moves
    if ( ! motion.framed ) {
      motion.framed = true;
      const m0 = motion.motions[ 0 ], f = m0?.frame, j = m0 && data.joints[ m0.joint ];
      const dir = new THREE.Vector3(), to = { points: null, extent: () => motion.extent() }, aux = new Set(), keep = new Set( motion.acting );
      for ( const m of motion.motions ) {
        const moving = m.moving || data.joints[ m.joint ]?.moving || [];
        for ( const b of moving ) keep.add( b );
        for ( const b of [ ...( data.joints[ m.joint ]?.bones || [] ), ...moving, ...( m.rests_on || [] ) ] ) { const q = viewer.parts.get( b ); if ( q?.aux ) aux.add( q.aux ); }
      }
      if ( f && j ) {
        const W = viewer.root.matrixWorld;
        let radius = f.radius * 1.25; // (a little wider: the muscle belly and the joint both in view)
        const target = new THREE.Vector3( ...f.target );
        const a = new THREE.Vector3( ...( m0.axis || j.axis ) ).normalize(), pivot = new THREE.Vector3( ...j.pivot );
        const centre = new THREE.Vector3(); let n = 0;
        for ( const id of ids ) { const c = viewer.parts.get( id )?.def.center; if ( c ) { centre.add( new THREE.Vector3( ...c ) ); n ++; } }
        // (2026-12-22) a Play put together from several turns (tools/motions/shoulder.py) says itself where it is seen best
        // from, and its picture holds the whole movement (the arm overhead)
        if ( f.from ) { dir.fromArray( f.from ).normalize(); to.points = motion.extent().points; }
        else if ( n ) {
          const mid = centre.divideScalar( n ).clone(), off = centre.sub( pivot ), along = off.dot( a );
          // the side of the axis the muscle lies on; near the middle: the outer side (the usual side view)
          const side = Math.abs( along ) > 0.005 ? Math.sign( along ) : Math.sign( a.dot( LATERAL ) ) || 1;
          // turned towards the front or back side the muscle lies on (the up-down part of the offset only runs
          // along the limb, so it is left out); the joint and the muscle's middle both in the frame
          const perp = off.clone().addScaledVector( a, - along ); perp.y = 0; perp.addScaledVector( a, - perp.dot( a ) );
          target.lerp( mid.add( pivot ).multiplyScalar( 0.5 ), 0.7 );
          radius = Math.max( radius, off.length() * 3.2 );
          dir.copy( a ).multiplyScalar( side * Math.cos( TURN ) );
          if ( perp.lengthSq() > 1e-8 ) dir.addScaledVector( perp.normalize(), Math.sin( TURN ) );
        }
        to.radius = radius * W.getMaxScaleOnAxis(); to.target = target.applyMatrix4( W );
      } else {
        // a muscle that moves no joint (the face's, the throat's): seen from the side that shows it best, or that its data
        // names (the belly wall: from behind one would look at its inside)
        const from = motion.contracts.find( ( c ) => c.frame?.from )?.frame.from;
        if ( from ) dir.fromArray( from ).normalize(); else dir.copy( ownSide( viewer, [ ...motion.acting ], aux ) );
        to.closer = true;
      }
      if ( dir.lengthSq() > 1e-8 ) {
        to.dir = dir;
        // (only when the muscle is hidden from where one looks: js/play_view.js)
        const seen = playView( viewer, ids, to, aux, keep );
        // (moved: the view stays on the joint, not glided back onto the muscle)
        if ( seen.did !== 'kept' ) viewer._pivotHold = viewer.selected;
        deep = seen.deep ? { ids, aux, keep, eye: viewer._eyeDir(), at: performance.now() } : null;
        seeThrough( seen.through );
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
    drapeOf( ids );
    const acts = [ ...probe.motions, ...probe.contracts ].map( ( m ) => m.id );
    const lang = getLang();
    row = element( 'div', 'motion-row' );
    row.id = 'motion-row';
    // (a muscle's own label, when its file gives one: "nghiêng thân sang phải", not every segment's joint)
    const own = data.labels?.[ key ]?.[ lang ] || ( ids.length === 1 && data.labels?.[ ids[ 0 ] ]?.[ lang ] );
    const names = own ? [ own ] : [ ...new Set( acts.map( ( a ) => data.motions[ a ]?.name?.[ lang ] ).filter( Boolean ) ) ];
    const label = element( 'span', 'motion-name', t( 'motion_label' ) + ': ' + names.join( ', ' ) );
    const play = element( 'button', 'motion-play', t( 'motion_play' ) );
    play.type = 'button';
    play.id = 'motion-play';
    const range = element( 'input', 'motion-range' );
    Object.assign( range, { type: 'range', min: '0', max: '1', step: '0.01', value: String( motion?.id === key ? motion.t : 0 ) } );
    range.id = 'motion-range';
    range.setAttribute( 'aria-label', t( 'motion_scrub' ) );
    play.addEventListener( 'click', () => {
      if ( ! raf && motion?.id === key ) motion.framed = false; // (each Play turns the view to the muscle again)
      const fresh = motion?.id !== key;
      const m = start( key, ids, ! raf );
      // (2026-12-22) a Play that starts away from rest (the arm overhead) goes there first, not in one jump
      if ( fresh && [ ...m.motions, ...m.contracts ].some( ( x ) => x.from ) ) m.lead = 0;
      let led = null;
      if ( raf ) { cancelAnimationFrame( raf ); raf = 0; play.textContent = t( 'motion_play' ); return; }
      play.textContent = t( 'motion_pause' );
      let t0 = performance.now() - Math.acos( 1 - 2 * Math.min( 1, Math.max( 0, m.t ) ) ) / ( 2 * Math.PI ) * PERIOD_MS;
      let wait = !! viewer._ap?.anim;
      const step = ( now ) => {
        // the spread still on its way home: the parts are not touched until it is (then the motion starts from here)
        if ( wait ) {
          if ( viewer._ap?.anim ) { t0 = now; raf = requestAnimationFrame( step ); return; }
          wait = false; t0 = now - Math.acos( 1 - 2 * Math.min( 1, Math.max( 0, m.t ) ) ) / ( 2 * Math.PI ) * PERIOD_MS;
        }
        if ( m.lead < 1 ) {
          led ??= now - ( 0.5 - Math.sin( Math.asin( 1 - 2 * m.lead ) / 3 ) ) * LEAD_MS; // (paused half way there: on from there)
          const q = Math.min( 1, ( now - led ) / LEAD_MS );
          m.lead = q * q * ( 3 - 2 * q );
          m.set( 0 );
          range.value = '0'; t0 = now;
          raf = requestAnimationFrame( step );
          return;
        }
        const k = ( ( now - t0 ) % PERIOD_MS ) / PERIOD_MS;
        const u = 0.5 - 0.5 * Math.cos( 2 * Math.PI * k ); // rest -> full -> rest, eased
        m.set( u );
        lookAgain( now );
        range.value = String( u );
        raf = requestAnimationFrame( step );
      };
      raf = requestAnimationFrame( step );
    } );
    range.addEventListener( 'input', () => {
      if ( raf ) { cancelAnimationFrame( raf ); raf = 0; play.textContent = t( 'motion_play' ); }
      const m = start( key, ids );
      m.lead = 1;
      m.set( + range.value );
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
        if ( motion ) { Object.assign( motion, opts ); motion.look(); if ( deep ) seeThrough( coversNow( viewer, deep.ids, deep.aux, deep.keep ) ); }
        tell();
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
    const role = ids.length === 1 && roleOf( ids[ 0 ] );
    const why = role?.[ lang ] ? element( 'span', 'motion-why', t( 'motion_why' ) + ': ' + role[ lang ] ) : null;
    if ( why ) why.id = 'motion-why';
    row.append( ...( why ? [ label, why ] : [ label ] ), controls, switches, legend );
    box.append( row );
  };
  return { stop };
}
