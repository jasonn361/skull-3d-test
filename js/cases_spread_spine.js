// Spread apart on the spine (vertebral_column, lead integration 2026-12-15): the same general spread
// as the skull, the leg and the arm (js/spread.js aside: the selected part stays, every other part goes
// back on its own line until it no longer covers it from the camera; parts that belong together go
// as one piece), checked on the column's own bones. The spine stands on the midline (its data's
// midline x = 0): there is no mirror side to keep clear of, so the leg's "across the midline" cases
// are replaced by: nothing passes through the selected part and nothing is left inside another.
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
const SP = 'spine spread: ';

export async function runCases( app, { check, stage, out } ) {
  const { viewer } = app;
  stage( SP + 'lengths, neighbours, the midline' );
  await app.spreadReady;
  await until( () => viewer.treesReady, 20000 );
  const W = viewer._world();
  for ( const id of W.missing() ) W.solid( id );
  const ids = [ ...viewer.parts.keys() ];
  const R = W.R || RULES, ev = out.spineSpread = {};
  const plans = new Map( ids.map( ( id ) => [ id, W.planned( id ) ] ) );
  const off = ( p, k ) => p.to.get( k ) || [ 0, 0, 0 ];
  const dist = ( a, b ) => Math.hypot( a[ 0 ] - b[ 0 ], a[ 1 ] - b[ 1 ], a[ 2 ] - b[ 2 ] );

  check( SP + 'the column has its 26 bones and its data names the midline (x = 0)', ids.length === 26 && !! W.mid && W.mid.axis === 0 && Math.abs( W.mid.at ) < 1e-9, JSON.stringify( { parts: ids.length, mid: W.mid } ) );
  // every selection moves something, by at least the smallest gap
  // (the coccyx touches no other bone and stands free of the sacrum already: nothing has to make room for it)
  const still = ids.filter( ( id ) => { const p = plans.get( id ); return W.near( id ).length && ! [ ...p.to.values() ].some( ( v ) => Math.hypot( ...v ) >= R.gapMin - 1e-6 ); } );
  check( SP + 'selecting any bone that touches others moves them by a visible gap', ! still.length, JSON.stringify( still ) );
  check( SP + 'the region gives its own lengths', R.railMax >= 0.06 && R.gapMin >= 0.006, JSON.stringify( { railMax: R.railMax, gapMin: R.gapMin } ) );
  const short = ids.filter( ( id ) => {
    const p = plans.get( id ), L = Math.min( R.railMax, Math.max( R.railMin, R.railK * W.parts.get( id ).R ) );
    return ! p.rails.some( ( r ) => r.len >= 0.6 * L - 1e-9 );
  } ).map( ( id ) => id + ' ' + plans.get( id ).rails.map( ( r ) => mm( r.len ) ).join( '/' ) );
  check( SP + 'every bone has a rail at least 60 % of its full length', ! short.length, JSON.stringify( short ) );
  const collided = ids.filter( ( id ) => plans.get( id ).left.length );
  check( SP + 'no plan leaves a bone in another', ! collided.length, JSON.stringify( collided ) );
  // the bones that touch the selected one (the vertebra above and below) all move, the selected one stays
  // and stands clear of every other (everything opens up in proportion: between the small vertebrae of the neck the gap
  // is two thirds of the distance of their middles)
  const lonely = [], selMoves = [], inSel = [];
  for ( const id of ids ) {
    const p = plans.get( id );
    if ( p.to.has( id ) && Math.hypot( ...p.to.get( id ) ) > 1e-9 ) selMoves.push( id );
    for ( const k of W.near( id ) ) if ( Math.hypot( ...off( p, k ) ) < Math.min( R.gapMin, 2 / 3 * dist( W.parts.get( id ).c, W.parts.get( k ).c ) ) - 1e-6 ) lonely.push( id + ':' + k );
    for ( const k of ids ) if ( k !== id && W.hits( id, [ 0, 0, 0 ], k, off( p, k ) ) ) inSel.push( id + ':' + k );
  }
  check( SP + 'around every bone the bones that touch it move (by the smallest gap or more), it stays, and nothing is left in it', ! lonely.length && ! selMoves.length && ! inSel.length,
    JSON.stringify( { lonely: lonely.slice( 0, 8 ), selMoves, inSel: inSel.slice( 0, 8 ) } ) );
  // parts that belong together go as one piece: the spine has no such parts (no teeth in a jaw, no toe or finger
  // rays): every vertebra, the sacrum and the coccyx is a bone of its own, so the data has no groups and no units
  check( SP + 'every bone goes on its own line (the data has no groups and no units)', ! ( W.sets || [] ).length && ! ( W.groups || [] ).length,
    JSON.stringify( { sets: W.sets, groups: W.groups } ) );
  // a part she slid by hand and held stays put when the spread goes on around another
  const held = [];
  for ( const [ A, B ] of [ [ 'vertebra_l3', 'vertebra_l4' ], [ 'axis', 'atlas' ], [ 'vertebra_t8', 'vertebra_t9' ], [ 'sacrum', 'vertebra_l5' ] ] ) {
    if ( ! viewer.parts.has( A ) || ! viewer.parts.has( B ) || ! plans.get( A ).rails.length ) continue;
    const p = plans.get( A ), r = p.rails[ 0 ], pos = new Map( [ ...p.to ].map( ( [ k, o ] ) => [ k, o.slice() ] ) );
    pos.set( A, r.dir.map( ( x ) => x * r.len ) );
    const q = W.planFrom( B, pos, false, new Set( [ A ] ) ), o = q.to.get( A ) || [ 0, 0, 0 ], w = pos.get( A );
    if ( Math.hypot( o[ 0 ] - w[ 0 ], o[ 1 ] - w[ 1 ], o[ 2 ] - w[ 2 ] ) > 1e-6 || q.left.length ) held.push( A + '>' + B );
  }
  check( SP + 'a bone slid by hand and held stays put when the spread goes on around another', ! held.length, JSON.stringify( held ) );
  ev.plans = { still, short, collided, lonely: lonely.length, held };

  stage( SP + 'sequences' );
  const keep = { spreadOnSelect: viewer.spreadOnSelect };
  viewer.spreadOnSelect = true;
  const reset = () => { viewer.cancelApartSoon(); viewer.setApart( false, 0 ); viewer.select( null ); };
  const snap = () => new Map( [ ...viewer.apart.offsets ].map( ( [ k, v ] ) => [ k, v.clone() ] ) );
  const sameMap = ( a, b, tol = 1e-6 ) => a.size === b.size && [ ...a ].every( ( [ k, v ] ) => b.has( k ) && b.get( k ).distanceTo( v ) <= tol );
  const fresh = ( id ) => new Map( [ ...W.planned( id ).to ].map( ( [ k, v ] ) => [ k, new Vector3().fromArray( v ) ] ) );
  const pick = async ( id ) => { viewer.select( id ); return until( () => viewer.apart.on && viewer.apart.id === id && viewer.rails.length > 0 && ! viewer._ap.anim ); };
  const anyHit = () => {
    const o = viewer.apart.offsets, at = ( k ) => ( o.get( k ) || new Vector3() ).toArray(), hits = [];
    for ( let i = 0; i < ids.length; i ++ ) for ( let j = i + 1; j < ids.length; j ++ ) if ( W.hits( ids[ i ], at( ids[ i ] ), ids[ j ], at( ids[ j ] ) ) ) hits.push( ids[ i ] + '|' + ids[ j ] );
    return hits;
  };
  try {
    reset();
    await pick( 'vertebra_l3' );
    const f1 = snap();
    check( SP + 'L3 spreads on select as its plan says', sameMap( f1, fresh( 'vertebra_l3' ) ) );
    await pick( 'vertebra_l4' );
    check( SP + 'L3 then L4: as L4 alone (the L3 spread goes back)', sameMap( snap(), fresh( 'vertebra_l4' ) ) );
    check( SP + 'no bone overlaps another after a switch', ! anyHit().length, JSON.stringify( anyHit().slice( 0, 6 ) ) );
    await pick( 'vertebra_l3' );
    check( SP + 'L3, L4, L3: the same as L3 alone', sameMap( snap(), f1 ) );
    // a slide, a switch, back, the return button
    const r = viewer.rails[ 0 ];
    viewer.railTo( 0, r.len / 2, 0 );
    await pick( 'vertebra_t8' );
    check( SP + 'no overlap after a slide and a switch', ! anyHit().length, JSON.stringify( anyHit().slice( 0, 6 ) ) );
    await pick( 'vertebra_l3' );
    const st = viewer.railState;
    check( SP + 'back on the slid bone, it is still out on its rail', st.i >= 0 && st.t > 0, JSON.stringify( st ) );
    viewer.railHome( 0 );
    await pick( 'axis' );
    check( SP + 'after the return button the next bone spreads as if nothing was moved', sameMap( snap(), fresh( 'axis' ) ) );
    const RL = viewer.rails[ 0 ].len;
    viewer.railTo( 0, RL * 5, 0 );
    const far = viewer.railState.t;
    viewer.railTo( 0, - 1, 0 );
    const back = viewer.railState;
    check( SP + 'a rail stops at its end and at its start', Math.abs( far - RL ) < 1e-9 && back.i < 0 && ! viewer.apart.offsets.get( 'axis' ), JSON.stringify( { far, L: RL, back } ) );
    viewer.setApart( false, 0 );
    check( SP + 'Put back sends every bone home', ! viewer.apart.on && viewer.apart.offsets.size === 0 );
    // a run of selections along the whole column, each slid to the end of its rail: nothing in another
    reset();
    const bad = [];
    for ( const id of [ 'atlas', 'vertebra_c5', 'vertebra_t1', 'vertebra_t8', 'vertebra_t12', 'vertebra_l3', 'sacrum', 'coccyx' ] ) {
      if ( ! viewer.parts.has( id ) ) continue;
      await pick( id );
      if ( viewer.rails.length ) viewer.railTo( 0, viewer.rails[ 0 ].len, 0 );
      const h = anyHit();
      if ( h.length ) bad.push( id + ' ' + h.slice( 0, 3 ).join( ',' ) );
    }
    check( SP + 'eight selections from the atlas to the coccyx with slides: no overlap', ! bad.length, JSON.stringify( bad.slice( 0, 6 ) ) );
    // the general rule of the skull's cases: on the straight way from home no part passes through the selected one
    reset();
    await asideWhole( app, { check, out, wait } );
    reset();
    await railButtonsClear( app, { check, out, wait, ids: [ 'vertebra_t8', 'vertebra_l3', 'atlas', 'sacrum' ] } );
  } finally {
    reset();
    viewer.spreadOnSelect = keep.spreadOnSelect;
  }
}
