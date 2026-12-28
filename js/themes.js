// Backgrounds (Display menu: "Hình nền"). Behind the model the page shows its own two colours
// ("Mặc định"), the app's cats ("Mèo"), one of the app's painted scenes ("Đồi cỏ", ...) or a picture
// of the student's own. Only the background changes (css/themes.css): the app's colours stay as they
// are, in the dark and in the light look. The student can keep several pictures side by side and
// change between them with one tap; each scene and each picture remembers its own strength.
//
// Kept on this device: the choice with the other display settings (skull.settings: backdrop,
// backdropPics, backdropCalm; an older version of the app ignores and keeps them), the pictures in a
// small database of their own ("appearance"), never in the study database (notes and progress are
// not touched). That database is made only once a picture is chosen. A picture is made smaller on
// this device and goes nowhere else.
//
// The inline script in index.html sets data-backdrop (and data-calm) for the cats and the scenes
// before the first paint (its list of names must match BUILT_IN here); this module sets them again
// the same way, brings the pictures back, and runs the menu row.
import { t, fill } from './i18n.js';

export const SCENES = [ 'hills', 'lanterns', 'sea', 'forest' ]; // the app's painted scenes: themes/<name>_day.jpg, _night.jpg and their small copies (_s)
export const BUILT_IN = [ 'default', 'cats', ...SCENES ];
export const CALMS = [ 'vivid', 'medium', 'soft' ];

const SETTINGS_KEY = 'skull.settings';
const DB = 'appearance', STORE = 'files';
const PIC = ( id ) => 'background:' + id, THUMB = ( id ) => 'thumb:' + id; // a picture, and its small copy for the menu
const LONG = 2048, QUALITY = 0.85; // a picture as kept: its long side in pixels, its JPEG quality
const SMALL = 240; // the small copy's long side
const OWN = 'pic:'; // a choice that is one of the student's pictures: 'pic:' + its id

const oneOf = ( v, list, d ) => list.includes( v ) ? v : d;
const isId = ( v ) => typeof v === 'string' && /^[a-z0-9]{4,24}$/.test( v );
function readSettings() {
  try { const s = JSON.parse( localStorage.getItem( SETTINGS_KEY ) || '{}' ); return s && typeof s === 'object' && ! Array.isArray( s ) ? s : {}; }
  catch ( e ) { return {}; }
}
let made = 0;
const newId = () => Date.now().toString( 36 ) + ( made ++ ).toString( 36 ) + Math.floor( Math.random() * 1296 ).toString( 36 );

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
// several records in one go: { key: record } (a missing one is left out); null = the database could not be read
async function dbGet( keys ) {
  const d = await db(), out = {};
  if ( ! d ) return null;
  return new Promise( ( ok ) => {
    try {
      const tx = d.transaction( STORE, 'readonly' ), st = tx.objectStore( STORE );
      for ( const k of keys ) { const req = st.get( k ); req.onsuccess = () => { if ( req.result ) out[ k ] = req.result; }; }
      tx.oncomplete = () => { d.close(); ok( out ); };
      tx.onerror = tx.onabort = () => { d.close(); ok( null ); };
    } catch ( e ) { try { d.close(); } catch ( e2 ) { /* closed */ } ok( null ); }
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
  // params: the address's options (backdrop=cats: a preset, never saved); persist: false = nothing is stored (the self-test)
  constructor( { params = null, persist = true, notice = null } = {} ) {
    this.persist = persist;
    this.notice = notice; // ( key ) => void: a short message by its text key
    const s = readSettings(), preset = params ? params.get( 'backdrop' ) : null;
    this.pics = Array.isArray( s.backdropPics ) ? [ ...new Set( s.backdropPics.filter( isId ) ) ] : []; // the student's pictures kept on this device, in the order they were added
    this.calms = {}; // scene or picture -> 'vivid' | 'soft' ('medium' is not written)
    if ( s.backdropCalm && typeof s.backdropCalm === 'object' ) for ( const id of [ ...SCENES, ...this.pics ] ) if ( [ 'vivid', 'soft' ].includes( s.backdropCalm[ id ] ) ) this.calms[ id ] = s.backdropCalm[ id ];
    const saved = typeof s.backdrop === 'string' && ( BUILT_IN.includes( s.backdrop ) || ( s.backdrop.startsWith( OWN ) && this.pics.includes( s.backdrop.slice( OWN.length ) ) ) ) ? s.backdrop : 'default';
    // the address's choice holds for this visit until one is made by hand (it is not written)
    this.saved = saved;
    this.byHand = ! BUILT_IN.includes( preset );
    this.current = this.byHand ? saved : preset;
    this.unkept = new Set(); // pictures that could not be saved: they stay until the page is closed
    this.held = {}; // ... their bytes, held here meanwhile (also every picture when nothing is stored)
    this.own = null; // { id, url, w, h }: the picture behind the model, once it is back from the database
    this.thumbs = {}; // picture -> the address of its small copy (for the menu)
    this.lost = new Set(); // pictures that could not be brought back on this visit
    this.fetching = null;
    this.both = null; // { scene, pics }: the day and the night picture of the scene that is on, held ready
    this.drawn = ''; // the pictures' tiles as last built
    this.over = [ 'spread-amount', 'rest-pale' ].map( ( id ) => document.getElementById( id ) ).filter( Boolean ); // what comes and goes over the view buttons
    this.ready = this._bring();
    this.apply();
    // the tiles' names follow the page's language (the same hook as the Home Screen card)
    if ( window.MutationObserver ) new MutationObserver( () => { this.drawn = ''; this.sync(); } ).observe( document.documentElement, { attributes: true, attributeFilter: [ 'lang' ] } );
    // the spread's slider or the switch of "Only this" comes or goes, and the cats sit over it (css/themes.css)
    if ( window.MutationObserver ) for ( const el of this.over ) new MutationObserver( () => this._seat() ).observe( el, { attributes: true, attributeFilter: [ 'hidden' ] } );
  }

  // the student's picture chosen as the background (its id), if one is
  get picId() { return this.current.startsWith( OWN ) ? this.current.slice( OWN.length ) : null; }
  // the app's scene chosen as the background (its name), if one is
  get scene() { return SCENES.includes( this.current ) ? this.current : null; }
  // the strength of the scene or picture that is the background now
  get calm() { return this.calms[ this.picId || this.scene ] || 'medium'; }
  // that picture is the one behind the model
  get shown() { const id = this.picId; return !! id && !! this.own && this.own.id === id; }
  // ... or is on its way from the database
  get coming() { const id = this.picId; return !! id && ! this.shown && ! this.lost.has( id ); }

  apply() {
    const r = document.documentElement, set = ( k, v ) => { if ( v ) r.setAttribute( k, v ); else r.removeAttribute( k ); };
    const shown = this.shown, scene = this.scene;
    if ( r.getAttribute( 'data-backdrop' ) !== ( shown ? 'own' : this.current ) ) r.removeAttribute( 'data-glide' ); // another picture stands in its place at once (it glides only when the stage changes)
    // a picture only once it is there: while it is on its way, and when it cannot be brought back, the page's own background
    set( 'data-backdrop', shown ? 'own' : this.current === 'cats' || scene ? this.current : '' );
    set( 'data-calm', ( shown || scene ) && this.calm !== 'medium' ? this.calm : '' );
    if ( shown ) r.style.setProperty( '--bg-own', 'url("' + this.own.url + '")' ); else r.style.removeProperty( '--bg-own' );
    if ( this.coming ) this._fetch( this.picId );
    this._both( scene );
    this._seat();
    this.sync();
  }

  // the stage is about to change (js/main.js updateInsets): the picture glides there with the model, or stands there at once
  glides( on ) { const r = document.documentElement; r.toggleAttribute( 'data-glide', on && r.hasAttribute( 'data-backdrop' ) ); }
  // the cats sit on the view buttons, or on what stands over them
  _seat() {
    const r = document.documentElement, on = ( id ) => this.current === 'cats' && this.over.some( ( el ) => el.id === id && ! el.hidden );
    r.toggleAttribute( 'data-slider', on( 'spread-amount' ) );
    r.toggleAttribute( 'data-rest', on( 'rest-pale' ) );
  }

  // a scene's day and night picture both, once the page is quiet: a change between the light and the dark
  // look then swaps them at once, without the bare page showing until the other file has come
  _both( scene ) {
    if ( ! scene ) { this.both = null; return; }
    if ( this.both && this.both.scene === scene ) return;
    const both = this.both = { scene, pics: [] };
    const go = () => { if ( this.both === both ) both.pics = [ 'day', 'night' ].map( ( when ) => { const im = new Image(); im.src = `themes/${ scene }_${ when }.jpg`; return im; } ); };
    if ( document.readyState === 'complete' ) setTimeout( go, 300 ); else window.addEventListener( 'load', () => setTimeout( go, 3000 ), { once: true } );
  }

  _save( changes ) {
    if ( ! this.persist ) return;
    try {
      const s = { ...readSettings(), ...changes };
      for ( const k of Object.keys( changes ) ) if ( changes[ k ] === undefined ) delete s[ k ];
      localStorage.setItem( SETTINGS_KEY, JSON.stringify( s ) );
    } catch ( e ) { /* private mode */ }
  }
  // what is written: the pictures that are kept, the strengths (of the scenes and of those pictures), and the choice (a picture that is not kept is not written as the choice)
  _saveAll() {
    const kept = this.pics.filter( ( id ) => ! this.unkept.has( id ) ), calms = {};
    for ( const id of [ ...SCENES, ...kept ] ) if ( this.calms[ id ] ) calms[ id ] = this.calms[ id ];
    if ( this.byHand ) this.saved = this.current;
    const id = this.saved.startsWith( OWN ) ? this.saved.slice( OWN.length ) : null;
    this._save( {
      backdrop: this.saved === 'default' || ( id && this.unkept.has( id ) ) ? undefined : this.saved,
      backdropPics: kept.length ? kept : undefined,
      backdropCalm: Object.keys( calms ).length ? calms : undefined,
    } );
  }

  // 'default', 'cats', a scene's name or 'pic:' + a picture's id
  setBackdrop( v ) {
    this.current = BUILT_IN.includes( v ) || ( typeof v === 'string' && v.startsWith( OWN ) && this.pics.includes( v.slice( OWN.length ) ) ) ? v : 'default';
    this.byHand = true;
    this._saveAll();
    this.apply();
  }
  // the strength of the scene or picture that is the background now
  setCalm( v ) {
    const id = this.picId || this.scene;
    if ( ! id ) return;
    v = oneOf( v, CALMS, 'medium' );
    if ( v === 'medium' ) delete this.calms[ id ]; else this.calms[ id ] = v;
    this._saveAll();
    this.apply();
  }

  // the small copies of the pictures kept from earlier visits, for the menu (the database is not
  // opened, so not made, when no picture is kept). A picture whose copy is gone from the database is
  // gone (the browser may clear a site's storage): it leaves the list.
  async _bring() {
    if ( ! this.pics.length ) return;
    const ids = [ ...this.pics ], got = await dbGet( ids.map( THUMB ) );
    if ( ! got ) { for ( const id of ids ) this.lost.add( id ); this.apply(); return; } // not readable now: nothing is forgotten
    let gone = false;
    for ( const id of ids ) {
      if ( got[ THUMB( id ) ] ) { if ( ! this.thumbs[ id ] ) this._thumb( id, got[ THUMB( id ) ] ); }
      else if ( ! this.unkept.has( id ) && this.pics.includes( id ) ) { this._forget( id ); gone = true; }
    }
    if ( gone ) this._saveAll();
    this.apply();
  }
  // the kept picture that is the background now
  async _fetch( id ) {
    if ( this.fetching === id ) return;
    this.fetching = id;
    const rec = this.held[ id ] || await dbDo( 'readonly', ( st ) => st.get( PIC( id ) ) );
    if ( this.fetching === id ) this.fetching = null;
    if ( ! rec || ! rec.bytes ) { this.lost.add( id ); if ( this.picId === id ) this.apply(); return; }
    if ( this.picId !== id || this.shown ) return; // another background by now
    this._use( id, rec );
    this.apply();
  }
  _use( id, rec ) {
    if ( this.own ) URL.revokeObjectURL( this.own.url );
    this.own = rec ? { id, url: address( rec ), w: rec.w, h: rec.h } : null;
  }
  _thumb( id, rec ) {
    if ( this.thumbs[ id ] ) URL.revokeObjectURL( this.thumbs[ id ] );
    if ( rec ) this.thumbs[ id ] = address( rec ); else delete this.thumbs[ id ];
  }
  // a picture leaves the list (not the database: see remove)
  _forget( id ) {
    this.pics = this.pics.filter( ( k ) => k !== id );
    delete this.calms[ id ];
    delete this.held[ id ];
    this.unkept.delete( id );
    this.lost.delete( id );
    this._thumb( id, null );
    if ( this.own && this.own.id === id ) this._use( id, null );
    if ( this.picId === id ) this.current = 'default';
    if ( this.saved === OWN + id ) this.saved = 'default';
  }

  pick() { this.file?.click(); }
  // pictures chosen by the student, one or several at once: each is added, and the first becomes the background
  async choose( files ) {
    files = [ ...( files || [] ) ];
    if ( ! files.length ) return 0;
    let added = 0, bad = 0, unsaved = 0;
    for ( const file of files ) {
      const out = await shrink( file );
      if ( ! out ) { bad ++; continue; }
      const id = newId();
      this.pics.push( id );
      this._thumb( id, out.thumb );
      if ( ! added ) { this._use( id, out.pic ); this.current = OWN + id; this.byHand = true; }
      added ++;
      this.apply();
      if ( ! this.persist ) { this.held[ id ] = out.pic; continue; }
      const kept = await dbDo( 'readwrite', ( st ) => { st.put( out.pic, PIC( id ) ); return st.put( out.thumb, THUMB( id ) ); } );
      if ( ! kept ) { this.unkept.add( id ); this.held[ id ] = out.pic; unsaved ++; }
      this._saveAll();
    }
    if ( bad ) this.notice?.( 'own_pic_bad' );
    else if ( unsaved ) this.notice?.( 'own_pic_unsaved' );
    return added;
  }
  // takes away the picture that is the background now (the others stay)
  async remove() {
    const id = this.picId;
    if ( ! id ) return;
    const kept = ! this.unkept.has( id );
    this._forget( id );
    this.byHand = true;
    this._saveAll();
    this.apply();
    if ( this.persist && kept ) await dbDo( 'readwrite', ( st ) => { st.delete( PIC( id ) ); return st.delete( THUMB( id ) ); } );
  }

  // ---- the row in the Display menu (its markup is in index.html; texts come from data-t)
  mount( root ) {
    this.root = root;
    const grid = root.querySelector( '#backdrop-grid' );
    grid?.addEventListener( 'click', ( e ) => {
      const b = e.target.closest( 'button' );
      if ( ! b || ! grid.contains( b ) ) return;
      if ( b.id === 'backdrop-add' ) this.pick(); else if ( b.dataset.backdrop ) this.setBackdrop( b.dataset.backdrop );
    } );
    root.querySelectorAll( '#calm-seg button' ).forEach( ( b ) => b.addEventListener( 'click', () => this.setCalm( b.dataset.calm ) ) );
    root.querySelector( '#own-remove' )?.addEventListener( 'click', () => this.remove() );
    this.file = root.querySelector( '#own-file' );
    this.file?.addEventListener( 'change', () => { const files = [ ...( this.file.files || [] ) ]; this.file.value = ''; this.choose( files ); } );
    this.sync();
  }
  sync() {
    const root = this.root, grid = root && root.querySelector( '#backdrop-grid' );
    if ( ! grid ) return;
    // a tile for each of the student's pictures, before the "add" tile (built again only when they change)
    const now = this.pics.map( ( id ) => id + '=' + ( this.thumbs[ id ] || ( this.own && this.own.id === id ? this.own.url : '' ) ) ).join( '|' ) + '#' + document.documentElement.lang;
    if ( now !== this.drawn ) {
      this.drawn = now;
      grid.querySelectorAll( 'button.own' ).forEach( ( b ) => b.remove() );
      const add = grid.querySelector( '#backdrop-add' );
      this.pics.forEach( ( id, i ) => {
        const b = document.createElement( 'button' ), view = document.createElement( 'span' ), name = document.createElement( 'span' );
        b.type = 'button'; b.className = 'own'; b.dataset.backdrop = OWN + id;
        view.className = 'backdrop-view'; view.setAttribute( 'aria-hidden', 'true' );
        const small = this.thumbs[ id ] || ( this.own && this.own.id === id ? this.own.url : '' );
        if ( small ) view.style.backgroundImage = 'url("' + small + '")';
        name.textContent = fill( t( 'backdrop_pic' ), { n: String( i + 1 ) } );
        b.append( view, name );
        grid.insertBefore( b, add );
      } );
    }
    grid.querySelectorAll( 'button[data-backdrop]' ).forEach( ( b ) => b.setAttribute( 'aria-pressed', String( b.dataset.backdrop === this.current ) ) );
    root.querySelectorAll( '#calm-seg button' ).forEach( ( b ) => b.setAttribute( 'aria-pressed', String( b.dataset.calm === this.calm ) ) );
    // a scene or a picture has a strength; only a picture of the student's own can be removed
    const row = root.querySelector( '#own-row' ), remove = root.querySelector( '#own-remove' );
    if ( row ) row.hidden = ! this.picId && ! this.scene;
    if ( remove ) remove.hidden = ! this.picId;
  }
}
