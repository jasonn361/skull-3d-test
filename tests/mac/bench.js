// Put into the app's page by serve.mjs (?bench=...): the app is used as a finger would use it, times itself, and tells the server.
// It knows only what every version since 11.0 has, so that an old version and a new one can be measured the same way.
( async () => {
  const q = new URLSearchParams( location.search ), tag = q.get( 'tag' ) || '?', steps = ( q.get( 'bench' ) || 'facts' ).split( ',' );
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
  const drag = async ( ms, speed ) => {
    const b = box(), x0 = b.left + b.width / 2, y0 = b.top + b.height * 0.55, A = b.width * 0.3, w = speed / A;
    send( 'pointerdown', x0, y0 );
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
    // What a picture costs when they are made one after the other as fast as they come: ms = until the chip is through with all of them, js = until the page
    // is. ratio: dots a point; how: full = the finished picture, move = one of a movement (the model turned by deg between two of them); all: every part taken for seen
    async chip() {
      const v = V(), gl = v.renderer.getContext(), G = v.together, one = new Uint8Array( 4 ), out = {}, had = v.forcedRatio, ask = v.requestRender;
      const done = () => gl.readPixels( 0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, one );
      const list = [ [ 'rest', 2, 'full', 0.3 ], [ 'rest15', 1.5, 'full', 0.3 ], [ 'rest1', 1, 'full', 0.3 ], [ 'rest01', 0.1, 'full', 0.3 ] ];
      if ( G ) list.push( [ 'slow', 2, 'move', 0.3 ], [ 'slow1', 1, 'move', 0.3 ], [ 'slow01', 0.1, 'move', 0.3 ], [ 'fast', 2, 'move', 4 ], [ 'fast1', 1, 'move', 4 ], [ 'fast01', 0.1, 'move', 4 ] );
      if ( G?.seen && ! G.seen.off ) list.push( [ 'slowall', 2, 'move', 0.3, true ], [ 'slowall01', 0.1, 'move', 0.3, true ] );
      v.requestRender = () => {};
      try {
        for ( const [ name, ratio, how, deg, all ] of list ) {
          for ( let i = 0; i < 200 && v._raf; i ++ ) await wait( 10 );
          v.forcedRatio = ratio; v.setRatioNow( ratio );
          if ( all ) { G.seen.hidden = () => null; G.seen.moving = G.seen.goesOn = () => {}; }
          let n = 4, a = 0, b = 0, c = 0;
          const turn = ( back ) => { v.controls._rotateLeft( ( back ? - 1 : 1 ) * deg * Math.PI / 180 ); v.controls.update(); if ( G ) G.onTheMove = how === 'move'; v.renderNow(); if ( G ) G.onTheMove = false; };
          for ( const most of [ 4, 24 ] ) {   // (the first few warm the chip up, and tell how many are to be had in a second)
            n = most === 4 ? 4 : Math.max( 6, Math.min( 24, Math.round( 1200 / Math.max( 1, ( c - a ) / n ) ) ) );
            done();
            a = now(); for ( let i = 0; i < n; i ++ ) turn( i % 12 >= 6 ); b = now(); done(); c = now();
            await wait( 60 );
          }
          out[ name ] = { ms: r2( ( c - a ) / n ), js: r2( ( b - a ) / n ), n, k: Math.round( ( v.lastInfo?.triangles || 0 ) / 1000 ), calls: v.lastInfo?.calls };
          if ( all ) { delete G.seen.hidden; delete G.seen.moving; delete G.seen.goesOn; }
        }
      } finally { v.requestRender = ask; v.forcedRatio = had; v.controls.update(); v.requestRender(); }
      await quiet( 20000 );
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
  await say( 'ready', { quiet: await quiet( 120000, 2500 ), level: V().level } );
  for ( const s of steps ) {
    try { await say( s, await DO[ s ]() ); } catch ( e ) { await say( s, 'failed: ' + ( e.stack || e ) ); }
  }
  await say( 'done', { s: r1( now() / 1000 ) } );
} )();
