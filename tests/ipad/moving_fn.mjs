// Run in the page (page.evaluate) by the checks "drawnonce" and "keptorder" of checks.mjs.

// The model drawn as in a movement, the way it stands now, with one sample a point: every part once (js/once.js) and twice, as it was before.
// { once: was it drawn so, why not, model: its points, off: how many differ, plain: by more than 8 of 255, most: by how much at the most (where two
// parts lie at the same distance to the last bit, a point may be of the one or the other), k: the triangles (thousands) twice and once }
export const onceSame = () => {
  const v = window.skullApp.viewer, G = v.together, P = v.picture, O = v.once, S = G.seen, gl = v.renderer.getContext(), had = P.samples, ask = v.requestRender, light = [ S.moving, S.goesOn ];
  v.requestRender = () => {}; if ( v._raf ) { cancelAnimationFrame( v._raf ); v._raf = 0; }
  S.moving = S.goesOn = () => {};   // (what lies hidden is looked for from picture to picture: the same here for both)
  const free = () => P.sets.splice( 0 ).forEach( ( s ) => P._free( s ) );   // (no memory with four samples is taken over)
  const drawn = ( once ) => {
    free(); O.off = ! once; O._other = false; P.samples = 0; G.onTheMove = true;
    const n = O.times; v.renderNow(); G.onTheMove = false;
    const w = gl.drawingBufferWidth, h = gl.drawingBufferHeight, d = new Uint8Array( w * h * 4 ); gl.readPixels( 0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, d );
    return { d, did: O.times > n, why: O.why, k: Math.round( v.lastInfo.triangles / 1000 ), error: gl.getError() };
  };
  try {
    const a = drawn( false ), b = drawn( true ); let model = 0, off = 0, plain = 0, most = 0;
    for ( let i = 0; i < a.d.length; i += 4 ) {
      if ( a.d[ i + 3 ] || b.d[ i + 3 ] ) model ++;
      const d = Math.max( Math.abs( a.d[ i ] - b.d[ i ] ), Math.abs( a.d[ i + 1 ] - b.d[ i + 1 ] ), Math.abs( a.d[ i + 2 ] - b.d[ i + 2 ] ), Math.abs( a.d[ i + 3 ] - b.d[ i + 3 ] ) );
      if ( d ) { off ++; if ( d > 8 ) plain ++; most = Math.max( most, d ); }
    }
    return { once: b.did, why: b.why, model, off, plain, most, k: [ a.k, b.k ], error: a.error || b.error };
  } finally { free(); P.samples = had; O.off = false; O._other = false; [ S.moving, S.goesOn ] = light; v.requestRender = ask; v.requestRender(); }
};

// What js/together.js, the ink lines and the outlines' map take over from the picture before is asked anew each time, and every difference written
// down: a change that nobody spoke of. window.__kept: { kept: pictures that took it over, asked: pictures that did not, bad: what differed }
export const keptWatch = () => {
  const v = window.skullApp.viewer, G = v.together, K = window.__kept = { kept: 0, asked: 0, bad: [] };
  const say = ( what ) => { if ( K.bad.length < 20 ) K.bad.push( ( window.__step || '' ) + ': ' + what ); };
  const F = [ 'n', 'g', 'material', 'shown', 'hung', 'order', 'stencil', 'whole', 's', 'row', 'r', 'free', 'plain', 'light', 'pale', 'hue', 'alone', 'inMap', 'culled', 'x', 'y', 'z', 'rad', 'X', 'Y', 'Z', 'RAD', 'mm' ];
  const snap = ( O ) => ( { list: new Map( O.list.map( ( q ) => [ q.id, [ O.at[ q.at ].slice( 0, 16 ).join(), ...F.map( ( k ) => q[ k ] ) ] ] ) ), map: G.walkMap.slice(), main: G.walkMain.slice(), between: G._between.slice(), shown: O.shown, posed: O.posed, bent: O.bent, alone: O.alone } );
  const holds = G._holds, L = v.innerLines, sync = L.sync, ink = v.ink, prepass = ink.prepass;
  G._holds = function ( O, T, frustum, hulls ) {
    if ( ! holds.call( this, O, T, frustum, hulls ) ) { K.asked ++; return false; }
    K.kept ++;
    for ( let i = 0; i < T.list.length; i ++ ) {   // (a colour changed without a word)
      const s = T.list[ i ]; let at = i * this._size;
      for ( const o of this._own ) { const x = s.p.mat.uniforms[ o.k ].value, a = o.n === 1 ? [ x ] : o.colour ? [ x.r, x.g, x.b ] : x.toArray(); if ( a.some( ( y, j ) => this._values[ at + j ] !== y ) ) say( 'the look of ' + s.id + ', ' + o.k ); at += o.n; }
    }
    const a = snap( O ), b = snap( this._ask( T, frustum, hulls ) );
    for ( const k of [ 'map', 'main', 'between' ] ) if ( a[ k ].length !== b[ k ].length || a[ k ].some( ( o, i ) => o !== b[ k ][ i ] ) ) say( 'other parts in the list ' + k );
    for ( const k of [ 'shown', 'posed', 'bent', 'alone' ] ) if ( a[ k ] !== b[ k ] ) say( k + ' ' + a[ k ] + ', now ' + b[ k ] );
    for ( const [ id, x ] of b.list ) { const y = a.list.get( id ), j = y ? x.findIndex( ( z, i ) => z !== y[ i ] ) : - 2; if ( j !== - 1 ) { say( id + ( j < 0 ? ' has come' : ': ' + ( j ? F[ j - 1 ] : 'its place' ) ) ); break; } }
    for ( const id of a.list.keys() ) if ( ! b.list.has( id ) ) { say( id + ' has gone' ); break; }
    return true;
  };
  L.sync = function ( camera ) {
    const same = !! v._order && v._order === this._of && this._told;
    sync.call( this, camera );
    if ( ! same || ! this._told || ! camera?.layers.test( this.mesh.layers ) ) return;
    const t = this.table.image.data, had = t.slice(), poses = v._motionPoses || null;
    this._tell( poses ? poses.groups.bent : null, poses ? null : v._motionLines );
    if ( t.some( ( x, i ) => x !== had[ i ] ) ) say( 'the lines on the model' );
  };
  ink.prepass = function ( meshes, together, ...more ) {
    const out = prepass.call( this, meshes, together, ...more );
    if ( v._order && this.__order === v._order ) {
      const live = this._live( v._surfaces() ), alone = live.filter( ( m ) => ! together.inMap.has( m ) );
      if ( live.length !== this._liveNow.length || live.some( ( m, i ) => m !== this._liveNow[ i ] ) ) say( 'the outlines: other parts' );
      if ( alone.length !== this._alone.length || alone.some( ( m, i ) => m !== this._alone[ i ] ) ) say( 'the outlines: other parts on their own' );
    }
    this.__order = v._order;
    return out;
  };
};
