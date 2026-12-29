// What a spread has to do, measured in the open page on the app's own plans (checks spreadall and spreadone): parts of the
// view picked in turn, every nth and those of also, from the view's own side and from the front. (No pictures: the places the
// plan gives.)
export const spreadMeasured = ( page, nth = 13, also = [] ) => page.evaluate( async ( [ nth, also ] ) => {
  const app = window.skullApp, v = app.viewer;
  if ( app.spreadReady ) await app.spreadReady;
  const W = v._world(), keep = W.eye, all = [ ...W.parts.keys() ], homes = [ ...new Set( all.map( ( k ) => W.homeOf( k ) ) ) ], name = ( h ) => all.find( ( k ) => W.homeOf( k ) === h );
  const out = { n: 0, parts: all.length, kinds: [ ...v._spreadKinds ].sort().join(), worlds: v._spreadWorlds.size, front: W.R.front, open: Math.round( 1000 * W.R.frontOpen ), homes: homes.length, by: {}, put: [], shut: [], moved: [], calm: 0, along: 0, idle: [], split: [], joint: [], ends: 0, near: [], bent: [], limb: [], gave: [], teeth: 0, socket: [], inside: [], deep: [], over: [], most: [], torn: [], left: [], far: [] };
  const hard = all.filter( ( k ) => ! W.soft.has( k ) ), zero = [ 0, 0, 0 ], dot = ( a, b ) => a[ 0 ] * b[ 0 ] + a[ 1 ] * b[ 1 ] + a[ 2 ] * b[ 2 ], apart = ( a, b ) => Math.hypot( a[ 0 ] - b[ 0 ], a[ 1 ] - b[ 1 ], a[ 2 ] - b[ 2 ] ) > 1e-6;
  // how many of their cubes two parts have in each other, moved by oa and ob, more than at home
  const { overlap } = await import( new URL( 'js/spread.js', location.href ).href );
  const inside = ( a, oa, b, ob ) => { if ( ! W.hits( a, oa, b, ob ) ) return 0; const A = W.solid( a ), B = W.solid( b ), r = oa.map( ( x, i ) => x - ob[ i ] ); return Math.max( overlap( A, B, ...r ) - overlap( A, B ), overlap( B, A, ...r.map( ( x ) => - x ) ) - overlap( B, A ) ); };
  // whether two regions hang together: a bone of the one within 13 mm of a bone of the other
  const hung = new Map(), close = ( a, b ) => { const p = W.parts.get( a ), q = W.parts.get( b ); return p.min.every( ( x, i ) => x < q.max[ i ] + 0.013 && q.min[ i ] < p.max[ i ] + 0.013 ) && W.apartness( a, b, 0.013 ) < 0.013; };
  const hangs = ( X, H ) => { const key = [ homes.indexOf( X ), homes.indexOf( H ) ].sort().join(); if ( ! hung.has( key ) ) hung.set( key, hard.some( ( a ) => W.homeOf( a ) === X && hard.some( ( b ) => W.homeOf( b ) === H && close( a, b ) ) ) ); return hung.get( key ); };
  const limbs = new Set( [ 'humerus_r', 'femur_r' ].filter( ( k ) => W.parts.has( k ) ).map( ( k ) => W.homeOf( k ) ) );
  // what always goes together (the data's groups and sets)
  const unitOf = new Map();
  for ( const l of [ ...W.groups.map( ( g ) => [ g.base, ...g.members ] ), ...W.sets ] ) for ( const k of l ) if ( ! unitOf.has( k ) ) unitOf.set( k, l );
  // The share of the part sel that the others hide where they stand, on the models themselves: their triangles from the eye,
  // in squares of a quarter of a millimetre, with the depth of each. (The cubes the plans are made with are 2 mm wide and
  // cannot tell a thin part from the one beside it. A vein of the sole, 2 mm across, with its artery 2 mm off counted as
  // covered by 0 or by 75%, whichever way its cubes fell; 39% of it was. And the breastbone counted as free under the
  // membrane that lies on it.)
  const hidden = ( sel, to ) => {
    const e = W.eye, [ u, w ] = W._axes( e ), at = ( k ) => to.get( k ) || zero;
    // the points of a part as [ across, up, near ], and what they span
    const shot = ( k ) => { const S = v._shapeOf( k, true ), o = at( k ), p = []; if ( S ) for ( let i = 0; i < S.pos.length; i += 3 ) { const x = [ S.pos[ i ] + o[ 0 ], S.pos[ i + 1 ] + o[ 1 ], S.pos[ i + 2 ] + o[ 2 ] ]; p.push( [ dot( x, u ), dot( x, w ), dot( x, e ) ] ); } return { p, index: S?.index, lo: [ 0, 1, 2 ].map( ( a ) => p.reduce( ( m, x ) => Math.min( m, x[ a ] ), Infinity ) ), hi: [ 0, 1, 2 ].map( ( a ) => p.reduce( ( m, x ) => Math.max( m, x[ a ] ), - Infinity ) ) }; };
    // (what is beside the part in the picture, or behind it, by its box: its points are not asked for)
    const span = ( k, a ) => { const q = W.parts.get( k ), o = at( k ); let m = 0, h = 0.003; for ( let i = 0; i < 3; i ++ ) { m += ( ( q.min[ i ] + q.max[ i ] ) / 2 + o[ i ] ) * a[ i ]; h += ( q.max[ i ] - q.min[ i ] ) / 2 * Math.abs( a[ i ] ); } return [ m - h, m + h ]; };
    const A = shot( sel ), c = Math.max( 0.00025, ( A.hi[ 0 ] - A.lo[ 0 ] ) / 1500, ( A.hi[ 1 ] - A.lo[ 1 ] ) / 1500 ), n = [ 0, 1 ].map( ( a ) => Math.ceil( ( A.hi[ a ] - A.lo[ a ] ) / c ) + 1 );
    const draw = ( S, dot ) => {
      const p = S.p.map( ( x ) => [ ( x[ 0 ] - A.lo[ 0 ] ) / c, ( x[ 1 ] - A.lo[ 1 ] ) / c, x[ 2 ] ] );
      for ( let t = 0; t < ( S.index || p ).length; t += 3 ) {
        const [ a, b, d ] = [ t, t + 1, t + 2 ].map( ( i ) => p[ S.index ? S.index[ i ] : i ] ), area = ( b[ 0 ] - a[ 0 ] ) * ( d[ 1 ] - a[ 1 ] ) - ( d[ 0 ] - a[ 0 ] ) * ( b[ 1 ] - a[ 1 ] );
        if ( Math.abs( area ) < 1e-9 ) continue;
        const [ i0, j0 ] = [ 0, 1 ].map( ( x ) => Math.max( 0, Math.ceil( Math.min( a[ x ], b[ x ], d[ x ] ) ) ) ), [ i1, j1 ] = [ 0, 1 ].map( ( x ) => Math.min( n[ x ] - 1, Math.floor( Math.max( a[ x ], b[ x ], d[ x ] ) ) ) );
        for ( let j = j0; j <= j1; j ++ ) for ( let i = i0; i <= i1; i ++ ) {
          const s = ( ( i - a[ 0 ] ) * ( d[ 1 ] - a[ 1 ] ) - ( d[ 0 ] - a[ 0 ] ) * ( j - a[ 1 ] ) ) / area, r = ( ( b[ 0 ] - a[ 0 ] ) * ( j - a[ 1 ] ) - ( i - a[ 0 ] ) * ( b[ 1 ] - a[ 1 ] ) ) / area;
          if ( s >= 0 && r >= 0 && s + r <= 1 ) dot( j * n[ 0 ] + i, a[ 2 ] + s * ( b[ 2 ] - a[ 2 ] ) + r * ( d[ 2 ] - a[ 2 ] ) );
        }
      }
    };
    const own = new Float32Array( n[ 0 ] * n[ 1 ] ).fill( - Infinity ), over = new Set();
    draw( A, ( q, d ) => { if ( d > own[ q ] ) own[ q ] = d; } );
    const far = ( k ) => [ u, w, e ].some( ( a, i ) => { const [ lo, hi ] = span( k, a ); return hi < A.lo[ i ] || ( i < 2 && lo > A.hi[ i ] ); } );
    for ( const k of all ) if ( k !== sel && ! far( k ) ) { const B = shot( k ); if ( B.p.length && B.hi[ 2 ] > A.lo[ 2 ] && [ 0, 1 ].every( ( a ) => B.lo[ a ] < A.hi[ a ] && B.hi[ a ] > A.lo[ a ] ) ) draw( B, ( q, d ) => { if ( own[ q ] > - Infinity && d > own[ q ] ) over.add( q ); } ); }
    return over.size / Math.max( 1, own.reduce( ( m, d ) => m + ( d > - Infinity ), 0 ) );
  };
  // One pick, seen from the side e (axes: the picture's own). A plain function, not the inside of the loops below. These wait
  // between two picks, and Safari throws its compiled code away in such a pause when memory runs short: a small function made
  // in a loop that goes on afterwards can keep the values of an earlier round. The second side was measured with the first
  // one's e in seven runs of eight. A function that does not wait cannot meet that.
  const measure = ( sel, e, axes ) => {
    const home = W.homeOf( sel ), P = W.planned( sel ), d = ( k ) => { const x = P.to.get( k ); return x ? 1000 * Math.hypot( ...x ) : 0; };
    out.n ++; out.by[ v._spreadKind( sel ) ] = ( out.by[ v._spreadKind( sel ) ] || 0 ) + 1;
    if ( P.to.has( sel ) ) out.put.push( sel );
    const own = all.filter( ( k ) => k !== sel && W.homeOf( k ) === home ), mine = new Set( W.groups.find( ( g ) => g.base === sel )?.members || [] );
    if ( own.filter( ( k ) => d( k ) > 1 ).length < 0.8 * own.filter( ( k ) => ! mine.has( k ) ).length ) out.shut.push( sel );
    // A part of another region goes only for a reason: it stands in front of the selected part (measured here on
    // its own, in the pictures of the two at home: some of it nearer the eye than the selected part, within 9 mm
    // of that part's outline), or it is fastened to something that goes (a muscle on a bone, kind 'with'), or it
    // belongs to a part of the selected part's region.
    const seen = W._seen( [ sel ], e, axes ); let ring = null;
    const ahead = ( k, v = zero ) => {
      const S = W._seen( [ k ], e, axes ), by = Math.round( dot( v, axes[ 0 ] ) / W.R.seeCell ) * 8192 + Math.round( dot( v, axes[ 1 ] ) / W.R.seeCell ), up = dot( v, e );
      for ( let n = 0; n < S.n; n ++ ) { const x = seen.m.get( S.q[ n ] + by ); if ( x !== undefined && S.d[ n ] + up > x ) return true; }
      if ( ! ring ) { ring = new Map(); for ( let n = 0; n < seen.n; n ++ ) for ( let a = - 3; a <= 3; a ++ ) for ( let b = - 3; b <= 3; b ++ ) { const q = seen.q[ n ] + a * 8192 + b, x = ring.get( q ); if ( x === undefined || seen.d[ n ] < x ) ring.set( q, seen.d[ n ] ); } }
      for ( let n = 0; n < S.n; n ++ ) { const x = ring.get( S.q[ n ] + by ); if ( x !== undefined && S.d[ n ] + up > x ) return true; }
      return false;
    };
    // the regions that go along (kind 'along'), and their way: that of most of their parts
    const goes = new Map(), at = ( k ) => P.to.get( k ) || zero;
    for ( const [ k, o ] of P.to ) if ( P.kind.get( k ) === 'along' ) { const H = W.homeOf( k ), l = goes.get( H ) || goes.set( H, [] ).get( H ), x = l.find( ( x ) => ! apart( x.o, o ) ); if ( x ) x.n ++; else l.push( { o, n: 1 } ); }
    for ( const [ H, l ] of goes ) goes.set( H, l.sort( ( a, b ) => b.n - a.n )[ 0 ].o );
    // (one of which every part then went aside, too, to show the selected part, has none left of that kind: its way is in the plan)
    for ( const x of P.along ) if ( x.v && ! goes.has( W.homeOf( x.of ) ) ) goes.set( W.homeOf( x.of ), x.v ); // (no v: it was asked and stayed)
    // A bone that would be left standing in another gives way by itself (kind 'gave'): from where its region stands, at
    // home or on its way, 24 mm at most, and only where it would be in a bone there
    const gave = ( k ) => P.kind.get( k ) === 'gave', from = ( k ) => goes.get( W.homeOf( k ) ) || zero;
    // A region of which a bone in the way could only be drawn out through its others goes as one: the skull lifts off the
    // atlas, with the ears and the larynx
    const whole = new Map(), asOne = ( H ) => { if ( ! whole.has( H ) ) { const l = hard.filter( ( k ) => W.homeOf( k ) === H ); whole.set( H, l.some( ( k ) => P.kind.get( k ) === 'front' && ahead( k ) ) && l.every( ( k ) => ! apart( at( k ), at( l[ 0 ] ) ) ) ); } return whole.get( H ); };
    let others = 0;
    for ( const k of P.to.keys() ) {
      if ( W.homeOf( k ) === home ) continue;
      others ++;
      if ( P.kind.get( k ) === 'along' ) continue; // (asked of the whole region, below)
      if ( gave( k ) ) {
        const unit = ( unitOf.get( k ) || [ k ] ).filter( ( x ) => x !== sel ), far = 1000 * Math.hypot( ...at( k ).map( ( x, i ) => x - from( k )[ i ] ) );
        if ( far > 24.5 || ! unit.some( ( x ) => hard.some( ( b ) => ! unit.includes( b ) && W.hits( x, from( x ), b, at( b ) ) ) ) ) out.gave.push( sel + ': ' + k + ' ' + far.toFixed( 0 ) + ' mm' );
        continue;
      }
      const kind = P.kind.get( k ), unit = ( unitOf.get( k ) || [ k ] ).filter( ( x ) => x !== sel );
      const why = kind === 'with' ? asOne( W.homeOf( k ) ) || unit.some( ( x ) => W.near( x ).some( ( y ) => P.to.has( y ) && ! unit.includes( y ) ) ) : kind === 'front' ? unit.some( ( x ) => ahead( x ) || ahead( x, goes.get( W.homeOf( x ) ) ) ) : unit.some( ( x ) => W.homeOf( x ) === home );
      if ( ! why ) out.moved.push( sel + ': ' + k + ' (' + kind + ')' );
    }
    if ( ! others ) out.calm ++;
    // A region goes along (kind 'along') only when it must: its bones would stand in those of the selected part's
    // region if it stayed (measured here on its own, in cubes of 2 mm: 125, a cubic centimetre, or more, and at
    // most two thirds of that are left: a bone that goes on afterwards, out of the selected part's way, can come
    // nearer again), or one of its bones is in front of the selected part, or it hangs on a region that goes. It
    // goes whole, one way; but a soft part of it that would end in the selected part by that way goes with its set
    // another way.
    const stand = ( list, o ) => { let n = 0; for ( const a of hard ) if ( W.homeOf( a ) === home ) for ( const b of list ) n += inside( a, at( a ), b, o ); return n; };
    const must = new Set( hard.filter( ( k ) => /front|with/.test( P.kind.get( k ) ) && W.homeOf( k ) !== home ).map( ( k ) => W.homeOf( k ) ) ); // (some of it goes aside: asked above)
    if ( goes.size ) out.along ++;
    for ( const [ H, o ] of goes ) {
      const list = hard.filter( ( k ) => W.homeOf( k ) === H ), n = stand( list, zero );
      if ( ( n >= 125 && stand( list, o ) <= 2 * n / 3 ) || list.some( ( k ) => ahead( k ) ) ) must.add( H );
      const lost = all.filter( ( k ) => W.homeOf( k ) === H && k !== sel && ! /front|with|gave/.test( P.kind.get( k ) ) && apart( at( k ), o ) && ! ( W.soft.has( k ) && ( unitOf.get( k ) || [ k ] ).some( ( x ) => W.hits( x, o, sel, zero ) ) ) );
      if ( lost.length ) out.split.push( sel + ': ' + lost.length + ' of the region of ' + name( H ) + ' (' + lost[ 0 ] + ')' );
    }
    for ( let more = true; more; ) { more = false; for ( const H of goes.keys() ) if ( ! must.has( H ) && [ ...must ].some( ( X ) => hangs( X, H ) ) ) { must.add( H ); more = true; } }
    for ( const H of goes.keys() ) if ( ! must.has( H ) ) out.idle.push( sel + ': the region of ' + name( H ) );
    // no bones are left standing in each other, of two regions (joint) or of the selected part's own (near): 100
    // cubes, four fifths of a cubic centimetre, more than at home
    let ends = 0; for ( const a of hard ) for ( const b of hard ) if ( a < b && a !== sel && b !== sel && ( P.to.has( a ) || P.to.has( b ) ) && apart( at( a ), at( b ) ) ) { const n = inside( a, at( a ), b, at( b ) ), two = W.homeOf( a ) !== W.homeOf( b ); if ( n >= 100 ) { if ( two ) ends ++; out[ two ? 'joint' : 'near' ].push( sel + ': ' + a + ' / ' + b + ' ' + n ); } }
    if ( ends ) out.ends ++;
    // nothing that goes ends in the selected part: 25 cubes of it, a fifth of a cubic centimetre, more in there than at
    // home (two parts that touch at home share a few cubes along their border, others when one of them has moved a little)
    for ( const [ k, o ] of P.to ) { const n = inside( k, o, sel, zero ); if ( n >= 25 ) out.inside.push( sel + ': ' + k + ' ' + n ); if ( n >= 100 ) out.deep.push( sel + ': ' + k + ' ' + n ); }
    const c = hidden( sel, P.to ), pc = sel + ' ' + Math.round( 100 * c ) + '%'; if ( c > 0.2 ) out.over.push( pc ); if ( c > 0.6 ) out.most.push( pc );
    // An arm or a leg beside the selected part stays in one piece, where it goes and where it stays. (Only the collar
    // bone may stay on the breastbone where the shoulder blade makes way.)
    for ( const a of hard ) if ( limbs.has( W.homeOf( a ) ) && W.homeOf( a ) !== home ) for ( const b of W.near( a ) ) if ( a < b && ! W.soft.has( b ) && W.homeOf( b ) === W.homeOf( a ) && a + b !== 'clavicle_rscapula_r' && ! gave( a ) && ! gave( b ) && apart( at( a ), at( b ) ) ) out.limb.push( sel + ': ' + a + ' / ' + b );
    const key = ( k ) => ( P.to.get( k ) || [ 0, 0, 0 ] ).map( ( x ) => Math.round( x * 1e5 ) ).join();
    for ( const g of W.groups ) { const l = [ g.base, ...g.members ].filter( ( k ) => k !== sel && W.parts.has( k ) ); if ( g.base !== sel && new Set( l.map( key ) ).size > 1 ) out.torn.push( sel + ': ' + g.base ); }
    if ( P.left.length ) out.left.push( sel );
    // A bone of its region goes away from it on its own line, from its middle through that of the bone, or of what goes
    // with it (a jaw with its teeth, the rest of a finger): one that goes 1 cm or more, 50 degrees or more off that
    // line, stepped aside.
    const lines = new Map();
    for ( const k of hard ) {
      if ( W.homeOf( k ) !== home || k === sel || mine.has( k ) || d( k ) < 10 ) continue;
      const u = ( unitOf.get( k ) || [ k ] )[ 0 ] + '|' + key( k ), x = lines.get( u ) || lines.set( u, { k, o: at( k ), c: [ 0, 0, 0 ], n: 0 } ).get( u );
      W.parts.get( k ).c.forEach( ( y, i ) => { x.c[ i ] += y; } ); x.n ++;
    }
    // (a tooth has its own way out of the jaw: its jaw draws back along that, and the other jaw goes ahead of it)
    const way = W.out.get( sel ), jaw = way && W.groupOf.get( sel )?.base;
    const aside = [ ...lines.values() ].filter( ( { o, c, n } ) => { const r = c.map( ( y, i ) => y / n - W.parts.get( sel ).c[ i ] ); return dot( o, r ) < 0.64 * Math.hypot( ...o ) * Math.hypot( ...r ) && ! ( way && Math.abs( dot( o, way ) ) > 0.8 * Math.hypot( ...o ) ); } );
    if ( jaw && jaw !== sel ) { out.teeth ++; const x = - dot( at( jaw ), way ); if ( x < 0.012 ) out.socket.push( sel + ': ' + jaw + ' ' + at( jaw ).map( ( y ) => Math.round( 1000 * y ) ).join() ); }
    if ( aside.length ) out.bent.push( sel + ': ' + aside.map( ( x ) => x.k ).slice( 0, 4 ).join( ' ' ) + ( aside.length > 4 ? ' and ' + ( aside.length - 4 ) + ' more' : '' ) );
    out.far.push( [ Math.max( 0, ...all.map( d ) ), sel ] );
  };
  for ( const dir of [ W.eyes[ 0 ] || v._eyeDir(), [ 0, 0, 1 ] ] ) {
    W.look( dir ); // (the plans are made for W.eye: the direction to four digits)
    for ( const sel of all.filter( ( k, i ) => i % nth === 0 || also.includes( k ) ) ) { measure( sel, W.eye, W._axes( W.eye ) ); await new Promise( ( ok ) => setTimeout( ok, 0 ) ); }
  }
  if ( keep ) W.look( keep );
  out.far.sort( ( a, b ) => a[ 0 ] - b[ 0 ] );
  return { ...out, far: undefined, farthest: out.far[ out.n - 1 ][ 0 ], worst: out.far.slice( - 4 ).map( ( x ) => x[ 1 ] + ' ' + Math.round( x[ 0 ] ) ) };
}, [ nth, also ] );

// What a view of one layer is asked for (r: its numbers; bent: in how many of 100 spreads bones may step aside).
export const oneLayerAsked = ( t, id, r, bent ) => {
  const J = ( l ) => l.length + ': ' + l.slice( 0, 6 ).join( ', ' ), pc = ( n ) => Math.floor( r.n / 100 * n );
  t.ok( r.worlds === 1 && r.front > 0 && r.open > 0 && r.kinds.split( ',' ).length === 1, id + ': one layer (' + r.kinds + ', ' + r.parts + ' parts), the opening on (' + r.open + ' mm)', JSON.stringify( { worlds: r.worlds, front: r.front } ) );
  t.ok( ! r.put.length && ! r.shut.length, id + ': the selected part stays put and its region opens up around it (' + r.n + ' spreads)', J( [ ...r.put, ...r.shut ] ) );
  t.ok( r.over.length <= pc( 5 ) && ! r.most.length, id + ': the selected part is seen: more than a fifth of it covered in ' + r.over.length + ' of ' + r.n + ' spreads, at most 5%', J( r.over ) );
  t.ok( r.bent.length <= pc( bent ), id + ': the bones go away on their own lines: some step aside in ' + r.bent.length + ' of ' + r.n + ' spreads, at most ' + bent + '%', J( r.bent ) );
  if ( r.teeth ) t.ok( ! r.socket.length, id + ': a tooth comes out of its jaw along its root (' + r.teeth + ' teeth)', J( r.socket ) );
  t.ok( ! r.left.length && r.near.length + r.joint.length <= pc( 2 ), id + ': no bones are left standing in each other (four fifths of a cubic centimetre or more at ' + ( r.near.length + r.joint.length ) + ' places in ' + r.n + ' spreads, at most 2 in 100)', J( [ ...r.left, ...r.near, ...r.joint ] ) );
  t.ok( ! r.deep.length && r.inside.length <= pc( 2 ), id + ': nothing ends in the selected part', J( r.inside ) );
  t.ok( ! r.torn.length && r.farthest <= 250, id + ': what belongs together goes as one, and no part flies off (' + r.farthest.toFixed( 0 ) + ' mm at most)', J( [ ...r.torn, ...r.worst ] ) );
  if ( r.homes > 1 ) t.ok( ! r.moved.length && ! r.idle.length && ! r.split.length && ! r.limb.length, id + ': another region goes only when it has to, an arm or a leg in one piece', J( [ ...r.moved, ...r.idle, ...r.split, ...r.limb ] ) );
  if ( r.homes > 1 ) t.ok( ! r.gave.length, id + ': a bone of another region gives way by itself only out of a bone it would be left in, 24 mm at most', J( r.gave ) );
};
