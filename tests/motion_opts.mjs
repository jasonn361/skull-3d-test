// Shared options of the motion checks (motion_attach, motion_visible, motion_clip, layers_move). They read shapes and
// matrices, never pixels, so once the model is in nothing more is drawn: in software drawing (the cloud) the pictures
// took most of the time. DRAW=1 draws them all the same.
// PART=1/3 takes every third muscle, starting with the first: one check can run as three processes at once.
export const noDraw = ( p ) => process.env.DRAW ? null : p.evaluate( () => { window.skullApp.viewer.renderer.render = () => {}; } );
const [ k, n ] = ( process.env.PART || '1/1' ).split( '/' ).map( Number );
if ( ! ( n >= 1 && k >= 1 && k <= n ) ) throw new Error( 'PART must be like 1/3, not ' + process.env.PART );
// AT=0.5 holds every movement halfway instead of at its end: what one watches is the way there.
export const at = Number( process.env.AT ?? 1 );
if ( ! ( at > 0 && at <= 1 ) ) throw new Error( 'AT must lie between 0 and 1, not ' + process.env.AT );
export const part = [ k, n ];
// They read where each point is as the engine (js/muscle_motion.js) puts it, so the engine has to do every frame: in the app the
// graphics chip puts a Play together from places worked out ahead (js/play_ahead.js; iPad check "playchip" holds it to the engine's).
export const byEngine = ( url ) => { const u = new URL( url ); if ( ! u.searchParams.has( 'poses' ) ) u.searchParams.set( 'poses', process.env.POSES ? '1' : '0' ); return u.href; };
// POSES=1: the points as the graphics chip shows them instead, out of the poses round this moment. To be asked once the movement stands where
// it is wanted: it waits until its poses are worked out, puts it there again from them, and brings the points to the page. How many
// parts it has bent so, 0: the engine did it. (motion: the one that plays, js/muscle_motion.js)
export const POSES = !! process.env.POSES;
export const fromPoses = ( p ) => POSES ? p.evaluate( async () => {
  const v = window.skullApp.viewer, a = v.motionAhead, t0 = performance.now();
  if ( ! a.m && window.__mm?.plan.size ) a.take( 'held', window.__mm );   // (a joint's movement held by the test itself, js/joint_motion.js hold; __mm: the motion set last)
  while ( a.m && ! a.done && performance.now() - t0 < 60000 ) await new Promise( ( ok ) => setTimeout( ok, 20 ) );
  const m = a.m;
  if ( ! m?.poses?.ready ) return 0;
  clearTimeout( a._stand ); m.poses.held = null;   // (else, standing still, its very own place is shown a moment later: here it is the poses' place that counts)
  m.set( m.t );
  v._motionFresh?.();
  return m.keys ? m.poses.bending().length : 0;
} ) : null;
export const share = ( ids ) => ids.filter( ( id, i ) => i % n === k - 1 );
