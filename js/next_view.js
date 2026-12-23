// The next view's files, fetched while this one stays in use (person, 2026-12-22: "dynamic loading thats seamless").
// A layer or a region that is not loaded opens another page (js/main.js switchSection). Before, that page covered the
// screen while its files came. Now they come first: she turns and picks on as before, the button she pressed fills up,
// and the page changes when all of it lies in the browser's own store (the next page asks for the same addresses).
// What stands on the screen while the next page builds the model: the script in index.html (hold).
import { fetchRetry } from './net.js';

const all = ( x ) => [ x ].flat( Infinity ).filter( Boolean );
// (GitHub Pages lets a browser use a file for ten minutes without asking again: what this page fetched itself in the
// last eight is not fetched twice)
const FRESH_MS = 8 * 60000;
const CALM_MS = 120;       // how long nothing may move before the page changes
const CALM_MOST = 6000;    // she turns the model all the time: not longer than this

export class NextView {
  // level( entry ): the level that page starts with (null: none allowed); have(): the addresses this page has fetched;
  // page( want ): the address of that page as things stand; code( entry ): code it runs that this page may not have
  // show( want, share ): what is on its way (share 0 to 1; want null: nothing is); calm(): the page may change now (true),
  // something moves (false), not now however long it takes (undefined: her finger is down), she went on to something
  // else (null: a note, the review; the view asked for is dropped);
  // leave( want ): change it; failed( want ): the model's files could not be had
  constructor( opts ) { Object.assign( this, opts ); this.run = null; }

  get want() { return this.run?.want || null; }

  // want: { entry, ... } as js/main.js gives it. Asked again for something else: only the last one counts (what had come
  // of the first is in the store all the same).
  open( want ) {
    this.drop( false );
    const run = this.run = { want, stop: new AbortController(), got: 0, whole: 0, share: 0 };
    this.show( want, 0 );
    return this._bring( run );
  }

  // not wanted any more
  drop( say = true ) {
    const run = this.run;
    this.run = null;
    run?.stop.abort();
    if ( run && say ) this.show( null, 0 );
  }

  async _bring( run ) {
    const { entry } = run.want, level = this.level( entry );
    try { if ( level ) await this._files( run, entry, level ); } catch ( e ) {
      if ( this.run !== run ) return false;
      console.warn( 'next view not loaded:', e?.message );
      this.run = null; this.show( null, 0 ); this.failed( run.want );
      return false;
    }
    if ( this.run !== run ) return false;
    run.share = 1; this.show( run.want, 1 );
    // not under her finger, nor in the middle of a turn
    const until = performance.now() + CALM_MOST;
    for ( let still = 0; still < CALM_MS; ) {
      await new Promise( ( r ) => setTimeout( r, 40 ) );
      if ( this.run !== run ) return false;
      const calm = this.calm();
      if ( calm === null ) { this.drop(); return false; }
      if ( calm === false && performance.now() > until ) break;
      still = calm ? still + 40 : 0;
    }
    this.run = null;
    this.leave( run.want );
    return true;
  }

  async _files( run, entry, level ) {
    const signal = run.stop.signal, had = performance.now() < FRESH_MS ? new Set( this.have() ) : new Set();
    // the lists of models first: they say how much there is to come. (asked for as the next page asks)
    const lists = await Promise.all( all( entry.manifestUrl ).map( async ( url ) => {
      const r = await fetchRetry( url, { cache: 'no-cache', signal } );
      if ( ! r.ok ) throw new Error( 'HTTP ' + r.status + ' for ' + url );
      return r.json();
    } ) );
    const models = all( entry.levelUrl( level ) );
    models.forEach( ( url, i ) => { if ( ! had.has( url ) ) run.whole += lists[ i ]?.levels?.[ level ]?.bytes || 0; } );
    // (the page itself, and the app's code: once this page's own ten minutes are over the next one would ask the server about
    // every file of it, level by level as they name each other)
    const code = had.size ? [] : performance.getEntriesByType( 'resource' ).map( ( e ) => e.name ).filter( ( u ) => u.startsWith( location.origin ) && /\.(js|css)(\?|$)/.test( u ) );
    const small = [ entry.treeUrl, entry.cardsUrl, entry.landmarksUrl, this.page( run.want ), this.code( entry ), code ].flatMap( all );
    // (only a model that does not come keeps the page from changing: without the rest the next page says itself what is missing)
    await Promise.all( [ ...models.filter( ( u ) => ! had.has( u ) ).map( ( u ) => this._one( run, u, true ) ),
      ...[ ...new Set( small ) ].filter( ( u ) => ! had.has( u ) ).map( ( u ) => this._one( run, u, false ).catch( () => {} ) ) ] );
  }

  // one file, read to its end so that the store keeps it
  async _one( run, url, counts ) {
    const r = await fetchRetry( url, { signal: run.stop.signal } );
    if ( ! r.ok ) throw new Error( 'HTTP ' + r.status + ' for ' + url );
    if ( ! r.body?.getReader ) { const n = ( await r.arrayBuffer() ).byteLength; if ( counts ) this._came( run, n ); return; }
    const reader = r.body.getReader();
    for ( ;; ) {
      const { done, value } = await reader.read();
      if ( done ) return;
      if ( counts ) this._came( run, value.length );
    }
  }

  _came( run, n ) {
    run.got += n;
    const share = run.whole ? Math.min( 0.98, run.got / run.whole ) : 0;
    if ( this.run !== run || share < run.share + 0.01 ) return;
    run.share = share; this.show( run.want, share );
  }
}
