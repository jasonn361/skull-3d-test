// Pass 2 checks shared by both lower-limb self-test viewports.
import { Raycaster, Vector3 } from 'three';
import { readJson as joinedJson } from './joined.js'; // brief 64: a file address may be a list (a region made of other regions)
import { fill, getLang, nameOf, t } from './i18n.js';
import { decodeBytes, decodeRuns, valueAt } from './regions.js';

const $ = ( id ) => document.getElementById( id );
const wait = ( ms ) => new Promise( ( resolve ) => setTimeout( resolve, ms ) );
const idOf = ( result ) => typeof result === 'string' ? result : result?.id || null;
const found = ( ids, id ) => ids.some( ( item ) => idOf( item ) === id );
const sameIds = ( a, b ) => [ ...a ].sort().join() === [ ...b ].sort().join();
const depthControl = ( depth ) => document.querySelector( `#depth-seg button[data-depth="${ depth }"]` );
const distance = ( a, b ) => Math.hypot( a.x - b.x, a.y - b.y );
const notice = () => $( 'notice' ).firstElementChild;
const currentCard = () => document.querySelector( '#card-panel-landmarks .landmark-card[data-landmark-id]' );

// the number of landmarks: the length of models/<region>/landmarks.json (read once by runCases)
let LANDMARK_COUNT = 0;

// the ids each region's cases use (brief 41: the arm runs the leg's cases on its own bones)
const REGION_IDS = {
  lower_limb: {
    part: 'hip_bone_r', search: 'femur.fovea', tap: 'hip_bone.ischial_tuberosity', onModel: 'hip_bone.ilium',
    away: { lateral: [ 'hip_bone.iliac_fossa' ], medial: [ 'hip_bone.lunate_surface', 'hip_bone.acetabular_fossa' ] },
    awayWords: 'the iliac fossa from outside, the acetabulum from inside',
    lists: /metatarsal|phalanx|cuneiform|sesamoid/, listsMin: 23, listsWords: 'every metatarsal, phalanx, cuneiform and the sesamoids',
    covered: 'femur.fovea', coveredWords: 'the covered fovea opens its femur alone', whole: 'leg',
    area: 'femur.patellar_surface', areaWords: 'the patellar surface', areaBone: 'femur',
  },
  upper_limb: {
    part: 'humerus_r', search: 'humerus.greater_tubercle', tap: 'humerus.deltoid_tuberosity', onModel: 'humerus.head',
    away: { lateral: [ 'humerus.medial_epicondyle' ], medial: [ 'humerus.lateral_epicondyle', 'humerus.greater_tubercle' ] },
    awayWords: 'the medial epicondyle from outside, the lateral epicondyle and greater tubercle from inside',
    lists: /metacarpal|phalanx_hand|scaphoid|lunate|triquetrum|pisiform|trapezi|trapezoid|capitate|hamate/, listsMin: 27,
    listsWords: 'every carpal, metacarpal and phalanx of the hand',
    covered: 'ulna.radial_notch', coveredWords: 'the covered radial notch opens its ulna alone', whole: 'arm',
    area: 'humerus.trochlea', areaWords: 'the trochlea', areaBone: 'humerus',
  },
  // the spine (lead integration 2026-12-15): the example lumbar vertebra; a paired feature has its area on both sides
  vertebral_column: {
    part: 'vertebra_l3', search: 'vertebra_l3.mammillary_process', tap: 'vertebra_l3.spinous_process', onModel: 'vertebra_l3.body',
    away: { lateral: [ 'vertebra_l3.vertebral_foramen' ], medial: [ 'vertebra_l3.vertebral_foramen' ] },
    awayWords: 'the vertebral foramen from either side',
    lists: /^(atlas|axis|vertebra_[ctl]\d+|sacrum|coccyx)$/, listsMin: 26, listsWords: 'every vertebra, the sacrum and the coccyx',
    covered: 'atlas.facet_for_dens', coveredWords: 'the covered facet for the dens opens its atlas alone', whole: 'column', solo: true,
    // a short vertebra: fewer names fit per view than on a long limb bone
    namesMin: 1, namesTotal: 8, tapsMin: 4,
    area: 'vertebra_l3.body', areaWords: 'the body of L3', areaBone: 'vertebra_l3',
  },
  // the ribcage (brief 62, 2026-12-16): the labelled example rib, the right sixth; both sides are real parts, so a
  // landmark id carries its side (rib_6_r.tubercle) and its card the content id (rib_6.tubercle)
  thorax: {
    part: 'rib_6_r', search: 'rib_6_r.costal_groove', tap: 'rib_6_r.angle', onModel: 'rib_6_r.tubercle',
    away: { lateral: [], medial: [] },
    awayWords: 'none asked on a curved rib (its faces turn with the view)',
    lists: /^(rib_\d+_[rl]|manubrium|sternum_body|xiphoid_process)$/, listsMin: 27, listsWords: 'every rib and each part of the sternum',
    covered: 'rib_6_r.head', coveredWords: 'the covered head of the sixth rib opens its rib alone', whole: 'cage', solo: true,
    // a thin rib: fewer names fit per view than on a long limb bone
    namesMin: 1, namesTotal: 8, tapsMin: 4,
    // the costal groove lies on the lower inner face: seen from the side its mark sits on the rib's rim, where a
    // ray can pass beside the thin rib (the tap on its name still picks it: next case)
    missMax: 3,
    area: 'rib_6_r.body', areaWords: 'the body of the sixth rib', areaBone: 'rib_6_r',
  },
  // the pelvis view (2026-12-17, tools/pelvis): the leg's right hip bone as a guest, its mirror on the left, the sacrum
  // and the coccyx; its cases use the right hip bone as the leg's do
  pelvis: {
    part: 'hip_bone_r', search: 'hip_bone.ischial_spine', tap: 'hip_bone.ischial_tuberosity', onModel: 'hip_bone.ilium',
    away: { lateral: [ 'hip_bone.iliac_fossa' ], medial: [ 'hip_bone.lunate_surface', 'hip_bone.acetabular_fossa' ] },
    awayWords: 'the iliac fossa from outside, the acetabulum from inside',
    lists: /^(hip_bone_[rl]|sacrum|coccyx)$/, listsMin: 4, listsWords: 'both hip bones, the sacrum and the coccyx',
    covered: 'sacrum.auricular_surface', coveredWords: 'the covered auricular surface of the sacrum opens the sacrum alone', whole: 'pelvis',
    area: 'hip_bone.auricular_surface', areaWords: 'the auricular surface', areaBone: 'hip_bone',
    // the right hip bone seen from the left is hidden behind the left hip bone: its names show from the other three sides
    nameViews: [ 'front', 'right', 'back' ], plain: false,
  },
  // the trunk view (brief 64): the spine and the ribcage together; the ribcage's example rib, every bone of both in the lists
  trunk_view: {
    part: 'rib_6_r', search: 'rib_6_r.costal_groove', tap: 'rib_6_r.angle', onModel: 'rib_6_r.tubercle',
    away: { lateral: [], medial: [] },
    awayWords: 'none asked on a curved rib (its faces turn with the view)',
    lists: /^(atlas|axis|vertebra_[ctl]\d+|sacrum|coccyx|rib_\d+_[rl]|manubrium|sternum_body|xiphoid_process)$/, listsMin: 53,
    listsWords: 'every vertebra, the sacrum, the coccyx, every rib and each part of the sternum',
    covered: 'rib_6_r.head', coveredWords: 'the covered head of the sixth rib opens its rib alone', whole: 'trunk', solo: true,
    namesMin: 1, namesTotal: 8, tapsMin: 4, missMax: 3,
    area: 'rib_6_r.body', areaWords: 'the body of the sixth rib', areaBone: 'rib_6_r',
  },
};
let IDS = REGION_IDS.lower_limb;

async function until( ready, limit = 8000 ) {
  const end = performance.now() + limit;
  while ( ! ready() && performance.now() < end ) await wait( 35 );
  return !! ready();
}

export async function runCases( app, { check, stage, out } ) {
  const { viewer } = app;
  stage( 'landmark data and controls' );
  await app.featuresReady;
  const feature = app.landmarks;
  const evidence = out.landmarks = { cases: {} };
  const test = ( name, ok, detail ) => {
    evidence.cases[ name ] = !! ok;
    check( name, ok, detail === undefined ? undefined : JSON.stringify( detail ) );
  };
  IDS = REGION_IDS[ app.section.id ] || REGION_IDS.lower_limb;
  test( 'landmarks: optional lower-limb feature initialises', !! feature );
  if ( ! feature ) return;
  try {
    const file = await joinedJson( app.section.landmarksUrl );
    // (a page's list can name the far side of a joint of the page beside it: its bone or its card comes with that page)
    const here = new Set( [ ...feature.byId.values() ].map( ( x ) => x.card?.id ) );
    LANDMARK_COUNT = Array.isArray( file?.landmarks )
      ? file.landmarks.filter( ( x ) => viewer.parts.has( x.part ) && ( ! x.card || x.card === x.id || here.has( x.card ) ) ).length : 0;
  } catch { LANDMARK_COUNT = 0; }
  test( 'landmarks: models/' + app.section.id + '/landmarks.json lists landmarks', LANDMARK_COUNT > 0, { count: LANDMARK_COUNT } );
  const original = { depth: app.state.depth, global: app.state.landmarks, spreadOnSelect: viewer.spreadOnSelect };
  const asked = new URLSearchParams( location.search ).get( 'lm' );
  test( 'landmarks: Show landmarks is on unless it was turned off', asked !== null || app.state.landmarks === true, { state: app.state.landmarks } );
  viewer.spreadOnSelect = false;

  const reset = () => {
    viewer.cancelApartSoon();
    viewer.setApart( false, 0 );
    viewer.showAll();
    feature.closeLandmark();
    viewer.select( null );
    viewer.reset( 0 );
    app.setPartsOpen( false );
  };
  try {
    reset();
    await checkCatalogueAndSearch( app, feature, test, evidence );
    stage( 'landmark regions: data, painting, names, taps' );
    await checkRegions( app, feature, test, evidence );
    stage( 'landmark lists per bone' );
    reset();
    await checkLists( app, feature, test, evidence );
    stage( 'a covered landmark and its notice' );
    reset();
    await checkCovered( app, feature, test, evidence );
    stage( 'landmark attachment and level changes' );
    reset();
    await checkAttachmentAndLevels( app, feature, test, evidence );
    stage( 'typical areas (a place that varies)' );
    reset();
    await checkTypicalAreas( app, feature, test, evidence );
  } finally {
    reset();
    depthControl( original.depth || 'core' )?.click();
    const toggle = $( 'show-landmarks' );
    if ( toggle && Boolean( original.global ) !== ( toggle.getAttribute( 'aria-pressed' ) === 'true' ) ) toggle.click();
    viewer.spreadOnSelect = original.spreadOnSelect;
  }
}

async function checkCatalogueAndSearch( app, feature, test, evidence ) {
  const { byId, pins } = feature;
  const cardIds = [ ...byId.values() ].filter( ( item ) => item.card?.type === 'landmark' ).map( ( item ) => item.id );
  depthControl( 'all' ).click();
  const tree = app.tree.ui;
  const rows = [ ...tree.branches.values() ].filter( ( row ) => row.node.kind === 'part' ).flatMap( ( row ) => row.rows.map( idOf ) );
  const ids = [ ...byId.keys() ];
  evidence.catalogue = { expected: LANDMARK_COUNT, models: ids.length, cards: cardIds.length, treeRows: rows.length };
  test( 'landmarks: every landmark of landmarks.json has a card and a home tree row', ids.length === LANDMARK_COUNT && sameIds( ids, cardIds ) && sameIds( ids, rows ), evidence.catalogue );
  // nothing of the old dots: no point cloud hangs on any bone, the pin helper draws nothing
  let clouds = 0;
  for ( const part of app.viewer.parts.values() ) part.mesh?.traverse( ( node ) => { if ( node.isPoints ) clouds ++; } );
  test( 'landmarks: no dot pins are left (no point cloud on any bone, no pin or tint material)', clouds === 0
    && ! pins.material && ! pins.tintMaterial && ! pins.points && pins.byId.size === ids.length, { clouds } );

  const part = IDS.part;
  const all = feature.treeRows( { part, home: true } );
  const coreNames = all.filter( ( item ) => byId.get( idOf( item ) ).card.depth === 'core' );
  depthControl( 'core' ).click();
  const core = feature.treeRows( { part, home: true } ).filter( ( item ) => item.visible?.() !== false );
  test( 'landmarks: core depth omits all-only landmarks', all.length > core.length && core.length === coreNames.length
    && core.every( ( item ) => found( coreNames, idOf( item ) ) ), { core: core.length, all: all.length } );

  app.setPartsOpen( true );
  const field = $( 'parts-search' );
  const fovea = byId.get( IDS.search );
  const query = fovea.card.names.vi.normalize( 'NFD' ).replace( /[\u0300-\u036f]/g, '' ).replace( /\u0111/g, 'd' ).replace( /\u0110/g, 'D' );
  const put = ( value ) => { field.value = value; field.dispatchEvent( new Event( 'input', { bubbles: true } ) ); };
  put( query );
  const visible = ( el ) => el.getClientRects().length > 0;
  const selector = `#parts-tree button[data-landmark-id="${ IDS.search }"]`;
  const searched = () => [ ...document.querySelectorAll( selector ) ].find( visible );
  test( 'landmarks: tree search finds a Vietnamese name without tone marks', query !== fovea.card.names.vi && !! searched(), { visible: !! searched() } );
  test( 'landmarks: a landmark tree row has no eye', !! searched() && ! searched().querySelector( '.eye' ) );
  put( '' );
  app.setPartsOpen( false );
}

const boxesApart = ( a, b ) => a.r <= b.l || b.r <= a.l || a.b <= b.t || b.b <= a.t;

// brief 56: a landmark whose place varies (landmarks.json typical_area true) has a note in both
// languages and a patch at full, medium and low; it is drawn soft (its own pale, dashed patch over
// the bone; its stored region only takes taps), the note shows on its card and under its selected
// name in the page language only, and a question that asks for its place takes a tap anywhere in the usual area
const byIdName = ( feature, id ) => { const n = feature.byId.get( id ).card.names; return n[ getLang() ] || n.en; };

export async function checkTypicalAreas( app, feature, test, evidence ) {
  const { viewer } = app, { regions } = feature;
  let file = null;
  try { file = await joinedJson( app.section.landmarksUrl ); } catch { file = null; }
  const typical = ( file?.landmarks || [] ).filter( ( m ) => m.typical_area === true );
  const ev = evidence.typical = { ids: typical.map( ( m ) => m.id ) };
  if ( ! typical.length ) return;   // a section without typical areas has nothing to check here
  const levels = [ 'full', 'medium', 'low' ];
  const noNote = typical.filter( ( m ) => ! ( typeof m.note?.vi === 'string' && m.note.vi.trim() && typeof m.note?.en === 'string' && m.note.en.trim() && m.note.vi !== m.note.en ) ).map( ( m ) => m.id );
  const segs = regions.patchSegs;
  const noPatch = [];
  for ( const m of typical ) {
    const record = regions.byId.get( m.id ), patch = regions.patches[ m.id ];
    for ( const level of levels ) {
      const v = patch?.[ level ]?.v;
      const geometry = record?.soft && v ? regions._softGeometry( record, level ) : null;
      const pos = geometry?.getAttribute( 'position' );
      const ok = !! pos && pos.count === v.length / 3 && ( pos.count - 1 ) % segs === 0 && pos.count > segs
        && Array.from( pos.array ).every( Number.isFinite ) && patch.part === m.part;
      if ( ! ok ) noPatch.push( m.id + '@' + level );
    }
  }
  Object.assign( ev, { noNote, noPatch } );
  test( 'typical areas: every typical-area landmark has a note in Vietnamese and in English', ! noNote.length, { count: typical.length, noNote } );
  test( 'typical areas: every typical-area landmark has a patch at full, medium and low (drawn soft)', ! noPatch.length
    && typical.every( ( m ) => regions.byId.get( m.id )?.soft === true ), { noPatch } );

  // drawn soft: on its bone, its own patch (transparent, no depth write, offset and lifted off the
  // surface, drawn after the regions); its stored region is in the overlay for taps but never drawn
  const toggle = $( 'show-landmarks' );
  if ( toggle && toggle.getAttribute( 'aria-pressed' ) !== 'true' ) toggle.click();
  depthControl( 'all' ).click();
  const soft = [], cards = [], names = [];
  for ( const m of typical ) {
    feature.select( m.id, { source: 'list', ms: 0 } );
    feature.sync();
    viewer.renderNow();
    const o = regions.overlay, bone = viewer.parts.get( m.part ).mesh;
    const patch = o?.soft.find( ( x ) => x.id === m.id );
    const marks = o?.mesh.geometry.getAttribute( 'mark' );
    let hidden = !! marks && o.index.has( m.id );
    if ( hidden ) {
      const from = o.starts.get( m.id ), length = o.cuts.get( m.id ).corners.length;
      for ( let i = from; i < from + length; i++ ) if ( marks.getY( i ) < 4 ) { hidden = false; break; }
    }
    const mat = patch?.material, geo = patch?.mesh.geometry;
    const lift = geo ? new Vector3().fromBufferAttribute( geo.getAttribute( 'position' ), 0 ).distanceTo( new Vector3().fromArray( m.p ) ) : - 1;
    soft.push( { id: m.id, patch: !! patch, onBone: patch?.mesh.parent === bone, level: patch?.mesh.userData.level === viewer.level,
      soft: !! mat && mat.transparent && ! mat.depthWrite && mat.depthTest && mat.polygonOffset && patch.mesh.renderOrder > o.mesh.renderOrder,
      selected: mat?.uniforms.uState.value === 1, lift: Math.round( lift * 1e5 ) / 1e5, off: ( m.lod_gap_mm?.[ viewer.level ] || 0 ) / 1000, storedHidden: hidden } );
    // the note: on the card and under the selected name, in the page language only
    const lang = getLang(), other = lang === 'vi' ? 'en' : 'vi';
    const line = currentCard()?.querySelector( '.landmark-typical' );
    cards.push( { id: m.id, lang, card: line?.textContent === m.note[ lang ] && ! currentCard().textContent.includes( m.note[ other ] ) } );
    const label = regions.labels.find( ( x ) => x.record.id === m.id );
    const span = label?.text, after = span ? getComputedStyle( span, '::after' ) : null;
    names.push( { id: m.id, name: !! span && span.dataset.note === m.note[ lang ] && label.node.classList.contains( 'sel' )
      && after.display === 'block' && after.content === JSON.stringify( m.note[ lang ] ) && span.textContent === ( byIdName( feature, m.id ) ) } );
  }
  Object.assign( ev, { soft, cards, names } );
  test( 'typical areas: each is drawn soft on its bone (own patch: transparent, no depth write, offset, lifted 0.3 mm, over the regions; the stored region only takes taps)',
    soft.every( ( x ) => x.patch && x.onBone && x.level && x.soft && x.selected && x.storedHidden && Math.abs( x.lift - 0.0003 ) < 0.00002 + x.off ), soft );   // (off: how far a lighter model's bone lies from the detailed one there)
  test( 'typical areas: the note shows on the landmark card in the page language only', cards.every( ( x ) => x.card ), cards );
  test( 'typical areas: the note shows under the selected name on the model', names.every( ( x ) => x.name ), names );

  // the questions: books teach the usual place, so it is asked like any other. A tap straight on its middle is right, and one
  // on the landmark of the same bone that lies furthest from it is wrong
  const { model, engine } = app.review || {}, ray = new Raycaster(), asked = [], misjudged = [];
  const tapOn = ( place, target ) => {
    const mesh = viewer.parts.get( place.part ).mesh, n = new Vector3( ...place.n ); mesh.updateWorldMatrix( true, false );
    ray.set( mesh.localToWorld( new Vector3( ...place.p ).addScaledVector( n, 0.005 ) ), n.clone().negate().transformDirection( mesh.matrixWorld ) );
    const hit = ray.intersectObject( mesh, false )[ 0 ];
    const area = hit ? model.areaHit( target, place.part, mesh, hit.faceIndex, mesh.worldToLocal( hit.point.clone() ) ) : null;
    return { tap: { part: place.part.replace( /_[rl]$/, '' ), landmark: null, dist: null, anchor: null, area } };
  };
  for ( const m of typical ) {
    const q = engine?.q?.get( 'point_it.identity:' + ( m.card || m.id ) );
    if ( ! q ) continue;
    asked.push( m.id );
    const away = ( x ) => Math.hypot( ...x.p.map( ( c, i ) => c - m.p[ i ] ) );
    const far = file.landmarks.filter( ( x ) => x.part === m.part && x.n ).sort( ( a, b ) => away( b ) - away( a ) )[ 0 ];
    if ( ! engine.judge( q, tapOn( m, q.item ) ).ok || engine.judge( q, tapOn( far, q.item ) ).ok ) misjudged.push( m.id );
  }
  Object.assign( ev, { asked, misjudged } );
  test( 'typical areas: where the usual place is asked for, a tap on it is right and one far from it is wrong', ! misjudged.length, { asked, misjudged } );
}

async function checkRegions( app, feature, test, evidence ) {
  const { viewer } = app, { byId, regions } = feature;
  const global = $( 'show-landmarks' );
  test( 'landmarks: the Display row "Show landmarks" exists', !! global );
  if ( ! global ) return;

  // every landmark, every level: triangles, and somewhere below zero (inside)
  const empty = [];
  for ( const [ id, record ] of regions.byId ) {
    for ( const level of [ 'full', 'medium', 'low' ] ) {
      const packed = record.mark[ level ];
      if ( packed?.l || packed?.d ) {   // drawn as a fine band or a dot: places of six numbers each, a band two of them at least
        if ( ! ( packed.l || packed.d ).every( ( x ) => x.length % 6 === 0 && x.length >= 12 && x.every( Number.isFinite ) ) || ! ( packed.w > 0 ) ) empty.push( id + '@' + level );
        continue;
      }
      const tris = packed ? decodeRuns( packed.t ) : [];
      const inside = packed ? decodeBytes( packed.g ).some( ( value ) => value < 0 ) : false;
      const limit = app.manifest.levels[ level ].triangles;
      const edge = packed?.b ? decodeRuns( packed.b ) : null;   // (the triangles that a curved edge runs through, and their values)
      if ( edge && ( ! edge.length || edge[ edge.length - 1 ] >= limit || ! decodeBytes( packed.q ).some( ( value ) => value < 0 ) ) ) empty.push( id + '@' + level + ' (edge)' );
      if ( ! tris.length || ! inside || tris[ tris.length - 1 ] >= limit || tris.some( ( x, i ) => i && x <= tris[ i - 1 ] ) ) empty.push( id + '@' + level );
    }
  }
  evidence.regions = { landmarks: regions.byId.size, empty };
  test( 'regions: every landmark has a region with an inside at full, medium and low', regions.byId.size === LANDMARK_COUNT && byId.size === LANDMARK_COUNT && ! empty.length, evidence.regions );
  const colours = [ ...regions.byId.values() ].map( ( record ) => record.colour );
  test( 'regions: every landmark has a colour of the fixed palette', colours.every( ( c ) => regions.palette.includes( c ) ) && new Set( colours ).size >= 10, { used: new Set( colours ).size } );

  if ( global.getAttribute( 'aria-pressed' ) !== 'true' ) global.click();
  depthControl( 'core' ).click();
  test( 'regions: the overview paints nothing', ! regions.overlay && ! $( 'landmark-labels' ).childElementCount );
  const part = IDS.part, mesh = viewer.parts.get( part ).mesh;
  viewer.select( part );
  feature.sync();
  const own = feature.byPart.get( part );
  const core = own.filter( ( item ) => item.card.depth === 'core' );
  const first = regions.overlay;
  test( 'regions: a selected bone wears all its core landmarks, as one overlay on its own mesh', !! first && first.part === part
    && first.mesh.parent === mesh && sameIds( first.shown.map( ( r ) => r.id ), core.map( ( item ) => item.id ) ), { shown: first?.shown.length, core: core.length } );
  const builds = regions.builds;
  feature.sync(); feature.sync();
  viewer.renderNow();
  test( 'regions: the overlay is built once (a repeated sync builds nothing)', regions.builds === builds && regions.overlay === first );
  const material = regions.material;
  test( 'regions: the overlay is depth tested, writes no depth and is offset off the surface', material.depthTest && ! material.depthWrite
    && material.polygonOffset && material.polygonOffsetFactor === - 1 && material.polygonOffsetUnits === - 1 && first?.mesh.renderOrder === 6 );
  // neighbours on the bone differ in colour (regions that share a vertex)
  const marks = first ? first.mesh.geometry.getAttribute( 'mark' ) : null;
  test( 'regions: core regions are plain, none striped as extra', !! marks && ! Array.from( { length: marks.count }, ( _, i ) => marks.getY( i ) % 2 ).some( Boolean ) );
  // where the wash of one zone lies on that of another (a surface on the shaft), the lower one is not drawn until it is picked:
  // the two would mix to a colour that is neither's
  depthControl( 'all' ).click();
  const several = [ ...regions.byPart ].filter( ( [ name, records ] ) => viewer.parts.has( name ) && records.filter( ( r ) => r.zone ).length > 1 ).slice( 0, 8 );
  for ( const [ name ] of several ) {
    viewer.select( name );
    feature.sync();
    const o = regions.overlay, below = o && [ ...o.scraps.keys() ][ 0 ];
    if ( ! below ) continue;
    const kinds = o.mesh.geometry.getAttribute( 'mark' ), start = o.starts.get( below ), { tris } = o.cuts.get( below ), left = o.scraps.get( below ).length;
    const above = o.shown.slice( o.index.get( below ) + 1 ).filter( ( r ) => r.zone ).map( ( r ) => o.cuts.get( r.id ) );
    const under = ( t ) => above.some( ( cut ) => cut.at.has( t ) && valueAt( cut, cut.at.get( t ), 1 / 3, 1 / 3, 1 / 3 ) < 0 ), kind = ( i ) => kinds.getY( start + i ) >> 3;   // 1: drawn while it is picked, 2: at any other time
    const wrong = [ ...tris ].filter( ( t, i ) => ( under( t ) ? kind( i * 3 ) !== 1 : kind( i * 3 ) > 1 ) ).length + Array.from( { length: left }, ( _, i ) => kind( tris.length * 3 + i ) ).filter( ( k ) => k !== 2 ).length;
    test( 'regions: a zone does not tint those that lie on it, only what they leave of it is drawn until it is picked', [ ...tris ].some( under ) && ! wrong, { id: below, wrong, left: left / 3 } );
    break;
  }
  depthControl( 'core' ).click();
  viewer.select( part );
  feature.sync();

  depthControl( 'all' ).click();

  feature.sync();
  const all = regions.overlay;
  const marksAll = all?.mesh.geometry.getAttribute( 'mark' );
  const striped = new Set();
  if ( marksAll ) for ( let i = 0; i < marksAll.count; i++ ) if ( marksAll.getY( i ) % 2 === 1 ) striped.add( marksAll.getX( i ) );
  const extras = own.filter( ( item ) => item.card.depth !== 'core' );
  test( 'regions: All adds the extra landmarks of the bone, striped', !! all && all !== first && all.shown.length === own.length
    && striped.size === extras.length && extras.length > 0 && extras.every( ( item ) => striped.has( all.index.get( item.id ) ) ), { shown: all?.shown.length, striped: striped.size } );
  test( 'regions: the overlay of the Core set was freed', ! first?.mesh.parent );

  // names: the current language, never overlapping, in every view
  // (the spine: its neighbours above and below cover a vertebra in every view, so the vertebra is shown alone here,
  // as "Show only this part" or the spread on select do for her)
  if ( IDS.solo ) viewer.isolate( part );
  const names = { overlaps: [], counts: {}, wrong: [] };
  for ( const view of [ 'front', 'right', 'back', 'left', 'top' ] ) {
    viewer.view( view, 0 );
    viewer.focusPart( part, 0 );
    viewer.view( view, 0 );
    viewer.renderNow();
    regions._placeLabels( true );
    const shown = regions.labels.filter( ( label ) => label.shown );
    names.counts[ view ] = shown.length;
    const rects = shown.map( ( label ) => { const r = label.text.getBoundingClientRect(); return { id: label.record.id, l: r.left, t: r.top, r: r.right, b: r.bottom }; } );
    for ( let i = 0; i < rects.length; i++ ) for ( let j = i + 1; j < rects.length; j++ ) {
      if ( ! boxesApart( rects[ i ], rects[ j ] ) ) names.overlaps.push( view + ':' + rects[ i ].id + '/' + rects[ j ].id );
    }
    for ( const label of shown ) {
      const want = byId.get( label.record.id ).card.names;
      if ( label.text.textContent !== ( want[ getLang() ] || want.en ) ) names.wrong.push( label.record.id );
    }
  }
  evidence.names = names;
  const nMin = IDS.namesMin || 3, nTotal = IDS.namesTotal || 0, four = IDS.nameViews || [ 'front', 'right', 'back', 'left' ];
  test( 'regions: names are shown from the front, back and both sides, and none overlaps another in any view', four.every( ( view ) => names.counts[ view ] >= nMin )
    && four.reduce( ( n, view ) => n + names.counts[ view ], 0 ) >= nTotal && ! names.overlaps.length, names );
  test( 'regions: a name is the landmark name in the current language', ! names.wrong.length, names.wrong );
  const before = getLang(), other = before === 'vi' ? 'en' : 'vi';
  document.querySelector( `#lang-seg button[data-lang="${ other }"]` ).click();
  feature.sync();
  const swapped = regions.labels.length > 0 && regions.labels.every( ( label ) => {
    const want = byId.get( label.record.id ).card.names; return label.text.textContent === ( want[ other ] || want.en ); } );
  document.querySelector( `#lang-seg button[data-lang="${ before }"]` ).click();
  feature.sync();
  test( 'regions: the names follow the language switch', swapped && getLang() === before );

  // a name hides when its region faces away
  viewer.view( 'right', 0 ); viewer.renderNow(); regions._placeLabels( true );
  const lateral = new Set( regions.labels.filter( ( label ) => label.shown ).map( ( label ) => label.record.id ) );
  viewer.view( 'left', 0 ); viewer.renderNow(); regions._placeLabels( true );
  const medial = new Set( regions.labels.filter( ( label ) => label.shown ).map( ( label ) => label.record.id ) );
  test( 'regions: a region that faces away has no name (' + IDS.awayWords + ')',
    IDS.away.lateral.every( ( id ) => ! lateral.has( id ) ) && IDS.away.medial.every( ( id ) => ! medial.has( id ) ), { lateral: lateral.size, medial: medial.size } );

  // taps: on a region, on its name, beside the bone
  const taps = { region: [], name: [], missed: [] };
  for ( const view of [ 'right', 'left' ] ) {
    viewer.view( view, 0 ); viewer.renderNow(); regions._placeLabels( true );
    const rect = viewer.canvas.getBoundingClientRect();
    for ( const label of regions.labels.filter( ( item ) => item.shown ) ) {
      const id = label.record.id;
      const at = { x: rect.left + label.at.x, y: rect.top + label.at.y };
      const hit = viewer.pick( at.x, at.y );
      const got = hit === part ? regions.regionAt( at.x, at.y ) : null;
      // (one that lies under its smaller parts shows nowhere until it is picked: its point lies in one of those. A landmark
      // that only comes with all of them is striped: between the stripes the one below still shows, as a shaft under its surfaces)
      const through = ! label.record.extra && regions.byId.get( got )?.extra;
      if ( got === id ) taps.region.push( id ); else if ( ! label.record.under && ! through ) taps.missed.push( id + '>' + got );
      const mid = { x: rect.left + ( label.box.l + label.box.r ) / 2, y: rect.top + ( label.box.t + label.box.b ) / 2 };
      if ( feature.pickAt( mid.x, mid.y, viewer.pick( mid.x, mid.y ) ) === id ) taps.name.push( id );
    }
  }
  evidence.taps = { region: taps.region.length, name: taps.name.length, missed: taps.missed };
  const tMin = IDS.tapsMin || 9;
  test( 'regions: the point under a name mark is in that landmark region (the region drawn on top there)', taps.region.length >= tMin && taps.missed.length <= ( IDS.missMax || 2 ), evidence.taps );
  test( 'regions: a tap on a name picks its landmark', taps.name.length >= taps.region.length && taps.name.length >= tMin, evidence.taps );
  viewer.view( 'right', 0 ); viewer.renderNow(); regions._placeLabels( true );
  const target = regions.labels.find( ( label ) => label.shown && label.record.id === IDS.tap ) || regions.labels.find( ( label ) => label.shown );
  const rect = viewer.canvas.getBoundingClientRect();
  const point = target && { x: rect.left + target.at.x, y: rect.top + target.at.y };
  const act = point && feature.tapAction( point.x, point.y, viewer.pick( point.x, point.y ) );
  act?.();
  const id = target?.record.id;
  test( 'regions: a tap on a region selects that landmark and opens its card', typeof act === 'function' && feature.active === id
    && currentCard()?.dataset.landmarkId === id && $( 'card-tab-landmarks' ).getAttribute( 'aria-selected' ) === 'true', { id } );
  test( 'regions: the selected region is marked for the brighter, outlined drawing and its name is marked', regions.material.uniforms.uSel.value === regions.overlay.index.get( id )
    && regions.labels.filter( ( label ) => label.node.classList.contains( 'sel' ) ).map( ( label ) => label.record.id ).join() === id );
  test( 'landmark card: one language only (no second-language name line) and no review tag', ! currentCard()?.querySelector( '.landmark-alt' ) && ! /Đã đối chiếu|Cross-checked|Bản nháp|Draft/.test( currentCard()?.textContent || '' ) );
  const swatch = currentCard()?.querySelector( '.landmark-title .landmark-icon' );
  const rgb = ( hex ) => 'rgb(' + [ 1, 3, 5 ].map( ( i ) => parseInt( hex.slice( i, i + 2 ), 16 ) ).join( ', ' ) + ')';
  test( 'regions: the card title carries the swatch of the region colour', !! swatch && swatch.style.color === rgb( regions.colourOf( id ) ), { colour: regions.colourOf( id ) } );
  // beside the bone, away from every name: nothing
  let emptyPick = 'none tried';
  for ( const [ x, y ] of [ [ rect.left + 70, rect.top + 120 ], [ rect.left + 70, rect.bottom - 80 ], [ rect.right - 380, rect.top + 100 ] ] ) {
    if ( viewer.pick( x, y ) || regions.labelAt( x, y ) ) continue;
    emptyPick = feature.pickAt( x, y, null ) || feature.tapEmpty( x, y );
    break;
  }
  test( 'regions: empty space picks nothing', emptyPick === null, { emptyPick } );
  feature.closeLandmark();
  test( 'regions: back from the landmark, no region is marked', regions.material.uniforms.uSel.value === - 1 && ! feature.active );

  // the list rows carry the same colours
  $( 'card-tab-landmarks' ).click();
  const rows = [ ...document.querySelectorAll( '#card-panel-landmarks .landmark-list .landmark-row' ) ];
  test( 'regions: every list row has the swatch of its region colour', rows.length === own.length && rows.every( ( row ) =>
    row.querySelector( '.landmark-icon' ).style.color === rgb( regions.colourOf( row.dataset.landmarkId ) ) ), { rows: rows.length } );
  test( 'regions: the rows of the extra landmarks have the striped swatch', rows.filter( ( row ) => row.querySelector( '.landmark-icon' ).dataset.swatch === 'extra' ).length === extras.length );

  // Show landmarks off (Display, or the Landmarks tab's "Show on model" switch): nothing is painted,
  // on any tab and with a landmark open; the landmark's own "Show on model" paints it alone
  $( 'card-tab-overview' ).click();
  global.click();
  feature.sync();
  const offNone = ! regions.overlay;
  $( 'card-tab-landmarks' ).click();
  feature.sync();
  const tabSwitch = $( 'landmark-onmodel' );
  const tabOff = ! regions.overlay && tabSwitch?.getAttribute( 'aria-pressed' ) === 'false';
  feature.select( IDS.onModel, { source: 'pin', ms: 0 } );
  feature.sync();
  const openOff = ! regions.overlay;
  feature.showOnModel( IDS.onModel );
  const onlyOpen = regions.overlay?.shown.map( ( r ) => r.id ).join() === IDS.onModel
    && document.querySelector( '#card-panel-landmarks .landmark-show' )?.getAttribute( 'aria-pressed' ) === 'true';
  feature.showOnModel( IDS.onModel );
  const backOff = ! regions.overlay;
  test( 'regions: with Show landmarks off nothing is painted (Overview, Landmarks tab, an open landmark); Show on model paints the open landmark alone and a second press takes it off', offNone && tabOff && openOff && onlyOpen && backOff, { offNone, tabOff, openOff, onlyOpen, backOff } );
  feature.closeLandmark();
  $( 'card-tab-landmarks' ).click();
  $( 'landmark-onmodel' )?.click();
  const tabOn = global.getAttribute( 'aria-pressed' ) === 'true' && regions.overlay?.shown.length === own.length;
  test( 'regions: the Landmarks tab switch turns them all back on, and Display: Show landmarks with it', tabOn, { tabOn } );
  viewer.select( null );
  feature.sync();
  test( 'regions: deselecting the bone frees the overlay and the names', ! regions.overlay && ! $( 'landmark-labels' ).childElementCount );
}

async function checkLists( app, feature, test, evidence ) {
  const { viewer } = app, { byId, byPart } = feature;
  depthControl( 'all' ).click();
  const wrong = [], notes = {};
  const bones = [ ...viewer.parts.keys() ].filter( ( id ) => IDS.lists.test( id ) );
  for ( const part of bones ) {
    viewer.select( part );
    $( 'card-tab-landmarks' ).click();
    const rows = [ ...document.querySelectorAll( '#card-panel-landmarks .landmark-list .landmark-row' ) ].map( ( row ) => row.dataset.landmarkId );
    const own = ( byPart.get( part ) || [] ).map( ( item ) => item.id );
    if ( ! sameIds( rows, own ) || rows.some( ( id ) => byId.get( id ).part !== part ) ) wrong.push( part );
    const note = document.querySelector( '#card-panel-landmarks .landmark-note' );
    notes[ part ] = note?.dataset.note || null;
    if ( ! own.length && ( note?.dataset.note !== 'landmark_none' || note.textContent !== t( 'landmark_none' ) ) ) wrong.push( part + ':note' );
    if ( document.querySelector( '#card-panel-landmarks' ).textContent.includes( t( 'nothing_found' ) ) ) wrong.push( part + ':nothing_found' );
  }
  evidence.lists = { bones: bones.length, wrong };
  test( 'lists: ' + IDS.listsWords + ' list their own landmarks only; a bone without any says so', bones.length >= IDS.listsMin && ! wrong.length, evidence.lists );

  // the switch shows what it changes
  viewer.select( IDS.part );
  $( 'card-tab-landmarks' ).click();
  depthControl( 'core' ).click();
  const count = ( depth ) => document.querySelector( `#landmark-depth button[data-depth="${ depth }"] .landmark-count` )?.textContent;
  const own = byPart.get( IDS.part );
  const core = own.filter( ( item ) => item.card.depth === 'core' ).length;
  test( 'lists: the Core | All switch carries the counts of the bone', count( 'core' ) === String( core ) && count( 'all' ) === String( own.length ), { core: count( 'core' ), all: count( 'all' ) } );
  const coreRows = document.querySelectorAll( '#card-panel-landmarks .landmark-row' ).length;
  test( 'lists: a bone with extra landmarks has the switch and Core lists fewer rows than All', core < own.length && coreRows === core, { coreRows, core, all: own.length } );
  document.querySelector( '#landmark-depth button[data-depth="all"]' ).click();
  const flashed = document.querySelectorAll( '#card-panel-landmarks .landmark-row.lm-new' ).length;
  const rows = document.querySelectorAll( '#card-panel-landmarks .landmark-row' ).length;
  test( 'lists: switching to All lists the extra landmarks and flashes just those rows', rows === own.length && flashed === own.length - core && flashed > 0
    && feature.regions.overlay?.shown.length === own.length, { rows, flashed } );
  app.sectionCard.refresh?.();
  $( 'card-tab-overview' ).click(); $( 'card-tab-landmarks' ).click();
  test( 'lists: the flash is not repeated by a later redraw', document.querySelectorAll( '#card-panel-landmarks .landmark-row.lm-new' ).length === 0 );
  // a bone whose landmarks are all core has no switch (Core and All are the same there) and lists them all
  const plain = [ ...byPart ].find( ( [ , items ] ) => items.length && items.every( ( item ) => item.card.depth === 'core' ) )?.[ 0 ];
  viewer.select( plain );
  $( 'card-tab-landmarks' ).click();
  depthControl( 'core' ).click();
  // (IDS.plain false: the region has no such bone, the pelvis: every bone there has an extra landmark; checked to stay so)
  if ( IDS.plain === false ) test( 'lists: no bone of this region has only core landmarks (so none drops the Core | All switch)', ! plain, { plain } );
  else test( 'lists: a bone whose landmarks are all core has no Core | All switch and lists them all, with no note', !! plain
    && ! document.querySelector( '#landmark-depth' ) && ! document.querySelector( '#card-panel-landmarks .landmark-note' )
    && document.querySelectorAll( '#card-panel-landmarks .landmark-row' ).length === byPart.get( plain ).length, { plain } );
  depthControl( 'all' ).click();

  // a landmark card: what it is first, then the tips; no fact printed twice
  const order = [], twice = [];
  for ( const [ id, item ] of byId ) {
    const sentences = feature.content.sentences( item.card, 'all' );
    if ( ! sentences.length ) continue;
    const card = feature.landmarkCard( item );
    const first = card.querySelector( '.landmark-description' );
    const tip = card.querySelector( '.landmark-leading-tip, .landmark-tips' );
    if ( ! first || ( tip && ! ( first.compareDocumentPosition( tip ) & Node.DOCUMENT_POSITION_FOLLOWING ) ) ) order.push( id );
    const lastSentence = [ ...card.querySelectorAll( '.landmark-description' ) ].pop();
    const lead = card.querySelector( '.landmark-leading-tip' );
    if ( lead && ! ( lastSentence.compareDocumentPosition( lead ) & Node.DOCUMENT_POSITION_FOLLOWING ) ) order.push( id + ':lead' );
    const said = new Set( sentences.flatMap( ( row ) => row.facts_in_text || [] ) );
    if ( [ ...card.querySelectorAll( 'li[data-fact-id]' ) ].some( ( li ) => said.has( li.dataset.factId ) ) ) twice.push( id );
  }
  test( 'lists: on a landmark card the sentences that say what it is come before any tip', ! order.length, order.slice( 0, 6 ) );
  test( 'lists: a fact a sentence already says is not printed again as a bullet', ! twice.length, twice.slice( 0, 6 ) );
}

async function checkCovered( app, feature, test, evidence ) {
  const { viewer } = app;
  const id = IDS.covered, item = feature.byId.get( id );
  const all = viewer.shownCount();
  feature.select( id, { source: 'list', ms: 0 } );
  const isolated = await until( () => viewer.shownCount() === 1 && viewer._soloPart() === item.part );
  const firstNote = notice();
  const bone = app.manifest.parts.find( ( part ) => part.id === item.part );
  const noteText = fill( t( 'landmark_alone' ), { name: nameOf( bone ) } );
  const noteMatches = !! firstNote && ! $( 'notice' ).hidden && $( 'notice' ).textContent.includes( noteText );
  const point = feature.pins.project( id );
  const visible = point && point.x >= 0 && point.x <= viewer.width && point.y >= 0 && point.y <= viewer.height;
  test( 'landmarks: ' + IDS.coveredWords + ' and is framed', isolated && visible
    && feature.active === id && currentCard()?.dataset.landmarkId === id && $( 'card-tab-landmarks' ).getAttribute( 'aria-selected' ) === 'true' );
  test( 'landmarks: the covered-bone notice appears once', noteMatches );
  $( 'btn-showall' ).click();
  const returned = viewer.shownCount() === all;
  test( 'landmarks: Show all brings back the whole ' + IDS.whole, returned, { all, after: viewer.shownCount() } );
  feature.closeLandmark();
  viewer.select( null );
  feature.select( id, { source: 'list', ms: 0 } );
  await until( () => viewer.shownCount() === 1 );
  test( 'landmarks: repeated cover does not recreate the notice', noteMatches && notice() === firstNote );
  evidence.covered = { isolated, noteMatches, returned };
}

// Compare the tint to canonical GLB triangle indices independently of the viewer's BVH.
async function sourceFaceSamples( url, part, triangleIds ) {
  const response = await fetch( url );
  if ( ! response.ok ) throw new Error( 'test could not load ' + url );
  const bytes = await response.arrayBuffer();
  const view = new DataView( bytes );
  const jsonBytes = view.getUint32( 12, true );
  const glb = JSON.parse( new TextDecoder().decode( new Uint8Array( bytes, 20, jsonBytes ) ) );
  const start = 28 + jsonBytes;
  const node = glb.nodes.find( ( item ) => ( item.extras?.part_id || item.name ) === part );
  const mesh = glb.meshes[ node.mesh ].primitives[ 0 ];
  const attr = ( index ) => {
    const entry = glb.accessors[ index ];
    const buffer = glb.bufferViews[ entry.bufferView ];
    return { start: start + ( buffer.byteOffset || 0 ) + ( entry.byteOffset || 0 ), stride: buffer.byteStride, component: entry.componentType };
  };
  const index = mesh.indices !== undefined ? attr( mesh.indices ) : null;
  const positions = attr( mesh.attributes.POSITION );
  const readIndex = ( i ) => ! index ? i : index.component === 5125
    ? view.getUint32( index.start + 4 * i, true ) : index.component === 5123
      ? view.getUint16( index.start + 2 * i, true ) : view.getUint8( index.start + i );
  if ( positions.component !== 5126 ) throw new Error( 'test expects Float32 landmark source vertices' );
  return triangleIds.flatMap( ( triangle ) => [ 0, 1, 2 ].flatMap( ( corner ) => {
    const position = positions.start + ( positions.stride || 12 ) * readIndex( triangle * 3 + corner );
    return [ 0, 4, 8 ].map( ( delta ) => view.getFloat32( position + delta, true ) );
  } ) );
}

async function checkAttachmentAndLevels( app, feature, test, evidence ) {
  const { viewer } = app, { pins, regions, byId } = feature;
  const shown = $( 'show-landmarks' );
  if ( shown.getAttribute( 'aria-pressed' ) !== 'true' ) shown.click();
  depthControl( 'all' ).click();
  await app.spreadReady;
  const id = IDS.area, item = byId.get( id ), bone = item.part;
  const startLevel = viewer.level;
  const mesh = () => viewer.parts.get( bone ).mesh;
  const shiftOf = ( part ) => viewer.parts.get( part ).mesh.getWorldPosition( new Vector3() );
  viewer.select( bone );
  feature.sync();
  const overlay = regions.overlay;
  const mismatch = () => {   // the largest distance (m) between an overlay vertex and the bone's own vertex it copies
    const o = regions.overlay, m = mesh();
    const own = m.geometry.getAttribute( 'position' ), mine = o.mesh.geometry.getAttribute( 'position' );
    o.mesh.updateWorldMatrix( true, false );
    let worst = 0, n = 0;
    const a = new Vector3(), b = new Vector3();
    for ( const record of o.shown ) {
      const cut = o.cuts.get( record.id ), start = o.starts.get( record.id );
      for ( let i = 0; i < cut.corners.length; i += 7 ) {
        a.fromBufferAttribute( mine, start + i ).applyMatrix4( o.mesh.matrixWorld );
        b.fromBufferAttribute( own, cut.corners[ i ] ).applyMatrix4( m.matrixWorld );
        worst = Math.max( worst, a.distanceTo( b ) );
        n ++;
      }
    }
    return { worst, n };
  };
  const still = mismatch();
  const before = shiftOf( bone ), anchorBefore = regions.worldAnchor( id ).clone(), pinBefore = pins.worldPoint( id ).clone();
  viewer.setApart( true, 0 );
  const spread = mismatch();
  const spreadMoved = [ ...viewer.apart.offsets.keys() ].length > 0;
  test( 'regions: the regions sit on the bone exactly, at rest and spread apart (0 mm)', !! overlay && still.n > 100 && still.worst < 1e-7 && spreadMoved && spread.worst < 1e-7
    && regions.overlay === overlay && overlay.mesh.parent === mesh(), { still, spread } );
  const beforeRail = shiftOf( bone );
  const went = viewer.rails.length > 0 && viewer.railTo( 0, viewer.rails[ 0 ].len / 2, 0 );
  const railDelta = shiftOf( bone ).sub( beforeRail );
  const slid = mismatch();
  const anchorDelta = regions.worldAnchor( id ).sub( anchorBefore ), boneDelta = shiftOf( bone ).sub( before );
  const pinDelta = pins.worldPoint( id ).sub( pinBefore );
  test( 'regions: a rail slide carries the regions, the name marks and the landmark points with the bone (0 mm)', went && railDelta.length() > 0.001
    && slid.worst < 1e-7 && anchorDelta.distanceTo( boneDelta ) < 1e-7 && pinDelta.distanceTo( boneDelta ) < 1e-7 && regions.overlay === overlay,
    { travelled: railDelta.length(), slid, error: anchorDelta.distanceTo( boneDelta ) } );
  viewer.setApart( false, 0 );
  feature.select( id, { source: 'pin', ms: 0 } );
  test( 'regions: selecting a landmark keeps the overlay (no rebuild), only the mark changes', regions.overlay === overlay
    && regions.material.uniforms.uSel.value === overlay.index.get( id ) );

  const levels = {};
  let previous = null;
  for ( const level of [ 'low', 'medium', 'full' ] ) {
    let freed = false;
    const old = regions.overlay;
    old?.mesh.geometry.addEventListener( 'dispose', () => { freed = true; } );
    if ( viewer.level !== level ) await app.setLevel( level );
    const now = regions.overlay, m = mesh();
    const cut = now?.cuts.get( id );
    // (an area landmark carries its own triangles; a point landmark such as the spine's L3 body has only its region)
    const given = item.tris ? item.tris[ level ] : null;
    const has = new Set( cut ? Array.from( cut.tris ) : [] );
    const total = now ? now.shown.reduce( ( sum, record ) => { const c = now.cuts.get( record.id ); return sum + ( c.ribbon ? c.ribbon.count / 3 : c.tris.length + ( now.scraps.get( record.id )?.length || 0 ) / 3 ); }, 0 ) : - 1;   // (a fine band: its own triangles; a zone that others lie on: also what they leave of it)
    levels[ level ] = { region: cut?.tris.length, area: given ? given.length : 'point', attached: now?.mesh.parent === m, rebuilt: now !== previous,
      triangles: now ? now.mesh.geometry.getAttribute( 'position' ).count / 3 : 0, total, freed: viewer.level === startLevel && ! previous ? null : freed };
    test( 'regions: the overlay is rebuilt for ' + level + ' on that level\'s own mesh, the area keeps every triangle it was given', !! now && now.level === level
      && now.mesh.parent === m && now !== previous && levels[ level ].triangles === total && ( given ? given.every( ( tri ) => has.has( tri ) ) : has.size > 0 ) && feature.active === id
      && regions.material.uniforms.uSel.value === now.index.get( id ) && mismatch().worst < 1e-7, levels[ level ] );
    previous = now;
    await until( () => !! m.geometry.boundsTree );
    const sampleIndices = [ 0, Math.floor( cut.tris.length / 2 ), cut.tris.length - 1 ];
    // (brief 64: a level of a region made of other regions is one file per member: the bone's own member's)
    const lv = app.manifest.levels[ level ], mi = ( app.manifest.members || [] ).findIndex( ( mb ) => mb.parts.includes( bone ) );
    const fromFile = await sourceFaceSamples( mi >= 0 && lv.files ? lv.files[ mi ] : lv.file, bone, sampleIndices.map( ( i ) => cut.tris[ i ] ) );
    const position = now.mesh.geometry.getAttribute( 'position' ).array, start = now.starts.get( id );
    const fromOverlay = sampleIndices.flatMap( ( i ) => Array.from( position.subarray( ( start + i * 3 ) * 3, ( start + i * 3 ) * 3 + 9 ) ) );
    // packed models (brief 07) keep the order but round each value by up to 0.0000077: a wrong face order differs by millimetres
    // (a view of several regions and layers: each of its files is packed or not by itself, js/viewer.js _downloadAll)
    const tol = ( viewer.section.packed || viewer.section.members?.some( ( m ) => m.packed ) ) && ! viewer.meshoptOff ? 2e-5 : 1e-7;
    const exact = fromOverlay.length === fromFile.length && fromOverlay.every( ( value, i ) => Math.abs( value - fromFile[ i ] ) < tol );
    levels[ level ].preservedFaceOrder = exact && m.geometry.boundsTree?.indirect === true;
    test( 'regions: painted triangles agree with the GLB face order after building the BVH at ' + level, levels[ level ].preservedFaceOrder );
    // a tap in the middle of the patellar surface still finds it at this level
    const deep = Array.from( cut.tris ).filter( ( tri, i ) => cut.g[ i * 3 ] < 0 && cut.g[ i * 3 + 1 ] < 0 && cut.g[ i * 3 + 2 ] < 0 && valueAt( cut, i, 1 / 3, 1 / 3, 1 / 3 ) < 0 );
    const face = deep[ Math.floor( deep.length / 2 ) ];
    const own = m.geometry.getAttribute( 'position' ), index = m.geometry.index;
    const centre = new Vector3();
    for ( let c = 0; c < 3; c++ ) centre.add( new Vector3().fromBufferAttribute( own, index.getX( face * 3 + c ) ) );
    centre.multiplyScalar( 1 / 3 );
    const hit = regions.regionOnFace( face, centre );
    levels[ level ].picked = hit;
    test( 'regions: a point on ' + IDS.areaWords + ' is picked as a ' + IDS.areaBone + ' landmark at ' + level, typeof hit === 'string' && hit.startsWith( IDS.areaBone + '.' ), { hit } );
  }
  if ( viewer.level !== startLevel ) await app.setLevel( startLevel );
  if ( viewer.ghostFixed ) {
    // the spine's ghost is its neighbouring bones as they stand: there is no side to switch
    const at = pins.worldPoint( id ).clone();
    const refused = viewer.setGhostSide( 'right' ) === false && viewer.setGhostSide( 'left' ) === false;
    test( 'regions: the neighbours ghost has no side: a side switch is refused and the landmark stays where it is', refused
      && pins.worldPoint( id ).distanceTo( at ) < 1e-9 && viewer.studySide === null && $( 'ghost-side-seg' ).hidden );
    evidence.area = levels;
    return;
  }
  if ( ! app.manifest.ghost ) {
    // a region with no ghost (the pelvis: both sides are real bones) has no mirror to reflect into
    test( 'regions: a region with no ghost offers no side switch', $( 'ghost-row' ).hidden );
    evidence.area = levels;
    return;
  }
  const originalSide = viewer.ghostSide;
  const point = pins.worldPoint( id ).clone();
  const opposite = originalSide === 'left' ? 'right' : 'left';
  viewer.setGhostSide( opposite );
  const mirror = pins.worldPoint( id );
  const plane = app.manifest.ghost.mirror_x;
  test( 'regions: the mirror reflects the landmark and its regions with the studied bone', Math.abs( mirror.x + point.x - 2 * plane ) < 1e-7
    && Math.abs( mirror.y - point.y ) < 1e-7 && Math.abs( mirror.z - point.z ) < 1e-7
    && regions.overlay?.mesh.parent === viewer.parts.get( bone ).mesh && mismatch().worst < 1e-7 );
  viewer.setGhostSide( originalSide );
  evidence.area = levels;
}
