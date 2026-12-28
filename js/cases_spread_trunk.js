// Spread apart in the trunk view (brief 64, 2026-12-16: the spine and the ribcage together, a region made of
// other regions): the same general spread (js/spread.js aside: the selected part stays, every other part goes
// back on its own line until it no longer covers it from the camera), over all 73 parts of both members
// (26 of the column, 47 of the cage) as one set: the ribs meet the thoracic vertebrae (heads and tubercles),
// so a rib and its vertebrae must never be left inside each other. Its data is the two members' spread files
// joined (the same rules and view, both midlines x = 0, every part its own unit).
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
const SP = 'trunk spread: ';

export async function runCases( app, { check, stage, out } ) {
  const { viewer } = app;
  stage( SP + 'lengths, neighbours, the midline' );
  const members = app.manifest.members || [];
  await app.spreadReady;
  await until( () => viewer.treesReady, 20000 );
  const W = viewer._world();
  for ( const id of W.missing() ) W.solid( id );
  const ids = [ ...viewer.parts.keys() ];
  const R = W.R || RULES, ev = out.trunkSpread = {};
  const plans = new Map( ids.map( ( id ) => [ id, W.planned( id ) ] ) );
  const off = ( p, k ) => p.to.get( k ) || [ 0, 0, 0 ];
  const dist = ( a, b ) => Math.hypot( a[ 0 ] - b[ 0 ], a[ 1 ] - b[ 1 ], a[ 2 ] - b[ 2 ] );

  check( SP + 'the view has the 73 parts of its two members (column 26, cage 47) and its data names the midline (x = 0)',
    ids.length === 73 && members.length === 2 && members[ 0 ].parts.length === 26 && members[ 1 ].parts.length === 47 && !! W.mid && W.mid.axis === 0 && Math.abs( W.mid.at ) < 1e-9,
    JSON.stringify( { parts: ids.length, members: members.map( ( m ) => m.id + ':' + m.parts.length ), mid: W.mid } ) );
  const kept = viewer._spreadData?.solids?.parts || {}, noShape = ids.filter( ( id ) => ! kept[ id ] );
  check( SP + 'every part of both members has its stored shape (the two spread files joined)', ! noShape.length && viewer._spreadData.views.length === 1, JSON.stringify( { noShape, views: viewer._spreadData?.views } ) );
  // every selection moves something, by at least the smallest gap
  // (the coccyx touches no other bone and stands free of the sacrum already: nothing has to make room for it)
  const still = ids.filter( ( id ) => { const p = plans.get( id ); return W.near( id ).length && ! [ ...p.to.values() ].some( ( v ) => Math.hypot( ...v ) >= R.gapMin - 1e-6 ); } );
  check( SP + 'selecting any part that touches others moves them by a visible gap', ! still.length, JSON.stringify( still ) );
  check( SP + 'the region gives its own lengths', R.railMax >= 0.06 && R.gapMin >= 0.006, JSON.stringify( { railMax: R.railMax, gapMin: R.gapMin } ) );
  const short = ids.filter( ( id ) => {
    const p = plans.get( id ), L = Math.min( R.railMax, Math.max( R.railMin, R.railK * W.parts.get( id ).R ) );
    // (where a neighbour stays, or gives way by a few millimetres, there is less room: a vertebra between the ribs)
    const room = W.near( id ).some( ( k ) => Math.hypot( ...off( p, k ) ) < R.gapMin ) ? 0.3 : 0.6;
    return ! p.rails.some( ( r ) => r.len >= room * L - 1e-9 );
  } ).map( ( id ) => id + ' ' + plans.get( id ).rails.map( ( r ) => mm( r.len ) ).join( '/' ) );
  check( SP + 'every part has a rail at least 60 % of its full length', ! short.length, JSON.stringify( short ) );
  const collided = ids.filter( ( id ) => plans.get( id ).left.length );
  check( SP + 'no plan leaves a part in another', ! collided.length, JSON.stringify( collided ) );
  // the parts of its own region that touch the selected one (a rib's cartilage, the vertebrae beside a vertebra, the
  // sternum at a cartilage's end) all move, the selected one stays and stands clear of every other. (2026-12-22, the
  // person: "Some regions get affected even though its not blocking the part at all in another region": the ribs stay
  // on their vertebrae, or the column behind its ribs, where they hide nothing of the selected part; so does a neighbour
  // that would take the whole cage with it, the sternum at a cartilage)
  const lonely = [], selMoves = [], inSel = [];
  for ( const id of ids ) {
    const p = plans.get( id );
    if ( p.to.has( id ) && Math.hypot( ...p.to.get( id ) ) > 1e-9 ) selMoves.push( id );
    for ( const k of W.near( id ) ) if ( W.homeOf( k ) === W.homeOf( id ) && Math.hypot( ...off( p, k ) ) < R.gapMin - 1e-6 && W.covered( id, W.eye || W.eyes[ 0 ], p.to, ( q ) => q !== k ) > 0.02 ) lonely.push( id + ':' + k );
    for ( const k of ids ) if ( k !== id && W.hits( id, [ 0, 0, 0 ], k, off( p, k ) ) ) inSel.push( id + ':' + k );
  }
  check( SP + 'around every part the parts of its region that touch it move (by the smallest gap or more) or hide nothing of it, it stays, and nothing is left in it', ! lonely.length && ! selMoves.length && ! inSel.length,
    JSON.stringify( { lonely: lonely.slice( 0, 8 ), selMoves, inSel: inSel.slice( 0, 8 ) } ) );
  // parts that belong together go as one piece: neither member has such parts (no teeth in a jaw, no toe or
  // finger rays): every vertebra, rib, cartilage and part of the sternum is selectable on its own, so no groups and no units
  check( SP + 'every part goes on its own line (the data has no groups and no units)', ! ( W.sets || [] ).length && ! ( W.groups || [] ).length,
    JSON.stringify( { sets: W.sets, groups: W.groups } ) );
  // a part she slid by hand and held stays put when the spread goes on around another
  const held = [];
  for ( const [ A, B ] of [ [ 'rib_6_r', 'vertebra_t6' ], [ 'vertebra_t8', 'rib_8_l' ], [ 'cartilage.costal_6_r', 'rib_6_r' ], [ 'sternum_body', 'vertebra_t5' ] ] ) {
    if ( ! viewer.parts.has( A ) || ! viewer.parts.has( B ) || ! plans.get( A ).rails.length ) continue;
    const p = plans.get( A ), r = p.rails[ 0 ], pos = new Map( [ ...p.to ].map( ( [ k, o ] ) => [ k, o.slice() ] ) );
    pos.set( A, r.dir.map( ( x ) => x * r.len ) );
    const q = W.planFrom( B, pos, false, new Set( [ A ] ) ), o = q.to.get( A ) || [ 0, 0, 0 ], w = pos.get( A );
    if ( Math.hypot( o[ 0 ] - w[ 0 ], o[ 1 ] - w[ 1 ], o[ 2 ] - w[ 2 ] ) > 1e-6 || q.left.length ) held.push( A + '>' + B );
  }
  check( SP + 'a part slid by hand and held stays put when the spread goes on around another', ! held.length, JSON.stringify( held ) );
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
    await pick( 'rib_6_r' );
    const f1 = snap();
    check( SP + 'rib 6 (right) spreads on select as its plan says', sameMap( f1, fresh( 'rib_6_r' ) ) );
    await pick( 'vertebra_t6' );
    check( SP + 'rib 6 then T6 (the vertebra it meets): as T6 alone (the rib 6 spread goes back)', sameMap( snap(), fresh( 'vertebra_t6' ) ) );
    check( SP + 'no part overlaps another after a switch', ! anyHit().length, JSON.stringify( anyHit().slice( 0, 6 ) ) );
    await pick( 'rib_6_r' );
    check( SP + 'rib 6, T6, rib 6: the same as rib 6 alone', sameMap( snap(), f1 ) );
    // a slide, a switch, back, the return button
    const r = viewer.rails[ 0 ];
    viewer.railTo( 0, r.len / 2, 0 );
    await pick( 'vertebra_t7' );
    check( SP + 'no overlap after a slide and a switch', ! anyHit().length, JSON.stringify( anyHit().slice( 0, 6 ) ) );
    await pick( 'rib_6_r' );
    const st = viewer.railState;
    check( SP + 'back on the slid rib, it is still out on its rail', st.i >= 0 && st.t > 0, JSON.stringify( st ) );
    viewer.railHome( 0 );
    await pick( 'rib_1_l' );
    check( SP + 'after the return button the next part spreads as if nothing was moved', sameMap( snap(), fresh( 'rib_1_l' ) ) );
    const RL = viewer.rails[ 0 ].len;
    viewer.railTo( 0, RL * 5, 0 );
    const far = viewer.railState.t;
    viewer.railTo( 0, - 1, 0 );
    const back = viewer.railState;
    check( SP + 'a rail stops at its end and at its start', Math.abs( far - RL ) < 1e-9 && back.i < 0 && ! viewer.apart.offsets.get( 'rib_1_l' ), JSON.stringify( { far, L: RL, back } ) );
    viewer.setApart( false, 0 );
    check( SP + 'Put back sends every part home', ! viewer.apart.on && viewer.apart.offsets.size === 0 );
    // a run of selections over the whole cage, each slid to the end of its rail: nothing in another
    reset();
    const bad = [];
    for ( const id of [ 'atlas', 'rib_1_r', 'vertebra_t4', 'cartilage.costal_5_r', 'sternum_body', 'vertebra_t10', 'rib_12_l', 'sacrum' ] ) {
      if ( ! viewer.parts.has( id ) ) continue;
      await pick( id );
      if ( viewer.rails.length ) viewer.railTo( 0, viewer.rails[ 0 ].len, 0 );
      const h = anyHit();
      if ( h.length ) bad.push( id + ' ' + h.slice( 0, 3 ).join( ',' ) );
    }
    check( SP + 'eight selections from the atlas to the sacrum, ribs and vertebrae mixed, with slides: no overlap', ! bad.length, JSON.stringify( bad.slice( 0, 6 ) ) );
    // the general rule of the skull's cases: on the straight way from home no part passes through the selected one
    reset();
    await asideWhole( app, { check, out, wait } );
    reset();
    await railButtonsClear( app, { check, out, wait, ids: [ 'rib_6_r', 'vertebra_t8', 'sternum_body', 'vertebra_l3' ] } );
  } finally {
    reset();
    viewer.spreadOnSelect = keep.spreadOnSelect;
  }
}
