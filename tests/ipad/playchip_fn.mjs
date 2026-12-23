// (2026-12-23, thread "Reach steady 60+ fps everywhere") A Play is worked out ahead at a few places (js/play_poses.js), and the
// graphics chip puts its pictures together from those (js/together.js pose). Both functions run in the page.

// The Play as it stands at this very moment: the graphics chip's picture against the one whose every point the page puts in its place
// from the same poses, and how far from the engine's own places (js/muscle_motion.js) those are, in mm at most (off).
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
    let off = 0, differ = 0, far = 0, drawn = 0;
    points().forEach( ( x, k ) => { const y = page[ k ]; for ( let i = 0; i < x.length; i += 3 ) off = Math.max( off, Math.hypot( x[ i ] - y[ i ], x[ i + 1 ] - y[ i + 1 ], x[ i + 2 ] - y[ i + 2 ] ) * 1000 ); } );
    for ( let i = 0; i < A.a.length; i += 4 ) {
      if ( B.a[ i + 3 ] ) drawn ++;
      const by = Math.max( Math.abs( A.a[ i ] - B.a[ i ] ), Math.abs( A.a[ i + 1 ] - B.a[ i + 1 ] ), Math.abs( A.a[ i + 2 ] - B.a[ i + 2 ] ), Math.abs( A.a[ i + 3 ] - B.a[ i + 3 ] ) );
      if ( by ) differ ++;
      if ( by >= 24 ) far ++;
    }
    return { ...out, off, drawn, differ, far, calls: [ A.calls, B.calls ], error: gl.getError() };
  } finally { delete T.shows; m.poses = poses; m.set( m.t ); v.requestRender = ask; v.requestRender(); }
};

// The next ms of a running Play, picture by picture: which of them the chip made, how much was sent to it in one (sent: the middle one,
// most: the largest; the first pictures bring a line or two of their own), in how many draws, and how many of its programs were made
// meanwhile
export const playRuns = async ( ms ) => {
  const v = window.skullApp.viewer, gl = v.renderer.getContext(), own = v.renderNow, sub = gl.bufferSubData, dat = gl.bufferData;
  const last = () => Math.max( ...v.renderer.info.programs.map( ( q ) => q.id ) ), made = last();
  const out = { pictures: 0, chip: 0, sent: 0, most: 0, calls: 0, programs: 0 }, each = [];
  let sent = 0;
  gl.bufferSubData = function ( to, at, d, from, n ) { sent += n ? n * d.BYTES_PER_ELEMENT : d.byteLength; return sub.apply( this, arguments ); };
  gl.bufferData = function ( to, d ) { sent += d?.byteLength ?? d ?? 0; return dat.apply( this, arguments ); };
  v.renderNow = function () {
    own.call( this );
    out.pictures ++;
    if ( v._motionPoses ) { out.chip ++; if ( out.chip > 1 ) { each.push( sent ); out.calls = Math.max( out.calls, v.lastInfo.calls ); } }
    sent = 0;
  };
  try { await new Promise( ( ok ) => setTimeout( ok, ms ) ); } finally { v.renderNow = own; gl.bufferSubData = sub; gl.bufferData = dat; }
  each.sort( ( a, b ) => a - b ); out.sent = each[ each.length >> 1 ] || 0; out.most = each.at( - 1 ) || 0;
  out.programs = last() - made;
  return out;
};
