// The flows a student goes through on an iPad, each run in a fresh tab (empty storage) in portrait
// and in landscape. A check records what it saw with t.ok(); any failure fails the release gate.
import * as L from './lib.mjs';

const SECTION = '?section=lower_limb'; // the region with every feature (cards, notes, review, exam)
const rx = ( vi, en ) => new RegExp( vi + '|' + en, 'i' );

// the part of the screen where the model is free (not under the card or the review panel)
async function freeBox( page ) {
  const vp = page.viewportSize();
  let box = { x: 50, y: 70, width: vp.width - 50, height: vp.height - 70 };
  for ( const sel of [ '#card', '#review-panel' ] ) {
    const el = await L.visible( page, sel );
    if ( ! el ) continue;
    const r = await el.boundingBox();
    if ( ! r ) continue;
    if ( r.y > vp.height * 0.3 ) box.height = Math.min( box.height, r.y - box.y - 4 ); // a bottom sheet
    else if ( r.x > vp.width * 0.3 ) box.width = Math.min( box.width, r.x - box.x - 4 ); // a side panel
  }
  return box;
}

async function tapBone( t ) {
  const pt = await L.bonePoint( t.page, await freeBox( t.page ) );
  t.ok( !! pt, 'the model is drawn (bone found on screen)' );
  if ( ! pt ) return false;
  await t.page.touchscreen.tap( pt.x, pt.y );
  await t.page.waitForTimeout( 1500 );
  return true;
}

async function cardShown( page ) {
  return page.evaluate( () => { const c = document.getElementById( 'card' ); if ( ! c ) return false; const r = c.getBoundingClientRect(), s = getComputedStyle( c ); return r.height > 40 && r.bottom > 0 && r.top < innerHeight && s.visibility !== 'hidden' && s.display !== 'none' && ! c.hidden; } );
}

async function openNotePage( t, kind ) {
  const p = t.page;
  if ( ! await tapBone( t ) ) return false;
  await L.dismissHints( p );
  await p.tap( '#card-tab-notes' ); await p.waitForTimeout( 700 );
  await p.tap( '#note-page-add' ); await p.waitForTimeout( 700 );
  await p.locator( '.note-bg-row', { hasText: kind } ).first().tap();
  await p.waitForTimeout( 1500 );
  return true;
}

export const CHECKS = [
  {
    id: 'boot', title: 'App opens, model drawn, no errors',
    async run( t ) {
      t.ok( await t.page.locator( 'canvas' ).count() > 0, '3D canvas present' );
      t.ok( !! await L.bonePoint( t.page ), 'model visible on screen' );
      await t.shot( 'opened' );
    },
  },
  {
    id: 'view3d', title: '3D view: drag turns it, flick glides then rests, view buttons',
    async run( t ) {
      const p = t.page, vp = p.viewportSize();
      await L.dismissHints( p );
      const cx = vp.width / 2, cy = vp.height * 0.45;
      const a = await L.shot( p );
      await L.slowDrag( p, [ cx - 120, cy ], [ cx + 120, cy ] );
      await p.waitForTimeout( 2500 );
      const b = await L.shot( p );
      t.ok( await L.diff( p, a, b ) > 0.01, 'one-finger drag turns the model' );
      const held = await L.turnDuring( p, 1200 ); // after a drag that stops before lifting: almost still
      // a software-drawn page (no GPU) is slow, so a flick can reach it too late to count as one:
      // up to three tries, as a finger would try again
      let glide = null;
      for ( let i = 0; i < 3 && ! ( glide > 5 ); i ++ ) { // a fast iPad glides tens of degrees; the slow cloud browser a few
        await L.flick( p, [ cx + 200, cy ], [ cx - 200, cy ] );
        glide = await L.turnDuring( p, 1500 );
        if ( ! ( glide > 5 ) ) await p.waitForTimeout( 1500 );
        if ( glide > 1 && glide > 3 * ( held || 0 ) ) break;
      }
      t.ok( glide !== null && glide > 1 && glide > 3 * ( held || 0 ), 'after a flick the model keeps turning, then slows (' + ( glide ?? 0 ).toFixed( 1 ) + ' deg after lifting; ' + ( held ?? 0 ).toFixed( 1 ) + ' after a held drag)', null, 'momentum' );
      await p.waitForTimeout( 2500 );
      const d0 = await L.shot( p ); await p.waitForTimeout( 500 ); const d1 = await L.shot( p );
      t.ok( await L.diff( p, d0, d1 ) < 0.001, 'the glide comes to rest (no endless redraw)' );
      const btn = p.locator( '#views button' ).first();
      await btn.tap(); await p.waitForTimeout( 2000 );
      const e = await L.shot( p );
      t.ok( await L.diff( p, d1, e ) > 0.01, 'a view button (' + ( await btn.textContent() ).trim() + ') turns the model' );
      await t.shot( 'after-view-button' );
    },
  },
  {
    id: 'card', title: 'Tap a part: its card opens, every tab opens, card closes',
    async run( t ) {
      const p = t.page;
      if ( ! await tapBone( t ) ) return;
      await L.dismissHints( p );
      t.ok( await cardShown( p ), 'card opens on a tap' );
      t.ok( ( await p.textContent( '#card-name' ) || '' ).trim().length > 1, 'card shows the part name' );
      const tabs = p.locator( '[id^=card-tab-]' );
      const n = await tabs.count();
      t.ok( n >= 2, 'card has tabs (' + n + ')' );
      for ( let i = 0; i < n; i ++ ) {
        const tab = tabs.nth( i );
        if ( ! await tab.isVisible() ) continue;
        const name = ( await tab.textContent() ).trim();
        await tab.tap(); await p.waitForTimeout( 700 );
        t.ok( ( await p.innerText( '#card-body' ) ).trim().length > 0, 'tab "' + name + '" shows something' );
        if ( i === 1 ) await t.shot( 'card-tab-' + ( i + 1 ) );
      }
      await p.tap( '#card-close' ); await p.waitForTimeout( 800 );
      t.ok( ! await cardShown( p ), 'X closes the card' );
    },
  },
  {
    id: 'notes', title: 'Notes: new page saved at once, finger drawing, sticky note, scrolling, all kept after reload',
    async run( t ) {
      const p = t.page;
      if ( ! await openNotePage( t, rx( 'kẻ dòng', 'lined' ) ) ) return;
      let st = await L.notesStore( p );
      const pg = st.pages.find( ( x ) => ! x.deleted );
      t.ok( !! pg, 'a new page is saved the moment it opens, before anything is written', JSON.stringify( st.pages ) );
      // draw with a finger (turn the finger button on if it is off)
      const finger = await L.visible( p, '#np-finger' );
      t.ok( !! finger, '"Draw with finger" is on the toolbar' );
      if ( finger && await finger.getAttribute( 'aria-pressed' ) !== 'true' ) { await finger.tap(); await p.waitForTimeout( 300 ); }
      const vp = p.viewportSize(), x0 = vp.width * 0.38, x1 = vp.width * 0.62, y0 = vp.height * 0.3, y1 = vp.height * 0.45;
      await L.fingerPath( p, L.line( x0, y0, x1, y1 ) ); await L.fingerPath( p, L.line( x0, y1, x1, y0 ) );
      await p.waitForTimeout( 1500 );
      st = await L.notesStore( p );
      const strokes = st.blobs.filter( ( b ) => b.type === 'stroke' && ! b.deleted ).length;
      t.ok( strokes >= 2, 'finger strokes are saved (' + strokes + ')' );
      await t.shot( 'drawn' );
      // a sticky note
      const add = await L.visible( p, '.np-tool[aria-label="Thêm"], .np-tool[aria-label="Add"], .np-tool[title="Thêm"], .np-tool[title="Add"]' );
      t.ok( !! add, 'the + (add) tool is on the toolbar' );
      if ( add ) {
        await add.tap(); await p.waitForTimeout( 600 );
        const stick = await L.visible( p, '#np-add-sticky' );
        t.ok( !! stick, 'the add menu offers a sticky note' );
        if ( stick ) {
          await stick.tap(); await p.waitForTimeout( 800 );
          const ta = await L.visible( p, '.np-sticky' );
          t.ok( !! ta, 'a sticky note appears on the page' );
          if ( ta ) { await ta.fill( 'kiểm tra' ); await p.waitForTimeout( 300 ); }
          await t.shot( 'sticky' );
          await p.touchscreen.tap( 30, vp.height - 30 ); await p.waitForTimeout( 1500 );
          st = await L.notesStore( p );
          t.ok( st.blobs.some( ( b ) => b.type === 'box' && b.note && ! b.deleted ), 'the sticky note is saved' );
        }
      }
      // the scroll handle (finger drawing on): dragging its knob moves the page
      const thumb = await L.visible( p, '.ink-scroll-thumb' );
      t.ok( !! thumb, 'a scroll handle shows while drawing with a finger' );
      if ( thumb ) {
        const before = await L.shot( p );
        const bb = await thumb.boundingBox();
        await L.fingerPath( p, L.line( bb.x + bb.width / 2, bb.y + bb.height / 2, bb.x + bb.width / 2, bb.y + bb.height / 2 + 250 ), 30, 300 );
        await p.waitForTimeout( 1200 );
        t.ok( await L.diff( p, before, await L.shot( p ) ) > 0.02, 'dragging the scroll handle scrolls the page' );
      }
      // finger drawing off: one finger scrolls the page
      if ( finger ) {
        await finger.tap(); await p.waitForTimeout( 400 );
        const before = await L.shot( p );
        await L.fingerPath( p, L.line( vp.width / 2, vp.height * 0.4, vp.width / 2, vp.height * 0.75 ), 30, 300 );
        await p.waitForTimeout( 1200 );
        t.ok( await L.diff( p, before, await L.shot( p ) ) > 0.02, 'with finger drawing off, one finger scrolls the page' );
        const strokesNow = ( await L.notesStore( p ) ).blobs.filter( ( b ) => b.type === 'stroke' && ! b.deleted ).length;
        t.ok( strokesNow === strokes, 'scrolling does not draw' );
      }
      // leave, reload: everything is still there (notes are never lost)
      const kept = await L.notesStore( p );
      await p.tap( '.np-back' ).catch( () => {} ); await p.waitForTimeout( 800 );
      await p.reload(); await L.waitReady( p );
      const after = await L.notesStore( p );
      const lost = kept.blobs.filter( ( b ) => ! b.deleted && ! after.blobs.some( ( a ) => a.id === b.id && ! a.deleted ) );
      const lostPages = kept.pages.filter( ( x ) => ! x.deleted && ! after.pages.some( ( a ) => a.id === x.id && ! a.deleted ) );
      t.ok( ! lost.length && ! lostPages.length, 'after a reload every page, stroke and sticky note is still there', JSON.stringify( { lost, lostPages } ) );
      const mine = await L.visible( p, '#my-notes-quick' );
      if ( mine ) { await L.dismissHints( p ); await mine.tap(); await p.waitForTimeout( 1500 ); await t.shot( 'my-notes-after-reload' ); }
    },
  },
  {
    id: 'fillin', title: 'Fill-in (label) page: figures made, all pages at once, Show answers',
    async run( t ) {
      const p = t.page;
      if ( ! await openNotePage( t, rx( 'Điền chú thích', 'Fill in|Label' ) ) ) return;
      const go = await L.visible( p, '.lg-go' );
      t.ok( !! go, 'the fill-in chooser has a Create button' );
      if ( ! go ) return;
      await go.tap();
      await p.waitForSelector( '.np-label-fig', { timeout: 90000 } ).catch( () => {} );
      await p.waitForTimeout( 2000 );
      const figs = await p.locator( '.np-label-fig' ).count();
      t.ok( figs >= 1, 'figures are drawn (' + figs + ' on screen)' );
      const sub = ( await p.locator( '.np-label-sub' ).first().textContent().catch( () => '' ) ) || '';
      const m = sub.match( /(\d+)\s*\/\s*(\d+)/ );
      const st = await L.notesStore( p );
      const label = st.pages.filter( ( x ) => ! x.deleted );
      if ( m ) t.ok( label.length >= + m[ 2 ], 'all ' + m[ 2 ] + ' figure pages made at once (' + label.length + ' saved)' );
      t.ok( ! await L.visible( p, 'button:text-matches("Hình tiếp|Next figures", "i")' ), 'no "Next figures" button (pages scroll)' );
      await t.shot( 'label-page' );
      const ans = await L.visible( p, '#np-answers' );
      t.ok( !! ans, 'a Show answers button' );
      if ( ans ) {
        const before = await L.shot( p );
        await ans.tap(); await p.waitForTimeout( 1200 );
        t.ok( await L.diff( p, before, await L.shot( p ) ) > 0.002, 'Show answers writes the answers in' );
        await t.shot( 'label-answers' );
      }
    },
  },
  {
    id: 'review', title: 'Daily review: answer every question to the end, back to the dashboard',
    async run( t ) {
      const p = t.page;
      await L.dismissHints( p );
      await p.tap( '#btn-review' ); await p.waitForTimeout( 1500 );
      const start = await L.visible( p, '#review-start' );
      t.ok( !! start, 'the dashboard offers today\'s review' );
      if ( ! start ) return;
      await start.tap(); await p.waitForTimeout( 1500 );
      let steps = 0, shotTaken = false, finished = false;
      const kinds = new Set();
      for ( ; steps < 120; steps ++ ) {
        await L.dismissHints( p );
        if ( steps > 2 && await L.visible( p, '#review-start, .dash-nav-btn' ) && ! await L.visible( p, '#review-panel .rv-option, #review-panel .rv-check' ) ) { finished = true; break; }
        const did = await L.answerStep( p, await freeBox( p ) );
        if ( ! did ) break;
        kinds.add( did.split( ' ' )[ 0 ] );
        if ( ! shotTaken && steps === 2 ) { await t.shot( 'question' ); shotTaken = true; }
        if ( /Về bảng|dashboard|Back to/i.test( did ) ) { await p.waitForTimeout( 800 ); finished = true; break; }
        await p.waitForTimeout( 450 );
      }
      t.ok( finished, 'the review runs to its end and returns to the dashboard (' + steps + ' taps; ' + [ ...kinds ].join( ', ' ) + ')' );
      t.ok( ! await L.visible( p, 'button:text-matches("Remembered|Not yet|Đã nhớ|Chưa nhớ", "i")' ), 'no "Remembered / Not yet" self-rating' );
      await t.shot( 'review-done' );
    },
  },
  {
    id: 'exam', title: 'Mock exam: part cards stay blocked, hand in, result shown',
    async run( t ) {
      const p = t.page;
      await L.dismissHints( p );
      await p.tap( '#btn-review' ); await p.waitForTimeout( 1500 );
      await p.locator( '.dash-nav-btn' ).nth( 2 ).tap(); await p.waitForTimeout( 600 );
      const untimed = p.locator( '.rv-seg-btn', { hasText: rx( 'Không tính giờ', 'Untimed|No timer' ) } );
      if ( await untimed.count() ) await untimed.first().tap();
      await p.tap( '#exam-start' ); await p.waitForTimeout( 2000 );
      t.ok( !! await L.visible( p, '#exam-finish' ), 'the exam starts (Hand in button showing)' );
      t.ok( ! await cardShown( p ), 'no part card at the start of the exam' );
      // tap the model like a curious student: the card must not open (it would give answers away)
      const pt = await L.bonePoint( p, await freeBox( p ) );
      if ( pt ) { await p.touchscreen.tap( pt.x, pt.y ); await p.waitForTimeout( 1500 ); }
      await L.dismissHints( p );
      const leaked = await cardShown( p );
      t.ok( ! leaked, 'tapping the model during the exam does not open a part card' );
      if ( leaked ) await t.shot( 'card-over-exam' );
      const covered = await p.evaluate( () => [ ...document.querySelectorAll( '#review-panel .rv-option, #review-panel .rv-btn' ) ].filter( ( b ) => b.offsetParent ).map( ( b ) => { const r = b.getBoundingClientRect(); const pr = b.closest( '#review-panel' ).getBoundingClientRect(); let clip = pr; for ( let x = b.parentElement; x && x.id !== 'review-panel'; x = x.parentElement ) if ( /auto|scroll|hidden/.test( getComputedStyle( x ).overflowY ) ) { clip = x.getBoundingClientRect(); break; } const cy = r.y + r.height / 2; if ( cy < clip.top || cy > clip.bottom ) return null; /* scrolled out of its panel, not covered */ const e = document.elementFromPoint( r.x + r.width / 2, r.y + r.height / 2 ); return e && ! b.contains( e ) && ! e.contains( b ) ? b.textContent.trim().slice( 0, 20 ) + ' under ' + e.tagName.toLowerCase() + ( e.id ? '#' + e.id : '' ) + ( e.className ? '.' + String( e.className ).split( ' ' )[ 0 ] : '' ) + ' "' + ( e.textContent || '' ).trim().slice( 0, 40 ) + '"' : null; } ).filter( Boolean ) );
      t.ok( ! covered.length, 'the exam\'s answer buttons are not covered by anything', covered.slice( 0, 3 ).join( ' | ' ) );
      if ( covered.length ) await t.shot( 'answers-covered' );
      for ( let i = 0; i < 12; i ++ ) { if ( ! await L.answerStep( p, await freeBox( p ) ) ) break; await p.waitForTimeout( 400 ); }
      await t.shot( 'exam-question' );
      const fin = await L.visible( p, '#exam-finish' );
      if ( fin ) { await fin.tap(); await p.waitForTimeout( 500 ); const again = await L.visible( p, '#exam-finish' ); if ( again ) await again.tap(); }
      await p.waitForTimeout( 2000 );
      const txt = await p.innerText( '#review-panel' ).catch( () => '' );
      t.ok( /\d+\s*\/\s*\d+|%/.test( txt ) && ! await L.visible( p, '#exam-finish' ), 'handing in shows the result' );
      await t.shot( 'exam-result' );
    },
  },
  {
    id: 'language', title: 'VI/EN switch: English view has no Vietnamese text, and back',
    async run( t ) {
      const p = t.page;
      await L.dismissHints( p );
      await p.locator( '#lang-seg button', { hasText: 'EN' } ).tap(); await p.waitForTimeout( 2000 );
      await L.dismissHints( p );
      t.ok( ( await p.getAttribute( 'html', 'lang' ) ) === 'en', 'page language becomes English' );
      const found = [];
      const scan = async ( where ) => { for ( const s of await L.vietnameseOnScreen( p ) ) found.push( where + ': ' + s ); };
      await scan( 'main view' );
      if ( await tapBone( t ) ) {
        const tabs = p.locator( '[id^=card-tab-]' );
        for ( let i = 0; i < await tabs.count(); i ++ ) { if ( ! await tabs.nth( i ).isVisible() ) continue; const n = ( await tabs.nth( i ).textContent() ).trim(); await tabs.nth( i ).tap(); await p.waitForTimeout( 600 ); await scan( 'card ' + n ); }
        await t.shot( 'english-card' );
        await p.tap( '#card-close' ).catch( () => {} ); await p.waitForTimeout( 500 );
      }
      await p.tap( '#btn-review' ); await p.waitForTimeout( 1500 ); await scan( 'review dashboard' );
      await t.shot( 'english-review' );
      t.ok( ! found.length, 'no Vietnamese words in the English view', found.slice( 0, 15 ).join( ' | ' ) );
      await p.tap( '#review-panel .rv-x' ).catch( () => {} ); await p.waitForTimeout( 500 );
      await p.locator( '#lang-seg button', { hasText: 'VI' } ).tap(); await p.waitForTimeout( 1500 );
      t.ok( ( await p.getAttribute( 'html', 'lang' ) ) === 'vi', 'switching back gives the Vietnamese view' );
      t.ok( /Ôn tập/.test( await p.textContent( '#btn-review' ).catch( () => '' ) || '' ), 'the Review button reads "Ôn tập" again' );
    },
  },
  {
    id: 'regions', title: 'Every region opens with its model and no errors', orientations: [ 'portrait' ],
    async run( t ) {
      const ids = await t.page.evaluate( () => ( window.__skull?.registry?.regions || [] ).filter( ( r ) => r.status === 'ready' ).map( ( r ) => r.id ) );
      t.ok( ids.length > 0, 'the region list is readable (' + ids.join( ', ' ) + ')' );
      for ( const id of ids ) {
        const { ctx, page } = await t.open( '?section=' + id );
        const pt = await L.bonePoint( page );
        t.ok( !! pt, id + ': model visible' );
        t.ok( ! page.problems.length, id + ': no errors', page.problems.slice( 0, 5 ).join( ' | ' ) );
        await t.shot( 'region-' + id, page );
        await ctx.close();
      }
    },
  },
];
