// The arrows of "Spread apart": while the parts are spread and at rest, the selected part can
// slide along its rails (viewer.rails). One round arrow per rail, drawn over the model at the
// part's far side along the rail and turned the way the rail runs on screen; drag it (finger,
// pencil or mouse) to slide the part, tap it to go one step further; at the end of the rail a tap
// sends the part home. With two rails a drag moves the part in the plane of both (the finger's
// way is taken apart into the two rails' ways on screen; viewer.railMove clamps each share to its
// own rail and keeps the part out of the other parts). A part that stands off its home has a
// rail straight back to it (rail.home). While the part is out, the arrows of its other rails are put away and a
// small round "back in place" button (a return arrow, the same size and look as the arrow, named
// for screen readers and in its tooltip) stands right beside the arrow, on the side of it
// across the rail. The buttons follow the camera (they are placed after every drawn frame, and again
// through layout() when the panels change without one), stay inside the free area of the view,
// keep clear of the boxes given in `avoid` (the card, the parts tab, the drawer) and of each
// other, and (brief 58) never sit on the selected part itself: not on its box on screen (its
// drawn landmark regions lie inside it) nor on the landmark names shown (viewer.labelBoxes,
// js/regions.js). The arrow goes out along the part's move line to just past that box; when no
// such place is free (the part fills the view) it keeps clear of the names and panels at least.
// The part's box costs eight projected corners a frame; the names' boxes are numbers regions.js
// keeps (no page reads); when the view comes to rest the buttons are placed once more after the
// names (they are placed again then). While no button is shown a drawn frame costs nothing here, and a button is written to
// only when its place, turn or state changed.
import { t } from './i18n.js';

const SIZE = 48; // px, the arrow's box (the tap target)
const EDGE = 6; // px kept between a button and the edge of the free area or a box to keep clear of
const SLOP = 6; // px a press may wander and still be a tap
const LATER_MS = 300; // the panels' own movement (the card's rise, the sheet settling) has ended
const BESIDE = SIZE + EDGE + 2; // px from the arrow's middle to the middle of "back in place"
const PLANE = 0.35; // two rails are dragged together when the sine of their angle on screen is at least this
const NEAR = 0.0025; // m
const SWAP = 12; // px the other side of the arrow must be better by before "back in place" changes sides
const ARROW = '<svg viewBox="0 0 24 24" width="24" height="24" aria-hidden="true"><path d="M4 12h14M12.5 6l6 6-6 6" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></svg>';

// the arrow's other faces: back along the rail (at its end), and both ways (in between)
const ARROW_BACK = '<svg viewBox="0 0 24 24" width="24" height="24" aria-hidden="true"><path d="M20 12H6M11.5 6l-6 6 6 6" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></svg>';
const ARROW_BOTH = '<svg viewBox="0 0 24 24" width="24" height="24" aria-hidden="true"><path d="M4.5 12h15M8.5 7.5 4 12l4.5 4.5M15.5 7.5 20 12l-4.5 4.5" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></svg>';
const FACE = { out: ARROW, back: ARROW_BACK, both: ARROW_BOTH };

const RETURN = '<svg viewBox="0 0 24 24" width="24" height="24" aria-hidden="true"><path d="M9 14.5 4.5 10 9 5.5M4.5 10h9.25a5 5 0 0 1 0 10H11" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></svg>';

export class RailArrows {
  // layer: an element that covers the view (its children are placed in it); viewer; avoid: () =>
  // elements whose boxes the buttons keep clear of; focusOut: () => the element that takes the
  // keyboard focus when the buttons go away with it; homed: (box) => called when a pointer's
  // tap on "back in place", or on the arrow at the end of its rail, has sent the part home (box:
  // where the button was; a second tap of a double tap there must pick nothing)
  constructor( { layer, viewer, avoid, focusOut, homed } ) {
    this.layer = layer;
    this.viewer = viewer;
    this.avoid = avoid || ( () => [] );
    this.focusOut = focusOut || ( () => null );
    this.homed = homed || ( () => {} );
    this.arrows = [];
    this.drag = null;
    this.geo = [];
    this._on = false; // a button is shown
    this._last = - 1; // the rail the part was out on last
    this._side = 0; // the side of the arrow "back in place" stands on (1, -1; 0: not shown)
    this.home = document.createElement( 'button' );
    this.home.type = 'button';
    this.home.className = 'rail-home';
    this.home.dataset.tAria = 'rail_home';
    this.home.setAttribute( 'aria-label', t( 'rail_home' ) );
    this.home.title = t( 'rail_home' );
    this.home.innerHTML = RETURN;
    this.home.hidden = true;
    this.home.addEventListener( 'contextmenu', ( e ) => e.preventDefault() );
    this.home.addEventListener( 'click', ( e ) => {
      if ( this.viewer.railState.i < 0 ) return;
      if ( e.detail > 0 ) this.homed( this.home.getBoundingClientRect() );
      this.viewer.railHome();
    } );
    layer.appendChild( this.home );
    viewer.on( 'rails', () => this.place() );
    viewer.on( 'frame', () => this.place() );
    // at rest the names are placed once more (regions.js): the buttons after them
    viewer.on( 'rest', () => queueMicrotask( () => this.place() ) );
    // a mouse released where the page does not hear it (another window took the focus)
    window.addEventListener( 'blur', () => this._drop() );
  }

  _arrow( i ) {
    while ( this.arrows.length <= i ) {
      const n = this.arrows.length;
      const b = document.createElement( 'button' );
      b.type = 'button';
      b.className = 'rail-arrow';
      b.dataset.tAria = 'rail_out';
      b.setAttribute( 'aria-label', t( 'rail_out' ) );
      b.title = t( 'rail_out' );
      b.innerHTML = ARROW;
      b.dataset.way = 'out';
      b.hidden = true;
      b.addEventListener( 'pointerdown', ( e ) => this._down( n, e ) );
      b.addEventListener( 'pointermove', ( e ) => this._move( e ) );
      b.addEventListener( 'pointerup', ( e ) => this._up( e, true ) );
      b.addEventListener( 'pointercancel', ( e ) => this._up( e, false ) );
      b.addEventListener( 'lostpointercapture', ( e ) => this._up( e, false ) );
      b.addEventListener( 'keydown', ( e ) => {
        if ( e.key !== 'Enter' && e.key !== ' ' ) return;
        e.preventDefault();
        this._tap( n, null );
      } );
      b.addEventListener( 'contextmenu', ( e ) => e.preventDefault() );
      this.layer.insertBefore( b, this.home );
      this.arrows.push( b );
    }
    return this.arrows[ i ];
  }

  _down( i, e ) {
    if ( e.button > 0 || this.drag ) return;
    const g = this.geo && this.geo[ i ], st = this.viewer.railState;
    if ( ! g ) return;
    e.preventDefault();
    try { e.currentTarget.setPointerCapture( e.pointerId ); } catch ( err ) { /* an old browser: the drag still works over the button */ }
    this.drag = { i, id: e.pointerId, x: e.clientX, y: e.clientY, t0: st.s[ i ] || 0, ex: g.ex, ey: g.ey, pxPerM: g.pxPerM, moved: false, k: - 1 };
    // two rails that run clearly apart on screen: the drag moves the part in their plane
    const k = this.viewer.rails.length === 2 ? 1 - i : - 1, o = k >= 0 && this.geo[ k ];
    if ( o && Math.abs( g.ex * o.ey - g.ey * o.ex ) >= PLANE ) Object.assign( this.drag, { k, s0: st.s[ k ] || 0, ox: o.ex, oy: o.ey, oPx: o.pxPerM } );
    e.currentTarget.classList.add( 'held' );
  }

  _move( e ) {
    const d = this.drag;
    if ( ! d || e.pointerId !== d.id ) return;
    // a mouse moving with no button held: its release was lost; the drag ends here
    if ( e.pointerType === 'mouse' && e.buttons === 0 ) { this._up( e, false ); return; }
    const dx = e.clientX - d.x, dy = e.clientY - d.y;
    if ( ! d.moved && Math.hypot( dx, dy ) <= SLOP ) return;
    d.moved = true;
    // along the rail as it ran on screen when the press began; with two rails: the finger's
    // way taken apart into the two rails' ways on screen, each share along its own rail
    if ( d.k < 0 ) { this.viewer.railTo( d.i, d.t0 + ( dx * d.ex + dy * d.ey ) / d.pxPerM, 0 ); return; }
    const det = d.ex * d.oy - d.ey * d.ox, s = [];
    s[ d.i ] = d.t0 + ( dx * d.oy - dy * d.ox ) / det / d.pxPerM;
    // (from the rail itself the other rail's share begins after NEAR: a finger that wanders a little keeps to the rail)
    const b = ( d.ex * dy - d.ey * dx ) / det / d.oPx;
    s[ d.k ] = d.s0 > 0 ? d.s0 + b : Math.max( 0, b - NEAR );
    this.viewer.railMove( s, d.i, 0 );
  }

  _up( e, tap ) {
    const d = this.drag;
    if ( ! d || e.pointerId !== d.id ) return;
    this._drop();
    if ( tap && ! d.moved ) this._tap( d.i, e.currentTarget );
  }

  // a tap (or Enter, Space) on the arrow of rail i: one step further out; at the end of the rail,
  // home. b: the button a pointer tapped, if one did.
  _tap( i, b ) {
    const v = this.viewer, st = v.railState, r = v.rails[ i ];
    if ( r && st.i === i && st.t >= r.len - 1e-6 ) {
      if ( b ) this.homed( b.getBoundingClientRect() );
      v.railHome();
    } else v.railStep( i );
  }

  // the drag ends where it is (no tap)
  _drop() {
    this.drag = null;
    for ( const b of this.arrows ) if ( b.classList.contains( 'held' ) ) b.classList.remove( 'held' );
  }

  // the panels changed without a drawn frame (the drawer, the sheet's height, a folded card, the
  // language): placed again now, and once more when their own movement has ended
  layout() {
    if ( ! this._on && ! this.viewer.rails.length ) return;
    this.place();
    clearTimeout( this._later );
    this._later = setTimeout( () => this.place(), LATER_MS );
  }

  // written only when it changed
  _show( b, on ) { if ( b.hidden === on ) b.hidden = ! on; }
  _style( el, v ) { if ( el._tf !== v ) { el._tf = v; el.style.transform = v; } }

  // the focus was on a button that has gone: the arrow of the rail the part was on, another
  // arrow, "back in place", else outside (the card's spread button or the model)
  _refocus() {
    const seen = ( b ) => b && ! b.hidden;
    const b = [ this.arrows[ this._last ], ...this.arrows, this.home ].find( seen ) || this.focusOut();
    if ( b ) b.focus( { preventScroll: true } );
  }

  // Put every button where it belongs now (after a drawn frame, or when the rails changed).
  place() {
    const v = this.viewer, rails = v.rails, st = v.railState, id = v.selected, P = id && v.parts.get( id );
    const focused = document.activeElement, had = focused && focused !== this.layer && this.layer.contains( focused );
    if ( ! rails.length || ! P || ! P.mesh ) {
      this.geo = [];
      this.boxes = [];
      if ( this.drag ) this._drop();
      if ( ! this._on ) return; // nothing shown: nothing to do
      this._on = false;
      for ( const b of this.arrows ) this._show( b, false );
      this._show( this.home, false );
      if ( had ) { const b = this.focusOut(); if ( b ) b.focus( { preventScroll: true } ); }
      return;
    }
    // every read first (the boxes, the button's size), then the writes
    const L = this.layer.getBoundingClientRect(), C = v.canvas.getBoundingClientRect(), ins = v.insets;
    const free = { l: C.left + ins.left, r: C.right - ins.right, t: C.top + ins.top, b: C.bottom - ins.bottom };
    const keep = this.avoid().filter( ( el ) => el && ! el.hidden ).map( ( el ) => el.getBoundingClientRect() ).filter( ( r ) => r.width > 0 && r.height > 0 )
      .map( ( r ) => ( { left: r.left, right: r.right, top: r.top, bottom: r.bottom } ) );
    const out = st.i >= 0 && rails[ st.i ];
    const cam = v.camera;
    const toClient = ( p ) => { const q = p.clone().project( cam ); return { x: C.left + ( q.x + 1 ) / 2 * C.width, y: C.top + ( 1 - q.y ) / 2 * C.height }; };
    const box = P.def.bbox, half = [ 0, 1, 2 ].map( ( k ) => 0.5 * ( box.max[ k ] - box.min[ k ] ) );
    const here = v.partCenter( id ); // where the part is going (its slide included)
    const p0 = toClient( here );
    // px per metre at a point, across the view
    const across = cam.matrixWorld.elements.slice( 0, 3 ), ac = here.clone().set( across[ 0 ], across[ 1 ], across[ 2 ] ).multiplyScalar( 0.02 );
    const pxPer = ( at, pc ) => { const ps = toClient( at.clone().add( ac ) ); return Math.max( 1, Math.hypot( ps.x - pc.x, ps.y - pc.y ) / 0.02 ); };
    // the selected part's box on screen (its eight corners where it is going), and the names shown
    const pbox = { left: Infinity, right: - Infinity, top: Infinity, bottom: - Infinity };
    {
      const off = v._apOff ? v._apOff( id ) : null, c = here.clone();
      for ( let k = 0; k < 8; k ++ ) {
        c.set( k & 1 ? box.max[ 0 ] : box.min[ 0 ], k & 2 ? box.max[ 1 ] : box.min[ 1 ], k & 4 ? box.max[ 2 ] : box.min[ 2 ] );
        if ( off ) c.add( off );
        c.applyMatrix4( v.root.matrixWorld ).project( cam );
        if ( c.z > 1 ) { pbox.left = Infinity; break; } // a corner behind the eye: no box (zoomed into the part)
        const x = C.left + ( c.x + 1 ) / 2 * C.width, y = C.top + ( 1 - c.y ) / 2 * C.height;
        pbox.left = Math.min( pbox.left, x ); pbox.right = Math.max( pbox.right, x ); pbox.top = Math.min( pbox.top, y ); pbox.bottom = Math.max( pbox.bottom, y );
      }
    }
    const names = ( v.labelBoxes ? v.labelBoxes() : [] ).map( ( r ) => ( { left: C.left + r.l, right: C.left + r.r, top: C.top + r.t, bottom: C.top + r.b } ) );
    const soft = keep.concat( names ); // the panels and the names
    if ( pbox.left < Infinity ) keep.push( pbox );
    keep.push( ...names );
    this.partBox = pbox.left < Infinity ? pbox : null;
    const hits = ( x, y, w, h, r ) => ! ( x + w / 2 + EDGE <= r.left || x - w / 2 - EDGE >= r.right || y + h / 2 + EDGE <= r.top || y - h / 2 - EDGE >= r.bottom );
    const settle = ( x, y, w, h, list = keep ) => {
      // inside the free area, then out of every box to keep clear of: the nearest place clear of
      // all of them that is reached by stepping out of one box after another (three steps at most;
      // none: the first way out, as before)
      x = Math.min( Math.max( x, free.l + EDGE + w / 2 ), Math.max( free.l + EDGE + w / 2, free.r - EDGE - w / 2 ) );
      y = Math.min( Math.max( y, free.t + EDGE + h / 2 ), Math.max( free.t + EDGE + h / 2, free.b - EDGE - h / 2 ) );
      const clear = ( p ) => list.every( ( r ) => ! hits( p[ 0 ], p[ 1 ], w, h, r ) );
      if ( clear( [ x, y ] ) ) return [ x, y, true ];
      const inside = ( [ a, b ] ) => a - w / 2 >= C.left && a + w / 2 <= C.right && b - h / 2 >= C.top && b + h / 2 <= C.bottom;
      const far = ( p ) => Math.hypot( p[ 0 ] - x, p[ 1 ] - y );
      let front = [ [ x, y ] ], best = null, first = null;
      for ( let step = 0; step < 3 && front.length; step ++ ) {
        const next = [];
        for ( const [ px, py ] of front ) {
          for ( const r of list ) {
            if ( ! hits( px, py, w, h, r ) ) continue;
            for ( const p of [ [ r.left - EDGE - w / 2, py ], [ r.right + EDGE + w / 2, py ], [ px, r.top - EDGE - h / 2 ], [ px, r.bottom + EDGE + h / 2 ] ] ) if ( inside( p ) ) next.push( p );
          }
        }
        next.sort( ( a, b ) => far( a ) - far( b ) );
        if ( ! first && next.length ) first = next[ 0 ];
        for ( const p of next ) if ( clear( p ) && ( ! best || far( p ) < far( best ) ) ) { best = p; break; }
        front = next.slice( 0, 24 );
      }
      return best ? [ best[ 0 ], best[ 1 ], true ] : first || [ x, y ];
    };
    // clear of everything if it can be; else clear of the panels and the names (and of the other button)
    const spot = ( x, y, more ) => {
      const a = settle( x, y, SIZE, SIZE, more ? keep.concat( more ) : keep );
      if ( a[ 2 ] ) return a;
      const b = settle( x, y, SIZE, SIZE, more ? soft.concat( more ) : soft );
      return b[ 2 ] ? b : a;
    };
    const geo = [], writes = [], others = [];
    // the part's place before any slide (the rails start there)
    const origin = here.clone();
    st.s.forEach( ( x, k ) => { if ( x > 0 && rails[ k ] ) origin.addScaledVector( rails[ k ].dir.clone().transformDirection( v.root.matrixWorld ), - x ); } );
    for ( let i = 0; i < Math.max( rails.length, this.arrows.length ); i ++ ) {
      const r = rails[ i ], b = r ? this._arrow( i ) : this.arrows[ i ];
      if ( ! r ) { if ( b ) writes.push( () => this._show( b, false ) ); continue; }
      const dir = r.dir.clone().transformDirection( v.root.matrixWorld );
      const reach = Math.abs( r.dir.x ) * half[ 0 ] + Math.abs( r.dir.y ) * half[ 1 ] + Math.abs( r.dir.z ) * half[ 2 ];
      const pa = toClient( here.clone().addScaledVector( dir, reach + 0.006 ) );
      // the way the rail runs on screen, seen from the part's own place: the arrow does not turn
      // as the part slides
      const from = origin, pf = toClient( from ), pe = toClient( from.clone().addScaledVector( dir, 0.02 ) );
      let ex = pe.x - pf.x, ey = pe.y - pf.y;
      const run = Math.hypot( ex, ey ), scale = pxPer( from, pf );
      // a rail that runs towards the eye or away from it has hardly a direction on screen: it is
      // dragged downwards then, at a sensible pace
      if ( run < 0.25 * scale * 0.02 ) { ex = 0; ey = 1; } else { ex /= run; ey /= run; }
      const pxPerM = Math.max( run / 0.02, 0.35 * scale );
      // (the arrow of the other rail is put away while the part is out; its way on screen is kept for a drag in the plane)
      if ( st.i >= 0 && st.i !== i ) { writes.push( () => this._show( b, false ) ); geo[ i ] = { ex, ey, pxPerM, away: true }; continue; }
      // not on top of the part's middle: at least a button's width from it along the rail
      let x = pa.x, y = pa.y;
      if ( Math.hypot( x - p0.x, y - p0.y ) < SIZE ) { x = p0.x + ex * SIZE; y = p0.y + ey * SIZE; }
      // on the part's box: out along the move line (from the part's middle) to just past it
      if ( this.partBox && hits( x, y, SIZE, SIZE, pbox ) ) {
        const m = SIZE / 2 + EDGE + 1, kx = ex > 0 ? ( pbox.right + m - p0.x ) / ex : ex < 0 ? ( pbox.left - m - p0.x ) / ex : Infinity,
          ky = ey > 0 ? ( pbox.bottom + m - p0.y ) / ey : ey < 0 ? ( pbox.top - m - p0.y ) / ey : Infinity, k = Math.max( 0, Math.min( kx, ky ) );
        x = p0.x + ex * k; y = p0.y + ey * k;
      }
      [ x, y ] = spot( x, y, others );
      // the next button keeps clear of this one
      others.push( { left: x - SIZE / 2, right: x + SIZE / 2, top: y - SIZE / 2, bottom: y + SIZE / 2 } );
      const tf = `translate(${ ( x - L.left - SIZE / 2 ).toFixed( 1 ) }px, ${ ( y - L.top - SIZE / 2 ).toFixed( 1 ) }px)`;
      const rot = `rotate(${ ( Math.atan2( ey, ex ) * 180 / Math.PI ).toFixed( 1 ) }deg)`;
      // at the end of its rail the arrow is fainter, and named for what a tap does there
      const end = st.i === i && st.t >= r.len - 1e-6, name = end ? 'rail_home' : 'rail_out';
      // the ways the part can still go along this rail: out (it is at the rail's start), back
      // (at its end), or both (in between); the arrow shows them (data-way)
      const share = st.s[ i ] || 0, way = share <= 0 ? 'out' : share >= r.len - 1e-6 ? 'back' : 'both';
      writes.push( () => {
        this._show( b, true );
        if ( b.dataset.way !== way ) { b.dataset.way = way; b.innerHTML = FACE[ way ]; }
        this._style( b, tf );
        this._style( b.firstElementChild, rot );
        if ( b.classList.contains( 'end' ) !== end ) b.classList.toggle( 'end', end );
        if ( b.dataset.tAria !== name ) { b.dataset.tAria = name; b.setAttribute( 'aria-label', t( name ) ); b.title = t( name ); }
      } );
      geo[ i ] = { ex, ey, pxPerM, x, y };
    }
    this.geo = geo;
    // where the shown buttons stand, in the canvas's own box: the landmark names keep clear of them (regions.js)
    const boxes = geo.filter( ( g ) => g && ! g.away ).map( ( g ) => ( { l: g.x - C.left - SIZE / 2, t: g.y - C.top - SIZE / 2, r: g.x - C.left + SIZE / 2, b: g.y - C.top + SIZE / 2 } ) );
    this.boxes = boxes;
    for ( const w of writes ) w();
    this._on = true;
    // back in place: right beside the arrow, across the rail; on the side it stood on before,
    // else on the side of the free area's middle; on the other side when that one is clearly
    // nearer to its place (the first is against a panel or the edge)
    if ( ! out ) { this._show( this.home, false ); this._side = 0; }
    else {
      this._last = st.i;
      const g = geo[ st.i ], px = - g.ey, py = g.ex;
      const mid = ( ( free.l + free.r ) / 2 - g.x ) * px + ( ( free.t + free.b ) / 2 - g.y ) * py >= 0 ? 1 : - 1;
      let best = null;
      for ( const side of this._side ? [ this._side, - this._side ] : [ mid, - mid ] ) {
        const ix = g.x + side * px * BESIDE, iy = g.y + side * py * BESIDE, [ x, y, ok ] = spot( ix, iy, others ), off = Math.hypot( x - ix, y - iy ) + ( ok ? 0 : 1e4 );
        if ( ! best || off < best.off - SWAP ) best = { x, y, off, side };
        if ( best.off < 1 ) break;
      }
      // both sides pushed far (against the part, a name or a panel): just past the arrow along the rail, when that is nearer
      if ( best.off > SIZE ) {
        const ix = g.x + g.ex * BESIDE, iy = g.y + g.ey * BESIDE, [ x, y, ok ] = spot( ix, iy, others ), off = Math.hypot( x - g.x, y - g.y ) - BESIDE + ( ok ? 0 : 1e4 );
        if ( off < best.off - SWAP ) best = { x, y, off, side: best.side };
      }
      this._side = best.side;
      boxes.push( { l: best.x - C.left - SIZE / 2, t: best.y - C.top - SIZE / 2, r: best.x - C.left + SIZE / 2, b: best.y - C.top + SIZE / 2 } );
      this._show( this.home, true );
      this._style( this.home, `translate(${ ( best.x - L.left - SIZE / 2 ).toFixed( 1 ) }px, ${ ( best.y - L.top - SIZE / 2 ).toFixed( 1 ) }px)` );
    }
    if ( had && focused.hidden ) this._refocus();
  }
}
