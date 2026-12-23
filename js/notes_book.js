// Her note pages as one book (brief 48, his ask 2026-12-15: "the next page on notes should be a
// continuous scroll seamless ... Kind of like scrolling thru a book"). The open page (js/note_page.js)
// is the one she writes on; the page before it lies just over its top and the next page just under
// its foot, drawn as still pictures (js/ink.js paintSheet) with a labelled join between them
// ("Trang 2 · Xương trán", "Phần tiếp: Xương đỉnh · Trang 1"). The sheet scrolls on into them (the
// drawing area's room, Ink.setRoom). When she lets go with another page mostly in view, that page
// becomes the open one in place: the same spot on the screen, no slide, no button. Only the two
// pages next to the open one are drawn (memory: an old iPad); the rest are read when they come next.
// Another region is a stop ("Vùng tiếp: ..."): the switch reloads the app, so it waits for one more
// pull past it, or a tap. The order is notesOrder() of js/notes_ui.js (region, part, page).
import { sheetPainting } from './ink.js';
import { fill, nameCap, nameOf, t } from './i18n.js';
import { lookOf, openPage, toInk, paintBoxes, picHoles, keptPics, readBlob, goLabel, GO_ROOM, GO_PULL, THUMB_LONG, el, button, icon, BLANK_SHEET } from './note_page.js';

const $ = ( id ) => document.getElementById( id );
// the joins between two pages (css px): pages of one part, a new part
export const JOIN = { page: 44, part: 76, region: 76 };
const STOP = 96; // the region stop (and the first / last page's band: GO_ROOM)
const BAND_WORDS = 40; // px of a band in view from which its words show
const MAX_PIX = 2600000; // device pixels of one page picture at most
const ARROW = { next: '<path d="M7 10l5 5 5-5"/>', prev: '<path d="M7 14l5-5 5 5"/>' };
const reduceMotion = () => !! window.matchMedia?.( '(prefers-reduced-motion: reduce)' ).matches;

// the scale a page opens at in an area of aw x ah: the whole sheet; a label page on a wide screen
// fitted to the width (at most 900 px), as note_page.js opens it
export function openScale( sheet, aw, ah, label ) {
  const fit = Math.min( aw / sheet.w, ah / sheet.h );
  if ( label && aw >= 900 ) { const want = Math.min( aw - 32, 900 ) / sheet.w; if ( want > fit * 1.15 ) return Math.min( want, fit * 4 ); }
  return fit;
}
const marksOf = ( marks ) => Object.keys( marks || {} ).map( ( k ) => ( { stroke: k, del: !! marks[ k ].del, hlc: marks[ k ].hlc } ) );
// a page's picture is kept as an image, not a canvas: the iPad's canvas memory is small and the
// note page holds only its two drawing canvases (check_notes_page PC7); a canvas is let go at once
const free = ( X ) => {
  if ( ! X ) return;
  if ( X.tagName === 'CANVAS' ) { X.width = 1; X.height = 1; }
  else if ( X.dataset && X.dataset.url ) { const u = X.dataset.url; delete X.dataset.url; X.removeAttribute( 'src' ); URL.revokeObjectURL( u ); }
};
async function toPicture( canvas ) {
  const blob = await new Promise( ( r ) => { try { canvas.toBlob( r, 'image/jpeg', 0.9 ); } catch ( e ) { r( null ); } } );
  if ( ! blob ) return null;
  const url = URL.createObjectURL( blob ), img = new Image();
  img.dataset.url = url;
  img.alt = '';
  img.draggable = false;
  img.src = url;
  try { await img.decode(); } catch ( e ) { URL.revokeObjectURL( url ); return null; }
  return img;
}
// 2026-12-17 (his ask: pages must not flash or go blank as she scrolls back and forth): the pictures of
// the last pages drawn are kept (as JPEG URLs) and shown at once; the page is read again behind it and
// drawn anew only if it changed
const LEAVES = new Map(); // page id -> { url, sheet, s, px, sig }
const KEEP_LEAVES = 6;
function keepLeaf( page, rec ) {
  const had = LEAVES.get( page );
  LEAVES.delete( page );
  if ( had && had.url !== rec.url ) { try { URL.revokeObjectURL( had.url ); } catch ( e ) { /* gone */ } }
  LEAVES.set( page, rec );
  while ( LEAVES.size > KEEP_LEAVES ) {
    const [ k, v ] = LEAVES.entries().next().value;
    LEAVES.delete( k );
    try { URL.revokeObjectURL( v.url ); } catch ( e ) { /* gone */ }
  }
}
// a page opened (it may change): its kept picture is let go
export function forgetLeaf( page ) {
  const had = LEAVES.get( page );
  if ( ! had ) return;
  LEAVES.delete( page );
  // (an image already shown stays drawn when its URL goes)
  try { URL.revokeObjectURL( had.url ); } catch ( e ) { /* gone */ }
}
// what a page's picture shows: its sheet, background, strokes, marks and boxes
const sigOf = ( r ) => {
  const h = r.header || {};
  const st = ( r.strokes || [] ).map( ( x ) => x.hlc ).join( ',' );
  const bx = ( r.boxes || [] ).map( ( b ) => [ b.hlc, b.x, b.y, b.w, b.text, b.colour, b.size, b.note, b.h, b.fmt, b.pic && b.pic.id ].join( ':' ) ).join( ',' );
  const mk = Object.keys( r.marks || {} ).map( ( k ) => k + ( r.marks[ k ].del ? 'd' : '' ) ).join( ',' );
  return JSON.stringify( [ h.sheet, h.bg, h.look || null, st, bx, mk, !! r.hasStill ] );
};
const leafImg = ( url, keepUrl ) => {
  const img = new Image();
  img.alt = '';
  img.draggable = false;
  img.src = url;
  if ( ! keepUrl ) img.dataset.url = url;
  return img;
};
const isLabel = ( bg ) => !! ( bg && bg.label && Array.isArray( bg.label.pins ) );

export class Book {
  constructor( pg ) {
    this.pg = pg;
    forgetLeaf( pg.page.id ); // the open page may change: its kept picture is let go
    this.go = null; // { prev, next } targets (notes_ui neighbours)
    this.leaf = { prev: null, next: null }; // a page drawn next to the open one: { tg, el, canvas, sheet, s, w, h, join, ready }
    this.band = { prev: null, next: null }; // a stop (another region) or an end (no page): its element
    this.room = null;
    this.on = false; // the book scrolls only at the page's own scale (a pinch zoom is the page alone)
    this.headW = 0; // the width the heads between the pages were measured at
    this.inView = null; // the page mostly in view when it is not the open one: 'prev' | 'next' | null
    this.ask = 0;
    this.pullF = { prev: 0, next: 0 };
    this.own = null; // the open page as a picture: { canvas, ver, k } (makeOwn)
    this.thumb = null; // its thumbnail: { ver, jpeg }
    this.carry = pg.o.carry || null; // the page she came from, as a picture: { dir, page, canvas, sheet, s, join }
    // it shows at once where it was, and the sheet has room for it (the order is read after)
    const c = this.carry;
    if ( c && pg.ink ) {
      pg.area.append( c.canvas );
      const size = c.join + c.sheet.h * c.s;
      this.on = true;
      this.roomKey = 'carry';
      pg.ink.setRoom( { top: c.dir === 'prev' ? size : GO_ROOM, bottom: c.dir === 'next' ? size : GO_ROOM } );
    }
    this.refresh();
  }
  scale0( v ) {
    const pg = this.pg;
    return openScale( pg.page.sheet, v ? v.aw : pg.area.clientWidth, v ? v.ah : pg.area.clientHeight, !! pg.label );
  }
  refresh() {
    const pg = this.pg;
    if ( pg.closed ) return;
    const ask = ++ this.ask;
    const cur = { id: pg.page.id, part: pg.part.id, sec: pg.page.sec || pg.part.sec, stored: pg.stored, name: pg.part.name, retired: !! pg.o.retired, order: pg.page.order ?? null };
    Promise.resolve().then( () => pg.o.neighbours( cur ) ).then( ( go ) => {
      if ( pg.closed || ask !== this.ask ) return;
      this.go = go || null;
      this.build();
    }, () => {} );
  }
  // ---- the pages and bands around the open page ----
  build() {
    const pg = this.pg, go = this.go;
    if ( ! go && this.roomKey === 'carry' ) this.roomKey = '';
    for ( const dir of [ 'prev', 'next' ] ) {
      const tg = go && go[ dir ], had = this.leaf[ dir ];
      if ( had && ( ! tg || had.tg.page !== tg.page || had.tg.kind !== tg.kind ) ) { this.dropLeaf( dir ); }
      if ( this.band[ dir ] ) { this.band[ dir ].remove(); this.band[ dir ] = null; }
      if ( ! go ) continue;
      // 2026-12-16 (his ask): the pages of another region are in the book too (no stop, no reload)
      if ( tg && ( tg.kind === 'page' || tg.kind === 'part' || tg.kind === 'region' ) ) {
        if ( ! this.leaf[ dir ] ) this.makeLeaf( dir, tg );
        else this.leaf[ dir ].tg = tg;
      } else { this.band[ dir ] = this.makeBand( dir, tg ); this.fitHead( dir ); }
    }
    if ( this.carry ) { const c = this.carry; this.carry = null; if ( ! this.leaf[ c.dir ] || this.leaf[ c.dir ].tg.page !== c.page ) { c.canvas.remove(); free( c.canvas ); } }
    this.syncRoom( true );
    if ( pg.goView ) this.place( pg.goView );
  }
  // the join over a page: what it is, from the page over it ("Trang 2 · Xương trán" in one part,
  // "Phần tiếp: Xương đỉnh · Trang 1" at a new part)
  joinEl( kind, tg ) {
    const j = el( 'div', 'nb-join nb-join-' + kind );
    j.style.height = JOIN[ kind ] + 'px';
    const w = goLabel( 'next', tg );
    if ( kind === 'part' || kind === 'region' ) {
      const head = el( 'div', 'nb-join-head' );
      head.append( el( 'span', 'nb-join-kind', w.kind + ': ' ), el( 'span', 'nb-join-where', w.where ) );
      j.append( head );
    } else j.append( el( 'span', 'nb-join-text', w.where ) );
    j.setAttribute( 'aria-hidden', 'true' );
    return j;
  }
  makeLeaf( dir, tg ) {
    const pg = this.pg, box = el( 'div', 'nb-leaf nb-leaf-' + dir );
    box.dataset.dir = dir;
    box.dataset.page = tg.page;
    // the join lies between the two pages: over the next page, under the page before
    const kind = tg.kind;
    const join = dir === 'next' ? this.joinEl( kind, tg ) : this.joinEl( kind, { kind, i: pg.index || 1, name: pg.part.name, labelKey: this.go && this.go.here && this.go.here.labelKey } );
    const L = { tg, el: box, canvas: null, sheet: null, s: 0, w: 0, h: 0, join: JOIN[ kind ], joinEl: join, ready: false };
    this.leaf[ dir ] = L;
    pg.area.append( box );
    // a Pencil or a mouse on the next page: that page opens (she meant to write there)
    box.addEventListener( 'pointerdown', ( e ) => { if ( e.pointerType !== 'touch' && L.ready ) { e.preventDefault(); this.turn( dir ); } } );
    const c = this.carry;
    if ( c && c.dir === dir && c.page === tg.page ) {
      this.carry = null;
      L.label = c.label;
      this.fillLeaf( L, c.sheet, c.s, c.canvas );
    } else this.loadLeaf( L ).catch( () => {} );
    return L;
  }
  fillLeaf( L, sheet, s, canvas ) {
    L.sheet = sheet; L.s = s; L.w = sheet.w * s; L.h = sheet.h * s;
    if ( canvas.tagName === 'CANVAS' ) {
      L.px = [ canvas.width, canvas.height ];
      // the page she left, still a canvas: it becomes an image as soon as it is made
      toPicture( canvas ).then( ( img ) => {
        if ( ! img ) return;
        if ( L.canvas !== canvas || ( this.leaf.prev !== L && this.leaf.next !== L ) ) { free( img ); return; }
        img.className = 'nb-sheet';
        img.style.cssText = canvas.style.cssText;
        canvas.replaceWith( img );
        L.canvas = img;
        free( canvas );
        // the page she just left, as it is: kept (its sign is read the next time it is drawn)
        keepLeaf( L.tg.page, { url: img.dataset.url, sheet, s, px: L.px, sig: null, label: !! L.label } );
        delete img.dataset.url;
      } );
    }
    canvas.classList.add( 'nb-sheet' );
    canvas.classList.remove( 'nb-freeze' );
    canvas.style.width = L.w + 'px'; canvas.style.height = L.h + 'px';
    canvas.style.left = ''; canvas.style.top = ''; canvas.style.transform = '';
    L.canvas = canvas;
    const dir = L.el.dataset.dir;
    L.el.replaceChildren( ...( dir === 'next' ? [ L.joinEl, canvas ] : [ canvas, L.joinEl ] ) );
    L.ready = true;
    this.fitHead( dir );
    this.syncRoom( true );
    if ( this.pg.goView ) this.place( this.pg.goView );
  }
  // read the page and draw it once, at the scale it opens at (lined, grid, its still, its text
  // boxes; its pictures as their places)
  async loadLeaf( L ) {
    const pg = this.pg, notes = pg.notes, live = () => this.leaf.prev === L || this.leaf.next === L;
    const kept = LEAVES.get( L.tg.page );
    // a kept picture of the page: at once, if it is at this scale
    let shown = null;
    if ( kept && kept.sheet ) {
      const s0 = openScale( kept.sheet, pg.area.clientWidth, pg.area.clientHeight, !! kept.label );
      if ( Math.abs( s0 / kept.s - 1 ) < 0.01 ) {
        shown = kept;
        const img = leafImg( kept.url, true );
        img.className = 'nb-sheet';
        let ok = true;
        try { await img.decode(); } catch ( e ) { ok = false; /* drawn anew below */ }
        if ( ! live() ) return;
        if ( ok ) { this.fillLeaf( L, kept.sheet, kept.s, img ); L.px = kept.px; } else shown = null;
      }
    }
    const r = await notes.readPage( L.tg.page );
    if ( ! live() ) return;
    const sig = sigOf( r );
    if ( shown && LEAVES.get( L.tg.page ) === shown ) {
      if ( shown.sig === null ) shown.sig = sig;
      if ( shown.sig === sig ) return;
    }
    const h = r.header || {}, sheet = h.sheet && h.sheet.w > 0 && h.sheet.h > 0 ? h.sheet : { ...BLANK_SHEET }, bg = h.bg || { kind: 'plain' };
    const s = openScale( sheet, pg.area.clientWidth, pg.area.clientHeight, isLabel( bg ) );
    let img = null;
    if ( bg.kind === 'view' ) {
      let bytes = null;
      if ( r.hasStill ) { const rec = await readBlob( notes, 'still:' + L.tg.page.slice( 5 ) ); if ( rec && rec.jpeg instanceof Uint8Array ) bytes = rec.jpeg; }
      if ( ! bytes && r.thumb && r.thumb.jpeg instanceof Uint8Array ) bytes = r.thumb.jpeg;
      if ( bytes ) { try { img = await createImageBitmap( new Blob( [ bytes ], { type: 'image/jpeg' } ) ); } catch ( e ) { img = null; } }
    }
    if ( this.leaf.prev !== L && this.leaf.next !== L ) { if ( img && img.close ) img.close(); return; }
    const look = lookOf( h ), kind = look.kind;
    const boxes = ( r.boxes || [] ).map( ( b ) => ( { hlc: b.hlc, prev: b.prev, x: b.x, y: b.y, w: b.w, text: b.text, colour: b.colour, size: b.size, pic: b.pic, note: b.note, at: b.at, h: b.h, fmt: b.fmt, clash: false } ) );
    // its pictures drawn in (not their places only)
    const pics = boxes.some( ( b ) => b.pic ) ? await keptPics( notes, boxes ) : null;
    if ( ! live() ) { if ( img && img.close ) img.close(); return; }
    const css = { w: sheet.w * s, h: sheet.h * s };
    let ratio = Math.min( window.devicePixelRatio || 1, 2 );
    if ( css.w * css.h * ratio * ratio > MAX_PIX ) ratio = Math.sqrt( MAX_PIX / ( css.w * css.h ) );
    const canvas = document.createElement( 'canvas' );
    canvas.width = Math.max( 1, Math.round( css.w * ratio ) ); canvas.height = Math.max( 1, Math.round( css.h * ratio ) );
    const ctx = canvas.getContext( '2d' );
    if ( ctx ) {
      // (a few milliseconds a frame, after the open page's own ink)
      const whole = await pg.ink.aside( sheetPainting( ctx, { sheet, strokes: r.strokes, toInk, marks: marksOf( r.marks ), kind, paper: look.paper, img,
        holes: picHoles( boxes ), k: s * ratio, decor: boxes.length ? ( c ) => paintBoxes( c, boxes, kind !== 'blank', pics ) : null } ) );
      if ( ! whole || ! live() ) { free( canvas ); if ( img && img.close ) img.close(); return; }
    }
    if ( img && img.close ) img.close();
    const px = [ canvas.width, canvas.height ];
    const pic = await toPicture( canvas );
    if ( pic ) free( canvas );
    if ( ! live() ) { free( pic || canvas ); return; }
    if ( pic ) { keepLeaf( L.tg.page, { url: pic.dataset.url, sheet, s, px, sig, label: isLabel( bg ) } ); delete pic.dataset.url; }
    const old = L.ready ? L.canvas : null;
    this.fillLeaf( L, sheet, s, pic || canvas );
    if ( old && old !== L.canvas ) free( old );
    L.px = px;
  }
  dropLeaf( dir ) {
    const L = this.leaf[ dir ];
    if ( ! L ) return;
    this.leaf[ dir ] = null;
    free( L.canvas );
    L.el.remove();
  }
  // a stop (another region: one more pull, or a tap, switches) or an end (no page that way)
  makeBand( dir, tg ) {
    const pg = this.pg, band = el( 'div', 'np-go-band np-go-' + dir );
    band.dataset.dir = dir;
    band.style.height = ( tg ? STOP : GO_ROOM ) + 'px';
    if ( tg ) {
      const w = goLabel( dir, tg );
      const b = button( 'np-go nb-stop' );
      b.id = 'np-go-' + dir;
      b.dataset.kind = tg.kind;
      b.dataset.page = tg.page;
      const ring = el( 'span', 'np-go-ring' );
      ring.setAttribute( 'aria-hidden', 'true' );
      ring.innerHTML = '<svg viewBox="0 0 40 40" width="40" height="40"><circle class="np-go-track" cx="20" cy="20" r="17"/><circle class="np-go-fill" cx="20" cy="20" r="17" pathLength="100"/></svg>'
        + '<svg class="np-go-arrow" viewBox="0 0 24 24" width="22" height="22"><g fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">' + ARROW[ dir ] + '</g></svg>';
      const words = el( 'span', 'np-go-words' );
      const main = el( 'span', 'np-go-main' );
      main.append( el( 'span', 'np-go-kind', w.kind + ': ' ), el( 'span', 'np-go-where', w.where ) );
      words.append( main, el( 'span', 'np-go-sub', t( 'np_go_hint' ) ) );
      b.append( ring, words );
      b.setAttribute( 'aria-label', w.text );
      b.addEventListener( 'click', () => this.jump( dir ) );
      band.append( b );
    } else {
      const end = el( 'div', 'np-go np-go-end' );
      end.id = 'np-go-' + dir;
      // 2026-12-17 (his ask): the very first page has its header too (region · part · page), as
      // every part's first page has over it in the book, so she knows where she is
      if ( dir === 'prev' ) {
        const here = this.go && this.go.here, head = el( 'div', 'nb-join-head np-go-first-head' );
        const key = here && here.labelKey;
        if ( key ) head.append( el( 'span', 'nb-join-kind', t( key ) + ' · ' ) );
        head.append( el( 'span', 'nb-join-where', nameCap( pg.part.name ) + ' · ' + fill( t( 'page_label' ), { n: pg.index || 1 } ) ) );
        const words = el( 'div', 'np-go-first' );
        words.append( head, el( 'span', 'np-go-endword', t( 'np_go_first' ) ) );
        end.classList.add( 'first' );
        end.append( words );
      } else end.append( el( 'span', 'np-go-endword', t( 'np_go_last' ) ) );
      if ( dir === 'next' ) {
        const add = button( 'np-go-new' );
        add.id = 'np-go-new';
        add.append( icon( 'plus', 18 ), el( 'span', null, t( 'np_new' ) ) );
        add.addEventListener( 'click', () => pg.newPage() );
        end.append( add );
      }
      band.append( end );
    }
    // a band reached with the Tab key: the sheet moves to show it (the area itself never scrolls)
    band.addEventListener( 'focusin', () => { const v = pg.ink.getView(); pg.ink.setView( { scale: v.scale, ox: v.ox, oy: dir === 'next' ? - 1e6 : 1e6 } ); } );
    pg.area.append( band );
    return band;
  }
  // the room of the head between two pages, and of the one over the very first page: on a narrow
  // screen a long name takes four lines, more than the usual height
  fitHead( dir ) {
    const L = this.leaf[ dir ], b = this.band[ dir ];
    const need = ( box, sel ) => { box.hidden = false; const h = box.querySelector( sel ); return h ? h.offsetHeight + 8 : 0; };
    if ( L && L.ready ) { L.join = Math.max( JOIN[ L.tg.kind ], need( L.el, '.nb-join-head' ) ); L.joinEl.style.height = L.join + 'px'; }
    const first = b && b.querySelector( '.np-go-first' );
    if ( first ) {
      // (over the very first page only GO_ROOM shows at the start: a head that needs more goes without its region,
      // then without the line under it, which "Page 1" says as well)
      first.classList.remove( 'short', 'alone' );
      for ( const less of [ 'short', 'alone' ] ) if ( need( b, '.np-go-first' ) > GO_ROOM ) first.classList.add( less );
      b.style.height = Math.max( GO_ROOM, need( b, '.np-go-first' ) ) + 'px';
    }
  }
  sizeOf( dir ) {
    const L = this.leaf[ dir ];
    if ( L ) return L.ready ? L.join + L.h : L.join;
    const b = this.band[ dir ];
    return b ? parseFloat( b.style.height ) || GO_ROOM : 0;
  }
  // the room over and under the sheet: the next page and its join; none while zoomed in
  syncRoom( force, pv ) {
    const pg = this.pg;
    if ( ! pg.ink || pg.closed ) return;
    if ( ! this.go && this.roomKey === 'carry' ) return; // the order is still being read
    const v = pg.ink.getView(), on = !! this.go && Math.abs( v.scale / this.scale0( pv ) - 1 ) < 0.03;
    const room = on ? { top: this.sizeOf( 'prev' ), bottom: this.sizeOf( 'next' ) } : null;
    const key = room ? room.top + '|' + room.bottom : '';
    if ( on === this.on && key === this.roomKey && ! force ) return;
    this.on = on; this.roomKey = key;
    pg.ink.setRoom( room );
  }
  // every view of the sheet: the pages and bands follow it; the head names the page mostly in view
  place( v ) {
    const pg = this.pg;
    if ( this.on && v.aw !== this.headW ) { this.headW = v.aw; this.fitHead( 'prev' ); this.fitHead( 'next' ); } // (turned, or a 3D picture beside the page)
    this.syncRoom( false, v );
    const on = this.on;
    const vis = ( dir ) => ( this.band[ dir ] && on ? Math.max( 0, Math.min( this.sizeOf( dir ), dir === 'next' ? v.ah - ( v.oy + v.h ) : v.oy ) ) : 0 );
    for ( const dir of [ 'prev', 'next' ] ) {
      const L = this.leaf[ dir ], b = this.band[ dir ], size = this.sizeOf( dir );
      const y = dir === 'next' ? v.oy + v.h : v.oy - size;
      if ( L ) {
        L.el.hidden = ! on;
        L.el.style.transform = 'translateY(' + Math.round( y ) + 'px)';
        L.el.style.height = size + 'px';
        if ( L.canvas ) L.canvas.style.marginLeft = Math.round( ( v.aw - L.w ) / 2 ) + 'px';
      }
      if ( b ) {
        b.hidden = ! on; b.style.transform = 'translateY(' + Math.round( y ) + 'px)';
        b.classList.toggle( 'peek', vis( dir ) < BAND_WORDS );
      }
    }
    // the pill and the quiet lines step out of a band that shows
    pg.wrap?.style.setProperty( '--np-go-t', Math.round( vis( 'prev' ) ) + 'px' );
    pg.wrap?.style.setProperty( '--np-go-b', Math.round( vis( 'next' ) ) + 'px' );
    // the page mostly in view
    const over = ( a, b ) => Math.max( 0, Math.min( b, v.ah ) - Math.max( a, 0 ) );
    let best = null, most = over( v.oy, v.oy + v.h );
    for ( const dir of [ 'prev', 'next' ] ) {
      const L = this.leaf[ dir ];
      if ( ! L || ! L.ready || ! on ) continue;
      const top = dir === 'next' ? v.oy + v.h + L.join : v.oy - L.join - L.h;
      const seen = over( top, top + L.h );
      if ( seen > most ) { most = seen; best = dir; }
    }
    if ( best !== this.inView ) {
      this.inView = best;
      const L = best && this.leaf[ best ];
      if ( L ) pg.showHead?.( nameOf( L.tg.name ), fill( t( 'np_place' ), { i: L.tg.i, n: L.tg.n } ) );
      else pg.showHead?.( null );
    }
  }
  // she let go: a page mostly in view becomes the open page
  // gliding (2026-12-17, his ask): the page under her flick becomes the open one as it goes by, and the
  // glide carries on on it, so a fast flick runs through several pages; at rest the same rule settles
  settle( gliding = false ) {
    const pg = this.pg;
    if ( ! this.on || ! pg.canPull() || pg.going ) return;
    const v = pg.ink.getView(), ah = pg.area.clientHeight, H = pg.page.sheet.h * v.scale;
    const n = this.leaf.next, p = this.leaf.prev;
    // (also: the page that shows most, so the page she sees at rest is the open one she can write on)
    if ( n && n.ready && ( v.oy + H + n.join < ah / 2 || ( ! gliding && this.inView === 'next' ) ) ) this.turn( 'next', gliding );
    else if ( p && p.ready && ( v.oy - p.join > ah / 2 || ( ! gliding && this.inView === 'prev' ) ) ) this.turn( 'prev', gliding );
  }
  // This page as a picture, and its thumbnail, made while it rests (the ink's onQuiet), a few milliseconds a
  // frame: a turn to the page beside it, and closing it, then draw nothing. Changed since: made again
  // at the next rest, or on the spot.
  ownSize( s ) {
    const { w, h } = this.pg.page.sheet, cw = w * s, ch = h * s;
    let ratio = Math.min( window.devicePixelRatio || 1, 2 );
    if ( cw * ch * ratio * ratio > MAX_PIX ) ratio = Math.sqrt( MAX_PIX / ( cw * ch ) );
    return { cw, ch, k: s * ratio, w: Math.max( 1, Math.round( cw * ratio ) ), h: Math.max( 1, Math.round( ch * ratio ) ) };
  }
  async makeOwn() {
    const pg = this.pg, ink = pg.ink;
    if ( pg.closed || pg.edit || this.making ) return;
    this.making = true;
    try {
      const v = ink.getView(), z = this.ownSize( v.scale ), ver = ink.ver;
      if ( this.on && ( this.leaf.prev || this.leaf.next ) && ! ( this.own && this.own.ver === ver && this.own.k === z.k ) ) {
        const canvas = this.own ? this.own.canvas : document.createElement( 'canvas' );
        this.own = null;
        if ( canvas.width !== z.w || canvas.height !== z.h ) { canvas.width = z.w; canvas.height = z.h; }
        const job = ink.painting( canvas.getContext( '2d' ), z.k );
        if ( await ink.aside( job ) && job.ok && ! pg.closed ) this.own = { canvas, ver, k: z.k };
        else { free( canvas ); return; }
      }
      // (a label page's answers never show on its thumbnail: with them shown it is made at the close)
      if ( pg.stored && ( pg.changed || pg.o.needThumb ) && ! pg.answers && ! ( this.thumb && this.thumb.ver === ver ) ) {
        const { w, h } = pg.page.sheet, k = Math.min( 1, THUMB_LONG / Math.max( w, h ) ), c = document.createElement( 'canvas' );
        c.width = Math.max( 1, Math.round( w * k ) ); c.height = Math.max( 1, Math.round( h * k ) );
        const job = ink.painting( c.getContext( '2d' ), k, true );
        if ( await ink.aside( job ) && job.ok && ! pg.closed ) {
          const blob = await new Promise( ( r ) => c.toBlob( r, 'image/jpeg', 0.8 ) );
          if ( blob && blob.type === 'image/jpeg' ) this.thumb = { ver, jpeg: new Uint8Array( await blob.arrayBuffer() ) };
        }
        free( c );
      }
    } catch ( e ) { /* made on the spot when they are needed */ } finally { this.making = false; }
  }
  // the picture the page was seen as beside the last one is not needed any more (the ink's onUncover)
  letGo( pic ) { free( pic ); }
  thumbNow() { return this.thumb && this.thumb.ver === this.pg.ink.ver ? this.thumb.jpeg : null; }
  // the page drawn next to the open one becomes the open one, at the same place on the screen; the
  // page she leaves stays where it is, as a picture (it is the page next to the new one)
  async turn( dir, gliding = false ) {
    const pg = this.pg, L = this.leaf[ dir ], tg = this.go && this.go[ dir ];
    if ( ! L || ! L.ready || ! tg || pg.going || pg.closed || ! pg.canPull() ) return false;
    pg.going = true;
    const v = pg.ink.getView(), sheet = pg.page.sheet, H = sheet.h * v.scale, aw = pg.area.clientWidth;
    const top = dir === 'next' ? v.oy + H + L.join : v.oy - L.join - L.h;
    const startView = { scale: L.s, ox: ( aw - L.w ) / 2, oy: top, glide: gliding ? pg.ink.holdGlide() : null, seen: { el: L.canvas, w: L.w } };
    // the page she leaves, drawn as it is now, at its place (it shows while the next one opens)
    let canvas = null;
    try {
      const z = this.ownSize( v.scale );
      pg.ink.flush();
      if ( this.own && this.own.ver === pg.ink.ver && this.own.k === z.k ) canvas = this.own.canvas;
      else {
        canvas = this.own ? this.own.canvas : document.createElement( 'canvas' );
        canvas.width = z.w; canvas.height = z.h;
        pg.ink.paintInto( canvas.getContext( '2d' ), z.k );
      }
      this.own = null;
      canvas.className = 'nb-sheet nb-freeze';
      canvas.style.width = z.cw + 'px'; canvas.style.height = z.ch + 'px';
      canvas.style.transform = 'translate(' + Math.round( v.ox ) + 'px,' + Math.round( v.oy ) + 'px)';
      pg.area.append( canvas );
    } catch ( e ) { canvas = null; }
    const carry = canvas ? { dir: dir === 'next' ? 'prev' : 'next', page: pg.page.id, canvas, sheet: { w: sheet.w, h: sheet.h }, s: v.scale, join: L.join, label: !! pg.label } : null;
    const old = pg.root, o = pg.o;
    pg.handoff = true;
    let opened = null;
    try {
      await pg.close();
      opened = await o.goTo?.( tg, dir, { book: true, startView, carry } );
    } finally {
      old.remove();
      if ( ! openPage() ) pg.endHandoff?.();
      // the pictures left behind are let go at once (the old iPad's memory)
      for ( const X of [ canvas, this.leaf.prev && this.leaf.prev.canvas, this.leaf.next && this.leaf.next.canvas ] ) {
        if ( X && ! X.isConnected ) free( X );
      }
    }
    return !! opened;
  }
  // a stop of another region (or the end): a pull past it switches (as a tap does)
  pull( p, end, cancel ) {
    const dir = p < 0 ? 'next' : 'prev';
    const look = ( d, f ) => {
      const band = this.band[ d ];
      this.pullF[ d ] = f;
      if ( ! band ) return;
      band.style.setProperty( '--p', String( Math.min( 1, f ) ) );
      band.style.setProperty( '--lean', ( Math.min( 1.3, f ) * 14 * ( d === 'next' ? - 1 : 1 ) ).toFixed( 1 ) + 'px' );
      band.classList.toggle( 'pulling', f > 0 );
      band.classList.toggle( 'ready', f >= 1 );
      const sub = band.querySelector( '.np-go-sub' );
      if ( sub ) sub.textContent = t( f >= 1 ? 'np_go_release' : 'np_go_hint' );
    };
    const stop = this.go && this.go[ dir ] && this.band[ dir ] ? this.go[ dir ] : null;
    look( dir === 'next' ? 'prev' : 'next', 0 );
    if ( ! end ) { look( dir, stop && p ? Math.abs( p ) / GO_PULL : 0 ); return; }
    if ( ! cancel && stop && Math.abs( p ) >= GO_PULL && this.pg.canPull() ) { look( dir, 1 ); this.jump( dir ); return; }
    look( 'prev', 0 ); look( 'next', 0 );
  }
  // to another region: a quick slide, the page closes (a cover keeps the 3D view out of sight) and
  // the region opens the usual way, with this page named in the address
  async jump( dir ) {
    const pg = this.pg, tg = this.go && this.go[ dir ];
    if ( ! tg || pg.going || pg.closed ) return;
    if ( this.leaf[ dir ] ) { this.turn( dir ); return; }
    pg.going = true;
    pg.closePopup?.();
    if ( ! reduceMotion() ) {
      pg.root.classList.add( 'np-leave-' + dir );
      await new Promise( ( r ) => setTimeout( r, 170 ) );
    }
    const cover = el( 'div' );
    cover.id = 'np-cover';
    $( 'app' ).append( cover );
    const drop = () => cover.remove();
    setTimeout( drop, 4000 );
    const o = pg.o;
    try {
      await pg.close();
      await o.goTo?.( tg, dir );
    } finally {
      if ( tg.kind === 'region' ) setTimeout( drop, 500 ); else drop();
    }
  }
  release() {
    this.ask ++;
    if ( this.own ) { free( this.own.canvas ); this.own = null; }
    for ( const dir of [ 'prev', 'next' ] ) { if ( ! this.pg.handoff ) this.dropLeaf( dir ); }
    if ( this.carry ) { this.carry.canvas.remove(); free( this.carry.canvas ); this.carry = null; }
  }
}
