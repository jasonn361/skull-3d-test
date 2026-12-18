// (2026-12-18) A file that the server could not give this time (GitHub Pages answers 503 now and then, a
// phone loses the connection for a moment) is asked for again a few times before anything gives up: the
// live app once stopped at "The 3D model did not load this time" over one 503 on the larynx cartilages'
// manifest.json. Asked again: no answer at all (a network error), 408, 425, 429 and every 5xx. A 404 or
// another 4xx is the file's own state and comes back at once.

// the waits before each new try (ms): four tries in all, about 5 s at most
export const RETRY_WAITS = [ 400, 1200, 3000 ];
export const retryable = ( status ) => status >= 500 || status === 408 || status === 425 || status === 429;
const wait = ( ms ) => new Promise( ( resolve ) => setTimeout( resolve, ms ) );

// fetch(), tried again on a passing fault. The last answer (or the last error) is what comes back, so a
// caller's own `r.ok` checks work as before. waits: the pauses (a test may pass []). An aborted request
// is never tried again.
export async function fetchRetry( url, init, waits = RETRY_WAITS ) {
  for ( let i = 0; ; i ++ ) {
    let r;
    try {
      r = await fetch( url, init );
    } catch ( e ) {
      if ( e?.name === 'AbortError' || i >= waits.length ) throw e;
      console.warn( 'fetch failed, trying again:', url, e?.message );
      await wait( waits[ i ] );
      continue;
    }
    if ( r.ok || ! retryable( r.status ) || i >= waits.length ) return r;
    console.warn( 'HTTP ' + r.status + ', trying again:', url );
    await wait( waits[ i ] );
  }
}
