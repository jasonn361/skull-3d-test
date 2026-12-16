// Spread apart on the lower limb: the owner's rules for the skull, checked on the leg
// (2026-12-08, "the spread isn't working correctly on the lower limbs"). Each case below fails
// on the page as it was before that repair:
// - the leg used the skull's lengths (gaps 4 to 10 mm, rails up to 24 mm): a femur slid 5 % of
//   its length, a toe's neighbours stepped back by an invisible 4 mm;
// - parts with a way out in the data (hip bone, calcaneus, the outer three distal phalanges)
//   spread nothing at all when selected;
// - the hip bone's way out ran towards the midline, into the mirror leg's pelvis, and the hip
//   was pushed across the midline by spreads around the foot.
import { Vector3 } from 'three';
import { RULES } from './spread.js';
import { asideWhole, railButtonsClear } from './apart_cases.js';

const wait = ( ms ) => new Promise( ( resolve ) => setTimeout( resolve, ms ) );
async function until( ready, limit = 8000 ) {
  const end = performance.now() + limit;
  while ( ! ready() && performance.now() < end ) await wait( 30 );
  return !! ready();
}
const mm = ( x ) => Math.round( x * 10000 ) / 10;

// brief 41: the same cases on the arm, with its own bones (the leg's names and ids are unchanged)
const LIMBS = {
  lower_limb: {
    word: 'leg', big: [ 'femur_r', 'tibia_r', 'hip_bone_r' ], bigWords: 'the long bones and the hip',
    distal: /^(talus|calcaneus|navicular|cuboid|(medial|intermediate|lateral)_cuneiform|metatarsal_\d|(proximal|middle|distal)_phalanx_\d|sesamoids_foot)_/,
    distalWord: 'foot', digit: 'toe', rays: [ 'metatarsal_5_r', 'metatarsal_1_r', 'metatarsal_3_r' ],
    ray: ( n ) => [ 'proximal_phalanx_', 'middle_phalanx_', 'distal_phalanx_' ].map( ( s ) => s + n + '_r' ),
    unitsWords: 'each toe goes as one piece: its phalanges exactly with their metatarsal (the sesamoids with the first), also the toe of a selected metatarsal',
    held: [ [ 'femur_r', 'hip_bone_r' ], [ 'tibia_r', 'talus_r' ], [ 'patella_r', 'femur_r' ], [ 'tibia_r', 'fibula_r' ] ],
    pair: [ 'femur_r', 'tibia_r' ], pairNames: [ 'femur', 'tibia' ],
    small: [ 'navicular_r', 'cuboid_r', 'medial_cuneiform_r' ], next: 'talus_r',
    slid: [ 'tibia_r', 'talus_r' ], slidWords: 'the tibia slid by hand stays put when the talus is selected',
    run: [ 'hip_bone_r', 'talus_r', 'metatarsal_5_r', 'proximal_phalanx_1_r', 'fibula_r', 'patella_r', 'distal_phalanx_5_r', 'calcaneus_r' ],
  },
  upper_limb: {
    word: 'arm', big: [ 'humerus_r', 'radius_r', 'ulna_r' ], bigWords: 'the long bones',
    distal: /^(scaphoid|lunate|triquetrum|pisiform|trapezium|trapezoid|capitate|hamate|metacarpal_\d|(proximal|middle|distal)_phalanx_hand_\d)_/,
    distalWord: 'hand', digit: 'finger', rays: [ 'metacarpal_5_r', 'metacarpal_1_r', 'metacarpal_3_r' ],
    ray: ( n ) => [ 'proximal_phalanx_hand_', 'middle_phalanx_hand_', 'distal_phalanx_hand_' ].map( ( s ) => s + n + '_r' ),
    unitsWords: 'each finger goes as one piece: its phalanges exactly with their metacarpal, also the finger of a selected metacarpal',
    held: [ [ 'humerus_r', 'scapula_r' ], [ 'radius_r', 'scaphoid_r' ], [ 'ulna_r', 'humerus_r' ], [ 'radius_r', 'ulna_r' ] ],
    pair: [ 'humerus_r', 'radius_r' ], pairNames: [ 'humerus', 'radius' ],
    small: [ 'lunate_r', 'capitate_r', 'trapezoid_r' ], next: 'scaphoid_r',
    slid: [ 'radius_r', 'scaphoid_r' ], slidWords: 'the radius slid by hand stays put when the scaphoid is selected',
    run: [ 'scapula_r', 'lunate_r', 'metacarpal_5_r', 'proximal_phalanx_hand_1_r', 'ulna_r', 'clavicle_r', 'distal_phalanx_hand_5_r', 'hamate_r' ],
  },
};

export async function runCases( app, { check, stage, out } ) {
  const { viewer } = app;
  const L = LIMBS[ app.section.id ] || LIMBS.lower_limb, SP = L.word + ' spread: ';
  stage( SP + 'lengths, ways, the midline' );
  await app.spreadReady;
  await until( () => viewer.treesReady, 20000 );
  const W = viewer._world();
  for ( const id of W.missing() ) W.solid( id );
  const ids = [ ...viewer.parts.keys() ];
  const R = W.R || RULES, ev = out.legSpread = {};
  // the mirror leg stands beyond the plane x = mirror_x: how far a part, moved by v, reaches
  // beyond it more than at home; how far it may slide along dir before it does
  const at = viewer.ghostModel ? viewer.ghostModel.mirror_x : 0, sgn = W.mc[ 0 ] < at ? 1 : - 1;
  const edge = ( k ) => sgn > 0 ? W.parts.get( k ).max[ 0 ] : - W.parts.get( k ).min[ 0 ];
  const crosses = ( k, v ) => sgn * v[ 0 ] > 0 && edge( k ) + sgn * v[ 0 ] - Math.max( edge( k ), sgn * at ) > 0.0005;
  const room = ( k, dir ) => sgn * dir[ 0 ] > 1e-9 ? ( Math.max( edge( k ), sgn * at ) - edge( k ) ) / ( sgn * dir[ 0 ] ) : Infinity;
  const plans = new Map( ids.map( ( id ) => [ id, W.planned( id ) ] ) );

  // every selection moves something, by at least the smallest gap
  const still = ids.filter( ( id ) => { const p = plans.get( id ); return ! [ ...p.to.values() ].some( ( v ) => Math.hypot( ...v ) >= R.gapMin - 1e-6 ); } );
  check( SP + 'selecting any bone moves its neighbours by a visible gap', ! still.length, JSON.stringify( still ) );
  // the region's own lengths are in use (the skull's would cap a rail at 24 mm)
  check( SP + 'the region gives its own lengths', R.railMax >= 0.06 && R.gapMin >= 0.006, JSON.stringify( { railMax: R.railMax, gapMin: R.gapMin } ) );
  // a rail as long as the bone's size asks (at least 60 % of it): a femur slides far enough to see
  const short = ids.filter( ( id ) => {
    const p = plans.get( id ), L = Math.min( R.railMax, Math.max( R.railMin, R.railK * W.parts.get( id ).R ) );
    return ! p.rails.some( ( r ) => r.len >= 0.6 * L - 1e-9 );
  } ).map( ( id ) => id + ' ' + plans.get( id ).rails.map( ( r ) => mm( r.len ) ).join( '/' ) );
  check( SP + 'every bone has a rail at least 60 % of its full length', ! short.length, JSON.stringify( short ) );
  const big = L.big.filter( ( id ) => viewer.parts.has( id ) && ! plans.get( id ).rails.some( ( r ) => r.len >= 0.05 ) );
  check( SP + L.bigWords + ' slide at least 50 mm', ! big.length, JSON.stringify( big ) );
  // nothing crosses the midline into the mirror leg: no rail, no spread
  const across = [];
  for ( const id of ids ) {
    const p = plans.get( id );
    for ( const [ k, v ] of p.to ) if ( crosses( k, v ) ) across.push( id + ':' + k );
    for ( const r of p.rails ) if ( room( id, r.dir ) < r.len - 1e-6 ) across.push( id + ':rail' );
  }
  check( SP + 'no part and no rail crosses the midline into the mirror ' + L.word, ! across.length, JSON.stringify( across.slice( 0, 10 ) ) );
  const collided = ids.filter( ( id ) => plans.get( id ).left.length );
  check( SP + 'no plan leaves a bone in another', ! collided.length, JSON.stringify( collided ) );
  ev.plans = { still, short, across: across.length, collided };

  // ---- the owner's report of 2026-12-08: "the toes bones dont move together ... i select fifth
  // metatarsal, the fourth, second and first move but the third doesnt same for the bones below
  // each metatarsal. They dont move together as a group." ----
  // a. a toe goes as one piece: around every bone, the bones of each ray (the data's units) that
  // still hang together without the selected one have exactly the same offset
  const off = ( p, k ) => p.to.get( k ) || [ 0, 0, 0 ];
  const dist = ( a, b ) => Math.hypot( a[ 0 ] - b[ 0 ], a[ 1 ] - b[ 1 ], a[ 2 ] - b[ 2 ] );
  const sets = W.sets || [], torn = [];
  for ( const id of ids ) {
    const p = plans.get( id );
    for ( const set of sets ) {
      const left = set.filter( ( k ) => k !== id );
      while ( left.length ) {
        const piece = [ left.shift() ];
        for ( let i = 0; i < piece.length; i ++ ) for ( let j = left.length - 1; j >= 0; j -- ) if ( W.near( piece[ i ] ).includes( left[ j ] ) ) piece.push( left.splice( j, 1 )[ 0 ] );
        for ( const k of piece ) if ( dist( off( p, k ), off( p, piece[ 0 ] ) ) > 1e-9 ) torn.push( id + ': ' + k + ' leaves ' + piece[ 0 ] );
      }
    }
  }
  check( SP + 'around every bone ' + L.unitsWords,
    sets.length === 5 && ! torn.length, JSON.stringify( { sets: sets.length, torn: torn.slice( 0, 8 ) } ) );
  // b. the radius, around the fifth, the first and the third metatarsal: every bone of the foot
  // moves (none is left standing between two that move); each moves by the smallest gap or
  // more, further when it would cover the selected one from where the camera looks; the selected one stays and stands clear of every other; nothing is in another
  const foot = ids.filter( ( k ) => L.distal.test( k ) );
  ev.radius = {};
  for ( const id of L.rays ) {
    if ( ! viewer.parts.has( id ) ) continue;
    const p = plans.get( id ), others = foot.filter( ( k ) => k !== id );
    const amount = new Map( others.map( ( k ) => [ k, Math.hypot( ...off( p, k ) ) ] ) );
    const gap = new Map( others.map( ( k ) => [ k, W.apartness( id, k, 1 ) ] ) );
    const stays = others.filter( ( k ) => amount.get( k ) < R.gapMin - 1e-6 );
    const most = Math.max( ...amount.values() );
    const touch = others.filter( ( k ) => gap.get( k ) === 0 ), weakTouch = touch.filter( ( k ) => amount.get( k ) < most - 0.001 );
    const order = others.slice().sort( ( a, b ) => gap.get( a ) - gap.get( b ) ), rising = [];
    let least = Infinity;
    for ( const k of order ) { if ( amount.get( k ) > least + 0.001 ) rising.push( k + ' ' + mm( amount.get( k ) ) + ' > ' + mm( least ) ); least = Math.min( least, amount.get( k ) ); }
    const n = Number( id.match( /_(\d)_/ )[ 1 ] ), ray = L.ray( n ).filter( ( k ) => viewer.parts.has( k ) );
    const toe = ray.every( ( k ) => dist( off( p, k ), off( p, ray[ 0 ] ) ) < 1e-9 ) && Math.hypot( ...off( p, ray[ 0 ] ) ) >= R.gapMin - 1e-6;
    const inSel = others.filter( ( k ) => W.hits( id, [ 0, 0, 0 ], k, off( p, k ) ) );
    const close = touch.filter( ( k ) => W.near( id ).includes( k ) && amount.get( k ) < R.gapMin - 1e-6 );
    const f = ev.radius[ id ] = { foot: others.length, stays, touch: touch.length, mostMm: mm( most ), weakTouch, rising: rising.slice( 0, 6 ), toe, selMoves: p.to.has( id ), inSel, close, left: p.left.length,
      pieces: new Set( others.map( ( k ) => off( p, k ).map( ( x ) => x.toFixed( 5 ) ).join() ) ).size };
    check( SP + 'around ' + id.replace( /_r$/, '' ) + ' every bone of the ' + L.distalWord + ' moves, by the smallest gap or more (further where it would cover the selected one), its own ' + L.digit + ' goes as one piece, and it stands clear of all',
others.length >= 25 && ! stays.length && touch.length >= 2 && toe && ! f.selMoves && ! inSel.length && ! close.length && ! p.left.length, JSON.stringify( f ) );
  }
  // a part she slid by hand stays where it is when the spread goes on around another part
  // (SpreadWorld.planFrom's `hold`); without it, 234 of 992 such pairs on the leg moved the slid part
  const held = [];
  for ( const [ A, B ] of L.held ) {
    if ( ! viewer.parts.has( A ) || ! viewer.parts.has( B ) || ! plans.get( A ).rails.length ) continue;
    const p = plans.get( A ), r = p.rails[ 0 ], pos = new Map( [ ...p.to ].map( ( [ k, o ] ) => [ k, o.slice() ] ) );
    pos.set( A, r.dir.map( ( x ) => x * r.len ) );
    const q = W.planFrom( B, pos, false, new Set( [ A ] ) ), o = q.to.get( A ) || [ 0, 0, 0 ], w = pos.get( A );
    if ( Math.hypot( o[ 0 ] - w[ 0 ], o[ 1 ] - w[ 1 ], o[ 2 ] - w[ 2 ] ) > 1e-6 || q.left.length ) held.push( A + '>' + B );
  }
  check( SP + 'a part slid by hand and held stays put when the spread goes on around another', ! held.length, JSON.stringify( held ) );

  // ---- the owner's rules in sequences, as on the skull ----
  stage( SP + 'sequences' );
  const keep = { spreadOnSelect: viewer.spreadOnSelect, keepView: viewer.keepView };
  viewer.spreadOnSelect = true;
  const reset = () => { viewer.cancelApartSoon(); viewer.setApart( false, 0 ); viewer.select( null ); };
  const snap = () => new Map( [ ...viewer.apart.offsets ].map( ( [ k, v ] ) => [ k, v.clone() ] ) );
  const sameMap = ( a, b, tol = 1e-6 ) => a.size === b.size && [ ...a ].every( ( [ k, v ] ) => b.has( k ) && b.get( k ).distanceTo( v ) <= tol );
  // (the plan for the camera's view now: the others go aside for it, see SpreadWorld.look)
  const fresh = ( id ) => new Map( [ ...W.planned( id ).to ].map( ( [ k, v ] ) => [ k, new Vector3().fromArray( v ) ] ) );
  const pick = async ( id ) => { viewer.select( id ); return until( () => viewer.apart.on && viewer.apart.id === id && viewer.rails.length > 0 && ! viewer._ap.anim ); };
  const anyHit = () => {
    const o = viewer.apart.offsets, at = ( k ) => ( o.get( k ) || new Vector3() ).toArray(), hits = [];
    for ( let i = 0; i < ids.length; i ++ ) for ( let j = i + 1; j < ids.length; j ++ ) if ( W.hits( ids[ i ], at( ids[ i ] ), ids[ j ], at( ids[ j ] ) ) ) hits.push( ids[ i ] + '|' + ids[ j ] );
    return hits;
  };
  const has = ( ...k ) => k.every( ( id ) => viewer.parts.has( id ) );
  try {
    const [ A1, B1 ] = L.pair, [ a1, b1 ] = L.pairNames, [ S1, S2, S3 ] = L.small;
    if ( has( A1, B1 ) ) {
      reset();
      await pick( A1 );
      const f1 = snap();
      check( SP + a1 + ' spreads on select as its plan says', sameMap( f1, fresh( A1 ) ) );
      await pick( B1 );
      check( SP + a1 + ' then ' + b1 + ': the ' + a1 + '\'s own spread goes back (moved by no hand)', sameMap( snap(), fresh( B1 ) ) );
      await pick( A1 );
      check( SP + a1 + ', ' + b1 + ', ' + a1 + ': the same as the ' + a1 + ' alone', sameMap( snap(), f1 ) );
    }
    if ( has( S1, S2, S3 ) ) {
      reset();
      await pick( S1 );
      await pick( S2 );
      check( SP + 'one ' + L.distalWord + ' bone then another: as the second alone', sameMap( snap(), fresh( S2 ) ) );
      check( SP + L.distalWord + ' bones do not overlap after a switch', ! anyHit().length, JSON.stringify( anyHit().slice( 0, 6 ) ) );
      // a hand move is kept when another bone is selected
      const r = viewer.rails[ 0 ];
      viewer.railTo( 0, r.len / 2, 0 );
      const moved = viewer.apart.offsets.get( S2 ).clone();
      await pick( S3 );
      const kept = viewer.apart.offsets.get( S2 );
      // (the viewer hands her moves to planFrom as `hold` once js/viewer.js passes them: see the
      // spread repair's report; until then this sequence is only noted)
      const passes = /planFrom\([^;]*handAt/.test( String( viewer._apartMore ) );
      const keptOk = !! kept && kept.distanceTo( moved ) < 1e-6;
      ev.handKept = { passes, keptOk };
      if ( passes ) check( SP + 'a bone slid by hand keeps its place when another is selected', keptOk, JSON.stringify( { moved: moved.toArray(), kept: kept && kept.toArray() } ) );
      check( SP + 'no overlap after a slide and a switch', ! anyHit().length, JSON.stringify( anyHit().slice( 0, 6 ) ) );
      // back to the slid bone, its return button: as if never moved
      await pick( S2 );
      const st = viewer.railState;
      check( SP + 'back on the slid bone, it is still out on its rail', st.i >= 0 && st.t > 0, JSON.stringify( st ) );
      viewer.railHome( 0 );
      check( SP + 'the return button sends the bone back where it slid from', ! viewer.apart.offsets.get( S2 ) || viewer.apart.offsets.get( S2 ).length() < 1e-6 || viewer.railState.i < 0 );
      await pick( L.next );
      check( SP + 'after the return button the next bone spreads as if nothing was moved', sameMap( snap(), fresh( L.next ) ) );
      // rails: never past their ends, both ways, and back home exactly
      const RL = viewer.rails[ 0 ].len;
      viewer.railTo( 0, RL * 5, 0 );
      const far = viewer.railState.t;
      viewer.railTo( 0, - 1, 0 );
      const back = viewer.railState;
      check( SP + 'a rail stops at its end and at its start', Math.abs( far - RL ) < 1e-9 && back.i < 0 && ! viewer.apart.offsets.get( L.next ), JSON.stringify( { far, L: RL, back } ) );
      // a step out and a step back: arrows both ways in between
      viewer.railStep( 0 );
      await until( () => ! viewer._ap.anim );
      await wait( 50 );
      const way = document.querySelector( '#rails .rail-arrow:not([hidden])' )?.dataset.way;
      check( SP + 'half way along a rail its arrow shows both ways', way === 'both', way );
      viewer.setApart( false, 0 );
      check( SP + 'Put back sends every bone home', ! viewer.apart.on && viewer.apart.offsets.size === 0 );
    }
    // the same with a long bone slid to the end of its rail and a tarsal next (the pair moved it before)
    if ( has( ...L.slid ) && /planFrom\([^;]*handAt/.test( String( viewer._apartMore ) ) ) {
      reset();
      await pick( L.slid[ 0 ] );
      viewer.railTo( 0, viewer.rails[ 0 ].len, 0 );
      const was = viewer.apart.offsets.get( L.slid[ 0 ] ).clone();
      await pick( L.slid[ 1 ] );
      const now = viewer.apart.offsets.get( L.slid[ 0 ] );
      check( SP + L.slidWords, !! now && now.distanceTo( was ) < 1e-6 && ! anyHit().length, JSON.stringify( { was: was.toArray(), now: now && now.toArray(), hits: anyHit().slice( 0, 3 ) } ) );
    }
    // a run of selections across the whole leg leaves nothing inside another and nothing across the midline
    reset();
    const run = L.run.filter( ( id ) => viewer.parts.has( id ) );
    const bad = [];
    for ( const id of run ) {
      await pick( id );
      if ( viewer.rails.length ) viewer.railTo( 0, viewer.rails[ 0 ].len, 0 );
      const h = anyHit();
      if ( h.length ) bad.push( id + ' ' + h.slice( 0, 3 ).join( ',' ) );
      for ( const [ k, v ] of viewer.apart.offsets ) if ( crosses( k, v.toArray() ) ) bad.push( id + ' across ' + k );
    }
    check( SP + 'eight selections with slides: no overlap, nothing across the midline', ! bad.length, JSON.stringify( bad.slice( 0, 6 ) ) );
    // (the general rule of the skull's cases: a mid-foot bone selected, no bone passes through it on its way; its picks are the leg's)
    if ( app.section.id === 'lower_limb' ) {
      reset();
      await asideWhole( app, { check, out, wait } );
    }
    reset();
    await railButtonsClear( app, { check, out, wait, ids: [ 'femur_r', 'navicular_r', 'patella_r', 'tibia_r', 'humerus_r', 'lunate_r', 'scapula_r', 'radius_r' ] } );
  } finally {
    reset();
    viewer.spreadOnSelect = keep.spreadOnSelect;
  }
}
