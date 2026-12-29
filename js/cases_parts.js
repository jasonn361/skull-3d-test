// The Parts panel's own checks, the same list for every section (PARTS_PANEL_DESIGN "Tests that
// must hold", 1 to 13): one tree schema, one row form, the three drawing rules, the intro lines,
// the search and its extra words, what is open at first, the eyes of groups.
import { PartsTree, checkTree, fallbackTree, fold, LAYER_ORDER } from './tree.js';
import { listIn, readFiles } from './joined.js'; // brief 64: a file address may be a list (a region made of other regions)
import { getLang, nameOf } from './i18n.js';

const $ = ( id ) => document.getElementById( id );
const wait = ( ms ) => new Promise( ( resolve ) => setTimeout( resolve, ms ) );
const frame = () => new Promise( ( resolve ) => requestAnimationFrame( () => resolve() ) );
const J = JSON.stringify;
const visible = ( el ) => !! el && el.getClientRects().length > 0;
const same = ( a, b ) => J( [ ...a ].sort() ) === J( [ ...b ].sort() );

// what each section must show (ids of the tree file and of the model)
const WANT = {
  skull: {
    // (with the nose's cartilages, the ear's cartilage and the small bones in the ear since 11.3.0)
    parts: 64, top: [ 'neurocranium', 'facial_skeleton', 'teeth', 'hyoid_bone', 'nose', 'ear' ],
    counts: { neurocranium: '8', facial_skeleton: '14', teeth: '28', teeth_upper: '14', teeth_lower: '14', teeth_q1: '7', teeth_q2: '7', teeth_q3: '7', teeth_q4: '7', nose: '5', ear: '8', external_ear: '2', middle_ear: '6' },
    hide: { part: 'frontal_bone', group: 'neurocranium', count: '7/8' },
    notDrawn: [ 'neck' ], loose: 'hyoid_bone', taps: [ 'tooth_17', 'tooth_37', 'tooth_46' ],
    chips: { teeth_q1: '1', teeth_q2: '2', teeth_q3: '3', teeth_q4: '4' },
  },
  lower_limb: {
    parts: 32, top: [ 'hip', 'thigh', 'knee', 'leg', 'ankle', 'foot' ],
    counts: { hip: '1', thigh: '1', knee: '1', leg: '2', ankle: '7', foot: '20', tarsal_back: '2', tarsal_front: '5', metatarsals: '5', phalanges: '14', phalanges_proximal: '5', phalanges_middle: '4', phalanges_distal: '5' },
    countsEn: { tarsal_front: '4' }, // (English books: a proximal and a distal row, the navicular between them)
    hide: { part: 'cuboid_r', group: 'ankle', count: '6/7' },
    notDrawn: [ 'tarsals' ], loose: null, taps: [ 'femur_r', 'talus_r', 'distal_phalanx_3_r' ],
    chips: {},
  },
  // brief 41: the arm
  upper_limb: {
    parts: 32, top: [ 'shoulder', 'arm', 'forearm', 'wrist', 'hand' ],
    counts: { shoulder: '2', arm: '1', forearm: '2', wrist: '8', hand: '19', carpal_proximal_row: '4', carpal_distal_row: '4', metacarpals: '5', phalanges_hand: '14', phalanges_hand_proximal: '5', phalanges_hand_middle: '4', phalanges_hand_distal: '5' },
    hide: { part: 'capitate_r', group: 'wrist', count: '7/8' },
    notDrawn: [ 'carpals' ], loose: null, taps: [ 'humerus_r', 'lunate_r', 'distal_phalanx_hand_3_r' ],
    chips: {},
  },
  // the spine (lead integration 2026-12-15)
  vertebral_column: {
    parts: 26, top: [ 'vertebrae', 'sacrum_coccyx' ],
    counts: { vertebrae: '24', sacrum_coccyx: '2', cervical_vertebrae: '7', thoracic_vertebrae: '12', lumbar_vertebrae: '5' },
    hide: { part: 'vertebra_c4', group: 'cervical_vertebrae', count: '6/7' },
    notDrawn: [], loose: null, taps: [ 'vertebra_l3', 'atlas', 'sacrum' ],
    openMin: 2, // two levels only: region > group > part
    eyesBack: 5, // after a search is cleared the first region is open again: its three groups show their eyes too
    chips: {},
  },
  // the ribcage (brief 62): one region; both sides of each rib and cartilage are rows of their own (right, then left)
  thorax: {
    parts: 47, top: [ 'thoracic_cage' ],
    counts: { thoracic_cage: '47', ribs_true: '14', ribs: '24', sternum: '3', ribs_false: '6', ribs_floating: '4', costal_cartilages: '20' },
    eyesBack: 4, // after a search is cleared the region is open again: its eye and those of its three groups (sternum, ribs, cartilages)
    hide: { part: 'manubrium', group: 'sternum', count: '2/3' },
    notDrawn: [], loose: null, taps: [ 'rib_6_r', 'sternum_body', 'cartilage.costal_3_l' ],
    chips: {},
  },
  // the pelvis view (2026-12-17): one region (with the bony pelvis card): the two hip bones (both real), the sacrum and coccyx
  pelvis: {
    parts: 4, top: [ 'pelvis' ], counts: { pelvis: '4', hip_bones: '2', sacrum_coccyx: '2' },
    hide: { part: 'coccyx', group: 'sacrum_coccyx', count: '1/2' },
    notDrawn: [], loose: null, taps: [ 'hip_bone_r', 'sacrum', 'coccyx' ],
    openMin: 2, eyesBack: 3, // after a search is cleared the region is open again: its eye and its two groups'
    chips: {},
  },
  // the leg + pelvis view (2026-12-17): the pelvis region (both hip bones, sacrum, coccyx), then the leg's regions
  // without its "hip" (the hip bone is the pelvis region's)
  leg_pelvis_view: {
    parts: 35, top: [ 'pelvis', 'thigh', 'knee', 'leg', 'ankle', 'foot' ],
    counts: { pelvis: '4', hip_bones: '2', sacrum_coccyx: '2', thigh: '1', knee: '1', leg: '2', ankle: '7', foot: '20', tarsal_back: '2', tarsal_front: '5', metatarsals: '5', phalanges: '14', phalanges_proximal: '5', phalanges_middle: '4', phalanges_distal: '5' },
    countsEn: { tarsal_front: '4' }, // (English books: a proximal and a distal row, the navicular between them)
    hide: { part: 'cuboid_r', group: 'ankle', count: '6/7' },
    notDrawn: [ 'tarsals' ], loose: null, taps: [ 'hip_bone_l', 'femur_r', 'talus_r' ],
    openMin: 2, eyesBack: 8, // after a search is cleared the first region is open again: the six regions' eyes and its two groups'
    unlinked: [ 'region.hip' ], // the leg's hip region card: its region is the pelvis region here (it holds only the hip bone)
    chips: {},
  },
  // the trunk view (brief 64): the spine's two regions, then the ribcage's, each as in its own section
  trunk_view: {
    parts: 73, top: [ 'vertebrae', 'sacrum_coccyx', 'thoracic_cage' ],
    counts: { vertebrae: '24', sacrum_coccyx: '2', cervical_vertebrae: '7', thoracic_vertebrae: '12', lumbar_vertebrae: '5',
      thoracic_cage: '47', ribs_true: '14', ribs: '24', sternum: '3', ribs_false: '6', ribs_floating: '4', costal_cartilages: '20' },
    hide: { part: 'vertebra_c4', group: 'cervical_vertebrae', count: '6/7' },
    notDrawn: [], loose: null, taps: [ 'vertebra_l3', 'rib_6_r', 'sternum_body' ],
    openMin: 2, eyesBack: 6, // after a search is cleared the first region is open again: the three regions' eyes and its three groups'
    chips: {},
  },
};

export async function runPartsCases( app, { check, stage, out, tapBox } ) {
  const { viewer, manifest, section } = app;
  const wanted = WANT[ section.id ], want = wanted?.countsEn && getLang() === 'en' ? { ...wanted, counts: { ...wanted.counts, ...wanted.countsEn } } : wanted; // (a list may differ by language)
  stage( 'parts panel' );
  await app.treeReady;
  const content = app.contentReady ? await Promise.race( [ app.contentReady, wait( 12000 ).then( () => null ) ] ) : null;
  await app.featuresReady;
  const ui = app.tree.ui, root = $( 'parts-tree' ), field = $( 'parts-search' );
  const f = out.partsPanel = { section: section.id };
  const test = ( name, ok, detail ) => check( 'parts panel: ' + name, !! ok, detail === undefined ? undefined : typeof detail === 'string' ? detail : J( detail ) );
  if ( ! section.treeUrl ) { test( 'a section without a tree file shows one region per class', ui.data.fallback === true ); return; }
  if ( ! want ) { test( 'the section has its list of expected rows in cases_parts.js', false, section.id ); return; }
  const raw0 = listIn( await readFiles( section.treeUrl ), getLang() );
  const raw = section.members ? { ...raw0, section: { id: section.id }, label: section.label || raw0.label } : raw0;
  const layers = ( await ( await fetch( 'content/layers.json', { cache: 'no-cache' } ) ).json() ).layers;
  const ids = manifest.parts.map( ( p ) => p.id );
  const search = ( text ) => { field.value = text; field.dispatchEvent( new Event( 'input', { bubbles: true } ) ); };
  const shownRows = () => [ ...ui.rows.keys() ].filter( ( id ) => ui.rowVisible( id ) );
  const shownGroups = () => [ ...ui.groups.keys() ].filter( ( id ) => visible( ui.groups.get( id ).row ) );
  const setOpen = ( list ) => { ui.userOpen = new Set( list ); ui.autoOpen.clear(); ui._applyOpen(); };
  const openAll = () => setOpen( [ ...ui.groups.keys(), ...ui.branches.keys() ] );
  const setLangTo = async ( l ) => { document.querySelector( `#lang-seg button[data-lang="${ l }"]` ).click(); await frame(); };
  const was = { open: [ ...ui.userOpen ], drawer: ! $( 'parts-drawer' ).hidden, lang: getLang(), saved: app.state.open, text: field.value };
  try {
    viewer.select( null );
    viewer.showAll?.();
    search( '' );
    app.setPartsOpen( true );
    await frame();

    // 1. the file passes the one reader; a missing, repeated or unknown part: one region per class
    {
      const good = checkTree( raw, manifest );
      const text = J( raw ), first = ui.rows.get( ids[ 0 ] ).node, second = ui.rows.get( ids[ 1 ] ).node;
      // (a model with both sides of a bone, the pelvis, names each side in the file)
      const rawId = ( node ) => { if ( text.includes( '"' + node.id + '"' ) ) return node.id; const hit = text.match( new RegExp( '"(' + node.id.replace( /_[rl]$/, '(?:_[rl])?' ) + ')"' ) ); return hit && hit[ 1 ]; };
      const a = rawId( first ), b = rawId( second );
      const unknown = JSON.parse( text.replace( '"' + a + '"', '"nope"' ) );
      const repeated = JSON.parse( text.replace( '"' + b + '"', '"' + a + '"' ) );
      const older = { ...raw, version: 1 };
      const flat = fallbackTree( manifest, section );
      const classes = new Set( manifest.parts.map( ( p ) => p.class ) );
      const leaves = ( n ) => ( n.kind === 'part' ? [ n.id ] : n.children.flatMap( leaves ) );
      f.reader = { good: !! good && ! good.fallback, regions: good?.nodes.length, a, b, unknown: checkTree( unknown, manifest ), repeated: checkTree( repeated, manifest ), older: checkTree( older, manifest ),
        flat: { fallback: flat.fallback, regions: flat.nodes.length, classes: classes.size, parts: flat.nodes.flatMap( leaves ).length, oneLayer: flat.nodes.every( ( n ) => n.kind === 'region' && n.children.length === 1 && n.children[ 0 ].kind === 'layer' ) } };
      test( 'the tree file is version 2 and passes the reader; an unknown or repeated part (so one missing) or an older file is refused; the fallback is one region per class with every part',
        f.reader.good && f.reader.regions === raw.nodes.length && a && b && f.reader.unknown === null && f.reader.repeated === null && f.reader.older === null
        && flat.fallback && f.reader.flat.regions === classes.size && f.reader.flat.parts === ids.length && f.reader.flat.oneLayer && ui.data.fallback === false, f.reader );
    }

    // 2. every part of the model has exactly one row
    {
      const rows = [ ...root.querySelectorAll( '.tr-part[data-id]' ) ].map( ( e ) => e.dataset.id );
      f.rows = { rows: rows.length, unique: new Set( rows ).size, parts: ids.length };
      test( 'every model part has exactly one row (' + want.parts + ')', rows.length === want.parts && same( rows, ids ) && new Set( rows ).size === rows.length, f.rows );
    }

    // 6 (decision 6). first open: every region closed, nothing else at the top
    {
      setOpen( [] );
      await frame();
      const top = [ ...root.children ].filter( visible ).map( ( e ) => e.dataset.gid || e.dataset.id );
      f.first = { top, rows: shownRows(), closed: [ ...ui.groups.values() ].filter( ( g ) => g.node.kind !== 'layer' ).every( ( g ) => g.kids.hidden ) };
      test( 'first open: only the regions, all closed', J( top ) === J( want.top ) && f.first.closed && J( f.first.rows ) === J( want.loose ? [ want.loose ] : [] ), f.first );
    }

    // 3. no row for an empty level
    {
      const layerRows = root.querySelectorAll( '.tr-layer' ).length;
      const drawn = want.notDrawn.filter( ( id ) => ui.groups.has( id ) || root.querySelector( `.tg[data-gid="${ id }"]` ) );
      const loose = want.loose ? root.querySelector( `:scope > .tr-part[data-id="${ want.loose }"]` ) : null;
      // a region with a card is always a row, even with one part
      const single = raw.nodes.filter( ( n ) => n.card ).map( ( n ) => n.id ).filter( ( id ) => ! ui.groups.has( id ) );
      f.levels = { layerRows, drawn, loose: want.loose ? !! loose : 'none', single };
      test( 'no layer heading while every region has one layer; a group alone in its parent is not drawn; one part with no card is that part\'s row',
        layerRows === 0 && ! drawn.length && ( ! want.loose || !! loose ) && ! single.length, f.levels );
    }

    // 4. a sample with two layers in a region: both headings, named from content/layers.json
    {
      const sample = JSON.parse( J( raw ) );
      const region = sample.nodes.find( ( n ) => n.children.length === 1 && n.children[ 0 ].children.length >= 2 );
      const kids = region.children[ 0 ].children;
      region.children = [ { kind: 'layer', layer: 'bone', children: kids.slice( 0, 1 ) }, { kind: 'layer', layer: 'joint', children: kids.slice( 1 ) } ];
      const checked = checkTree( sample, manifest );
      const box = document.createElement( 'div' );
      const t2 = new PartsTree( { root: box, manifest, viewer: () => viewer, layers: () => layers, onPick() {}, onEye() {}, content: () => content } );
      t2.build( checked, [ region.id ] );
      const heads = [ ...box.querySelectorAll( `.tg[data-gid="${ region.id }"] .tr-layer` ) ];
      const names = heads.map( ( h ) => h.querySelector( '.nm' ).textContent );
      const wantNames = [ 'bone', 'joint' ].map( ( id ) => nameOf( layers.find( ( l ) => l.id === id ) ) );
      const g = t2.groups.get( region.id + ':joint' ), b = t2.groups.get( region.id + ':bone' );
      // layers are open at first; a tap closes one and that is what is remembered
      const openFirst = !! g && ! g.kids.hidden && ! b.kids.hidden;
      g?.chev.click();
      const closed = !! g && g.kids.hidden && t2.userOpen.has( '-' + region.id + ':joint' );
      g?.chev.click();
      const lv = ( e ) => e.style.getPropertyValue( '--lv' );
      const flatIndent = !! g && [ ...g.kids.children ].every( ( e ) => ( e.matches( '.tr' ) ? lv( e ) : lv( e.firstElementChild ) ) === lv( g.row ) );
      // (the parts under the first row and under the rest: one and the others where the rows are parts; the spine's rows are groups)
      const leaves = ( n ) => typeof n === 'string' || n.part ? 1 : ( n.children || [] ).reduce( ( k, c ) => k + leaves( c ), 0 );
      const firstN = leaves( kids[ 0 ] ), restN = kids.slice( 1 ).reduce( ( k, c ) => k + leaves( c ), 0 );
      const wrongOrder = JSON.parse( J( sample ) );
      wrongOrder.nodes.find( ( n ) => n.id === region.id ).children.reverse();
      f.layers = { region: region.id, heads: heads.length, names, wantNames, counts: [ b?.cnt.textContent, g?.cnt.textContent ], openFirst, closed, flatIndent, list: layers.map( ( l ) => l.id ), wrongOrder: checkTree( wrongOrder, manifest ) };
      test( 'a region with two layers shows both headings (names of content/layers.json, their own counts, open at first, rows not indented further); layers out of order are refused',
        !! checked && heads.length === 2 && J( names ) === J( wantNames ) && f.layers.counts[ 0 ] === String( firstN ) && f.layers.counts[ 1 ] === String( restN ) && openFirst && closed && flatIndent
        && J( f.layers.list ) === J( LAYER_ORDER ) && layers.every( ( l ) => l.vi && l.en ) && f.layers.wrongOrder === null, f.layers );
    }

    // 5. counts; one part hidden: "6/7", a half eye; the group's eye shows and hides the group
    {
      const cnt = ( id ) => ui.groups.get( id )?.cnt.textContent;
      const got = Object.fromEntries( Object.keys( want.counts ).map( ( id ) => [ id, cnt( id ) ] ) );
      const chips = Object.fromEntries( Object.keys( want.chips ).map( ( id ) => [ id, ui.groups.get( id )?.row.querySelector( '.num' )?.textContent ] ) );
      const h = want.hide, g = ui.groups.get( h.group );
      ui.rows.get( h.part ).eye.click();
      const one = { count: cnt( h.group ), eye: g.eye.dataset.state, part: ui.rows.get( h.part ).eye.dataset.state, struck: ui.rows.get( h.part ).el.classList.contains( 'is-hidden' ) };
      ui.rows.get( h.part ).eye.click();
      // every group and arch has its own eye
      const noEye = [ ...ui.groups.values() ].filter( ( x ) => ! x.row.querySelector( '.eye' ) ).map( ( x ) => x.node.id );
      const sub = Object.keys( want.counts ).find( ( id ) => ui.groups.get( id ).node.kind === 'group' );
      const sg = ui.groups.get( sub );
      sg.eye.click();
      const off = { hidden: sg.parts.filter( ( id ) => viewer.parts.get( id ).hidden ).length, count: sg.cnt.textContent, eye: sg.eye.dataset.state, above: ui.groups.get( sg.parent.node.id ).eye.dataset.state };
      sg.eye.click();
      const back = sg.parts.filter( ( id ) => viewer.parts.get( id ).hidden ).length;
      f.counts = { got, chips, one, noEye, sub, off, back };
      test( 'counts of regions and groups; one part hidden gives "' + h.count + '" and a half eye; a group\'s own eye hides and shows its parts',
        J( got ) === J( want.counts ) && J( chips ) === J( want.chips ) && one.count === h.count && one.eye === 'half' && one.part === 'off' && one.struck && ! noEye.length
        && off.hidden === sg.parts.length && off.count === '0/' + sg.parts.length && off.eye === 'off' && off.above === 'half' && back === 0, f.counts );
    }

    // 6. columns: at one level every part name starts at the same x, with or without a chevron;
    //    a second name under each name (the other language)
    {
      openAll();
      await frame();
      const byLevel = new Map();
      let withChev = 0, without = 0;
      for ( const r of ui.rows.values() ) {
        if ( ! visible( r.el ) ) continue;
        const lv = r.el.style.getPropertyValue( '--lv' );
        const x = Math.round( r.name.querySelector( '.num, .names' ).getBoundingClientRect().left * 2 ) / 2;
        const dot = Math.round( r.el.querySelector( '.dot' ).getBoundingClientRect().left * 2 ) / 2;
        if ( ! byLevel.has( lv ) ) byLevel.set( lv, { x: new Set(), dot: new Set() } );
        byLevel.get( lv ).x.add( x );
        byLevel.get( lv ).dot.add( dot );
        if ( ui.branches.has( r.part.id ) && ! ui.branches.get( r.part.id ).toggle.hidden ) withChev ++; else without ++;
      }
      const heads = new Map();
      for ( const g of ui.groups.values() ) {
        const lv = g.row.style.getPropertyValue( '--lv' ), x = Math.round( g.row.querySelector( '.num, .names' ).getBoundingClientRect().left * 2 ) / 2;
        if ( ! heads.has( lv ) ) heads.set( lv, new Set() );
        heads.get( lv ).add( x );
      }
      const other = getLang() === 'vi' ? 'en' : 'vi';
      // one language only: no row or group heading shows the other language's name (the `.sub` line stays empty and hidden)
      const noSecond = [ ...ui.rows.values() ].filter( ( r ) => { const s = r.name.querySelector( '.sub' ); return visible( s ) && s.textContent !== ''; } ).map( ( r ) => r.part.id );
      const noSecondGroup = [ ...ui.groups.values() ].filter( ( g ) => visible( g.sub ) && g.sub.textContent !== '' ).map( ( g ) => g.node.id );
      f.columns = { levels: [ ...byLevel ].map( ( [ lv, v ] ) => [ lv, [ ...v.x ], [ ...v.dot ] ] ), heads: [ ...heads ].map( ( [ lv, v ] ) => [ lv, [ ...v ] ] ), withChev, without, noSecond: noSecond.slice( 0, 5 ), noSecondGroup };
      test( 'at one level every part name and every dot starts at the same x, with or without a chevron; headings too; no row or heading shows a second name (one language only)',
        [ ...byLevel.values() ].every( ( v ) => v.x.size === 1 && v.dot.size === 1 ) && [ ...heads.values() ].every( ( v ) => v.size === 1 ) && ! noSecond.length && ! noSecondGroup.length, f.columns );
    }

    // 12. sizes: rows 44 px tall, eyes and chevrons 44 x 44, the card links 44 px (what a finger can hit: the
    // see-through area around a small one counts), no text under 12 px
    {
      const rect = ( e ) => ( e.matches( '.eye, .chev, .lk' ) ? tapBox( e ) : e.getBoundingClientRect() );
      const small = [ ...root.querySelectorAll( '.tr, .eye, .chev, .lk, .part-name' ) ].filter( visible ).filter( ( e ) => {
        const r = rect( e );
        if ( e.matches( '.eye' ) ) return r.width < 41.5 || r.height < 43.5;
        if ( e.matches( '.chev, .lk' ) ) return r.width < 43.5 || r.height < 43.5;
        return r.height < 43.5;
      } ).map( ( e ) => e.className + ' ' + Math.round( rect( e ).width ) + 'x' + Math.round( rect( e ).height ) );
      const tiny = [ ...root.querySelectorAll( '*' ) ].filter( ( e ) => visible( e ) && [ ...e.childNodes ].some( ( n ) => n.nodeType === 3 && n.textContent.trim() ) && parseFloat( getComputedStyle( e ).fontSize ) < 12 )
        .map( ( e ) => e.className + ' ' + getComputedStyle( e ).fontSize );
      const wide = root.scrollWidth > root.clientWidth + 1;
      f.sizes = { rows: root.querySelectorAll( '.tr' ).length, small: small.slice( 0, 6 ), tiny: tiny.slice( 0, 6 ), wide, drawer: Math.round( rect( $( 'parts-drawer' ) ).width ) };
      test( 'every row at least 44 px tall, eyes and chevrons 44 x 44, card links 44 px, no text under 12 px, nothing wider than the drawer', ! small.length && ! tiny.length && ! wide, f.sizes );
    }

    // 8. the intro lines: the first core sentence of the region's or group's card, whole, one link
    //    per card that opens it; never a memory tip in the drawer
    {
      const tipBoxes = root.querySelectorAll( '.tip, .tip-list, .tr-tip, .tree-region-note, .tree-card-row, .tr-link, .tree-home' ).length;
      const intros = [ ...ui.groups.values() ].filter( ( g ) => g.intro );
      const lang = getLang();
      if ( section.cardsUrl ) {
        const bad = [];
        for ( const g of intros ) {
          const { box, txt, buttons, cards } = g.intro;
          // (a card with no checked sentence yet, the skull's teeth: no line, only the link)
          const first = cards.map( ( c ) => content.sentences( content.cards.get( c.id ), 'core' )[ 0 ] ).find( Boolean );
          const cut = ! txt.hidden && ( txt.scrollHeight > txt.clientHeight + 1 || txt.scrollWidth > txt.clientWidth + 1 );
          if ( ! visible( box ) || box !== g.kids.firstElementChild || ( first ? txt.textContent !== first[ lang ] : ! txt.hidden ) || cut || ! buttons.every( ( x ) => visible( x.b ) ) ) bad.push( g.node.id );
        }
        const regions = raw.nodes.filter( ( n ) => n.card ).map( ( n ) => n.id );
        const linkIds = ( id ) => ui.groups.get( id )?.intro?.buttons.map( ( x ) => x.card.id ) || [];
        // every link opens its card: the card's name is the row's own, and it closes again
        const opens = [];
        for ( const g of intros ) for ( const { b, card } of g.intro.buttons ) {
          b.click();
          await frame();
          const title = $( 'card-name' ).textContent, shown = ! $( 'card' ).hidden && app.sectionCard.group === card.id;
          const text = [ ...document.querySelectorAll( '#card .section-description' ) ].map( ( e ) => e.textContent );
          const first = content.sentences( content.cards.get( card.id ), 'core' )[ 0 ];
          opens.push( [ card.id, shown && fold( title ) === fold( ( card.names || content.cards.get( card.id ).names )[ lang ] ) && ( first ? text[ 0 ] === first[ lang ] : ! text.length ) ] );
          $( 'card-close' ).click();
          await frame();
          if ( $( 'parts-drawer' ).hidden ) { app.setPartsOpen( true ); await frame(); } // (a topic of the teeth is shown on the model: on an upright iPad its card puts the list away)
        }
        const cardsOfType = [ ...content.cards.values() ].filter( ( c ) => ( c.type === 'region' || c.type === 'group' ) && ! ( want.unlinked || [] ).includes( c.id ) ).map( ( c ) => c.id );
        f.intro = { tipBoxes, intros: intros.map( ( g ) => g.node.id ), bad, ankle: linkIds( 'ankle' ), opens, closed: $( 'card' ).hidden, cardsOfType };
        test( 'every region with a card opens with its intro (the card\'s first core sentence, whole, first in the box); the ankle links its two cards; every region and group card is linked once and each link opens its card; no tip box',
          tipBoxes === 0 && regions.length > 0 && regions.every( ( id ) => ui.groups.get( id )?.intro ) && ! bad.length
          && ( section.id !== 'lower_limb' || J( linkIds( 'ankle' ) ) === J( [ 'region.ankle', 'tarsals' ] ) )
          && same( opens.map( ( x ) => x[ 0 ] ), cardsOfType ) && opens.every( ( x ) => x[ 1 ] ) && f.intro.closed, f.intro );
      } else {
        // no cards yet: nothing to quote, so no intro; the file still names each region's tip
        const tips = await Promise.race( [ app.tipsReady, wait( 8000 ).then( () => null ) ] );
        const keys = raw.nodes.filter( ( n ) => n.tip ).map( ( n ) => n.tip );
        f.intro = { tipBoxes, intros: intros.length, keys, known: !! tips && keys.every( ( k ) => tips.classes[ k ] ) };
        test( 'a section without cards shows no intro and no tip box in the drawer (the tree file still names the class tips: cranial, facial, teeth)',
          tipBoxes === 0 && intros.length === 0 && J( keys ) === J( [ 'cranial', 'facial', 'teeth' ] ) && f.intro.known, f.intro );
      }
    }

    // 9. landmarks under their part
    if ( ui.branches.size ) {
      setOpen( [] );
      const part = ids.find( ( id ) => /^hip_bone/.test( id ) ) || [ ...ui.branches.keys() ][ 0 ];   // the hip bone keeps All-only landmarks (the iliac crest lips); every femur landmark is Core since 26-core-landmarks-2
      const branch = ui.branches.get( part ), depth0 = app.state.depth;
      const depthBtn = ( d ) => document.querySelector( `#depth-seg button[data-depth="${ d }"]` );
      ui.reveal( part, false );
      branch.toggle.click();
      await frame();
      depthBtn( 'core' )?.click();
      await frame();
      const core = [ ...branch.children.children ].filter( visible );
      const form = core.every( ( b ) => b.matches( 'button.tr.tr-landmark' ) && b.firstElementChild.matches( '.slot' ) && b.querySelector( '.landmark-icon' ) && b.querySelector( '.names .nm' ) && ! b.querySelector( '.names .sub' ) && ! b.querySelector( '.eye' ) );
      depthBtn( 'all' )?.click();
      await frame();
      const all = [ ...branch.children.children ].filter( visible );
      const last = branch.rows[ branch.rows.length - 1 ].id;
      root.scrollTop = 0;
      const row = ui.revealChild( part, last, true );
      await frame();
      const lr = root.getBoundingClientRect(), rr = row?.getBoundingClientRect();
      const saved = JSON.parse( app.savedSettings || '{}' ).open?.[ section.id ] || [];
      branch.toggle.click();
      const shut = branch.children.hidden;
      depthBtn( depth0 === 'all' ? 'all' : 'core' )?.click();
      f.landmarks = { part, core: core.length, all: all.length, form, inView: !! rr && rr.top >= lr.top - 1 && rr.bottom <= lr.bottom + 1, saved: saved.includes( part ), shut,
        noProvider: [ ...ui.rows.keys() ].filter( ( id ) => ! ui.branches.has( id ) ).length };
      test( 'a part\'s chevron opens its landmarks (rows of the same form: slot, mark, one name in the page language, no eye), remembered; Core shows fewer than All; revealChild scrolls to a row',
        core.length > 0 && all.length > core.length && all.length === branch.rows.length && form && f.landmarks.inView && f.landmarks.saved && shut, f.landmarks );
    } else {
      const chevs = root.querySelectorAll( '.tr-part .chev' ).length, slots = root.querySelectorAll( '.tr-part > .slot' ).length;
      f.landmarks = { chevs, slots };
      test( 'a section without landmarks: no chevron on a part row, the empty slot keeps the column', chevs === 0 && slots === ids.length, f.landmarks );
    }

    // 7. search: the box, names, numbers, the extra words of the file, counts, and back
    {
      setOpen( [ want.top[ 0 ] ] );
      const res = {};
      const q = ( key, text ) => { search( text ); res[ key ] = shownRows(); return res[ key ]; };
      const findOf = ( pred ) => { const out2 = []; const walk = ( n ) => { if ( n && typeof n === 'object' ) { if ( pred( n ) && n.find ) out2.push( n ); ( n.children || [] ).forEach( walk ); } }; raw.nodes.forEach( walk ); return out2; };
      const bare = ( list ) => list.map( ( id ) => id.replace( /_r$/, '' ) );
      let ok = field.placeholder && [ 'vi', 'en' ].includes( getLang() );
      const placeholders = [];
      for ( const l of [ 'vi', 'en' ] ) { await setLangTo( l ); placeholders.push( field.placeholder ); }
      await setLangTo( was.lang );
      if ( section.id === 'lower_limb' ) {
        q( 'chem', 'chem' );
        const groups = shownGroups(), count = [ 'ankle', 'tarsal_front' ].map( ( id ) => ui.groups.get( id ).cnt.textContent );
        const hiddenBits = { eyes: [ ...ui.groups.values() ].filter( ( g ) => visible( g.eye ) ).length, intros: [ ...root.querySelectorAll( '.intro' ) ].filter( visible ).length,
          chevs: [ ...root.querySelectorAll( '.tr-group .chev' ) ].filter( ( c ) => visible( c ) && getComputedStyle( c ).visibility !== 'hidden' ).length, partEyes: res.chem.filter( ( id ) => visible( ui.rows.get( id ).eye ) ).length };
        q( 'three', '3' );
        q( 'sen', 'sên' );
        const talusRows = [ ...ui.branches.get( 'talus_r' ).children.children ].filter( visible ).map( ( b ) => fold( b.textContent ) );
        const alias = {};
        for ( const n of findOf( ( x ) => x.part === 'navicular' ) ) for ( const w of n.find ) alias[ w ] = bare( q( 'w', w ) );
        for ( const n of findOf( ( x ) => x.id === 'hip' ) ) for ( const w of n.find ) alias[ w ] = bare( q( 'w', w ) );
        const phal = {};
        for ( const n of findOf( ( x ) => /^phalanges_/.test( x.id || '' ) ) ) { q( 'w', n.find[ 0 ] ); phal[ n.id ] = ui.groups.get( n.id ).parts.every( ( id ) => res.w.includes( id ) ); }
        q( 'tarsals', nameOf( ui.groups.get( 'ankle' ).intro.cards[ 1 ].names ) );
        f.search = { placeholders, chem: bare( res.chem ), groups, count, hiddenBits, three: bare( res.three ), sen: bare( res.sen ), talusRows, alias, phal, tarsals: res.tarsals.length };
        ok = ok && J( bare( res.chem ) ) === J( [ 'navicular', 'medial_cuneiform', 'intermediate_cuneiform', 'lateral_cuneiform' ] ) && J( groups ) === J( [ 'ankle', 'tarsal_front' ] ) && J( count ) === J( [ '4', getLang() === 'en' ? '3' : '4' ] ) // (the navicular by its surface for the cuneiforms)
          && hiddenBits.eyes === 0 && hiddenBits.intros === 0 && hiddenBits.chevs === 0 && hiddenBits.partEyes === 4
          && same( bare( res.three ), [ 'metatarsal_3', 'proximal_phalanx_3', 'middle_phalanx_3', 'distal_phalanx_3' ] )
          && res.sen.includes( 'talus_r' ) && talusRows.length > 0 && talusRows.some( ( x ) => x.includes( 'sen' ) )
          && Object.keys( alias ).length >= 3 && Object.entries( alias ).every( ( [ w, list ] ) => list.includes( fold( w ) === 'mong' ? 'hip_bone' : 'navicular' ) )
          && Object.keys( phal ).length === 3 && Object.values( phal ).every( Boolean ) && ui.groups.get( 'ankle' ).parts.every( ( id ) => res.tarsals.includes( id ) );
      } else if ( section.id === 'upper_limb' ) {
        // brief 41: the arm, searched without tone marks and in English, by a landmark, by a finger's number
        q( 'thuyen', 'xuong thuyen' );
        q( 'capitate', 'capitate' );
        q( 'culon', 'cu lon' );
        q( 'three', '3' );
        f.search = { placeholders, thuyen: bare( res.thuyen ), capitate: bare( res.capitate ), culon: bare( res.culon ), three: bare( res.three ) };
        ok = ok && J( bare( res.thuyen ) ) === J( [ 'scaphoid' ] ) && J( bare( res.capitate ) ) === J( [ 'capitate' ] ) && J( bare( res.culon ) ) === J( [ 'humerus' ] )
          && same( bare( res.three ), [ 'metacarpal_3', 'proximal_phalanx_hand_3', 'middle_phalanx_hand_3', 'distal_phalanx_hand_3' ] );
      } else if ( section.id === 'vertebral_column' ) {
        // the spine: a name without tone marks, an English name, a vertebra's short name, a number on the chips
        q( 'truc', 'dot truc' );
        q( 'atlas', 'atlas' );
        q( 't8', 't8' );
        q( 'five', '5' );
        q( 'cung', 'sacrum' );
        f.search = { placeholders, truc: res.truc, atlas: res.atlas, t8: res.t8, five: res.five, cung: res.cung };
        ok = ok && J( res.truc ) === J( [ 'axis' ] ) && J( res.atlas ) === J( [ 'atlas' ] ) && J( res.t8 ) === J( [ 'vertebra_t8' ] )
          && same( res.five, [ 'vertebra_c5', 'vertebra_t5', 'vertebra_l5' ] ) && res.cung.includes( 'sacrum' ) && res.cung.every( ( id ) => [ 'sacrum', 'coccyx' ].includes( id ) ); // (the coccyx may come too: its search words name the sacrum)
      } else if ( section.id === 'trunk_view' ) {
        // the trunk view (brief 64): the spine's and the ribcage's searches in one list
        q( 't8', 't8' );
        q( 'kiem', 'mom mui kiem' );
        q( 'six', '6' );
        f.search = { placeholders, t8: res.t8, kiem: res.kiem, six: res.six };
        ok = ok && J( res.t8 ) === J( [ 'vertebra_t8' ] ) && J( res.kiem ) === J( [ 'xiphoid_process' ] )
          && same( res.six, [ 'vertebra_c6', 'vertebra_t6', 'rib_6_r', 'rib_6_l', 'cartilage.costal_6_r', 'cartilage.costal_6_l' ] );
      } else if ( section.id === 'leg_pelvis_view' ) {
        // the leg + pelvis view: both hip bones by name (once each), the leg's cuneiforms, the coccyx
        q( 'chau', 'xuong chau' );
        q( 'chem', 'chem' );
        q( 'cut', 'xuong cut' );
        f.search = { placeholders, chau: res.chau, chem: bare( res.chem ), cut: res.cut };
        ok = ok && same( res.chau, [ 'hip_bone_r', 'hip_bone_l' ] ) && J( bare( res.chem ) ) === J( [ 'medial_cuneiform', 'intermediate_cuneiform', 'lateral_cuneiform' ] )
          && res.cut.includes( 'coccyx' ) && res.cut.every( ( id ) => [ 'sacrum', 'coccyx' ].includes( id ) );
      } else if ( section.id === 'pelvis' ) {
        // the pelvis view: a name without tone marks finds both hip bones; an English name; the coccyx
        q( 'chau', 'xuong chau' );
        q( 'sacrum', 'sacrum' );
        q( 'cut', 'xuong cut' );
        f.search = { placeholders, chau: res.chau, sacrum: res.sacrum, cut: res.cut };
        ok = ok && same( res.chau, [ 'hip_bone_r', 'hip_bone_l' ] ) && res.sacrum.includes( 'sacrum' ) && res.sacrum.every( ( id ) => [ 'sacrum', 'coccyx' ].includes( id ) )
          && res.cut.includes( 'coccyx' ) && res.cut.every( ( id ) => [ 'sacrum', 'coccyx' ].includes( id ) ); // (the sacrum may come too: its search words name the coccyx)
      } else if ( section.id === 'thorax' ) {
        // the ribcage (brief 62): a name without tone marks, an English name, a number on the chips (both sides)
        q( 'kiem', 'mom mui kiem' );
        q( 'manubrium', 'manubrium' );
        q( 'six', '6' );
        f.search = { placeholders, kiem: res.kiem, manubrium: res.manubrium, six: res.six };
        ok = ok && J( res.kiem ) === J( [ 'xiphoid_process' ] ) && J( res.manubrium ) === J( [ 'manubrium' ] )
          && same( res.six, [ 'rib_6_r', 'rib_6_l', 'cartilage.costal_6_r', 'cartilage.costal_6_l' ] );
      } else {
        q( 'sixteen', '16' );
        q( 'three', '3' );
        const want3 = manifest.parts.filter( ( x ) => x.fdi && String( x.fdi ).includes( '3' ) ).map( ( x ) => x.id );
        const alias = {};
        const pre = manifest.parts.filter( ( x ) => x.fdi && [ 4, 5 ].includes( x.fdi % 10 ) ).map( ( x ) => x.id ), mol = manifest.parts.filter( ( x ) => x.fdi && [ 6, 7 ].includes( x.fdi % 10 ) ).map( ( x ) => x.id );
        const words = new Map();
        for ( const n of findOf( ( x ) => !! x.part ) ) for ( const w of n.find ) { if ( ! words.has( w ) ) words.set( w, [] ); words.get( w ).push( n.part ); }
        for ( const [ w, parts ] of words ) alias[ w ] = [ same( q( 'w', w ), parts ), parts.length, same( parts, pre ) ? 'premolars' : same( parts, mol ) ? 'molars' : '?' ];
        q( 'arch', nameOf( ui.groups.get( 'teeth_upper' ).names ) );
        const archCount = ui.groups.get( 'teeth' ).cnt.textContent;
        f.search = { placeholders, sixteen: res.sixteen, three: res.three.length, alias, arch: res.arch.length, archCount };
        ok = ok && J( res.sixteen ) === J( [ 'tooth_16' ] ) && same( res.three, want3 ) && Object.keys( alias ).length === 3 && Object.values( alias ).every( ( x ) => x[ 0 ] && x[ 1 ] === 8 && x[ 2 ] !== '?' )
          && res.arch.length === 14 && archCount === '14';
      }
      search( 'zzqxw' );
      const none = shownRows().length === 0 && visible( $( 'parts-none' ) );
      search( '' );
      await frame();
      const back = { open: [ ...ui.groups.keys() ].filter( ( id ) => ui.isOpen( id ) ), eyes: [ ...ui.groups.values() ].filter( ( g ) => visible( g.eye ) ).length, filtering: root.classList.contains( 'filtering' ), none: $( 'parts-none' ).hidden };
      f.search.none = none;
      f.search.back = back;
      test( 'one search box ("a name or a number" in both languages); names without tone marks, numbers on the chip and the search words, the file\'s extra words, counts of matches; group eyes, chevrons and intros hidden meanwhile; clearing restores the open rows',
        ok && placeholders[ 0 ] !== placeholders[ 1 ] && placeholders.every( ( p ) => p && ! /răng|tooth/i.test( p ) ) && none && J( back.open ) === J( [ want.top[ 0 ] ] ) && back.eyes === ( want.eyesBack ?? want.top.length - ( want.loose ? 1 : 0 ) ) && ! back.filtering && back.none, f.search );
    }

    // 7b. (2026-12-23) a text that fits most of the list: its first rows at once, the others as the student comes to
    // their end (js/tree.js _showFound); the counts say them all from the start
    {
      setOpen( [] );
      const lines = () => [ ...root.querySelectorAll( '.tr' ) ].filter( visible ).length;
      const fits = () => [ ...ui.rows.values() ].filter( ( r ) => r.fits ), shown = () => fits().filter( ( r ) => visible( r.el ) ).length; // (not rowVisible: it shows the row first)
      const counted = () => [ ...ui.groups.values() ].filter( ( g ) => ! g.parent ).reduce( ( n, g ) => n + Number( g.cnt.textContent ), 0 );
      search( 'n' );
      const first = lines(), parts = [ shown() ], said = [ counted() ], most = Math.max( 0, ...[ ...ui.branches.values() ].map( ( b ) => b.rows.length ) );
      let turns = 0;
      for ( ; ui.walk && turns < 600; turns ++ ) { ui.last.scrollIntoView( { block: 'end' } ); await frame(); await frame(); }
      parts.push( shown(), fits().length );
      said.push( counted() );
      f.broad = { first, all: lines(), parts, said, most, turns, left: !! ui.walk };
      test( 'a text that fits most of the list shows its first rows at once and the others as the list is scrolled to its end; the counts are the same all along',
        first >= Math.min( 60, f.broad.all ) && first <= 60 + most + 1 && ! ui.walk && parts[ 1 ] === parts[ 2 ] && said[ 0 ] === said[ 1 ], f.broad );
      search( '' );
      await frame();
    }

    // 10. the row's selector of the older cases still works: a tap on the name selects the part
    {
      const taps = [];
      for ( const id of want.taps ) {
        viewer.select( null );
        ui.reveal( id, false );
        const name = document.querySelector( `#parts-tree .tr-part[data-id="${ id }"] .part-name` );
        name?.click();
        await frame();
        taps.push( [ id, !! name, viewer.selected === id, ui.rows.get( id ).el.classList.contains( 'on' ), ui.ancestors( id ).every( ( g ) => ui.isOpen( g ) ) ] );
      }
      viewer._stepTween?.( Infinity );
      viewer.select( null );
      f.taps = taps;
      test( 'the selector "#parts-tree .tr-part[data-id] .part-name" still finds every row; a tap selects the part, fills its row and opens the rows above it', taps.every( ( x ) => x.slice( 1 ).every( Boolean ) ), taps );
    }

    // 11. the remembered open rows survive a language switch; unknown ids are dropped
    {
      setOpen( [] );
      const a = want.top[ 0 ], b = Object.keys( want.counts ).find( ( id ) => ui.groups.get( id ).node.kind === 'group' );
      ui.groups.get( a ).chev.click();
      // (a row already open is not tapped again: on the spine the group's parent is the region opened just above)
      const tapOpen = ( id ) => { if ( ! ui.isOpen( id ) ) ui.groups.get( id ).chev.click(); };
      tapOpen( ui.groups.get( b ).parent.node.id );
      if ( ui.groups.get( b ).parent.parent ) tapOpen( ui.groups.get( b ).parent.parent.node.id );
      ui.groups.get( b ).names && ui.groups.get( b ).nm.click();
      const opened = [ ...ui.userOpen ].sort();
      const saved = ( JSON.parse( app.savedSettings || '{}' ).open?.[ section.id ] || [] ).slice().sort();
      await setLangTo( was.lang === 'vi' ? 'en' : 'vi' );
      const other = [ ...ui.groups.keys() ].filter( ( id ) => ui.isOpen( id ) ).sort();
      const name2 = ui.groups.get( a ).nm.textContent;
      await setLangTo( was.lang );
      const name1 = ui.groups.get( a ).nm.textContent;
      ui.build( ui.data, [ a, 'nope', 'cranial', '-nope:bone' ] );
      const rebuilt = [ ...ui.userOpen ];
      f.remember = { opened, saved, other, names: [ name1, name2 ], rebuilt };
      test( 'rows opened by taps are saved and stay open over a language switch (names change, no second names); unknown and older ids are dropped',
        opened.length >= ( want.openMin || 3 ) && J( opened ) === J( saved ) && J( other ) === J( opened ) && name1 !== name2 && ui.groups.get( a ).sub.textContent === '' && J( rebuilt ) === J( [ a ] ), f.remember );
    }

    // 13. the rows were built once, when the file arrived
    {
      const q = new URLSearchParams( location.search ), asked = q.get( 'drawer' ) === '1' || q.get( 'panel' ) === 'parts';
      f.builds = { atStart: out.treeBuildsAtStart ?? app.tree.builds, asked };
      test( 'the rows were built once after the file arrived (no flat list first)', asked ? f.builds.atStart <= 2 : f.builds.atStart === 1, f.builds );
    }
  } catch ( e ) {
    test( 'exception', false, ( e && e.stack ) ? String( e.stack ).slice( 0, 500 ) : String( e ) );
  } finally {
    search( was.text );
    viewer.select( null );
    viewer.showAll?.();
    if ( getLang() !== was.lang ) await setLangTo( was.lang );
    setOpen( was.open );
    app.state.open = was.saved;
    app.setPartsOpen( was.drawer );
    await frame();
  }
}
