// Work of the page that is longer than a frame has room for, done a little at a time.

// f in the page's very next turn, after whatever waits (a finger, a frame). A timer comes 4 ms late, and later still while
// a finger lands
let port = null;
const waiting = [];
export function nextTurn( f ) {
  if ( ! port ) {
    const turns = new MessageChannel();
    turns.port1.onmessage = () => waiting.shift()?.();
    port = turns.port2;
  }
  waiting.push( f );
  port.postMessage( 0 );
}

// Is this what her own tap or key does? (Not so: a script's click, a timer, a promise)
export const byHand = () => !! globalThis.event?.isTrusted;

// f once the page as it stands now is on the screen (a hidden page shows no picture: a quarter of a second later then)
export function afterPaint( f ) {
  let due = true;
  const go = () => { if ( due ) { due = false; f(); } };
  requestAnimationFrame( () => nextTurn( go ) );
  setTimeout( go, 250 );
}

// For long work written with await: `await rest()` between its steps gives the page its turn whenever this one has lasted ms
export function rests( ms ) {
  let t = performance.now();
  return () => ( performance.now() - t < ms ? null : new Promise( ( go ) => nextTurn( () => { t = performance.now(); go(); } ) ) );
}

// Work written in steps (a generator). A step that says yield FRESH has a longer one behind it: that one begins a turn of
// its own.
export const FRESH = 'fresh';

// all of it now
export function allNow( steps ) {
  for ( ;; ) { const r = steps.next(); if ( r.done ) return r.value; }
}

// The same work, ms at a time, each time in a turn of its own, for as long as waits() is true. A promise: true when all of
// it is done, false when it was called off.
export function inTurns( steps, waits, ms ) {
  return new Promise( ( done, failed ) => {
    const go = () => {
      const t = performance.now();
      try {
        for ( ;; ) {
          const r = steps.next();
          if ( r.done || ! waits() ) { done( r.done ); return; }
          if ( r.value === FRESH || performance.now() - t >= ms ) break;
        }
      } catch ( e ) { failed( e ); return; }
      nextTurn( () => { if ( waits() ) go(); else done( false ); } );
    };
    go();
  } );
}
