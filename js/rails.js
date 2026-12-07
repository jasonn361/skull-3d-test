// The arrows of "Spread apart": while the parts are spread and at rest, the selected part can
// slide along its rails (viewer.rails). One round arrow per rail, drawn over the model at the
// part's far side along the rail and turned the way the rail runs on screen; drag it (finger,
// pencil or mouse) to slide the part, tap it to go one step further. While the part is out, the
// arrows of its other rails are put away and a "back in place" button stands where the part
// came from. The buttons follow the camera (they are placed after every drawn frame, and again
// through layout() when the panels change without one), stay inside the free area of the view,
// keep clear of the boxes given in `avoid` (the card, the parts tab, the drawer) and of each
// other. While no button is shown a drawn frame costs nothing here, and a button is written to
// only when its place, turn or state changed.
import { t } from './i18n.js';

const SIZE = 48; // px, the arrow's box (the tap target)
const EDGE = 6; // px kept between a button and the edge of the free area or a box to keep clear of
const SLOP = 6; // px a press may wander and still be a tap
const LATER_MS = 300; // the panels' own movement (the card's rise, the sheet settling) has ended
const ARROW = '<svg viewBox="0 0 24 24" width="24" height="24" aria-hidden="true"><path d="M4 12h14M12.5 6l6 6-6 6" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></svg>';

export class RailArrows {
  // layer: an element that covers the view (its children are placed in it); viewer; avoid: () =>
  // elements whose boxes the buttons keep clear of; focusOut: () => the element that takes the
  // keyboard focus when the buttons go away with it; homed: (box) => called when a pointer's
  // tap on "back in place" has sent the part home (box: where the button was; a second tap of a
  // double tap there must pick nothing)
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
    this._homeSize = null; // { key: its text, w, h }
    this.home = document.createElement( 'button' );
    this.home.type = 'button';
    this.home.className = 'rail-home';
    this.home.dataset.t = 'rail_home';
    this.home.textContent = t( 'rail_home' );
    this.home.hidden = true;
    this.home.addEventListener( 'click', ( e ) => {
      if ( this.viewer.railState.i < 0 ) return;
      if ( e.detail > 0 ) this.homed( this.home.getBoundingClientRect() );
      this.viewer.railHome();
    } );
    layer.appendChild( this.home );
    viewer.on( 'rails', () => this.place() );
    viewer.on( 'frame', () => this.place() );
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
      b.hidden = true;
      b.addEventListener( 'pointerdown', ( e ) => this._down( n, e ) );
      b.addEventListener( 'pointermove', ( e ) => this._move( e ) );
      b.addEventListener( 'pointerup', ( e ) => this._up( e, true ) );
      b.addEventListener( 'pointercancel', ( e ) => this._up( e, false ) );
      b.addEventListener( 'lostpointercapture', ( e ) => this._up( e, false ) );
      b.addEventListener( 'keydown', ( e ) => {
        if ( e.key !== 'Enter' && e.key !== ' ' ) return;
        e.preventDefault();
        this.viewer.railStep( n );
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
    this.drag = { i, id: e.pointerId, x: e.clientX, y: e.clientY, t0: st.i === i ? st.t : 0, ex: g.ex, ey: g.ey, pxPerM: g.pxPerM, moved: false };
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
    // along the rail as it ran on screen when the press began
    this.viewer.railTo( d.i, d.t0 + ( dx * d.ex + dy * d.ey ) / d.pxPerM, 0 );
  }

  _up( e, tap ) {
    const d = this.drag;
    if ( ! d || e.pointerId !== d.id ) return;
    this._drop();
    if ( tap && ! d.moved ) this.viewer.railStep( d.i );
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
    const key = this.home.textContent;
    if ( out && ! this.home.hidden && ( ! this._homeSize || this._homeSize.key !== key ) && this.home.offsetWidth ) this._homeSize = { key, w: this.home.offsetWidth, h: this.home.offsetHeight };
    const cam = v.camera;
    const toClient = ( p ) => { const q = p.clone().project( cam ); return { x: C.left + ( q.x + 1 ) / 2 * C.width, y: C.top + ( 1 - q.y ) / 2 * C.height }; };
    const box = P.def.bbox, half = [ 0, 1, 2 ].map( ( k ) => 0.5 * ( box.max[ k ] - box.min[ k ] ) );
    const here = v.partCenter( id ); // where the part is going (its slide included)
    const p0 = toClient( here );
    // px per metre at a point, across the view
    const across = cam.matrixWorld.elements.slice( 0, 3 ), ac = here.clone().set( across[ 0 ], across[ 1 ], across[ 2 ] ).multiplyScalar( 0.02 );
    const pxPer = ( at, pc ) => { const ps = toClient( at.clone().add( ac ) ); return Math.max( 1, Math.hypot( ps.x - pc.x, ps.y - pc.y ) / 0.02 ); };
    const hits = ( x, y, w, h, r ) => ! ( x + w / 2 + EDGE <= r.left || x - w / 2 - EDGE >= r.right || y + h / 2 + EDGE <= r.top || y - h / 2 - EDGE >= r.bottom );
    const settle = ( x, y, w, h ) => {
      // inside the free area, then out of every box to keep clear of: the nearest place clear of
      // all of them that is reached by stepping out of one box after another (three steps at most;
      // none: the first way out, as before)
      x = Math.min( Math.max( x, free.l + EDGE + w / 2 ), Math.max( free.l + EDGE + w / 2, free.r - EDGE - w / 2 ) );
      y = Math.min( Math.max( y, free.t + EDGE + h / 2 ), Math.max( free.t + EDGE + h / 2, free.b - EDGE - h / 2 ) );
      const clear = ( p ) => keep.every( ( r ) => ! hits( p[ 0 ], p[ 1 ], w, h, r ) );
      if ( clear( [ x, y ] ) ) return [ x, y ];
      const inside = ( [ a, b ] ) => a - w / 2 >= C.left && a + w / 2 <= C.right && b - h / 2 >= C.top && b + h / 2 <= C.bottom;
      const far = ( p ) => Math.hypot( p[ 0 ] - x, p[ 1 ] - y );
      let front = [ [ x, y ] ], best = null, first = null;
      for ( let step = 0; step < 3 && front.length; step ++ ) {
        const next = [];
        for ( const [ px, py ] of front ) {
          for ( const r of keep ) {
            if ( ! hits( px, py, w, h, r ) ) continue;
            for ( const p of [ [ r.left - EDGE - w / 2, py ], [ r.right + EDGE + w / 2, py ], [ px, r.top - EDGE - h / 2 ], [ px, r.bottom + EDGE + h / 2 ] ] ) if ( inside( p ) ) next.push( p );
          }
        }
        next.sort( ( a, b ) => far( a ) - far( b ) );
        if ( ! first && next.length ) first = next[ 0 ];
        for ( const p of next ) if ( clear( p ) && ( ! best || far( p ) < far( best ) ) ) { best = p; break; }
        front = next.slice( 0, 24 );
      }
      return best || first || [ x, y ];
    };
    const geo = [], writes = [];
    for ( let i = 0; i < Math.max( rails.length, this.arrows.length ); i ++ ) {
      const r = rails[ i ], b = r ? this._arrow( i ) : this.arrows[ i ];
      if ( ! r || ( st.i >= 0 && st.i !== i ) ) { if ( b ) writes.push( () => this._show( b, false ) ); continue; }
      const dir = r.dir.clone().transformDirection( v.root.matrixWorld );
      const reach = Math.abs( r.dir.x ) * half[ 0 ] + Math.abs( r.dir.y ) * half[ 1 ] + Math.abs( r.dir.z ) * half[ 2 ];
      const pa = toClient( here.clone().addScaledVector( dir, reach + 0.006 ) );
      // the way the rail runs on screen, seen from the part's own place: the arrow does not turn
      // as the part slides
      const from = st.i === i ? here.clone().addScaledVector( dir, - st.t ) : here, pf = toClient( from ), pe = toClient( from.clone().addScaledVector( dir, 0.02 ) );
      let ex = pe.x - pf.x, ey = pe.y - pf.y;
      const run = Math.hypot( ex, ey ), scale = pxPer( from, pf );
      // a rail that runs towards the eye or away from it has hardly a direction on screen: it is
      // dragged downwards then, at a sensible pace
      if ( run < 0.25 * scale * 0.02 ) { ex = 0; ey = 1; } else { ex /= run; ey /= run; }
      const pxPerM = Math.max( run / 0.02, 0.35 * scale );
      // not on top of the part's middle: at least a button's width from it along the rail
      let x = pa.x, y = pa.y;
      if ( Math.hypot( x - p0.x, y - p0.y ) < SIZE ) { x = p0.x + ex * SIZE; y = p0.y + ey * SIZE; }
      [ x, y ] = settle( x, y, SIZE, SIZE );
      // the next button keeps clear of this one
      keep.push( { left: x - SIZE / 2, right: x + SIZE / 2, top: y - SIZE / 2, bottom: y + SIZE / 2 } );
      const tf = `translate(${ ( x - L.left - SIZE / 2 ).toFixed( 1 ) }px, ${ ( y - L.top - SIZE / 2 ).toFixed( 1 ) }px)`;
      const rot = `rotate(${ ( Math.atan2( ey, ex ) * 180 / Math.PI ).toFixed( 1 ) }deg)`;
      const end = st.i === i && st.t >= r.len - 1e-6;
      writes.push( () => {
        this._show( b, true );
        this._style( b, tf );
        this._style( b.firstElementChild, rot );
        if ( b.classList.contains( 'end' ) !== end ) b.classList.toggle( 'end', end );
      } );
      geo[ i ] = { ex, ey, pxPerM, x, y };
    }
    this.geo = geo;
    for ( const w of writes ) w();
    this._on = true;
    // back in place: where the part came from, on the side away from the rail, clear of the arrows
    if ( ! out ) this._show( this.home, false );
    else {
      this._last = st.i;
      const fresh = this.home.hidden;
      this._show( this.home, true );
      if ( fresh || ! this._homeSize || this._homeSize.key !== key ) this._homeSize = { key, w: this.home.offsetWidth || 120, h: this.home.offsetHeight || 44 };
      const { w, h } = this._homeSize;
      const g = geo[ st.i ], dirW = out.dir.clone().transformDirection( v.root.matrixWorld );
      const ph = toClient( here.clone().addScaledVector( dirW, - st.t ) );
      let [ x, y ] = settle( ph.x - g.ex * ( w / 2 + 10 ), ph.y - g.ey * ( h / 2 + 10 ), w, h );
      // never under the arrow
      if ( Math.abs( x - g.x ) < ( w + SIZE ) / 2 + EDGE && Math.abs( y - g.y ) < ( h + SIZE ) / 2 + EDGE ) [ x, y ] = settle( x, g.y + ( g.ey > 0 ? - 1 : 1 ) * ( ( h + SIZE ) / 2 + EDGE ), w, h );
      this._style( this.home, `translate(${ ( x - L.left - w / 2 ).toFixed( 1 ) }px, ${ ( y - L.top - h / 2 ).toFixed( 1 ) }px)` );
    }
    if ( had && focused.hidden ) this._refocus();
  }
}
