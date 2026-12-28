// (2026-12-23, thread "Reach steady 60+ fps everywhere") A Play is worked out ahead at a few places (js/play_poses.js), and the
// graphics chip puts its pictures together from those (js/together.js pose). Both functions run in the page.

// The Play as it stands at this very moment: the graphics chip's picture against the one whose every point the page puts in its place
// from the same poses, and how far from the engine's own places (js/muscle_motion.js) those are, in mm at most (off; worst: which part's).
// chip: it did make the first; exact: from the very place it stands at, not from the poses round it. differ: pixels that are not the
// same; far: those a step of 24 of 255 or more away (an edge that falls on the next pixel; a part that stands elsewhere shows as
// hundreds); calls: draws in each of the two.
export const playSame = () => {
  const v = window.skullApp.viewer, gl = v.renderer.getContext(), T = v.together, m = v.motionAhead.m, poses = m?.poses, ask = v.requestRender;
  if ( ! poses?.ready || ! m.plan.size ) return null;
  const read = () => {
    v.renderNow(); v.renderNow();   // (twice: what follows a part bent this moment is in its place from the second on)
    const w = gl.drawingBufferWidth, h = gl.drawingBufferHeight, a = new Uint8Array( w * h * 4 );
    gl.readPixels( 0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, a );
    return { a, calls: v.lastInfo.calls };
  };
  const points = () => poses.bending().map( ( id ) => v.parts.get( id ).mesh.geometry.attributes.position.array.slice() );
  v.requestRender = () => {};
  try {
    const out = { t: m.t, chip: !! v._motionPoses, exact: poses.now === poses.held, posed: T.facts().posed }, A = read();
    T.shows = () => false; m.set( m.t );
    const B = read(), page = points();
    m.poses = null; m.set( m.t );
    let off = 0, worst = '', differ = 0, far = 0, drawn = 0;
    const ids = poses.bending();
    points().forEach( ( x, k ) => { const y = page[ k ]; for ( let i = 0; i < x.length; i += 3 ) { const d = Math.hypot( x[ i ] - y[ i ], x[ i + 1 ] - y[ i + 1 ], x[ i + 2 ] - y[ i + 2 ] ) * 1000; if ( d > off ) { off = d; worst = ids[ k ]; } } } );
    for ( let i = 0; i < A.a.length; i += 4 ) {
      if ( B.a[ i + 3 ] ) drawn ++;
      const by = Math.max( Math.abs( A.a[ i ] - B.a[ i ] ), Math.abs( A.a[ i + 1 ] - B.a[ i + 1 ] ), Math.abs( A.a[ i + 2 ] - B.a[ i + 2 ] ), Math.abs( A.a[ i + 3 ] - B.a[ i + 3 ] ) );
      if ( by ) differ ++;
      if ( by >= 24 ) far ++;
    }
    return { ...out, off, worst, drawn, differ, far, calls: [ A.calls, B.calls ], error: gl.getError() };
  } finally { delete T.shows; m.poses = poses; m.set( m.t ); v.requestRender = ask; v.requestRender(); }
};

// The next ms, in which a Play is started: its pictures one by one (one from before it moves is not counted), which of them the chip made,
// how much was sent to it in one (sent: the middle one, most: the largest; the first pictures bring a line or two of their own), in how
// many draws, and how many of its programs were made meanwhile
export const playRuns = async ( ms ) => {
  const v = window.skullApp.viewer, gl = v.renderer.getContext(), own = v.renderNow, sub = gl.bufferSubData, dat = gl.bufferData;
  const last = () => Math.max( ...v.renderer.info.programs.map( ( q ) => q.id ) ), made = last();
  const out = { pictures: 0, chip: 0, sent: 0, most: 0, calls: 0, programs: 0 }, each = [];
  let sent = 0;
  gl.bufferSubData = function ( to, at, d, from, n ) { sent += n ? n * d.BYTES_PER_ELEMENT : d.byteLength; return sub.apply( this, arguments ); };
  gl.bufferData = function ( to, d ) { if ( to !== gl.PIXEL_PACK_BUFFER ) sent += d?.byteLength ?? d ?? 0; return dat.apply( this, arguments ); };   // (room for what the chip hands back is nothing sent: js/seen.js)
  v.renderNow = function () {
    own.call( this );
    if ( ! v._motionParts ) { sent = 0; return; }
    out.pictures ++;
    if ( v._motionPoses ) { out.chip ++; if ( out.chip > 1 ) { each.push( sent ); out.calls = Math.max( out.calls, v.lastInfo.calls ); } }
    sent = 0;
  };
  try { await new Promise( ( ok ) => setTimeout( ok, ms ) ); } finally { v.renderNow = own; gl.bufferSubData = sub; gl.bufferData = dat; }
  each.sort( ( a, b ) => a - b ); out.sent = each[ each.length >> 1 ] || 0; out.most = each.at( - 1 ) || 0;
  out.programs = last() - made;
  return out;
};

// The movement of the card that is open, worked out ahead anew with nothing known of its parts, and the slider pulled once in the middle of that,
// at `times` moments of it one after the other: how far the poses are then from those worked out undisturbed (mm at most; a point that is
// no number: 1000), at which moment and which part
export const playTapped = ( [ id, times ] ) => {
  const v = window.skullApp.viewer, own = v.motionAhead.m, Poses = own.poses.constructor, make = () => new own.constructor( v, own.data, [ id ], own.data.plays?.[ id ] );
  const forget = () => { for ( const q of v.parts.values() ) for ( const k of [ '_skinBones', '_endBones', '_round', '_freeW', '_touch', '_near', '_ixs', '_others', '_roomW', '_hard', '_beneath', '_over', '_rideHash' ] ) q[ k ] = null; };
  const all = ( tapAt ) => {
    forget();
    const m = make(), poses = new Poses( m );
    m.highlight = false;
    let n = 0;
    for ( let done = false; ! done; ) { done = poses.go( 0 ); if ( ++ n === tapAt ) m.set( 0.31 ); }
    m.stop();
    return { n, parts: new Map( [ ...poses.parts ].map( ( [ q, K ] ) => [ q, K.P.map( ( P ) => P.slice() ) ] ) ) };
  };
  const want = all( 0 ), out = { steps: want.n, off: 0, at: null };
  for ( let i = 0; i < times; i ++ ) {
    const at = Math.round( want.n * ( i + 0.5 ) / times ), is = all( at );
    for ( const [ q, W ] of want.parts ) W.forEach( ( P, k ) => {
      const X = is.parts.get( q )?.[ k ];
      let d = 0;
      for ( let j = 0; j < P.length; j ++ ) { const x = X ? Math.abs( X[ j ] - P[ j ] ) * 1000 : 1000; if ( ! ( x <= d ) ) d = x === x ? x : 1000; }
      if ( d > out.off ) { out.off = d; out.at = [ at, q, k ]; }
    } );
  }
  v.requestRender();
  return out;
};
