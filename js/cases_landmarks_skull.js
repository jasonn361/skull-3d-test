// Self-test cases for the skull landmarks (step 1: the sutures and the points). One card may lie
// on several bones (model.card); these check the data, the colours, the regions at each level,
// a tap on a suture, the names in both languages and the level change that reads a regions file.
import { decodeBytes, decodeRuns } from './regions.js';
import { t } from './i18n.js';
import { checkTypicalAreas } from './cases_landmarks.js';

const $ = ( id ) => document.getElementById( id );
const wait = ( ms ) => new Promise( ( resolve ) => setTimeout( resolve, ms ) );
const LEVELS = [ 'full', 'medium', 'low' ];

async function until( ready, limit = 8000 ) {
  const end = performance.now() + limit;
  while ( ! ready() && performance.now() < end ) await wait( 35 );
  return !! ready();
}

export async function runCases( app, { check, stage, out } ) {
  const { viewer } = app;
  stage( 'skull landmarks: data' );
  await app.featuresReady;
  const feature = app.landmarks;
  const evidence = out.landmarks_skull = { cases: {} };
  const test = ( name, ok, detail ) => {
    evidence.cases[ name ] = !! ok;
    check( name, ok, detail === undefined ? undefined : JSON.stringify( detail ) );
  };
  test( 'skull landmarks: the feature initialises', !! feature );
  if ( ! feature ) return;
  // the skull by itself brings other members (the ear bones, ...): of the list, the skull's own file is the one tested here
  const url = app.section.landmarksUrl, base = new URL( Array.isArray( url ) ? url.find( ( u ) => /\bskull\/landmarks\.json/.test( u ) ) : url, document.baseURI );
  const file = await fetch( base, { cache: 'no-cache' } ).then( ( r ) => r.json() ).catch( () => null );
  const entries = file?.landmarks || [];
  test( 'skull landmarks: landmarks.json lists entries and one regions file per level', entries.length > 0
    && LEVELS.every( ( level ) => typeof file.regions_files?.[ level ] === 'string' ), { entries: entries.length, files: file?.regions_files } );

  // every entry has a card; every landmark card of the skull has an entry
  const cards = app.contentReady ? await app.contentReady : null;
  const noCard = entries.filter( ( entry ) => feature.byId.get( entry.id )?.card?.id !== ( entry.card || entry.id ) ).map( ( entry ) => entry.id );
  // (steps 2-3: every landmark card of a skull bone, not only the sutures and points)
  const onSkull = ( card ) => [ card.part, card.part + '_r', card.part + '_l' ].some( ( id ) => viewer.parts.has( id ) );
  const skullCards = cards ? [ ...cards.cards.values() ].filter( ( card ) => card.type === 'landmark' && onSkull( card ) ) : [];
  const noEntry = skullCards.filter( ( card ) => ! feature.byCard.has( card.id ) ).map( ( card ) => card.id );
  const joints = skullCards.filter( ( card ) => card.id.startsWith( 'joint.' ) ).length;
  const points = skullCards.filter( ( card ) => card.id.startsWith( 'point.' ) ).length;
  const others = skullCards.length - joints - points;
  test( 'skull landmarks: every entry has its card and every skull landmark card has an entry', ! noCard.length && ! noEntry.length && skullCards.length > 0,
    { noCard, noEntry, joints, points, others } );
  evidence.counts = { entries: entries.length, cards: skullCards.length, joints, points, others };

  // the colour belongs to the card: its left and right (and every bone's) entries share it
  const split = [];
  for ( const [ id, list ] of feature.byCard ) {
    const colours = new Set( list.map( ( entry ) => feature.regions.colourOf( entry.id ) ) );
    if ( colours.size !== 1 || colours.has( null ) ) split.push( id );
  }
  test( 'skull landmarks: every entry of a card (left, right, each bone) has the same colour', ! split.length, { split } );

  // step 5: a drawn opening (no hole in the model) says so on its card; a few other cards do not
  const drawnCards = skullCards.filter( ( card ) => card.drawn );
  const plainCards = skullCards.filter( ( card ) => ! card.drawn ).slice( 0, 6 );
  const wrongDrawn = [];
  for ( const card of [ ...drawnCards, ...plainCards ] ) {
    const entry = feature.byCard.get( card.id )?.[ 0 ];
    if ( ! entry ) continue;
    const line = feature.landmarkCard( entry ).querySelector( '.landmark-drawn' );
    if ( !! line !== !! card.drawn || ( line && line.textContent !== t( 'landmark_drawn' ) ) ) wrongDrawn.push( card.id );
  }
  test( 'skull landmarks: every drawn opening says so on its card, and other cards do not', drawnCards.length > 0 && ! wrongDrawn.length,
    { drawn: drawnCards.map( ( card ) => card.id ), wrong: wrongDrawn } );

  // the joint cards are relation entities; each bone an articulates_at row names wears that seam
  stage( 'skull landmarks: seams and relations' );
  const relations = await app.relationsReady;
  const index = relations?.index;
  const jointCards = skullCards.filter( ( card ) => card.id.startsWith( 'joint.' ) );
  const notEntity = jointCards.filter( ( card ) => ! index?.entity( card.id ) ).map( ( card ) => card.id );
  const missing = [];
  let named = 0;
  for ( const row of index?.rows || [] ) {
    if ( row.type !== 'articulates_at' || ! feature.byCard.has( row.b ) || ! row.b.startsWith( 'joint.' ) ) continue;
    const bone = index.boneOf( row.a );
    if ( ! bone ) continue;
    const parts = [ bone, bone + '_l', bone + '_r' ].filter( ( id ) => viewer.parts.has( id ) );
    for ( const part of parts ) {
      named ++;
      if ( ! feature.entryFor( row.b, part ) ) missing.push( row.b + '@' + part );
    }
  }
  test( 'skull landmarks: the suture cards are relation entities and every bone a relation names wears the seam', !! index && ! notEntity.length && named > 0 && ! missing.length,
    { notEntity, named, missing } );

  // no empty region at any level (the files of the levels not in use are read here directly)
  stage( 'skull landmarks: regions at each level' );
  const empty = [], sizes = {};
  for ( const level of LEVELS ) {
    const url = new URL( file.regions_files[ level ], base );
    const started = performance.now();
    const response = await fetch( url, { cache: 'no-cache' } );
    const text = await response.text();
    const data = JSON.parse( text );
    sizes[ level ] = { bytes: text.length, ms: Math.round( performance.now() - started ) };
    const limit = app.manifest.levels[ level ].triangles;
    for ( const entry of entries ) {
      const packed = data.marks?.[ entry.id ]?.[ level ];
      if ( entry.region === 'line' ) {   // a drawn landmark: lines of points (six numbers each) and a half width, no triangles
        const lists = packed ? ( packed.l || packed.d ) : null;
        const fine = packed && packed.w > 0 && Array.isArray( lists ) && lists.length > 0 && ! packed.t && ! ( packed.l && packed.d )
          && lists.every( ( flat ) => flat.length >= 6 && flat.length % 6 === 0 && flat.every( Number.isFinite ) );
        if ( ! fine ) empty.push( entry.id + '@' + level + ' (drawn)' );
        continue;
      }
      if ( packed?.l || packed?.d ) { empty.push( entry.id + '@' + level + ' (lines without region: line)' ); continue; }
      const tris = packed ? decodeRuns( packed.t ) : [];
      const inside = packed ? decodeBytes( packed.g ).some( ( value ) => value < 0 ) : false;
      if ( ! tris.length || ! inside || tris[ tris.length - 1 ] >= limit ) empty.push( entry.id + '@' + level );
    }
  }
  evidence.files = sizes;
  test( 'skull landmarks: every entry has a region with an inside at full, medium and low', ! empty.length, { empty: empty.slice( 0, 20 ), count: empty.length } );

  const original = { lang: app.state.lang, level: viewer.level, spreadOnSelect: viewer.spreadOnSelect };
  viewer.spreadOnSelect = false;
  const reset = () => {
    viewer.cancelApartSoon?.();
    viewer.setApart?.( false, 0 );
    viewer.showAll();
    feature.closeLandmark();
    viewer.select( null );
    viewer.reset( 0 );
  };
  try {
    // a tap on a suture of the left parietal bone names that suture
    stage( 'skull landmarks: a tap on a suture' );
    reset();
    const bone = 'parietal_bone_l';
    viewer.select( bone );
    $( 'card-tab-landmarks' )?.click();
    feature.sync();
    await until( () => feature.regions.overlay?.part === bone );
    const picked = {};
    for ( const card of [ 'joint.coronal_suture', 'joint.sagittal_suture', 'joint.lambdoid_suture' ] ) {
      const entry = feature.entryFor( card, bone );
      picked[ card ] = tapInside( feature.regions, entry?.id );
    }
    test( 'skull landmarks: a tap inside a suture on the left parietal bone names that suture', Object.entries( picked ).every( ( [ card, got ] ) => feature.byId.get( got )?.card.id === card ),
      picked );

    // the Landmarks tab lists the bone's sutures and points, in Vietnamese and in English
    const rowsOk = ( lang ) => {
      const rows = [ ...document.querySelectorAll( '#card-panel-landmarks .landmark-row' ) ];
      const want = ( feature.byPart.get( bone ) || [] ).filter( ( entry ) => feature.entitled( entry ) );
      const bad = want.filter( ( entry ) => {
        const row = rows.find( ( item ) => item.dataset.landmarkId === entry.id );
        const name = entry.card.names[ lang ] || entry.card.names.en;
        return ! row || ! row.textContent.includes( name );
      } ).map( ( entry ) => entry.id );
      return { rows: rows.length, want: want.length, bad };
    };
    const langButton = ( lang ) => document.querySelector( `#lang-seg button[data-lang="${ lang }"]` );
    langButton( 'vi' )?.click();
    $( 'card-tab-landmarks' )?.click();
    await wait( 60 );
    const vi = rowsOk( 'vi' );
    langButton( 'en' )?.click();
    $( 'card-tab-landmarks' )?.click();
    await wait( 60 );
    const en = rowsOk( 'en' );
    test( 'skull landmarks: the Landmarks tab of the left parietal bone shows its names in Vietnamese and in English',
      vi.want > 0 && vi.rows >= vi.want && ! vi.bad.length && ! en.bad.length, { vi, en } );
    langButton( original.lang )?.click();

    // a level whose regions file is not read yet: the overlay comes back after reading it
    stage( 'skull landmarks: a level change reads its regions file' );
    viewer.select( bone );
    $( 'card-tab-landmarks' )?.click();
    feature.sync();
    const levelTimes = {};
    for ( const level of [ 'low', 'medium', 'full', original.level ] ) {
      if ( ! level || viewer.level === level ) continue;
      const wasLoaded = feature.regions.loaded.has( level );
      const started = performance.now();
      await app.setLevel( level );
      const ok = await until( () => feature.regions.overlay?.level === level && feature.regions.overlay.part === bone, 15000 );
      levelTimes[ level ] = { ok, wasLoaded, ms: Math.round( performance.now() - started ) };
    }
    evidence.levels = levelTimes;
    test( 'skull landmarks: after each level change the bone wears its regions again', Object.values( levelTimes ).every( ( item ) => item.ok ), levelTimes );
    const reads = performance.getEntriesByType( 'resource' ).filter( ( item ) => /landmark_regions_/.test( item.name ) )
      .map( ( item ) => ( { file: item.name.split( '/' ).pop().split( '?' )[ 0 ], ms: Math.round( item.duration ), bytes: item.encodedBodySize || item.transferSize || 0 } ) );
    evidence.reads = reads;

    // the selected landmark's region is drawn over every region that overlaps it, and goes back to its place when deselected
    stage( 'skull landmarks: the selected region lies on top' );
    {
      const regions = feature.regions;
      const rows = [];
      let proven = 0;
      for ( const bone of [ 'tooth_16', 'tooth_11', 'frontal_bone', 'parietal_bone_l', 'occipital_bone', 'sphenoid_bone', 'maxilla_r', 'mandible' ] ) {
        if ( ! viewer.parts.has( bone ) ) continue;
        reset();
        viewer.select( bone );
        await wait( 150 );
        feature.clearSelection();
        feature.family = null;
        feature.sync();
        const o = regions.overlay;
        if ( ! o ) continue;
        // a pair that overlaps: the one drawn first (lower z) is the one that must come out on top
        let pair = null;
        const shown = o.shown;
        for ( let i = 0; i < shown.length && ! pair; i++ ) {
          for ( let j = i + 1; j < shown.length && ! pair; j++ ) {
            const a = o.cuts.get( shown[ i ].id ), b = o.cuts.get( shown[ j ].id );
            if ( a && b && [ ...a.at.keys() ].some( ( face ) => b.at.has( face ) ) ) pair = [ shown[ i ].id, shown[ j ].id ];
          }
        }
        if ( ! pair ) {
          // teeth show one family at a time: the thirds of the crown overlap by a triangle
          const fam = feature.byId.get( 'tooth.middle_third@' + bone ) ? [ 'tooth.cervical_third@' + bone, 'tooth.middle_third@' + bone ] : null;
          if ( fam ) { feature.family = 'crown_thirds'; feature.sync(); pair = fam; }
        }
        const none = regions.overlay;
        const before = { groups: none.mesh.geometry.groups.length, last: none.last };
        if ( ! pair || ! none.index.has( pair[ 0 ] ) ) { rows.push( { bone, pair: null } ); continue; }
        feature.select( pair[ 0 ], { source: 'url', ms: 0 } );
        viewer.renderNow();
        const on = regions.overlay, groups = on.mesh.geometry.groups;
        const total = on.mesh.geometry.getAttribute( 'position' ).count;
        const from = on.starts.get( pair[ 0 ] ), length = on.cuts.get( pair[ 0 ] ).corners.length;
        const last = groups[ groups.length - 1 ];
        const covers = groups.reduce( ( n, g ) => n + g.count, 0 ) === total;
        const other = on.index.has( pair[ 1 ] ) ? on.starts.get( pair[ 1 ] ) : null;
        const topmost = on.last === pair[ 0 ] && last.start === from && last.count === length && covers
          && ( other === null || groups.findIndex( ( g ) => other >= g.start && other < g.start + g.count ) < groups.length - 1 );
        feature.clearSelection();
        feature.sync();
        const back = regions.overlay;
        const normal = back.last === null && back.mesh.geometry.groups.length === 1 && back.mesh.renderOrder === 6;
        rows.push( { bone, pair, topmost, normal, before } );
        if ( topmost && normal ) proven++;
      }
      test( 'regions: a selected landmark is drawn last, over a region that overlaps it (its triangles are the last group of the one overlay mesh, same buffers), and deselected the order is the normal one again; shown for a tooth and for other bones',
        rows.some( ( r ) => r.pair && r.bone.startsWith( 'tooth' ) ) && proven >= 1 && rows.every( ( r ) => ! r.pair || ( r.topmost && r.normal ) ), rows );
    }

    // the openings that lie elsewhere in every person (parietal, mastoid and zygomaticofacial foramina)
    stage( 'skull landmarks: typical areas (a place that varies)' );
    reset();
    await checkTypicalAreas( app, feature, test, evidence );
  } finally {
    // the card's tab is kept from part to part: back to the Overview for the cases that follow
    if ( ! viewer.selected ) viewer.select( 'parietal_bone_l' );
    $( 'card-tab-overview' )?.click();
    reset();
    if ( viewer.level !== original.level && original.level ) await app.setLevel( original.level );
    if ( app.state.lang !== original.lang ) langButtonClick( original.lang );
    viewer.spreadOnSelect = original.spreadOnSelect;
  }
}

function langButtonClick( lang ) { document.querySelector( `#lang-seg button[data-lang="${ lang }"]` )?.click(); }

// the entry under the deepest triangle of a region that no other painted region shares
function tapInside( regions, id ) {
  const o = regions.overlay;
  const cut = id && o?.cuts.get( id );
  if ( ! cut ) return null;
  const others = [ ...o.cuts.entries() ].filter( ( [ key ] ) => key !== id ).map( ( [ , value ] ) => value );
  const order = [ ...cut.tris.keys() ].map( ( n ) => ( { n, g: cut.g[ n * 3 ] + cut.g[ n * 3 + 1 ] + cut.g[ n * 3 + 2 ] } ) ).sort( ( a, b ) => a.g - b.g );
  const position = o.mesh.parent.geometry.getAttribute( 'position' );
  for ( const { n } of order ) {
    const face = cut.tris[ n ];
    if ( others.some( ( other ) => other.at.has( face ) ) ) continue;
    const local = { x: 0, y: 0, z: 0 };
    for ( let c = 0; c < 3; c++ ) {
      const v = cut.corners[ n * 3 + c ];
      local.x += position.getX( v ) / 3; local.y += position.getY( v ) / 3; local.z += position.getZ( v ) / 3;
    }
    const point = o.mesh.position.clone().set( local.x, local.y, local.z );
    return regions.regionOnFace( face, point );
  }
  return null;
}
