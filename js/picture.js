// The picture's own memory: three.js draws the model into it instead of straight into the canvas, and the finished
// picture is put onto the canvas in one go.
//
// Why (2026-12-28, steady 60 frames a second). The picture of a movement is smaller than the one at rest wherever the
// device cannot keep up with the sharp one (Viewer.lowRatio). Until now that was the size of the canvas itself: at the
// start and at the end of every movement the browser threw away all the memory behind the canvas (the picture, its four
// samples a pixel for the smooth edges, depth and stencil; up to 170 MB on an iPad) and made it anew, twice each time,
// for the width and for the height. The next picture waited for that (50 to 110 ms in Safari's engine in the cloud), and
// Safari could even lose the whole 3D view over it (mended there in autumn 2026: "resizing a canvas with separate width
// and height assignments could lose the WebGL context").
// Now the canvas keeps the size of the sharp picture. A smaller picture is drawn into a piece of memory of its own,
// which is kept from one movement to the next, and stretched over the canvas as the browser stretched it (linear).
//
// - three.js asks the canvas for its size and sets it, so it is given a stand-in that keeps the picture's size. Whoever
//   sets renderer.setPixelRatio or setSize (a still for a note, a 3D window of the notes, a test) changes the canvas with
//   it, as ever; only the viewer's own frames change the picture alone (alone, below).
// - While a frame is drawn, "the canvas" (gl.bindFramebuffer( ..., null )) means this memory. The canvas needs no
//   samples, depth or stencil of its own then.
// - Depth and stencil are given up before the picture is put onto the canvas: a chip that draws in tiles, as every iPad's,
//   then need not write them out at the end of every frame.
// - A picture of a movement in which every part is drawn once (js/once.js) goes into a memory of another kind: one sample a
//   pixel, and the outlines' map beside it (both).
//
// own=0 in the address: the browser's own memory, as before (to compare).

const SAMPLES = 4;        // a pixel, for the smooth edges: what the browsers take themselves
const KEEP_MS = 60000;    // memory that the next movement does not need is given back when nothing was drawn into it for so long (as long as js/awake.js keeps the rest at hand)
const AHEAD_MS = 400;     // the next movement's memory is made in a quiet moment, this long after a frame at rest
const NOTHING = [ 0, 0, 0, 0 ], NO_PART = [ 1, 1, 1, 1 ];   // an empty picture, and an empty map (js/edge-ink.js: the background)
const ATTRIBUTES = { alpha: true, depth: false, stencil: false, antialias: false, premultipliedAlpha: true, preserveDrawingBuffer: false,
  powerPreference: 'high-performance', failIfMajorPerformanceCaveat: false };

export class Picture {

  // smooth: smooth edges; own: false leaves everything to the browser, as before 2026-12-28
  constructor( canvas, { smooth = true, own = true } = {} ) {
    this.canvas = canvas;
    this.w = canvas.width; this.h = canvas.height;  // the picture, in its own pixels
    this.sets = [];       // its memory: the picture at rest and the one of a movement, two at most
    this.now = null;      // the one being drawn into
    this._to = null;      // what "the canvas" means while a frame is drawn
    this._only = false;
    this.straight = true; // the samples can be put together right on the canvas
    this.gl = own ? canvas.getContext( 'webgl2', ATTRIBUTES ) : null;
    if ( this.gl ) this._take( smooth );
  }

  // what THREE.WebGLRenderer is made with. (No context: three.js asks for one itself and says what is wrong, as before.)
  options( smooth ) {
    const rest = { antialias: smooth, alpha: true, stencil: true, powerPreference: 'high-performance' };
    if ( ! this.gl ) return { ...rest, canvas: this.canvas };
    const P = this, c = this.canvas;
    return { ...rest, context: this.gl, canvas: {
      get width() { return P.w; }, set width( x ) { P.w = x; if ( ! P._only ) c.width = x; },
      get height() { return P.h; }, set height( x ) { P.h = x; if ( ! P._only ) c.height = x; },
      style: c.style,
      setAttribute: ( ...a ) => c.setAttribute( ...a ),
      addEventListener: ( ...a ) => c.addEventListener( ...a ),
      removeEventListener: ( ...a ) => c.removeEventListener( ...a ),
    } };
  }
  of( viewer ) {
    this.v = viewer;
    if ( this.gl ) viewer.renderer.domElement = this.canvas;
    else this.samples = viewer.renderer.getContext().getContextAttributes()?.antialias ? SAMPLES : 0;
  }
  // the picture's height in its own pixels (the canvas may have more)
  get tall() { return this.gl ? this.h : this.canvas.height; }

  _take( smooth ) {
    const gl = this.gl, bind = gl.bindFramebuffer;
    this._bind = ( target, to ) => bind.call( gl, target, to );
    gl.bindFramebuffer = ( target, to ) => bind.call( gl, target, to || this._to );
    this._deep = [ gl.DEPTH_STENCIL_ATTACHMENT ];
    this.samples = smooth ? Math.min( SAMPLES, gl.getParameter( gl.MAX_SAMPLES ) ) : 0;
    this._newContext();
    // Tried once at the very start, on a few points: every device with WebGL 2 has to be able to do it, and one that cannot
    // must not show an empty view.
    for ( let i = 0; i < 9 && gl.getError(); i ++ );
    let s = this._make( 8, 8, this.samples );
    this._bind( gl.FRAMEBUFFER, s.all );
    if ( this.samples && gl.checkFramebufferStatus( gl.FRAMEBUFFER ) !== gl.FRAMEBUFFER_COMPLETE ) { // (then without the smooth edges)
      this._free( s );
      this.samples = 0;
      s = this._make( 8, 8, 0 );
    }
    this.straight = this._arrives( s, s.all );
    if ( ! this.straight && ! this._arrives( s, s.flat() ) ) console.warn( 'the picture may not reach the canvas on this device: own=0 in the address leaves it to the browser' );
    this._free( s );
    gl.clearColor( 0, 0, 0, 0 );
    gl.clear( gl.COLOR_BUFFER_BIT );
  }
  // does a colour drawn into this memory come out on the canvas, put there from here?
  _arrives( s, from ) {
    const gl = this.gl, got = new Uint8Array( 4 ), want = [ 51, 102, 204, 255 ];
    this._bind( gl.FRAMEBUFFER, s.all );
    gl.clearColor( ...want.map( ( x ) => x / 255 ) );
    gl.clear( gl.COLOR_BUFFER_BIT );
    if ( from !== s.all ) this._put( s.all, from, 8, 8, 8, 8, gl.NEAREST );
    this._put( from, null, 8, 8, 8, 8, gl.NEAREST );
    this._bind( gl.FRAMEBUFFER, null );
    gl.readPixels( 3, 3, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, got );
    return ! gl.getError() && want.every( ( x, i ) => Math.abs( x - got[ i ] ) < 3 );
  }
  // a new context, also one that came back after it was lost: nothing of the old one is left
  _newContext() {
    this.sets.length = 0;
    this.now = this._to = null;
    this._fresh = true;
    clearTimeout( this._ahead ); clearTimeout( this._later );
    this._ahead = this._later = 0;
  }
  again() { if ( this.gl ) this._newContext(); }

  // ---- memory ---------------------------------------------------------

  // two: the outlines' map is drawn along with the picture
  _make( w, h, samples, two = false ) {
    const gl = this.gl, s = { w, h, two, at: performance.now(), all: gl.createFramebuffer(), one: null, both: null, map: null, held: [] };
    const hold = ( format, at, samples ) => {
      const b = gl.createRenderbuffer();
      gl.bindRenderbuffer( gl.RENDERBUFFER, b );
      if ( samples ) gl.renderbufferStorageMultisample( gl.RENDERBUFFER, samples, format, w, h );
      else gl.renderbufferStorage( gl.RENDERBUFFER, format, w, h );
      gl.framebufferRenderbuffer( gl.FRAMEBUFFER, at, gl.RENDERBUFFER, b );
      s.held.push( b );
    };
    this._bind( gl.FRAMEBUFFER, s.all );
    hold( gl.RGBA8, gl.COLOR_ATTACHMENT0, samples );
    hold( gl.DEPTH24_STENCIL8, gl.DEPTH_STENCIL_ATTACHMENT, samples );
    if ( two ) {   // (the same colours and depth, and a place for the map: _beside)
      this._bind( gl.FRAMEBUFFER, s.both = gl.createFramebuffer() );
      gl.framebufferRenderbuffer( gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.RENDERBUFFER, s.held[ 0 ] );
      gl.framebufferRenderbuffer( gl.FRAMEBUFFER, gl.DEPTH_STENCIL_ATTACHMENT, gl.RENDERBUFFER, s.held[ 1 ] );
      gl.drawBuffers( [ gl.COLOR_ATTACHMENT0, gl.COLOR_ATTACHMENT1 ] );
    }
    // the finished picture, one sample a pixel, before it is stretched
    s.flat = () => {
      if ( ! samples ) return s.all;
      if ( ! s.one ) { s.one = gl.createFramebuffer(); this._bind( gl.FRAMEBUFFER, s.one ); hold( gl.RGBA8, gl.COLOR_ATTACHMENT0, 0 ); gl.bindRenderbuffer( gl.RENDERBUFFER, null ); }
      return s.one;
    };
    gl.bindRenderbuffer( gl.RENDERBUFFER, null );
    return s;
  }
  _free( s ) {
    const gl = this.gl;
    gl.deleteFramebuffer( s.all );
    if ( s.one ) gl.deleteFramebuffer( s.one );
    if ( s.both ) gl.deleteFramebuffer( s.both );
    for ( const b of s.held ) gl.deleteRenderbuffer( b );
  }
  // The memory of a picture this large: there already, or made. Two are kept. What goes for a third is the picture of a
  // movement (a device that is finding its size goes through several), the one drawn into longest ago; the one as large as
  // the canvas stays for the end of the movement.
  _set( w, h, two = false ) {
    let s = this.sets.find( ( x ) => x.w === w && x.h === h && x.two === two );
    if ( s ) return s;
    const full = ( x ) => x.w === this.canvas.width && x.h === this.canvas.height && ! x.two;
    this.sets.sort( ( a, b ) => full( a ) - full( b ) || a.at - b.at );
    while ( this.sets.length > 1 ) this._free( this.sets.shift() );
    s = this._make( w, h, two ? 0 : this.samples, two );
    this.sets.push( s );
    return s;
  }
  // the outlines' map (a texture of the chip's) as the second picture of this memory
  _beside( s, map ) {
    if ( s.map === map ) return;
    const gl = this.gl;
    this._bind( gl.FRAMEBUFFER, s.both );
    gl.framebufferTexture2D( gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT1, gl.TEXTURE_2D, s.map = map, 0 );
    if ( gl.checkFramebufferStatus( gl.FRAMEBUFFER ) !== gl.FRAMEBUFFER_COMPLETE ) throw new Error( 'the picture and the map do not go into one memory here' );
  }

  // ---- a frame --------------------------------------------------------

  // From here on the canvas means the picture's own memory; map: the one that takes the outlines' map (that texture) along, both
  // wiped, and until only() everything goes into the two of them ...
  begin( map = null ) {
    const gl = this.gl;
    if ( ! gl || gl.isContextLost() ) return;
    const state = this.v.renderer.state;
    if ( this._fresh ) { this._fresh = false; this._bind( gl.FRAMEBUFFER, null ); state.drawBuffers( null, null ); } // (said once, to the canvas itself)
    const s = this.now = this._set( this.w, this.h, map !== null );
    s.at = performance.now();
    if ( map !== null ) this._beside( s, map );
    this._to = map !== null ? s.both : s.all;
    state.bindFramebuffer( gl.FRAMEBUFFER, null ); // (three.js may have it down as bound: then nothing is said to the chip)
    this._bind( gl.FRAMEBUFFER, this._to );
    if ( map === null ) return;
    const { color, depth, stencil } = state.buffers;
    color.setMask( true ); depth.setMask( true ); stencil.setMask( 0xffffffff );
    gl.clearBufferfv( gl.COLOR, 0, NOTHING );
    gl.clearBufferfv( gl.COLOR, 1, NO_PART );
    gl.clearBufferfi( gl.DEPTH_STENCIL, 0, 1, 0 );
  }
  // ... from here on the picture alone. deep: false when what is still to come lies in front of everything
  only( deep ) {
    const s = this.now, gl = this.gl;
    if ( ! deep ) gl.invalidateFramebuffer( gl.FRAMEBUFFER, this._deep );
    this._to = s.all;
    this._bind( gl.FRAMEBUFFER, s.all );
  }
  // ... and here the finished picture goes onto the canvas itself.
  end() {
    const s = this.now, gl = this.gl;
    if ( ! s ) return;
    this.now = this._to = null;
    const W = this.canvas.width, H = this.canvas.height, same = s.w === W && s.h === H;
    this.v.renderer.state.buffers.color.setMask( true );
    this._bind( gl.FRAMEBUFFER, s.all );
    gl.invalidateFramebuffer( gl.FRAMEBUFFER, this._deep );
    const whole = same && this.straight, from = whole ? s.all : s.flat();
    if ( from !== s.all ) this._put( s.all, from, s.w, s.h, s.w, s.h, gl.NEAREST );
    this._put( from, null, s.w, s.h, W, H, same ? gl.NEAREST : gl.LINEAR );
    this._bind( gl.FRAMEBUFFER, null );
    if ( ! this._later && this.sets.length > 1 ) this._later = setTimeout( this._tidy, KEEP_MS );
  }
  // (or nothing of it does: what was drawn was not for the eye, js/awake.js)
  leave() {
    const s = this.now, gl = this.gl;
    if ( ! s ) return;
    this.now = this._to = null;
    this._bind( gl.FRAMEBUFFER, s.both || s.all );
    gl.invalidateFramebuffer( gl.FRAMEBUFFER, [ gl.COLOR_ATTACHMENT0, ...s.both ? [ gl.COLOR_ATTACHMENT1 ] : [], ...this._deep ] );
    this._bind( gl.FRAMEBUFFER, null );
  }
  // From one to the other (null: the canvas). Cleared first: a browser shows a canvas anew only when something was drawn or
  // cleared on it, a picture put there is neither; and a chip that draws in tiles need not fetch what was there before.
  _put( from, to, w, h, W, H, how ) {
    const gl = this.gl;
    this._bind( gl.FRAMEBUFFER, to );
    gl.clear( gl.COLOR_BUFFER_BIT );
    this._bind( gl.READ_FRAMEBUFFER, from );
    gl.blitFramebuffer( 0, 0, w, h, 0, 0, W, H, gl.COLOR_BUFFER_BIT, how );
  }

  // ---- sizes ----------------------------------------------------------

  // The viewer's own picture: what f sets on the renderer changes the picture alone, and the canvas has W x H points,
  // whatever the picture has.
  alone( f, W, H ) {
    if ( ! this.gl ) { f(); return; }
    this._only = true;
    try { f(); } finally { this._only = false; }
    const c = this.canvas;
    if ( c.width !== W ) c.width = W;
    if ( c.height !== H ) c.height = H;
  }

  // The size of the viewer's next movement (a turn, most often), or null: it stands still for something else.
  _moving() {
    const v = this.v;
    if ( v.suspended || v.lent || v.testing || ! v.level ) return null;
    const r = v._lowAt( v.moveSize.turn.step );
    return [ Math.floor( v.width * r ), Math.floor( v.height * r ) ];
  }
  // after a frame at rest: the memory for the next movement is made now, not at its first picture
  ahead() {
    if ( ! this.gl || this._ahead ) return;
    this._ahead = setTimeout( () => {
      this._ahead = 0;
      const v = this.v, gl = this.gl, m = this._moving(), two = !! v.once?.next();
      if ( ! m || v.moving || gl.isContextLost() || ! two && m[ 0 ] === this.w && m[ 1 ] === this.h ) return; // (as large as the one at rest: there is nothing to make)
      v.ink?.sized( m[ 0 ], m[ 1 ] );
      if ( this.sets.some( ( s ) => s.w === m[ 0 ] && s.h === m[ 1 ] && s.two === two ) ) return;
      v.renderer.state.bindFramebuffer( gl.FRAMEBUFFER, null );
      const s = this._set( ...m, two );
      s.flat();
      this._bind( gl.FRAMEBUFFER, null );
      if ( ! this._later ) this._later = setTimeout( this._tidy, KEEP_MS );
    }, AHEAD_MS );
  }
  // The finished picture's memory, there and at hand on the chip (js/awake.js): wiped, and what is in it given up again
  atHand() {
    const gl = this.gl, W = this.canvas.width, H = this.canvas.height, { color, depth, stencil } = this.v.renderer.state.buffers;
    this.v.renderer.state.bindFramebuffer( gl.FRAMEBUFFER, null );
    const s = this.sets.find( ( s ) => ! s.two && s.w === W && s.h === H ) || this._set( W, H );
    this._bind( gl.FRAMEBUFFER, s.all );
    color.setMask( true ); depth.setMask( true ); stencil.setMask( 0xffffffff );
    gl.clear( gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT | gl.STENCIL_BUFFER_BIT );
    gl.invalidateFramebuffer( gl.FRAMEBUFFER, [ gl.COLOR_ATTACHMENT0, ...this._deep ] );
    this._bind( gl.FRAMEBUFFER, null );
  }
  // Memory that nothing was drawn into for a while and that the next movement does not need goes back to the device.
  _tidy = () => {
    this._later = 0;
    const m = this._moving(), t = performance.now(), gl = this.gl;
    if ( ! gl || gl.isContextLost() ) return;
    let wait = 0;
    this.sets = this.sets.filter( ( s ) => {
      if ( m && s.w === m[ 0 ] && s.h === m[ 1 ] ) return true;
      if ( t - s.at < KEEP_MS - 50 ) { wait = Math.max( wait, KEEP_MS - ( t - s.at ) ); return true; }
      this._free( s );
      this.v.ink?.unsized( s.w, s.h );
      return false;
    } );
    if ( wait ) this._later = setTimeout( this._tidy, wait );
  };

  // nothing of it is needed any more (the page lets the viewer go)
  drop() {
    if ( ! this.gl ) return;
    for ( const s of this.sets ) this._free( s );
    this._newContext();
  }
}
