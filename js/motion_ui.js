// The muscle motion on a muscle's card (soft tissue, 2026-12-17): a Play button and a slider, first on the
// card's overview (redesign: under the text they were out of sight on most screens). Play runs the action once
// there and back (rest -> full -> rest) on the model itself; the slider holds it at any point. Selecting another
// part, closing the card or changing the level puts everything back at rest. Data: the section's motions file
// (registry "motions").
import { MuscleMotion, SHORT_COLOUR, LONG_COLOUR } from './muscle_motion.js';
import { MuscleDrape } from './muscle_drape.js';
import { motionAhead } from './play_ahead.js';
import { playView, ownSide, throughNow, Sights, drawnNow, drawnWith } from './play_view.js';
import { allNow, byHand } from './turns.js';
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

// The Play button: a triangle and "Play", or two bars and "Pause" while it runs. Both words stand in it, one of them
// not visible (nor read out), so its width and the slider beside it stay as they are.
const PLAY_ICON = '<svg viewBox="0 0 24 24" width="17" height="17" fill="currentColor" aria-hidden="true"><path class="at-rest" d="M7.5 4.6v14.8a1 1 0 0 0 1.52.85l12-7.4a1 1 0 0 0 0-1.7l-12-7.4a1 1 0 0 0-1.52.85z"/><path class="at-play" d="M6.5 4.5h3.8v15H6.5zM13.7 4.5h3.8v15h-3.8z"/></svg>';
function playButton() {
  const play = element( 'button', 'motion-play' ), words = element( 'span', 'motion-play-words' );
  play.type = 'button';
  play.id = 'motion-play';
  play.innerHTML = PLAY_ICON;
  words.append( element( 'span', 'at-rest', t( 'motion_play' ) ), element( 'span', 'at-play', t( 'motion_pause' ) ) );
  play.append( words );
  return play;
}
const showPlaying = ( play, on ) => play?.classList.toggle( 'playing', on );

// Two files' entries by id. What stands in both under the same id is joined too, the later file's word first: the arm's file
// tells less about the shoulder's joints than the back's, and taken whole it left the back's movements without the bones they
// move (2026-12-23: with the arm in the view, the rhomboids' Play moved nothing).
const plain = ( x ) => !! x && typeof x === 'object' && ! Array.isArray( x );
const joined = ( a = {}, b ) => {
  const out = { ...a };
  for ( const [ id, v ] of Object.entries( b ) ) out[ id ] = plain( v ) && plain( a[ id ] ) ? { ...a[ id ], ...v } : v;
  return out;
};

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
      else if ( v && typeof v === 'object' ) d[ k ] = joined( d[ k ], v );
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
  // muscle: the right one's, mirrored), fetched with the muscle's card. (2026-12-23) A group's Play makes the same turns as
  // the muscle it is like (the superficial back muscles as the rhomboids): that one's
  const drapes = new Map(); // file and side -> { ready: Promise, it: MuscleDrape once there }
  const drapeOf = ( ids, key ) => {
    const id = ids.length === 1 ? ids[ 0 ] : data.plays?.[ key ]?.like, url = data.drape?.[ id ], left = /_l$/.test( id ), at = url + left;
    if ( ! url ) return null;
    let d = drapes.get( at );
    if ( ! d ) {
      drapes.set( at, d = { it: null, ready: null } );
      d.ready = fetch( url, { cache: 'no-cache' } ).then( ( r ) => ( r.ok ? r.json() : null ) ).then( ( j ) => { if ( j ) d.it = new MuscleDrape( j, left ); } ).catch( () => { drapes.delete( at ); } );
    }
    return d;
  };

  // (2026-12-22) the painted landmarks of the muscle that acts step back while its card shows it at work, so it turns red
  // (js/feat_landmarks.js; the setting "Show on model" stays as it is)
  const tell = () => { viewer.motionShown = !! motion && opts.highlight; viewer.emit( 'motion', { on: viewer.motionShown } ); };

  // What hides a deep muscle goes see-through while its Play runs (js/play_view.js); never what works with it, what is
  // stretched, what it pulls along, a bone it is fastened to (data.fastened: tools/motions/attached.py) or a tendon.
  let under = null; // { ids, aux, solid, eye: where the eye stood at the last look, at; first: the steps of a first look that is not done (viewSteps) }
  const looking = () => !! under?.first && viewer._focusWait?.steps === under.first;
  function* peel( u ) { viewer.setSeeThrough( yield* throughNow( viewer, u.ids, u.aux, u.solid ) ); }
  const peelSoon = ( u = under ) => viewer._afterDrawn( () => under === u && viewer.inSteps( peel( u ), () => under === u ) );
  // the model was turned by hand: what lies in front now (at most twice a second, after 12 degrees)
  const lookAgain = ( now = performance.now() ) => {
    if ( ! under || ! motion || viewer.tween || now - under.at < 500 || looking() ) return;
    const eye = viewer._eyeDir();
    if ( eye[ 0 ] * under.eye[ 0 ] + eye[ 1 ] * under.eye[ 1 ] + eye[ 2 ] * under.eye[ 2 ] > 0.978 ) return;
    under.eye = eye; under.at = now;
    peelSoon();
  };
  viewer.controls?.addEventListener?.( 'end', () => { if ( under ) setTimeout( lookAgain, 520 ); } );

  // (2026-12-23) the Play of the card that is open is made ready while the page rests, before anyone asks for it
  const ahead = motionAhead( viewer );

  const stop = () => {
    if ( raf ) cancelAnimationFrame( raf );
    raf = 0;
    const was = motion;
    if ( motion ) motion.stop();
    if ( looking() ) viewer._focusWait = null;
    motion = under = null;
    viewer.setSeeThrough?.( null );
    if ( was ) tell();
  };
  viewer.on( 'select', ( id ) => { stop(); if ( ahead.key !== id ) ahead.drop(); } );
  // (redesign) the model is covered (the Study page): a playing animation stands still where it is, as after a
  // tap on Pause, instead of running on behind the page
  const pause = () => {
    if ( ! raf ) return;
    cancelAnimationFrame( raf );
    raf = 0;
    showPlaying( document.getElementById( 'motion-play' ), false );
    ahead.stands();
  };
  // a group's card opened or closed: whatever played goes back to rest
  for ( const name of [ 'openGroup', 'closeGroup' ] ) {
    const own = card[ name ].bind( card );
    card[ name ] = ( ...args ) => { stop(); return own( ...args ); };
  }
  // a new level of detail (the first Play's turn of the view loads the detailed level): the motion goes on, on it (the one that is made
  // ready ahead: js/play_ahead.js)
  viewer.on( 'level', () => {
    if ( motion && motion !== ahead.m ) motion.relevel();
    lookAhead();
  } );

  // the motion of a card's Play, being made ready
  const readyFor = ( key, ids ) => {
    const m = ahead.of( key ) || new MuscleMotion( viewer, data, ids, data.plays?.[ key ] ), d = drapeOf( ids, key );
    if ( ! m.ok || ahead.m === m ) return m;
    if ( d ) { m.drape = d.it; if ( ! d.it ) d.ready.then( () => { m.drape = d.it; } ); }
    ahead.take( key, m, d && ! d.it ? d.ready : null );
    own = m;
    lookAhead();
    return m;
  };

  // Where the Play m is looked at from, and what goes see-through for it (js/play_view.js), in steps. drawn: what is drawn when it is
  // asked for. ready: only what that takes to know is found out.
  let sights = null; // what is known already, as long as the same is drawn (of)
  function* viewSteps( m, key, drawn, ready = false ) {
    // what the picture has to hold: the muscle, and all the places the movement takes the bones to. A small movement that
    // turns no joint (the face's, the throat's) is come nearer to
    const first = m.motions[ 0 ], aux = new Set(), keep = new Set( m.acting ), to = { ...m.extent(), closer: ! first };
    for ( const q of m.motions ) {
      const moving = m.moving( q );
      for ( const b of moving ) keep.add( b );
      for ( const b of [ ...( data.joints[ q.joint ]?.bones || [] ), ...moving, ...( q.rests_on || [] ) ] ) { const p = viewer.parts.get( b ); if ( p?.aux ) aux.add( p.aux ); }
    }
    // the side it is seen from, should it have to be turned to: the one its data names (tools/motions/known.py; a Play put
    // together from several turns; the belly wall: from behind one would look at its inside; with a fourth number, whatever
    // hides the muscle there), else where the least lies in front of the muscle
    const play = data.plays?.[ key ], from = play?.from || data.seen_from?.[ play?.like || key ] || [ ...m.motions, ...m.contracts ].find( ( q ) => q.frame?.from )?.frame.from;
    const axis = first && new THREE.Vector3( ...( first.axis || data.joints[ first.joint ].axis ) ).normalize(), named = from && new THREE.Vector3( ...from.slice( 0, 3 ) ).normalize();
    to.must = from?.[ 3 ];
    // (what stays solid is asked for only when something may go see-through: what the muscle pulls along takes the whole plan to know)
    const acting = [ ...m.acting ];
    let all = null;
    const solid = { has: ( id ) => ( all ||= new Set( [ ...keep, ...m.affected, ...acting.flatMap( ( a ) => data.fastened?.[ a ] || [] ) ] ) ).has( id ) };
    const of = [ viewer.shapes, key, ...drawn ].join();
    if ( sights?.of !== of ) sights = Object.assign( new Sights( viewer, acting, drawnWith( aux, drawn ), solid ), { of } );
    const S = sights;
    if ( ! ready ) under = { ids: acting, aux, solid, eye: [ 0, 0, 0 ], at: performance.now() };   // (should a hand on the model call this look off)
    to.dir = named && from[ 3 ] !== undefined ? named : yield* ownSide( S, { axis, way: to.way, keep, from: named } );
    // (it turns only when the muscle is hidden from where one looks: js/play_view.js)
    const seen = yield* playView( S, to, keep, ready );
    if ( ready ) return;
    viewer.motionView = seen; // (for the tests)
    // (moved: the view stays on the joint, not glided back onto the muscle)
    if ( seen.did !== 'kept' ) viewer._pivotHold = viewer.selected;
    under = seen.deep || seen.through.size ? { ids: acting, aux, solid, eye: viewer._eyeDir(), at: performance.now() } : null;
    viewer.setSeeThrough( seen.through );
  }
  // (2026-12-28) That held the page for 30 to 50 ms at the tap on Play. It is found out while the card is open and the page rests, for
  // where one looks from then; the model was turned: once more for where one looks from now
  let own = null; // the motion that is made ready for a muscle's card
  const lookAhead = () => { if ( own && ahead.m === own && ! raf ) ahead.also( viewSteps( own, ahead.key, drawnNow( viewer ), true ) ); };
  viewer.on( 'rest', lookAhead );

  // key: the card's id (a muscle, or a group of them); ids: the muscles that act
  // glide: the spread goes home in its own animation first (a Play; see the step's wait), else at once (the scrub)
  const start = ( key, ids, glide = false ) => {
    if ( ! motion || motion.id !== key ) {
      stop();
      motion = readyFor( key, ids );
      motion.id = key;
      Object.assign( motion, { t: 0, lead: 1, framed: false }, opts );
      const m = motion, d = drapeOf( ids, key );
      if ( d && ! d.it ) d.ready.then( () => { if ( d.it && motion === m && m.plan.size ) m.set( m.t ); } );
      tell();
    }
    // the spread would move the parts the motion turns: every part home first
    // (a spread still waiting for its preparation would start mid-motion; the card's button reads its state again)
    if ( viewer.apartPending ) { viewer.cancelApartSoon(); viewer.emit( 'apart', { on: false, id: null } ); }
    // (person, 2026-12-18 "a quick geometry explosion when playing for the first time": selecting a muscle spreads
    // the others, and the first Play put them all back in one frame; now they glide home, then the motion starts)
    if ( viewer.apart?.on ) viewer.setApart( false, glide ? undefined : 0 );
    // (a whole that a row of the Relations tab lit, the iliopsoas: the bones it moves are drawn in full again)
    viewer.setLit?.( null );
    // (person, 2026-12-18) on Play the view turns to the side where the muscle is, when it cannot be seen from here
    if ( ! motion.framed ) {
      motion.framed = true;
      // (got ready while the card was open: known at once. Else its colours and its first pictures come first, then this, a little at a
      // time; a hand on the model meanwhile calls it off, and what hides the muscle is looked for when it is let go: lookAgain)
      const steps = viewSteps( motion, key, drawnNow( viewer ) );
      if ( ! byHand() ) allNow( steps );
      else if ( ! steps.next().done ) { under.first = steps; viewer.lookSoon( steps ); }
    }
    return motion;
  };

  // a muscle's card: its own action
  card.motionRow = ( part, box ) => {
    if ( data?.muscles?.[ part.id ]?.length ) row_( part.id, [ part.id ], box );
  };
  // a group's card (the hamstrings, the quadriceps...): the movement most of its muscles share (tools/motions/groups.py);
  // no movement in common, no Play
  card.motionGroupRow = ( groupId, box ) => {
    const ids = ( data?.plays?.[ groupId ]?.acting || [] ).filter( ( id ) => viewer.parts.has( id ) );
    if ( ids.length ) row_( groupId, ids, box );
  };

  const row_ = ( key, ids, box ) => {
    const probe = readyFor( key, ids );
    if ( ! probe.ok ) return;
    const acts = [ ...probe.motions, ...probe.contracts ].map( ( m ) => m.id );
    const lang = getLang();
    row = element( 'div', 'motion-row' );
    row.id = 'motion-row';
    // (a muscle's own label, when its file gives one: "nghiêng thân sang phải", not every segment's joint)
    const own = data.labels?.[ key ]?.[ lang ] || data.labels?.[ data.plays?.[ key ]?.like || key ]?.[ lang ];
    const names = own ? [ own ] : [ ...new Set( acts.map( ( a ) => data.motions[ a ]?.name?.[ lang ] ).filter( Boolean ) ) ];
    const label = element( 'span', 'motion-name', t( 'motion_label' ) + ': ' + names.join( ', ' ) );
    const play = playButton();
    showPlaying( play, !! raf && motion?.id === key );
    const range = element( 'input', 'motion-range' );
    Object.assign( range, { type: 'range', min: '0', max: '1', step: '0.01', value: String( motion?.id === key ? motion.t : 0 ) } );
    range.id = 'motion-range';
    range.setAttribute( 'aria-label', t( 'motion_scrub' ) );
    // (the card written again while it plays, with the texts that arrived: the new slider follows)
    const bar = () => ( range.isConnected ? range : document.getElementById( 'motion-range' ) || range );
    play.addEventListener( 'click', () => {
      if ( ! raf && motion?.id === key ) motion.framed = false; // (each Play turns the view to the muscle again)
      const fresh = motion?.id !== key;
      const m = start( key, ids, ! raf );
      // (2026-12-22) a Play that starts away from rest (the arm overhead) goes there first, not in one jump
      if ( fresh && m.starts ) m.lead = 0;
      let led = null;
      if ( raf ) { cancelAnimationFrame( raf ); raf = 0; showPlaying( play, false ); ahead.stands(); return; }
      showPlaying( play, true );
      ahead.play();
      m.look();   // (its colours at once, should it have to wait a moment)
      more.hidden = false;
      let t0 = performance.now() - Math.acos( 1 - 2 * Math.min( 1, Math.max( 0, m.t ) ) ) / ( 2 * Math.PI ) * PERIOD_MS;
      let wait = !! viewer._ap?.anim || ahead.waits;
      const step = ( now ) => {
        // the spread still on its way home: the parts are not touched until it is (then the motion starts from here); nor
        // until the movement is ready
        if ( wait ) {
          if ( viewer._ap?.anim || ahead.waits ) { t0 = now; raf = requestAnimationFrame( step ); return; }
          wait = false; t0 = now - Math.acos( 1 - 2 * Math.min( 1, Math.max( 0, m.t ) ) ) / ( 2 * Math.PI ) * PERIOD_MS;
        }
        if ( m.lead < 1 ) {
          led ??= now - ( 0.5 - Math.sin( Math.asin( 1 - 2 * m.lead ) / 3 ) ) * LEAD_MS; // (paused half way there: on from there)
          const q = Math.min( 1, ( now - led ) / LEAD_MS );
          m.lead = q * q * ( 3 - 2 * q );
          m.set( 0 );
          bar().value = '0'; t0 = now;
          raf = requestAnimationFrame( step );
          return;
        }
        const k = ( ( now - t0 ) % PERIOD_MS ) / PERIOD_MS;
        const u = 0.5 - 0.5 * Math.cos( 2 * Math.PI * k ); // rest -> full -> rest, eased
        m.set( u );
        lookAgain( now );
        bar().value = String( u );
        raf = requestAnimationFrame( step );
      };
      raf = requestAnimationFrame( step );
    } );
    range.addEventListener( 'input', () => {
      if ( raf ) { cancelAnimationFrame( raf ); raf = 0; showPlaying( play, false ); }
      const m = start( key, ids );
      more.hidden = false;
      m.lead = 1;
      m.set( + range.value );
      ahead.stands();
    } );
    const controls = element( 'div', 'motion-controls' ), more = element( 'div', 'motion-more' );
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
        if ( motion ) { Object.assign( motion, opts ); motion.look(); if ( under && ! looking() ) if ( byHand() ) peelSoon(); else allNow( peel( under ) ); }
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
    // the switches and what the colours mean: once the muscle has moved
    more.append( switches, legend );
    more.hidden = motion?.id !== key;
    row.append( label, controls, ...( why ? [ why ] : [] ), more );
    box.prepend( row );
  };
  // (Reset: at rest, its switches as at first)
  const reset = () => { stop(); Object.assign( opts, { highlight: true, only: false } ); };
  return { stop, pause, reset };
}
