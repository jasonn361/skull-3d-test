// Device test: the measurement steps a to j, in order from light to heavy. The classic script in
// test.html (window.__dt) holds every text, shows the screens and starts this code; the result
// screen and the report are in js/devicetest-report.js.
//
// Rules kept here:
//  - the same Viewer, options and pixel-ratio policy as the app (index.html / js/main.js);
//  - warm-up frames after every change before a measured phase (they are not counted);
//  - a phase is valid unless the page was hidden or animation frames stopped while the device
//    itself was fast (js/speedtest.js, patient mode); a slow device keeps its real, long intervals;
//  - a run during which the 3D context was lost (or that started without one) is not valid;
//  - after every step the results so far go to localStorage (devtest.result), and a marker
//    (devtest.marker) names the step that is running, so a reload after a crash can tell;
//  - every step has its own time limit and try / catch; a failed step is recorded and the run
//    goes on. A step that ran out of time is cancelled: it stops at its next check point
//    (token), its downloads are aborted, and it never touches the page after the result is shown.
import { Viewer, THREE } from './viewer.js';
import { runSpeedTest } from './speedtest.js';
import { renderResult, buildReport, makeDemo, looksCapped, rafCapped, r0, r1, r2 } from './devicetest-report.js';

const DT = window.__dt;
const t = ( k, v ) => DT.t( k, v );
const $ = ( id ) => document.getElementById( id );
const now = () => performance.now();
const sleep = ( ms ) => new Promise( ( r ) => setTimeout( r, ms ) );
// one animation frame, or 100 ms if the browser stalls animation frames
const frame = () => new Promise( ( r ) => { const g = setTimeout( r, 100 ); requestAnimationFrame( () => { clearTimeout( g ); r(); } ); } );

// A headless test browser on virtual time: its clock stands still during synchronous work and
// jumps ahead whenever the main thread is idle. Told apart by busy work that does not move the
// clock (on a real device it always does; a coarse clock, as in some privacy modes, moves in
// steps of up to 100 ms, so the work may last until the wall clock has moved 150 ms).
function clockStandsStill() {
  const a = performance.now(), d0 = Date.now();
  let x = 0;
  for ( let i = 0; i < 1.5e8; i ++ ) {
    x += i % 7;
    if ( i % 1e5 === 0 && ( performance.now() - a >= 20 || Date.now() - d0 >= 150 ) ) break;
  }
  return performance.now() === a && x > 0;
}
// Checked between steps (never inside a timed section) until seen: a test browser may switch to
// virtual time only some while after the page has loaded. On a real device each check costs
// about 20 ms of busy work outside the measured sections.
let virtualClock = false;
function checkClock() {
  if ( ! virtualClock ) virtualClock = clockStandsStill();
}
// Work the browser does elsewhere (image decoding, IndexedDB, the wake lock). On a virtual clock
// such work would seem to take minutes and use up the test's time budget: there the main thread
// is kept busy with tiny messages until the work is done. On a real device this does nothing.
function offThread( promise ) {
  if ( ! virtualClock || ! window.MessageChannel ) return promise;
  let done = false, n = 0;
  const ch = new MessageChannel();
  ch.port1.onmessage = () => { if ( ! done && ++ n < 3e6 ) ch.port2.postMessage( 0 ); else ch.port1.close(); };
  ch.port2.postMessage( 0 );
  return Promise.resolve( promise ).finally( () => { done = true; } );
}
// error texts: short, and a web address shrinks to its file name (the report holds no site address)
const noUrls = ( s ) => String( s ).replace( /(?:https?|file|blob):\/\/[^\s'")\]]+/g, ( u ) => DT.shortName( u ) );
const errText = ( e ) => noUrls( String( ( e && ( e.message || e.name ) ) || e ) ).slice( 0, 300 );
// an error of the data or the network (a missing, cut or broken file), not of this page's code
const dataErr = ( e ) => { try { if ( e && typeof e === 'object' ) e.isData = true; } catch ( x ) { /* frozen */ } return e; };

// ---- durations (seconds): [moving, resting] per measured run; ?quick=1 shortens every phase ----
const Q = DT.quick;
const SEC = {
  M: Q ? [ 0.5, 0.5 ] : [ 5, 3 ], M0: Q ? [ 0.5, 0.5 ] : [ 3, 2 ], L: Q ? [ 0.5, 0.5 ] : [ 4, 2 ], F: Q ? [ 0.5, 0.5 ] : [ 4, 2 ],
  S: Q ? [ 0.5, 0.5 ] : [ 3, 2 ], warm: Q ? 0.1 : 0.5,
};
const STALL_MS = 20000; // a download that receives nothing for this long is given up
const runSec = ( k ) => SEC[ k ][ 0 ] + SEC[ k ][ 1 ] + 2 * SEC.warm + 0.4;
// What each step does: est = expected seconds (without downloads), dl = level it downloads,
// limit = its time limit in seconds, needs3d = only with a model on screen.
const STEPS = {
  env: { est: 2, limit: 30, run: stepEnv },
  loadMedium: { est: 1.5, dl: 'medium', limit: 180, run: stepLoadMedium, needs3d: true },
  checks: { est: 1.5, limit: 40, run: stepChecks, needs3d: true },
  speedM: { est: runSec( 'M' ), limit: 3 * runSec( 'M' ) + 20, run: ( R, k ) => measure( R, k, 'M', SEC.M ), needs3d: true },
  speedM0: { est: runSec( 'M0' ), limit: 3 * runSec( 'M0' ) + 20, run: stepNoOutlines, needs3d: true },
  ratio: { est: 1.5, limit: 30, run: stepRatio, needs3d: true },
  low: { est: runSec( 'L' ) + 1, dl: 'low', limit: 180 + 3 * runSec( 'L' ), run: ( R, k ) => stepLevel( R, k, 'low', 'L' ), needs3d: true },
  full: { est: runSec( 'F' ) + 2, dl: 'full', limit: 240 + 3 * runSec( 'F' ), run: ( R, k ) => stepLevel( R, k, 'full', 'F' ), needs3d: true },
  stress2: { est: runSec( 'S' ) + 0.5, limit: 3 * runSec( 'S' ) + 40, run: ( R, k ) => stepStress( R, k, 2 ), needs3d: true, stress: true },
  stress4: { est: runSec( 'S' ) + 0.5, limit: 3 * runSec( 'S' ) + 40, run: ( R, k ) => stepStress( R, k, 4 ), needs3d: true, stress: true },
  stress8: { est: runSec( 'S' ) + 0.5, limit: 3 * runSec( 'S' ) + 40, run: ( R, k ) => stepStress( R, k, 8 ), needs3d: true, stress: true },
  picture: { est: 1, limit: 40, run: stepPicture },
  canvas4096: { est: 0.5, limit: 15, run: stepCanvas4096 },
  features: { est: 1, limit: 30, run: stepFeatures },
  restore: { est: 0.5, limit: 60, run: stepRestore, needs3d: true },
};

// ---- the 3D view (made in step a, exactly as index.html makes it) ----
let viewer = null, manifest = null, mediumBuffer = null, gl = null;
// stressStopped: why the heavier loads are no longer run: '' (they run), 'too-slow' (one load,
// or Medium itself, is already under 15 fps) or 'lighter-failed' (a lighter load did not finish)
let running = false, aborted = '', resizes = 0, stressStopped = '';
let R = null, wake = null;

class No3d extends Error {}
class StepTimeout extends Error { constructor( m ) { super( m ); this.name = 'StepTimeout'; } }
class Cancelled extends Error { constructor() { super( 'cancelled after its time limit' ); this.name = 'Cancelled'; } }
// A step's token: set dead when its time limit fires (or the run has ended); the step stops at
// its next check point, and its downloads are aborted through the signal.
function newToken() { return { dead: false, ctrl: window.AbortController ? new AbortController() : null }; }
function live( tok ) { if ( tok.dead || DT.finished ) throw new Cancelled(); }

// Time limits. On a real clock: plain seconds. On a virtual clock (a headless test browser,
// whose timers would fire long before off-thread work such as image decoding or IndexedDB has
// finished) the limit also needs seconds x 30 animation frames. Animation frames update the
// progress panel a few times per second.
function withLimit( promise, seconds, what ) {
  return new Promise( ( resolve, reject ) => {
    let settled = false, frames = 0, timer = 0;
    const t0 = now();
    const fire = () => { if ( settled ) return; settled = true; clearTimeout( timer ); reject( new StepTimeout( what + ' took longer than ' + seconds + ' s' ) ); };
    const tick = () => {
      if ( settled ) return;
      frames ++;
      if ( frames % 15 === 0 ) drawProgress();
      if ( virtualClock && frames >= seconds * 30 && now() - t0 >= seconds * 1000 ) { fire(); return; }
      requestAnimationFrame( tick );
    };
    requestAnimationFrame( tick );
    if ( ! virtualClock ) timer = setTimeout( fire, seconds * 1000 );
    Promise.resolve( promise ).then(
      ( v ) => { if ( ! settled ) { settled = true; clearTimeout( timer ); resolve( v ); } },
      ( e ) => { if ( ! settled ) { settled = true; clearTimeout( timer ); reject( e ); } } );
  } );
}
async function waitFor( test, ms ) {
  const end = now() + ms;
  while ( ! test() && now() < end ) await sleep( 50 );
  return test();
}

// The app's free area for the skull (js/main.js updateInsets with every panel closed): the top
// bar and the view pill in landscape; the top rows and the closed parts sheet in portrait.
function applyInsets() {
  const portrait = matchMedia( '(orientation: portrait) and (max-width: 1100px)' ).matches;
  viewer.setInsets( portrait ? { left: 0, right: 0, top: 128, bottom: 90 } : { left: 94, right: 0, top: 68, bottom: 0 }, false );
}

// ---- the 3D context: lost now (and not restored)? ----
function lostNow() {
  if ( ! viewer ) return false;
  try { return viewer.contextLost > viewer.contextRestored || ( !! gl && gl.isContextLost() ); } catch ( e ) { return true; }
}
function noteContext( unit ) {
  const L = R.contextLoss || ( R.contextLoss = { lost: 0, restored: 0, firstLostIn: null } );
  L.lost = viewer ? viewer.contextLost : L.lost;
  L.restored = viewer ? viewer.contextRestored : L.restored;
  if ( L.lost && ! L.firstLostIn ) L.firstLostIn = unit;
}

// ---- pixels ----
const px = new Uint8Array( 4 );
function readPx( x, y ) { gl.readPixels( x, y, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px ); return [ px[ 0 ], px[ 1 ], px[ 2 ], px[ 3 ] ]; }
// draw one frame and wait until the GPU has finished it (reading a pixel waits for that)
function drawFinished() { viewer.renderNow(); return readPx( 0, 0 ); }
// client (CSS px) -> drawing buffer pixel (origin bottom left)
function toBuffer( x, y ) {
  const cv = viewer.renderer.domElement, r = cv.getBoundingClientRect();
  const bx = Math.min( cv.width - 1, Math.max( 0, Math.floor( ( x - r.left ) * cv.width / r.width ) ) );
  const by = Math.min( cv.height - 1, Math.max( 0, cv.height - 1 - Math.floor( ( y - r.top ) * cv.height / r.height ) ) );
  return [ bx, by ];
}

// ---- downloads with their timing ----
// Resource Timing tells where the file came from: transferSize 0 = the browser cache; a transfer
// much smaller than the body = the cache after a revalidation (HTTP 304); no figure = unknown.
async function timingOf( url ) {
  const abs = new URL( url, location.href ).href;
  for ( let i = 0; i < 3; i ++ ) {
    const list = performance.getEntriesByName ? performance.getEntriesByName( abs ) : [];
    const e = list[ list.length - 1 ];
    if ( e ) {
      const ts = e.transferSize, enc = e.encodedBodySize;
      if ( typeof ts !== 'number' ) return { cache: 'unknown' };
      return {
        cache: ts === 0 && e.decodedBodySize > 0 ? 'cache' : enc > 0 && ts > 0 && ts < 0.5 * enc ? 'revalidated' : ts > 0 ? 'network' : 'unknown',
        transferSize: ts, encodedSize: enc, decodedSize: e.decodedBodySize, protocol: e.nextHopProtocol || '',
      };
    }
    await sleep( 50 ); // the entry can arrive a moment after the body
  }
  return { cache: 'unknown' };
}
// One fetch, read in chunks (the panel shows the megabytes received). Aborted when the step's
// limit fires, or when nothing arrives for STALL_MS: then it is a plain error, nothing runs on.
async function fetchTimed( url, cache, tok, expected ) {
  const ctrl = window.AbortController ? new AbortController() : null;
  const stop = () => { if ( ctrl ) ctrl.abort(); };
  if ( tok.ctrl ) tok.ctrl.signal.addEventListener( 'abort', stop );
  let lastByte = now(), stalled = false, got = 0;
  // (not on a virtual clock: there time races ahead while the body streams in)
  const watch = virtualClock ? 0 : setInterval( () => { if ( now() - lastByte > STALL_MS ) { stalled = true; stop(); } }, 1000 );
  try {
    const t0 = now();
    const res = await fetch( url, ctrl ? { cache, signal: ctrl.signal } : { cache } );
    const t1 = now();
    lastByte = t1;
    if ( ! res.ok ) throw dataErr( new Error( 'HTTP ' + res.status + ' for ' + DT.shortName( url ) ) );
    let buffer;
    if ( res.body && res.body.getReader && ! virtualClock ) {
      const reader = res.body.getReader(), chunks = [];
      for ( ;; ) {
        const { done, value } = await reader.read();
        if ( done ) break;
        chunks.push( value );
        got += value.byteLength;
        lastByte = now();
        if ( prog ) { prog.dl = { got, total: expected || 0 }; }
      }
      const all = new Uint8Array( got );
      let o = 0;
      for ( const c of chunks ) { all.set( c, o ); o += c.byteLength; }
      buffer = all.buffer;
    } else {
      buffer = await res.arrayBuffer();
    }
    const t2 = now();
    live( tok );
    return { buffer, bytes: buffer.byteLength, downloadMs: t2 - t0, ttfbMs: t1 - t0, encoding: res.headers.get( 'Content-Encoding' ) || '', ...( await timingOf( url ) ) };
  } catch ( e ) {
    if ( e instanceof Cancelled ) throw e;
    if ( stalled ) throw dataErr( new Error( 'download stalled: nothing received for ' + STALL_MS / 1000 + ' s (' + DT.shortName( url ) + ', ' + got + ' bytes so far)' ) );
    if ( tok.dead ) throw new Cancelled();
    throw dataErr( e );
  } finally {
    clearInterval( watch );
    if ( tok.ctrl ) tok.ctrl.signal.removeEventListener( 'abort', stop );
    if ( prog ) prog.dl = null;
  }
}
// As the app loads it (the browser cache may answer). When the first fetch was not a full
// network transfer (cache, revalidated, or not told), the file is fetched once more past the
// cache, only to time the download (question: how long do the files take to arrive). The facts of
// that second fetch (how it was answered, its transfer size, encoding and protocol) are kept too.
async function downloadLevel( level, tok ) {
  const url = manifest.levels[ level ].file, expected = manifest.levels[ level ].bytes;
  const a = await fetchTimed( url, 'default', tok, expected );
  if ( a.cache !== 'network' ) {
    try {
      const b = await fetchTimed( url, 'reload', tok, expected );
      a.networkMs = b.downloadMs; a.networkTtfbMs = b.ttfbMs; a.networkCache = b.cache;
      a.networkTransferSize = b.transferSize; a.networkEncoding = b.encoding; a.networkProtocol = b.protocol;
    } catch ( e ) { if ( e instanceof Cancelled ) throw e; a.networkError = errText( e ); }
  }
  return a;
}
function loadRecord( dl, info, parseMs ) {
  const { buffer, ...rest } = dl;
  return { ...rest, downloadMs: r0( dl.downloadMs ), ttfbMs: r0( dl.ttfbMs ), networkMs: r0( dl.networkMs ) ?? undefined, networkTtfbMs: r0( dl.networkTtfbMs ) ?? undefined, parseMs: r0( parseMs ), triangles: info.triangles, missing: info.missing.length };
}
async function install( level, dl ) {
  try { return await viewer.install( level, dl ); } catch ( e ) { throw dataErr( e ); }
}

// ---- one measured run (js/speedtest.js, with warm-up) ----
// fps: the figure every rule and screen uses, with the longest intervals left out (one stall
// cannot move it; js/speedtest.js stats); avgFps: every frame counted; cut: the intervals left out.
function phaseOut( p ) {
  const valid = ! p.timerMode;
  const o = {
    name: p.name, ratio: p.ratio, valid, frames: p.frames,
    fps: valid ? r1( Number.isFinite( p.steadyFps ) ? p.steadyFps : p.fps ) : null, avgFps: valid ? r1( p.fps ) : null,
    median: valid ? r1( p.median ) : null, p95: valid ? r1( p.p95 ) : null, worst: valid ? r1( p.worst ) : null,
    renderMs: r2( p.renderMs ),
  };
  if ( valid && p.cut && p.cut.length ) o.cut = p.cut.map( r1 );
  if ( typeof p.probeMs === 'number' ) o.probeMs = r1( p.probeMs ); // one finished frame, timed when an animation frame came late
  if ( p.lateFrames ) o.lateFrames = p.lateFrames;
  if ( ! valid ) {
    o.why = virtualClock ? 'virtual-clock' : p.why || 'stalled';
    o.timerMedianMs = r1( p.median );
    // no animation frame for 10 s or more, while one finished frame took 200 ms or more: very slow
    o.slowSuspect = ! virtualClock && o.why !== 'hidden' && p.probeMs >= 200;
  }
  if ( p.warm ) { o.warmFrames = p.warm.frames; o.warmMs = r0( p.warm.ms ); o.warmStalls = p.warm.stalls; }
  return o;
}
async function measure( R, tok, id, [ moveSec, restSec ] ) {
  const r0s = resizes, c0 = viewer.contextLost, lost0 = lostNow();
  viewer.view( 'home', 0 );
  const res = await runSpeedTest( viewer, { moveSec, restSec, warmSec: SEC.warm, patient: true } );
  live( tok );
  // runSpeedTest hands the view back to the app: keep it in test mode
  viewer.testing = true;
  viewer.controls.enabled = false;
  const phases = res.phases.map( phaseOut );
  phases.forEach( ( p, i ) => { p.sec = i ? restSec : moveSec; } ); // planned seconds of each phase
  // a lost context draws nothing (the figures would be fast and the triangles those of the last good frame)
  const lost = lost0 || lostNow() || viewer.contextLost !== c0;
  const modelTris = R.load[ res.level ] && isFinite( R.load[ res.level ].triangles ) ? R.load[ res.level ].triangles * res.stress : null;
  const run = {
    id, level: res.level, outlines: res.outlines, stress: res.stress, triangles: res.triangles, modelTriangles: modelTris, calls: res.calls, canvas: res.canvas,
    valid: res.valid && ! lost, resized: resizes !== r0s, contextLost: lost, phases,
  };
  // no model on screen (none installed, or nothing drawn): an empty scene is fast and means nothing
  const empty = ! lost && ( ! res.level || ! ( res.triangles > 0 ) );
  if ( lost || empty ) {
    run.valid = false;
    for ( const p of phases ) { p.valid = false; p.why = lost ? 'context-lost' : 'no-model'; p.fps = p.avgFps = p.median = p.p95 = p.worst = null; delete p.cut; }
  }
  if ( lost ) { run.triangles = null; run.calls = null; }
  // the moving phase is the lightest of a run: a cap shows there first; a real cap also holds the
  // animation frames with nothing drawn (step a) at about 30 per second
  run.capped30 = looksCapped( phases[ 0 ] ) && rafCapped( R.env );
  R.runs.push( run );
  return { run };
}

// ---- the steps ----
// a. device facts; the 3D view is made here (its WebGL context gives the limits)
async function stepEnv( R, tok ) {
  const env = R.env = DT.basicEnv();
  // Windows 10 and 11 report the same user agent; the client hints can tell them apart
  try {
    const ch = navigator.userAgentData;
    if ( env.os === 'Windows' && ch && ch.getHighEntropyValues ) {
      const h = await withLimit( offThread( ch.getHighEntropyValues( [ 'platformVersion' ] ) ), 2, 'client hints' );
      const major = parseInt( h.platformVersion, 10 );
      if ( major > 0 ) { env.osVersion = major >= 13 ? '11' : '10'; env.platformVersion = h.platformVersion; }
    }
  } catch ( e ) { /* not told */ }
  live( tok );
  R.code = codeTiming();
  const t0 = now();
  let res;
  try {
    res = await fetch( 'models/manifest.json', tok.ctrl ? { signal: tok.ctrl.signal } : {} );
    live( tok );
    if ( ! res.ok ) throw new Error( 'HTTP ' + res.status + ' for manifest.json' );
    manifest = await res.json();
  } catch ( e ) {
    if ( e instanceof Cancelled || tok.dead ) throw new Cancelled();
    throw dataErr( e );
  }
  live( tok );
  env.manifestMs = r0( now() - t0 );
  $( 'stage' ).hidden = false;
  await frame(); // the canvas has its size before the renderer reads it
  live( tok );
  try {
    // the options index.html passes by default (js/main.js): antialias on, default shading style
    viewer = new Viewer( $( 'view' ), manifest, { antialias: true, forceToon: false, style: null, debug: null, stream: true } );
  } catch ( e ) {
    throw new No3d( 'WebGL 2 context could not be created: ' + errText( e ) );
  }
  viewer.testing = true; // the app's own drawing loop stays off; this page draws
  viewer.controls.enabled = false; // touch and mouse never move the camera here
  viewer.setTheme( 'dark' );
  viewer.setLook( 'natural' );
  viewer.setOutlines( true );
  applyInsets();
  gl = viewer.renderer.getContext();
  const g = ( name ) => { try { return gl.getParameter( gl[ name ] ); } catch ( e ) { return null; } };
  let attrs = null;
  try { attrs = gl.getContextAttributes(); } catch ( e ) { /* none */ }
  env.gl = {
    version: g( 'VERSION' ), shadingLanguage: g( 'SHADING_LANGUAGE_VERSION' ), maxTextureSize: g( 'MAX_TEXTURE_SIZE' ),
    maxRenderbufferSize: g( 'MAX_RENDERBUFFER_SIZE' ), maxSamples: g( 'MAX_SAMPLES' ), stencilBits: viewer.picture.gl ? 8 : g( 'STENCIL_BITS' ), antialias: viewer.antialias, // (js/picture.js: the picture has a memory of its own)
    stencil: !! viewer.picture.gl || ( attrs ? !! attrs.stencil : null ),
  };
  env.gpu = String( viewer.gpuString() );
  env.software = /swiftshader|llvmpipe|softpipe|basic render|software/i.test( env.gpu );
  env.ratios = { low: viewer.lowRatio, high: viewer.highRatio };
  env.canvasCss = [ viewer.width, viewer.height ];
  R.glExtensions = gl.getSupportedExtensions() || [];
  env.raf = await rafProbe();
  live( tok );
}
// The bare animation-frame rate: about 1 s of animation frames that draw nothing. A real 30 fps
// cap (Low Power Mode, energy saving, a 30 Hz screen) shows here too; a device that is merely too
// slow to draw the model still gets its full rate here. Ends after 1000 ms from the first frame
// or 121 frames, and in any case after 2.5 s (a hidden page or a test browser may send none).
function rafProbe() {
  return new Promise( ( resolve ) => {
    const ts = [];
    let done = false;
    const end = () => {
      if ( done ) return;
      done = true;
      clearTimeout( guard );
      const iv = [];
      for ( let i = 1; i < ts.length; i ++ ) iv.push( ts[ i ] - ts[ i - 1 ] );
      iv.sort( ( a, b ) => a - b );
      const med = iv.length >= 10 ? ( iv[ ( iv.length - 1 ) >> 1 ] + iv[ iv.length >> 1 ] ) / 2 : null;
      resolve( { frames: ts.length, medianMs: r1( med ), hz: med ? r1( 1000 / med ) : null } );
    };
    const guard = setTimeout( end, 2500 );
    const tick = ( t ) => {
      if ( done ) return;
      ts.push( t );
      if ( ts.length >= 121 || t - ts[ 0 ] >= 1000 ) end();
      else requestAnimationFrame( tick );
    };
    requestAnimationFrame( tick );
  } );
}
// The page's own code files (scripts and styles of this site), as the browser fetched them while
// the start screen was open: the code-download part of a cold app start.
function codeTiming() {
  try {
    const list = performance.getEntriesByType( 'resource' ).filter( ( e ) => {
      try { const u = new URL( e.name ); return u.origin === location.origin && /\.(js|css)$/.test( u.pathname ); } catch ( x ) { return false; }
    } );
    const sum = ( k ) => list.reduce( ( s, e ) => s + ( typeof e[ k ] === 'number' ? e[ k ] : 0 ), 0 );
    return {
      files: list.length, transferBytes: sum( 'transferSize' ), encodedBytes: sum( 'encodedBodySize' ), decodedBytes: sum( 'decodedBodySize' ),
      fromCache: list.filter( ( e ) => e.transferSize === 0 && e.decodedBodySize > 0 ).length,
      lastEndMs: r0( list.reduce( ( m, e ) => Math.max( m, e.responseEnd || 0 ), 0 ) ),
    };
  } catch ( e ) { return { error: errText( e ) }; }
}

// b. the Medium model, as the app loads it first
async function stepLoadMedium( R, tok ) {
  saveMarker( 'loadMedium', '', 'download' );
  const dl = await downloadLevel( 'medium', tok );
  saveMarker( 'loadMedium' );
  mediumBuffer = dl.buffer; // kept: Medium comes back twice later, without a second download
  const t0 = now();
  const info = await install( 'medium', dl );
  const parseMs = now() - t0;
  live( tok );
  R.load.medium = loadRecord( dl, info, parseMs );
  R.parts = { total: manifest.parts.length, found: manifest.parts.length - info.missing.length, missing: info.missing, unknown: info.unknown };
  applyInsets();
  viewer.view( 'home', 0 );
  viewer.setRatioNow( viewer.highRatio );
  const f0 = now();
  drawFinished();
  const f1 = now();
  R.firstPicture = { fromStartMs: r0( f1 - DT.pressAt ), fromNavigationMs: r0( f1 ), renderMs: r0( f1 - f0 ) };
  R.load.medium.firstRenderMs = r0( f1 - f0 );
  await sleep( 60 ); // a cel shader that failed to compile switches to the fallback on a timer
  live( tok );
  drawFinished();
  R.shader = { path: viewer.shaderPath, fallback: !! viewer.fallback, error: viewer.shaderError || '' };
}

// c. the functions the app and its later versions need
// a 4 x 4 lossless PNG of 16 known colours (no colour profile, no metadata)
const PNG16 = 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAQAAAAECAIAAAAmkwkpAAAAP0lEQVR42gE0AMv/ARI0VuyoZAIjxYCBAQABAgP9/v9/gIHIEDoAM2aZ8OTLCgsMqlUAABAgMO/u7VqlPJ8f3wkYFQd6xs3gAAAAAElFTkSuQmCC';
const PNG16_COLOURS = [ 0x123456, 0xfedcba, 0x00ff7f, 0x808080, 0x010203, 0xfdfeff, 0x7f8081, 0xc8103a, 0x336699, 0xf0e4cb, 0x0a0b0c, 0xaa5500, 0x102030, 0xefeeed, 0x5aa53c, 0x9f1fdf ];
async function stepChecks( R, tok ) {
  const C = R.checks = {};
  const c0 = viewer.contextLost;
  // pick trees are built in small slices after the first frame (as in the app)
  await waitFor( () => viewer.treesReady, 10000 );
  live( tok );
  C.trees = { ready: viewer.treesReady, ms: r0( viewer.treeMs ) };
  R.load.medium.treeMs = r0( viewer.treeMs );
  viewer.setRatioNow( viewer.highRatio );
  viewer.view( 'home', 0 );
  drawFinished();
  // 1. a pick at the middle of the canvas, through the app's own picking code
  try {
    const r = viewer.canvas.getBoundingClientRect();
    const p0 = now();
    const hit = viewer.pick( r.left + r.width / 2, r.top + r.height / 2 );
    C.pick = { ok: !! hit, part: hit, ms: r2( now() - p0 ) };
  } catch ( e ) { C.pick = { ok: false, error: errText( e ) }; }
  // 2. colour read-back: front view, the middle of the frontal bone shows its natural base tone
  //    (the tone check of js/selftest.js: catches wrong shading or a doubled sRGB step)
  try {
    viewer.view( 'front', 0 );
    const bb = manifest.parts.find( ( p ) => p.id === 'frontal_bone' ).bbox;
    const c = new THREE.Vector3().fromArray( bb.min ).add( new THREE.Vector3().fromArray( bb.max ) ).multiplyScalar( 0.5 );
    const s = viewer.toClient( c );
    viewer.renderNow();
    const [ x, y ] = toBuffer( s.x, s.y );
    const pix = readPx( x, y );
    const want = viewer.parts.get( 'frontal_bone' ).natural.base.getHexString();
    const diff = Math.max( ...[ 0, 2, 4 ].map( ( i, k ) => Math.abs( parseInt( want.slice( i, i + 2 ), 16 ) - pix[ k ] ) ) );
    C.tone = { ok: diff <= 12 && pix[ 3 ] === 255, pixel: pix, want: '#' + want, diff };
  } catch ( e ) { C.tone = { ok: false, error: errText( e ) }; }
  // 3. a selected part draws its see-through pass through the stencil buffer: the drawing
  //    buffer must have a stencil buffer (without one the stencil steps are silently ignored),
  //    and drawing the selection must leave no WebGL error
  try {
    for ( let i = 0; i < 20 && gl.getError() !== gl.NO_ERROR; i ++ ) { /* clear old errors */ }
    viewer.select( 'mandible' );
    drawFinished();
    const err = gl.getError();
    const g = R.env.gl || {};
    const stencilOk = g.stencil !== false && ! ( typeof g.stencilBits === 'number' && g.stencilBits < 8 );
    C.select = { ok: err === gl.NO_ERROR && stencilOk, glError: err, xray: !! viewer.xray.visible, stencil: g.stencil, stencilBits: g.stencilBits };
  } catch ( e ) { C.select = { ok: false, error: errText( e ) }; }
  viewer.select( null );
  // 4. capture: a frame taken with toDataURL straight after a render matches readPixels
  //    (tracking protection can return a flat or noisy picture)
  try {
    viewer.view( 'home', 0 );
    viewer.renderNow();
    const cv = viewer.renderer.domElement, W = cv.width, H = cv.height;
    const pts = [];
    for ( let i = 1; i <= 9; i ++ ) for ( let j = 1; j <= 7; j ++ ) {
      const x = Math.floor( W * i / 10 ), yTop = Math.floor( H * j / 8 );
      pts.push( { x, yTop, gl: readPx( x, H - 1 - yTop ) } );
    }
    const c1 = now();
    let url = cv.toDataURL( 'image/png' );
    const capMs = now() - c1;
    const kB = Math.round( url.length / 1000 );
    const img = new Image();
    img.src = url;
    url = null;
    await offThread( img.decode ? img.decode() : new Promise( ( ok, bad ) => { img.onload = ok; img.onerror = bad; } ) );
    live( tok );
    const k = document.createElement( 'canvas' );
    k.width = k.height = 1;
    const ctx = k.getContext( '2d', { willReadFrequently: true } );
    ctx.imageSmoothingEnabled = false;
    let maxDiff = 0, opaque = 0, clearBad = 0;
    const seen = new Set();
    for ( const p of pts ) {
      ctx.clearRect( 0, 0, 1, 1 );
      ctx.drawImage( img, p.x, p.yTop, 1, 1, 0, 0, 1, 1 );
      const d = ctx.getImageData( 0, 0, 1, 1 ).data;
      seen.add( d[ 0 ] + ',' + d[ 1 ] + ',' + d[ 2 ] + ',' + d[ 3 ] );
      if ( p.gl[ 3 ] === 255 ) {
        opaque ++;
        maxDiff = Math.max( maxDiff, Math.abs( d[ 0 ] - p.gl[ 0 ] ), Math.abs( d[ 1 ] - p.gl[ 1 ] ), Math.abs( d[ 2 ] - p.gl[ 2 ] ), 255 - d[ 3 ] );
      } else if ( p.gl[ 3 ] === 0 && d[ 3 ] > 8 ) clearBad ++;
    }
    img.src = '';
    C.capture = { ok: opaque >= 5 && maxDiff <= 3 && clearBad === 0, maxDiff, points: pts.length, opaquePoints: opaque, clearMismatch: clearBad, distinct: seen.size, ms: r0( capMs ), kB };
  } catch ( e ) { if ( e instanceof Cancelled ) throw e; C.capture = { ok: false, error: errText( e ) }; }
  // 5. a 2D canvas returns exactly the colours drawn into it (solid fills, and the pixels of a
  //    lossless image: what picking on pictures with a colour-ID map needs), the same on a second read
  try {
    const k = document.createElement( 'canvas' );
    k.width = 4; k.height = 2;
    const ctx = k.getContext( '2d', { willReadFrequently: true } );
    const cols = [ [ 0x12, 0x34, 0x56 ], [ 0xFE, 0xDC, 0xBA ], [ 0x00, 0xFF, 0x7F ], [ 0x80, 0x80, 0x80 ] ];
    cols.forEach( ( c, i ) => { ctx.fillStyle = 'rgb(' + c.join( ',' ) + ')'; ctx.fillRect( i, 0, 1, 1 ); } );
    const a = ctx.getImageData( 0, 0, 4, 1 ).data, b = ctx.getImageData( 0, 0, 4, 1 ).data;
    let diff = 0, stable = true;
    cols.forEach( ( c, i ) => { for ( let ch = 0; ch < 3; ch ++ ) diff = Math.max( diff, Math.abs( a[ 4 * i + ch ] - c[ ch ] ) ); diff = Math.max( diff, 255 - a[ 4 * i + 3 ] ); } );
    for ( let i = 0; i < a.length; i ++ ) if ( a[ i ] !== b[ i ] ) stable = false;
    C.canvas2d = { ok: diff === 0 && stable, maxDiff: diff, stable };
    // the image: 16 pixels, drawn 1:1, every one must come back exactly
    const img = new Image();
    img.src = PNG16;
    await offThread( img.decode ? img.decode() : new Promise( ( ok, bad ) => { img.onload = ok; img.onerror = bad; } ) );
    live( tok );
    const m = document.createElement( 'canvas' );
    m.width = 4; m.height = 4;
    const mc = m.getContext( '2d', { willReadFrequently: true } );
    mc.imageSmoothingEnabled = false;
    mc.drawImage( img, 0, 0 );
    const d = mc.getImageData( 0, 0, 4, 4 ).data;
    let wrong = 0, imgDiff = 0;
    PNG16_COLOURS.forEach( ( c, i ) => {
      const want = [ ( c >> 16 ) & 255, ( c >> 8 ) & 255, c & 255, 255 ];
      let dd = 0;
      for ( let ch = 0; ch < 4; ch ++ ) dd = Math.max( dd, Math.abs( d[ 4 * i + ch ] - want[ ch ] ) );
      if ( dd ) wrong ++;
      imgDiff = Math.max( imgDiff, dd );
    } );
    C.canvas2d.imagePixelsWrong = wrong;
    C.canvas2d.imageMaxDiff = imgDiff;
    C.canvas2d.ok = C.canvas2d.ok && wrong === 0;
  } catch ( e ) {
    if ( e instanceof Cancelled ) throw e;
    C.canvas2d = Object.assign( C.canvas2d || {}, { ok: false, error: errText( e ) } );
  }
  viewer.view( 'home', 0 );
  // a loss of the 3D context during these checks makes the 3D ones unreliable
  if ( viewer.contextLost !== c0 || lostNow() ) C.contextLost = true;
}

// e. Medium without outlines
async function stepNoOutlines( R, tok ) {
  viewer.setOutlines( false );
  try { await measure( R, tok, 'M0', SEC.M0 ); } finally { if ( viewer ) viewer.setOutlines( true ); }
}

// f. the app drops to the low pixel ratio while the camera moves and returns to the high one at
//    rest; each switch re-allocates the drawing buffer. Timed from the switch until its first
//    frame is finished; a plain finished frame at each ratio for comparison.
async function stepRatio( R, tok ) {
  const lo = viewer.lowRatio, hi = viewer.highRatio;
  const S = R.ratioSwitch = { applicable: lo !== hi, low: lo, high: hi };
  if ( lo === hi ) return;
  const c0 = viewer.contextLost;
  viewer.view( 'home', 0 );
  viewer.setRatioNow( hi );
  drawFinished();
  const times = [], plain = { lo: [], hi: [] };
  let target = lo;
  for ( let i = 0; i < 6; i ++ ) {
    await frame();
    live( tok );
    const t0 = now();
    viewer.setRatioNow( target );
    drawFinished();
    times.push( now() - t0 );
    for ( let k = 0; k < 2; k ++ ) {
      await frame();
      live( tok );
      const t1 = now();
      drawFinished();
      plain[ target === lo ? 'lo' : 'hi' ].push( now() - t1 );
    }
    target = target === lo ? hi : lo;
  }
  const med = ( a ) => { const s = [ ...a ].sort( ( x, y ) => x - y ); return s.length ? ( s[ ( s.length - 1 ) >> 1 ] + s[ s.length >> 1 ] ) / 2 : null; };
  if ( viewer.contextLost !== c0 || lostNow() ) { S.contextLost = true; return; } // nothing was drawn: no figures
  Object.assign( S, { times: times.map( r1 ), median: r1( med( times ) ), worst: r1( Math.max( ...times ) ), plainLow: r1( med( plain.lo ) ), plainHigh: r1( med( plain.hi ) ) } );
}

// g. Low and Full: load (download, parse), then measure
async function stepLevel( R, tok, level, code ) {
  saveMarker( level, '', 'download' );
  let dl = await downloadLevel( level, tok );
  saveMarker( level );
  const t0 = now();
  const info = await install( level, dl ); // the previous level's geometry is freed here
  live( tok );
  const rec = R.load[ level ] = loadRecord( dl, info, now() - t0 );
  dl = null;
  viewer.view( 'home', 0 );
  const f0 = now();
  drawFinished();
  rec.firstRenderMs = r0( now() - f0 );
  await waitFor( () => viewer.treesReady, 20000 ); // no pick-tree building during the measurement
  live( tok );
  rec.treeMs = r0( viewer.treeMs );
  await measure( R, tok, code, SEC[ code ] );
}

// Medium back on screen (from the kept download), one skull
async function ensureMedium( tok ) {
  if ( viewer.level === 'medium' ) return;
  const buffer = mediumBuffer || ( await downloadLevel( 'medium', tok ) ).buffer;
  live( tok );
  mediumBuffer = buffer;
  await install( 'medium', { buffer, downloadMs: 0, bytes: buffer.byteLength } );
  live( tok );
  viewer.view( 'home', 0 );
  drawFinished();
  await waitFor( () => viewer.treesReady, 15000 );
  live( tok );
}

// h. heavier loads: 2, 4 and 8 skulls on Medium (stops going heavier under 15 fps moving)
async function stepStress( R, tok, n ) {
  await ensureMedium( tok );
  viewer.setStress( n, false );
  viewer.controls.maxDistance = Math.max( 2.4, viewer.fitDistance() * viewer.stressScale * 2 );
  viewer.view( 'home', 0 );
  drawFinished();
  try {
    const { run } = await measure( R, tok, n + 'x', SEC.S );
    // a valid moving phase under 15 fps stops the heavier loads; so does a phase that a very
    // slow device could not finish (see phaseOut)
    const m = run.phases[ 0 ];
    if ( m.valid ? ! ( m.fps >= 15 ) : m.slowSuspect ) stressStopped = 'too-slow';
  } finally {
    if ( viewer && ! DT.finished ) {
      viewer.setStress( 1, false );
      viewer.controls.maxDistance = 2.4;
      viewer.view( 'home', 0 );
    }
  }
}

// i. the picture view of the later app: fetch, decode and draw one 2048 x 1536 JPEG
async function stepPicture( R, tok ) {
  const url = 'test-assets/picture_2048.jpg';
  const P = R.picture = { ok: false };
  const t0 = now();
  let blob;
  try {
    const res = await fetch( url, tok.ctrl ? { signal: tok.ctrl.signal } : {} );
    if ( ! res.ok ) throw new Error( 'HTTP ' + res.status + ' for ' + DT.shortName( url ) );
    blob = await res.blob();
  } catch ( e ) {
    if ( tok.dead ) throw new Cancelled();
    throw dataErr( e );
  }
  live( tok );
  P.fetchMs = r0( now() - t0 );
  P.bytes = blob.size;
  Object.assign( P, await timingOf( url ) );
  live( tok );
  const objUrl = URL.createObjectURL( blob );
  const img = new Image();
  let k = null;
  try {
    const t1 = now();
    img.src = objUrl;
    await offThread( img.decode ? img.decode() : new Promise( ( ok, bad ) => { img.onload = ok; img.onerror = bad; } ) );
    P.decodeMs = r0( now() - t1 );
    live( tok );
    P.size = img.naturalWidth + 'x' + img.naturalHeight;
    // drawn to fill the screen, as a full-screen picture view would
    k = document.createElement( 'canvas' );
    const d = window.devicePixelRatio || 1;
    k.width = Math.min( 4096, Math.round( innerWidth * d ) );
    k.height = Math.min( 4096, Math.round( innerHeight * d ) );
    const ctx = k.getContext( '2d' );
    const s = Math.min( k.width / img.naturalWidth, k.height / img.naturalHeight );
    const t2 = now();
    ctx.drawImage( img, ( k.width - img.naturalWidth * s ) / 2, ( k.height - img.naturalHeight * s ) / 2, img.naturalWidth * s, img.naturalHeight * s );
    ctx.getImageData( k.width >> 1, k.height >> 1, 1, 1 ); // waits until the drawing is done
    P.drawMs = r0( now() - t2 );
    P.canvas = k.width + 'x' + k.height;
    if ( window.createImageBitmap ) {
      const t3 = now();
      const bm = await offThread( createImageBitmap( blob ) );
      P.bitmapMs = r0( now() - t3 );
      if ( bm.close ) bm.close();
      live( tok );
    }
    P.ok = img.naturalWidth === 2048 && img.naturalHeight === 1536;
  } finally {
    if ( k ) { k.width = 0; k.height = 0; } // free the picture memory at once
    img.src = '';
    URL.revokeObjectURL( objUrl );
  }
}

// i. can a 4096 x 4096 2D canvas be made and drawn to (released at once)
async function stepCanvas4096( R ) {
  const B = R.canvas4096 = { ok: false };
  const k = document.createElement( 'canvas' );
  try {
    const t0 = now();
    k.width = 4096; k.height = 4096;
    const ctx = k.getContext( '2d' );
    if ( ! ctx ) { B.error = 'no 2D context'; return; }
    ctx.fillStyle = 'rgb(51,102,204)';
    ctx.fillRect( 4000, 4000, 96, 96 );
    const d = ctx.getImageData( 4095, 4095, 1, 1 ).data;
    B.ms = r0( now() - t0 );
    B.ok = Math.abs( d[ 0 ] - 51 ) <= 1 && Math.abs( d[ 1 ] - 102 ) <= 1 && Math.abs( d[ 2 ] - 204 ) <= 1 && d[ 3 ] === 255;
    if ( ! B.ok ) B.error = 'read back ' + Array.from( d ).join( ',' );
  } finally { k.width = 0; k.height = 0; }
}

// j. browser features, each guarded so that none can stop the run
function idbProbe() {
  return new Promise( ( resolve, reject ) => {
    if ( ! window.indexedDB ) { resolve( { ok: false, error: 'no indexedDB' } ); return; }
    const t0 = now(), name = 'devtest-probe';
    const req = indexedDB.open( name, 1 );
    req.onupgradeneeded = () => req.result.createObjectStore( 's' );
    req.onerror = () => reject( req.error || new Error( 'open failed' ) );
    req.onblocked = () => reject( new Error( 'open blocked' ) );
    req.onsuccess = () => {
      const db = req.result;
      let ended = false;
      const finish = ( ok, error ) => {
        if ( ended ) return;
        ended = true;
        try { db.close(); } catch ( e ) { /* closed */ }
        const del = indexedDB.deleteDatabase( name );
        const done = () => resolve( { ok, ms: r0( now() - t0 ), ...( error ? { error } : {} ) } );
        del.onsuccess = done; del.onerror = done; del.onblocked = done;
      };
      try {
        const blob = new Blob( [ new Uint8Array( 1024 ).fill( 7 ) ], { type: 'application/octet-stream' } );
        const tx = db.transaction( 's', 'readwrite' );
        tx.objectStore( 's' ).put( blob, 'k' );
        tx.onerror = ( e ) => finish( false, errText( ( e && e.target && e.target.error ) || tx.error || 'request failed' ) );
        // a failure at commit time (for example a full disk, or a browser that refuses to store
        // a Blob) fires only "abort": without this the probe would end as a time-out
        tx.onabort = () => finish( false, errText( tx.error || 'transaction aborted' ) );
        tx.oncomplete = () => {
          try {
            const get = db.transaction( 's', 'readonly' ).objectStore( 's' ).get( 'k' );
            get.onerror = () => finish( false, errText( get.error ) );
            get.onsuccess = async () => {
              const v = get.result;
              let ok = !! v && v.size === 1024;
              try { if ( ok && v.arrayBuffer ) { const b = new Uint8Array( await v.arrayBuffer() ); ok = b[ 0 ] === 7 && b[ 1023 ] === 7; } } catch ( e ) { ok = false; }
              finish( ok );
            };
          } catch ( e ) { finish( false, errText( e ) ); }
        };
      } catch ( e ) { finish( false, errText( e ) ); }
    };
  } );
}
async function stepFeatures( R, tok ) {
  const F = R.features = {};
  const guard = async ( name, fn, seconds = 4 ) => {
    try { F[ name ] = await withLimit( offThread( Promise.resolve().then( fn ) ), seconds, name ); } catch ( e ) { F[ name ] = { ok: false, error: errText( e ) }; }
    live( tok );
  };
  await guard( 'localStorage', () => {
    if ( DT.forced === 'storage' ) return false;
    localStorage.setItem( 'devtest.feature', '1' );
    const ok = localStorage.getItem( 'devtest.feature' ) === '1';
    localStorage.removeItem( 'devtest.feature' );
    return ok;
  } );
  if ( typeof F.localStorage !== 'boolean' ) F.localStorage = false;
  await guard( 'indexedDB', idbProbe, 6 );
  await guard( 'storage', async () => {
    const s = navigator.storage;
    if ( ! s ) return { api: false };
    // persisted() is false on every site that has not asked for it; whether it can be asked for
    // (persist present) is what the later app needs to know
    const o = { api: true, persistApi: typeof s.persist === 'function' };
    if ( s.estimate ) { const e = await s.estimate(); o.quotaMB = r0( e.quota / 1e6 ); o.usageMB = r1( e.usage / 1e6 ); }
    if ( s.persisted ) o.persisted = await s.persisted();
    return o;
  } );
  const has = ( o, k ) => { try { return !! o && k in o; } catch ( e ) { return false; } };
  const PE = window.PointerEvent ? PointerEvent.prototype : null;
  // The name alone says too little: Safari 16.4 to 16.x has OffscreenCanvas for 2D only.
  const offCtx = ( kind ) => {
    try {
      if ( ! has( window, 'OffscreenCanvas' ) ) return false;
      const x = new OffscreenCanvas( 1, 1 ).getContext( kind );
      const lose = x && x.getExtension ? x.getExtension( 'WEBGL_lose_context' ) : null;
      if ( lose ) lose.loseContext(); // only a probe: the context is given back at once
      return !! x;
    } catch ( e ) { return false; }
  };
  Object.assign( F, {
    serviceWorker: has( navigator, 'serviceWorker' ), cacheApi: has( window, 'caches' ),
    share: has( navigator, 'share' ), clipboardText: !! ( navigator.clipboard && navigator.clipboard.writeText ),
    clipboardImage: !! ( navigator.clipboard && navigator.clipboard.write && window.ClipboardItem ),
    // the pressure field exists wherever Pointer Events exist: real pen pressure is measured only in the pen box
    pointerEvents: !! PE, pointerPressureField: has( PE, 'pressure' ), coalesced: has( PE, 'getCoalescedEvents' ),
    wakeLock: has( navigator, 'wakeLock' ), createImageBitmap: has( window, 'createImageBitmap' ),
    offscreenCanvas: offCtx( '2d' ), offscreenWebgl2: offCtx( 'webgl2' ), decompressionStream: has( window, 'DecompressionStream' ),
  } );
  await guard( 'shareFiles', () => {
    if ( ! navigator.canShare ) return false;
    const f = new File( [ new Uint8Array( [ 137, 80, 78, 71, 13, 10, 26, 10 ] ) ], 'result.png', { type: 'image/png' } );
    return !! navigator.canShare( { files: [ f ] } );
  } );
  if ( typeof F.shareFiles !== 'boolean' ) F.shareFiles = false;
  const list = R.glExtensions || [];
  F.ext = {};
  for ( const x of [ 'KHR_parallel_shader_compile', 'EXT_color_buffer_float', 'WEBGL_compressed_texture_astc', 'WEBGL_compressed_texture_etc', 'WEBGL_compressed_texture_s3tc' ] ) F.ext[ x ] = list.includes( x );
}

// back to the default state: Medium, one skull, outlines on
async function stepRestore( R, tok ) {
  if ( viewer.stressCount !== 1 ) viewer.setStress( 1, false );
  viewer.controls.maxDistance = 2.4;
  await ensureMedium( tok );
  viewer.setOutlines( true );
  viewer.select( null );
  viewer.setRatioNow( viewer.highRatio );
  viewer.view( 'home', 0 );
  drawFinished();
}

// ---- progress panel ----
let prog = null;
function estimateOf( id, plan ) {
  const s = STEPS[ id ];
  let e = s.est;
  if ( s.dl && manifest ) e += manifest.levels[ s.dl ].bytes / ( prog && prog.rate ? prog.rate : 1e6 ); // 1 MB/s until measured
  else if ( s.dl ) e += { medium: 2.6, low: 1.5, full: 5 }[ s.dl ];
  return plan.skip.includes( id ) ? 0 : e;
}
function startProgress( plan ) {
  prog = { plan, done: 0, cur: null, curStart: 0, rate: 0, dl: null, longTimer: 0 };
}
function drawProgress() {
  if ( ! prog || DT.finished ) return;
  let total = 0, before = 0, curEst = 0;
  let passed = true;
  for ( const u of DT.UNITS ) {
    const e = estimateOf( u.id, prog.plan );
    total += e;
    if ( u.id === prog.cur ) { passed = false; curEst = e; } else if ( passed ) before += e;
  }
  const inCur = prog.cur ? Math.min( ( now() - prog.curStart ) / 1000, curEst * 0.95 ) : 0;
  const frac = total ? Math.min( 1, ( before + inCur ) / total ) : 0;
  $( 'run-bar-fill' ).style.width = ( frac * 100 ).toFixed( 1 ) + '%';
  $( 'run-bar' ).setAttribute( 'aria-valuenow', String( Math.round( frac * 100 ) ) );
  const left = Math.max( 0, total - before - inCur );
  let s = left > 90 ? t( 'run_left_min', { n: Math.ceil( left / 60 ) } ) : t( 'run_left_s', { n: Math.max( 5, Math.ceil( left / 5 ) * 5 ) } );
  // a step that has run 8 s past its estimate (a slow device): no time left is promised
  if ( prog.cur && ! prog.dl && ( now() - prog.curStart ) / 1000 > curEst + 8 ) s = t( 'run_longer' );
  // during a download: the megabytes received so far (a stalled download is visible)
  if ( prog.dl ) s = ( prog.dl.got / 1e6 ).toFixed( 1 ) + ( prog.dl.total ? ' / ' + ( prog.dl.total / 1e6 ).toFixed( 1 ) : '' ) + ' MB · ' + s;
  $( 'run-left' ).textContent = s;
}
function showStep( id ) {
  prog.cur = id;
  prog.curStart = now();
  // on a slow device the animation frames that redraw the panel are rare: one redraw just after
  // the step has run 8 s past its estimate
  clearTimeout( prog.longTimer );
  prog.longTimer = setTimeout( drawProgress, ( estimateOf( id, prog.plan ) + 8.5 ) * 1000 );
  const n = { stress2: 2, stress4: 4, stress8: 8 }[ id ];
  $( 'run-step' ).textContent = n ? t( 'run_stress', { n } ) : t( 'run_' + id );
  drawProgress();
}

// ---- storage after every step ----
// phase 'download': the step was downloading (a stop then is not blamed on memory)
function saveMarker( unit, reason = '', phase = '' ) {
  if ( ! R || DT.finished ) return;
  DT.store.set( 'devtest.marker', { schema: DT.schema, runId: R.runId, unit, at: Date.now(), reason, phase } );
}
function saveResult() {
  DT.store.set( 'devtest.result', R );
  $( 'devtest-json' ).textContent = JSON.stringify( R ); // the hidden copy for automated checks: the run so far
}
// A run that follows a stop keeps what the stopped run had measured (also under devtest.previous):
// its valid runs and load figures appear, marked, where the new run has none.
function carryPrevious( marker ) {
  const S = DT.readStored( 'devtest.result' );
  if ( ! marker || ! S || S.status !== 'running' ) return null;
  DT.store.set( 'devtest.previous', S );
  const older = S.previous || { runs: [], load: {} };
  const runs = ( S.runs || [] ).filter( ( r ) => r.valid );
  for ( const r of older.runs || [] ) if ( ! runs.some( ( x ) => x.id === r.id ) ) runs.push( r );
  return {
    runId: S.runId, startedUtc: S.startedUtc, stoppedAt: marker.unit, reason: marker.reason || '', phase: marker.phase || '',
    runs, load: Object.assign( {}, older.load || {}, S.load || {} ), ratioSwitch: S.ratioSwitch || older.ratioSwitch || null,
  };
}

// ---- the page being hidden, left or resized during the run ----
function onVisibility() {
  if ( document.visibilityState === 'hidden' && running && ! aborted ) {
    aborted = 'hidden';
    if ( R && R.current ) saveMarker( R.current, 'hidden' ); // if the page is killed now, the next load can tell why
  }
}
function onResize() {
  resizes ++;
  if ( R && R.current ) { const u = R.units.find( ( x ) => x.id === R.current ); if ( u ) u.resized = true; }
  if ( viewer && ! DT.finished ) applyInsets(); // a turned iPad: the free area of the other orientation from the next run on
}
const noGesture = ( e ) => e.preventDefault();

// ---- the run ----
// Whatever goes wrong, the run ends on a result screen (never stuck on the progress panel).
function run( plan ) {
  return runSteps( plan ).catch( ( e ) => {
    try {
      if ( ! R || DT.finished ) throw e;
      R.runnerError = noUrls( String( ( e && e.stack ) || e ) ).slice( 0, 600 );
      R.status = 'complete';
      finish( R );
    } catch ( e2 ) {
      DT.no3d( 'the test itself failed: ' + errText( e ) );
    }
  } );
}
async function runSteps( plan ) {
  if ( running || DT.finished ) return; // a second start does nothing
  running = true;
  plan = { kind: plan && plan.kind || 'full', skip: ( plan && plan.skip ) || [] };
  R = {
    schema: DT.schema, page: DT.version, runId: Math.random().toString( 36 ).slice( 2, 10 ), status: 'running', demo: false, quick: Q, auto: DT.auto,
    plan, previousStop: DT.stoppedMarker ? { unit: DT.stoppedMarker.unit, reason: DT.stoppedMarker.reason || '', phase: DT.stoppedMarker.phase || '' } : null,
    previous: carryPrevious( DT.stoppedMarker ),
    startedUtc: new Date().toISOString(), warmSec: SEC.warm, env: null, load: {}, firstPicture: null, shader: null, parts: null, code: null,
    checks: {}, runs: [], ratioSwitch: null, picture: null, canvas4096: null, features: null, glExtensions: [], wakeLock: null, contextLoss: null,
    units: [], errors: [], windowErrors: [], pen: null,
  };
  const startedAt = now();
  document.addEventListener( 'visibilitychange', onVisibility );
  window.addEventListener( 'pagehide', onVisibility );
  window.addEventListener( 'resize', onResize );
  document.addEventListener( 'gesturestart', noGesture );
  document.addEventListener( 'touchmove', noGesture, { passive: false } );
  checkClock();
  // keep the screen on during the run where the browser allows it
  R.wakeLock = { present: 'wakeLock' in navigator, obtained: false };
  if ( R.wakeLock.present ) {
    try { wake = await withLimit( offThread( navigator.wakeLock.request( 'screen' ) ), 3, 'wake lock' ); R.wakeLock.obtained = true; } catch ( e ) { R.wakeLock.error = errText( e ); }
  }
  startProgress( plan );
  // mediumOk: step b has put the Medium model on screen (the steps marked m need it)
  let have3d = true, broken = false, mediumOk = false;
  try {
    for ( const u of DT.UNITS ) {
      if ( aborted ) break;
      const spec = STEPS[ u.id ];
      const rec = { id: u.id, letter: u.letter, status: 'pending' };
      R.units.push( rec );
      // a 3D context that was lost and does not come back within 3 s: no more 3D steps
      if ( spec.needs3d && have3d && ! broken && ! plan.skip.includes( u.id ) && lostNow() ) {
        await waitFor( () => ! lostNow(), 3000 );
        if ( lostNow() ) { have3d = false; R.contextLostSkip = R.contextLostSkip || u.id; }
      }
      // a stress step gives its own reason before 'after-timeout', so that its row says why
      const why = plan.skip.includes( u.id ) ? 'after-stop' : ( spec.needs3d && ! have3d ) ? ( R.contextLostSkip ? 'context-lost' : 'no-model' )
        : ( spec.stress && stressStopped ) ? stressStopped : ( spec.needs3d && broken ) ? 'after-timeout' : ( u.m && ! mediumOk ) ? 'no-model' : '';
      if ( why ) { rec.status = 'skipped'; rec.why = why; continue; }
      checkClock(); // between steps only: never inside a timed section
      R.current = u.id;
      saveMarker( u.id );
      saveResult();
      showStep( u.id );
      const t0 = now();
      const tok = newToken();
      const c0 = viewer ? viewer.contextLost : 0;
      let settled = false;
      const work = Promise.resolve().then( () => spec.run( R, tok ) );
      work.then( () => { settled = true; }, () => { settled = true; } );
      try {
        await withLimit( work, spec.limit, 'step ' + u.id );
        rec.status = 'done';
      } catch ( e ) {
        if ( e instanceof No3d ) throw e;
        rec.status = e instanceof StepTimeout ? 'timeout' : 'error';
        rec.error = errText( e );
        R.errors.push( { unit: u.id, type: ( e && e.name ) || 'Error', message: rec.error, data: !! ( e && e.isData ) } );
        if ( e instanceof StepTimeout ) {
          rec.limit = spec.limit; // seconds: "could not be measured within N s"
          // cancel it: it stops at its next check point and its downloads are aborted
          tok.dead = true;
          if ( tok.ctrl ) tok.ctrl.abort();
          await Promise.race( [ work.catch( () => {} ), sleep( 15000 ) ] );
          // a 3D step still running in the background must not draw over the next one
          if ( ! settled && spec.needs3d ) broken = true;
        }
      }
      tok.dead = true;
      rec.ms = r0( now() - t0 );
      if ( viewer && viewer.contextLost !== c0 ) { rec.contextLost = true; noteContext( u.id ); }
      if ( u.id === 'env' && ! viewer ) have3d = false;
      if ( u.id === 'loadMedium' && rec.status !== 'done' ) have3d = false;
      if ( u.id === 'loadMedium' && rec.status === 'done' ) mediumOk = true;
      // one skull already under 15 fps, or very slow: more skulls tell nothing new; Medium out of
      // time: a lighter load than the stress steps did not finish
      if ( u.id === 'speedM' && ! stressStopped ) {
        const mr = R.runs.find( ( r ) => r.id === 'M' ), mv = mr && ! mr.contextLost ? mr.phases[ 0 ] : null;
        if ( rec.status === 'timeout' ) stressStopped = 'lighter-failed';
        else if ( mv && ( mv.valid ? mv.fps < 15 : mv.slowSuspect ) ) stressStopped = 'too-slow';
      }
      // a lighter load that ran out of time or failed: nothing heavier is tried
      if ( spec.stress && rec.status !== 'done' && ! stressStopped ) stressStopped = 'lighter-failed';
      if ( u.id === 'loadMedium' && R.load.medium && R.load.medium.downloadMs > 0 ) {
        const L = R.load.medium;
        prog.rate = L.bytes / ( ( isFinite( L.networkMs ) && L.networkMs > 0 ? L.networkMs : L.downloadMs ) / 1000 );
      }
      R.current = null;
      saveResult();
    }
  } catch ( e ) {
    if ( e instanceof No3d ) {
      cleanUp();
      $( 'stage' ).hidden = true;
      removeOwnMarker();
      DT.no3d( e.message );
      return;
    }
    R.runnerError = noUrls( String( ( e && e.stack ) || e ) ).slice( 0, 600 );
  }
  R.totalSec = r0( ( now() - startedAt ) / 1000 );
  R.endedUtc = new Date().toISOString();
  R.status = aborted ? 'interrupted' : 'complete';
  checkClock();
  R.virtualClock = virtualClock; // timings on a virtual clock are not real (headless test browsers)
  if ( viewer ) noteContext( R.contextLoss && R.contextLoss.firstLostIn || null );
  finish( R );
}

function cleanUp() {
  document.removeEventListener( 'visibilitychange', onVisibility );
  window.removeEventListener( 'pagehide', onVisibility );
  window.removeEventListener( 'resize', onResize );
  document.removeEventListener( 'gesturestart', noGesture );
  document.removeEventListener( 'touchmove', noGesture );
  if ( wake ) { wake.release().catch( () => {} ); wake = null; }
  if ( prog ) clearTimeout( prog.longTimer ); // the extra progress redraw is not needed after the run
}
// only this run's marker is removed (another tab may be running its own test)
function removeOwnMarker() {
  const m = DT.store.get( 'devtest.marker' );
  if ( ! m || ! R || m.runId === R.runId || ! m.runId ) DT.store.remove( 'devtest.marker' );
}
// The 3D view is not needed after the run ("Run again" reloads the page): its GPU memory is
// freed before the result is read and before "View the 3D model" opens a second 3D page.
function freeViewer() {
  if ( ! viewer ) return;
  const v = viewer;
  try { v.suspended = true; clearTimeout( v._restTimer ); clearTimeout( v._rafGuard ); cancelAnimationFrame( v._raf ); } catch ( e ) { /* gone */ }
  try { v.resizeObserver.disconnect(); } catch ( e ) { /* gone */ }
  try { v.controls.dispose(); } catch ( e ) { /* gone */ }
  // A 1 x 1 drawing buffer first: a browser may keep the buffer of a context that was lost on purpose.
  try { v.picture.drop(); v.renderer.setPixelRatio( 1 ); v.renderer.setSize( 1, 1, false ); } catch ( e ) { /* gone */ }
  try { v.renderer.dispose(); } catch ( e ) { /* gone */ }
  try { v.renderer.forceContextLoss(); } catch ( e ) { /* gone */ }
  // A fresh canvas element: the listeners on the old one hold the whole viewer (scene, geometry, pick trees).
  try { const c = $( 'view' ); c.replaceWith( c.cloneNode( false ) ); } catch ( e ) { /* gone */ }
  viewer = null; gl = null; mediumBuffer = null;
}

// Did the test itself work? (not: how did the device score)
function selfCheck( R, rendered ) {
  const problems = [];
  if ( R.runnerError ) problems.push( 'runner: ' + R.runnerError.split( '\n' )[ 0 ] );
  if ( ! rendered ) problems.push( 'the result screen could not be drawn' );
  if ( ! R.env ) problems.push( 'no device facts' );
  if ( R.units.length !== DT.UNITS.length && R.status === 'complete' ) problems.push( 'not every step was visited' );
  for ( const e of R.errors ) {
    if ( e.data ) continue; // a missing, cut or broken file, or the network: handled, not a fault of the test
    const code = /^(ReferenceError|SyntaxError|RangeError)$/.test( e.type ) || ( e.type === 'TypeError' && ! /fetch|load failed|network/i.test( e.message ) );
    if ( code ) problems.push( 'code error in ' + e.unit + ': ' + e.type + ': ' + e.message );
  }
  for ( const w of R.windowErrors ) if ( /devicetest/.test( w ) ) problems.push( 'window error: ' + w );
  // the text that "Copy the result" makes must build and end with the JSON
  try {
    const text = buildReport( R );
    if ( ! /\}$/.test( text ) ) problems.push( 'report text does not end with the JSON' );
    if ( DT.auto ) $( 'res-report' ).textContent = text; // automatic tests read it from the page
  } catch ( e ) { problems.push( 'report text: ' + errText( e ) ); }
  return { ok: ! problems.length, problems };
}

function finish( R ) {
  cleanUp();
  running = false;
  R.windowErrors = DT.errors.slice( 0, 30 ).map( noUrls );
  DT.finished = true;
  $( 'stage' ).hidden = true;
  freeViewer();
  let rendered = true;
  try { renderResult( R ); } catch ( e ) { rendered = false; R.renderError = errText( e ); }
  R.selfcheck = selfCheck( R, rendered );
  saveResult();
  removeOwnMarker(); // a run that ended normally leaves no marker: no false alarm
  DT.publish( R, R.selfcheck.ok );
}

// ---- stored results and demos ----
function showStored() {
  const S = DT.readStored( 'devtest.result' );
  if ( ! S ) { DT.show( 'start' ); return; }
  if ( S.status === 'running' ) {
    const pending = ( S.units || [] ).filter( ( u ) => u.status === 'pending' ).pop();
    S.stoppedAt = ( DT.stoppedMarker && DT.stoppedMarker.unit ) || ( pending && pending.id ) || '?';
    S.stoppedReason = ( DT.stoppedMarker && DT.stoppedMarker.reason ) || '';
    S.stoppedPhase = ( DT.stoppedMarker && DT.stoppedMarker.phase ) || '';
  }
  renderResult( S );
  DT.publish( S, true );
}
function showDemo( kind ) {
  const R = makeDemo( kind );
  renderResult( R );
  if ( DT.auto ) $( 'res-report' ).textContent = buildReport( R ); // automatic tests read it from the page
  DT.publish( R, true );
}

if ( DT && DT.forced !== 'nomodule' ) DT.moduleReady( { run, showStored, showDemo } );
