// Themes (Display menu: "Chủ đề" and "Hình nền"). A theme changes the page's colours and its
// background and nothing else (css/themes.css); the brightness switch (Tối / Sáng) picks each
// theme's night or day set. The background is the theme's own picture, its two colours only, or a
// picture of the student's own.
//
// Kept on this device: the choices with the other display settings (skull.settings: skin, art,
// calm, ownPic; an older version of the app ignores and keeps them), the student's picture in a small
// database of its own ("appearance"), never in the study database (notes and progress are not
// touched). That database is made only once a picture is chosen. The picture is made smaller on
// this device and goes nowhere else.
//
// The inline script in index.html sets data-skin / data-art / data-calm before the first paint;
// this module sets them again the same way, brings the student's picture back, and runs the menu rows.

export const SKINS = [ 'default', 'comic', 'sky', 'meadow' ];
export const ARTS = [ 'theme', 'plain', 'own' ];
export const CALMS = [ 'vivid', 'medium', 'soft' ];

const SETTINGS_KEY = 'skull.settings';
const DB = 'appearance', STORE = 'files', OWN = 'background';
const LONG = 2048, QUALITY = 0.85; // the student's picture as kept: its long side in pixels, its JPEG quality

const oneOf = ( v, list, d ) => list.includes( v ) ? v : d;
function readSettings() {
  try { const s = JSON.parse( localStorage.getItem( SETTINGS_KEY ) || '{}' ); return s && typeof s === 'object' && ! Array.isArray( s ) ? s : {}; }
  catch ( e ) { return {}; }
}

// ---- the own picture's database (one record; the picture as bytes, which every Safari can keep)
function db() {
  return new Promise( ( ok ) => {
    let req;
    try { req = indexedDB.open( DB, 1 ); } catch ( e ) { ok( null ); return; }
    req.onupgradeneeded = () => { if ( ! req.result.objectStoreNames.contains( STORE ) ) req.result.createObjectStore( STORE ); };
    req.onsuccess = () => ok( req.result );
    req.onerror = req.onblocked = () => ok( null );
  } );
}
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

// A chosen file as a JPEG no longer than LONG on its long side: { bytes, type, w, h } or null
async function shrink( file ) {
  let src = null, w = 0, h = 0, url = null;
  try {
    if ( window.createImageBitmap ) { try { src = await createImageBitmap( file, { imageOrientation: 'from-image' } ); } catch ( e ) { src = null; } }
    if ( ! src ) {
      url = URL.createObjectURL( file );
      src = await new Promise( ( ok, bad ) => { const im = new Image(); im.onload = () => ok( im ); im.onerror = bad; im.src = url; } );
    }
    w = src.width || src.naturalWidth; h = src.height || src.naturalHeight;
    if ( ! w || ! h ) return null;
    const k = Math.min( 1, LONG / Math.max( w, h ) ), cw = Math.max( 1, Math.round( w * k ) ), ch = Math.max( 1, Math.round( h * k ) );
    const c = document.createElement( 'canvas' );
    c.width = cw; c.height = ch;
    const ctx = c.getContext( '2d' );
    ctx.fillStyle = '#fff'; ctx.fillRect( 0, 0, cw, ch ); // a see-through picture gets a white ground
    ctx.drawImage( src, 0, 0, cw, ch );
    const blob = await new Promise( ( ok ) => c.toBlob( ok, 'image/jpeg', QUALITY ) );
    c.width = 1; c.height = 1;
    if ( ! blob ) return null;
    return { bytes: await blob.arrayBuffer(), type: 'image/jpeg', w: cw, h: ch };
  } catch ( e ) { return null; } finally {
    if ( url ) URL.revokeObjectURL( url );
    if ( src && src.close ) src.close();
  }
}

export class Themes {
  // params: the address's options (skin, art, calm: presets, never saved); persist: false = nothing is stored (the self-test)
  constructor( { params = null, persist = true, notice = null, text = null } = {} ) {
    this.persist = persist;
    this.notice = notice; // ( key ) => void: a short message by its text key
    this.text = text; // ( key ) => string
    const s = readSettings(), q = ( k ) => params ? params.get( k ) : null;
    this.skin = oneOf( q( 'skin' ) || s.skin, SKINS, 'default' );
    this.art = oneOf( q( 'art' ) || s.art, ARTS, 'theme' );
    this.calm = oneOf( q( 'calm' ) || s.calm, CALMS, 'medium' );
    this.own = null; // { url, w, h }: the student's picture, once it is back from its database
    this.kept = s.ownPic === true; // a picture of the student's is kept on this device
    this.brought = false; // the student's picture is back from its database, or there is none
    this.ready = this._bring();
    this.apply();
  }

  apply() {
    const r = document.documentElement, set = ( k, v ) => { if ( v ) r.setAttribute( k, v ); else r.removeAttribute( k ); };
    set( 'data-skin', this.skin === 'default' ? '' : this.skin );
    // the student's picture only once it is there: while it is on its way the theme's two colours (as the page's
    // first script left it), and the theme's own background when there is none after all
    set( 'data-art', this.art === 'own' ? ( this.own ? 'own' : this.brought ? '' : 'plain' ) : this.art === 'plain' ? 'plain' : '' );
    set( 'data-calm', this.art === 'own' && this.own && this.calm !== 'medium' ? this.calm : '' );
    if ( this.own ) r.style.setProperty( '--bg-own', 'url("' + this.own.url + '")' ); else r.style.removeProperty( '--bg-own' );
    this.sync();
  }

  _save( key, value = this[ key ] ) {
    if ( ! this.persist ) return;
    try { localStorage.setItem( SETTINGS_KEY, JSON.stringify( { ...readSettings(), [ key ]: value } ) ); } catch ( e ) { /* private mode */ }
  }

  setSkin( id ) { this.skin = oneOf( id, SKINS, 'default' ); this._save( 'skin' ); this.apply(); }
  setCalm( v ) { this.calm = oneOf( v, CALMS, 'medium' ); this._save( 'calm' ); this.apply(); }
  setArt( v ) {
    v = oneOf( v, ARTS, 'theme' );
    if ( v === 'own' && ! this.own ) { this.pick(); return; } // no picture yet: choose one first
    this.art = v; this._save( 'art' ); this.apply();
  }

  // the student's picture from an earlier visit (its database is not opened, so not made, when there is none)
  async _bring() {
    const rec = this.kept ? await dbDo( 'readonly', ( st ) => st.get( OWN ) ) : null;
    if ( rec && rec.bytes ) this._use( rec );
    this.brought = true;
    this.apply();
  }
  _use( rec ) {
    if ( this.own ) URL.revokeObjectURL( this.own.url );
    this.own = rec ? { url: URL.createObjectURL( new Blob( [ rec.bytes ], { type: rec.type || 'image/jpeg' } ) ), w: rec.w, h: rec.h } : null;
  }

  pick() { this.file?.click(); }
  async choose( file ) {
    if ( ! file ) return false;
    const rec = await shrink( file );
    if ( ! rec ) { this.notice?.( 'own_pic_bad' ); return false; }
    this._use( rec );
    this.art = 'own'; this._save( 'art' ); this.apply();
    const kept = this.persist ? await dbDo( 'readwrite', ( st ) => st.put( rec, OWN ) ) : true;
    this.kept = !! kept; this._save( 'ownPic', this.kept );
    if ( ! kept ) this.notice?.( 'own_pic_unsaved' );
    return true;
  }
  async remove() {
    this._use( null );
    this.art = 'theme'; this._save( 'art' ); this.apply();
    if ( this.persist && this.kept ) await dbDo( 'readwrite', ( st ) => st.delete( OWN ) );
    this.kept = false; this._save( 'ownPic', false );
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
    press( '#skin-grid button', 'skin', this.skin );
    press( '#art-seg button', 'art', this.art === 'own' && ! this.own ? 'theme' : this.art );
    press( '#calm-seg button', 'calm', this.calm );
    const row = root.querySelector( '#own-row' ), using = this.art === 'own' && !! this.own;
    if ( row ) row.hidden = ! using;
    const thumb = root.querySelector( '#own-thumb' );
    if ( thumb ) thumb.style.backgroundImage = using ? 'url("' + this.own.url + '")' : '';
  }
}
