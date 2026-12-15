// The Display menu (colouring, outlines, background, credits; the speed test
// with dev=1): a small panel under its button in the top bar.
//
// While it is open, the first press anywhere outside the menu and its button only closes it: it
// selects nothing, turns nothing (also when the press becomes a drag), closes no card and presses
// no other control. A capture-phase 'pointerdown' on window, registered before the page's other
// window listeners, closes the menu and stops the event; the next 'click' (whatever its target and
// however long the press lasted) is swallowed too. That click listener goes when it has swallowed
// one click, at the next pointerdown, or 400 ms after the pointerup or pointercancel of the press
// that closed the menu. Pointers are not matched by id. One exception: a press on the corner's
// credits link closes the menu and lets the link work.
export class DisplayMenu {
  constructor( { button, menu, credits, onChange, align = 'right', maxWidth = 320 } ) {
    this.button = button;
    this.maxWidth = maxWidth; // the region picker is wider (600)
    this.menu = menu;
    this.align = align;
    this.credits = credits; // the corner's credits link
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

  // under the button, right-aligned to it (or left-aligned), at most 320 px wide (or maxWidth), never off screen
  place() {
    const app = this.menu.offsetParent || document.documentElement;
    const ar = app.getBoundingClientRect(), br = this.button.getBoundingClientRect();
    const W = ar.width, H = ar.height;
    const w = Math.min( this.maxWidth, W - 16 );
    let right = this.align === 'left' ? W - ( br.left - ar.left ) - w : W - ( br.right - ar.left );
    right = Math.max( 8, Math.min( right, W - 8 - w ) );
    const top = br.bottom - ar.top + 8;
    // an open card under it (the sheet, upright): the menu ends 8 px above it and scrolls, rather
    // than hang over the card (audit row 7); with under 240 px left it may still reach down
    let bottom = H - 8;
    const card = document.getElementById( 'card' );
    if ( card && ! card.hidden ) {
      const cr = card.getBoundingClientRect();
      if ( cr.left - ar.left < W / 2 && cr.right - ar.left > W / 2 && cr.top - ar.top - 8 - top >= 240 ) bottom = cr.top - ar.top - 8;
    }
    Object.assign( this.menu.style, { width: w + 'px', right: right + 'px', top: top + 'px', maxHeight: Math.max( 120, bottom - top ) + 'px' } );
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
    if ( this.credits && t && t.nodeType === 1 && this.credits.contains( t ) ) { this.close(); return; }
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
