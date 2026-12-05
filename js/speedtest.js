// Speed test: turn the model at a steady rate, draw every animation frame,
// first at the moving pixel ratio, then at the resting one.
import { REVISION } from 'three';

const RATE = 0.7; // radians per second

// fps is the plain average (every interval counted; the app page shows it). steadyFps leaves out
// the longest intervals (two from 40 intervals on, one from 20 to 39, none below 20), so that
// one stall or two cannot move it while a steady stutter still lowers it; cut lists those left
// out (ms, ascending).
function stats( intervals, renders, elapsed ) {
  const s = [ ...intervals ].sort( ( a, b ) => a - b );
  const q = ( p ) => ( s.length ? s[ Math.min( s.length - 1, Math.floor( p * ( s.length - 1 ) + 0.5 ) ) ] : NaN );
  const avg = ( a ) => ( a.length ? a.reduce( ( x, y ) => x + y, 0 ) / a.length : NaN );
  const nCut = Math.min( 2, Math.floor( s.length / 20 ) );
  const kept = s.slice( 0, s.length - nCut );
  const keptSum = kept.reduce( ( x, y ) => x + y, 0 );
  return {
    frames: intervals.length,
    fps: intervals.length ? intervals.length / ( elapsed / 1000 ) : NaN,
    steadyFps: kept.length && keptSum > 0 ? 1000 * kept.length / keptSum : NaN,
    cut: s.slice( s.length - nCut ),
    median: q( 0.5 ),
    p95: q( 0.95 ),
    worst: s.length ? s[ s.length - 1 ] : NaN,
    renderMs: avg( renders ),
  };
}

// One frame drawn and finished by the GPU (reading a pixel waits for it), in ms. A first pixel
// read before the clock starts waits for the frames already queued, so that only this one frame
// is timed, not the backlog.
const PX = new Uint8Array( 4 );
function finishedFrameMs( viewer ) {
  const gl = viewer.renderer.getContext();
  gl.readPixels( 0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, PX );
  const t0 = performance.now();
  viewer.renderNow();
  gl.readPixels( 0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, PX );
  return performance.now() - t0;
}

// patient (device test page only): a late animation frame is not at once taken for a stalled
// browser. On the first late frame one finished frame is timed: if it takes 200 ms or more the
// device itself is slow and the phase keeps waiting for real animation frames (long intervals
// count as they are); otherwise the phase waits up to 1 s for the frame (a hitch counts as one
// long interval). Only a hidden page, or no animation frame for that long, switches to the timer
// (the phase is then not valid; `why` says which).
function spinPhase( viewer, seconds, patient = false ) {
  return new Promise( ( resolve ) => {
    const intervals = [], renders = [];
    const t0 = performance.now();
    let start = null, last = null, guard = 0, timerMode = false, why = '', probeMs = null, lateFrames = 0;
    // animation frames normally; a 16 ms timer if the host stalls them (headless test runs)
    const schedule = () => {
      if ( timerMode ) { setTimeout( () => step( performance.now() ), 16 ); return; }
      let late = false;
      const id = requestAnimationFrame( ( ts ) => { clearTimeout( guard ); if ( late ) lateFrames ++; step( ts ); } );
      const toTimer = ( reason ) => { cancelAnimationFrame( id ); timerMode = true; why = reason; step( performance.now() ); };
      const onGuard = () => {
        if ( ! patient ) { toTimer( 'stalled' ); return; }
        late = true;
        if ( document.hidden ) { toTimer( 'hidden' ); return; }
        if ( probeMs === null ) probeMs = finishedFrameMs( viewer );
        const gap = performance.now() - ( last === null ? t0 : last );
        const wait = probeMs >= 200 ? Math.max( 10000, 3 * probeMs ) : 1000;
        if ( gap < wait ) { guard = setTimeout( onGuard, Math.min( 500, wait - gap + 1 ) ); return; }
        toTimer( 'stalled' );
      };
      guard = setTimeout( onGuard, 250 );
    };
    const step = ( ts ) => {
      if ( start === null ) { start = ts; last = ts; }
      else {
        intervals.push( ts - last );
        viewer.spin( RATE * ( ts - last ) / 1000 );
        last = ts;
      }
      viewer.renderNow();
      if ( start !== ts ) renders.push( viewer.lastRenderMs );
      if ( ts - start < seconds * 1000 ) schedule();
      else resolve( patient ? { ...stats( intervals, renders, ts - start ), timerMode, why, probeMs, lateFrames } : { ...stats( intervals, renders, ts - start ), timerMode } );
    };
    schedule();
  } );
}

// Warm-up (used by the device test page only): draws frames at the phase's pixel ratio, turning
// the model as the measured phase does, so shader compiles and buffer uploads happen before the
// counting starts. A late animation frame here only falls back to a timer for that one frame
// (it does not mark the phase); such a forced frame is finished (a pixel read waits for the GPU)
// before the next one is asked for, so that frames do not pile up on a slow device. Never takes
// longer than seconds + 3 s.
function warmUp( viewer, seconds ) {
  return new Promise( ( resolve ) => {
    const t0 = performance.now();
    let frames = 0, last = null, stalls = 0;
    const step = ( ts, forced ) => {
      if ( last !== null ) viewer.spin( RATE * Math.min( ts - last, 100 ) / 1000 );
      last = ts;
      viewer.renderNow();
      if ( forced ) { const gl = viewer.renderer.getContext(); gl.readPixels( 0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, PX ); }
      frames ++;
      const ms = performance.now() - t0;
      if ( ( ms < seconds * 1000 || frames < 3 ) && ms < seconds * 1000 + 3000 ) schedule();
      else resolve( { frames, ms, stalls } );
    };
    const schedule = () => {
      let done = false;
      const id = requestAnimationFrame( ( ts ) => { if ( done ) return; done = true; clearTimeout( g ); step( ts ); } );
      const g = setTimeout( () => { if ( done ) return; done = true; cancelAnimationFrame( id ); stalls ++; step( performance.now(), true ); }, 250 );
    };
    schedule();
  } );
}

// Runs one test with the current level and settings. Returns a result record.
// warmSec (default 0: no warm-up, as before) draws uncounted frames before each phase.
// patient (default false: as before) is used by the device test page, see spinPhase.
export async function runSpeedTest( viewer, { moveSec = 6, restSec = 3, onStatus, warmSec = 0, patient = false } = {} ) {
  const cam = viewer.camera.position.clone();
  const target = viewer.controls.target.clone();
  viewer.tween = null;
  viewer.testing = true;
  // no touch or mouse may move the camera while measuring
  const controlsWere = viewer.controls.enabled;
  viewer.controls.enabled = false;
  const phases = [];
  try {
    for ( const ph of [ { name: 'moving', ratio: viewer.lowRatio, sec: moveSec }, { name: 'resting', ratio: viewer.highRatio, sec: restSec } ] ) {
      onStatus?.( `${ viewer.level }, ${ ph.name } at pixel ratio ${ ph.ratio }…` );
      viewer.forcedRatio = ph.ratio;
      viewer.setRatioNow( ph.ratio );
      const warm = warmSec > 0 ? await warmUp( viewer, warmSec ) : null;
      const r = await spinPhase( viewer, ph.sec, patient );
      phases.push( warm ? { name: ph.name, ratio: ph.ratio, ...r, warm } : { name: ph.name, ratio: ph.ratio, ...r } );
    }
  } finally {
    viewer.forcedRatio = 0;
    viewer.testing = false;
    viewer.controls.enabled = controlsWere;
    viewer.camera.position.copy( cam );
    viewer.controls.target.copy( target );
    viewer.camera.lookAt( target );
    viewer.controls.update();
    viewer.requestRender();
  }
  return {
    time: new Date().toISOString(),
    level: viewer.level,
    triangles: viewer.lastInfo.triangles,
    calls: viewer.lastInfo.calls,
    outlines: viewer.outlines,
    look: viewer.lookMode,
    antialias: viewer.antialias,
    stress: viewer.stressCount,
    canvas: `${ viewer.renderer.domElement.width }x${ viewer.renderer.domElement.height }`,
    // a phase that fell back to the timer (an animation frame gap over 250 ms:
    // a hitch, or the page went to the background) does not measure the display
    valid: phases.every( ( p ) => ! p.timerMode ),
    phases,
  };
}

const f = ( x, d = 1 ) => ( Number.isFinite( x ) ? x.toFixed( d ) : '-' );

export function formatReport( facts, results ) {
  const lines = [];
  lines.push( 'Skull test page - speed report' );
  lines.push( 'Date: ' + new Date().toISOString() );
  lines.push( 'three.js r' + REVISION );
  lines.push( 'User agent: ' + navigator.userAgent );
  lines.push( '' );
  for ( const [ k, v ] of facts ) lines.push( k + ': ' + v );
  lines.push( '' );
  lines.push( 'Results (fps = average frames per second; intervals in ms; render = CPU time inside renderer.render):' );
  if ( ! results.length ) lines.push( '  none yet' );
  results.forEach( ( r, i ) => {
    lines.push( `${ i + 1 }. level ${ r.level }, outlines ${ r.outlines ? 'on' : 'off' }, ${ r.look }, antialias ${ r.antialias ? 'on' : 'off' }, copies ${ r.stress }, ${ r.triangles } triangles, ${ r.calls } draw calls${ r.valid ? '' : ' - NOT VALID (animation frames stalled, timer used)' }` );
    for ( const ph of r.phases ) {
      lines.push( `   ${ ph.name.padEnd( 7 ) } ratio ${ ph.ratio }: ${ f( ph.fps ) } fps, median ${ f( ph.median ) }, p95 ${ f( ph.p95 ) }, worst ${ f( ph.worst ) }, render ${ f( ph.renderMs, 2 ) } ms, ${ ph.frames } frames${ ph.timerMode ? ', timer mode (not valid)' : '' }` );
    }
  } );
  lines.push( '' );
  lines.push( 'Note: a result stuck at exactly 30 fps on an iPad usually means Low Power Mode is on.' );
  return lines.join( '\n' );
}
