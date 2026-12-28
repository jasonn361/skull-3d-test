// The language a page opens in: one rule for index.html, cai-dat.html, credits.html and test.html. Each of them loads
// this plain script in its <head>, before the first paint (js/main.js imports it as well, for a start at which that
// copy did not arrive).
//
// (person, 2026-12-28: "English for new users, current user's preferences stay the same")
//   1. lang=vi or lang=en in the address: the language of this visit. It is not kept.
//   2. The language kept on this device (skull.settings, lang).
//   3. None kept. A device that holds anything of the app's was used before this rule: the app opened in Vietnamese
//      then, and kept no language until a setting was changed, so Vietnamese stays. A device that holds nothing of
//      the app's is new: English.
//      The answer is kept at once: from its second visit on, a new device holds things of the app's too.
//   4. The icon on an iPad's Home Screen has a storage of its own, empty at its first start. Added from a page in
//      Vietnamese it starts in Vietnamese: start=vi in the address it opens (manifest.vi.webmanifest, see icon).
// The self-test (selftest=1) keeps nothing.
( function ( W, D ) {
  if ( W.PageLang ) return; // one answer for the whole visit
  var KEY = 'skull.settings';
  // the app's names in the device's storage, those of its first versions too. (Notes and progress lie in a database;
  // a visit that opened it left one of these names as well.)
  var OURS = /^(skull\.|anatomy-app\.|devtest\.|install_hint$)|\.(detail|guard|move|review|tests)$/;
  function inAddress( name ) { var m = new RegExp( '[?&]' + name + '=([^&]*)' ).exec( W.location.search ); return m ? m[ 1 ] : ''; }
  function known( lang ) { return lang === 'vi' || lang === 'en' ? lang : ''; }

  var store = null, used = false, settings = null, i;
  try {
    store = W.localStorage;
    for ( i = 0; i < store.length && ! used; i ++ ) used = OURS.test( store.key( i ) );
    settings = JSON.parse( store.getItem( KEY ) );
  } catch ( e ) { /* no storage, or a text that cannot be read */ }
  if ( ! settings || typeof settings !== 'object' || settings instanceof Array ) settings = {};
  var kept = known( settings.lang );
  if ( ! kept ) {
    kept = settings.lang = used ? 'vi' : known( inAddress( 'start' ) ) || 'en';
    if ( inAddress( 'selftest' ) !== '1' ) { try { store.setItem( KEY, JSON.stringify( settings ) ); } catch ( e ) { /* no storage, or full: worked out again at the next visit */ } }
  }
  var now = known( inAddress( 'lang' ) ) || kept;
  D.documentElement.lang = now;

  // The manifest an icon is made from. Safari takes the page's first manifest link, as the page loads: on a page in
  // Vietnamese that is a second file, whose only difference is start=vi. So a page calls this above its own link.
  // Other browsers share one storage between their tabs and the icon and know an installed app by its manifest:
  // nothing changes there.
  function icon( lang ) {
    var ours = D.getElementById( 'manifest-vi' );
    if ( lang !== 'vi' || ! /apple/i.test( W.navigator.vendor || '' ) ) { if ( ours ) ours.parentNode.removeChild( ours ); return; }
    if ( ours ) return;
    ours = D.createElement( 'link' );
    ours.id = 'manifest-vi'; ours.rel = 'manifest'; ours.href = 'manifest.vi.webmanifest';
    D.head.insertBefore( ours, D.head.querySelector( 'link[rel=manifest]' ) );
  }

  W.PageLang = { kept: kept, now: now, icon: icon };
} )( window, document );
