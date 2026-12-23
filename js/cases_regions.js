// The region picker, the "Region" line, the layer buttons and the search in other regions (brief 06
// B4): the same cases in every section. A switch is caught at the address (skullApp.navigate), so the
// page never leaves: the skull's run switches to the lower limb and the lower limb's run back.
import { REGISTRY, SECTIONS } from './sections.js';
import { t, textIn, nameOf, getLang } from './i18n.js';
import { layerOf } from './region_picker.js';

const $ = ( id ) => document.getElementById( id );
const wait = ( ms ) => new Promise( ( resolve ) => setTimeout( resolve, ms ) );
const visible = ( el ) => !! el && el.getClientRects().length > 0 && ! el.closest( '[hidden]' );
const tall = ( el ) => !! el && el.getBoundingClientRect().height >= 44 - 0.5 && el.getBoundingClientRect().width >= 44 - 0.5;

async function until( ready, timeout = 6000 ) {
  const end = performance.now() + timeout;
  while ( ! ready() && performance.now() < end ) await wait( 40 );
  return !! ready();
}

export async function runCases( app, { check, stage, out } ) {
  const { section, viewer, manifest } = app;
  const f = out.regionPicker = { section: section.id };
  const test = ( name, ok, detail ) => check( 'region picker: ' + name, !! ok, detail === undefined ? undefined : JSON.stringify( detail ) );
  stage( 'region picker' );
  // (the region and layer picker, 2026-12-17: the rows are the regions not made of other regions; a joined
  // view is what ticking its regions and layers opens)
  const regions = ( REGISTRY.regions || [] ).filter( ( r ) => r.label && ! ( r.members && r.members.length ) && ! r.mix && r.status !== 'member' && ! r.cut_of );
  const choice = window.SkullMix?.selectionOf( REGISTRY, section.id ) || { regions: [ section.id ], layers: [ 'bone' ] };
  const ready = regions.filter( ( r ) => r.status === 'ready' );
  const coming = regions.filter( ( r ) => r.status !== 'ready' );
  const other = SECTIONS.find( ( s ) => s.id !== section.id && ( ! s.members || s.base ) && ! choice.regions.includes( s.id ) );
  const lang = getLang();
  const button = $( 'section-btn' ), panel = $( 'section-list' );

  // every switch in these cases is caught here (the page stays)
  const went = [];
  const hadNavigate = app.navigate;
  app.navigate = ( url ) => { went.push( url ); };
  const cover = window.__skull?.cover;
  const settle = async ( n ) => { await until( () => went.length >= n, 2000 ); await wait( 60 ); cover?.hide( false ); await wait( 30 ); };
  const close = async () => { if ( app.sectionMenu.isOpen ) app.sectionMenu.close(); await wait( 20 ); };

  try {
    app.setPartsOpen( false );
    await close();

    // 1. the title button opens the picker: every region of the registry, grouped, the current one marked
    button.click();
    await wait( 60 );
    const rows = [ ...panel.querySelectorAll( '.picker-row' ) ];
    const ticked = [ ...panel.querySelectorAll( '.picker-row[aria-checked="true"]' ) ].map( ( r ) => r.dataset.region );
    const shapes = [ ...panel.querySelectorAll( '.picker-svg g[data-region]' ) ];
    const curShape = panel.querySelector( '.picker-svg g.cur' );
    f.open = { rows: rows.map( ( r ) => r.dataset.region ), ticked, shapes: shapes.map( ( g ) => g.dataset.region ),
      groups: [ ...panel.querySelectorAll( '.picker-group' ) ].map( ( g ) => g.textContent ), expanded: button.getAttribute( 'aria-expanded' ),
      small: rows.filter( ( r ) => ! tall( r ) ).map( ( r ) => r.dataset.region ), title: panel.querySelector( '.picker-title' )?.textContent };
    test( 'the title button opens the picker: every region as a row (44 px or more), grouped, the regions shown now ticked (rows and figure shapes), a figure shape for each',
      visible( panel ) && f.open.expanded === 'true' && JSON.stringify( [ ...f.open.rows ].sort() ) === JSON.stringify( regions.map( ( r ) => r.id ).sort() )
      && JSON.stringify( [ ...ticked ].sort() ) === JSON.stringify( [ ...choice.regions ].sort() )
      && choice.regions.every( ( id ) => ! regions.find( ( r ) => r.id === id )?.map || panel.querySelector( `.picker-svg g.cur[data-region="${ id }"]` ) )
      && panel.querySelectorAll( '.picker-svg g.cur' ).length === choice.regions.filter( ( id ) => regions.find( ( r ) => r.id === id )?.map ).length && f.open.small.length === 0
      && regions.every( ( r ) => ! r.map || f.open.shapes.includes( r.id ) )
      && f.open.groups.length === ( REGISTRY.groups || [] ).length && f.open.title === t( 'picker_title' )
      && ready.every( ( r ) => ! panel.querySelector( `.picker-row[data-region="${ r.id }"]` ).classList.contains( 'soon' ) )
      && coming.every( ( r ) => panel.querySelector( `.picker-row[data-region="${ r.id }"]` ).getAttribute( 'aria-disabled' ) === 'true' ), f.open );
    test( 'the picker says the model is a male body', panel.querySelector( '.picker-male' )?.textContent === t( 'picker_male' ) && visible( panel.querySelector( '.picker-male' ) ) );
    test( 'the picker shows one language: every row in the page language',
      regions.every( ( r ) => panel.querySelector( `.picker-row[data-region="${ r.id }"] .picker-name` )?.textContent === r.label[ lang ] ) );

    // 1b. on the figure, a tap on a ready region's shape lands on that region over most of its area
    // (the coming pelvis lies over the top of the legs: the rest of the legs stays the lower limb's)
    const svg = panel.querySelector( '.picker-svg' ), ctm = svg.getScreenCTM();
    f.figureTaps = {};
    for ( const r of ready ) {
      const g = panel.querySelector( `.picker-svg g[data-region="${ r.id }"]` );
      if ( ! g ) continue;
      let inside = 0, own = 0;
      for ( const path of g.querySelectorAll( 'path' ) ) {
        const bb = path.getBBox();
        for ( let i = 1; i < 12; i ++ ) for ( let j = 1; j < 24; j ++ ) {
          const pt = new DOMPoint( bb.x + bb.width * i / 12, bb.y + bb.height * j / 24 );
          if ( ! path.isPointInFill( pt ) ) continue;
          inside ++;
          const sp = pt.matrixTransform( ctm );
          if ( document.elementFromPoint( sp.x, sp.y )?.closest( 'g[data-region]' )?.dataset.region === r.id ) own ++;
        }
      }
      f.figureTaps[ r.id ] = { inside, own };
    }
    test( 'on the figure, each ready region takes the taps on most of its own shape (60 % or more)',
      ready.every( ( r ) => ! r.map || ( f.figureTaps[ r.id ]?.inside > 0 && f.figureTaps[ r.id ].own / f.figureTaps[ r.id ].inside >= 0.6 ) ), f.figureTaps );

    // 2. a coming region does nothing but say so (its row and its shape)
    if ( coming.length ) {
      const c = coming[ 0 ];
      panel.querySelector( `.picker-row[data-region="${ c.id }"]` ).click();
      const hint = panel.querySelector( '.picker-hint' )?.textContent || '';
      panel.querySelector( `.picker-svg g[data-region="${ c.id }"]` )?.dispatchEvent( new MouseEvent( 'click', { bubbles: true } ) );
      await wait( 250 );
      f.coming = { id: c.id, went: went.length, open: app.sectionMenu.isOpen, hint };
      test( 'a coming region does nothing: no switch, the picker stays open and says it is coming',
        went.length === 0 && app.sectionMenu.isOpen && hint.includes( nameOf( c.label ) ) && hint.includes( textIn( 'picker_soon_said', lang ).replace( '{name}', '' ).replace( ':', '' ).trim() ), f.coming );
    } else test( 'a coming region does nothing (none in the registry)', true );

    // 3. "Show" with the choice as it is only closes the picker
    panel.querySelector( '.picker-go' ).click();
    await wait( 200 );
    test( 'the current choice only closes the picker', went.length === 0 && ! app.sectionMenu.isOpen );

    // 4. the other ready region: the row switches to it (the skull's run to the leg, the leg's back)
    if ( other ) {
      button.click();
      await wait( 40 );
      // (the regions shown now unticked, the other one ticked, then "Show")
      for ( const id of choice.regions ) panel.querySelector( `.picker-row[data-region="${ id }"][aria-checked="true"]` )?.click();
      panel.querySelector( `.picker-row[data-region="${ other.id }"]` ).click();
      f.goTarget = panel.querySelector( '.picker-go' ).dataset.target;
      panel.querySelector( '.picker-go' ).click();
      await settle( 1 );
      const u = went[ 0 ] ? new URL( went[ 0 ] ) : null;
      f.switchRow = { url: went[ 0 ] || null, open: app.sectionMenu.isOpen };
      test( 'ticking a ready region\'s row and "Show" switch to it (' + section.id + ' to ' + other.id + ') with the language, and close the picker',
        !! u && u.searchParams.get( 'section' ) === other.id && u.searchParams.get( 'lang' ) === lang && ! app.sectionMenu.isOpen, f.switchRow );
      button.click();
      await wait( 40 );
      for ( const id of choice.regions ) panel.querySelector( `.picker-svg g.cur[data-region="${ id }"]` )?.dispatchEvent( new MouseEvent( 'click', { bubbles: true } ) );
      panel.querySelector( `.picker-svg g[data-region="${ other.id }"]` )?.dispatchEvent( new MouseEvent( 'click', { bubbles: true } ) );
      panel.querySelector( '.picker-go' ).click();
      await settle( 2 );
      const u2 = went[ 1 ] ? new URL( went[ 1 ] ) : null;
      test( 'a ready region\'s shape on the figure ticks it too', !! u2 && u2.searchParams.get( 'section' ) === other.id, { url: went[ 1 ] || null } );
    }
    await close();

    // 5. the head of the parts list names the regions and opens the picker (redesign: the "Region" line under it,
    // a second button for the same, is put away)
    app.setPartsOpen( true );
    await wait( 60 );
    f.row = { shown: visible( button ) && !! button.closest( '#parts-drawer' ), text: button.textContent.trim(), tall: tall( button ), line: visible( $( 'region-row' ) ), seg: !! $( 'section-seg' ) };
    button.click();
    await wait( 60 );
    f.row.opens = app.sectionMenu.isOpen && button.getAttribute( 'aria-expanded' ) === 'true';
    await close();
    test( 'the head of the parts list names the region (44 px) and opens the picker; one button does it; the old switch is gone',
      f.row.shown && f.row.tall && f.row.text === t( section.titleKey || section.labelKey ) && f.row.opens && ! f.row.line && ! f.row.seg, f.row );

    // 6. the layer buttons (Parts panel) and the layer bar: only with two layers or more; a layer off is not drawn
    // and stays off whatever else shows parts ("Show all" too: only the toggles hide a layer); on shows it again
    const box = $( 'layer-chips' );
    const layers = ( section.layers || [] ).filter( ( id ) => manifest.parts.some( ( p ) => layerOf( p ) === id ) );
    if ( layers.length >= 2 ) {
      await until( () => [ ...box.querySelectorAll( '.layer-name' ) ].every( ( n ) => n.textContent && n.textContent !== n.parentElement.dataset.layer ), 4000 );
      const chips = [ ...box.querySelectorAll( '.layer-chip' ) ];
      const last = layers[ layers.length - 1 ];
      const ids = manifest.parts.filter( ( p ) => layerOf( p ) === last ).map( ( p ) => p.id );
      const rest = manifest.parts.filter( ( p ) => layerOf( p ) !== last ).map( ( p ) => p.id );
      const drawn = ( list ) => list.filter( ( id ) => viewer.parts.get( id )?.mesh?.visible ).length;
      const chip = box.querySelector( `.layer-chip[data-layer="${ last }"]` );
      const barChip = $( 'layer-bar' ).querySelector( `.layer-bar-chip[data-layer="${ last }"]` );
      f.chips = { shown: visible( box ), count: chips.length, names: chips.map( ( c ) => c.textContent ), tall: chips.every( tall ), before: chip?.getAttribute( 'aria-pressed' ),
        bar: visible( $( 'layer-bar' ) ), barBefore: barChip?.getAttribute( 'aria-pressed' ), barTall: [ ...$( 'layer-bar' ).querySelectorAll( '.layer-bar-chip' ) ].every( tall ) };
      chip.click();
      await wait( 120 );
      f.chips.off = { pressed: chip.getAttribute( 'aria-pressed' ), bar: barChip?.getAttribute( 'aria-pressed' ), drawn: drawn( ids ), others: drawn( rest ), of: rest.length };
      viewer.showAll();
      await wait( 80 );
      f.chips.afterShowAll = drawn( ids );
      ( barChip || chip ).click();
      await wait( 120 );
      f.chips.on = { pressed: chip.getAttribute( 'aria-pressed' ), drawn: drawn( ids ), of: ids.length };
      test( 'layer buttons and bar: one per layer (' + layers.join( ', ' ) + '), 44 px; "' + last + '" off stops drawing that whole layer and nothing else, "Show all" leaves it off, on draws it again',
        f.chips.shown && f.chips.count === layers.length && f.chips.tall && f.chips.before === 'true' && f.chips.bar && f.chips.barBefore === 'true' && f.chips.barTall
        && f.chips.off.pressed === 'false' && f.chips.off.bar === 'false' && f.chips.off.drawn === 0 && f.chips.off.others === rest.length
        && f.chips.afterShowAll === 0 && f.chips.on.pressed === 'true' && f.chips.on.drawn === ids.length, f.chips );
    } else {
      f.chips = { shown: visible( box ), layers };
      test( 'a region with one layer shows no layer buttons', ! f.chips.shown, f.chips );
    }

    // 7. the search lists parts of the other ready regions; a tap switches there and opens the part
    if ( other ) {
      const index = await ( await fetch( 'content/index.json' ) ).json();
      // a whole part of the other region (not a landmark), found by its name in the page language
      const pick = Object.entries( index.entities ).find( ( [ , e ] ) => e.pack === other.id && e.in3d && ! e.part && e[ lang ] );
      const [ pid, pe ] = pick;
      const field = $( 'parts-search' );
      const search = ( text ) => { field.value = text; field.dispatchEvent( new Event( 'input', { bubbles: true } ) ); };
      search( pe[ lang ] );
      const box2 = $( 'parts-other' );
      await until( () => visible( box2 ) && !! box2.querySelector( `.other-hit[data-id="${ CSS.escape( pid ) }"]` ) );
      const hit = box2.querySelector( `.other-hit[data-id="${ CSS.escape( pid ) }"]` );
      // the heading the hit stands under (parts of this region's other layers have a heading of their own before it)
      const headOf = ( b ) => { let e = b?.previousElementSibling; while ( e && ! e.classList.contains( 'other-head' ) ) e = e.previousElementSibling; return e?.textContent; };
      f.search = { text: pe[ lang ], id: pid, shown: visible( box2 ), head: headOf( hit ), hits: box2.querySelectorAll( '.other-hit' ).length,
        where: hit?.querySelector( '.other-where' )?.textContent, tall: [ ...box2.querySelectorAll( '.other-hit' ) ].every( tall ),
        own: [ ...box2.querySelectorAll( '.other-hit' ) ].every( ( b ) => b.dataset.region !== section.id ) };
      const n = went.length;
      hit?.click();
      await settle( n + 1 );
      const u = went[ n ] ? new URL( went[ n ] ) : null;
      f.search.url = went[ n ] || null;
      test( 'search: parts of the other region under "' + t( 'picker_other' ) + '" (44 px rows, its name); a tap switches there and opens that part',
        f.search.shown && f.search.head === t( 'picker_other' ) && f.search.own && f.search.tall && f.search.where === nameOf( other.label )
        && !! u && u.searchParams.get( 'section' ) === other.id && u.searchParams.get( 'select' ) === pid, f.search );
      search( 'zzqxw' );
      await wait( 150 );
      f.search.none = { other: visible( box2 ), none: visible( $( 'parts-none' ) ) };
      search( '' );
      await wait( 60 );
      test( 'search: nothing anywhere shows "nothing found" and no other-region list; a cleared search hides it',
        ! f.search.none.other && f.search.none.none && ! visible( box2 ) && ! $( 'parts-drawer' ).classList.contains( 'has-other' ), f.search.none );
    }
  } finally {
    app.navigate = hadNavigate;
    if ( app.sectionMenu.isOpen ) app.sectionMenu.close();
    cover?.hide( false );
    app.state.section = section.id;
    app.setPartsOpen( false );
  }
}
