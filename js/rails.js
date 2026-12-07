// The arrows of "Spread apart": while the parts are spread and at rest, the selected part can
// slide along its rails (viewer.rails). One round arrow per rail, drawn over the model at the
// part's far side along the rail and turned the way the rail runs on screen; drag it (finger,
// pencil or mouse) to slide the part, tap it to go one step further. While the part is out, the
// arrows of its other rails are put away and a "back in place" button stands where the part
// came from. The buttons follow the camera (they are placed after every drawn frame), stay
// inside the free area of the view and keep clear of the boxes given in `avoid` (the card, the
// parts tab, the drawer).
import { THREE } from './viewer.js';
import { t } from './i18n.js';

const SIZE = 48; // px, the arrow's box (the tap target)
const EDGE = 6; // px kept between a button and the edge of the free area or a box to keep clear of
const SLOP = 6; // px a press may wander and still be a tap
const ARROW = '<svg viewBox="0 0 24 24" width="24" height="24" aria-hidden="true"><path d="M4 12h14M12.5 6l6 6-6 6" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></svg>';

export class RailArrows {
  // layer: an element that covers the view (its children are placed in it); viewer; avoid: () =>
  // elements whose boxes the buttons keep clear of
  constructor( { layer, viewer, avoid } ) {
    this.layer = layer;
    this.viewer = viewer;
    this.avoid = avoid || ( () => [] );
    this.arrows = [];
    this.drag = null;
    this.home = document.createElement( 'button' );
    this.home.type = 'button';
    this.home.className = 'rail-home';
    this.home.dataset.t = 'rail_home';
    this.home.textContent = t( 'rail_home' );
    this.home.hidden = true;
    this.home.addEventListener( 'click', () => this.viewer.railHome() );
    layer.appendChild( this.home );
    viewer.on( 'rails', () => this.place() );
    viewer.on( 'frame', () => this.place() );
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
    const dx = e.clientX - d.x, dy = e.clientY - d.y;
    if ( ! d.moved && Math.hypot( dx, dy ) <= SLOP ) return;
    d.moved = true;
    // along the rail as it ran on screen when the press began
    this.viewer.railTo( d.i, d.t0 + ( dx * d.ex + dy * d.ey ) / d.pxPerM, 0 );
  }

  _up( e, tap ) {
    const d = this.drag;
    if ( ! d || e.pointerId !== d.id ) return;
    this.drag = null;
    e.currentTarget.classList.remove( 'held' );
    if ( tap && ! d.moved ) this.viewer.railStep( d.i );
  }

  // Put every button where it belongs now (after a drawn frame, or when the rails changed).
  place() {
    const v = this.viewer, rails = v.rails, st = v.railState, id = v.selected, P = id && v.parts.get( id );
    this.geo = [];
    if ( ! rails.length || ! P || ! P.mesh ) {
      for ( const b of this.arrows ) b.hidden = true;
      this.home.hidden = true;
      this.drag = null;
      return;
    }
    const L = this.layer.getBoundingClientRect(), C = v.canvas.getBoundingClientRect(), ins = v.insets;
    const free = { l: C.left + ins.left, r: C.right - ins.right, t: C.top + ins.top, b: C.bottom - ins.bottom };
    const keep = this.avoid().filter( ( el ) => el && ! el.hidden ).map( ( el ) => el.getBoundingClientRect() ).filter( ( r ) => r.width > 0 && r.height > 0 );
    const box = P.def.bbox, half = [ 0, 1, 2 ].map( ( k ) => 0.5 * ( box.max[ k ] - box.min[ k ] ) );
    const here = v.partCenter( id ); // where the part is going (its slide included)
    const p0 = v.toClient( here );
    // px per metre at a point, across the view
    const across = new THREE.Vector3().setFromMatrixColumn( v.camera.matrixWorld, 0 ).multiplyScalar( 0.02 );
    const pxPer = ( at, pc ) => { const ps = v.toClient( at.clone().add( across ) ); return Math.max( 1, Math.hypot( ps.x - pc.x, ps.y - pc.y ) / 0.02 ); };
    const settle = ( x, y, w, h ) => {
      // inside the free area, then out of every box to keep clear of (the shorter way out)
      x = Math.min( Math.max( x, free.l + EDGE + w / 2 ), Math.max( free.l + EDGE + w / 2, free.r - EDGE - w / 2 ) );
      y = Math.min( Math.max( y, free.t + EDGE + h / 2 ), Math.max( free.t + EDGE + h / 2, free.b - EDGE - h / 2 ) );
      for ( const r of keep ) {
        if ( x + w / 2 + EDGE <= r.left || x - w / 2 - EDGE >= r.right || y + h / 2 + EDGE <= r.top || y - h / 2 - EDGE >= r.bottom ) continue;
        const ways = [ [ r.left - EDGE - w / 2, y ], [ r.right + EDGE + w / 2, y ], [ x, r.top - EDGE - h / 2 ], [ x, r.bottom + EDGE + h / 2 ] ]
          .filter( ( [ a, b ] ) => a - w / 2 >= C.left && a + w / 2 <= C.right && b - h / 2 >= C.top && b + h / 2 <= C.bottom )
          .sort( ( a, b ) => Math.hypot( a[ 0 ] - x, a[ 1 ] - y ) - Math.hypot( b[ 0 ] - x, b[ 1 ] - y ) );
        if ( ways.length ) [ x, y ] = ways[ 0 ];
      }
      return [ x, y ];
    };
    for ( let i = 0; i < Math.max( rails.length, this.arrows.length ); i ++ ) {
      const r = rails[ i ], b = r ? this._arrow( i ) : this.arrows[ i ];
      if ( ! r || ( st.i >= 0 && st.i !== i ) ) { if ( b ) b.hidden = true; continue; }
      const dir = r.dir.clone().transformDirection( v.root.matrixWorld );
      const reach = Math.abs( r.dir.x ) * half[ 0 ] + Math.abs( r.dir.y ) * half[ 1 ] + Math.abs( r.dir.z ) * half[ 2 ];
      const pa = v.toClient( here.clone().addScaledVector( dir, reach + 0.006 ) );
      // the way the rail runs on screen, seen from the part's own place: the arrow does not turn
      // as the part slides
      const from = st.i === i ? here.clone().addScaledVector( dir, - st.t ) : here, pf = v.toClient( from ), pe = v.toClient( from.clone().addScaledVector( dir, 0.02 ) );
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
      b.hidden = false;
      b.style.transform = `translate(${ ( x - L.left - SIZE / 2 ).toFixed( 1 ) }px, ${ ( y - L.top - SIZE / 2 ).toFixed( 1 ) }px)`;
      b.firstElementChild.style.transform = `rotate(${ ( Math.atan2( ey, ex ) * 180 / Math.PI ).toFixed( 1 ) }deg)`;
      const end = st.i === i && st.t >= r.len - 1e-6;
      b.classList.toggle( 'end', end );
      this.geo[ i ] = { ex, ey, pxPerM, x, y };
    }
    // back in place: where the part came from, on the side away from the rail
    const out = st.i >= 0 && rails[ st.i ];
    if ( ! out ) { this.home.hidden = true; return; }
    this.home.hidden = false;
    const w = this.home.offsetWidth || 120, h = this.home.offsetHeight || 44;
    const g = this.geo[ st.i ], dirW = out.dir.clone().transformDirection( v.root.matrixWorld );
    const ph = v.toClient( here.clone().addScaledVector( dirW, - st.t ) );
    let [ x, y ] = settle( ph.x - g.ex * ( w / 2 + 10 ), ph.y - g.ey * ( h / 2 + 10 ), w, h );
    // never under the arrow
    if ( Math.abs( x - g.x ) < ( w + SIZE ) / 2 + EDGE && Math.abs( y - g.y ) < ( h + SIZE ) / 2 + EDGE ) [ x, y ] = settle( x, g.y + ( g.ey > 0 ? - 1 : 1 ) * ( ( h + SIZE ) / 2 + EDGE ), w, h );
    this.home.style.transform = `translate(${ ( x - L.left - w / 2 ).toFixed( 1 ) }px, ${ ( y - L.top - h / 2 ).toFixed( 1 ) }px)`;
  }
}
