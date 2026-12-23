// Shared section checks, plus the model- and content-level checks for new sections.
import { readJson as joinedJson } from './joined.js';
import { chooseSection, SECTIONS } from './sections.js';
import { getLang, t, textIn } from './i18n.js';
import { RULES } from './spread.js';
import { aboutPart, repeats } from './tips_view.js';

const $ = ( id ) => document.getElementById( id );
const wait = ( ms ) => new Promise( ( resolve ) => setTimeout( resolve, ms ) );
const same = ( a, b ) => JSON.stringify( a ) === JSON.stringify( b );
const zero = [ 0, 0, 0 ];

async function until( ready, timeout = 12000 ) {
  const end = performance.now() + timeout;
  while ( ! ready() && performance.now() < end ) await wait( 40 );
  return !! ready();
}

export async function runSectionCases( app, { check, stage, out, readFrame } ) {
  const { section, viewer, manifest } = app;
  const result = out.sections = { id: section.id, cases: {} };
  const verify = ( name, pass, detail ) => {
    result.cases[ name ] = !! pass;
    check( name, pass, detail === undefined ? undefined : JSON.stringify( detail ) );
  };
  stage( 'sections' );
  const defaultSection = SECTIONS.find( ( item ) => item.default );
  const another = SECTIONS.find( ( item ) => item !== defaultSection );
  const unknown = '$unknown-section';
  verify( 'section rule: query, saved section, then the default', !! defaultSection && !! another
    && chooseSection( null, null ) === defaultSection
    && chooseSection( unknown, unknown ) === defaultSection
    && chooseSection( unknown, another.id ) === another
    && chooseSection( defaultSection.id, another.id ) === defaultSection
    && chooseSection( another.id, defaultSection.id ) === another );

  const boot = window.__skull.sectionBoot;
  // (brief 64: a region made of other regions asks for its members' files itself: the boot only knows it is joined)
  verify( 'section bootstrap and module paths and storage keys agree', boot?.id === section.id
    && same( boot.ids, SECTIONS.map( ( item ) => item.id ) ) && boot.defaultId === defaultSection?.id
    && ( section.base ? ! boot.joined && boot.manifestUrl === section.manifestUrl[ 0 ] && [ 'low', 'medium', 'full' ].every( ( level ) => boot.levelUrl.replace( '{level}', level ) === section.levelUrl( level )[ 0 ] )
      : section.members ? boot.joined === true && Array.isArray( section.manifestUrl ) && section.manifestUrl.length === section.members.length
      : ! boot.joined && boot.manifestUrl === section.manifestUrl && [ 'low', 'medium', 'full' ].every( ( level ) =>
      boot.levelUrl.replace( '{level}', level ) === section.levelUrl( level ) ) )
    && boot.detailKey === section.detailKey && same( boot.guardKeys, section.guardKeys )
    // the registry's names (content/registry.json, in the boot) are the page's own names of each section
    && SECTIONS.every( ( item ) => [ 'vi', 'en' ].every( ( l ) => item.label?.[ l ] === textIn( item.labelKey, l ) ) ), boot );

  await runSwitchCases( app, verify );

  const lang = app.state.lang;
  const setLang = ( value ) => document.querySelector( `#lang-seg [data-lang="${ value }"]` ).click();
  result.layouts = {};
  for ( const value of [ 'vi', 'en' ] ) {
    setLang( value );
    await wait( 40 );
    // (redesign) the frame: the rail, the stage's strips and the views inside the window, none over another; the
    // region's button in the list's head
    const seen = ( el ) => !! el && ! el.hidden && el.getClientRects().length > 0 && el.offsetHeight > 0;
    const parts = [ $( 'rail' ), $( 'views' ), ...$( 'topbar' ).children ].filter( seen ), boxes = parts.map( ( el ) => el.getBoundingClientRect() );
    const W = document.documentElement.clientWidth, H = document.documentElement.clientHeight;
    const fits = boxes.every( ( r ) => r.width > 0 && r.left >= - 0.5 && r.top >= - 0.5 && r.right <= W + 0.5 && r.bottom <= H + 0.5 );
    const noOverlap = boxes.every( ( a, i ) => boxes.every( ( b, k ) => k <= i || a.right <= b.left + 0.5 || b.right <= a.left + 0.5 || a.bottom <= b.top + 0.5 || b.bottom <= a.top + 0.5 ) );
    const title = $( 'section-btn' );
    const label = textIn( section.titleKey || section.labelKey, value ); // (brief 64: a long name has a short one on the button)
    result.layouts[ value ] = { fits, noOverlap, width: W, overflow: document.documentElement.scrollWidth - W };
    verify( 'section frame fits: rail, strips and views (' + value + ')', fits && noOverlap && document.documentElement.scrollWidth <= W, result.layouts[ value ] );
    verify( 'section title identifies the current section (' + value + ')', !! title && title.textContent.includes( label ) );
    const name = title?.querySelector( '.section-name' );
    verify( 'section title shows the whole name, not cut (' + value + ')', !! name && name.scrollWidth <= name.clientWidth + 0.5,
      { scroll: name?.scrollWidth, client: name?.clientWidth, tight: title?.classList.contains( 'tight' ) } );
  }
  setLang( lang );
  const trigger = $( 'section-btn' ), list = $( 'section-list' );
  const before = trigger?.getAttribute( 'aria-expanded' );
  if ( trigger && list && before !== 'true' ) trigger.click();
  verify( 'section chooser lists every configured section', !! list && ! list.hidden && trigger?.getAttribute( 'aria-expanded' ) === 'true'
    && SECTIONS.filter( ( item ) => ( ! item.members || item.base ) && ! item.mix ).every( ( item ) => list.textContent.includes( textIn( item.labelKey, lang ) ) ) );
  if ( trigger && list && before !== 'true' && ! list.hidden ) trigger.click();

  if ( ! section.legacyCases ) {
    const ids = manifest.parts.map( ( part ) => part.id );
    stage( 'section model and tree' );
    const rows = [ ...document.querySelectorAll( '#parts-tree .tr-part[data-id]' ) ].map( ( el ) => el.dataset.id );
    verify( 'section tree has exactly one home row per model part', same( [ ...rows ].sort(), [ ...ids ].sort() ), { count: rows.length, expected: ids.length } );
    const treeData = app.tree.data;
    const everyNode = ( nodes ) => nodes.flatMap( ( n ) => [ n, ...everyNode( n.children || [] ) ] );
    verify( 'section tree has no repeated part: no link rows and no part twice', ! everyNode( treeData.nodes || [] ).some( ( n ) => n.kind === 'link' ) && ! document.querySelector( '#parts-tree .tr-link, #parts-tree [data-link]' )
      && new Set( rows ).size === rows.length, { rows: rows.length, unique: new Set( rows ).size } );
    if ( section.id === 'lower_limb' && ! treeData.fallback ) {
      // (the tree file is version 2: region > layer > group > part; the ankle's one group,
      // "Xương cổ chân", holds the two rows)
      const regionOf = ( id ) => treeData.nodes.find( ( r ) => r.id === id );
      const ankle = regionOf( 'ankle' ), foot = regionOf( 'foot' );
      const bare = ( id ) => id.replace( /_r$/, '' ); // model ids carry the side
      const partsOf = ( g ) => ( g ? everyNode( [ g ] ).filter( ( c ) => c.kind === 'part' ).map( ( c ) => bare( c.id ) ) : [] );
      const tarsals = everyNode( ankle ? [ ankle ] : [] ).find( ( n ) => n.id === 'tarsals' );
      const rowsIn = ( g ) => ( g ? g.children.map( ( sub ) => [ sub.id, partsOf( sub ) ] ) : [] );
      const back = [ 'talus', 'calcaneus' ], front = [ 'navicular', 'cuboid', 'medial_cuneiform', 'intermediate_cuneiform', 'lateral_cuneiform' ];
      const got = rowsIn( tarsals );
      verify( 'lower limb: the seven tarsals sit in the ankle in a back row and a front row',
        got.length === 2 && got[ 0 ][ 0 ] === 'tarsal_back' && got[ 1 ][ 0 ] === 'tarsal_front'
        && same( got[ 0 ][ 1 ], back ) && same( got[ 1 ][ 1 ], front ), got );
      verify( 'lower limb: the foot holds no tarsal bone', ! partsOf( regionOf( 'foot' ) ).some( ( id ) => back.concat( front ).includes( id ) ) && !! foot );
      verify( 'lower limb: femur, tibia and fibula each appear once', [ 'femur', 'tibia', 'fibula' ].every( ( id ) => rows.filter( ( r ) => bare( r ) === id ).length === 1 ) );
    }
    if ( section.id === 'upper_limb' && ! treeData.fallback ) {
      // brief 41: the arm's tree (region > layer > group > part): the wrist's one group holds the two carpal rows
      const regionOf = ( id ) => treeData.nodes.find( ( r ) => r.id === id );
      const wrist = regionOf( 'wrist' ), hand = regionOf( 'hand' );
      const bare = ( id ) => id.replace( /_r$/, '' );
      const partsOf = ( g ) => ( g ? everyNode( [ g ] ).filter( ( c ) => c.kind === 'part' ).map( ( c ) => bare( c.id ) ) : [] );
      const carpals = everyNode( wrist ? [ wrist ] : [] ).find( ( n ) => n.id === 'carpals' );
      const rowsIn = ( g ) => ( g ? g.children.map( ( sub ) => [ sub.id, partsOf( sub ) ] ) : [] );
      const prox = [ 'scaphoid', 'lunate', 'triquetrum', 'pisiform' ], dist = [ 'trapezium', 'trapezoid', 'capitate', 'hamate' ];
      const got = rowsIn( carpals );
      verify( 'upper limb: the eight carpals sit in the wrist in a proximal row and a distal row',
        got.length === 2 && got[ 0 ][ 0 ] === 'carpal_proximal_row' && got[ 1 ][ 0 ] === 'carpal_distal_row'
        && same( got[ 0 ][ 1 ], prox ) && same( got[ 1 ][ 1 ], dist ), got );
      verify( 'upper limb: the hand holds no carpal bone', !! hand && ! partsOf( hand ).some( ( id ) => prox.concat( dist ).includes( id ) ) );
      verify( 'upper limb: humerus, radius and ulna each appear once', [ 'humerus', 'radius', 'ulna' ].every( ( id ) => rows.filter( ( r ) => bare( r ) === id ).length === 1 ) );
    }
    if ( section.id === 'vertebral_column' && ! treeData.fallback ) {
      // the spine (lead integration 2026-12-15): region > layer > group > part; the vertebrae in three groups from the top down
      const regionOf = ( id ) => treeData.nodes.find( ( r ) => r.id === id );
      const partsOf = ( g ) => ( g ? everyNode( [ g ] ).filter( ( c ) => c.kind === 'part' ).map( ( c ) => c.id ) : [] );
      const groups = everyNode( regionOf( 'vertebrae' ) ? [ regionOf( 'vertebrae' ) ] : [] ).filter( ( n ) => n.kind === 'group' ).map( ( g ) => [ g.id, partsOf( g ).length ] );
      verify( 'spine: the vertebrae sit in three groups from the top down: 7 cervical, 12 thoracic, 5 lumbar', JSON.stringify( groups ) === JSON.stringify( [ [ 'cervical_vertebrae', 7 ], [ 'thoracic_vertebrae', 12 ], [ 'lumbar_vertebrae', 5 ] ] ), groups );
      verify( 'spine: the sacrum and the coccyx sit in their own region, and the atlas, axis and sacrum each appear once', same( partsOf( regionOf( 'sacrum_coccyx' ) ), [ 'sacrum', 'coccyx' ] )
        && [ 'atlas', 'axis', 'sacrum' ].every( ( id ) => rows.filter( ( r ) => r === id ).length === 1 ) );
    }
    verify( 'section without tree data uses its flat tree', !! section.treeUrl || app.tree.data.fallback === true );
    verify( 'section model starts with all parts shown, but for the sacs round the lungs and the heart while their switch is off', viewer.shownCount() === withoutSacs( viewer ) );
    for ( const name of [ 'front', 'back', 'right', 'left', 'top', 'below' ] ) {
      viewer.view( name, 0 );
      verify( 'section view ' + name + ' is marked', viewer.viewName() === name
        && document.querySelector( `#views [data-view="${ name }"]` )?.getAttribute( 'aria-pressed' ) === 'true' );
    }
    viewer.reset( 0 );
    const pixels = result.pixels = await readFrame( viewer );
    verify( 'frame not blank', pixels.opaqueFraction > 0.005, pixels );
    verify( 'frame has several colours', pixels.distinctColours > 1, pixels );
    runDisplayCases( app, ids[ 0 ], verify );
    await runCardContentCases( app, verify, stage );
    await runTipBoxCases( app, verify, stage );
    await runSpreadCases( app, ids, verify, stage, result );
    await runFramingCases( app, verify, stage, result );
  }

  stage( 'section at rest' );
  const pending = () => ( { moving: viewer.moving, frame: !! viewer._raf, restTimer: !! viewer._restTimer,
    refreshTimer: !! viewer._learn?.timer, measuringRefresh: !! viewer._learn?.sampling, preparingSpread: !! viewer._solidsBusy } );
  const quiet = () => ! Object.values( pending() ).some( Boolean );
  const rested = await until( quiet, 25000 );
  const beforeCount = viewer.frameCount;
  await wait( 650 );
  result.atRest = { beforeCount, afterCount: viewer.frameCount, quiet: quiet(), pending: pending(), hidden: document.hidden };
  verify( 'section at rest draws no frames and has no render timer', rested && beforeCount === viewer.frameCount && quiet(), result.atRest );
}

// the parts a section shows when nothing is hidden by hand: a pleura or a pericardium only when its switch is on
const withoutSacs = ( viewer ) => [ ...viewer.parts.values() ].filter( ( p ) => ! viewer._away( p.def ) ).length;

function runDisplayCases( app, id, verify ) {
  const { viewer } = app;
  if ( ! id ) return;
  const look = app.state.look;
  const colour = ( part ) => part.mat.uniforms.uBase.value.getHexString();
  const part = viewer.parts.get( id );
  const originalColour = colour( part );
  app.setLook( look === 'natural' ? 'coded' : 'natural' );
  verify( 'colouring switch changes tones', colour( part ) !== originalColour );
  const before = [ ...viewer.parts.values() ].map( colour );
  viewer.select( id );
  verify( 'section selection keeps part colours and adds the blue outline', same( [ ...viewer.parts.values() ].map( colour ), before )
    && ( viewer.fallback || ( viewer.selLine.visible && viewer.selLine.geometry === part.mesh.geometry
      && viewer.selLine.material.uniforms.uColor.value.getHexString() === '6ec1ff' ) ) );
  const u = part.mat.uniforms;
  verify( "section shading retains the owner's settings", u.uCavShow.value === 0 && u.uAoShow.value === 0 && u.uSutRise.value === 0.6 );
  $( 'btn-isolate' ).click();
  verify( 'section Only this leaves the selected part visible', viewer.shownCount() === 1 && viewer._soloPart() === id );
  $( 'btn-showall' ).click();
  verify( 'section Show all restores all parts, the sacs as their switch says', viewer.shownCount() === withoutSacs( viewer ) );
  viewer.select( null );
  app.setLook( look );
}

async function readJson( url ) {
  if ( Array.isArray( url ) ) return joinedJson( url, {} ); // brief 64: a region made of other regions
  const response = await fetch( url );
  if ( ! response.ok ) throw new Error( 'HTTP ' + response.status + ' for ' + url );
  return response.json();
}

async function runCardContentCases( app, verify, stage ) {
  const { section, viewer, manifest } = app;
  if ( ! section.cardsUrl ) return;
  stage( 'section overview' );
  await app.contentReady;
  // Read expected statuses from the source data, independently of the card's filter.
  const [ cards, facts, tips ] = await Promise.all( [ section.cardsUrl, section.factsUrl, section.tipsUrl ].map( readJson ) );
  const factIndex = new Map( facts.facts.map( ( fact ) => [ fact.id, fact ] ) );
  const tipsIndex = new Map( Object.values( tips.parts ).flatMap( ( part ) => part.tips.map( ( tip ) => [ tip.id, tip ] ) ) );
  // (real tips only since 2026-12-08: a crude tip is rare, so the part with one is preferred, not required)
  // (2026-12-14: tips sit on the card they are about, so the femur, the leg's only bone with mixed facts,
  // has no tip of its own; the fixture prefers a part with tips and falls back to one without)
  // a tip counts for the fixture only when the page language shows it (langs, and no English-only mnemonic on the Vietnamese page)
  const tipIn = ( tip ) => ( ! tip.langs || tip.langs.includes( app.state.lang ) ) && ! ( app.state.lang === 'vi' && tip.origin?.type === 'circulating-en' );
  const fixture = ( needCrude, needTip = true, needDisputed = true, needSourced = true ) => manifest.parts.find( ( item ) => {
    const id = item.id.replace( /_[rl]$/, '' );
    const card = cards.cards.find( ( entry ) => entry.id === item.id || entry.id === id );
    const rows = card?.facts?.map( ( key ) => factIndex.get( key ) ).filter( Boolean ) || [];
    const partTips = ( tips.parts[ item.id ] || tips.parts[ id ] )?.tips || [];
    return card?.text?.extra?.length && ( ! needSourced || rows.some( ( fact ) => fact.status === 'sourced' ) )
      && ( ! needDisputed || rows.some( ( fact ) => fact.status === 'disputed' ) )
      && ( ! needTip || partTips.some( ( tip ) => tipIn( tip ) && tip.rating === 'clean' && tip.checked?.status === 'checked' ) )
      && ( ! needCrude || partTips.some( ( tip ) => tipIn( tip ) && tip.rating === 'crude' && tip.checked?.status === 'checked' ) );
  } );
  // (brief 41: a region with no disputed fact on any bone card, the arm today, takes a bone with a hidden fact)
  const disputedNowhere = ! cards.cards.some( ( c ) => c.type === 'bone' && ( c.facts || [] ).some( ( key ) => factIndex.get( key )?.status === 'disputed' ) );
  // (the spine, 2026-12-15: every fact its cards show is cross-checked, so no bone has a sourced fact; it takes a bone with extra text)
  const sourcedNowhere = ! facts.facts.some( ( fact ) => fact.status === 'sourced' );
  const part = fixture( true ) || fixture( false ) || fixture( false, false ) || ( disputedNowhere ? fixture( false, false, false ) : undefined )
    || ( disputedNowhere && sourcedNowhere ? fixture( false, false, false, false ) : undefined )
    // (brief 59: second sources made the femur's hidden facts cross-checked, so no leg bone has both a hidden and a
    // disputed fact any more; it takes a bone with a disputed fact, which the Overview must still hide)
    || ( ! disputedNowhere ? fixture( false, false, true, false ) : undefined );
  const partTipsOf = ( item ) => ( tips.parts[ item.id ] || tips.parts[ item.id.replace( /_[rl]$/, '' ) ] )?.tips || [];
  const hasTips = !! part && partTipsOf( part ).some( ( tip ) => tipIn( tip ) && tip.rating === 'clean' && tip.checked?.status === 'checked' );
  const hasCrude = !! part && partTipsOf( part ).some( ( tip ) => tipIn( tip ) && tip.rating === 'crude' && tip.checked?.status === 'checked' );
  verify( 'section Overview has a fixture with mixed statuses and ratings', !! part );
  if ( ! part ) return;
  viewer.select( part.id );
  const overview = $( 'card-panel-overview' );
  const tab = $( 'card-tabs' )?.querySelector( '[role="tab"][aria-controls="card-panel-overview"]' );
  verify( 'section bone opens the Overview tab', !! overview && ! overview.hidden && ! $( 'card' ).hidden
    && tab?.getAttribute( 'aria-selected' ) === 'true' );
  const crudeButton = () => $( 'card-crude' );
  // every fact the Overview says: in a sentence, or as a bullet when no sentence says it
  const factIds = () => [ ...new Set( [ ...overview.querySelectorAll( '[data-fact-id]' ) ].map( ( el ) => el.dataset.factId )
    .concat( [ ...overview.querySelectorAll( '.section-description' ) ].flatMap( ( el ) => el.dataset.description.split( ' ' ) ) ) ) ];
  const tipIds = () => [ ...overview.querySelectorAll( '[data-tip-id]' ) ].map( ( el ) => el.dataset.tipId );
  if ( ! overview || ( hasCrude && ! crudeButton() ) ) {
    verify( 'section Overview crude control exists', false );
    viewer.select( null );
    return;
  }
  const original = { depth: app.state.depth, crude: app.state.crude };
  const storedDepth = JSON.parse( app.savedSettings || '{}' ).depth;
  verify( 'the depth is Core unless the student chose All in this visit (every load starts on Core, a stored All is not carried over)', storedDepth === 'all' ? original.depth === 'all' : original.depth === 'core', { storedDepth, depth: original.depth } );
  if ( crudeButton()?.getAttribute( 'aria-pressed' ) === 'true' ) crudeButton().click();
  // the line under the title is either empty or the page language's own other names ("còn gọi: …" / "also called: …")
  const altLine = $( 'card-alt' );
  verify( 'section card shows one language only: under the title only other names in the page language ("còn gọi" / "also called")',
    ( altLine.hidden && altLine.textContent === '' ) || ( ! altLine.hidden && altLine.textContent.startsWith( t( 'aka' ) + ': ' ) ),
    { text: altLine.textContent, lang: getLang() } );
  const clean = tipIds();
  const all = factIds();
  verify( 'section Overview shows only cross-checked facts (never a disputed one, brief 57)', all.length > 0
    && all.every( ( id ) => factIndex.get( id )?.status === 'cross_checked' ), all );
  // the Overview has no Core | All switch and always shows every row, whatever depth is stored
  verify( 'section Overview has no Core | All switch and shows all its text and facts, core and extra, at Core depth too',
    ! $( 'card-depth' ) && original.depth === app.state.depth
    && all.some( ( id ) => factIndex.get( id )?.depth === 'core' ) && all.some( ( id ) => factIndex.get( id )?.depth !== 'core' ), { depth: app.state.depth, all } );
  const card = app.sectionCard.content.cardForPart( part.id, app.sectionCard.groups );
  const extraText = ( card?.text?.extra || [] ).filter( ( row ) => row.facts_in_text?.length && row.facts_in_text.every( ( id ) => all.includes( id ) ) );
  verify( 'section Overview shows the extra sentences too', ! card?.text?.extra?.length || overview.querySelectorAll( '.section-description' ).length >= ( card.text.core || [] ).length + ( extraText.length ? 1 : 0 ), { extra: extraText.length } );
  // landmarks named on the Overview are core ones only (the extra ones belong to the Landmarks tab)
  const listed = [ ...overview.querySelectorAll( '[data-attachment-site], [data-landmark-id]' ) ].map( ( el ) => el.dataset.attachmentSite || el.dataset.landmarkId );
  verify( 'section Overview lists only core landmarks, never the extra ones', listed.every( ( id ) => app.sectionCard.content.cards.get( id )?.depth !== 'all' ), { listed } );
  if ( hasCrude ) crudeButton().click();
  const withCrude = tipIds();
  if ( hasTips ) verify( 'section Overview shows only checked tips', withCrude.length > 0
    && withCrude.every( ( id ) => tipsIndex.get( id )?.checked?.status === 'checked' ), withCrude );
  if ( hasTips ) verify( 'section Overview crude switch reveals checked crude tips (when the part has one)', clean.length > 0
    && clean.every( ( id ) => tipsIndex.get( id )?.rating === 'clean' )
    && ( ! hasCrude || ( withCrude.some( ( id ) => tipsIndex.get( id )?.rating === 'crude' )
    && crudeButton().getAttribute( 'aria-pressed' ) === 'true' ) ), { clean, withCrude, hasCrude } );
  if ( hasCrude && ! original.crude ) crudeButton().click();
  // "Show all" with a part selected keeps the camera on that part (it does not reframe the whole model)
  if ( ! viewer.fallback && viewer.level ) {
    viewer.select( part.id );
    viewer.isolate( part.id );
    await wait( 500 );
    viewer.showAll();
    await wait( 60 );
    const aim = viewer.tween ? viewer.tween.b.target : viewer.controls.target;
    const pc = viewer.partCenter( part.id ), mc = viewer.center.clone().applyMatrix4( viewer.root.matrixWorld );
    verify( 'Show all with a part selected keeps the camera centred on that part', viewer.selected === part.id && aim.distanceTo( pc ) <= aim.distanceTo( mc ) + 1e-6
      && [ ...viewer.parts.values() ].every( ( p ) => ! p.hidden ), { toPart: aim.distanceTo( pc ), toModel: aim.distanceTo( mc ) } );
  }
  $( 'card-close' ).click();
  verify( 'the card X clears the selection', viewer.selected === null && $( 'card' ).hidden );
}

// The section memory tips as the student meets them: no Draft mark or check badge, the gold box
// first, each tip only in its own languages, no fact both in a sentence and a bullet, and every
// crude tip's clean twin one press away.
async function runTipBoxCases( app, verify, stage ) {
  const { section, viewer, manifest } = app;
  const card = app.sectionCard;
  if ( ! section.cardsUrl || ! card?.content ) return;
  stage( 'section tip box' );
  const content = card.content;
  const tips = await readJson( section.tipsUrl );
  const tipsIndex = new Map( Object.values( tips.parts ).flatMap( ( part ) => part.tips.map( ( tip ) => [ tip.id, tip ] ) ) );
  const setLang = ( value ) => document.querySelector( `#lang-seg [data-lang="${ value }"]` ).click();
  const startLang = app.state.lang, startCrude = app.state.crude;
  const draftWords = /Bản nháp|Nháp|Draft|Đã đối chiếu|Cross-checked/;
  // one part for each card of its own or of its group
  const byCard = new Map();
  for ( const part of manifest.parts ) {
    const entry = content.cardForPart( part.id, card.groups );
    if ( entry && ! byCard.has( entry.id ) ) byCard.set( entry.id, part.id );
  }
  const problems = { draft: [], first: [], lang: [], twice: [], twin: [], empty: [], own: [], repeat: [], open: [], shown: [], langRows: [] };
  let tipCards = 0;
  let ownTipCards = 0; // brief 62: bone and group cards with a checked clean tip of their own (the ribcage has none yet)
  const boxes = {};
  const seen = { vi: new Set(), en: new Set() };
  let twinChecked = 0;
  // the region and class cards with tips of their own (tarsals, metatarsals...): opened from the Parts panel
  const targets = [ ...byCard ];
  for ( const id of Object.keys( tips.parts ) ) {
    if ( ! id.includes( '.' ) && ! byCard.has( id ) && content.cards.has( id ) && tips.parts[ id ].tips.length ) targets.push( [ id, null ] );
  }
  const openGroupCard = async ( id ) => {
    viewer.select( null );
    const g = [ ...( app.tree?.ui?.groups?.values() || [] ) ].find( ( x ) => x.node.card === id );
    if ( g?.parts?.[ 0 ] ) app.tree.ui.reveal( g.parts[ 0 ], false );
    await wait( 40 );
    const link = document.querySelector( `#parts-tree .intro .lk[data-card="${ id }"]` );
    if ( ! link ) return false;
    link.click();
    await wait( 40 );
    return card.group === id;
  };
  for ( const lang of [ 'vi', 'en' ] ) {
    setLang( lang );
    await wait( 40 );
    for ( const [ cardId, partId ] of targets ) {
      if ( partId ) viewer.select( partId );
      else if ( ! await openGroupCard( cardId ) ) { problems.open.push( cardId ); continue; }
      $( 'card-tab-overview' )?.click();
      if ( card.active !== 'overview' ) card.showTab( 'overview' );
      
      if ( app.state.crude === false ) $( 'card-crude' )?.click();
      const panel = $( 'card-panel-overview' );
      const box = panel.querySelector( '.tipbox' );
      const rest = box?.querySelector( '.tipbox-rest' );
      if ( rest?.getAttribute( 'aria-expanded' ) === 'false' ) rest.click();
      for ( const show of panel.querySelectorAll( '.tipbox-twin' ) ) {
        show.click();
        const clean = show.nextElementSibling;
        const twin = tipsIndex.get( clean?.dataset.twinId );
        twinChecked ++;
        if ( ! clean || clean.hidden || ! twin || clean.textContent !== twin.text[ lang ] || twin.rating !== 'clean' ) problems.twin.push( cardId + ':' + lang );
        show.click();
      }
      if ( draftWords.test( $( 'card' ).innerText ) ) problems.draft.push( cardId + ':' + lang );
      const info = panel.querySelector( '.section-overview-info' );
      const order = info ? [ ...info.children ] : [];
      const boxAt = order.indexOf( box ), firstText = order.findIndex( ( el ) => el.matches( '.section-description' ) );
      const own = content.tipLines( content.cards.get( cardId ), true, lang ).tips;
      // a card with checked tips shows its tip box, with a tip filed under its own id (group cards too)
      if ( own.length && own.some( ( tip ) => tip.rating === 'clean' ) ) {
        tipCards ++;
        ownTipCards ++;
        const shownId = box?.querySelector( '.tipbox-main' )?.dataset.tipId;
        const shownTip = own.find( ( tip ) => tip.id === shownId );
        if ( ! box || box.dataset.tipBox !== cardId || ! shownTip || box.querySelector( '.tipbox-main .tip-hook' )?.textContent !== shownTip.text[ lang ] ) problems.shown.push( cardId + ':' + lang );
      }
      // the box tip is about the part itself whenever such a tip exists
      const boxId = box?.querySelector( '.tipbox-main' )?.dataset.tipId;
      boxes[ cardId + ':' + lang ] = boxId;
      const aboutIds = own.filter( ( tip ) => tip.rating === 'clean' && aboutPart( tip, cardId, content.facts ) ).map( ( tip ) => tip.id );
      if ( boxId && aboutIds.length && ! aboutIds.includes( boxId ) ) problems.own.push( cardId + ':' + lang + ':' + boxId );
      // no listed tip repeats the box tip
      const boxText = box?.querySelector( '.tipbox-main .tip-hook' )?.textContent;
      for ( const item of box?.querySelectorAll( '.tipbox-item' ) || [] ) {
        if ( repeats( item.querySelector( '.tipbox-text' ).lastChild.textContent, boxText ) ) problems.repeat.push( item.dataset.tipId + ':' + lang );
      }
      if ( own.length && ( boxAt < 0 || ( firstText >= 0 && boxAt > firstText ) || ! box.classList.contains( 'tip' ) ) ) problems.first.push( cardId + ':' + lang );
      for ( const el of panel.querySelectorAll( '[data-tip-id]' ) ) {
        const tip = tipsIndex.get( el.dataset.tipId );
        seen[ lang ].add( el.dataset.tipId );
        if ( ! tip || ( tip.langs && ! tip.langs.includes( lang ) ) ) problems.lang.push( el.dataset.tipId + ':' + lang );
      }
      // no fact or sentence shown is for the other language only (a fact or card row with langs)
      for ( const el of panel.querySelectorAll( '[data-fact-id], .section-description[data-description]' ) ) {
        for ( const fid of ( el.dataset.factId || el.dataset.description || '' ).split( ' ' ).filter( Boolean ) ) {
          const fl = content.facts.get( fid )?.langs;
          if ( fl && ! fl.includes( lang ) ) problems.langRows.push( cardId + ':' + lang + ':' + fid );
        }
      }
      const said = new Set( [ ...panel.querySelectorAll( '.section-description' ) ].flatMap( ( el ) => el.dataset.description.split( ' ' ) ) );
      for ( const el of panel.querySelectorAll( '.section-overview-facts [data-fact-id]' ) ) {
        if ( ! el.closest( '#bone-attachments' ) && said.has( el.dataset.factId ) ) problems.twice.push( el.dataset.factId );
      }
      if ( rest?.getAttribute( 'aria-expanded' ) === 'true' ) rest.click();
    }
    // the landmark cards, built as the Landmarks tab builds them
    const feature = app.landmarks;
    for ( const [ id, item ] of feature?.byId || [] ) {
      const node = feature.landmarkCard( item );
      if ( draftWords.test( node.textContent ) ) problems.draft.push( id + ':' + lang );
      const lead = node.querySelector( '.landmark-description' );
      const box = node.querySelector( '.tipbox' );
      if ( ! lead ) problems.empty.push( id + ':' + lang );
      const landmarkTips = content.tipLines( item.card, true, lang ).tips.filter( ( tip ) => tip.rating === 'clean' );
      if ( landmarkTips.length ) {
        tipCards ++;
        const shownTip = landmarkTips.find( ( tip ) => tip.id === box?.querySelector( '.tipbox-main' )?.dataset.tipId );
        if ( ! box || box.dataset.tipBox !== id || ! shownTip || box.querySelector( '.tipbox-main .tip-hook' )?.textContent !== shownTip.text[ lang ] ) problems.shown.push( id + ':' + lang );
      }
      if ( box && lead && ! ( lead.compareDocumentPosition( box ) & Node.DOCUMENT_POSITION_FOLLOWING ) ) problems.first.push( id + ':' + lang );
      if ( box && node.querySelector( '.landmark-facts' ) && ! ( box.compareDocumentPosition( node.querySelector( '.landmark-facts' ) ) & Node.DOCUMENT_POSITION_FOLLOWING ) ) problems.first.push( id + ':facts:' + lang );
      for ( const el of node.querySelectorAll( '[data-tip-id]' ) ) {
        const tip = tipsIndex.get( el.dataset.tipId );
        seen[ lang ].add( el.dataset.tipId );
        if ( ! tip || ( tip.langs && ! tip.langs.includes( lang ) ) ) problems.lang.push( el.dataset.tipId + ':' + lang );
      }
    }
    if ( lang === 'vi' && document.querySelector( '#parts-tree .tree-name-draft:not([hidden]), #parts-tree .section-card-badge' ) ) problems.draft.push( 'tree' );
  }
  viewer.select( null );
  const viOnly = [ ...tipsIndex.values() ].filter( ( tip ) => same( tip.langs, [ 'vi' ] ) ).map( ( tip ) => tip.id );
  const enOnly = [ ...tipsIndex.values() ].filter( ( tip ) => same( tip.langs, [ 'en' ] ) ).map( ( tip ) => tip.id );
  verify( 'tips: no Draft mark or check badge is visible without dev=1 (cards, landmark cards, tree)', ! problems.draft.length, problems.draft.slice( 0, 8 ) );
  verify( 'tips: the gold tip box comes first on a bone card, right after what a landmark is', ! problems.first.length, problems.first.slice( 0, 8 ) );
  verify( 'tips: a tip shows only in its own languages', ! problems.lang.length, problems.lang.slice( 0, 8 ) );
  verify( 'tips: a Vietnamese-only tip shows in Vietnamese and never in English, and the reverse',
    ( ! viOnly.length || viOnly.some( ( id ) => seen.vi.has( id ) ) ) && ( ! enOnly.length || enOnly.some( ( id ) => seen.en.has( id ) ) )
    && ! viOnly.some( ( id ) => seen.en.has( id ) ) && ! enOnly.some( ( id ) => seen.vi.has( id ) ),
    { viOnly: viOnly.length, enOnly: enOnly.length } );
  verify( 'tips: a tip whose langs leave a language out (an English-only mnemonic) never shows on that language\'s page, on any card',
    [ 'vi', 'en' ].every( ( l ) => ! [ ...tipsIndex.values() ].some( ( tip ) => tip.langs && ! tip.langs.includes( l ) && seen[ l ].has( tip.id ) ) ),
    { enOnlyHiddenInVi: [ ...tipsIndex.values() ].filter( ( tip ) => same( tip.langs, [ 'en' ] ) ).length } );
  verify( 'tips: the class and region cards with tips open from the Parts panel (' + ( targets.length - byCard.size ) + ')', ! problems.open.length, problems.open.slice( 0, 8 ) );
  verify( 'tips: no fact is both in a shown sentence and a bullet', ! problems.twice.length, problems.twice.slice( 0, 8 ) );
  const twins = [ ...tipsIndex.values() ].filter( ( tip ) => tip.twin && tip.checked?.status === 'checked' ).length;
  verify( 'tips: every crude tip opens its clean twin right under it', ( twinChecked > 0 || ! twins ) && ! problems.twin.length, { twinChecked, twins, bad: problems.twin.slice( 0, 8 ) } );
  verify( 'tips: the box tip is about the part itself when such a tip exists',
    ! problems.own.length && ( Object.keys( boxes ).some( ( key ) => key.endsWith( ':en' ) && boxes[ key ] ) || ! ownTipCards ), { bad: problems.own.slice( 0, 8 ), hipBoneEn: boxes[ 'hip_bone:en' ], ownTipCards } );
  verify( 'tips: no tip in the More list repeats the box tip', ! problems.repeat.length
    && repeats( 'x “Trên chày, dưới gót, trước ghe”: xương sên khớp', 'Trên chày, dưới gót, trước ghe, / Sên không cơ bám' ),
    { bad: problems.repeat.slice( 0, 8 ), talusVi: boxes[ 'talus:vi' ] } );
  verify( 'tips: every bone, landmark and group card with checked tips opens with a tip box showing one of its own tips (' + tipCards + ' cards)', tipCards > 0 && ! problems.shown.length, problems.shown.slice( 0, 8 ) );
  // content-level: for every card the rows and facts the page can show honour langs, in both languages
  {
    const leaks = [];
    let restricted = 0;
    for ( const l of [ 'vi', 'en' ] ) for ( const c of content.cards.values() ) {
      for ( const row of content.sentences( c, 'all', l ) ) {
        if ( row.langs && ! row.langs.includes( l ) ) leaks.push( c.id + ':' + l + ':row' );
        for ( const fid of row.facts_in_text || [] ) if ( content.facts.get( fid )?.langs && ! content.facts.get( fid ).langs.includes( l ) ) leaks.push( c.id + ':' + l + ':' + fid );
      }
      for ( const f of content.factLines( c, 'all', l ) ) if ( f.langs && ! f.langs.includes( l ) ) leaks.push( c.id + ':' + l + ':' + f.id );
    }
    for ( const c of content.cards.values() ) for ( const row of [ ...( c.text?.core || [] ), ...( c.text?.extra || [] ) ] ) if ( row.langs ) restricted ++;
    for ( const f of content.facts.values() ) if ( f.langs ) restricted ++;
    verify( 'langs: no English-only fact, card row or tip is shown in Vietnamese and no Vietnamese-only one in English (cards, landmark cards, groups; ' + restricted + ' restricted rows and facts, ' + [ ...tipsIndex.values() ].filter( ( tip ) => tip.langs ).length + ' restricted tips)',
      ! leaks.length && ! problems.langRows.length, { leaks: leaks.slice( 0, 6 ), shown: problems.langRows.slice( 0, 6 ) } );
  }
  verify( 'tips: no landmark card is left without a line saying what it is', ! problems.empty.length, problems.empty.slice( 0, 8 ) );
  // the Vietnamese page shows no English-only mnemonic (origin circulating-en); the English page still does
  {
    const badVi = [], englishShown = [];
    let enOnlyTotal = 0, hiddenInVi = 0;
    for ( const [ key, entry ] of Object.entries( content.tips || {} ) ) {
      const cardOf = content.cards.get( key );
      if ( ! cardOf ) continue;
      const vi = content.tipLines( cardOf, true, 'vi' ).tips, en = content.tipLines( cardOf, true, 'en' ).tips;
      for ( const tip of vi ) if ( tip.origin?.type === 'circulating-en' ) badVi.push( key + ':' + tip.id );
      for ( const tip of en ) if ( tip.origin?.type === 'circulating-en' ) englishShown.push( tip.id );
      const wanted = ( entry.tips || [] ).filter( ( tip ) => tip.origin?.type === 'circulating-en' && tip.checked?.status === 'checked' && ! tip.fixed_line && tip.text?.vi?.trim() );
      enOnlyTotal += wanted.length;
      hiddenInVi += wanted.filter( ( tip ) => ! vi.some( ( row ) => row.id === tip.id ) ).length;
    }
    verify( 'tips (vi): no English-only (circulating-en) mnemonic is shown on the Vietnamese page, and the English page still shows them',
      ! badVi.length && ( ! enOnlyTotal || ( hiddenInVi === enOnlyTotal ) ) && ( ! enOnlyTotal || englishShown.length > 0 || ! [ ...Object.values( content.tips || {} ) ].some( ( e ) => ( e.tips || [] ).some( ( tip ) => tip.origin?.type === 'circulating-en' && tip.langs?.includes( 'en' ) !== false ) ) ),
      { badVi: badVi.slice( 0, 6 ), enOnlyTotal, hiddenInVi, englishShown: englishShown.length } );
  }
  setLang( startLang );
  if ( ( app.state.crude !== false ) !== ( startCrude !== false ) ) {
    viewer.select( byCard.values().next().value );
    $( 'card-crude' )?.click();
    viewer.select( null );
  }
}

async function runSpreadCases( app, ids, verify, stage, result ) {
  const { viewer } = app;
  if ( ids.length < 2 ) return;
  stage( 'section spread and rails' );
  await app.spreadReady;
  verify( 'bounds trees built', await until( () => viewer.treesReady ) );
  const world = viewer._world();
  for ( const id of world.missing() ) world.solid( id );
  const plans = new Map( ids.map( ( id ) => [ id, world.planned( id ) ] ) );
  const noRails = ids.filter( ( id ) => ! plans.get( id ).rails.some( ( rail ) => rail.len >= RULES.railShort - 1e-9 ) );
  const collided = ids.filter( ( id ) => plans.get( id ).left.length > 0 );
  result.spread = { parts: ids.length, noRails, collided };
  verify( 'section spread gives every part a rail', noRails.length === 0, noRails );
  verify( 'section spread plans leave no part in another', collided.length === 0, collided );

  const sorted = [ ...plans ].filter( ( [ , plan ] ) => plan.rails.length ).sort( ( a, b ) => b[ 1 ].to.size - a[ 1 ].to.size );
  if ( sorted.length < 2 ) return;
  const [ first, second ] = sorted.map( ( [ id ] ) => id );
  viewer.cancelApartSoon();
  viewer.setApart( false, 0 );
  viewer.select( null );
  viewer.spreadOnSelect = true;
  viewer.select( first );
  const started = await until( () => viewer.apart.on && viewer.apart.id === first && viewer.rails.length > 0 );
  const pad = $( 'btn-apart' );
  verify( 'section selection automatically spreads', started && pad?.getAttribute( 'aria-pressed' ) === 'true' );
  if ( started ) {
    const slipped = viewer.railTo( 0, viewer.rails[ 0 ].len / 3, 0 );
    const before = new Map( viewer.apart.offsets );
    verify( 'section selected part can slide on its rail', slipped && ( before.get( first )?.length() || 0 ) > 0 );
    viewer.select( second );
    const changed = await until( () => viewer.apart.on && viewer.apart.id === second && viewer.rails.length > 0 );
    const after = new Map( viewer.apart.offsets );
    const offsets = ( id ) => after.get( id )?.toArray() || zero;
    const hits = [];
    for ( let i = 0; i < ids.length; i ++ ) for ( let j = i + 1; j < ids.length; j ++ ) {
      const a = ids[ i ], b = ids[ j ];
      const group = world.groupOf.get( a );
      if ( ( ! group || group !== world.groupOf.get( b ) ) && world.hits( a, offsets( a ), b, offsets( b ) ) ) hits.push( [ a, b ] );
    }
    verify( 'section reselection keeps spread offsets without new collisions', changed && [ ...before.keys() ].every( ( id ) => after.has( id ) )
      && hits.length === 0, { before: before.size, after: after.size, hits } );
    viewer.select( null );
    verify( 'section deselection leaves the spread in place', viewer.apart.on && viewer.apart.offsets.size === after.size && viewer.rails.length === 0 );
    viewer.select( second );
    pad.click();
    verify( 'section Put back resets the model with selection kept', ! viewer.apart.on && viewer.apart.offsets.size === 0 && viewer.selected === second );
  }
  viewer.cancelApartSoon();
  viewer.setApart( false, 0 );
  viewer.select( null );
  viewer.spreadOnSelect = false;
}

// A bone picked from the list is framed in the free area (outside the card, the top bar, the
// drawer): its projected box keeps a margin of at least 8 % of the free width and height on every
// side, a small bone takes at most 40 % of the free area's smaller side, and its rail arrows stand
// in the free area, near the bone and clear of the corner row (Credits). Measured on the real
// vertices with the camera as drawn, after the flight, the spread and keep-in-view have ended.
async function runFramingCases( app, verify, stage, result ) {
  const { section, viewer } = app;
  const ids = ( section.framingCases || [] ).filter( ( id ) => viewer.parts.has( id ) );
  if ( ! ids.length || ! app.pickFromList ) return;
  stage( 'section framing' );
  const keep = viewer.spreadOnSelect;
  viewer.spreadOnSelect = true;
  const rect = ( el ) => { const r = el && el.getClientRects().length ? el.getBoundingClientRect() : null; return r && { l: r.left, t: r.top, r: r.right, b: r.bottom }; };
  const box = ( id ) => {
    const mesh = viewer.parts.get( id ).mesh, cam = viewer.camera;
    mesh.updateMatrixWorld( true ); cam.updateMatrixWorld();
    const a = mesh.geometry.getAttribute( 'position' ), q = cam.position.clone();
    const step = Math.max( 1, Math.floor( a.count / 4000 ) );
    let l = Infinity, r = - Infinity, t = Infinity, b = - Infinity;
    for ( let k = 0; k < a.count; k += step ) {
      q.fromBufferAttribute( a, k ).applyMatrix4( mesh.matrixWorld ).project( cam );
      const x = ( q.x + 1 ) / 2 * viewer.width, y = ( 1 - q.y ) / 2 * viewer.height;
      l = Math.min( l, x ); r = Math.max( r, x ); t = Math.min( t, y ); b = Math.max( b, y );
    }
    return { l, t, r, b };
  };
  const still = async () => {
    let calm = 0;
    for ( let i = 0; i < 150 && calm < 8; i ++ ) {
      await wait( 50 );
      calm = viewer.moving || viewer._offT || viewer._kivTimer || viewer._apartWait ? 0 : calm + 1;
    }
  };
  const rows = result.framing = [];
  for ( const id of ids ) {
    app.pickFromList( id );
    await until( () => viewer.apart.on && viewer.apart.id === id, 8000 );
    await still();
    await wait( 400 );
    await still();
    const ins = viewer.insets, W = viewer.width, H = viewer.height;
    const free = { l: ins.left, t: ins.top, r: W - ins.right, b: H - ins.bottom };
    const fw = free.r - free.l, fh = free.b - free.t, bx = box( id );
    const mx = 0.08 * fw, my = 0.08 * fh;
    const small = section.smallPartRule( viewer.parts.get( id ).def );
    const size = Math.max( bx.r - bx.l, bx.b - bx.t ) / Math.min( fw, fh );
    const foot = rect( $( 'views' ) ); // (redesign: the views stand at the stage's foot)
    const cx = ( bx.l + bx.r ) / 2, cy = ( bx.t + bx.b ) / 2, reach = Math.hypot( bx.r - bx.l, bx.b - bx.t ) / 2 + 90;
    const arrows = [ ...document.querySelectorAll( '#rails button' ) ].map( rect ).filter( Boolean );
    const hits = ( a, c ) => !! c && a.l < c.r && a.r > c.l && a.t < c.b && a.b > c.t;
    const arrowsOk = arrows.every( ( a ) => a.l >= free.l && a.r <= free.r && a.t >= free.t && a.b <= free.b && ! hits( a, foot )
      && Math.hypot( ( a.l + a.r ) / 2 - cx, ( a.t + a.b ) / 2 - cy ) <= reach );
    const inside = bx.l >= free.l + mx && bx.r <= free.r - mx && bx.t >= free.t + my && bx.b <= free.b - my;
    const row = { id, box: [ bx.l, bx.t, bx.r, bx.b ].map( Math.round ), free: [ free.l, free.t, free.r, free.b ].map( Math.round ),
      size: + size.toFixed( 3 ), small, arrows: arrows.map( ( a ) => [ Math.round( a.l ), Math.round( a.t ) ] ), rails: viewer.rails.length,
      distance: + viewer.camera.position.distanceTo( viewer.controls.target ).toFixed( 3 ) };
    rows.push( row );
    verify( 'section framing: ' + id + ' fits the free area with a margin' + ( small ? ', not too large' : '' ) + ', arrows near it and clear of the views',
      inside && ( ! small || size <= 0.4 ) && arrowsOk && viewer.rails.length > 0 && arrows.length > 0, row );
  }
  viewer.cancelApartSoon();
  viewer.setApart( false, 0 );
  viewer.select( null );
  viewer.spreadOnSelect = keep;
  await still();
}

// The section switch without the lag: the address carries what is open, a cover hides the reload,
// the other section's files are fetched into the cache in idle time only after the first frame.
async function runSwitchCases( app, verify ) {
  const { section } = app;
  const other = SECTIONS.find( ( item ) => item !== section );
  const field = $( 'parts-search' );
  const wasOpen = ! $( 'parts-drawer' ).hidden, wasText = field.value;
  app.setPartsOpen( false );
  field.value = '';
  const closed = new URL( app.switchUrl( other ) ).searchParams;
  app.setPartsOpen( true );
  field.value = 'xương đùi & x';
  const open = new URL( app.switchUrl( other ) ).searchParams;
  field.value = wasText;
  app.setPartsOpen( wasOpen );
  verify( 'switch address: the section and language, and the Parts panel with its search text when it is open',
    closed.get( 'section' ) === other.id && closed.get( 'lang' ) === app.state.lang && ! closed.has( 'panel' ) && ! closed.has( 'find' )
    && open.get( 'section' ) === other.id && open.get( 'panel' ) === 'parts' && open.get( 'find' ) === 'xương đùi & x', { closed: closed.toString(), open: open.toString() } );

  // the cover: made by the same code as the old page's click and the new page's boot script, gone after the first frame
  const cover = window.__skull.cover;
  const had = !! document.getElementById( 'switch-cover' );
  cover.show( 'test', false, false );
  const el = document.getElementById( 'switch-cover' );
  const shown = !! el && getComputedStyle( el ).position === 'fixed' && el.textContent.includes( 'test' ) && getComputedStyle( el ).opacity === '1';
  await app.endCover();
  await wait( 450 );
  verify( 'switch cover: painted over the page, then removed by the first-frame code', ! had && shown && ! document.getElementById( 'switch-cover' ) && ! cover.element() );
  verify( 'switch cover: a page that was not reached by a switch has none', ! window.__skull.coverAtBoot );

  // the idle prefetch: the other section's own small files and its Low model; only after the first frame
  const list = app.prefetch.list( other );
  const expected = [ other.manifestUrl, other.treeUrl, other.treeUrl && other.treeUrl.replace( /[^/]*$/, 'pack.json' ), other.levelUrl( 'low' ) ].filter( Boolean );
  verify( 'prefetch list: the other section manifest, tree, pack and Low model (never Medium or Full)',
    same( list, expected ) && list.length >= 2 && list.some( ( url ) => /_low(\.mo)?\.glb$/.test( url ) )
    && ! list.some( ( url ) => /_(medium|full)(\.mo)?\.glb$/.test( url ) ), list );
  verify( 'prefetch is held back before the first frame, on Save-Data and on a slow connection',
    app.prefetch.skip( {}, 0 ) === 'no first frame' && app.prefetch.skip( { saveData: true }, 1 ) === 'save-data'
    && app.prefetch.skip( { effectiveType: '2g' }, 1 ) === 'slow connection' && app.prefetch.skip( { effectiveType: '4g' }, 1 ) === null );
  verify( 'prefetch has not started by itself during the self-test', ! app.prefetch.started );
  const ran = await app.prefetch.run();
  verify( 'prefetch runs after the first frame and fetches exactly that list', ran === true && app.prefetch.startedAt >= app.viewer.firstFrameAt
    && same( [ ...app.prefetch.fetched, ...app.prefetch.failed ].sort(), [ ...list ].sort() ) && app.prefetch.failed.length === 0, { fetched: app.prefetch.fetched, failed: app.prefetch.failed } );
}
