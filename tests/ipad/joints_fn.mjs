// The page side of the check that every shown muscle, tendon sheet and cartilage goes with its bones at each joint's button
// (tests/joint_buttons.mjs and the iPad check "jointbuttons"). A muscle's own Play has its checks (tests/motion_attach.mjs); the
// buttons on a joint's card play the movements by another way, and there the biceps' sheet and the palmaris longus stayed behind, up
// to 48 cm off the arm (11.4.0), and the nose and the ears as the head moved (11.3.0 to 11.4.1).
// Every movement that a joint's card offers is held as its button plays it, and of everything shown it looks at
//   ends: the places that a bone holds (a muscle's painted origin and insertion where they lie on a bone, a sheet's ends as its data
//         names them, a cartilage where it lies on a bone): how far the points there are from where that bone took them
//   away: about 150 points all over each muscle: how far each is from all the places where the bones near it, or those at the
//         muscle's own ends, would have taken it, and from the ways between two of those places
// opt: { limits: LIMITS, at: how far to play (1: to the end), part: [ k, n ]: every n-th button, starting with the k-th, only: [ motion ids ] }
// returns: { level, buttons, of, parts, held (how many of them have a place that a bone holds), looked, ends, away: lists of
//          [ movement, part, mm, the bone, the point's place at rest in mm ], most (the largest of both for each part, in mm, with its movement) }
export const LIMITS = {
  // mm. A third of the points of an end at the least must keep to their bone, and none may be torn far off: beside the end itself the
  // rest may come off the bone (the subclavius lies along the first rib for 3 cm, and a lifted collar bone takes it off there)
  ends: 5, torn: 25,
  // a band that spans from a muscle to a bone is held taut, and what is too long for it slides over the bone's edge (js/muscle_motion.js
  // _heldBy): the inner end of the biceps' sheet, which runs out in the fascia of the forearm and not on the ulna itself
  taut: 12,
  // a point whose bones all went away while it hardly moved: left behind
  stays: 20,
  // any other: a muscle that winds round a joint lies up to 22 mm beside the ways between its bones' places (the teres major under a
  // lifted shoulder blade, the biceps' tail at a bent hip); over a long way more, a twelfth of it (the neck when the whole spine turns)
  away: 30, way: 0.08,
};
// What stays behind today and is being repaired: part: what is wrong. Counted and named, but the check passes with it. Whoever repairs
// one takes it out here. (KNOWN=0 node tests/joint_buttons.mjs counts them as faults). Empty since 2026-12-23: the tensor fasciae latae,
// the transversus abdominis and the internal oblique, and the buccinator's end on the jaw go with their bones
export const KNOWN = {};
export const jointButtons = async ( opt = {} ) => {
  const { at = 1, part = [ 1, 1 ], only = null, limits } = opt;
  const app = window.skullApp, v = app.viewer, wait = ( ms ) => new Promise( ( ok ) => setTimeout( ok, ms ) );
  const json = ( u ) => fetch( u ).then( ( r ) => r.json() );
  for ( let i = 0; i < 400 && ! ( app.joints && app.landmarks?.byCard ); i ++ ) await wait( 50 );
  app.joints.load();
  for ( let i = 0; i < 200 && ! app.joints.data?.muscles; i ++ ) await wait( 50 );
  const d = app.joints.data;
  if ( ! d?.muscles || ! app.landmarks?.byCard ) return { none: true };
  if ( v.apart?.on ) { v.setApart( false, 0 ); await wait( 100 ); }
  app.joints.stop();
  const layer = ( q ) => q.def.layer || 'bone', hard = ( q ) => [ 'bone', 'cartilage' ].includes( layer( q ) ) && ! /^(teeth|tooth)/.test( q.def.class || '' );
  const all = [ ...v.parts ], bones = all.filter( ( [ , q ] ) => q.mesh && hard( q ) ), soft = all.filter( ( [ , q ] ) => q.mesh?.visible && [ 'muscle', 'cartilage' ].includes( layer( q ) ) );
  const points = ( q ) => q.mesh.geometry.getAttribute( 'position' ).array;
  // (a rib and its cartilage hold an end together)
  const name = ( b ) => bones[ b ][ 0 ], one = ( b ) => name( b ).replace( 'cartilage.costal_', 'rib_' ), isBone = bones.map( ( [ , q ] ) => layer( q ) === 'bone' );
  // the bones' points at rest, in cells of 1 cm (a rib's cartilage bends between the rib and the sternum, so its points are kept)
  const rest = bones.map( ( [ , q ] ) => points( q ).slice() );
  const H = 0.01, cells = new Map(), key = ( x, y, z ) => ( Math.floor( x / H ) + 512 ) * 1048576 + ( Math.floor( y / H ) + 512 ) * 1024 + Math.floor( z / H ) + 512;
  rest.forEach( ( a, b ) => { for ( let i = 0; i < a.length; i += 3 ) { const k = key( a[ i ], a[ i + 1 ], a[ i + 2 ] ); let l = cells.get( k ); if ( ! l ) cells.set( k, l = [] ); l.push( b, a[ i ], a[ i + 1 ], a[ i + 2 ], i ); } } );
  // the bones within R of a place: Map bone -> [ distance, its nearest point ]
  const round = ( p, R ) => {
    const out = new Map(), n = Math.ceil( R / H );
    for ( let a = - n; a <= n; a ++ ) for ( let b = - n; b <= n; b ++ ) for ( let c = - n; c <= n; c ++ ) {
      const l = cells.get( key( p.x + a * H, p.y + b * H, p.z + c * H ) );
      if ( l ) for ( let j = 0; j < l.length; j += 5 ) { const r = Math.hypot( l[ j + 1 ] - p.x, l[ j + 2 ] - p.y, l[ j + 3 ] - p.z ); if ( r < R && ! ( out.get( l[ j ] )?.[ 0 ] <= r ) ) out.set( l[ j ], [ r, l[ j + 4 ] ] ); }
    }
    return out;
  };
  // what the view's own files say of its muscles (read here, not from the app: whether the joints know it is what this is about),
  // and where their origins and insertions are painted
  const says = { sheets: {}, ends: {}, beside: {}, fastened: {} }, painted = {}, named = {};
  const { decodeRuns } = await import( new URL( 'js/regions.js', document.baseURI ).href );
  for ( const u of [].concat( app.section?.motionsUrl || [] ) ) {
    const f = await json( u ), m = await json( u.replace( /^content\//, 'models/' ).replace( 'motions.json', 'landmark_regions.json' ) );
    for ( const k in says ) Object.assign( says[ k ], f[ k ] );
    Object.assign( painted, m.marks );
    // (the bones that each end's own facts name: "muscle.subclavius.insertion" -> clavicle)
    for ( const x of ( await json( u.replace( 'motions.json', 'facts.json' ) ).catch( () => null ) )?.facts || [] )
      if ( x.relation === 'origin' || x.relation === 'insertion' ) for ( const of of [].concat( x.about ) ) for ( const q of x.bones || [] ) ( named[ `${ of }.${ x.relation }` ] ||= new Set() ).add( q.split( '.' )[ 0 ] );
  }
  // does this bone hold the muscle at this place? Not one that the muscle only lies beside (the ribs under a hanging arm), that a
  // tendon is kept clear of, or that the muscle's facts do not name (the head of the humerus under the biceps' long tendon); and
  // where the file names the ends' bones, only those, there
  const holds = ( id, b, p ) => {
    if ( says.beside[ id ]?.includes( name( b ) ) || says.sheets[ id ]?.clear === name( b ) ) return false;
    if ( isBone[ b ] && says.fastened[ id ] && ! says.fastened[ id ].includes( name( b ) ) ) return false;
    if ( ! says.ends[ id ] ) return true;
    const e = says.ends[ id ].find( ( x ) => x.on.includes( name( b ) ) );
    if ( ! e?.at ) return !! e;
    for ( let j = 0; j < e.at.length; j += 3 ) if ( Math.hypot( e.at[ j ] - p.x, e.at[ j + 1 ] - p.y, e.at[ j + 2 ] - p.z ) < 0.008 ) return true;
    return false;
  };
  // is this a bone of the muscle's other end? (between the collarbone and the first rib the subclavius lies on both; its insertion goes
  // with the collarbone alone)
  const others = ( id, end, b ) => {
    const base = id.replace( /_[rl]$/, '' ), bone = one( b ).replace( /_[rl]$/, '' ), mine = named[ `${ base }.${ end }` ];
    return !! mine && ! mine.has( bone ) && !! named[ `${ base }.${ end === 'origin' ? 'insertion' : 'origin' }` ]?.has( bone );
  };
  const parts = soft.map( ( [ id, q ] ) => {
    const a = points( q ).slice(), n = a.length / 3, spot = ( i ) => ( { i, x: a[ 3 * i ], y: a[ 3 * i + 1 ], z: a[ 3 * i + 2 ] } ), held = [], free = [], own = new Map();
    const muscle = layer( q ) === 'muscle', self = bones.findIndex( ( [ k ] ) => k === id ), sheet = says.sheets[ id ]?.ends;
    const hold = ( p, end ) => { const on = [ ...round( p, 0.0025 ) ].filter( ( [ b ] ) => holds( id, b, p ) && ! others( id, end, b ) ); if ( on.length ) held.push( { ...p, end: end + one( on[ 0 ][ 0 ] ), on: on.map( ( [ b, [ , k ] ] ) => [ b, k ] ) } ); return on.length; };
    if ( ! muscle ) {
      // a cartilage goes with the bones it lies on (the nose's and the ear's with the skull, a rib's with the rib and the sternum);
      // the larynx lies on none, it hangs in front of the spine
      if ( ! id.startsWith( 'larynx.' ) ) for ( const R of [ 0.0025, 0.006 ] ) if ( ! held.length ) for ( let i = 0, s = Math.max( 1, Math.floor( n / 600 ) ); i < n; i += s ) {
        const p = spot( i ), on = [ ...round( p, R ) ].filter( ( [ b ] ) => b !== self && isBone[ b ] );
        if ( on.length ) held.push( { ...p, end: on[ 0 ][ 0 ], on: on.map( ( [ b ] ) => [ b, null ] ) } );
      }
      return { id, q, held, free };
    }
    if ( sheet ) for ( const e of sheet ) {
      const b = bones.findIndex( ( [ k ] ) => k === e.on );
      if ( b >= 0 ) for ( const w of e.at ) { let m = 0.004, f = - 1; for ( let i = 0; i < n; i ++ ) { const r = Math.hypot( a[ 3 * i ] - w[ 0 ], a[ 3 * i + 1 ] - w[ 1 ], a[ 3 * i + 2 ] - w[ 2 ] ); if ( r < m ) { m = r; f = i; } } if ( f >= 0 ) held.push( { ...spot( f ), end: b, on: [ [ b, null ] ], taut: sheet.some( ( x ) => ! x.on ) } ); }
    }
    else for ( const w of [ 'origin', 'insertion' ] ) {
      const base = id.replace( /_[rl]$/, '' ), m = ( painted[ `${ base }.${ w }@${ id }` ] || painted[ `${ base }.${ w }` ] )?.[ v.level ], S = new Set();
      if ( m?.t ) for ( const t of decodeRuns( m.t ) ) for ( let c = 0; c < 3; c ++ ) S.add( q.mesh.geometry.index.getX( t * 3 + c ) );
      let on = 0; for ( const i of S ) on += hold( spot( i ), w );
      // (an end painted a little off its bone, as that of the tensor fasciae latae: the bone there still carries the muscle)
      if ( ! on ) for ( const i of S ) { const p = spot( i ); for ( const [ b, [ r, k ] ] of round( p, 0.012 ) ) if ( holds( id, b, p ) && ! ( own.get( b )?.r <= r ) ) own.set( b, { ...p, r, k } ); }
    }
    for ( const p of held ) for ( const [ b, k ] of p.on ) if ( ! own.has( b ) ) own.set( b, { ...p, k } );
    // (a point goes with the bones within 3 cm and those hardly farther from it than the nearest: the thick of the calf behind the knee
    // is 28 mm from the femur and 31 from the tibia. Or with those at the muscle's own ends that are not far from it for its length)
    const c = q.def.bbox, reach = Math.max( 0.06, 0.55 * Math.hypot( ...c.max.map( ( x, k ) => x - c.min[ k ] ) ) ), dist = ( p, o ) => Math.hypot( p.x - o.x, p.y - o.y, p.z - o.z );
    const ends = held.concat( [ ...own ].map( ( [ b, o ] ) => ( { ...o, on: [ [ b, o.k ] ] } ) ) );
    for ( let i = 0, s = Math.max( 1, Math.floor( n / 150 ) ); i < n; i += s ) {
      const p = spot( i ), around = [ ...round( p, 0.045 ) ].filter( ( [ b ] ) => ! says.beside[ id ]?.includes( name( b ) ) ), least = Math.min( ...around.map( ( [ , [ r ] ] ) => r ) );
      if ( ! ( least < 0.03 ) ) continue;
      const near = new Map( around.filter( ( [ , [ r ] ] ) => r < Math.max( 0.03, 1.5 * least ) ).map( ( [ b, [ , k ] ] ) => [ b, k ] ) );
      const chest = new Set();   // (the bones that the ribs' cartilages beside it hang between: their rib, the ribs above it down from the fifth, the sternum)
      for ( const [ b ] of near ) {
        const c = /^cartilage\.costal_(\d+)(_[rl])$/.exec( name( b ) );
        if ( c ) for ( const on of [ 'rib_' + c[ 1 ] + c[ 2 ], ...[ 5, 6, 7, 8, 9 ].filter( ( r ) => r < + c[ 1 ] ).map( ( r ) => 'rib_' + r + c[ 2 ] ), 'sternum_body' ] ) { const o = bones.findIndex( ( [ k ] ) => k === on ); if ( o >= 0 ) chest.add( o ); }
      }
      for ( const o of ends ) for ( const [ b, k ] of o.on ) if ( ! near.has( b ) && dist( p, o ) < reach ) near.set( b, k );
      free.push( { ...p, on: [ ...near ], chest: [ ...chest ].filter( ( b ) => ! near.has( b ) ).map( ( b ) => [ b, null ] ), rib: [ ...chest ][ 0 ] } );
    }
    return { id, q, held, free };
  } );
  // the buttons, as the cards offer them (js/joint_motion.js): a joint's card has one for each kind of movement, and that plays it at
  // all the card's joints of the bone that the card was opened on; opened on another part, at all its joints in this view
  const buttons = new Map(), shown = Object.values( d.joints ).filter( ( j ) => j.bones.some( ( b ) => v.parts.has( b ) ) );
  for ( const [ card, entries ] of app.landmarks.byCard ) {
    const joints = shown.filter( ( j ) => j.card === card || j.cards?.includes( card ) );
    if ( joints.length ) for ( const bone of new Set( entries.map( ( e ) => e.part ) ) ) {
      const here = joints.filter( ( j ) => j.bones.includes( bone ) ), kinds = {};
      for ( const j of here.length ? here : joints ) for ( const m of j.motions || [] ) { const k = d.motions[ m ]?.kind; if ( k && k !== 'posture' && k !== 'follow' ) ( kinds[ k ] ||= [] ).push( m ); }
      for ( const ids of Object.values( kinds ) ) if ( ! only || ids.some( ( m ) => only.includes( m ) ) ) buttons.set( ids.join(), ids );
    }
  }
  const by = ( M, p, o ) => { const e = M.elements, x = p.x + o[ 0 ], y = p.y + o[ 1 ], z = p.z + o[ 2 ]; return [ e[ 0 ] * x + e[ 4 ] * y + e[ 8 ] * z + e[ 12 ], e[ 1 ] * x + e[ 5 ] * y + e[ 9 ] * z + e[ 13 ], e[ 2 ] * x + e[ 6 ] * y + e[ 10 ] * z + e[ 14 ] ]; };
  const far = ( a, b ) => Math.hypot( a[ 0 ] - b[ 0 ], a[ 1 ] - b[ 1 ], a[ 2 ] - b[ 2 ] );
  // how far a place is from the way between two others: the straight line and, since a bone turns, the arc beside it (a quarter turn
  // bulges a fifth of the line's length in the middle)
  const line = ( p, a, b ) => { const u = [ b[ 0 ] - a[ 0 ], b[ 1 ] - a[ 1 ], b[ 2 ] - a[ 2 ] ], l = u[ 0 ] ** 2 + u[ 1 ] ** 2 + u[ 2 ] ** 2, t = l ? Math.min( 1, Math.max( 0, ( ( p[ 0 ] - a[ 0 ] ) * u[ 0 ] + ( p[ 1 ] - a[ 1 ] ) * u[ 1 ] + ( p[ 2 ] - a[ 2 ] ) * u[ 2 ] ) / l ) ) : 0; return Math.max( 0, far( p, [ a[ 0 ] + u[ 0 ] * t, a[ 1 ] + u[ 1 ] * t, a[ 2 ] + u[ 2 ] * t ] ) - Math.sqrt( l ) * t * ( 1 - t ) ); };
  const list = [ ...buttons.values() ], out = { ends: [], away: [] }, most = {}, zero = [ 0, 0, 0 ]; let n = 0, looked = 0;
  for ( let k = part[ 0 ] - 1; k < list.length; k += part[ 1 ] ) {
    const ids = list[ k ], title = ids[ 0 ] + ( ids.length > 1 ? ' and ' + ( ids.length - 1 ) + ' more' : '' );
    // (a movement of the shoulder girdle has shapes worked out for the broad muscles, which come in on their own)
    if ( ids.length === 1 && d.drape?.[ ids[ 0 ] ] ) { app.joints.hold( ids, at ); await json( d.drape[ ids[ 0 ] ] ); await wait( 200 ); }
    if ( ! app.joints.hold( ids, at ) ) continue;
    await wait( 0 ); n ++;
    // where bone b took the place p: with the bone's turn, and as far as its point k was bent
    const now = bones.map( ( [ , q ] ) => points( q ) ), took = ( b, k, p ) => by( bones[ b ][ 1 ].mesh.matrix, p, k === null ? zero : [ 0, 1, 2 ].map( ( c ) => now[ b ][ k + c ] - rest[ b ][ k + c ] ) );
    // (a cartilage's nearest point says how far it went there, not how it turned: with the whole spine bent the belly wall 3 cm beside it
    // was looked for 4 cm off. When the chest turns by more than 20 degrees, the ribs and the sternum say it too)
    const turned = ( b ) => { const e = bones[ b ][ 1 ].mesh.matrix.elements; return e[ 0 ] + e[ 5 ] + e[ 10 ] < 1 + 2 * Math.cos( Math.PI / 9 ); };
    for ( const { id, q, held, free } of parts ) {
      const is = points( q ), at_ = ( p ) => by( q.mesh.matrix, { x: is[ 3 * p.i ], y: is[ 3 * p.i + 1 ], z: is[ 3 * p.i + 2 ] }, zero ), w = { ends: [ 0, null ], away: [ 0, null, 0 ] };
      const groups = new Map();
      for ( const p of held ) { const g = at_( p ), m = Math.min( ...p.on.map( ( [ b, i ] ) => far( g, took( b, i, p ) ) ) ); looked ++; ( groups.get( p.end ) || groups.set( p.end, [] ).get( p.end ) ).push( [ m, p ] ); }
      for ( const l of groups.values() ) if ( l.length > 2 ) {   // (a point or two beside a bone is not an end on it)
        l.sort( ( a, b ) => a[ 0 ] - b[ 0 ] );
        const last = l[ l.length - 1 ], x = last[ 0 ] * 1000 > limits.torn ? last : l[ Math.floor( l.length / 3 ) ];
        if ( x[ 0 ] > w.ends[ 0 ] ) w.ends = x;
      }
      for ( const p of free ) {
        const g = at_( p ), T = ( p.chest.length && turned( p.rib ) ? p.on.concat( p.chest ) : p.on ).map( ( [ b, i ] ) => took( b, i, p ) );
        let m = Infinity; for ( let a = 0; a < T.length; a ++ ) for ( let b = a; b < T.length; b ++ ) m = Math.min( m, line( g, T[ a ], T[ b ] ) );
        const from = [ p.x, p.y, p.z ], way = Math.max( ...T.map( ( q ) => far( q, from ) ) ), limit = ( far( g, from ) < 0.25 * way ? limits.stays : limits.away ) + limits.way * way * 1000;
        const share = m * 1000 / limit;   // (over 1: beyond the limit)
        looked ++; if ( share > w.away[ 2 ] ) w.away = [ m, p, share ];
      }
      for ( const x of [ 'ends', 'away' ] ) if ( w[ x ][ 1 ] ) {
        const mm = w[ x ][ 0 ] * 1000, e = ( most[ id ] ||= {} );
        if ( ! ( e[ x ]?.[ 0 ] >= mm ) ) e[ x ] = [ Math.round( mm * 10 ) / 10, title ];
        if ( x === 'ends' ? mm > ( w.ends[ 1 ].taut ? limits.taut : limits.ends ) : w.away[ 2 ] > 1 ) out[ x ].push( [ title, id, Math.round( mm ), name( w[ x ][ 1 ].on[ 0 ][ 0 ] ), [ 'x', 'y', 'z' ].map( ( c ) => Math.round( w[ x ][ 1 ][ c ] * 1000 ) ).join() ] );
      }
    }
  }
  app.joints.stop();
  return { level: v.level, buttons: n, of: list.length, parts: parts.length, held: parts.filter( ( p ) => p.held.length ).length, loose: parts.filter( ( p ) => ! p.held.length ).map( ( p ) => p.id ), looked, ...out, most };
};
