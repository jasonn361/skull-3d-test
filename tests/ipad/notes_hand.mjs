// Writing and pictures on a note page, made and changed by real touches, as a person does it: shared by the iPad
// checks (checks.mjs "picroom") and the notes gate (notes_gate.mjs).
import * as L from './lib.mjs';

const J = JSON.stringify;
export const over = ( a, b, m = 0 ) => a[ 0 ] < b[ 2 ] + m && a[ 2 ] > b[ 0 ] - m && a[ 1 ] < b[ 3 ] + m && a[ 3 ] > b[ 1 ] - m;

export function noteHand( p ) {
  const wait = ( ms ) => p.waitForTimeout( ms );
  // the open note page as the app holds it: the strokes and boxes that show, by their stamp (sheet units), and its 3D
  const read = () => p.evaluate( async () => {
    const g = ( await import( './js/note_page.js' ) ).openPage(), n = document.getElementById( 'notice' ), c = document.querySelector( '#np-full .np-full-ink' );
    if ( ! g ) return null;
    const q = ( v ) => Math.round( v * 4 ) / 4, s = g.full ? g.full.session : g.mini ? g.mini.session : null;
    let paint = 0;
    if ( c && c.width ) { const d = c.getContext( '2d' ).getImageData( 0, 0, c.width, c.height ).data; for ( let i = 3; i < d.length; i += 4 ) if ( d[ i ] > 40 ) paint ++; }
    return { id: g.page.id, sheet: [ g.page.sheet.w, g.page.sheet.h ], view: g.ink.getView(), tool: g.ink.tool, finger: !! g.ink.finger, chosen: g.picSel ? g.picSel.box.hlc : null,
      strokes: Object.fromEntries( g.ink.recs.filter( ( r ) => ! r.erased ).map( ( r ) => [ r.hlc, [ r.x0, r.y0, r.x1, r.y1 ].map( q ) ] ) ),
      boxes: Object.fromEntries( [ ...g.boxes.values() ].map( ( b ) => [ b.hlc, { pic: b.pic ? b.pic.id : null, rect: g.boxRect( b ).map( q ) } ] ) ),
      shown: g.full ? g.full.kind : g.mini ? 'mini' : 'off', drawn: !! s && s.frames > 0, paint, notice: n && ! n.hidden ? n.innerText.replace( /\s+/g, ' ' ).trim() : '' };
  } );
  const until = async ( fn, ms = 15000 ) => { const end = Date.now() + ms; let s = await read(); while ( ! ( s && fn( s ) ) && Date.now() < end ) { await wait( 250 ); s = await read(); } return s; };
  const pics = ( s ) => Object.entries( s.boxes ).filter( ( [ , b ] ) => b.pic ).map( ( [ id, b ] ) => ( { id, ...b } ) );
  const tap = async ( sel, ms = 450 ) => { await p.locator( sel ).first().tap( { timeout: 5000 } ); await wait( ms ); };
  // a point of the sheet on the screen; the page is slid first so that the box (sheet units) shows
  const show = ( box ) => p.evaluate( async ( box ) => {
    const g = ( await import( './js/note_page.js' ) ).openPage(), v = g.ink.getView(), h = g.area.clientHeight, y0 = v.oy + box[ 1 ] * v.scale, y1 = v.oy + box[ 3 ] * v.scale;
    if ( y0 < 70 || y1 > h - 90 ) { g.ink.setView( { scale: v.scale, ox: v.ox, oy: Math.max( 70 - box[ 1 ] * v.scale, h / 2 - ( box[ 1 ] + box[ 3 ] ) / 2 * v.scale ) } ); g.ink.settleView(); }
  }, box ).then( () => wait( 250 ) );
  const spot = async ( x, y ) => { const v = ( await read() ).view, a = await p.locator( '#np-area' ).boundingBox(); return [ a.x + v.ox + x * v.scale, a.y + v.oy + y * v.scale ]; };
  const slide = async ( a, b, n = 14, hold = 120 ) => { await L.fingerPath( p, L.line( ...a, ...b, n ), 24, hold ); await wait( 700 ); };
  const h = {
    read, until, pics, tap, show, spot, wait,
    async pen() {
      if ( ! ( await read() ).finger ) await tap( '#np-finger' );
      const s = await read();
      if ( s.tool !== 'pen' || s.chosen ) await tap( '.np-tool[data-tool="pen"]' );
    },
    // wavy finger strokes, each across [ x, y, width ]; answers their stamps
    async write( list ) {
      await h.pen();
      await show( [ Math.min( ...list.map( ( q ) => q[ 0 ] ) ), Math.min( ...list.map( ( q ) => q[ 1 ] ) ) - 20, 0, Math.max( ...list.map( ( q ) => q[ 1 ] ) ) + 20 ] );
      const had = await read(), a = await p.locator( '#np-area' ).boundingBox(), v = had.view;
      for ( const [ x, y, w ] of list ) {
        const pts = [];
        for ( let k = 0; k <= 12; k ++ ) pts.push( [ a.x + v.ox + ( x + w * k / 12 ) * v.scale, a.y + v.oy + ( y + 7 * Math.sin( k * 1.7 ) ) * v.scale ] );
        await L.fingerPath( p, pts );
        await wait( 120 );
      }
      await wait( 350 ); // (the test browser gives no click to a tap that comes within 0.3 s of a stroke's end)
      const s = await until( ( x ) => Object.keys( x.strokes ).length >= Object.keys( had.strokes ).length + list.length, 4000 );
      return Object.keys( s.strokes ).filter( ( id ) => ! had.strokes[ id ] );
    },
    // a finger stroke on the split or full screen 3D (parts of its width and height)
    async on3d( u0, v0, u1, v1, ms = 1500 ) {
      await h.pen();
      const b = await p.locator( '#np-full .np-full-canvas' ).boundingBox();
      await L.fingerPath( p, L.line( b.x + b.width * u0, b.y + b.height * v0, b.x + b.width * u1, b.y + b.height * v1 ), 24, 80 );
      await wait( ms );
    },
    async mode( m ) {
      const b = await p.locator( '#np-3d' ).boundingBox();
      await L.fingerPath( p, [ [ b.x + b.width / 2, b.y + b.height / 2 ] ], 16, 750 );
      await wait( 400 );
      await tap( '#np-view-menu [data-mode="' + m + '"]' );
      const s = await until( ( x ) => x.shown === m && ( m === 'off' || x.drawn ), 40000 );
      await wait( 700 );
      return s.shown === m;
    },
    async off() { if ( ( await read() ).shown !== 'off' ) await tap( '#np-3d', 700 ); return ( await until( ( x ) => x.shown === 'off', 8000 ) ).shown === 'off'; },
    undo: () => tap( '.np-tool[data-tool="undo"]' ),
    redo: () => tap( '.np-tool[data-tool="redo"]' ),
    // the picture chosen by a tap with the text tool (its frame, handle and buttons show)
    async choose( id ) {
      if ( ( await read() ).tool !== 'text' ) await tap( '.np-tool[data-tool="text"]' );
      let s = await read();
      if ( s.chosen === id ) return true;
      const r = s.boxes[ id ].rect;
      await show( [ r[ 0 ], r[ 1 ], r[ 2 ], r[ 3 ] + 60 ] );
      await p.touchscreen.tap( ...await spot( r[ 0 ] + 24, ( r[ 1 ] + r[ 3 ] ) / 2 ) );
      s = await until( ( x ) => x.chosen === id, 3000 );
      return s.chosen === id;
    },
    async move( id, dx, dy ) { const r = ( await read() ).boxes[ id ].rect, x = r[ 0 ] + 24, y = ( r[ 1 ] + r[ 3 ] ) / 2; await slide( await spot( x, y ), await spot( x + dx, y + dy ) ); },
    async size( id, dw ) { const r = ( await read() ).boxes[ id ].rect; await slide( await spot( r[ 2 ], r[ 3 ] ), await spot( r[ 2 ] + dw, r[ 3 ] + dw ) ); },
    async turn() {
      await tap( '.np-pic-view' );
      await p.waitForFunction( async () => { const g = ( await import( './js/note_page.js' ) ).openPage(); return g.viewEdit && g.viewEdit.session && g.viewEdit.session.frames > 0; }, null, { timeout: 30000 } );
      await wait( 500 );
      const b = await p.locator( '.np-view-canvas' ).boundingBox();
      await slide( [ b.x + b.width * 0.3, b.y + b.height * 0.5 ], [ b.x + b.width * 0.5, b.y + b.height * 0.5 ], 10, 200 );
      await tap( '#np-view-done' );
      await p.waitForFunction( async () => ! ( await import( './js/note_page.js' ) ).openPage().viewEdit, null, { timeout: 30000 } );
      await wait( 500 );
    },
    remove: () => tap( '.np-pic-del:not(.np-box-del)' ),
  };

  // A picture lies on the page with writing that was there before it (older) and strokes drawn on it (own). It is
  // moved, sized, turned and deleted by hand, each time undone: the older writing stays exactly as it was, its own
  // strokes go with it, no stroke is lost or doubled, and Undo puts everything back. Answers false when it could not run.
  h.changePicture = async ( ok, where, older, own, ops = [ 'moved', 'made smaller', 'turned', 'deleted' ] ) => {
    const plain = ( s ) => J( [ s.strokes, Object.values( s.boxes ).map( ( b ) => [ b.pic, b.rect ] ).sort() ] );
    for ( const op of ops ) {
      const a = await read(), pic = pics( a ).pop();
      if ( ! pic || ! await h.choose( pic.id ) ) { ok( false, where + ': the picture is chosen by a tap to be ' + op, J( a ) ); return false; }
      const up = pic.rect[ 1 ] > a.sheet[ 1 ] / 2 ? - 1 : 1;
      if ( op === 'moved' ) await h.move( pic.id, 0, 90 * up ); else if ( op === 'made smaller' ) await h.size( pic.id, - 50 ); else if ( op === 'turned' ) await h.turn(); else await h.remove();
      const b = await read(), left = pics( b ), did = op === 'deleted' ? left.length === pics( a ).length - 1 : ! b.boxes[ pic.id ];
      const lost = older.filter( ( id ) => ! b.strokes[ id ] ), shifted = older.filter( ( id ) => b.strokes[ id ] && J( b.strokes[ id ] ) !== J( a.strokes[ id ] ) );
      const want = Object.keys( a.strokes ).length - ( op === 'deleted' ? own.length : 0 ), n = Object.keys( b.strokes ).length;
      ok( did, where + ', picture ' + op + ': it is' );
      ok( ! lost.length && ! shifted.length, where + ', picture ' + op + ': the writing that was there before it stays exactly as it was (' + older.length + ' strokes)', lost.length + ' gone, ' + shifted.length + ' moved' );
      ok( own.every( ( id ) => ! b.strokes[ id ] ) && n === want, where + ', picture ' + op + ': what was drawn on it goes with it, every stroke is accounted for (' + want + ')', n + ' strokes, ' + own.filter( ( id ) => b.strokes[ id ] ).length + ' of its own left behind' );
      await h.undo();
      const c = await read();
      ok( plain( c ) === plain( a ), where + ', picture ' + op + ': Undo puts everything back as it was', J( { strokes: [ Object.keys( a.strokes ).length, Object.keys( c.strokes ).length ], boxes: [ a.boxes, c.boxes ] } ) );
    }
    return true;
  };
  return h;
}
