// What stays as it is while a muscle plays (check playsolid). The person, 2026-12-22, on 10.1.0: "Some of the tendons disappear
// when the animation play loke the achilles heel", "Some animations ghost adjacent muscles", "Even the muscles that are affected".
// Both functions run inside the page.

// Every Play of the view, muscles (the right one of a pair) and groups, one after the other, each from where the one before left
// the eye: what it makes see-through, and which of that never may be (bad): a muscle that works, is stretched or is pulled along,
// a tendon that is a part of its own, a bone that moves or that the muscle is fastened to; nor what hides little of the muscle, nor
// anything when the muscle can be seen. pale: the tendons in the picture, as it is drawn, that are lost when something goes
// see-through (all tendons are turned green and the picture taken with and without it). gone: what "Show only affected muscles"
// takes away of those that take part. tendonsOf: { muscle: [tendons that are parts of their own and belong to it] }, known here
// besides those the app's own data names.
export async function everyPlay( tendonsOf = {} ) {
  const app = window.skullApp, v = app.viewer, r = v.renderer, g = r.getContext(), wait = ( ms ) => new Promise( ( f ) => setTimeout( f, ms ) );
  const map = JSON.parse( document.querySelector( 'script[type=importmap]' ).textContent ).imports, get = ( f ) => import( new URL( map[ './js/' + f ] || './js/' + f, location.href ).href );
  const { MuscleMotion } = await get( 'muscle_motion.js' ), { readJson } = await get( 'joined.js' ), { look } = await get( 'play_view.js' );
  const data = await readJson( app.section.motionsUrl ), Vec = v.camera.position.constructor, out = { plays: 0, through: [], bad: [], pale: [], gone: [] };
  const allTendon = ( id ) => { const a = v.parts.get( id )?.mesh?.geometry.getAttribute( 'color' ); if ( a?.itemSize !== 4 ) return false; let n = 0; for ( let i = 0; i < a.count; i ++ ) if ( a.getW( i ) > 0.5 ) n ++; return n < 0.05 * a.count; };
  const muscles = Object.keys( data.muscles ).filter( ( id ) => v.parts.has( id ) && ! ( id.endsWith( '_l' ) && v.parts.has( id.replace( /_l$/, '_r' ) ) ) );
  // the points of the picture that show a tendon: those that change when every tendon is turned green
  const tones = [ ...v.parts.values() ].flatMap( ( p ) => [ p.mat.uniforms.uTendonCol, p.mat.uniforms.uTendonShade ] ).map( ( u ) => [ u, u.value.getHex() ] );
  const tendons = () => {
    const ratio = r.getPixelRatio(); r.setPixelRatio( 1 );
    const w = g.drawingBufferWidth, h = g.drawingBufferHeight, shot = () => { if ( v.together ) v.together.stale = true; v.renderNow(); const a = new Uint8Array( w * h * 4 ); g.readPixels( 0, 0, w, h, g.RGBA, g.UNSIGNED_BYTE, a ); return a; };   // (stale: the colours are changed here behind the page's back)
    const a = shot(); for ( const [ u ] of tones ) u.value.set( '#00c000' );
    const b = shot(); for ( const [ u, was ] of tones ) u.value.setHex( was );
    if ( v.together ) v.together.stale = true;
    r.setPixelRatio( ratio );
    const on = new Uint8Array( w * h ); for ( let i = 0; i < on.length; i ++ ) on[ i ] = Math.abs( a[ 4 * i ] - b[ 4 * i ] ) + Math.abs( a[ 4 * i + 1 ] - b[ 4 * i + 1 ] ) + Math.abs( a[ 4 * i + 2 ] - b[ 4 * i + 2 ] ) > 60;
    return on;
  };
  const jobs = [ ...muscles.map( ( id ) => [ id, [ id ], null ] ), ...Object.entries( data.plays || {} ).map( ( [ g, p ] ) => [ g, p.acting.filter( ( id ) => v.parts.has( id ) ), p ] ) ];
  const spread = v.spreadOnSelect;
  v.suspended = true; v.spreadOnSelect = false;   // (nothing is drawn but the pictures taken here, and nothing spread at a pick)
  for ( const [ id, ids, group ] of jobs ) {
    if ( group ) app.openGroupCard( id ); else app.pickFromList( id );
    await wait( 60 );
    const button = () => document.getElementById( 'motion-play' );
    if ( ! button() ) continue;
    button().click(); await wait( 30 );
    const m = new MuscleMotion( v, data, ids, group ), own = [ ...m.acting ], through = [ ...v.seeThrough || [] ], takes = new Set( [ ...m.affected, ...tendonsOf[ id ] || [] ] );
    const holds = new Set( [ ...m.motions.flatMap( ( x ) => m.moving( x ) ), ...own.flatMap( ( x ) => data.fastened?.[ x ] || [] ) ] );
    // (what this Play has made see-through counts as in front; the layers one looks through already do not)
    const seen = look( v, own, new Vec( ...v._eyeDir() ), ( k, p ) => p.mesh?.visible && ! p.away ), share = seen.n ? seen.free / seen.n : 1;
    out.plays ++;
    if ( through.length ) out.through.push( id + ' (' + Math.round( 100 * share ) + ' % shows): ' + through.map( ( k ) => k + ' ' + Math.round( 100 * ( seen.hides.get( k )?.length || 0 ) / seen.n ) ).join( ', ' ) );
    for ( const k of through ) {
      const why = own.includes( k ) ? 'it plays' : takes.has( k ) ? 'it takes part' : allTendon( k ) ? 'a tendon' : holds.has( k ) ? 'its bone' : ( seen.red.get( k )?.length || 0 ) < 0.2 * seen.n ? 'it hides little' : share > 0.35 ? 'the muscle can be seen' : '';
      if ( why ) out.bad.push( id + ': ' + k + ' (' + why + ')' );
    }
    if ( through.length ) {
      if ( v.tween ) v.flyTo( v.tween.b, 0 );
      v.setSeeThrough( null ); const rest = tendons();
      v.setSeeThrough( new Set( through ) ); const now = tendons();
      let n = 0, lost = 0; rest.forEach( ( on, i ) => { if ( on ) { n ++; if ( ! now[ i ] ) lost ++; } } );
      if ( lost > 0.02 * n ) out.pale.push( id + ': ' + lost + ' of ' + n );
    }
    // "Show only affected muscles": all that take part stay, with their tendons
    const only = document.getElementById( 'motion-only' );
    only.click(); await wait( 20 );
    for ( const k of takes ) if ( ! v.parts.get( k )?.hidden && ! v.parts.get( k )?.mesh?.visible ) out.gone.push( id + ': ' + k );
    document.getElementById( 'motion-only' ).click(); await wait( 10 );
    if ( v.parts.has( id ) || group ) button()?.click();
  }
  v.suspended = false; v.spreadOnSelect = spread; v.select( null );
  return out;
}

// How well a tendon is seen at rest and during a Play, from the same place: how much the picture changes (all its points added
// up) when the tendon's own pale colour is turned green. id: the muscle whose Play it is; tendons: the parts looked at; from:
// the side they are looked at from, one of the view buttons (none: as the Play opens). off: the tendons are taken off as soon as it
// plays, to see that this is noticed. null: the muscle has no Play, or it did not start.
export async function tendonsSeen( { id, tendons, from, off = false } ) {
  const app = window.skullApp, v = app.viewer, r = v.renderer, g = r.getContext(), wait = ( ms ) => new Promise( ( f ) => setTimeout( f, ms ) );
  const set = async ( t ) => { const e = document.getElementById( 'motion-range' ); e.value = String( t ); e.dispatchEvent( new Event( 'input' ) ); await wait( 60 ); };
  const still = async () => { for ( let i = 0, n = 0; i < 100 && n < 3; i ++ ) { await wait( 100 ); n = ! v.tween && ! v._ap?.anim && ! v._offT && ! v._planJob && ! v._turn && ! v.apartPending && ! v._pulse ? n + 1 : 0; } };
  app.pickFromList( id ); await still();
  const button = () => document.getElementById( 'motion-play' );
  if ( ! button() ) return null;
  // (stopped once it runs: the spread goes home and the movement is made ready first, how long that takes is up to the machine)
  const bar = () => Number( document.getElementById( 'motion-range' )?.value );
  button().click();
  for ( let i = 0; i < 300 && ! bar(); i ++ ) await wait( 50 );
  if ( ! bar() ) return null;
  button().click(); await still();
  if ( from ) { document.querySelector( '#views [data-view="' + from + '"]' ).click(); await wait( 300 ); await still(); }
  const ratio = r.getPixelRatio(); r.setPixelRatio( 1 );   // (a point of the picture to a CSS pixel)
  const w = g.drawingBufferWidth, h = g.drawingBufferHeight;
  const shot = () => { if ( v.together ) v.together.stale = true; v.renderNow(); const a = new Uint8Array( w * h * 4 ); g.readPixels( 0, 0, w, h, g.RGBA, g.UNSIGNED_BYTE, a ); return a; };   // (stale: the colours are changed here behind the page's back)
  const weight = ( k ) => {
    const u = v.parts.get( k ).mat.uniforms, pale = [ u.uTendonCol, u.uTendonShade ], was = pale.map( ( x ) => x.value.getHex() ), a = shot();
    for ( const x of pale ) x.value.set( '#00c000' );
    const b = shot(); pale.forEach( ( x, i ) => x.value.setHex( was[ i ] ) );
    // (said, as every change of a colour is in the app. Left unsaid, a picture that the page drew by itself just then kept the pale
    // colour for the green one, and all that was measured after it was 0: 2026-12-28, on a busy machine, now and then)
    if ( v.together ) v.together.stale = true;
    let n = 0; for ( let i = 0; i < a.length; i ++ ) n += Math.abs( a[ i ] - b[ i ] );
    return Math.round( n / 100 );
  };
  const out = {}, through = v.seeThrough;
  v.setSeeThrough( null ); await set( 0 ); v.setSeeThrough( null );
  for ( const k of tendons ) out[ k ] = { rest: weight( k ), play: [] };
  v.setSeeThrough( through );
  if ( off ) v.setPartsHidden( tendons, true );
  for ( const t of [ 0, 0.5, 1 ] ) { await set( t ); for ( const k of tendons ) out[ k ].play.push( weight( k ) ); }
  if ( off ) v.setPartsHidden( tendons, false );
  r.setPixelRatio( ratio ); await set( 0.5 ); v.requestRender();
  return { through: [ ...through || [] ], tendons: out };
}
