// (2026-12-28, thread "Reach steady 60+ fps everywhere") What the graphics chip meets for the first time.
// Safari on an iPad stands still at the first draw with a program, and again when an old program is drawn for another layout of the points, another
// blending, or into another kind of picture: the chip wants a "pipeline" of its own for each (js/ahead.js, which has them made while the page rests).
// firstUse goes into the page before its own scripts (addInitScript) and writes down in window.__first each such combination at its first draw, with
// the name in window.__step: what a tap brings along is then what a student would wait for.
export const firstUse = () => {
  const P = WebGL2RenderingContext.prototype, list = window.__first = [];
  window.__step = 'opening';
  let count = 0;
  const numbers = new WeakMap(), nr = ( o ) => ( o ? numbers.get( o ) || ( numbers.set( o, ++ count ), count ) : 0 );
  const states = new WeakMap(), stateOf = ( gl ) => {
    if ( ! states.has( gl ) ) states.set( gl, { program: null, array: null, blend: false, how: [ '', '' ], mask: '1111', into: null, buffer: null, texture: null, changed: 0, quick: new Set(), seen: new Set(), programs: new Map(), pictures: new WeakMap() } );
    return states.get( gl );
  };
  const before = ( name, f ) => { const was = P[ name ]; if ( was ) P[ name ] = function ( ...a ) { f( stateOf( this ), a, this ); return was.apply( this, a ); }; };
  // the text of each program, for its name
  const text = new WeakMap(), shaders = new WeakMap(), kindOf = new WeakMap(); // (kindOf: a buffer's or a texture's kind of pixels)
  before( 'shaderSource', ( s, [ shader, t ] ) => text.set( shader, t ) );
  before( 'attachShader', ( s, [ program, shader ] ) => shaders.set( program, [ ...( shaders.get( program ) || [] ), shader ] ) );
  const nameOf = ( program ) => { const t = ( shaders.get( program ) || [] ).map( ( x ) => text.get( x ) || '' ).join( '\n' ); return ( /#define SHADER_NAME ([^\n]*)/.exec( t ) || /#define SHADER_TYPE ([^\n]*)/.exec( t ) || [ 0, '?' ] )[ 1 ]; };
  // the state of the drawing
  before( 'useProgram', ( s, [ p ] ) => { s.program = p; } );
  before( 'bindVertexArray', ( s, [ a ] ) => { s.array = a; } );
  before( 'enable', ( s, [ k ], gl ) => { if ( k === gl.BLEND ) s.blend = true; } );
  before( 'disable', ( s, [ k ], gl ) => { if ( k === gl.BLEND ) s.blend = false; } );
  for ( const k of [ 'blendFunc', 'blendFuncSeparate' ] ) before( k, ( s, a ) => { s.how[ 0 ] = a.join(); } );
  for ( const k of [ 'blendEquation', 'blendEquationSeparate' ] ) before( k, ( s, a ) => { s.how[ 1 ] = a.join(); } );
  before( 'colorMask', ( s, a ) => { s.mask = a.map( Number ).join( '' ); } );
  for ( const k of [ 'vertexAttribPointer', 'vertexAttribIPointer', 'enableVertexAttribArray', 'disableVertexAttribArray', 'vertexAttribDivisor' ] ) before( k, ( s ) => { s.changed ++; } );
  // the picture that is drawn into
  before( 'bindFramebuffer', ( s, [ target, f ], gl ) => { if ( target !== gl.READ_FRAMEBUFFER ) s.into = f; } );
  before( 'bindRenderbuffer', ( s, a ) => { s.buffer = a[ 1 ]; } );
  before( 'bindTexture', ( s, a ) => { s.texture = a[ 1 ]; } );
  before( 'renderbufferStorage', ( s, a ) => { if ( s.buffer ) kindOf.set( s.buffer, a[ 1 ].toString( 16 ) ); } );
  before( 'renderbufferStorageMultisample', ( s, a ) => { if ( s.buffer ) kindOf.set( s.buffer, a[ 2 ].toString( 16 ) + ' x ' + a[ 1 ] ); } );
  for ( const k of [ 'texStorage2D', 'texImage2D' ] ) before( k, ( s, a ) => { if ( s.texture ) kindOf.set( s.texture, Number( a[ 2 ] ).toString( 16 ) ); } );
  const attach = ( s, at, what ) => { if ( s.into ) s.pictures.set( s.into, { ...s.pictures.get( s.into ), [ at ]: what ? kindOf.get( what ) || '?' : 'none' } ); };
  before( 'framebufferRenderbuffer', ( s, a ) => attach( s, a[ 1 ], a[ 3 ] ) );
  before( 'framebufferTexture2D', ( s, a ) => attach( s, a[ 1 ], a[ 3 ] ) );

  const drawn = ( s, gl, mode ) => {
    if ( ! s.program ) return;
    const now = {
      points: '',
      blending: s.blend ? s.how.join( '/' ) : 'none',
      mask: s.mask,
      picture: s.into ? JSON.stringify( s.pictures.get( s.into ) || {} ) : 'the page',
      shape: mode === gl.POINTS ? 'points' : mode < gl.TRIANGLES ? 'lines' : 'triangles',
    };
    const quick = [ nr( s.program ), nr( s.array ), s.array ? '' : s.changed, ...Object.values( now ) ].join( '|' ); // (most draws end here)
    if ( s.quick.has( quick ) ) return;
    s.quick.add( quick );
    let known = s.programs.get( s.program );
    if ( ! known ) {
      known = { name: nameOf( s.program ), takes: [], had: null };
      for ( let i = 0; i < gl.getProgramParameter( s.program, gl.ACTIVE_ATTRIBUTES ); i ++ ) { const { name } = gl.getActiveAttrib( s.program, i ), at = gl.getAttribLocation( s.program, name ); if ( at >= 0 ) known.takes.push( [ name, at ] ); }
      s.programs.set( s.program, known );
    }
    now.points = known.takes.map( ( [ name, at ] ) => {
      const get = ( k ) => Number( gl.getVertexAttrib( at, gl[ 'VERTEX_ATTRIB_ARRAY_' + k ] ) );
      return name + ( get( 'ENABLED' ) ? ' ' + get( 'SIZE' ) + ' x ' + get( 'TYPE' ).toString( 16 ) + ( get( 'NORMALIZED' ) ? ' normalized' : '' ) + ' every ' + get( 'STRIDE' ) + ( get( 'DIVISOR' ) ? ' each' : '' ) : ' off' );
    } ).join( ', ' );
    const key = nr( s.program ) + JSON.stringify( now );
    if ( s.seen.has( key ) ) return;
    s.seen.add( key );
    const fresh = known.had ? Object.keys( now ).filter( ( k ) => ! known.had[ k ].has( now[ k ] ) ) : [ 'program' ];
    known.had ||= Object.fromEntries( Object.keys( now ).map( ( k ) => [ k, new Set() ] ) );
    for ( const k in now ) known.had[ k ].add( now[ k ] );
    list.push( { step: window.__step, name: known.name, fresh: fresh.length ? fresh : [ 'all of it together' ], now } );
  };
  for ( const k of [ 'drawElements', 'drawArrays', 'drawElementsInstanced', 'drawArraysInstanced', 'drawRangeElements' ] ) before( k, ( s, a, gl ) => drawn( s, gl, a[ 0 ] ) );
  const extension = P.getExtension, wrapped = new WeakSet();
  P.getExtension = function ( name ) {
    const x = extension.call( this, name );
    if ( x && /multi_draw/.test( name ) && ! wrapped.has( x ) ) {
      wrapped.add( x );
      for ( const k of [ 'multiDrawArraysWEBGL', 'multiDrawElementsWEBGL', 'multiDrawArraysInstancedWEBGL', 'multiDrawElementsInstancedWEBGL' ] ) { const was = x[ k ]; if ( was ) x[ k ] = ( ...a ) => { drawn( stateOf( this ), this, a[ 0 ] ); return was.apply( x, a ); }; }
    }
    return x;
  };
};
