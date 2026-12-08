// Share of a note page (stage 3a, STAGE3A-SPEC 2.7): the page as one PNG picture, with her typed
// note under it when she turns that on. The order of the ways: the system share sheet with the
// PNG alone, Copy image, See picture, and Download only in a browser tab on a laptop. The picture
// is made when the panel opens (never inside the tap), and let go when it closes.
import { deviceHint, isStandalone } from './store.js';
import { t, fill, nameOf } from './i18n.js';
import { el, button, icon } from './note_page.js';

export const PIC_LONG = 2048; // the longest side of the whole picture
export const PIC_PIXELS = 3500000; // and its most pixels
const FONT = 'system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", "Noto Sans", Arial, sans-serif';

// the lines of a text wrapped to a width (words kept whole; a word longer than the line is cut)
export function wrapText( ctx, text, width ) {
  const out = [];
  for ( const para of String( text ).replace( /\r\n?/g, '\n' ).split( '\n' ) ) {
    let line = '';
    for ( const word of para.split( /[ \t]+/ ) ) {
      const next = line ? line + ' ' + word : word;
      if ( ctx.measureText( next ).width <= width || ! line ) {
        line = next;
        while ( ctx.measureText( line ).width > width && line.length > 1 ) {
          let n = line.length - 1;
          while ( n > 1 && ctx.measureText( line.slice( 0, n ) ).width > width ) n --;
          out.push( line.slice( 0, n ) );
          line = line.slice( n );
        }
      } else { out.push( line ); line = word; }
    }
    out.push( line );
  }
  return out;
}

// The sizes of the picture (pure, so it can be checked): the page as large as the limits allow;
// with a text band, the page is made smaller until the band fits or takes half the height, and
// only then are lines cut. lines( width ): the wrapped lines at that width.
export function layoutPicture( sheet, band ) {
  const fit = ( k ) => {
    const W = Math.round( sheet.w * k ), pageH = Math.round( sheet.h * k );
    const maxH = Math.floor( Math.min( PIC_LONG, PIC_PIXELS / W ) );
    return { k, W, pageH, maxH };
  };
  // never larger than the sheet: the page is drawn at its own size, not blown up
  let k = Math.min( 1, PIC_LONG / Math.max( sheet.w, sheet.h ), Math.sqrt( PIC_PIXELS / ( sheet.w * sheet.h ) ) );
  if ( ! band ) { const f = fit( k ); return { ...f, H: f.pageH, bandH: 0, lines: [], cut: false }; }
  for ( let i = 0; i < 60; i ++ ) {
    const f = fit( k ), b = band( f.W ), H = f.pageH + b.height;
    if ( H <= f.maxH && f.W <= PIC_LONG && b.height <= f.pageH ) return { ...f, H, bandH: b.height, lines: b.lines, cut: false, b };
    if ( b.height >= f.pageH ) {
      // the band is already half the picture: the last lines that do not fit are cut
      // (never more than the page's own height, so the band stays at most half the picture)
      const room = Math.max( b.min, Math.min( f.maxH - f.pageH, f.pageH ) ), keep = Math.max( 1, Math.floor( ( room - b.pad ) / b.lh ) );
      const lines = b.lines.slice( 0, keep );
      return { ...f, H: Math.min( f.maxH, f.pageH + b.pad + lines.length * b.lh ), bandH: b.pad + lines.length * b.lh, lines, cut: lines.length < b.lines.length, b };
    }
    k *= 0.94;
  }
  const f = fit( k ), b = band( f.W );
  const keep = Math.max( 1, Math.floor( ( Math.min( f.maxH - f.pageH, f.pageH ) - b.pad ) / b.lh ) ), lines = b.lines.slice( 0, keep );
  return { ...f, H: f.pageH + b.pad + lines.length * b.lh, bandH: b.pad + lines.length * b.lh, lines, cut: lines.length < b.lines.length, b };
}

// Makes the PNG: resolves { blob, w, h }. ink: the open page's Ink; text: '' for the page alone.
export async function makePicture( ink, name, text ) {
  const sheet = ink.sheet, c = document.createElement( 'canvas' ), ctx = c.getContext( '2d' );
  const size = 22, lh = 31, pad = 26, title = 26;
  const band = text ? ( W ) => {
    ctx.font = '400 ' + size + 'px ' + FONT;
    const lines = wrapText( ctx, text, W - 2 * pad );
    return { lines, lh, pad: pad * 2 + title + 12, min: pad * 2 + title + 12 + lh, height: pad * 2 + title + 12 + lines.length * lh };
  } : null;
  const L = layoutPicture( sheet, band );
  const page = new Image();
  page.src = ink.snapshot( Math.max( L.W, L.pageH ), 'image/png' );
  await ( page.decode ? page.decode().catch( () => {} ) : new Promise( ( r ) => { page.onload = page.onerror = r; } ) );
  try {
    c.width = L.W; c.height = L.H;
    ctx.fillStyle = '#ffffff';
    ctx.fillRect( 0, 0, L.W, L.H );
    ctx.drawImage( page, 0, 0, L.W, L.pageH );
    if ( band ) {
      ctx.fillStyle = '#d9dee6';
      ctx.fillRect( 0, L.pageH, L.W, 1 );
      ctx.textBaseline = 'alphabetic';
      ctx.fillStyle = '#18202b';
      ctx.font = '650 ' + title + 'px ' + FONT;
      let nm = name;
      while ( ctx.measureText( nm ).width > L.W - 2 * pad && nm.length > 2 ) nm = nm.slice( 0, - 2 ) + '…';
      ctx.fillText( nm, pad, L.pageH + pad + title - 4 );
      ctx.font = '400 ' + size + 'px ' + FONT;
      ctx.fillStyle = '#28323f';
      L.lines.forEach( ( line, i ) => {
        const last = L.cut && i === L.lines.length - 1;
        let s = last ? line + '…' : line;
        while ( last && ctx.measureText( s ).width > L.W - 2 * pad && s.length > 2 ) s = s.slice( 0, - 2 ) + '…';
        ctx.fillText( s, pad, L.pageH + pad + title + 12 + ( i + 1 ) * lh - 9 );
      } );
    }
    const blob = await new Promise( ( resolve ) => c.toBlob( resolve, 'image/png' ) );
    return blob ? { blob, w: L.W, h: L.H, cut: L.cut } : null;
  } finally { c.width = 1; c.height = 1; page.removeAttribute( 'src' ); }
}

export function shareFileName( index, now = new Date() ) {
  const p = ( n ) => String( n ).padStart( 2, '0' );
  return fill( t( 'share_file_name' ), { date: now.getFullYear() + '-' + p( now.getMonth() + 1 ) + '-' + p( now.getDate() ), n: index } );
}

// which ways this device offers (env: { navigator, window } for the checks with fakes)
export function shareWays( file, env = {} ) {
  const nav = env.navigator || navigator, win = env.window || window;
  let share = false;
  try { share = !! ( file && nav.share && nav.canShare && nav.canShare( { files: [ file ] } ) ); } catch ( e ) { share = false; }
  const copy = !! ( nav.clipboard && typeof nav.clipboard.write === 'function' && typeof win.ClipboardItem === 'function' );
  let standalone = false, ipad = false;
  try { standalone = isStandalone( win ); } catch ( e ) { standalone = false; }
  try { ipad = deviceHint( nav ) === 'home_screen'; } catch ( e ) { ipad = false; }
  const download = ! standalone && ! ipad && 'download' in win.HTMLAnchorElement.prototype;
  return { share, copy, download, preview: true };
}

// o: { ink, part, index, text, onClose, env }. Returns { el, release() }; the caller places el.
export function openShare( o ) {
  const env = o.env || {}, nav = env.navigator || navigator, win = env.window || window;
  const box = el( 'div', 'np-panel' );
  box.id = 'np-share-panel';
  box.setAttribute( 'role', 'dialog' );
  box.setAttribute( 'aria-label', t( 'share' ) );
  const state = { withText: false, file: null, url: null, gen: 0, dead: false };
  const text = String( o.text || '' ).trim();
  const status = el( 'p', 'np-share-status' );
  status.setAttribute( 'role', 'status' );
  const rows = el( 'div', 'np-share-rows' );
  const preview = el( 'div', 'np-share-preview' );
  preview.hidden = true;
  let toggle = null;
  if ( text ) {
    toggle = button( 'menu-toggle np-share-text' );
    toggle.setAttribute( 'aria-pressed', 'false' );
    toggle.append( el( 'span', null, t( 'share_with_text' ) ) );
    const sw = el( 'span', 'switch' );
    sw.setAttribute( 'aria-hidden', 'true' );
    toggle.append( sw );
    toggle.addEventListener( 'click', () => { state.withText = ! state.withText; toggle.setAttribute( 'aria-pressed', String( state.withText ) ); make(); } );
  }
  const row = ( key, ico, fn ) => {
    const b = button( 'np-row' );
    b.dataset.way = key;
    b.append( icon( ico, 20 ), el( 'span', null, t( key ) ) );
    b.addEventListener( 'click', fn );
    b.disabled = true;
    rows.append( b );
    return b;
  };
  const say = ( key, ms ) => {
    status.textContent = key ? t( key ) : '';
    status.hidden = ! key;
    clearTimeout( state.sayTimer );
    if ( key && ms ) state.sayTimer = setTimeout( () => { if ( ! state.dead ) say( null ); }, ms );
  };
  const showPreview = () => {
    if ( ! state.url ) return;
    const img = el( 'img', 'np-share-img' );
    img.alt = '';
    img.src = state.url;
    const hint = el( 'p', 'np-share-hint', t( matchMedia( '(hover: hover) and (pointer: fine)' ).matches ? 'share_preview_hint_mouse' : 'share_preview_hint' ) );
    preview.replaceChildren( hint, img );
    preview.hidden = false;
    box.classList.add( 'previewing' );
  };
  const ways = {
    share: row( 'share', 'share', () => {
      // inside the tap, nothing awaited before it; the PNG alone (no text, no title)
      let p;
      try { p = nav.share( { files: [ state.file ] } ); } catch ( e ) { p = Promise.reject( e ); }
      Promise.resolve( p ).catch( ( e ) => { if ( state.dead || ( e && e.name === 'AbortError' ) ) return; say( 'share_failed' ); showPreview(); } );
    } ),
    copy: row( 'share_copy', 'copy', () => {
      let p;
      try { p = nav.clipboard.write( [ new win.ClipboardItem( { 'image/png': state.file } ) ] ); } catch ( e ) { p = Promise.reject( e ); }
      Promise.resolve( p ).then( () => { if ( ! state.dead ) say( 'copy_done', 4000 ); }, () => { if ( state.dead ) return; say( 'copy_failed' ); showPreview(); } );
    } ),
    download: row( 'share_download', 'download', () => {
      const a = document.createElement( 'a' );
      a.href = state.url; a.download = state.file.name; a.rel = 'noopener'; a.style.display = 'none';
      document.body.append( a );
      a.click();
      a.remove();
    } ),
    preview: row( 'share_preview', 'eye', () => showPreview() ),
  };
  const close = button( 'np-close' );
  close.textContent = t( 'close' );
  close.addEventListener( 'click', () => o.onClose?.() );
  box.append( el( 'h2', 'np-panel-title', t( 'share' ) ) );
  if ( toggle ) box.append( toggle );
  box.append( status, rows, preview, close );

  const drop = () => { if ( state.url ) { URL.revokeObjectURL( state.url ); state.url = null; } state.file = null; };
  async function make() {
    const gen = ++ state.gen;
    drop();
    preview.hidden = true;
    preview.replaceChildren();
    box.classList.remove( 'previewing' );
    for ( const b of Object.values( ways ) ) b.disabled = true;
    say( 'share_busy' );
    let pic = null;
    try { pic = await makePicture( o.ink, nameOf( o.part.name ), state.withText ? text : '' ); } catch ( e ) { pic = null; }
    if ( state.dead || gen !== state.gen ) return;
    if ( ! pic ) { say( 'share_failed' ); return; }
    const name = shareFileName( o.index || 1 );
    try { state.file = new File( [ pic.blob ], name, { type: 'image/png' } ); } catch ( e ) { state.file = pic.blob; }
    state.url = URL.createObjectURL( pic.blob );
    state.size = { w: pic.w, h: pic.h };
    const can = shareWays( state.file, env );
    for ( const k of Object.keys( ways ) ) { ways[ k ].hidden = ! can[ k ]; ways[ k ].disabled = false; }
    say( null );
  }
  make();
  return {
    el: box, state, ways,
    ready: () => !! state.url,
    release() { state.dead = true; clearTimeout( state.sayTimer ); drop(); },
  };
}
