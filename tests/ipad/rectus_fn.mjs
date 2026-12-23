// The rectus abdominis lies open (check nosheath). The person, 2026-12-22: "remove the sheath for the rectus abdominus".
// The sheath was a part of its own that lay over the muscle whenever a flat belly muscle was picked, with a button of its
// own in the bar. It is not drawn any more, in no state of the page. Runs inside the page.

// What the page holds of the sheath (parts of the model, rows of the list, buttons), and for each state what stands in
// front of the two rectus muscles for an eye straight ahead of the belly (js/play_view.js `look`: the share of the
// muscle's cells that nothing hides, and each part that hides some, in percent). States: nothing picked, each of `picks`
// picked, each of them playing at full movement, the Play of the group `group`.
export async function rectusOpen( { picks, group } ) {
  const app = window.skullApp, v = app.viewer, wait = ( ms ) => new Promise( ( f ) => setTimeout( f, ms ) );
  const map = JSON.parse( document.querySelector( 'script[type=importmap]' ).textContent ).imports, get = ( f ) => import( new URL( map[ './js/' + f ] || './js/' + f, location.href ).href );
  const { look } = await get( 'play_view.js' ), Vec = v.camera.position.constructor;
  const RECTUS = [ 'muscle.rectus_abdominis_r', 'muscle.rectus_abdominis_l' ], front = new Vec( 0, 0, 1 );
  const still = async () => { for ( let i = 0, n = 0; i < 100 && n < 3; i ++ ) { await wait( 100 ); n = ! v.tween && ! v._ap?.anim && ! v._offT && ! v._planJob && ! v._turn && ! v.apartPending && ! v._pulse ? n + 1 : 0; } };
  const full = async () => { const b = document.getElementById( 'motion-play' ), g = document.getElementById( 'motion-range' ); if ( ! b || ! g ) return false; b.click(); await wait( 300 ); b.click(); g.value = '1'; g.dispatchEvent( new Event( 'input' ) ); await wait( 300 ); return true; };
  const rest = () => { const g = document.getElementById( 'motion-range' ); if ( g ) { g.value = '0'; g.dispatchEvent( new Event( 'input' ) ); } };
  const state = ( name ) => {
    const seen = look( v, RECTUS, front, ( k, p ) => p.mesh?.visible && ! p.away && ! ( v.seeThrough && v.seeThrough.has( k ) ) );
    const over = [ ...seen.hides ].filter( ( [ k ] ) => ! RECTUS.includes( k ) ).map( ( [ k, cells ] ) => [ k, Math.round( 1000 * cells.length / seen.n ) / 10 ] ).filter( ( x ) => x[ 1 ] > 0 ).sort( ( a, b ) => b[ 1 ] - a[ 1 ] );
    return { name, cells: seen.n, open: Math.round( 1000 * seen.free / seen.n ) / 10, over, sheath: [ ...v.parts.keys() ].filter( ( k ) => /sheath/.test( k ) ) };
  };
  const out = { states: [], spread: v.spreadOnSelect };
  v.spreadOnSelect = false;   // (the parts stay where they are: what is asked is what lies over the muscle in place)
  out.parts = [ ...v.parts.keys() ].filter( ( k ) => /rectus_sheath/.test( k ) );
  out.rows = [ ...document.querySelectorAll( '[data-part*="rectus_sheath"], [data-id*="rectus_sheath"]' ) ].length;
  out.buttons = [ ...document.querySelectorAll( '#layer-bar button, #layer-bar [role="button"]' ) ].map( ( b ) => b.textContent.trim() );
  out.cover = document.querySelectorAll( '.layer-bar-cover' ).length;
  v.select( null ); await still();
  out.states.push( state( 'nothing picked' ) );
  for ( const id of picks ) {
    app.pickFromList( id ); await still();
    out.states.push( state( id + ' picked' ) );
    if ( await full() ) { out.states.push( state( id + ' plays' ) ); rest(); }
  }
  if ( group ) {
    app.openGroupCard( group ); await still();
    if ( await full() ) { out.states.push( state( 'group ' + group + ' plays' ) ); rest(); }
  }
  v.select( null ); v.spreadOnSelect = out.spread; await still();
  return out;
}
