// The pick trees (three-mesh-bvh bounds trees) built in a worker, so the page never stops for them
// (brief 07). The worker is the package's own bundled worker (vendor/three-mesh-bvh/
// generateMeshBVH.bundled.worker.js, three-mesh-bvh 0.10.0, unmodified): it gets a COPY of a part's
// index and positions and sends the tree back as plain data, which MeshBVH.deserialize puts on the
// part (the same tree the page would build itself: the same options, the same triangle order for
// the landmark areas when `indirect`). One part at a time, in order.
//
// Any failure (no Worker, the file missing, an error, no answer in time) makes it say "no" once and
// for the rest of the visit: the viewer then builds the trees on the page in small slices, as before.
// `?trees=main` in the address keeps the old way; `?trees=broken` points at a missing file (a test).
import { MeshBVH } from 'three-mesh-bvh';

const START_MS = 4000; // the worker says "ready" by then, or it is not used
const PART_MS = 8000; // one part's tree comes back by then, or the worker is given up

const ask = new URLSearchParams( location.search ).get( 'trees' );
const stamp = new URL( import.meta.url ).search; // the page's version, so Safari never keeps an old worker

let worker = null, ready = null, broken = ask === 'main', queue = Promise.resolve();

function start() {
  if ( broken ) return Promise.resolve( false );
  if ( ready ) return ready;
  ready = new Promise( ( resolve ) => {
    let done = false;
    const end = ( ok ) => { if ( done ) return; done = true; clearTimeout( timer ); if ( ! ok ) giveUp(); resolve( ok ); };
    const timer = setTimeout( () => end( false ), START_MS );
    try {
      const file = ask === 'broken' ? 'generateMeshBVH.missing.worker.js' : 'generateMeshBVH.bundled.worker.js';
      worker = new Worker( new URL( '../vendor/three-mesh-bvh/' + file + stamp, import.meta.url ) );
    } catch ( e ) { end( false ); return; }
    worker.onerror = ( ev ) => { ev.preventDefault?.(); end( false ); };
    worker.onmessage = ( { data } ) => { if ( data && data.type === 'ready' ) end( true ); };
  } );
  return ready;
}

function giveUp() {
  broken = true;
  if ( worker ) { try { worker.terminate(); } catch ( e ) { /* gone */ } }
  worker = null;
}

// One part's tree; resolves the main-thread time it took (copy + deserialize), or null when the
// worker cannot be used (the caller builds it on the page).
function buildOne( geometry, options ) {
  return new Promise( ( resolve ) => {
    if ( broken || ! worker ) { resolve( null ); return; }
    const t0 = performance.now();
    const pos = geometry.attributes.position, idx = geometry.index;
    let index = null, position;
    try {
      position = pos.array.slice();
      if ( idx ) index = idx.array.slice();
    } catch ( e ) { resolve( null ); return; }
    let main = performance.now() - t0;
    const timer = setTimeout( () => { giveUp(); resolve( null ); }, PART_MS );
    worker.onmessage = ( { data } ) => {
      if ( ! data || data.type === 'ready' ) return;
      if ( ! data.error && data.progress !== 1 ) return; // a progress note
      clearTimeout( timer );
      if ( data.error || ! data.serialized ) { giveUp(); resolve( null ); return; }
      const t1 = performance.now();
      try {
        // the geometry may have gone (a level switch) while its tree was made: then nothing to do
        // (a tree beside the corners' order leaves that order as it is: the corners of a part that is on screen already are
        // not written again, see js/together.js)
        if ( geometry.attributes.position === pos ) geometry.boundsTree = MeshBVH.deserialize( data.serialized, geometry, { setIndex: ! ( options?.indirect && geometry.index ) } );
      } catch ( e ) { giveUp(); resolve( null ); return; }
      main += performance.now() - t1;
      resolve( main );
    };
    worker.onerror = ( ev ) => { ev.preventDefault?.(); clearTimeout( timer ); giveUp(); resolve( null ); };
    try {
      worker.postMessage( { index, position, normalized: pos.normalized, options: { ...options, includedProgressCallback: false, groups: geometry.groups } },
        index ? [ position.buffer, index.buffer ] : [ position.buffer ] );
    } catch ( e ) { clearTimeout( timer ); giveUp(); resolve( null ); }
  } );
}

// Trees for a list of geometries, one after the other (queued behind any earlier call).
// stop(): true to leave the rest. Resolves { ok, longest } (ok false: some were not built, and
// the worker is not used again; the caller builds what is left on the page).
export function buildTrees( list, options, stop ) {
  const run = async () => {
    if ( ! await start() ) return { ok: false, longest: 0 };
    let longest = 0;
    for ( const g of list ) {
      if ( stop() ) return { ok: true, longest, stopped: true };
      if ( g.boundsTree ) continue;
      const ms = await buildOne( g, options );
      if ( ms === null ) return { ok: false, longest };
      longest = Math.max( longest, ms );
    }
    return { ok: true, longest };
  };
  const p = queue.then( run, run );
  queue = p.catch( () => {} );
  return p;
}

export const treeWorkerState = () => ( broken ? ( ask === 'main' ? 'main' : 'fallback' ) : worker ? 'worker' : 'not started' );
