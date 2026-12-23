// The menus: Display (the look, colouring, outlines, credits; the speed test with dev=1), the languages, the
// region picker and, on a phone, the layers. Each is a small panel beside or under its button.
//
// While it is open, the first press anywhere outside the menu and its button only closes it: it
// selects nothing, turns nothing (also when the press becomes a drag), closes no card and presses
// no other control. A capture-phase 'pointerdown' on window, registered before the page's other
// window listeners, closes the menu and stops the event; the next 'click' (whatever its target and
// however long the press lasted) is swallowed too. That click listener goes when it has swallowed
// one click, at the next pointerdown, or 400 ms after the pointerup or pointercancel of the press
// that closed the menu. Pointers are not matched by id.
//
// side 'under' (the default): under the button, right- or left-aligned to it. side 'beside' (a
// button of the side rail): right of the button, top on top, or bottom on bottom for a button in
// the lower half of the window (a phone, where the rail is a bar at the window's foot: above that
// bar, as wide as the window).
export class DisplayMenu {
  constructor( { button, menu, onChange, align = 'right', maxWidth = 320, side = 'under' } ) {
    this.button = button;
    this.maxWidth = maxWidth; // the region picker is wider (640)
    this.menu = menu;
    this.align = align;
    this.side = side;
    this.onChange = onChange || null;
    this._swallow = null;
    this.closedByPress = 0; // presses that only closed the menu (a test hook)
    button.addEventListener( 'click', () => this.toggle() );
    window.addEventListener( 'pointerdown', ( e ) => this._down( e ), true );
    // a change of the window's size or shape closes it
    window.addEventListener( 'resize', () => this.close() );
  }

  get isOpen() { return ! this.menu.hidden; }

  toggle() { if ( this.isOpen ) this.close(); else this.open(); }

  open() {
    if ( this.isOpen ) return;
    this.menu.hidden = false;
    this.button.setAttribute( 'aria-expanded', 'true' );
    this.button.classList.add( 'on' );
    this.place();
    this.onChange?.( true );
  }

  close() {
    if ( ! this.isOpen ) return;
    this.menu.hidden = true;
    this.button.setAttribute( 'aria-expanded', 'false' );
    this.button.classList.remove( 'on' );
    // focus inside the closed menu would be lost: give it back to the button
    if ( this.menu.contains( document.activeElement ) ) this.button.focus( { preventScroll: true } );
    this.onChange?.( false );
  }

  // at most 320 px wide (or maxWidth), never off screen; see the head of this file for the sides
  place() {
    const app = this.menu.offsetParent || document.documentElement;
    const ar = app.getBoundingClientRect(), side = this.side, br = this.button.getBoundingClientRect();
    const W = ar.width, H = ar.height;
    const w = Math.min( this.maxWidth, W - 16 );
    const fit = ( x ) => Math.max( 8, Math.min( x, W - 8 - w ) );
    // an open card under it (the sheet, upright): the menu ends 8 px above it and scrolls, rather
    // than hang over the card (audit row 7); with under 240 px left it may still reach down
    // (a phone: the rail is a bar at the window's foot, and a menu ends above it)
    const foot = document.getElementById( 'rail' );
    const bar = foot && foot.offsetWidth > foot.offsetHeight ? foot.getBoundingClientRect() : null;
    const low = ( bar ? bar.top - ar.top : H ) - 8;
    let floor = low;
    // (on a phone the parts list is a page over the card: a menu of the list has the whole page)
    const card = document.getElementById( 'card' ), page = this.button.closest( '#parts-drawer' );
    if ( card && ! card.hidden && ! ( page && page.offsetWidth >= W - 1 ) ) {
      const cr = card.getBoundingClientRect();
      if ( cr.left - ar.left < W / 2 && cr.right - ar.left > W / 2 && cr.top - ar.top - 8 - 8 >= 240 ) floor = cr.top - ar.top - 8;
    }
    const style = { width: w + 'px', right: 'auto', left: '', top: 'auto', bottom: 'auto', maxHeight: '' };
    if ( bar && side === 'beside' && foot.contains( this.button ) ) {
      const wide = Math.min( 440, W - 16 ), bottom = Math.round( H - low ), left = ( W - wide ) / 2;
      Object.assign( this.menu.style, style, { width: wide + 'px', left: left + 'px', bottom: bottom + 'px', maxHeight: Math.max( 120, H - bottom - 8 ) + 'px' } );
      this.menu.style.setProperty( '--pop-o', Math.round( ( br.left + br.right ) / 2 - ar.left - left ) + 'px 100%' );
      return;
    }
    if ( side === 'beside' ) {
      style.left = fit( br.right - ar.left + 8 ) + 'px';
      if ( ( br.top + br.bottom ) / 2 - ar.top > H / 2 ) {
        // a button low in the rail: the menu's bottom on the button's (or above the sheet), growing upwards;
        // a menu taller than the room above the button reaches further down, so that it scrolls as little as it can
        this.menu.style.width = style.width;
        const need = this.menu.scrollHeight + 2;
        let end = Math.min( br.bottom - ar.top, floor );
        if ( need > end - 8 ) end = Math.min( floor, 8 + need );
        const bottom = Math.max( 8, H - end );
        style.bottom = bottom + 'px';
        style.maxHeight = Math.max( 120, H - bottom - 8 ) + 'px';
      } else {
        const top = Math.max( 8, br.top - ar.top );
        style.top = top + 'px';
        style.maxHeight = Math.max( 120, floor - top ) + 'px';
      }
    } else {
      style.left = fit( this.align === 'left' ? br.left - ar.left : br.right - ar.left - w ) + 'px';
      const top = br.bottom - ar.top + 8;
      style.top = top + 'px';
      style.maxHeight = Math.max( 120, ( floor - top >= 240 ? floor : low ) - top ) + 'px';
    }
    Object.assign( this.menu.style, style );
    // the corner it grows out of when it opens (css/app.css pop-in): the one at its button
    this.menu.style.setProperty( '--pop-o', ( side === 'beside' || this.align === 'left' ? '0' : '100%' ) + ' ' + ( style.bottom !== 'auto' ? '100%' : '0' ) );
  }

  addRow( row, before = this.menu.querySelector( '#menu-credits' ) ) {
    this.menu.insertBefore( row, before );
  }

  _down( e ) {
    // the next press ends the swallowing of a click
    if ( this._swallow ) this._swallow.end();
    if ( ! this.isOpen ) return;
    const t = e.target;
    if ( t && t.nodeType === 1 && ( this.menu.contains( t ) || this.button.contains( t ) ) ) return;
    this.close();
    this.closedByPress ++;
    e.stopImmediatePropagation();
    e.preventDefault();
    this._startSwallow();
  }

  _startSwallow() {
    let timer = 0;
    const onClick = ( ev ) => { ev.stopImmediatePropagation(); ev.preventDefault(); end(); };
    const onUp = () => {
      window.removeEventListener( 'pointerup', onUp, true );
      window.removeEventListener( 'pointercancel', onUp, true );
      clearTimeout( timer );
      timer = setTimeout( end, 400 );
    };
    const end = () => {
      clearTimeout( timer );
      window.removeEventListener( 'click', onClick, true );
      window.removeEventListener( 'pointerup', onUp, true );
      window.removeEventListener( 'pointercancel', onUp, true );
      if ( this._swallow === sw ) this._swallow = null;
    };
    const sw = { end };
    this._swallow = sw;
    window.addEventListener( 'click', onClick, true );
    window.addEventListener( 'pointerup', onUp, true );
    window.addEventListener( 'pointercancel', onUp, true );
  }
}
