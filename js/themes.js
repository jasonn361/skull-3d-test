// Themes (Display menu: "Chủ đề" and "Hình nền"). A theme changes the page's colours and its
// background and nothing else (css/themes.css); the brightness switch (Tối / Sáng) picks each
// theme's night or day set. Behind the model a theme shows its own picture, its two colours only,
// or a picture of the student's own. Each theme remembers its own choice and its own picture, so
// changing theme brings that theme's picture back.
//
// Kept on this device: the choices with the other display settings (skull.settings: skin, skinArt,
// skinCalm, ownPics; an older version of the app ignores and keeps them), the pictures in a small
// database of their own ("appearance"), never in the study database (notes and progress are not
// touched). That database is made only once a picture is chosen. A picture is made smaller on
// this device and goes nowhere else.
//
// The inline script in index.html sets data-skin / data-art before the first paint; this module
// sets them again the same way, brings the picture back, and runs the menu rows.

export const SKINS = [ 'default', 'comic', 'sky', 'meadow' ];
export const ARTS = [ 'theme', 'plain', 'own' ];
export const CALMS = [ 'vivid', 'medium', 'soft' ];

const SETTINGS_KEY = 'skull.settings';
const DB = 'appearance', STORE = 'files';
const PIC = ( skin ) => 'background:' + skin, THUMB = ( skin ) => 'thumb:' + skin; // a theme's picture, and its small copy for the menu
const LONG = 2048, QUALITY = 0.85; // a picture as kept: its long side in pixels, its JPEG quality
const SMALL = 240; // the small copy's long side

const oneOf = ( v, list, d ) => list.includes( v ) ? v : d;
function readSettings() {
  try { const s = JSON.parse( localStorage.getItem( SETTINGS_KEY ) || '{}' ); return s && typeof s === 'object' && ! Array.isArray( s ) ? s : {}; }
  catch ( e ) { return {}; }
}
// a saved { theme: choice } list, with only the themes and choices there are
function choices( v, list ) {
  const out = {};
  if ( v && typeof v === 'object' && ! Array.isArray( v ) ) for ( const k of SKINS ) if ( list.includes( v[ k ] ) ) out[ k ] = v[ k ];
  return out;
}

// ---- the pictures' database (pictures as bytes, which every Safari can keep)
function db() {
  return new Promise( ( ok ) => {
    let req;
    try { req = indexedDB.open( DB, 1 ); } catch ( e ) { ok( null ); return; }
    req.onupgradeneeded = () => { if ( ! req.result.objectStoreNames.contains( STORE ) ) req.result.createObjectStore( STORE ); };
    req.onsuccess = () => ok( req.result );
    req.onerror = req.onblocked = () => ok( null );
  } );
}
// work( store ) may return a request: its result is handed back (true when it has none); null = it failed
async function dbDo( mode, work ) {
  const d = await db();
  if ( ! d ) return null;
  return new Promise( ( ok ) => {
    let out = null;
    try {
      const tx = d.transaction( STORE, mode ), req = work( tx.objectStore( STORE ) );
      if ( req ) req.onsuccess = () => { out = req.result === undefined ? true : req.result; };
      tx.oncomplete = () => { d.close(); ok( out ); };
      tx.onerror = tx.onabort = () => { d.close(); ok( null ); };
    } catch ( e ) { try { d.close(); } catch ( e2 ) { /* closed */ } ok( null ); }
  } );
}
// several records in one go: { key: record } (a missing one is left out)
async function dbGet( keys ) {
  const d = await db(), out = {};
  if ( ! d ) return out;
  return new Promise( ( ok ) => {
    try {
      const tx = d.transaction( STORE, 'readonly' ), st = tx.objectStore( STORE );
      for ( const k of keys ) { const req = st.get( k ); req.onsuccess = () => { if ( req.result ) out[ k ] = req.result; }; }
      tx.oncomplete = () => { d.close(); ok( out ); };
      tx.onerror = tx.onabort = () => { d.close(); ok( out ); };
    } catch ( e ) { try { d.close(); } catch ( e2 ) { /* closed */ } ok( out ); }
  } );
}

// A chosen file as a JPEG no longer than LONG on its long side, with its small copy:
// { pic: { bytes, type, w, h }, thumb: { bytes, type } } or null
async function shrink( file ) {
  let src = null, url = null;
  const jpeg = ( canvas ) => new Promise( ( ok ) => canvas.toBlob( ok, 'image/jpeg', QUALITY ) );
  const drawn = ( from, w, h ) => {
    const c = document.createElement( 'canvas' );
    c.width = w; c.height = h;
    const ctx = c.getContext( '2d' );
    ctx.fillStyle = '#fff'; ctx.fillRect( 0, 0, w, h ); // a see-through picture gets a white ground
    ctx.drawImage( from, 0, 0, w, h );
    return c;
  };
  try {
    if ( window.createImageBitmap ) { try { src = await createImageBitmap( file, { imageOrientation: 'from-image' } ); } catch ( e ) { src = null; } }
    if ( ! src ) {
      url = URL.createObjectURL( file );
      src = await new Promise( ( ok, bad ) => { const im = new Image(); im.onload = () => ok( im ); im.onerror = bad; im.src = url; } );
    }
    const w = src.width || src.naturalWidth, h = src.height || src.naturalHeight;
    if ( ! w || ! h ) return null;
    const k = Math.min( 1, LONG / Math.max( w, h ) ), cw = Math.max( 1, Math.round( w * k ) ), ch = Math.max( 1, Math.round( h * k ) );
    const big = drawn( src, cw, ch );
    const ks = Math.min( 1, SMALL / Math.max( cw, ch ) ), small = drawn( big, Math.max( 1, Math.round( cw * ks ) ), Math.max( 1, Math.round( ch * ks ) ) );
    const [ a, b ] = await Promise.all( [ jpeg( big ), jpeg( small ) ] );
    big.width = big.height = small.width = small.height = 1;
    if ( ! a || ! b ) return null;
    return { pic: { bytes: await a.arrayBuffer(), type: 'image/jpeg', w: cw, h: ch }, thumb: { bytes: await b.arrayBuffer(), type: 'image/jpeg' } };
  } catch ( e ) { return null; } finally {
    if ( url ) URL.revokeObjectURL( url );
    if ( src && src.close ) src.close();
  }
}
const address = ( rec ) => URL.createObjectURL( new Blob( [ rec.bytes ], { type: rec.type || 'image/jpeg' } ) );

export class Themes {
  // params: the address's options (skin, art, calm: presets, never saved); persist: false = nothing is stored (the self-test)
  constructor( { params = null, persist = true, notice = null } = {} ) {
    this.persist = persist;
    this.notice = notice; // ( key ) => void: a short message by its text key
    const s = readSettings(), q = ( k ) => params ? params.get( k ) : null;
    this.skin = oneOf( q( 'skin' ) || s.skin, SKINS, 'default' );
    this.arts = choices( s.skinArt, [ 'plain', 'own' ] ); // each theme's background ('theme', its own picture, is not written)
    this.calms = choices( s.skinCalm, [ 'vivid', 'soft' ] ); // each own picture's strength ('medium' is not written)
    this.kept = new Set( Array.isArray( s.ownPics ) ? s.ownPics.filter( ( k ) => SKINS.includes( k ) ) : [] ); // the themes with a picture kept on this device
    // the address's choices hold for this visit, for the theme the page opened with, until one is made by hand
    this.visit = { skin: this.skin, art: oneOf( q( 'art' ), ARTS, null ), calm: oneOf( q( 'calm' ), CALMS, null ) };
    this.own = null; // { skin, url, w, h }: a theme's picture, once it is back from the database
    this.thumbs = {}; // theme -> the address of its picture's small copy (for the menu)
    this.lost = new Set(); // themes whose kept picture could not be brought back
    this.fetching = null;
    this.ready = this._bring();
    this.apply();
  }

  artOf( skin ) { return ( this.visit.skin === skin && this.visit.art ) || this.arts[ skin ] || 'theme'; }
  get art() { return this.artOf( this.skin ); }
  get calm() { return ( this.visit.skin === this.skin && this.visit.calm ) || this.calms[ this.skin ] || 'medium'; }
  // this theme's own picture is the one behind the model
  get shown() { return this.art === 'own' && !! this.own && this.own.skin === this.skin; }
  // ... or is on its way from the database
  get coming() { return this.art === 'own' && ! this.shown && this.kept.has( this.skin ) && ! this.lost.has( this.skin ); }

  apply() {
    const r = document.documentElement, set = ( k, v ) => { if ( v ) r.setAttribute( k, v ); else r.removeAttribute( k ); };
    const shown = this.shown, coming = this.coming;
    set( 'data-skin', this.skin === 'default' ? '' : this.skin );
    // an own picture only once it is there: while it is on its way the theme's two colours (as the page's
    // first script left it), and the theme's own background when there is none after all
    set( 'data-art', shown ? 'own' : coming || this.art === 'plain' ? 'plain' : '' );
    set( 'data-calm', shown && this.calm !== 'medium' ? this.calm : '' );
    if ( shown ) r.style.setProperty( '--bg-own', 'url("' + this.own.url + '")' ); else r.style.removeProperty( '--bg-own' );
    if ( coming ) this._fetch( this.skin );
    this.sync();
  }

  _save( key, value ) {
    if ( ! this.persist ) return;
    try { localStorage.setItem( SETTINGS_KEY, JSON.stringify( { ...readSettings(), [ key ]: value } ) ); } catch ( e ) { /* private mode */ }
  }
  // one theme's choice in a { theme: choice } list; the usual choice is not written
  _choose( list, key, skin, value, usual ) {
    if ( value === usual ) delete this[ list ][ skin ]; else this[ list ][ skin ] = value;
    this._save( key, this[ list ] );
  }

  setSkin( id ) { this.skin = oneOf( id, SKINS, 'default' ); this._save( 'skin', this.skin ); this.apply(); }
  setCalm( v ) {
    this._choose( 'calms', 'skinCalm', this.skin, oneOf( v, CALMS, 'medium' ), 'medium' );
    if ( this.visit.skin === this.skin ) this.visit.calm = null;
    this.apply();
  }
  setArt( v ) {
    v = oneOf( v, ARTS, 'theme' );
    const has = ( this.own && this.own.skin === this.skin ) || ( this.kept.has( this.skin ) && ! this.lost.has( this.skin ) );
    if ( v === 'own' && ! has ) { this.pick(); return; } // this theme has no picture yet: choose one first
    this._choose( 'arts', 'skinArt', this.skin, v, 'theme' );
    if ( this.visit.skin === this.skin ) this.visit.art = null;
    this.apply();
  }

  // the small copies of the pictures kept from earlier visits, for the menu (the database is not
  // opened, so not made, when no picture is kept)
  async _bring() {
    if ( ! this.kept.size ) return;
    const got = await dbGet( [ ...this.kept ].map( THUMB ) );
    for ( const skin of this.kept ) if ( got[ THUMB( skin ) ] && ! this.thumbs[ skin ] ) this._thumb( skin, got[ THUMB( skin ) ] );
    this.sync();
  }
  // a theme's kept picture, when that theme is the one on the page
  async _fetch( skin ) {
    if ( this.fetching === skin ) return;
    this.fetching = skin;
    const rec = await dbDo( 'readonly', ( st ) => st.get( PIC( skin ) ) );
    if ( this.fetching === skin ) this.fetching = null;
    if ( ! rec || ! rec.bytes ) { this.lost.add( skin ); if ( this.skin === skin ) this.apply(); return; }
    if ( this.skin !== skin || this.art !== 'own' || this.shown ) return; // another theme or background by now
    this._use( skin, rec );
    this.apply();
  }
  _use( skin, rec ) {
    if ( this.own ) URL.revokeObjectURL( this.own.url );
    this.own = rec ? { skin, url: address( rec ), w: rec.w, h: rec.h } : null;
  }
  _thumb( skin, rec ) {
    if ( this.thumbs[ skin ] ) URL.revokeObjectURL( this.thumbs[ skin ] );
    if ( rec ) this.thumbs[ skin ] = address( rec ); else delete this.thumbs[ skin ];
  }

  pick() { this.file?.click(); }
  // a picture for the theme on the page
  async choose( file ) {
    if ( ! file ) return false;
    const skin = this.skin, made = await shrink( file );
    if ( ! made ) { this.notice?.( 'own_pic_bad' ); return false; }
    this._use( skin, made.pic );
    this._thumb( skin, made.thumb );
    this.lost.delete( skin );
    this._choose( 'arts', 'skinArt', skin, 'own', 'theme' );
    if ( this.visit.skin === skin ) this.visit.art = null;
    this.apply();
    if ( ! this.persist ) return true;
    const kept = await dbDo( 'readwrite', ( st ) => { st.put( made.pic, PIC( skin ) ); return st.put( made.thumb, THUMB( skin ) ); } );
    if ( kept ) this.kept.add( skin ); else this.kept.delete( skin );
    this._save( 'ownPics', [ ...this.kept ] );
    if ( ! kept ) this.notice?.( 'own_pic_unsaved' );
    return true;
  }
  // takes away the picture of the theme on the page (the other themes keep theirs)
  async remove() {
    const skin = this.skin, had = this.kept.delete( skin );
    if ( this.own && this.own.skin === skin ) this._use( skin, null );
    this._thumb( skin, null );
    this.lost.delete( skin );
    this._choose( 'arts', 'skinArt', skin, 'theme', 'theme' );
    if ( this.visit.skin === skin ) this.visit.art = null;
    this._save( 'ownPics', [ ...this.kept ] );
    this.apply();
    if ( this.persist && had ) await dbDo( 'readwrite', ( st ) => { st.delete( PIC( skin ) ); return st.delete( THUMB( skin ) ); } );
  }

  // ---- the rows in the Display menu (their markup is in index.html; texts come from data-t)
  mount( root ) {
    this.root = root;
    const on = ( sel, fn ) => root.querySelectorAll( sel ).forEach( ( b ) => b.addEventListener( 'click', () => fn( b ) ) );
    on( '#skin-grid button', ( b ) => this.setSkin( b.dataset.skin ) );
    on( '#art-seg button', ( b ) => this.setArt( b.dataset.art ) );
    on( '#calm-seg button', ( b ) => this.setCalm( b.dataset.calm ) );
    on( '#own-change', () => this.pick() );
    on( '#own-remove', () => this.remove() );
    this.file = root.querySelector( '#own-file' );
    this.file?.addEventListener( 'change', () => { const f = this.file.files && this.file.files[ 0 ]; this.file.value = ''; this.choose( f ); } );
    this.sync();
  }
  sync() {
    const root = this.root;
    if ( ! root ) return;
    const press = ( sel, key, v ) => root.querySelectorAll( sel ).forEach( ( b ) => b.setAttribute( 'aria-pressed', String( b.dataset[ key ] === v ) ) );
    const using = this.shown || this.coming; // an own picture is this theme's background
    press( '#skin-grid button', 'skin', this.skin );
    press( '#art-seg button', 'art', using ? 'own' : this.art === 'own' ? 'theme' : this.art );
    press( '#calm-seg button', 'calm', this.calm );
    const row = root.querySelector( '#own-row' );
    if ( row ) row.hidden = ! using;
    const small = this.thumbs[ this.skin ] || ( this.shown ? this.own.url : '' ), thumb = root.querySelector( '#own-thumb' );
    if ( thumb ) thumb.style.backgroundImage = using && small ? 'url("' + small + '")' : '';
    // a theme that carries an own picture shows it on its tile
    root.querySelectorAll( '#skin-grid button' ).forEach( ( b ) => {
      const view = b.querySelector( '.skin-view' ), k = b.dataset.skin;
      if ( ! view ) return;
      const mine = this.artOf( k ) === 'own' ? this.thumbs[ k ] || ( this.own && this.own.skin === k ? this.own.url : '' ) : '';
      view.style.backgroundImage = mine ? 'url("' + mine + '")' : '';
      view.classList.toggle( 'own', !! mine );
    } );
  }
}
