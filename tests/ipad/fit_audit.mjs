// Does every label fit its box? (person, 2026-12-22: "make sure the text fit into its container, no overlap, and any
// highlight of the container should be the correct size ... the words in English and in Vietnamese")
// Run inside the page: page.evaluate( fitAudit ) looks at ONE screen as it stands and lists what a picky reader sees:
//   cut           a line of text is cut by a box that does not scroll, or by the window's edge
//   lost          a line lies wholly past the edge of such a box
//   ellipsis      a label is shortened with "…", or a clamp hides lines
//   hscroll       a line is cut at the edge of a row that scrolls sideways (to judge by eye)
//   spill         a line lies outside its own painted box (its fill, border or highlight)
//   spill-ctl     a line lies outside the button, tab or row it belongs to
//   tight         a line touches the side of its pill (under 2 px of room)
//   broken-word   a word is broken inside, without a hyphen
//   overlap       two different texts are drawn over each other
//   covered       a text is partly under another box that is not a menu
//   popup-hidden  an open menu's text cannot be seen at all
//   label-under   a name on the model is partly under a panel or a button
//   box-overlap   two painted siblings (rows, chips, sections, highlights) overlap
//   stage-over    two things that stand side by side on the stage (card, slider, views, message ...) lie on each other, also
//                 where no word is covered
//   box-spill     a painted box sticks out of the painted box it sits in
//   uneven        a chosen item's highlight is not centred in its track (top and bottom gaps differ; for the first and the
//                 last item of a switch also the gap to that end)
//   button-cut    a button (or its picture) is cut by a box that does not scroll, or by the window's edge
//   button-over   two buttons are drawn over each other (their shapes, pictures or words)
//   tap-taken     a tap on the middle of a button reaches another one (its see-through tap area lies over it)
//   run-on        the words of two neighbouring buttons stand so close that they read as one
// It also counts the lines of every control's label, to compare Vietnamese with English (checks_layout.mjs "fit").
export function fitAudit( opt ) {
  opt = opt || {};
  const W = innerWidth, H = innerHeight, TOL = 0.75;
  const POPUPS = '#display-menu, #lang-menu, #layer-pop, #section-list, .np-pop, #note-bg-menu, .note-hold, #hint, #notice, #install-hint, .install-hint, [role="menu"], [role="dialog"], [role="listbox"], [role="tooltip"]';
  const CONTROLS = 'button, a[href], summary, label, [role="tab"], [role="button"], [role="switch"], [role="menuitem"], [role="menuitemradio"], [role="option"], [role="radio"], [role="checkbox"]';
  const CHOSEN = '[aria-pressed="true"], [aria-selected="true"], [aria-current]:not([aria-current="false"]), [aria-checked="true"], .on, .active, .sel, .selected, .current';
  const st = new Map(), rc = new Map();
  const cs = ( e ) => { let s = st.get( e ); if ( ! s ) st.set( e, s = getComputedStyle( e ) ); return s; };
  const R = ( e ) => { let r = rc.get( e ); if ( ! r ) rc.set( e, r = e.getBoundingClientRect() ); return r; };
  const alpha = ( c ) => { const m = String( c ).match( /[\d.]+/g ); if ( ! m ) return 0; return m.length >= 4 ? + m[ 3 ] : 1; };
  const painted = ( e ) => {
    const s = cs( e );
    if ( s.display === 'contents' ) return ''; // (no box of its own)
    if ( alpha( s.backgroundColor ) > 0.04 ) return 'fill';
    if ( s.backgroundImage !== 'none' ) return 'fill';
    for ( const side of [ 'Top', 'Right', 'Bottom', 'Left' ] ) if ( parseFloat( s[ 'border' + side + 'Width' ] ) >= 0.5 && s[ 'border' + side + 'Style' ] !== 'none' && alpha( s[ 'border' + side + 'Color' ] ) > 0.08 ) return 'border';
    if ( s.boxShadow !== 'none' ) return 'shadow';
    return '';
  };
  const keyOf = ( e ) => {
    const parts = [];
    for ( let x = e; x && x !== document.body && parts.length < 7; x = x.parentElement ) {
      if ( x.id ) { parts.unshift( '#' + x.id ); break; }
      const sibs = x.parentElement ? [ ...x.parentElement.children ].filter( ( y ) => y.tagName === x.tagName ) : [ x ];
      const cls = ( x.getAttribute( 'class' ) || '' ).trim().split( /\s+/ ).filter( ( c ) => c && ! /^(on|active|sel|selected|open|current|is-|has-|np-pop)$/.test( c ) )[ 0 ];
      parts.unshift( x.tagName.toLowerCase() + ( cls ? '.' + cls : '' ) + ( sibs.length > 1 ? ':' + sibs.indexOf( x ) : '' ) );
    }
    return parts.join( '>' );
  };
  const shown = ( e ) => {
    if ( ! e.isConnected ) return false;
    if ( e.checkVisibility && ! e.checkVisibility( { opacityProperty: true, visibilityProperty: true, contentVisibilityAuto: true } ) ) return false;
    const r = R( e ); return r.width > 0.5 && r.height > 0.5;
  };
  // the block an element is laid out in, as far as clipping goes (an absolute box is not cut by the
  // boxes between it and the positioned box it hangs on; a fixed one only by a transformed box)
  const holds = ( x ) => { const s = cs( x ); return s.transform !== 'none' || s.filter !== 'none' || /paint|layout|strict|content/.test( s.contain ) || ( s.backdropFilter && s.backdropFilter !== 'none' ) || /transform/.test( s.willChange ); };
  const containing = ( e ) => {
    const pos = cs( e ).position;
    if ( pos === 'fixed' ) { for ( let x = e.parentElement; x && x !== document.documentElement; x = x.parentElement ) if ( holds( x ) ) return x; return null; }
    if ( pos === 'absolute' ) { for ( let x = e.parentElement; x && x !== document.documentElement; x = x.parentElement ) if ( cs( x ).position !== 'static' || holds( x ) ) return x; return null; }
    return e.parentElement;
  };
  const clipMemo = new Map();
  const ROOT = { l: 0, t: 0, r: W, b: H, chain: [] };
  const clipOf = ( e ) => {
    if ( ! e || e === document.documentElement || e === document.body ) return ROOT;
    let c = clipMemo.get( e ); if ( c ) return c;
    const p = clipOf( containing( e ) ), s = cs( e );
    c = { l: p.l, t: p.t, r: p.r, b: p.b, chain: p.chain };
    const ox = s.overflowX, oy = s.overflowY;
    if ( ox !== 'visible' || oy !== 'visible' ) {
      const r = R( e ), l = r.left + e.clientLeft, t = r.top + e.clientTop;
      const box = { e, l, t, r: l + e.clientWidth, b: t + e.clientHeight, x: ox !== 'visible', y: oy !== 'visible',
        sx: /auto|scroll/.test( ox ) && e.scrollWidth > e.clientWidth + 1, sy: /auto|scroll/.test( oy ) && e.scrollHeight > e.clientHeight + 1 };
      c.chain = [ box, ...p.chain ];
      if ( box.x ) { c.l = Math.max( c.l, box.l ); c.r = Math.min( c.r, box.r ); }
      if ( box.y ) { c.t = Math.max( c.t, box.t ); c.b = Math.min( c.b, box.b ); }
    }
    clipMemo.set( e, c );
    return c;
  };
  const rnd = ( v ) => Math.round( v * 10 ) / 10;
  const boxOf = ( r ) => [ r.left, r.top, r.right, r.bottom ].map( Math.round );
  const issues = [], seen = new Set();
  const add = ( kind, el, text, rect, more ) => {
    const key = keyOf( el ), id = kind + '|' + key + '|' + ( more && more.with || '' );
    if ( seen.has( id ) ) return; seen.add( id );
    issues.push( Object.assign( { kind, key, text: String( text || '' ).slice( 0, 70 ), box: boxOf( rect ) }, more || {} ) );
  };

  // ---- 1. every line of text on the screen
  const walker = document.createTreeWalker( document.body, NodeFilter.SHOW_TEXT );
  const range = document.createRange();
  const lines = []; // { el, l, t, r, b (the whole line), v: visible part, text }
  const LABELLED = CONTROLS + ', h1, h2, h3, h4, legend, th, dt', partly = new Set(); // controls with a line scrolled out of sight
  let texts = 0, hidden = 0;
  for ( let n; ( n = walker.nextNode() ); ) {
    const text = n.textContent.replace( /\s+/g, ' ' ).trim();
    if ( ! text ) continue;
    const el = n.parentElement;
    if ( ! el || el.closest( 'script, style, noscript, svg, canvas, template, #selftest' ) ) continue;
    if ( ! shown( el ) ) continue;
    const s = cs( el );
    if ( parseFloat( s.fontSize ) < 1 || /vertical|sideways/.test( s.writingMode ) ) continue;
    // a label kept for screen readers only (a 1 px clipped box)
    if ( s.position === 'absolute' && ( R( el ).width <= 2 || R( el ).height <= 2 ) ) continue;
    // or pushed out of a small drawn mark on purpose (the pencil of a part with notes)
    if ( /%$/.test( s.textIndent ) && parseFloat( s.textIndent ) >= 100 ) continue;
    range.selectNodeContents( n );
    const frags = [ ...range.getClientRects() ].filter( ( r ) => r.width > 0.5 && r.height > 0.5 );
    if ( ! frags.length ) continue;
    texts ++;
    // one box per line of this text
    const rows = [];
    for ( const r of frags ) {
      const row = rows.find( ( q ) => Math.abs( q.t - r.top ) < 2 );
      if ( row ) { row.l = Math.min( row.l, r.left ); row.r = Math.max( row.r, r.right ); row.b = Math.max( row.b, r.bottom ); }
      else rows.push( { l: r.left, t: r.top, r: r.right, b: r.bottom } );
    }
    const c = clipOf( el );
    for ( const row of rows ) {
      const ink = ( row.b - row.t ) * 0.12, it = row.t + ink, ib = row.b - ink;
      const v = { l: Math.max( row.l, c.l ), t: Math.max( it, c.t ), r: Math.min( row.r, c.r ), b: Math.min( ib, c.b ) };
      if ( v.r - v.l <= 0.5 || v.b - v.t <= 0.5 ) { // not on the screen at all
        hidden ++;
        { const C = el.closest( LABELLED ); if ( C ) partly.add( C ); }
        const rect = { left: row.l, top: row.t, right: row.r, bottom: row.b };
        // lost at a side: level with the screen, but past the side of a box that is no sideways row
        if ( Math.min( ib, c.b ) - Math.max( it, c.t ) > 0.5 ) {
          const by = c.chain.find( ( q ) => q.x && ( row.r <= q.l + 0.5 || row.l >= q.r - 0.5 ) );
          if ( ! by ) { if ( ! el.closest( '[inert], [aria-hidden="true"]' ) ) add( 'lost', el, text, rect, { by: 'the window' } ); }
          else if ( by.r - by.l > 4 && ! ( by.sx && by.b - by.t < 90 ) ) add( 'lost', el, text, rect, { by: keyOf( by.e ) } );
        // lost below: a whole line under the edge of a box that does not scroll
        } else if ( Math.min( row.r, c.r ) - Math.max( row.l, c.l ) > 0.5 ) {
          const by = c.chain.find( ( q ) => q.y && ( ib <= q.t + 0.5 || it >= q.b - 0.5 ) );
          if ( by && ! /auto|scroll/.test( cs( by.e ).overflowY ) && by.b - by.t > 4 && ! by.e.closest( '#stage, .np-page, .np-paper' ) && ! el.closest( '.nb-leaf, #np-bg' ) ) add( 'lost', el, text, rect, { by: keyOf( by.e ) + ' (height)' } );
        }
        continue;
      }
      const L = { el, text, l: row.l, t: it, r: row.r, b: ib, v, rows: rows.length };
      lines.push( L );
      const rect = { left: row.l, top: row.t, right: row.r, bottom: row.b };
      // cut sideways
      if ( c.l - row.l > TOL || row.r - c.r > TOL ) {
        const by = c.chain.find( ( q ) => q.x && ( q.l - row.l > TOL || row.r - q.r > TOL ) );
        if ( ! by ) add( 'cut', el, text, rect, { by: 'the window', px: rnd( Math.max( c.l - row.l, row.r - c.r ) ) } );
        else if ( by.sx ) add( 'hscroll', el, text, rect, { by: keyOf( by.e ), px: rnd( Math.max( by.l - row.l, row.r - by.r ) ) } );
        else add( 'cut', el, text, rect, { by: keyOf( by.e ), px: rnd( Math.max( by.l - row.l, row.r - by.r ) ) } );
      }
      // cut from above or below by a box that does not scroll
      if ( c.t - it > 1 || ib - c.b > 1 ) {
        const by = c.chain.find( ( q ) => q.y && ( q.t - it > 1 || ib - q.b > 1 ) );
        if ( ! by ) add( 'cut', el, text, rect, { by: 'the window (below or above)', px: rnd( Math.max( c.t - it, ib - c.b ) ) } );
        // (what a list has scrolled to its own edge is no fault, also where a box round the list ends a fraction before it)
        else if ( ! by.sy && ! /auto|scroll/.test( cs( by.e ).overflowY ) && ! c.chain.some( ( q ) => q.sy && ( ib > q.b - 2 || it < q.t + 2 ) ) ) add( 'cut', el, text, rect, { by: keyOf( by.e ) + ' (height)', px: rnd( Math.max( by.t - it, ib - by.b ) ) } );
      }
      // its own painted box, and the control it belongs to
      let F = null;
      for ( let x = el; x && x !== document.body; x = x.parentElement ) if ( painted( x ) ) { F = x; break; }
      if ( F ) {
        const f = R( F );
        const out = Math.max( f.left - v.l, v.r - f.right, f.top - v.t, v.b - f.bottom );
        if ( out > TOL ) add( 'spill', el, text, rect, { with: keyOf( F ), px: rnd( out ), box2: boxOf( f ) } );
        else {
          // (a box that is only a line at one side, as a list's bracket, has no other side to touch)
          const line = painted( F ) === 'border', drawn = ( side ) => ! line || parseFloat( cs( F )[ 'border' + side + 'Width' ] ) >= 0.5;
          const gap = Math.min( drawn( 'Left' ) ? row.l - f.left : Infinity, drawn( 'Right' ) ? f.right - row.r : Infinity ), rad = parseFloat( cs( F ).borderTopLeftRadius ) || 0;
          if ( gap < 2 && ( rad >= 4 || F.matches( CONTROLS ) ) && f.width < 420 ) add( 'tight', el, text, rect, { with: keyOf( F ), px: rnd( gap ) } );
        }
      }
      const C = el.closest( CONTROLS );
      if ( C && C !== F ) {
        const f = R( C );
        const out = Math.max( f.left - v.l, v.r - f.right, f.top - v.t, v.b - f.bottom );
        if ( out > TOL ) add( 'spill-ctl', el, text, rect, { with: keyOf( C ), px: rnd( out ), box2: boxOf( f ) } );
      }
    }
    // a word broken inside: its letters stand on two lines ("Tran" / "g 3D")
    if ( rows.length > 1 || s.overflowWrap === 'anywhere' || s.wordBreak !== 'normal' ) {
      const raw = n.textContent, words = /[\p{L}\p{M}\p{N}]{2,}/gu; let m, tries = 0;
      while ( ( m = words.exec( raw ) ) && tries ++ < 400 ) {
        if ( s.hyphens === 'auto' && m[ 0 ].length >= 12 ) continue; // a long word divided with its hyphen is proper setting
        range.setStart( n, m.index ); range.setEnd( n, m.index + m[ 0 ].length );
        const q = [ ...range.getClientRects() ].filter( ( r ) => r.width > 0.5 && r.height > 0.5 );
        if ( q.length > 1 && q.some( ( r ) => Math.abs( r.top - q[ 0 ].top ) > 3 ) ) {
          const r = q[ 0 ]; if ( r.bottom < c.t || r.top > c.b ) continue;
          add( 'broken-word', el, m[ 0 ], { left: r.left, top: r.top, right: r.right, bottom: r.bottom }, { hyphen: s.hyphens } ); break;
        }
      }
    }
    // shortened with an ellipsis, or lines hidden by a clamp
    for ( let x = el, i = 0; x && x !== document.body && i < 3; x = x.parentElement, i ++ ) {
      const q = cs( x );
      if ( q.textOverflow === 'ellipsis' && q.overflowX !== 'visible' && x.scrollWidth > x.clientWidth + 0.5 ) { add( 'ellipsis', x, text, R( x ), { px: x.scrollWidth - x.clientWidth } ); break; }
      if ( q.webkitLineClamp && q.webkitLineClamp !== 'none' && x.scrollHeight > x.clientHeight + 1 ) { add( 'ellipsis', x, text, R( x ), { clamp: q.webkitLineClamp, px: x.scrollHeight - x.clientHeight } ); break; }
    }
  }
  // placeholders and values of text fields
  for ( const e of document.querySelectorAll( 'input:not([type=range]):not([type=checkbox]):not([type=radio]):not([type=file]), textarea' ) ) {
    if ( ! shown( e ) ) continue;
    const text = e.value || e.placeholder; if ( ! text ) continue;
    const s = cs( e ), g = document.createElement( 'canvas' ).getContext( '2d' ); g.font = s.font;
    // (an input's clientWidth is without its padding in this browser: measured from its own box instead)
    const room = R( e ).width - parseFloat( s.borderLeftWidth ) - parseFloat( s.borderRightWidth ) - parseFloat( s.paddingLeft ) - parseFloat( s.paddingRight ), w = g.measureText( text ).width;
    if ( e.tagName === 'INPUT' && w > room + 1 && ! e.value ) add( 'cut', e, text, R( e ), { by: 'its own field (placeholder)', px: rnd( w - room ) } );
  }

  // ---- 2. two texts over each other; a text partly under another box
  const related = ( a, b ) => a === b || a.contains( b ) || b.contains( a );
  const opaque = ( e ) => { const s = cs( e ); return alpha( s.backgroundColor ) > 0.5 || s.backgroundImage !== 'none'; };
  const lca = ( a, b ) => { for ( let x = a; x; x = x.parentElement ) if ( x.contains( b ) ) return x; return document.body; };
  const between = ( e, stop ) => { for ( let x = e; x && x !== stop; x = x.parentElement ) if ( opaque( x ) ) return x; return null; };
  lines.sort( ( a, b ) => a.v.t - b.v.t );
  for ( let i = 0; i < lines.length; i ++ ) {
    const A = lines[ i ];
    for ( let j = i + 1; j < lines.length; j ++ ) {
      const B = lines[ j ];
      if ( B.v.t >= A.v.b - 1 ) break;
      if ( related( A.el, B.el ) ) continue;
      const w = Math.min( A.v.r, B.v.r ) - Math.max( A.v.l, B.v.l ), h = Math.min( A.v.b, B.v.b ) - Math.max( A.v.t, B.v.t );
      if ( w <= 1.5 || h <= 1.5 ) continue;
      const top = lca( A.el, B.el );
      if ( between( A.el, top ) || between( B.el, top ) ) continue; // one lies on a panel of its own: judged as "covered" below
      add( 'overlap', A.el, A.text, { left: A.l, top: A.t, right: A.r, bottom: A.b }, { with: keyOf( B.el ), text2: B.text.slice( 0, 50 ), px: rnd( Math.min( w, h ) ) } );
    }
  }
  let coveredAll = 0;
  for ( const A of lines ) {
    if ( cs( A.el ).pointerEvents === 'none' || A.el.closest( '[inert]' ) ) continue;
    if ( A.v.b - A.v.t < 0.5 * ( A.b - A.t ) ) continue; // (a line scrolled mostly out of its list)
    const v = A.v, mx = ( v.l + v.r ) / 2, my = ( v.t + v.b ) / 2, dx = Math.min( 2, ( v.r - v.l ) / 4 ), dy = Math.min( 1.5, ( v.b - v.t ) / 4 );
    const pts = [ [ mx, my ], [ v.l + dx, my ], [ v.r - dx, my ], [ v.l + dx, v.t + dy ], [ v.r - dx, v.t + dy ], [ v.l + dx, v.b - dy ], [ v.r - dx, v.b - dy ] ];
    let off = 0, who = null;
    for ( const [ x, y ] of pts ) {
      if ( x < 0 || y < 0 || x >= W || y >= H ) continue;
      const top = document.elementFromPoint( x, y );
      if ( top && ! related( top, A.el ) ) { off ++; who = who || top; }
    }
    if ( ! off ) continue;
    const rect = { left: A.l, top: A.t, right: A.r, bottom: A.b };
    if ( off === pts.length ) { coveredAll ++; if ( A.el.closest( POPUPS ) && ! who.closest( POPUPS ) ) add( 'popup-hidden', A.el, A.text, rect, { with: keyOf( who ) } ); continue; }
    if ( who.closest( POPUPS ) ) continue; // a menu's edge over the page behind it
    if ( ! between( who, lca( who, A.el ) ) ) continue; // a clear box (a row's whole-width tap area): nothing is hidden
    { let sticky = false; for ( let x = who, top = lca( who, A.el ); x && x !== top; x = x.parentElement ) if ( cs( x ).position === 'sticky' ) sticky = true; if ( sticky ) continue; } // a list scrolled under its own header
    add( 'covered', A.el, A.text, rect, { with: keyOf( who ), share: off + ' of ' + pts.length } );
  }

  // texts that take no taps (elementFromPoint looks through them): one partly under another box, in the order they are drawn
  const mute = lines.filter( ( A ) => cs( A.el ).pointerEvents === 'none' && ! A.el.closest( '[inert], #landmark-labels' ) && A.v.b - A.v.t >= 0.5 * ( A.b - A.t ) );
  if ( mute.length ) {
    const all = document.createElement( 'style' );
    all.textContent = '* { pointer-events: auto !important }';
    document.head.append( all );
    for ( const A of mute ) {
      const v = A.v, my = ( v.t + v.b ) / 2, pts = [ [ ( v.l + v.r ) / 2, my ], [ v.l + 2, my ], [ v.r - 2, my ], [ v.l + 2, v.t + 1.5 ], [ v.r - 2, v.b - 1.5 ] ].filter( ( [ x, y ] ) => x >= 0 && y >= 0 && x < W && y < H );
      let off = 0, who = null;
      for ( const [ x, y ] of pts ) {
        for ( const e of document.elementsFromPoint( x, y ) ) { if ( related( e, A.el ) ) break; if ( opaque( e ) ) { off ++; who = who || e; break; } }
      }
      if ( ! off || off === pts.length || who.closest( POPUPS ) ) continue;
      add( 'covered', A.el, A.text, { left: A.l, top: A.t, right: A.r, bottom: A.b }, { with: keyOf( who ), share: off + ' of ' + pts.length } );
    }
    all.remove();
  }

  // the names on the model (they take no taps, so the test above skips them): one partly under a panel
  const PANELS = [ '#parts-drawer', '#card', '#rail', '#my-notes', '#review-panel', '#views .views-six', '#views .reset', '#spread-amount', '#rest-pale', '#topbar .layer-bar-chip', '#topbar #stage-search', '#topbar #parts-tab', '#hint', '#notice', '#btn-putback' ];
  const panels = PANELS.flatMap( ( q ) => [ ...document.querySelectorAll( q ) ] ).filter( shown );
  for ( const n of document.querySelectorAll( '#landmark-labels .lm-label.on' ) ) {
    if ( ! shown( n ) ) continue;
    const pill = n.querySelector( 'span' ) || n, r = pill.getBoundingClientRect();
    for ( const p of panels ) {
      const q = R( p ), w = Math.min( r.right, q.right ) - Math.max( r.left, q.left ), h = Math.min( r.bottom, q.bottom ) - Math.max( r.top, q.top );
      if ( innerWidth < 600 && q.width >= innerWidth - 1 && w >= r.width - 0.5 && h >= r.height - 0.5 ) break; // (a phone's page over the whole stage: nothing of the name shows)
      if ( w > 1 && h > 1 ) { add( 'label-under', n, pill.textContent, r, { with: keyOf( p ), px: rnd( Math.min( w, h ) ), box2: boxOf( q ) } ); break; }
    }
  }

  // ---- 3. painted boxes: siblings that overlap, boxes that stick out of their box, uneven highlights
  const boxes = [];
  for ( const e of document.body.querySelectorAll( '*' ) ) {
    if ( e.closest( 'svg, canvas, #selftest' ) || /^(SCRIPT|STYLE|TEMPLATE|BR|WBR|OPTION)$/.test( e.tagName ) ) continue;
    if ( ! shown( e ) || ! painted( e ) ) continue;
    const r = R( e ), c = clipOf( containing( e ) );
    const v = { l: Math.max( r.left, c.l ), t: Math.max( r.top, c.t ), r: Math.min( r.right, c.r ), b: Math.min( r.bottom, c.b ) };
    if ( v.r - v.l < 3 || v.b - v.t < 3 ) continue;
    boxes.push( { e, r, v } );
  }
  // does one box show on the other? Not where a page lies over both or between them: a phone's list over the whole stage, the
  // Study page over the card. (What takes no taps cannot be asked for: it counts as seen.)
  const meets = ( a, b, l, t, r, u ) => {
    if ( cs( a ).pointerEvents === 'none' || cs( b ).pointerEvents === 'none' ) return true;
    let page = false;
    for ( const [ i, j ] of [ [ 0.5, 0.5 ], [ 0.1, 0.1 ], [ 0.9, 0.1 ], [ 0.1, 0.9 ], [ 0.9, 0.9 ] ] ) {
      let first = null;
      for ( const e of document.elementsFromPoint( l + ( r - l ) * i, t + ( u - t ) * j ) ) {
        const own = a.contains( e ) ? a : b.contains( e ) ? b : null;
        if ( own ) { if ( first && own !== first ) return true; first = own; }
        else if ( e.contains( a ) || e.contains( b ) ) break;
        else if ( opaque( e ) ) { page = true; break; }
      }
    }
    return ! page;
  };
  const byParent = new Map();
  for ( const b of boxes ) { const p = b.e.parentElement; if ( ! byParent.has( p ) ) byParent.set( p, [] ); byParent.get( p ).push( b ); }
  const label = ( e ) => ( e.innerText || e.getAttribute( 'aria-label' ) || '' ).replace( /\s+/g, ' ' ).trim();
  for ( const [ p, kids ] of byParent ) {
    for ( let i = 0; i < kids.length; i ++ ) for ( let j = i + 1; j < kids.length; j ++ ) {
      const A = kids[ i ], B = kids[ j ];
      if ( A.e.matches( POPUPS ) || B.e.matches( POPUPS ) || A.e.closest( '#landmark-labels' ) ) continue;
      const w = Math.min( A.v.r, B.v.r ) - Math.max( A.v.l, B.v.l ), h = Math.min( A.v.b, B.v.b ) - Math.max( A.v.t, B.v.t );
      if ( w <= 1.5 || h <= 1.5 ) continue;
      if ( cs( A.e ).position === 'sticky' || cs( B.e ).position === 'sticky' ) continue; // a body scrolled under its own fixed head
      const inside = ( a, b ) => a.l >= b.l - 1 && a.r <= b.r + 1 && a.t >= b.t - 1 && a.b <= b.b + 1;
      if ( inside( A.v, B.v ) || inside( B.v, A.v ) ) continue; // a whole page or layer over another: not a collision
      if ( ! meets( A.e, B.e, Math.max( A.v.l, B.v.l ), Math.max( A.v.t, B.v.t ), Math.min( A.v.r, B.v.r ), Math.min( A.v.b, B.v.b ) ) ) continue;
      add( 'box-overlap', A.e, label( A.e ), A.r, { with: keyOf( B.e ), text2: label( B.e ).slice( 0, 40 ), px: rnd( Math.min( w, h ) ), box2: boxOf( B.r ) } );
    }
  }
  // what stands on the stage side by side
  const stage = [ '#card', '#rest-pale', '#spread-amount', '#views .views-six', '#views .reset', '#update-banner', '#btn-putback', '#parts-tab', '#stage-search' ].map( ( q ) => document.querySelector( q ) ).filter( ( e ) => e && shown( e ) );
  for ( let i = 0; i < stage.length; i ++ ) for ( let j = i + 1; j < stage.length; j ++ ) {
    const a = R( stage[ i ] ), b = R( stage[ j ] ), l = Math.max( a.left, b.left ), r = Math.min( a.right, b.right ), t = Math.max( a.top, b.top ), u = Math.min( a.bottom, b.bottom );
    if ( r - l > 1 && u - t > 1 && meets( stage[ i ], stage[ j ], l, t, r, u ) ) add( 'stage-over', stage[ i ], label( stage[ i ] ), a, { with: keyOf( stage[ j ] ), px: rnd( Math.min( r - l, u - t ) ), box2: boxOf( b ) } );
  }
  for ( const b of boxes ) {
    if ( b.e.closest( POPUPS ) === b.e ) continue;
    let F = null;
    for ( let x = b.e.parentElement; x && x !== document.body; x = x.parentElement ) if ( painted( x ) ) { F = x; break; }
    if ( ! F ) continue;
    const f = R( F ), out = Math.max( f.left - b.v.l, b.v.r - f.right, f.top - b.v.t, b.v.b - f.bottom );
    if ( out > 1.5 && b.e.id !== 'np-text-row' && b.e.id !== 'layers-on' ) add( 'box-spill', b.e, label( b.e ), b.r, { with: keyOf( F ), px: rnd( out ), box2: boxOf( f ) } );
    if ( b.e.matches( CHOSEN ) && F.id !== 'card-tabs' && ! F.classList.contains( 'dash-nav' ) && f.height < 90 && b.r.height < 90 && painted( b.e ) === 'fill' ) {
      const up = b.r.top - f.top - F.clientTop, down = f.bottom - b.r.bottom - ( f.height - F.clientHeight - F.clientTop );
      if ( up >= 0 && down >= 0 && Math.abs( up - down ) > 1.5 ) add( 'uneven', b.e, label( b.e ), b.r, { with: keyOf( F ), up: rnd( up ), down: rnd( down ) } );
      // (a switch: two or more choices side by side straight in the track, filling it; its ends as far from the edge as its
      // top. A bar across the window or a toolbar with room at its ends is no switch)
      const row = b.e.parentElement === F ? [ ...F.children ].filter( ( x ) => shown( x ) && x.matches( CONTROLS ) ) : [];
      if ( row.length > 1 && row.every( ( x ) => Math.abs( R( x ).top - b.r.top ) < 2 ) && F.scrollWidth <= F.clientWidth + 1 ) {
        const ls = row.map( ( x ) => R( x ) ), first = Math.min( ...ls.map( ( r ) => r.left ) ), last = Math.max( ...ls.map( ( r ) => r.right ) );
        const ends = [], isSwitch = f.width < W - 2 && f.width - ( last - first ) <= 24;
        if ( isSwitch && Math.abs( b.r.left - first ) < 1 ) ends.push( b.r.left - f.left - F.clientLeft );
        if ( isSwitch && Math.abs( b.r.right - last ) < 1 ) ends.push( f.right - b.r.right - ( f.width - F.clientWidth - F.clientLeft ) );
        const off = ends.find( ( g ) => Math.abs( g - up ) > 1.5 );
        if ( up >= 0 && off !== undefined ) add( 'uneven', b.e, label( b.e ), b.r, { with: keyOf( F ), up: rnd( up ), end: rnd( off ) } );
      }
    }
  }

  // ---- 4. buttons, the ones without words too: drawn over each other, partly under a panel, or their words run together
  const drawn = []; // { e, v: what of the button is drawn: its own shape, or its pictures and words }
  for ( const e of document.querySelectorAll( 'button, a[href], input, textarea, [role="tab"], [role="button"], [role="switch"]' ) ) {
    if ( ! shown( e ) || e.closest( '[inert], [aria-hidden="true"], #landmark-labels, #selftest' ) ) continue;
    const c = clipOf( containing( e ) );
    let v = null, words = false;
    const grow = ( l, t, r, b ) => {
      l = Math.max( l, c.l ); t = Math.max( t, c.t ); r = Math.min( r, c.r ); b = Math.min( b, c.b );
      if ( r - l > 1 && b - t > 1 ) v = v ? { l: Math.min( v.l, l ), t: Math.min( v.t, t ), r: Math.max( v.r, r ), b: Math.max( v.b, b ) } : { l, t, r, b };
    };
    for ( const L of lines ) if ( e.contains( L.el ) ) { words = true; grow( L.v.l, L.v.t, L.v.r, L.v.b ); }
    const own = painted( e );
    if ( own ) { const r = R( e ); grow( r.left, r.top, r.right, r.bottom ); }
    // (a picture is drawn a little smaller than its box)
    else for ( const p of e.querySelectorAll( 'svg, img, canvas' ) ) if ( shown( p ) ) { const r = p.getBoundingClientRect(), dx = r.width * 0.12, dy = r.height * 0.12; grow( r.left + dx, r.top + dy, r.right - dx, r.bottom - dy ); }
    if ( v ) drawn.push( { e, v, own, words } );
    // cut at a side by a box that is no scrolling row or list (its words are looked at above; here its shape or its picture)
    if ( v && ! e.closest( '.np-page, .np-paper, .nb-leaf' ) ) {
      const pic = own ? null : e.querySelector( 'svg, img, canvas' ), r = own ? R( e ) : pic && pic.getBoundingClientRect();
      if ( r && r.width > 6 && r.height > 6 ) {
        // (from the inside out, each way only as far as the first box that scrolls that way: a row there is scrolled in and out)
        let inX = true, inY = true, by = null;
        for ( const q of c.chain ) {
          if ( /auto|scroll/.test( cs( q.e ).overflowX ) ) inX = false;
          if ( /auto|scroll/.test( cs( q.e ).overflowY ) ) inY = false;
          if ( ! by && ( ( inX && q.x && ( q.l - r.left > 1.5 || r.right - q.r > 1.5 ) ) || ( inY && q.y && ( q.t - r.top > 1.5 || r.bottom - q.b > 1.5 ) ) ) ) by = q;
        }
        const win = ! by && ( ( inX && ( r.left < - 1.5 || r.right > W + 1.5 ) ) || ( inY && ( r.top < - 1.5 || r.bottom > H + 1.5 ) ) );
        if ( by || win ) add( 'button-cut', e, label( e ) || e.getAttribute( 'aria-label' ) || e.id, r, { by: by ? keyOf( by.e ) : 'the window' } );
      }
    }
  }
  drawn.sort( ( a, b ) => a.v.t - b.v.t );
  const named = ( e ) => label( e ) || e.getAttribute( 'aria-label' ) || e.id;
  const side = ( v ) => ( { left: v.l, top: v.t, right: v.r, bottom: v.b } );
  for ( let i = 0; i < drawn.length; i ++ ) {
    const A = drawn[ i ];
    for ( let j = i + 1; j < drawn.length; j ++ ) {
      const B = drawn[ j ];
      if ( B.v.t >= A.v.b - 1 ) break;
      if ( related( A.e, B.e ) || A.e.closest( POPUPS ) !== B.e.closest( POPUPS ) ) continue;
      const w = Math.min( A.v.r, B.v.r ) - Math.max( A.v.l, B.v.l ), h = Math.min( A.v.b, B.v.b ) - Math.max( A.v.t, B.v.t );
      if ( w <= 1.5 || h <= 1.5 ) continue;
      const top = lca( A.e, B.e );
      if ( between( A.e.parentElement, top ) || between( B.e.parentElement, top ) ) continue; // one lies on a panel of its own
      if ( [ A.e, B.e ].some( ( e ) => { for ( let x = e; x && x !== top; x = x.parentElement ) if ( cs( x ).position === 'sticky' ) return true; return false; } ) ) continue; // a list scrolled under its own header
      add( 'button-over', A.e, named( A.e ), side( A.v ), { with: keyOf( B.e ), text2: named( B.e ).slice( 0, 40 ), px: rnd( Math.min( w, h ) ), box2: boxOf( side( B.v ) ) } );
    }
    // the middle of a button is its own (a point in its middle, and one a quarter up and down)
    if ( cs( A.e ).pointerEvents !== 'none' ) for ( const k of [ 0.5, 0.25, 0.75 ] ) {
      const x = ( A.v.l + A.v.r ) / 2, y = A.v.t + ( A.v.b - A.v.t ) * k;
      const top = x >= 0 && y >= 0 && x < W && y < H ? document.elementFromPoint( x, y ) : null, C = top && top.closest( CONTROLS );
      if ( ! C || related( C, A.e ) || between( top, lca( top, A.e ) ) ) continue;
      add( 'tap-taken', A.e, named( A.e ), side( A.v ), { with: keyOf( C ), text2: named( C ).slice( 0, 40 ), at: k } );
      break;
    }
    // a picture button partly under a panel (the words' own test is above)
    if ( A.words || A.e.closest( POPUPS ) || cs( A.e ).pointerEvents === 'none' || A.v.b - A.v.t < 4 ) continue; // (4 px: a sliver at a list's edge)
    const v = A.v, mx = ( v.l + v.r ) / 2, my = ( v.t + v.b ) / 2;
    let off = 0, who = null;
    const pts = [ [ mx, my ], [ v.l + 2, my ], [ v.r - 2, my ], [ mx, v.t + 2 ], [ mx, v.b - 2 ] ].filter( ( [ x, y ] ) => x >= 0 && y >= 0 && x < W && y < H );
    for ( const [ x, y ] of pts ) { const top = document.elementFromPoint( x, y ); if ( top && ! related( top, A.e ) ) { off ++; who = who || top; } }
    if ( ! off || off === pts.length || who.closest( POPUPS ) || ! between( who, lca( who, A.e ) ) ) continue;
    { let sticky = false; for ( let x = who, top = lca( who, A.e ); x && x !== top; x = x.parentElement ) if ( cs( x ).position === 'sticky' ) sticky = true; if ( sticky ) continue; }
    add( 'covered', A.e, named( A.e ), side( v ), { with: keyOf( who ), share: off + ' of ' + pts.length } );
  }
  for ( let i = 0; i < lines.length; i ++ ) {
    const A = lines[ i ], CA = A.el.closest( CONTROLS );
    if ( ! CA || painted( CA ) ) continue;
    for ( let j = i + 1; j < lines.length; j ++ ) {
      const B = lines[ j ];
      if ( B.v.t - A.v.t > 3 ) break;
      const CB = B.el.closest( CONTROLS );
      if ( ! CB || CB === CA || CB.parentElement !== CA.parentElement || painted( CB ) ) continue;
      const gap = Math.max( B.l - A.r, A.l - B.r );
      if ( gap > - 1 && gap < 5 ) add( 'run-on', A.el, A.text, { left: A.l, top: A.t, right: A.r, bottom: A.b }, { with: keyOf( CB ), text2: B.text.slice( 0, 40 ), px: rnd( gap ) } );
    }
  }

  // ---- 5. the lines of every control's label (Vietnamese is compared with English outside)
  const count = {};
  const byCtl = new Map();
  // (one that is scrolled partly out of its list is left out: how many of its lines show says nothing about its words)
  for ( const L of lines ) { const C = L.el.closest( LABELLED ); if ( ! C || partly.has( C ) ) continue; if ( ! byCtl.has( C ) ) byCtl.set( C, [] ); byCtl.get( C ).push( L ); }
  for ( const [ C, ls ] of byCtl ) {
    ls.sort( ( a, b ) => a.t - b.t );
    let rows = 0, bottom = - 1e9;
    for ( const L of ls ) { if ( L.t >= bottom - 2 ) rows ++; bottom = Math.max( bottom, L.b ); }
    const r = R( C );
    count[ keyOf( C ) ] = { n: rows, text: label( C ).slice( 0, 60 ), w: Math.round( r.width ), h: Math.round( r.height ), box: boxOf( r ) };
  }
  return { issues, count, texts, lines: lines.length, hidden, coveredAll, boxes: boxes.length, window: [ W, H ], pageWide: document.documentElement.scrollWidth > W + 1 ? document.documentElement.scrollWidth : 0 };
}
