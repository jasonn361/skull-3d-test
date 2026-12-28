// The first thing in the page: no tips in the way, the settings of a visitor, touch as on an iPad (Safari on a Mac says it has none), and a made-up finger may be held on to.
( () => {
  const q = new URLSearchParams( location.search );
  try { if ( ! localStorage.getItem( 'skull.settings' ) ) localStorage.setItem( 'skull.settings', '{"lang":"vi"}' ); localStorage.setItem( 'install_hint', '{"ok":true}' ); } catch ( e ) { /* none */ }
  if ( ! navigator.maxTouchPoints ) Object.defineProperty( Navigator.prototype, 'maxTouchPoints', { get: () => 5, configurable: true } );
  if ( q.get( 'dpr' ) ) Object.defineProperty( window, 'devicePixelRatio', { get: () => Number( q.get( 'dpr' ) ), configurable: true } );
  for ( const k of [ 'setPointerCapture', 'releasePointerCapture' ] ) { const real = Element.prototype[ k ]; Element.prototype[ k ] = function ( id ) { try { real.call( this, id ); } catch ( e ) { /* a finger that is none */ } }; }
} )();
