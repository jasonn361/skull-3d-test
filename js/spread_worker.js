// The spread's plans, worked out on a thread of their own (js/spread_plans.js is the page's side of it).
//
// With every region and layer on, the plan of one pick is 0.1 to 1 s of work (js/spread.js, SpreadWorld), and the solids it
// is made with are more than a second before that. The page did both in turns of a few milliseconds, each of them time a
// frame does not get while the model turns or a Play runs. (Person, 2026-12-22: "i want consistent 60+ fps", "Just
// interacting with the model in general is laggy and slow".) Here the same code does the same work beside the page.
//
// The page sends its world once (the parts, the region's description) and the shape of every part, stored or as a mesh. The
// solids are made here, and only here: they are the large part of it (130 MB for the whole body with every layer), so the
// page keeps none. Then it asks: the plan around a part, for an eye and for the parts drawn. Work goes in turns of TURN_MS
// with a pause between them in which a newer question is heard: only the newest is worked on. While none is open, the solids
// and each part's list of touching parts are made ahead.
//
//   page -> here   { type: 'world', wid, parts, data, up }
//                  { type: 'shapes', wid, stored: [ [ id, { runs, lo, n, min, max, h } ] ], ids, at, pos, index }
//                      ids: the parts sent as meshes; at: where the positions and the index of each begin, and the end
//                  { type: 'plan', wid, seq, id, eye, eyeKey, key, hidden, shown, cover, more }
//                      hidden: the parts not drawn, shown: the number of that state (SpreadWorld.shownKey)
//                      cover: { dir, pos, skip, most } or null: a plan only when more than that share of the part is covered
//                          (skip: the parts that cover nothing; not the same as hidden: a bone that is off while the cartilage
//                          on it is drawn has its place in the plan, SpreadWorld.shown)
//                      more: planFrom's question (SpreadWorld.more) or null
//                  { type: 'stop' }: the question is no longer asked
//   here -> page   { type: 'ready' }
//                  { type: 'busy' }: a question takes longer than a second (told every second)
//                  { type: 'plan', seq, ms, cover, plan, more }
//                      plan: null where the cover is small enough, or the page has other rules by now (cover: null)
//                  { type: 'rest', solids }: all that can be made ahead is made
//                  { type: 'error', message }

const TURN_MS = 30;

// (the page's version in the address, as on this file: the very spread.js the page runs, never an older one a browser kept)
const code = import( './spread.js' + self.location.search );

let W = null, wid = 0, asked = null, left = false, running = false, hidden = new Set(); // (left: something may still be made ahead)
const shapes = new Map(); // the shapes whose solids are not made yet

// a pause in which the next message is heard (a task of its own, without the few milliseconds a timer waits)
const channel = new MessageChannel(), waiting = [];
channel.port1.onmessage = () => waiting.shift()?.();
const pause = () => new Promise( ( ok ) => { waiting.push( ok ); channel.port2.postMessage( 0 ); } );

// a question's work as steps; its value is the answer
function* answer( q ) {
  const w = W.around( q.id ); // (a picked sheet of cartilage is in a world of its own)
  let cover = null;
  if ( q.cover ) {
    const skip = new Set( q.cover.skip );
    cover = yield* w.coveredSteps( q.id, q.cover.dir, q.cover.pos, ( k ) => skip.has( k ) );
    if ( cover <= q.cover.most ) return { cover, plan: null, more: null };
  }
  w.sel = q.id; w.eye = q.eye; w._eyeKey = q.eyeKey;
  if ( w._planKey() !== q.key ) return { cover: null, plan: null, more: null };
  const plan = yield* w.plannedSteps( q.id );
  yield;
  return { cover, plan, more: q.more && w.more( q.id, q.more ) };
}

// what a question asks of planFrom, to tell whether two ask the same
const more = ( q ) => ( q.more ? W._moreKey( q.id, q.more ) : '' );

// makes the next thing that can be made ahead: a part's solid (a sheet of cartilage's when it is picked), then a part's list
// of touching parts; false: nothing is left
function ahead() {
  for ( const id of shapes.keys() ) if ( W.parts.has( id ) ) { W.solid( id ); shapes.delete( id ); return true; }
  for ( const id of W.unlisted() ) { W.near( id ); return true; }
  return false;
}

async function work() {
  if ( running ) return;
  running = true;
  try {
    for ( ; W && ( asked || left ); await pause() ) {
      const t = performance.now(), q = asked;
      if ( ! q ) { while ( left && performance.now() - t < TURN_MS ) left = ahead(); continue; }
      let r;
      do r = q.steps.next(); while ( ! r.done && performance.now() - t < TURN_MS );
      q.ms += performance.now() - t;
      if ( r.done ) { asked = null; self.postMessage( { type: 'plan', seq: q.seq, ms: q.ms, ...r.value } ); }
      else if ( performance.now() - q.told > 1000 ) { q.told = performance.now(); self.postMessage( { type: 'busy' } ); }
    }
  } finally { running = false; }
  if ( W ) self.postMessage( { type: 'rest', solids: W._solid.size } );
}

function hear( m, { SpreadWorld, solidOfShape } ) {
  if ( m.type === 'world' ) {
    wid = m.wid; asked = null; shapes.clear();
    W = new SpreadWorld( m.parts, m.data, ( id ) => { const s = shapes.get( id ); shapes.delete( id ); return s ? solidOfShape( s ) : null; }, m.up );
    W.shown = ( id ) => ! hidden.has( id );
  } else if ( m.type === 'stop' ) asked = null;
  else if ( m.wid !== wid ) return;
  else if ( m.type === 'shapes' ) {
    for ( const [ id, s ] of m.stored ) shapes.set( id, s );
    const part = ( all, i ) => all.subarray( m.at[ i ], m.at[ i + 2 ] );
    m.ids.forEach( ( id, i ) => { const index = part( m.index, 2 * i + 1 ); shapes.set( id, { pos: part( m.pos, 2 * i ), index: index.length ? index : null } ); } );
  } else if ( asked && asked.id === m.id && asked.key === m.key && ! asked.cover && ! m.cover && more( asked ) === more( m ) ) asked.seq = m.seq; // (the same question: it goes on)
  else {
    hidden = new Set( m.hidden );
    W.shownKey = () => m.shown;
    asked = { ...m, ms: 0, told: performance.now() };
    asked.steps = answer( asked );
  }
  left = true;
  work().catch( fail );
}

const fail = ( e ) => { W = asked = null; self.postMessage( { type: 'error', message: String( ( e && e.stack ) || e ).slice( 0, 600 ) } ); };
self.onmessage = ( { data } ) => { code.then( ( spread ) => hear( data, spread ) ).catch( fail ); };
code.then( () => self.postMessage( { type: 'ready' } ), fail );
