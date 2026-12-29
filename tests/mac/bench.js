// Put into the app's page by serve.mjs (?bench=...): the app is used as a finger would use it, times itself, and tells the server.
// It knows only what every version since 11.0 has, so that an old version and a new one can be measured the same way.
( async () => {
  const q = new URLSearchParams( location.search ), tag = q.get( 'tag' ) || '?', steps = ( q.get( 'bench' ) || 'facts' ).split( ',' ), quick = q.has( 'quick' ), load = + q.get( 'load' ) || 1;   // (quick: only to see that it works)
  const now = () => performance.now(), wait = ( ms ) => new Promise( ( ok ) => setTimeout( ok, ms ) );
  const r1 = ( x ) => Number.isFinite( x ) ? Math.round( x * 10 ) / 10 : null, r2 = ( x ) => Number.isFinite( x ) ? Math.round( x * 100 ) / 100 : null;
  const say = ( what, data ) => fetch( '/__say', { method: 'POST', body: JSON.stringify( { tag, what, s: r1( now() / 1000 ), data } ) } ).catch( () => {} );
  let told = 0;
  const wrong = ( text ) => { if ( told ++ < 5 ) say( 'page error', String( text ).slice( 0, 300 ) ); };
  addEventListener( 'error', ( e ) => wrong( e.message ) );
  addEventListener( 'unhandledrejection', ( e ) => wrong( e.reason?.stack || e.reason ) );
  const V = () => window.skullApp?.viewer;

  // every animation frame, and every picture the app draws
  const beat = [], work = [];
  requestAnimationFrame( function tick( t ) { beat.push( t ); requestAnimationFrame( tick ); } );
  const watch = () => { const v = V(); if ( v.__watched ) return; v.__watched = true; const real = v.renderNow; v.renderNow = function () { const a = now(); try { return real.call( v ); } finally { work.push( [ a, now() - a, v.lastInfo?.triangles || 0 ] ); } }; };
  // load=3: every picture is worked out and drawn three times over, as on a chip a third as fast as this one (an iPad of 2020 beside an M1)
  const heavier = () => {
    const v = V(), P = v.picture, more = ( o, k ) => { const f = o[ k ]; o[ k ] = function ( ...a ) { for ( let i = 1; i < load; i ++ ) f.apply( this, a ); return f.apply( this, a ); }; };
    more( v, '_draw' ); if ( P?._put ) more( P, '_put' );
  };
  const frames = ( from, to ) => {
    const t = beat.filter( ( x ) => x >= from && x <= to ), d = t.slice( 1 ).map( ( x, i ) => x - t[ i ] ).sort( ( a, b ) => a - b ), w = work.filter( ( x ) => x[ 0 ] >= from && x[ 0 ] <= to );
    const at = ( p ) => d.length ? r1( d[ Math.min( d.length - 1, Math.floor( d.length * p ) ) ] ) : null, ms = w.map( ( x ) => x[ 1 ] ).sort( ( a, b ) => a - b );
    return { n: d.length, fps: d.length ? r1( 1000 * d.length / ( t.at( - 1 ) - t[ 0 ] ) ) : null, mid: at( 0.5 ), p95: at( 0.95 ), most: at( 1 ), late: d.filter( ( x ) => x > 25 ).length, drawn: w.length, js: r2( ms[ ms.length >> 1 ] ), jsMost: r1( ms.at( - 1 ) ), k: Math.round( ( w.at( - 1 )?.[ 2 ] || 0 ) / 1000 ) };
  };
  // nothing moves, loads or is worked on
  const quiet = async ( most = 60000, still = 1200 ) => {
    const t0 = now(); let at = t0, n = - 1, last = t0;
    while ( now() - t0 < most ) {
      await wait( 50 );
      const v = V(), t = now(), late = t - last > 200;
      last = t;
      if ( ! v || late || v.frameCount !== n || v.moving || ! v.treesReady || v._solidsBusy || v._treesBuilding ) { n = v?.frameCount; at = t; }
      if ( t - at > still ) return Math.round( at - t0 );
    }
    return - 1;
  };

  // ---- a finger
  const send = ( type, x, y ) => V().canvas.dispatchEvent( new PointerEvent( type, { pointerId: 7, pointerType: 'touch', isPrimary: true, clientX: x, clientY: y, screenX: x, screenY: y, button: type === 'pointermove' ? - 1 : 0, buttons: type === 'pointerup' ? 0 : 1, bubbles: true, cancelable: true, composed: true, width: 20, height: 20, pressure: type === 'pointerup' ? 0 : 0.5 } ) );
  const box = () => V().canvas.getBoundingClientRect();
  // back and forth for so long, at most so many px a second
  const drag = async ( ms, speed, { down = null, still = 0 } = {} ) => {
    const b = box(), x0 = b.left + b.width / 2, y0 = b.top + b.height * 0.55, A = b.width * 0.3, w = speed / A;
    send( 'pointerdown', x0, y0 );
    down?.();
    if ( still ) await wait( still );
    const t0 = now();
    await new Promise( ( ok ) => { const go = () => { const t = ( now() - t0 ) / 1000; if ( t * 1000 > ms ) return ok(); send( 'pointermove', x0 + A * Math.sin( w * t ), y0 ); requestAnimationFrame( go ); }; requestAnimationFrame( go ); } );
    const t1 = now();
    send( 'pointerup', x0 + A * Math.sin( w * ( t1 - t0 ) / 1000 ), y0 );
    return [ t0, t1 ];
  };
  // places where a tap hits a part, one for each, spread over the picture
  const spots = ( n ) => {
    const v = V(), b = box(), found = new Map();
    for ( let y = b.top + b.height * 0.16; y < b.bottom - b.height * 0.16; y += 31 ) for ( let x = b.left + b.width * 0.2; x < b.right - b.width * 0.2; x += 29 ) { const id = v.pick( x, y ); if ( id && ! found.has( id ) ) found.set( id, [ x, y ] ); }
    const all = [ ...found ], out = [];
    for ( let i = 0; i < n && all.length; i ++ ) out.push( all[ Math.floor( ( i + 0.5 ) * all.length / n ) ] );
    return out;
  };

  // ---- looking inside
  // Every call to the chip, and with methods every function of the app's own objects: how often, and how long by itself (without what it calls).
  // each: after every drawing and every upload the page waits until the browser's other side has taken it (in Safari the chip is served by a process of its
  // own), so that a program that is built at its first drawing shows up there. end( n ): ms a picture, over n pictures; the longest calls to the chip.
  const spy = ( { each = false, methods = false } = {} ) => {
    const v = V(), gl = v.renderer.getContext(), rows = new Map(), calls = [], undo = [], stack = [], names = new Map(), places = new Map( [ [ null, 'canvas' ] ] ), t0 = now(), ask = gl.getError.bind( gl );
    let prog = '-', place = 'canvas';
    const nameOf = ( x ) => { if ( ! names.has( x ) ) names.set( x, ( v.renderer.info.programs.find( ( q ) => q.program === x )?.name || 'program' ) + '#' + names.size ); return names.get( x ); };
    const note = ( label, own, all ) => { let r = rows.get( label ); if ( ! r ) rows.set( label, r = { n: 0, own: 0, most: 0 } ); r.n ++; r.own += own; if ( all > r.most ) r.most = all; };
    const put = ( o, k, f ) => { const had = Object.getOwnPropertyDescriptor( o, k ); try { Object.defineProperty( o, k, { value: f, configurable: true, writable: true, enumerable: !! had?.enumerable } ); undo.push( () => ( had ? Object.defineProperty( o, k, had ) : delete o[ k ] ) ); } catch ( e ) { /* not to be had */ } };
    const timed = ( f, label, chip = '' ) => function () {
      if ( chip === 'useProgram' ) prog = arguments[ 0 ]; else if ( chip === 'bindFramebuffer' ) place = arguments[ 1 ];
      const a = now(); stack.push( 0 );
      try { return f.apply( this, arguments ); } finally {
        if ( each && /^(draw|multiDraw|clear$|blit|buffer|tex|copy|generate|framebuffer|renderbuffer|link)/.test( chip ) ) ask();
        const ms = now() - a, inner = stack.pop();
        if ( stack.length ) stack[ stack.length - 1 ] += ms;
        note( label, ms - inner, ms );
        if ( chip && ms > 1.5 ) { if ( ! places.has( place ) ) places.set( place, 'memory' + places.size ); calls.push( [ r1( a - t0 ), chip, /^(draw|multi)/.test( chip ) ? nameOf( prog ) : '', places.get( place ), r1( ms ) ] ); }
      }
    };
    for ( const k in gl ) if ( typeof gl[ k ] === 'function' ) put( gl, k, timed( gl[ k ], 'gl.' + k, k ) );
    const ext = gl.getExtension( 'WEBGL_multi_draw' );
    if ( ext ) for ( const k in ext ) if ( typeof ext[ k ] === 'function' ) put( ext, k, timed( ext[ k ], 'gl.' + k, k ) );
    if ( methods ) {
      const own = ( o ) => o && typeof o === 'object' && ! o.isObject3D && ! o.isMaterial && ! o.isTexture && ! o.isBufferGeometry && ! o.isVector3 && ! ( o instanceof Node ) && ! ArrayBuffer.isView( o ) && ! ( 'length' in o )
        && ! [ 'Object', 'Map', 'Set', 'WeakMap', 'Promise', 'Worker', 'Matrix4', 'Vector2', 'Vector4', 'Color', 'Quaternion', 'Box3', 'Sphere', 'Raycaster', 'WebGL2RenderingContext', 'ResizeObserver' ].includes( o.constructor?.name || 'Object' );
      const objects = new Set( [ v, v.renderer ] );
      for ( const o of [ v, v.together, v.controls ] ) if ( o ) for ( const k of Object.keys( o ) ) { let x = null; try { x = o[ k ]; } catch ( e ) { /* none */ } if ( own( x ) ) objects.add( x ); }
      for ( const o of objects ) {
        const word = o.constructor?.name || '?', done = new Set( [ 'constructor' ] );
        for ( let q = o; q && q !== Object.prototype; q = Object.getPrototypeOf( q ) ) for ( const k of Object.getOwnPropertyNames( q ) ) {
          const d = Object.getOwnPropertyDescriptor( q, k );
          if ( done.has( k ) || typeof d.value !== 'function' || /^class/.test( Function.prototype.toString.call( d.value ).slice( 0, 6 ) ) || d.value.constructor !== Function || k === 'getContext' || k === 'renderNow' && o === v ) continue;
          done.add( k ); put( o, k, timed( d.value, word + '.' + k ) );
        }
      }
      for ( const [ k, l ] of Object.entries( v.listeners || {} ) ) l.forEach( ( f, i ) => put( l, i, timed( f, 'told ' + k + ' ' + i ) ) );
    }
    return { end( n = 1, most = 24 ) {
      for ( const f of undo.reverse() ) f();
      const all = [ ...rows ].map( ( [ k, r ] ) => [ k, r2( r.n / n ), r2( r.own / n ), r1( r.most ) ] ).sort( ( a, b ) => b[ 2 ] - a[ 2 ] ), sum = ( chip ) => r2( all.reduce( ( t, r ) => t + ( r[ 0 ].startsWith( 'gl.' ) === chip ? r[ 2 ] : 0 ), 0 ) );
      return { pictures: n, chip: sum( true ), page: sum( false ), rows: all.slice( 0, most ), long: calls.sort( ( a, b ) => b[ 4 ] - a[ 4 ] ).slice( 0, 14 ) };
    } };
  };

  // What a picture costs when they are made one after the other as fast as they come: ms = until the chip is through with all of them, js = until the page is. how: full = the finished
  // picture, move = one of a movement (the model turned by deg between two of them)
  const cost = async ( ratio, how, deg, about = 1200 ) => {
    const v = V(), gl = v.renderer.getContext(), G = v.together, one = new Uint8Array( 4 ), done = () => gl.readPixels( 0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, one );
    for ( let i = 0; i < 200 && v._raf; i ++ ) await wait( 10 );
    v.forcedRatio = ratio; v.setRatioNow( ratio );
    let n = 4, a = 0, b = 0, c = 0;
    const turn = ( back ) => { v.controls._rotateLeft( ( back ? - 1 : 1 ) * deg * Math.PI / 180 ); v.controls.update(); if ( G ) G.onTheMove = how === 'move'; v.renderNow(); if ( G ) G.onTheMove = false; };
    for ( const most of [ 4, 24 ] ) {   // (the first few warm the chip up, and tell how many are to be had in that time)
      n = most === 4 ? 4 : Math.max( 6, Math.min( 24, Math.round( about / Math.max( 1, ( c - a ) / n ) ) ) );
      done();
      a = now(); for ( let i = 0; i < n; i ++ ) turn( i % 12 >= 6 ); b = now(); done(); c = now();
      await wait( 60 );
    }
    return { ms: r2( ( c - a ) / n ), js: r2( ( b - a ) / n ), n, k: Math.round( ( v.lastInfo?.triangles || 0 ) / 1000 ), calls: v.lastInfo?.calls };
  };
  // (nothing else draws meanwhile)
  const alone = async ( f ) => { const v = V(), had = v.forcedRatio, ask = v.requestRender, awake = v.awake?.off; v.requestRender = () => {}; if ( v.awake ) v.awake.off = true; try { return await f(); } finally { if ( v.awake ) v.awake.off = awake; v.requestRender = ask; v.forcedRatio = had; v.controls.update(); v.requestRender(); await quiet( 20000 ); } };

  // The calls to the chip of one picture, each with the step it belongs to: up (sent to the chip), map (the outlines' map), wipe, parts, ink (the outlines), lines, other,
  // put (onto the canvas), widths (how wide each nerve and vessel is, since the fifth run); the rest only sets things. how: full = a finished picture, move = one of a turn
  const record = ( how ) => {
    const v = V(), gl = v.renderer.getContext(), P = v.picture, G = v.together, log = [], undo = [], ext = gl.getExtension( 'WEBGL_multi_draw' );
    const turn = () => { v.controls._rotateLeft( 0.004 ); v.controls.update(); G.onTheMove = how === 'move'; v.renderNow(); G.onTheMove = false; }, S = G.seen;
    if ( S ) S.moving = S.goesOn = () => {};
    turn(); turn();
    const names = new Map( v.renderer.info.programs.map( ( q ) => [ q.program, q.name ] ) ), bind = P._bind, bound = gl.bindFramebuffer;
    let to = null, prog = '';
    const kindOf = ( k ) => {
      if ( /^(texSub|texImage|bufferSub|bufferData)/.test( k ) ) return 'up';
      if ( ! P.now ) return /^(clear$|blit|invalidate|draw)/.test( k ) ? 'put' : '';   // (the picture is finished: js/picture.js end)
      const both = !! P.now.both && to === P.now.both, map = ! both && to !== P.now.all;   // (both: every part drawn once, js/once.js)
      if ( both && /^(draw(Arrays|Elements)|multiDraw)/.test( k ) ) return 'parts';
      if ( /^clearBuffer/.test( k ) ) return 'wipe';
      if ( /^(draw(Arrays|Elements)|multiDraw)/.test( k ) ) return /widths/.test( prog ) ? 'widths' : map ? 'map' : /ink/.test( prog ) ? 'ink' : /^cel/.test( prog ) ? 'parts' : /line/.test( prog ) ? 'lines' : 'other';
      return k === 'clear' ? map ? 'map' : 'wipe' : '';
    };
    const note = ( k, o, f, a ) => { log.push( { k, o, f, a: a.map( ( x ) => ArrayBuffer.isView( x ) ? x.slice() : x ), kind: kindOf( k ) } ); return f.apply( o, a ); };
    const own = ( o, k ) => { const f = o[ k ], mine = Object.prototype.hasOwnProperty.call( o, k ); o[ k ] = ( ...a ) => { if ( k === 'useProgram' ) prog = names.get( a[ 0 ] ) || ''; return note( k, o, f, a ); }; undo.push( () => { if ( mine ) o[ k ] = f; else delete o[ k ]; } ); };
    for ( const k in gl ) if ( typeof gl[ k ] === 'function' && k !== 'bindFramebuffer' && ! /^(get|is|read|finish|flush|create|delete|fence|client|check)/.test( k ) ) own( gl, k );
    for ( const k in ext ) if ( typeof ext[ k ] === 'function' ) own( ext, k );
    P._bind = ( target, x ) => { if ( target !== gl.READ_FRAMEBUFFER ) to = x; return note( 'bindFramebuffer', P, bind, [ target, x ] ); };
    gl.bindFramebuffer = ( target, x ) => P._bind( target, x || P._to );
    try { turn(); } finally { P._bind = bind; gl.bindFramebuffer = bound; undo.reverse().forEach( ( f ) => f() ); if ( S ) { delete S.moving; delete S.goesOn; } }
    return log;
  };
  // every drawing kept, one triangle each: what so many drawings cost, whatever their shapes
  const small = ( log ) => log.map( ( e ) => /^multiDrawElements/.test( e.k ) ? { ...e, a: [ e.a[ 0 ], e.a[ 1 ].map( ( n ) => Math.min( 3, n ) ), ...e.a.slice( 2 ) ] } : e.k === 'drawElements' ? { ...e, a: [ e.a[ 0 ], Math.min( 3, e.a[ 1 ] ), ...e.a.slice( 2 ) ] } : e );
  // Every run of corners cut in two: the same triangles from twice as many orders. And the first runs of each list drawn again until there are share more triangles
  const lists = ( log, f ) => log.map( ( e ) => { if ( ! /^multiDrawElements/.test( e.k ) ) return e; const [ mode, counts, from, type, starts, at, n ] = e.a, r = f( counts.slice( from, from + n ), starts.slice( at, at + n ) ); return { ...e, a: [ mode, Int32Array.from( r[ 0 ] ), 0, type, Int32Array.from( r[ 1 ] ), 0, r[ 0 ].length ] }; } );
  const halved = ( log ) => lists( log, ( c, s ) => { const C = [], S = []; c.forEach( ( n, i ) => { const a = Math.floor( n / 6 ) * 3; if ( ! a ) { C.push( n ); S.push( s[ i ] ); } else { C.push( a, n - a ); S.push( s[ i ], s[ i ] + a * 4 ); } } ); return [ C, S ]; } );
  const fuller = ( log, share ) => lists( log, ( c, s ) => { const C = [ ...c ], S = [ ...s ], most = share * c.reduce( ( a, b ) => a + b, 0 ); let n = 0; for ( let i = 0; i < c.length && n < most; i ++ ) { const k = Math.min( c[ i ], Math.floor( ( most - n ) / 3 ) * 3 ); if ( k < 3 ) break; C.push( k ); S.push( s[ i ] ); n += k; } return [ C, S ]; } );
  const runsOf = ( log ) => log.reduce( ( a, e ) => a + ( /^multiDrawElements/.test( e.k ) ? e.a[ 6 ] : 0 ), 0 );
  // given again n times; one: of every drawing one triangle only; wait: until the chip is through
  const give = ( log, n, { one = false, wait: whole = true } = {} ) => {
    const v = V(), gl = v.renderer.getContext(), P = v.picture;
    if ( one && ! log.one ) log.one = log.map( ( e ) => {
      if ( /^multiDrawElements/.test( e.k ) ) { const c = Int32Array.of( 3 ), s = Int32Array.of( e.a[ 4 ][ e.a[ 5 ] ] ); return { ...e, a: [ e.a[ 0 ], c, 0, e.a[ 3 ], s, 0, 1 ] }; }
      if ( e.k === 'drawElements' ) return { ...e, a: [ e.a[ 0 ], Math.min( 3, e.a[ 1 ] ), ...e.a.slice( 2 ) ] };
      if ( e.k === 'drawArrays' ) return { ...e, a: [ e.a[ 0 ], e.a[ 1 ], Math.min( 3, e.a[ 2 ] ) ] };
      return e;
    } );
    const list = one ? log.one : log;
    for ( let i = 0; i < n; i ++ ) for ( const e of list ) e.f.apply( e.o, e.a );
    P._bind( gl.FRAMEBUFFER, null );
    if ( whole ) gl.readPixels( 0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array( 4 ) ); else gl.flush();
  };

  const DO = {
    async facts() {
      const v = V(), gl = v.renderer.getContext(), ext = gl.getSupportedExtensions() || [];
      return { ua: navigator.userAgent, dpr: devicePixelRatio, size: [ innerWidth, innerHeight ], screen: [ screen.width, screen.height ], touch: navigator.maxTouchPoints, cores: navigator.hardwareConcurrency, alone: self.crossOriginIsolated, version: window.skullApp.version, gpu: v.gpuString(), gl: gl.getParameter( gl.VERSION ), multi: ext.includes( 'WEBGL_multi_draw' ), timer: ext.filter( ( x ) => /timer/.test( x ) ), uniforms: gl.getParameter( gl.MAX_VERTEX_UNIFORM_VECTORS ), samples: gl.getParameter( gl.MAX_SAMPLES ), canvas: [ v.canvas.width, v.canvas.height ], level: v.level, parts: v.parts.size, ratios: [ v.lowRatio, v.highRatio ], ready: r1( now() / 1000 ) };
    },
    // the screen's own beat, nothing drawn
    async idle() { const a = now(); await wait( 1500 ); return frames( a, now() ); },
    // turned by a finger, slowly, at a brisk pace, fast
    async turn() {
      const out = {};
      for ( const [ name, speed ] of [ [ 'slow', 60 ], [ 'brisk', 270 ], [ 'fast', 720 ] ] ) {
        await quiet( 20000 );
        const [ a, b ] = await drag( 4000, speed ), v = V();
        out[ name ] = { ...frames( a, b ), ratio: v.lowRatio, step: v.moveSize ? v.moveSize.turn.step : v._dyn };
        out[ name ].after = await quiet( 20000 );
      }
      return out;
    },
    // the picture at rest and on the move, at several sizes (ratio: dots a point); all: every part taken for seen
    async chip() {
      const G = V().together, out = {}, list = [ [ 'rest', 2, 'full', 0.3 ], [ 'rest15', 1.5, 'full', 0.3 ], [ 'rest1', 1, 'full', 0.3 ], [ 'rest01', 0.1, 'full', 0.3 ] ];
      if ( G ) list.push( [ 'slow', 2, 'move', 0.3 ], [ 'slow1', 1, 'move', 0.3 ], [ 'slow01', 0.1, 'move', 0.3 ], [ 'fast', 2, 'move', 4 ], [ 'fast1', 1, 'move', 4 ], [ 'fast01', 0.1, 'move', 4 ] );
      if ( G?.seen && ! G.seen.off ) list.push( [ 'slowall', 2, 'move', 0.3, true ], [ 'slowall01', 0.1, 'move', 0.3, true ] );
      await alone( async () => { for ( const [ name, ratio, how, deg, all ] of list ) {
        if ( all ) { G.seen.hidden = () => null; G.seen.moving = G.seen.goesOn = () => {}; }
        out[ name ] = await cost( ratio, how, deg );
        if ( all ) { delete G.seen.hidden; delete G.seen.moving; delete G.seen.goesOn; }
      } } );
      return out;
    },
    // What takes the chip how long: the same picture without its fine lines, without the pass that draws the outlines, without that and the map it goes by, without the parts, without the
    // smooth edges. The least of three rounds
    async passes() {
      const v = V(), P = v.picture, had = P.samples, without = ( name, on ) => {
        const mask = ( kind, keep ) => v.scene.traverse( ( o ) => { const m = [ o.material ].flat()[ 0 ]; if ( m?.name === kind ) if ( on ) { o.__mask = o.layers.mask; o.layers.mask &= keep; } else if ( o.__mask !== undefined ) { o.layers.mask = o.__mask; delete o.__mask; } } );
        if ( name === 'lines' ) mask( 'innerlines', 0 );
        if ( name === 'pass' || name === 'map' ) v._noInkPass = on;
        if ( name === 'map' ) if ( on ) v.ink.prepass = () => {}; else delete v.ink.prepass;
        if ( name === 'parts' ) mask( 'cel', ~ 1 );
        if ( name === 'smooth' ) { P.sets.splice( 0 ).forEach( ( q ) => P._free( q ) ); P.samples = on ? 0 : had; }
      }, out = {};
      await alone( async () => { for ( let round = 0; round < 3; round ++ ) for ( const [ word, how ] of [ [ 'rest', 'full' ], [ 'slow', 'move' ] ] ) for ( const name of [ 'all', 'lines', 'pass', 'map', 'parts', 'smooth' ] ) {
        without( name, true );
        let c; try { c = await cost( 2, how, 0.3, 200 ); } finally { without( name, false ); }
        const o = ( out[ word ] ||= {} )[ name ];
        out[ word ][ name ] = o && o.ms < c.ms ? o : c;
      } } );
      return out;
    },
    // where a picture's time goes on the page's side while the model turns; at taps; in a Play (there: ms altogether)
    async where() {
      const out = {};
      for ( const [ name, speed ] of [ [ 'slow', 60 ], [ 'brisk', 270 ] ] ) {
        await quiet( 20000 );
        const s = spy( { methods: true } ), n = work.length;
        await drag( 2500, speed );
        await say( 'where ' + name, s.end( work.length - n, 34 ) );
      }
      await quiet( 20000 );
      const n = work.length, s = spy( { methods: true } );
      for ( let i = 0; i < 3; i ++ ) { const here = spots( 60 ).filter( ( [ id ] ) => id !== V().selected ), [ , [ x, y ] ] = here[ Math.floor( ( i + 0.5 ) / 3 * here.length ) ]; send( 'pointerdown', x, y ); await wait( 70 ); send( 'pointerup', x, y ); await wait( 1500 ); await quiet( 20000 ); }
      await say( 'where taps', { drawn: work.length - n, ...s.end( 3, 40 ) } );
      return out;
    },
    // The first turn of a visit, the first tap, the first pictures of a Play: which calls hold the chip's side up?
    async firsts() {
      const out = {}, part = async ( name, f ) => { await quiet( 20000 ); const a = now(), n = work.length, s = spy( { each: true } ); await f(); const r = s.end( 1, 8 ); out[ name ] = { ...frames( a, now() ), drawn: work.length - n, chip: r.chip, rows: r.rows, long: r.long }; };
      await part( 'turn', () => drag( 700, 270 ) );
      await part( 'again', () => drag( 700, 270 ) );
      await part( 'tap', async () => { const here = spots( 60 ), [ , [ x, y ] ] = here[ here.length >> 1 ]; send( 'pointerdown', x, y ); await wait( 70 ); send( 'pointerup', x, y ); await wait( 1200 ); } );
      V().select( null ); await quiet( 20000 );
      window.skullApp.pickFromList( 'muscle.biceps_brachii_r' ); await quiet( 40000, 2500 );
      await part( 'play', async () => { document.getElementById( 'motion-play' )?.click(); await wait( 1500 ); } );
      V().select( null );
      return out;
    },
    // taps on parts, one after the other: held = how long the page's own work at the lift takes, first = until a picture was drawn, and the frames of the 1.5 s after it
    async tap() {
      const out = [];
      for ( let i = 0; i < 5; i ++ ) {   // (the picked part comes into view and the others make room: the places are looked for anew)
        const v = V(), here = spots( 60 ).filter( ( [ id ] ) => id !== v.selected ), [ id, [ x, y ] ] = here[ Math.floor( ( ( i * 2 + 1 ) % 5 + 0.5 ) / 5 * here.length ) ];
        send( 'pointerdown', x, y ); await wait( 70 );
        const a = now(), n = work.length;
        send( 'pointerup', x, y );
        const held = now() - a;
        while ( work.length === n && now() - a < 1500 ) await wait( 1 );
        const first = work[ n ] ? work[ n ][ 0 ] + work[ n ][ 1 ] - a : null;
        await wait( 1500 );
        out.push( { id: id.split( '.' )[ 1 ], got: ( v.selected || '' ).split( '.' )[ 1 ], held: r1( held ), first: r1( first ), ...frames( a, a + 1500 ), rest: await quiet( 30000 ) } );
      }
      const a = now(); V().select( null ); await wait( 1500 );
      out.push( { id: 'let go', ...frames( a, a + 1500 ) } );
      await quiet( 20000 );
      return out;
    },
    // a Play: from the tap on its button to the first picture that moves, and its frames
    async play() {
      const out = [];
      for ( const id of [ 'muscle.biceps_brachii_r', 'muscle.quadriceps_femoris_r', 'muscle.rectus_femoris_r' ] ) {
        if ( ! V().parts.has( id ) ) continue;
        window.skullApp.pickFromList( id );
        const ready = await quiet( 40000, 2500 ), b = document.getElementById( 'motion-play' );
        if ( ! b ) { out.push( { id, none: true } ); continue; }
        const a = now(), n = work.length;
        b.click();
        const held = now() - a;
        await wait( 4000 );
        out.push( { id: id.split( '.' )[ 1 ], ready, held: r1( held ), first: work[ n ] ? r1( work[ n ][ 0 ] + work[ n ][ 1 ] - a ) : null, ...frames( a, a + 4000 ), begin: frames( a, a + 700 ), then: frames( a + 700, a + 4000 ), ratio: V().lowRatio } );
        b.click(); await quiet( 20000 );
        const c = now(); V().select( null ); await wait( 1000 ); out.at( - 1 ).letGo = frames( c, c + 1000 ).most;
        await quiet( 20000 );
      }
      return out;
    },
    // What the chip needs for each step of a picture, without the page's own work: the calls of one picture are written down and given again many times,
    // all of them or those of one step alone. rest: the finished picture, slow: one of a slow turn. The least of three rounds, ms a picture
    async replay( brief = false ) {
      const v = V(), I = v.ink, P = v.picture, out = {}, had = P.samples, put = ( n ) => { P.sets.splice( 0 ).forEach( ( q ) => P._free( q ) ); P.samples = n; };
      const steps = {
        all: () => true, 'no put': ( k ) => k !== 'put', 'no widths': ( k ) => k !== 'widths', 'no outlines': ( k ) => k !== 'ink' && k !== 'widths', 'no map': ( k ) => k !== 'map', 'no map, no outlines': ( k ) => k !== 'map' && k !== 'ink' && k !== 'widths', 'no parts': ( k ) => k !== 'parts', 'no lines': ( k ) => k !== 'lines',
        map: ( k ) => k === 'map', parts: ( k ) => k === 'parts' || k === 'wipe', outlines: ( k ) => k === 'ink' || k === 'wipe', lines: ( k ) => k === 'lines' || k === 'wipe', put: ( k ) => k === 'put', nothing: () => false,
      };
      const few = [ 'all', 'no widths', 'no outlines', 'no map', 'one triangle each' ], all = [ ...Object.keys( steps ), 'one triangle each' ].filter( ( x ) => ! [ 'map', 'parts', 'outlines', 'lines', 'nothing' ].includes( x ) ), log0 = [ 'all', 'no widths', 'no outlines', 'no put', 'one triangle each' ];
      const measure = async ( tag, how, names = brief ? log0 : all ) => {
        const log = record( how ), rows = {};
        for ( let round = 0; round < ( quick ? 1 : 3 ); round ++ ) for ( const name of names ) {
          const list = name === 'one triangle each' ? small( log ) : name === 'runs cut in two' ? halved( log ) : name === '45 % more triangles' ? fuller( log, 0.45 ) : log.filter( ( e ) => ! e.kind || steps[ name ]( e.kind ) );
          give( list, quick ? 1 : 3 );
          let a = now(); give( list, quick ? 1 : 4 ); const n = quick ? 1 : Math.max( 4, Math.min( 60, Math.round( 160 / Math.max( 0.5, ( now() - a ) / 4 ) ) ) );
          a = now(); give( list, n ); const ms = ( now() - a ) / n;
          rows[ name ] = Math.min( rows[ name ] ?? Infinity, r2( ms ) );
          await wait( 20 );
        }
        out[ tag ] = { ...rows, runs: runsOf( log ), once: v.once?.why ?? null, k: Math.round( v.lastInfo.triangles / 1000 ), size: [ P.w, P.h ], squares: I.lastMask?.on ?? null, of: I.lastMask?.all };
        await say( 'replay ' + tag, out[ tag ] );
      };
      const at = ( ratio ) => { v.forcedRatio = ratio; v.setRatioNow( ratio ); };
      await alone( async () => {
        const near = async () => {
          const d = v.camera.position.clone().sub( v.controls.target ), was = v.camera.position.clone();
          v.camera.position.copy( v.controls.target ).addScaledVector( d, 0.35 ); v.controls.update();
          await measure( 'close, rest', 'full' ); await measure( 'close, slow', 'move' );
          if ( brief ) { for ( const r of [ 1.5, 1 ] ) { at( r ); await measure( 'close, slow, size ' + r, 'move', [ 'all', 'no outlines', 'one triangle each' ] ); } at( 2 ); }
          v.camera.position.copy( was ); v.controls.update();
        };
        at( 2 );
        await measure( 'rest', 'full' ); await measure( 'slow', 'move' );
        if ( brief ) { for ( const r of [ 1.5, 1 ] ) { at( r ); await measure( 'slow, size ' + r, 'move', [ 'all', 'no outlines', 'one triangle each' ] ); } at( 2 ); return near(); }
        for ( const n of [ 0, 2 ] ) { put( n ); await measure( 'rest, samples ' + n, 'full', few ); await measure( 'slow, samples ' + n, 'move', few ); }
        put( had );
        for ( const r of [ 1.5, 1, 0.1 ] ) { at( r ); await measure( 'rest, size ' + r, 'full', few ); await measure( 'slow, size ' + r, 'move', few ); }
        at( 2 );
        // the outlines' own shader, cut down step by step
        const mat = I.lastStrands ? I.strandMaterial : I.material, src = mat.fragmentShader, wear = ( text ) => { mat.fragmentShader = text; mat.needsUpdate = true; };
        const less = {
          'no creases': [ /idc < 0\.999 && uCrease > 0\.0/, 'false' ], 'no swell': [ 'uWobble > 0.0 && ', 'uWobble > 9.0 && ' ],
          'one read': [ /void main\(\) \{[^]*$/, 'void main() { vec4 c = textureLod( tId, gl_FragCoord.xy * uTexel, 0.0 ); if ( c.r > - 1.0 ) discard; gl_FragColor = c; }' ],
          'no read': [ /void main\(\) \{[^]*$/, 'void main() { gl_FragColor = vec4( 0.0 ); }' ],
        };
        try {
          for ( const [ name, [ a, b ] ] of Object.entries( less ) ) { const text = src.replace( a, () => b ); if ( text === src ) { await say( 'replay', name + ': does not fit' ); continue; } wear( text ); await measure( 'slow, outlines ' + name, 'move', [ 'all', 'outlines' ] ); }
          if ( I.lastStrands ) { I.strandLines = false; wear( src ); await measure( 'slow, outlines no widths', 'move', [ 'all', 'outlines' ] ); I.strandLines = true; wear( I.material.fragmentShader ); await measure( 'slow, outlines without strands', 'move', [ 'all', 'outlines' ] ); }
        } finally { I.strandLines = true; wear( src ); }
        I.masked = false; await measure( 'slow, outlines on every dot', 'move', [ 'all', 'outlines' ] ); I.masked = true;
        await near();
      } );
      return 'through';
    },
    async short() { return DO.replay( true ); },
    // What the outlines cost by the way their shaders are written (inks.json: their texts in several stages), and what is left of a picture when less and
    // less of it is drawn: all on the same picture, one after the other, round by round. Each: the least and the middle round, ms a picture
    async inks() {
      const v = V(), I = v.ink, base = I.strandMaterial, wide = I._wide, wideBase = wide.material, texts = { now: {}, ...await ( await fetch( new URL( 'tests/mac/inks.json', location.href ) ) ).json() }, rounds = quick ? 1 : 7;
      const old = { uThin: { value: 0.25 }, uLight2: { value: I._light } }, wear = ( m, text ) => { if ( ! text ) return m; const c = m.clone(); c.uniforms = { ...m.uniforms, ...old }; c.fragmentShader = text; return c; };
      const mats = Object.entries( texts ).map( ( [ name, t ] ) => [ name, wear( base, t.ink ), wear( wideBase, t.wide ) ] );
      const measure = async ( tag, how ) => {
        const logs = {};
        try { for ( const [ name, a, b ] of mats ) { I.strandMaterial = a; wide.material = b; logs[ name ] = record( how ); } } finally { I.strandMaterial = base; wide.material = wideBase; }
        const log = logs.now, without = ( ...not ) => log.filter( ( e ) => ! not.includes( e.kind ) ), bad = v.renderer.getContext().getError();
        Object.assign( logs, {
          'no widths': without( 'widths' ), 'no outlines': without( 'widths', 'ink' ), 'no lines': without( 'lines' ), 'no outlines, no lines': without( 'widths', 'ink', 'lines', 'other' ), 'no outlines, no lines, no put': without( 'widths', 'ink', 'lines', 'other', 'put' ),
        } );
        for ( const k of [ 'no outlines', 'no outlines, no lines', 'no outlines, no lines, no put' ] ) logs[ 'one triangle each, ' + k ] = small( logs[ k ] );
        const names = Object.keys( logs ), rows = Object.fromEntries( names.map( ( k ) => [ k, [] ] ) );
        for ( let round = 0; round < rounds; round ++ ) for ( let i = 0; i < names.length; i ++ ) {
          const name = names[ ( i + round * 5 ) % names.length ], list = logs[ name ];
          give( list, quick ? 1 : 3 );
          let a = now(); give( list, quick ? 1 : 4 ); const n = quick ? 1 : Math.max( 4, Math.min( 40, Math.round( 110 / Math.max( 0.5, ( now() - a ) / 4 ) ) ) );
          a = now(); give( list, n ); rows[ name ].push( ( now() - a ) / n );
          await wait( 10 );
        }
        await say( 'inks ' + tag, { rows: Object.fromEntries( names.map( ( k ) => { const r = rows[ k ].sort( ( x, y ) => x - y ); return [ k, [ r2( r[ 0 ] ), r2( r[ r.length >> 1 ] ) ] ]; } ) ), once: v.once.why, size: [ v.picture.w, v.picture.h ], squares: I.lastMask?.on ?? null, bad, failed: I.failed } );
      };
      const at = ( ratio ) => { v.forcedRatio = ratio; v.setRatioNow( ratio ); };
      await alone( async () => {
        at( 2 ); await measure( 'slow', 'move' );
        const d = v.camera.position.clone().sub( v.controls.target ), was = v.camera.position.clone();
        v.camera.position.copy( v.controls.target ).addScaledVector( d, 0.35 ); v.controls.update();
        await measure( 'close, slow', 'move' ); await measure( 'close, rest', 'full' );
        at( 1 ); await measure( 'close, slow, size 1', 'move' ); at( 2 );
        v.camera.position.copy( was ); v.controls.update();
      } );
      return 'through';
    },
    // The new way of drawing a movement (js/once.js) beside the old one, dot by dot, on this chip: several moments, and a few pictures of them.
    // (tests/ipad/moving_fn.mjs onceSame draws both; off: dots that differ, plain: by more than 8 of 255)
    async same() {
      const { onceSame } = await import( new URL( 'tests/ipad/moving_fn.mjs', location.href ).href ), v = V(), gl = v.renderer.getContext(), had = v.forcedRatio;
      const still = async () => { await quiet( 60000, 1500 ); for ( let i = 0; i < 300 && ( v.ahead.left.length || ! v.once.next() ); i ++ ) await wait( 100 ); v.forcedRatio = 2; v.setRatioNow( 2 ); };
      const look = async ( what ) => { await still(); const r = onceSame(); await say( 'same ' + what, { size: [ gl.drawingBufferWidth, gl.drawingBufferHeight ], ...r } ); };
      // a picture of the canvas, whole or a piece of it as it is ( from the middle, in parts of the canvas ), small enough to be told
      const shot = async ( name, how, piece = null, W = 480, H = 640 ) => {
        await still(); const ask = v.requestRender; v.requestRender = () => {}; if ( v._raf ) { cancelAnimationFrame( v._raf ); v._raf = 0; }
        const w = gl.drawingBufferWidth, h = gl.drawingBufferHeight, d = new Uint8ClampedArray( w * h * 4 ), n = v.once.times;
        v.together.onTheMove = how === 'move'; v.renderNow(); v.together.onTheMove = false;
        gl.readPixels( 0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, d ); v.requestRender = ask; v.requestRender();
        const c = document.createElement( 'canvas' ), o = document.createElement( 'canvas' ), x = o.getContext( '2d' ); c.width = w; c.height = h; o.width = W; o.height = H;
        c.getContext( '2d' ).putImageData( new ImageData( d, w, h ), 0, 0 );
        x.fillStyle = '#f4efe6'; x.fillRect( 0, 0, W, H ); x.translate( 0, H ); x.scale( 1, - 1 ); x.imageSmoothingQuality = 'high';
        if ( piece ) x.drawImage( c, Math.round( w * ( 0.5 + piece[ 0 ] ) - W / 2 ), Math.round( h * ( 0.5 - piece[ 1 ] ) - H / 2 ), W, H, 0, 0, W, H ); else x.drawImage( c, 0, 0, W, H );
        let q = 0.8, text; do { text = o.toDataURL( 'image/jpeg', q ).split( ',' )[ 1 ]; q -= 0.07; } while ( text.length > 35800 && q > 0.1 );
        await fetch( '/__pic?name=' + name, { method: 'POST', body: text } );
        await say( 'picture ' + name, { once: v.once.times > n, why: v.once.why, long: text.length, quality: r2( q + 0.07 ) } );
      };
      const pics = q.get( 'pics' ) !== '0', pick = async ( id ) => { window.skullApp.pickFromList( id ); await quiet( 40000, 2500 ); };
      await look( 'nothing picked' );
      if ( pics ) { await shot( 'whole', 'move' ); await shot( 'piece-move', 'move', [ 0.09, - 0.2 ] ); await shot( 'piece-rest', 'full', [ 0.09, - 0.2 ] ); }
      await DO.zoom(); await look( 'close' ); if ( pics ) await shot( 'close', 'move' );
      await pick( 'muscle.biceps_brachii_r' ); await look( 'a muscle picked' );
      const b = document.getElementById( 'motion-play' ); b?.click(); await wait( 2000 );
      { const r = onceSame(); await say( 'same in a Play', { poses: !! v._motionPoses, ...r } ); }
      b?.click(); await quiet( 20000 );
      v.keepOnly( [ 'muscle.biceps_brachii_r' ] ); v.setRestPale( true ); await wait( 800 ); await look( 'only this, the others faded' );
      v.setRestPale( false ); v.showAll(); v.select( null ); v.forcedRatio = had;
      return { once: v.once.facts() };
    },
    // where the page's own time goes in a Play, and at the first tap of a visit
    async whereplay() {
      for ( const id of [ 'muscle.quadriceps_femoris_r', 'muscle.biceps_brachii_r' ] ) {
        window.skullApp.pickFromList( id ); await quiet( 40000, 2500 );
        const b = document.getElementById( 'motion-play' ); if ( ! b ) { await say( 'where play', id + ' has none' ); continue; }
        b.click(); await wait( 1500 );
        const n = work.length, s = spy( { methods: true } ); await wait( 2500 ); await say( 'where play ' + id.split( '.' )[ 1 ], { poses: !! V()._motionPoses, ...s.end( work.length - n, 44 ) } );
        b.click(); await quiet( 20000 );
      }
      V().select( null ); await quiet( 20000 );
      return 'through';
    },
    async wherefirst() {
      const here = spots( 60 ), [ id, [ x, y ] ] = here[ here.length >> 1 ], s = spy( { methods: true } );
      send( 'pointerdown', x, y ); await wait( 70 ); const a = now(); send( 'pointerup', x, y ); const held = now() - a; await wait( 1300 );
      const r = s.end( 1, 44 ); await quiet( 20000 );
      return { id, held: r1( held ), ...frames( a, a + 1300 ), ...r };
    },
    // the first half minute of a visit: when each program was made that the chip gets ahead (js/ahead.js), and which frames came late. pace=150: one is asked for every 150 ms
    async opening() {
      const v = V(), A = v.ahead, rows = [], t0 = now(), pace = + q.get( 'pace' ); let had = A.done.length, ready = null;
      if ( pace ) { A._soon = function () { clearTimeout( this.timer ); if ( ! this.left.length && ! this._still() ) return; this.timer = setTimeout( () => { if ( ! v.moving && ! v._fingers.size && ! document.hidden ) v.requestRender(); this._soon(); }, pace ); }; A._soon(); }
      const first = beat.length;
      while ( now() - t0 < 30000 && ( A.left.length || ready === null || now() - ready < 1500 ) ) {
        await new Promise( requestAnimationFrame );
        if ( A.done.length > had ) { had = A.done.length; rows.push( r1( ( now() - t0 ) / 1000 ) ); }
        if ( ready === null && v.once?.next() ) ready = now();
      }
      const gaps = []; for ( let i = first + 1; i < beat.length; i ++ ) if ( beat[ i ] - beat[ i - 1 ] > 22 ) gaps.push( [ r1( ( beat[ i ] - t0 ) / 1000 ), Math.round( beat[ i ] - beat[ i - 1 ] ) ] );
      return { pace, loaded: r1( t0 / 1000 ), programs: A.done.length, last: rows.at( - 1 ), ready: ready && r1( ( ready - t0 ) / 1000 ), gaps: gaps.slice( 0, 60 ), more: Math.max( 0, gaps.length - 60 ) };
    },
    // How long the first moment of a turn holds up after the model has stood still for so long, and what helps: the longest pause between two frames, and the first frames
    async wake() {
      const v = V(), out = {}, had = v.awake?.off;
      const kinds = {
        'after 2 s': [ 2000 ], 'after 4 s': [ 4000 ], 'after 15 s': [ 15000 ], 'after 15 s, finger lies 50 ms': [ 15000, { still: 50 } ],
      };
      for ( let round = 0; round < ( quick ? 1 : 3 ); round ++ ) for ( const off of v.awake ? [ true, false ] : [ true ] ) for ( const [ name, [ T, how ] ] of Object.entries( kinds ) ) {
        if ( round > 1 && T > 9000 ) continue;
        if ( v.awake ) v.awake.off = off;
        v.requestRender();
        await quiet( 20000, 400 );
        await wait( quick ? T / 20 : T );
        const [ a ] = await drag( 450, 270, how );
        const f = beat.filter( ( x ) => x >= a - 20 ), d = f.slice( 1 ).map( ( x, i ) => Math.round( x - f[ i ] ) );
        const o = out[ ( off ? 'left alone, ' : 'kept at hand, ' ) + name ] ||= { most: [], first: [] };
        o.most.push( Math.max( ...d ) ); o.first.push( d.slice( 0, 8 ).join( ' ' ) );
      }
      if ( v.awake ) { v.awake.off = had; out.facts = v.awake.facts(); }
      return out;
    },
    // the same turns close by, where a nerve or a vessel is wide on screen
    async nearturn() { const z = await DO.zoom(); return { zoom: z, ...await DO.turn() }; },
    // the app's own timing of itself (js/selftime.js), if the address asks for it
    async self() { for ( let i = 0; i < 600; i ++ ) { const t = localStorage.getItem( 'skull.selftime' ); if ( t && ! localStorage.getItem( 'skull.selftime.run' ) ) return JSON.parse( t ); await wait( 100 ); } return localStorage.getItem( 'skull.selftime' ) || 'none'; },
    // what lies hidden, once the app knows
    async seen() { const S = V().together?.seen; if ( ! S ) return null; for ( let i = 0; i < 200 && ! S.fresh; i ++ ) await wait( 50 ); return S.facts?.(); },
    async mem() { return { heap: null }; },   // (the server adds what the browser's processes hold)
    async zoom() {
      const v = V(), d = v.camera.position.clone().sub( v.controls.target );
      v.camera.position.copy( v.controls.target ).addScaledVector( d, 0.45 ); v.controls.update(); v.requestRender( true );
      return { rest: await quiet( 60000, 3000 ), level: v.level, set: v._set?.name || null };
    },
  };

  say( 'open', { at: location.search.slice( 0, 60 ) } );
  for ( let i = 0; i < 1800 && ! ( V() && document.getElementById( 'loading' )?.hidden ); i ++ ) await wait( 100 );
  if ( ! V() ) { await say( 'done', 'the app never came' ); return; }
  watch();
  if ( load > 1 ) heavier();
  if ( steps[ 0 ] !== 'opening' ) await say( 'ready', { quiet: await quiet( 120000, 2500 ), level: V().level } );   // (that step begins as soon as the app is there)
  for ( const s of steps ) {
    try { await say( s, await DO[ s ]() ); } catch ( e ) { await say( s, 'failed: ' + ( e.stack || e ) ); }
  }
  await say( 'done', { s: r1( now() / 1000 ) } );
} )();
