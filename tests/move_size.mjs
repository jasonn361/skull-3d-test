#!/usr/bin/env node
// The moving picture's size (js/movesize.js) on made-up devices: a fast one, one held back by the
// picture's size, one held back by the page's own work (a Play), one held back by the number of
// triangles, a very slow one, and a browser that draws in software. Run: node tests/move_size.mjs
// The last line is "MOVE SIZE: PASS" or "MOVE SIZE: FAIL".
import { MoveSize, moveText, readMove } from '../js/movesize.js';

let failed = 0, checks = 0;
const ok = ( pass, label, detail ) => { checks ++; if ( ! pass ) { failed ++; console.log( 'FAIL ' + label + ( detail !== undefined ? ' (' + detail + ')' : '' ) ); } };

const R = 1000 / 60, STEPS = 3;
const share = ( d ) => { const r = 2 - d / STEPS; return r * r / 4; }; // the picture's pixels at step d, of the sharp one's
// a screen that shows a frame at its next refresh: the frame's work rounded up to whole refreshes
const vsync = ( ms ) => Math.max( 1, Math.ceil( ms / R - 1e-9 ) ) * R;
// device( d, i ) gives the work of frame i at step d, in ms
const dev = {
  fast: () => 6,
  fill: ( d ) => 2 + 30 * share( d ), // the graphics chip, by pixels: 32, 22.8, 15.3, 9.5
  page: () => 45, // the page's own work: the same at every size
  mesh: ( d ) => 26 + 4 * share( d ), // triangles: 30 .. 27, always two refreshes
  heavy: ( d ) => 10 + 120 * share( d ), // 130 .. 40: the small picture helps and is still slow
  software: ( d ) => 150 + 750 * share( d ), // 900 .. 337 ms a frame, no refresh to wait for
};

// Runs `ms` of unbroken movement and returns what happened. log: [ time, step ] of every change.
function move( m, device, ms, S, raw = false ) {
  const t1 = S.now + ms;
  // (the first frame of a movement follows nothing: the viewer does not count it)
  S.now += raw ? device( m.step, S.i ++ ) : vsync( device( m.step, S.i ++ ) );
  while ( S.now < t1 ) {
    const dt = raw ? device( m.step, S.i ++ ) : vsync( device( m.step, S.i ++ ) );
    S.now += dt;
    S.frames[ m.step ] = ( S.frames[ m.step ] || 0 ) + 1;
    const d0 = m.step;
    if ( m.frame( dt, R, S.now ) ) {
      ok( m.step >= 0 && m.step <= STEPS && m.step !== d0, 'a change is a real one, inside the steps', d0 + ' to ' + m.step );
      S.log.push( [ Math.round( S.now ), m.step ] );
    } else ok( m.step === d0, 'no change is reported as none' );
  }
  return S;
}
const rest = ( S, ms ) => { S.now += ms; return S; };
const start = () => ( { now: 1000, i: 0, log: [], frames: {} } );
const steps = ( S ) => S.log.map( ( e ) => e[ 1 ] ).join( '' );

// 1. a fast device: nothing ever changes
{
  const m = new MoveSize(), S = start();
  move( m, dev.fast, 60000, S );
  ok( S.log.length === 0 && m.step === 0, 'a fast device stays sharp', steps( S ) );
  ok( JSON.stringify( m.save() ) === '{"d":0,"f":0,"n":0,"h":0}', 'a fast device has nothing to remember', JSON.stringify( m.save() ) );
}

// 2. held back by the picture's size: down to the step that is fast, tries of the step above ever rarer
{
  const m = new MoveSize(), S = start();
  move( m, dev.fill, 2000, S );
  ok( steps( S ) === '12' && m.step === 2 && m.mode === 'normal', 'the picture goes down to the first step that is fast', steps( S ) );
  ok( S.log[ 0 ][ 0 ] - 1000 < 400 && S.log[ 1 ][ 0 ] - S.log[ 0 ][ 0 ] >= 400, 'the first step comes at once, the next not before 0.4 s', JSON.stringify( S.log ) );
  ok( m.verdict === 'helped', 'a descent that ends at a fast step counts as one that helped', m.verdict );
  move( m, dev.fill, 12 * 60 * 1000, S );
  const ups = S.log.filter( ( e, i ) => i > 0 && e[ 1 ] < S.log[ i - 1 ][ 1 ] ).map( ( e ) => e[ 0 ] );
  const gaps = ups.slice( 1 ).map( ( t, i ) => Math.round( ( t - ups[ i ] ) / 1000 ) );
  ok( ups.length >= 5 && ups.length <= 7, 'in 12 minutes the step above is tried a handful of times, not every few seconds', ups.length + ' tries' );
  ok( gaps.every( ( g, i ) => i === 0 || g >= gaps[ i - 1 ] * 1.8 ), 'each failed try waits twice as long as the one before', gaps.join( ', ' ) + ' s' );
  ok( m.step === 2 || m.step === 1, 'and the picture is back at the step that holds' );
  const sharp = S.frames[ 0 ] || 0, all = Object.values( S.frames ).reduce( ( a, b ) => a + b, 0 );
  ok( sharp < 10 && ( S.frames[ 1 ] || 0 ) / all < 0.02, 'nearly every frame is drawn at the step that holds', JSON.stringify( S.frames ) );
  // the next visit begins where this one ended, and does not try the step above at once
  const saved = m.save();
  ok( saved.d === 2 && saved.f >= 4 && saved.n === 0, 'the step and the failed tries are kept for the next visit', JSON.stringify( saved ) );
  const m2 = new MoveSize( { start: readMove( moveText( m, new MoveSize() ) ).t } ), S2 = start();
  ok( m2.step === 2, 'the next visit begins at the step that held' );
  move( m2, dev.fill, 4 * 60 * 1000, S2 );
  ok( S2.log.length === 0, 'and tries nothing for its first minutes', JSON.stringify( S2.log.slice( 0, 4 ) ) );
  move( m2, dev.fill, 2 * 60 * 1000, S2 );
  ok( S2.log.length === 2 && steps( S2 ) === '12', 'then one try, which fails as before', JSON.stringify( S2.log ) );
  ok( m2.save().f === saved.f + 1, 'and counts as one more failure', m2.save().f + ' after ' + saved.f );
  // before the change: a visit began sharp and went down again every time
  const m3 = new MoveSize(), S3 = start();
  move( m3, dev.fill, 3000, S3 );
  ok( ( S3.frames[ 0 ] || 0 ) + ( S3.frames[ 1 ] || 0 ) > 20 && ( ( S2.frames[ 0 ] || 0 ) === 0 ), 'a visit that remembers draws no slow frames at the start (one that does not draws ' + ( ( S3.frames[ 0 ] || 0 ) + ( S3.frames[ 1 ] || 0 ) ) + ')' );
}

// 3. held back by the page's own work (a Play): the small picture buys nothing, so the picture stays sharp
{
  const m = new MoveSize(), S = start();
  move( m, dev.page, 4000, S );
  ok( steps( S ) === '1230' && m.step === 0, 'down to the smallest picture, then back to the sharp one', steps( S ) );
  ok( m.verdict === 'useless' && m.blocked( S.now ), 'the smaller picture is found to buy nothing', m.verdict );
  const t0 = S.log[ 0 ][ 0 ], t1 = S.log[ 3 ][ 0 ];
  ok( t1 - t0 < 2500, 'the trial is over in ' + ( t1 - t0 ) + ' ms' );
  const before = S.log.length;
  move( m, dev.page, 9 * 60 * 1000, S );
  ok( S.log.length === before && m.step === 0, 'for the next minutes the picture stays sharp, nothing is tried', steps( S ) );
  move( m, dev.page, 3 * 60 * 1000, S );
  ok( steps( S ) === '12301230' && m.step === 0, 'after 10 minutes one more trial, with the same end', steps( S ) );
  const at = S.now;
  move( m, dev.page, 17 * 60 * 1000, S ); // (the second trial ended about two minutes before `at`)
  ok( steps( S ) === '12301230', 'and then none for 20 minutes', steps( S ) + ' ' + Math.round( ( S.now - at ) / 60000 ) + ' min' );
  ok( JSON.stringify( m.save() ) === '{"d":0,"f":0,"n":2,"h":0}', 'what the next visit gets', JSON.stringify( m.save() ) );
  const blurred = ( S.frames[ 1 ] || 0 ) + ( S.frames[ 2 ] || 0 ) + ( S.frames[ 3 ] || 0 ), all = blurred + S.frames[ 0 ];
  ok( blurred / all < 0.01, 'the picture was sharp in ' + ( 100 - 100 * blurred / all ).toFixed( 2 ) + ' % of the frames (before: soft in nearly all)' );
  // the next visit: sharp, no trial in its first 10 minutes
  const m2 = new MoveSize( { start: m.save() } ), S2 = start();
  move( m2, dev.page, 9 * 60 * 1000, S2 );
  ok( S2.log.length === 0 && m2.step === 0, 'the next visit stays sharp for its first minutes', steps( S2 ) );
}

// 4. held back by the triangles: every size takes two refreshes
{
  const m = new MoveSize(), S = start();
  move( m, dev.mesh, 5000, S );
  ok( steps( S ) === '1230' && m.verdict === 'useless', 'a view held back by its triangles stays sharp', steps( S ) );
}

// 5. very slow, and the small picture helps: it is kept, and not judged again and again
{
  const m = new MoveSize(), S = start();
  move( m, dev.heavy, 6000, S );
  ok( steps( S ) === '12303' && m.step === 3 && m.verdict === 'helped', 'the smallest picture is kept when it is clearly faster', steps( S ) );
  move( m, dev.heavy, 8 * 60 * 1000, S );
  ok( steps( S ) === '12303', 'and is not judged again for minutes', steps( S ) );
  move( m, dev.heavy, 3 * 60 * 1000, S );
  ok( steps( S ) === '1230303', 'after 10 minutes once more', steps( S ) );
  ok( m.save().d === 3 && m.save().h === 1, 'the next visit begins at the smallest picture', JSON.stringify( m.save() ) );
  const m2 = new MoveSize( { start: m.save() } ), S2 = start();
  move( m2, dev.heavy, 9 * 60 * 1000, S2 );
  ok( S2.log.length === 0 && m2.step === 3, 'and does not judge it again in its first minutes', steps( S2 ) );
  move( m2, dev.heavy, 2 * 60 * 1000, S2 );
  ok( steps( S2 ) === '03' && m2.step === 3, 'then once', steps( S2 ) );
  // without that memory a visit that begins at the smallest picture judges it at once
  const m3 = new MoveSize( { start: { d: 3 } } ), S3 = start();
  move( m3, dev.heavy, 5000, S3 );
  ok( steps( S3 ) === '03' && m3.verdict === 'helped', 'a visit that begins at the smallest picture and knows no verdict asks once', steps( S3 ) );
  // ... and finds out when the small picture no longer buys anything (the page's own work now)
  const m4 = new MoveSize( { start: { d: 3 } } ), S4 = start();
  move( m4, dev.page, 5000, S4 );
  ok( steps( S4 ) === '0' && m4.step === 0 && m4.verdict === 'useless', 'or goes back to the sharp picture when the small one buys nothing', steps( S4 ) );
}

// 6. one hitch on a fast device: at most one step, soon back, nothing remembered
{
  const m = new MoveSize(), S = start();
  move( m, ( d, i ) => ( i === 100 || i === 101 ? 120 : 6 ), 8000, S );
  ok( ( steps( S ) === '10' || steps( S ) === '' ) && m.step === 0, 'a hitch costs one step at most, and it comes back', steps( S ) );
  move( m, dev.fast, 7000, S );
  ok( JSON.stringify( m.save() ) === '{"d":0,"f":0,"n":0,"h":0}', 'and leaves nothing behind', JSON.stringify( m.save() ) );
}

// 7. a step up that fails a few seconds later still counts as failed (it used to go up and down for good)
{
  // fast for 3 s after every step up, then slow: the border case
  let since = 0;
  const border = ( d ) => ( d === 0 ? ( ++ since > 180 ? 30 : 6 ) : ( since = 0, 6 ) );
  const m = new MoveSize(), S = start();
  move( m, border, 5 * 60 * 1000, S );
  const downs = S.log.filter( ( e ) => e[ 1 ] === 1 ).length;
  ok( downs >= 4 && downs <= 6, 'a picture on the border changes a few times in 5 minutes (' + downs + '; 60 before)', steps( S ) );
}

// 8. a pause in the middle of the control: no verdict, back to the small picture, judged later
{
  const m = new MoveSize(), S = start();
  move( m, dev.page, 1500, S );
  ok( m.mode === 'control' && m.step === 0, 'the control has begun', m.mode + ' ' + m.step );
  rest( S, 3000 );
  move( m, dev.page, 200, S );
  ok( m.mode === 'normal' && m.step === 3 && m.verdict === '' && ! m.blocked( S.now ), 'a pause ends it without a verdict', m.mode + ' ' + m.step + ' ' + m.verdict );
  move( m, dev.page, 20000, S );
  ok( m.step === 3 && m.verdict === '', 'the next control waits', steps( S ) );
  move( m, dev.page, 15000, S );
  ok( m.step === 0 && m.verdict === 'useless', 'and then comes to its end', steps( S ) );
}

// 9. short strokes with pauses: the descent goes on where it stopped (no step is taken back by a pause)
{
  const m = new MoveSize(), S = start();
  for ( let i = 0; i < 12; i ++ ) { move( m, dev.fill, 700, S ); rest( S, 1500 ); }
  // (26 s: the step above is tried once at the start and once after its first wait of 20 s)
  ok( steps( S ).startsWith( '12' ) && /^12(12){0,2}$/.test( steps( S ) ) && m.step === 2, 'short strokes reach the step that holds and stay there', steps( S ) );
}

// 10. a browser that draws in software: the small picture is kept
{
  const m = new MoveSize(), S = start();
  move( m, dev.software, 40000, S, true );
  ok( m.step === 3 && m.verdict === 'helped', 'software drawing: the smallest picture is kept', steps( S ) + ' ' + m.verdict );
  ok( ( S.frames[ 0 ] || 0 ) <= 14, 'with few frames at the sharp size', JSON.stringify( S.frames ) );
  // frames too long to measure (over 1.8 s): no verdict against the small picture
  const m2 = new MoveSize(), S2 = start();
  move( m2, ( d ) => ( d === 3 ? 700 : 2600 ), 120000, S2, true );
  ok( m2.step === 3 && m2.verdict === 'helped', 'frames too long to measure never count against the small picture', steps( S2 ) );
}

// 11. what is carried is checked piece by piece
{
  for ( const bad of [ null, 5, 'x', [], { d: 9 }, { d: - 1, f: - 2, n: 1.5 }, { d: '2', f: null, n: {} } ] ) {
    const m = new MoveSize( { start: bad } );
    ok( m.step === 0 && JSON.stringify( m.save() ) === '{"d":0,"f":0,"n":0,"h":0}', 'a malformed start counts as nothing learned', JSON.stringify( bad ) );
  }
  const m = new MoveSize( { start: { d: 1, f: 400, n: 3 } } );
  ok( JSON.stringify( m.save() ) === '{"d":1,"f":9,"n":3,"h":0}', 'counts are capped', JSON.stringify( m.save() ) );
  ok( readMove( 'nonsense' ) === null && readMove( '' ) === null && readMove( '{"v":2}' ) === null && readMove( '[1]' ) === null, 'a malformed text is nothing' );
  const r = readMove( '{"v":1,"t":{"d":2,"f":1,"n":0,"x":7},"p":[1]}' );
  ok( r && r.t.d === 2 && r.t.x === undefined && r.p === null, 'only the known pieces are read', JSON.stringify( r ) );
  ok( ! new MoveSize().frame( NaN, R, 5 ) && ! new MoveSize().frame( 10, 0, 5 ) && ! new MoveSize().frame( 10, R, NaN ), 'a frame without a time is ignored' );
}

// 12. the same calls give the same answers; no two changes within 0.4 s; whatever the frames
{
  let seed = 12345;
  const rnd = () => ( seed = ( seed * 1103515245 + 12345 ) & 0x7fffffff ) / 0x7fffffff;
  for ( let run = 0; run < 300; run ++ ) {
    const kind = run % 5, base = 4 + rnd() * 60, a = new MoveSize( { start: { d: run % 4, f: run % 3, n: run % 2 } } ), b = new MoveSize( { start: { d: run % 4, f: run % 3, n: run % 2 } } );
    let now = 500, last = - 1e9, bad = '';
    for ( let i = 0; i < 4000 && ! bad; i ++ ) {
      let dt = kind === 0 ? base : kind === 1 ? base * ( 0.3 + share( a.step ) ) : kind === 2 ? 5 + rnd() * 80 : kind === 3 ? ( rnd() < 0.05 ? 400 : 8 ) : base * ( 0.5 + rnd() );
      if ( rnd() < 0.01 ) now += 3000 * rnd(); // a pause
      now += dt;
      const d0 = a.step, ch = a.frame( dt, R, now ), ch2 = b.frame( dt, R, now );
      if ( ch !== ch2 || a.step !== b.step ) bad = 'two runs differ at frame ' + i;
      if ( a.step < 0 || a.step > STEPS || ! Number.isInteger( a.step ) ) bad = 'step ' + a.step;
      if ( ch && Math.abs( a.step - d0 ) !== 1 && a.mode === 'normal' && a.verdict === '' && a.step !== STEPS ) bad = 'a jump from ' + d0 + ' to ' + a.step + ' outside a judgement';
      if ( ch ) { if ( now - last < 400 - 1e-6 ) bad = 'two changes ' + ( now - last ).toFixed( 0 ) + ' ms apart'; last = now; }
      const s = a.save();
      if ( ! ( s.d >= 0 && s.d <= STEPS && s.f >= 0 && s.f <= 9 && s.n >= 0 && s.n <= 9 ) ) bad = 'save ' + JSON.stringify( s );
    }
    ok( ! bad, 'random frames, run ' + run, bad );
  }
}

console.log( checks + ' checks, ' + failed + ' failed' );
console.log( failed ? 'MOVE SIZE: FAIL' : 'MOVE SIZE: PASS' );
process.exit( failed ? 1 : 0 );
