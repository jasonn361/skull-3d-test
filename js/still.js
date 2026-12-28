// The still of the 3D view for a note page (stage 3a, STAGE3A-SPEC 3.12 and 5.3): takeStill,
// currentView, showView, canTakeStill, and the model's version. Only public members of the
// viewer are used; nothing here keeps a canvas (the short-lived one is let go at once).
import { shared } from './cel-material.js';
import { PLACES } from './places.js';
import { KEEP } from './far.js';

export const STILL_LONG = 2048; // the longest side of a still, in pixels
export const STILL_QUALITY = 0.85;
// How the parts are spread in a stored view (apart.way): 2 since 2026-12-28, when a view with only one layer on opens up
// around the picked part like the others. Views without it are older: one of one layer is spread as it was then.
const SPREAD_WAY = 2;

// false while the 3D view cannot draw: no model yet, the WebGL context lost, or the fallback shader
export function canTakeStill( app ) {
  const v = app && app.viewer;
  return !! ( v && v.level && ! v.fallback && ! ( v.contextLost > v.contextRestored ) );
}

// the loaded model's version: the manifest's data_version, else (the skull) its Full file's size
export function modelVersion( app ) {
  const m = app.manifest || {};
  if ( m.data_version !== undefined && m.data_version !== null ) return String( m.data_version );
  const bytes = m.levels && m.levels.full && m.levels.full.bytes;
  return app.section.id + '-full-' + ( bytes || 0 );
}

// the view as it is now, by the viewer's own names (stored with a view page)
export function currentView( app ) {
  const v = app.viewer, s = app.state;
  const round = ( a ) => a.map( ( x ) => Math.round( x * 1e5 ) / 1e5 );
  // (only: "Only this" is on, since 2026-12-28: the parts it keeps, the layer it hides, whether the others stand pale round
  // them. hidden is what it always was, the parts of that layer and what was hidden before: with every part of the whole
  // body in it a picture's view would be too long to be kept, PIC_VIEW_MAX in js/notes_store.js)
  const parts = [ ...v.parts ].filter( ( [ , p ] ) => ! p.aux ), only = v.keeping && v._rest;
  // (gone: which parts of the layer it hides were hidden before it)
  const gone = only ? [ ...only.gone ].filter( ( id ) => v.parts.get( id )?.hidden && v._spreadKind( id ) === only.kind ) : [];
  return {
    cam: round( v.camera.position.toArray() ), target: round( v.controls.target.toArray() ), fov: v.camera.fov,
    w: v.width, h: v.height, ratio: v.highRatio, section: app.section.id, level: v.level,
    hidden: parts.filter( ( [ , p ] ) => p.hidden && ! v.isRest( p, true ) ).map( ( [ id ] ) => id ), keeping: v.keeping || null,
    ...( only ? { only: { ids: parts.filter( ( [ , p ] ) => ! p.hidden ).map( ( [ id ] ) => id ), kind: only.kind, pale: v.restPale, ...( gone.length ? { gone } : {} ) } } : {} ),
    selected: v.selected || null, apart: { on: !! v.apart.on, id: v.apart.id || null, ...( v.spreadThen ? {} : { way: SPREAD_WAY } ) },
    look: { mode: s.look, theme: s.theme, outlines: !! s.outlines },
    pins: { on: s.landmarks === true, open: ( app.landmarks && app.landmarks.active ) || null },
    ghost: s.ghost === 'faint' ? 'faint' : 'off', places: PLACES,
  };
}

// the page's own background behind the model: the theme's two colours top to bottom and the soft
// patch behind the model (css/app.css)
function paintBackdrop( ctx, w, h ) {
  const css = getComputedStyle( document.documentElement );
  const c1 = css.getPropertyValue( '--bg1' ).trim() || '#232A36', c2 = css.getPropertyValue( '--bg2' ).trim() || '#12151B';
  const g = ctx.createLinearGradient( 0, 0, 0, h );
  g.addColorStop( 0, c1 ); g.addColorStop( 1, c2 );
  ctx.fillStyle = g;
  ctx.fillRect( 0, 0, w, h );
  const light = document.documentElement.getAttribute( 'data-theme' ) === 'light';
  const rgb = light ? '150, 165, 188' : '120, 136, 160', a = light ? 0.26 : 0.32;
  ctx.save();
  ctx.translate( w * 0.5, h * 0.48 );
  ctx.scale( w * 0.6, h * 0.55 );
  const r = ctx.createRadialGradient( 0, 0, 0, 0, 0, 1 );
  r.addColorStop( 0, 'rgba(' + rgb + ', ' + a + ')' ); r.addColorStop( 0.7, 'rgba(' + rgb + ', 0)' );
  ctx.fillStyle = r;
  ctx.fillRect( - 1, - 1, 2, 2 );
  ctx.restore();
}

// One still of the 3D view, in one task: drawn sharp, the model centred in the whole canvas (not
// beside the card), on the theme's background. size: { w, h } in CSS px, to draw at another size
// than the canvas has (a stored view); the viewer's own size, ratio and view offset are put back
// before this returns. Returns { url (a JPEG data URL), w, h } or null.
// use( canvas, w, h, ratio ): given the drawn 3D canvas instead of making the JPEG; its result is returned.
// part: { crop: [ u0, v0, u1, v1 ] (of the whole view; may reach past its edges), w, h (CSS px), ratio }: only that
// piece of the view is drawn, w x h large at that ratio, whatever the zoom is (a label page's picture).
// seen: a picture of the view as it stands (so without a size of its own): from far off it has as few lines as the view has.
// Everything else is a figure, which keeps its lines however small it is drawn (js/far.js)
// A figure shows its parts in their own colours and nothing else, also one that the view itself hides or draws pale ("Only this").
// keep: a Set of part ids; iso: the fine shadow of a part on its own; without the picked part's outline and see-through layer (v.marks). (Painting
// a landmark's bone, regions.setDisplay, may set every part's visibility and those marks again: call it after that)
export function showAlone( v, keep, iso = 1 ) {
  for ( const m of v.marks ) m.visible = false;
  shared.uIso.value = iso;
  for ( const [ id, p ] of v.parts ) {
    if ( ! p.mesh ) continue;
    const was = p.mesh.visible, on = p.mesh.visible = keep.has( id ) && ! p.missing;
    if ( p.hullMesh && ( ! on || ! v.outlines ) ) p.hullMesh.visible = false;
    else if ( p.hullMesh && ! was ) p.hullMesh.visible = ! v.fallback;
  }
}
// the pale rest steps back until the function given back is called
export function noPale( v ) {
  if ( ! v.keeping || ! v.restPale ) return () => {};
  v.restPale = false; v.applyVisibility();
  return () => { if ( v.keeping ) { v.restPale = true; v.applyVisibility(); } };
}
// 2026-12-16 (his ask: the model beside the notes): the small model in a note page's corner borrows
// the 3D view's renderer; anything else that draws with it (a still, a picture turned in place, a
// view shown) first takes it back (the corner model comes again a little later)
export function freeViewer( app ) {
  const f = app && app.viewLease;
  if ( ! f ) return;
  app.viewLease = null;
  try { f(); } catch ( e ) { /* given back as far as it could be */ }
}
export function takeStill( app, size = null, use = null, part = null, seen = ! size ) {
  freeViewer( app );
  if ( ! canTakeStill( app ) ) return null;
  const v = app.viewer, r = v.renderer, cam = v.camera;
  const w = Math.max( 1, Math.round( size ? size.w : v.width ) ), h = Math.max( 1, Math.round( size ? size.h : v.height ) );
  const was = { ratio: r.getPixelRatio(), aspect: cam.aspect, view: cam.view && cam.view.enabled ? { ...cam.view } : null,
    vw: v.width, vh: v.height, vp: shared.uViewport.value.clone() };
  const dw = part ? Math.max( 1, Math.round( part.w ) ) : w, dh = part ? Math.max( 1, Math.round( part.h ) ) : h; // the size drawn
  const resized = dw !== v.width || dh !== v.height;
  const ratio = part ? Math.min( part.ratio, STILL_LONG / Math.max( dw, dh ) ) : Math.min( v.highRatio, STILL_LONG / Math.max( w, h ) );
  let url = null, out = null;
  const c = document.createElement( 'canvas' );
  shared.uNearer.value = ! seen ? KEEP : part ? h * ( part.crop[ 3 ] - part.crop[ 1 ] ) / dh : 1;
  try {
    r.setPixelRatio( ratio );
    if ( resized ) { r.setSize( dw, dh, false ); shared.uViewport.value.set( dw, dh ); }
    cam.aspect = w / h;
    cam.clearViewOffset();
    if ( part ) {
      const [ u0, v0, u1, v1 ] = part.crop, fw = dw / ( u1 - u0 ), fh = dh / ( v1 - v0 );
      cam.setViewOffset( fw, fh, u0 * fw, v0 * fh, dw, dh );
    }
    cam.updateProjectionMatrix();
    v.renderNow();
    if ( use ) out = use( v.canvas, dw, dh, ratio );
    else {
    c.width = Math.max( 1, Math.round( w * ratio ) ); c.height = Math.max( 1, Math.round( h * ratio ) );
    const ctx = c.getContext( '2d' );
    paintBackdrop( ctx, c.width, c.height );
    ctx.drawImage( v.canvas, 0, 0, c.width, c.height );
    url = c.toDataURL( 'image/jpeg', STILL_QUALITY );
    }
  } catch ( e ) { url = null; out = null; } finally {
    c.width = 1; c.height = 1;
    shared.uNearer.value = 1;
    r.setPixelRatio( was.ratio );
    if ( resized ) { r.setSize( was.vw, was.vh, false ); shared.uViewport.value.copy( was.vp ); }
    cam.aspect = was.aspect;
    cam.clearViewOffset();
    if ( was.view ) cam.setViewOffset( was.view.fullWidth, was.view.fullHeight, was.view.offsetX, was.view.offsetY, was.view.width, was.view.height );
    cam.updateProjectionMatrix();
    v.requestRender();
  }
  if ( use ) return out;
  return url && url.indexOf( 'data:image/jpeg' ) === 0 ? { url, w, h } : null;
}

// "Xoay lại góc này": the live 3D view turned to a stored view (the page's section is the one
// loaded; the caller checks). The theme is not changed.
export function showView( app, view ) {
  freeViewer( app );
  if ( ! view || view.section !== app.section.id ) return false;
  const v = app.viewer;
  const hidden = Array.isArray( view.hidden ) && view.hidden.filter( ( id ) => v.parts.has( id ) ), only = view.only;
  // (in one step: with the other layers back for a moment, the finest files of a part alone would be dropped for them)
  if ( hidden ) v.restPale = !! ( only ? only.pale : app.state.restPale );
  if ( hidden && ! ( only && Array.isArray( only.ids ) && v.keepOnly( only.ids, only.kind, [ ...hidden.filter( ( id ) => v._spreadKind( id ) !== only.kind ), ...only.gone || [] ] ) ) ) v.setHidden( hidden );
  const sel = view.selected && v.parts.has( view.selected ) ? view.selected : null;
  if ( sel !== ( v.selected || null ) ) v.select( sel );
  // (a view from before one layer alone opened up as well: spread the way it was, see SPREAD_WAY)
  const then = !! view.apart?.on && ! ( view.apart.way >= SPREAD_WAY );
  if ( v.apart.on && then !== v.spreadThen ) v.setApart( false, 0 );
  if ( ! v.apart.on ) v.spreadThen = then;
  // (the caller may draw the picture in this very task: the parts have to stand in their places now)
  v.planNow = true;
  try { if ( view.apart && !! view.apart.on !== !! v.apart.on ) v.setApart( !! view.apart.on, 0 ); } finally { v.planNow = false; }
  if ( view.look ) {
    if ( view.look.mode && view.look.mode !== app.state.look ) app.setLook( view.look.mode );
    if ( typeof view.look.outlines === 'boolean' && view.look.outlines !== !! app.state.outlines ) app.setOutlines( view.look.outlines );
  }
  if ( Array.isArray( view.cam ) && Array.isArray( view.target ) ) {
    v.tween = v.focusId = v.placed = null; // (it stays as stored: nothing frames a part or a landmark again)
    v.framed = false;
    v.camera.position.fromArray( view.cam );
    v.controls.target.fromArray( view.target );
    v._updateMaxDistance(); // (as far away as it was stored)
    v.controls.update();
  }
  v.requestRender();
  return true;
}

// a JPEG data URL as bytes (for the store), and bytes as a Blob URL (for an <img>)
export function dataUrlBytes( url ) {
  const b = atob( String( url ).split( ',' )[ 1 ] || '' );
  const out = new Uint8Array( b.length );
  for ( let i = 0; i < b.length; i ++ ) out[ i ] = b.charCodeAt( i );
  return out;
}
export function bytesUrl( bytes, type = 'image/jpeg' ) {
  return URL.createObjectURL( new Blob( [ bytes ], { type } ) );
}
