// The spread's plans asked of a worker (js/spread_worker.js), so that neither they nor the solids they are made with take
// time from the page's frames. The viewer asks (js/viewer.js: _planLater, _turnNext, tapAhead); what comes back is kept in
// the page's own SpreadWorld (its take), as if it had been worked out there.
//
// Any failure (no module workers, the file missing, an error, no answer in time) is final for the visit: the viewer then
// works its plans out on the page in small turns, as before. `?plans=main` in the address keeps that way, `?plans=broken`
// points at a missing file (a test).

const WAIT_S = 5; // the worker says "ready", and that it is at work on a question, within so many seconds in which the page is awake
const CHUNK = 1.5e6; // bytes of shapes copied in one go

const wish = new URLSearchParams( location.search ).get( 'plans' );
const stamp = new URL( import.meta.url ).search; // the page's version, so that no browser keeps an old worker

let worker = null, ready = false, broken = wish === 'main', why = wish === 'main' ? 'main' : '';
let told = null; // the world the worker has: { W, wid, left: the parts and sheets of cartilage (riders) whose shapes it has not got }
let open = null; // the question it works on: { seq, then }
let count = 0, clock = 0, waited = 0, lost = null;

// whether plans can be asked for; and what is done when that ends
export const plansBeside = () => ! broken;
export const plansLost = ( fn ) => { lost = fn; };
export const plansState = () => ( broken ? 'page' + ( why && ': ' + why ) : ! worker ? 'not started' : 'worker' + ( told?.made ? ', ' + told.made + ' solids made' : '' ) ); // (for tests)

function giveUp( reason ) {
  if ( broken ) return;
  broken = true; why = String( reason || 'error' );
  clearInterval( clock );
  try { worker?.terminate(); } catch ( e ) { /* gone */ }
  worker = told = null;
  const q = open;
  open = null;
  if ( q ) q.then( null );
  lost?.();
}

function watch() {
  waited = 0;
  clearInterval( clock );
  clock = setInterval( () => { if ( ready && ! open ) clearInterval( clock ); else if ( ++ waited >= WAIT_S ) giveUp( 'no answer' ); }, 1000 );
}

function start() {
  if ( worker || broken ) return;
  try { worker = new Worker( new URL( './spread_worker' + ( wish === 'broken' ? '.missing' : '' ) + '.js' + stamp, import.meta.url ), { type: 'module' } ); } catch ( e ) { giveUp( e ); return; }
  worker.onerror = ( ev ) => { ev.preventDefault?.(); giveUp( ev.message || 'did not load' ); };
  worker.onmessage = ( { data } ) => {
    waited = 0;
    if ( data.type === 'ready' ) ready = true;
    else if ( data.type === 'error' ) giveUp( data.message );
    else if ( data.type === 'rest' ) { if ( told ) told.made = data.solids; }
    else if ( open && data.seq === open.seq ) { const q = open; open = null; q.then( data ); }
  };
  watch();
}

// Sends the worker the world W ( W.spec: { parts, data, up }, what it was made from) and the next of its shapes; true
// while there are more to send. shapeOf( id ): { runs, lo, n, min, max, h } or { pos, index }; null: none yet (asked for
// again the next time). A world around a picked sheet of cartilage (SpreadWorld.around) is the one it was made from here.
export function sendShapes( W, shapeOf ) {
  start();
  try { return ! broken && send( W.whole || W, shapeOf ); } catch ( e ) { giveUp( e ); return false; } // (no memory for the copies, or nothing that can be handed over)
}
function send( W, shapeOf ) {
  if ( ! told || told.W !== W ) {
    told = { W, wid: ++ count, left: new Set( [ ...W.parts.keys(), ...W.riders.keys() ] ) };
    worker.postMessage( { type: 'world', wid: told.wid, ...W.spec } );
  }
  const stored = [], ids = [], meshes = [], at = [ 0, 0 ];
  let bytes = 0;
  for ( const id of told.left ) {
    if ( bytes > CHUNK ) break;
    const s = shapeOf( id );
    if ( ! s ) continue;
    told.left.delete( id );
    if ( s.runs ) { stored.push( [ id, s ] ); bytes += s.runs.length; continue; }
    ids.push( id ); meshes.push( s );
    at.push( at.at( - 2 ) + s.pos.length, at.at( - 1 ) + ( s.index ? s.index.length : 0 ) );
    bytes += s.pos.byteLength + ( s.index ? s.index.byteLength : 0 );
  }
  if ( ! stored.length && ! ids.length ) return false;
  // (copies, and one array for all of them: thousands of small ones take far longer to hand over)
  const wide = meshes.some( ( s ) => s.index && s.index.BYTES_PER_ELEMENT > 2 );
  const pos = new Float32Array( at.at( - 2 ) ), index = new ( wide ? Uint32Array : Uint16Array )( at.at( - 1 ) );
  meshes.forEach( ( s, i ) => { pos.set( s.pos, at[ 2 * i ] ); if ( s.index ) index.set( s.index, at[ 2 * i + 1 ] ); } );
  worker.postMessage( { type: 'shapes', wid: told.wid, stored, ids, at, pos, index }, [ pos.buffer, index.buffer ] );
  return bytes > CHUNK;
}

// Asks for a plan of the world W, once sendShapes has nothing left. q: { id, eye, eyeKey, key, hidden, shown, cover, more }
// (see js/spread_worker.js). then( answer ): { ms, cover, plan, more }, or null when the worker has been given up. One
// question is open at a time: a new one takes the place of the last, whose then is not called any more. Its number.
export function askPlan( W, q, then ) {
  const seq = ++ count;
  open = { seq, then };
  watch();
  try { worker.postMessage( { type: 'plan', wid: told.wid, seq, ...q } ); } catch ( e ) { giveUp( e ); }
  return seq;
}
// whether the question of that number is still open; and it is not asked any more
export const planOpen = ( seq ) => !! open && open.seq === seq;
export function stopPlan( seq ) {
  if ( ! planOpen( seq ) ) return;
  open = null;
  worker?.postMessage( { type: 'stop' } );
}
