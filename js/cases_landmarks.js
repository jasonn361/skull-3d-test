// Pass 2 checks shared by both lower-limb self-test viewports.
import { Vector3 } from 'three';
import { fill, nameOf, t } from './i18n.js';

const $ = ( id ) => document.getElementById( id );
const wait = ( ms ) => new Promise( ( resolve ) => setTimeout( resolve, ms ) );
const idOf = ( result ) => typeof result === 'string' ? result : result?.id || null;
const found = ( ids, id ) => ids.some( ( item ) => idOf( item ) === id );
const sameIds = ( a, b ) => [ ...a ].sort().join() === [ ...b ].sort().join();
const distance = ( a, b ) => Math.hypot( a.x - b.x, a.y - b.y );
const depthControl = ( depth ) => document.querySelector( `#depth-seg button[data-depth="${ depth }"]` );
const notice = () => $( 'notice' ).firstElementChild;
const currentCard = () => document.querySelector( '#card-panel-landmarks .landmark-card[data-landmark-id]' );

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
  test( 'landmarks: optional lower-limb feature initialises', !! feature );
  if ( ! feature ) return;
  const original = { depth: app.state.depth, global: app.state.landmarks, spreadOnSelect: viewer.spreadOnSelect };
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
    stage( 'landmark pin picking' );
    await checkPinPicking( app, feature, test, evidence );
    stage( 'a covered landmark and its notice' );
    reset();
    await checkCovered( app, feature, test, evidence );
    stage( 'landmark attachment and level changes' );
    reset();
    await checkAttachmentAndTint( app, feature, test, evidence );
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
  evidence.catalogue = { models: ids.length, cards: cardIds.length, treeRows: rows.length };
  test( 'landmarks: all 126 have a card and a home tree row', ids.length === 126 && sameIds( ids, cardIds ) && sameIds( ids, rows ), evidence.catalogue );
  const expectedSets = new Set( [ ...byId.values() ].map( ( item ) => item.part ) );
  const pointCount = [ ...pins.points.values() ].reduce( ( count, set ) => count + set.geometry.getAttribute( 'position' ).count, 0 );
  test( 'landmarks: one point set per owning mesh and one vertex per landmark', sameIds( expectedSets, pins.points.keys() ) && pointCount === ids.length
    && [ ...pins.points ].every( ( [ id, set ] ) => set.isPoints && set.parent === app.viewer.parts.get( id ).mesh ), { sets: pins.points.size, pointCount } );

  const part = 'hip_bone_r';
  const all = feature.treeRows( { part, home: true } );
  const coreNames = all.filter( ( item ) => byId.get( idOf( item ) ).card.depth === 'core' );
  depthControl( 'core' ).click();
  const core = feature.treeRows( { part, home: true } ).filter( ( item ) => item.visible?.() !== false );
  test( 'landmarks: core depth omits all-only landmarks', all.length > core.length && core.length === coreNames.length
    && core.every( ( item ) => found( coreNames, idOf( item ) ) ), { core: core.length, all: all.length } );

  app.setPartsOpen( true );
  const field = $( 'parts-search' );
  const fovea = byId.get( 'femur.fovea' );
  const query = fovea.card.names.vi.normalize( 'NFD' ).replace( /[\u0300-\u036f]/g, '' ).replace( /\u0111/g, 'd' ).replace( /\u0110/g, 'D' );
  const put = ( value ) => { field.value = value; field.dispatchEvent( new Event( 'input', { bubbles: true } ) ); };
  put( query );
  const visible = ( el ) => el.getClientRects().length > 0;
  const selector = '#parts-tree button[data-landmark-id="femur.fovea"]';
  const searched = () => [ ...document.querySelectorAll( selector ) ].find( visible );
  test( 'landmarks: tree search finds a Vietnamese name without tone marks', query !== fovea.card.names.vi && !! searched(), { visible: !! searched() } );
  test( 'landmarks: a landmark tree row has no eye', !! searched() && ! searched().querySelector( '.eye' ) );
  put( '' );
  app.setPartsOpen( false );
}

async function checkPinPicking( app, feature, test, evidence ) {
  const { viewer } = app, { byId, pins } = feature;
  const global = $( 'show-landmarks' );
  test( 'landmarks: global pin control exists', !! global );
  if ( ! global ) return;
  if ( global.getAttribute( 'aria-pressed' ) === 'true' ) global.click();
  test( 'landmarks: overview and global Off draw no pin sets', [ ...pins.points.values() ].every( ( set ) => ! set.visible ) );
  viewer.select( 'hip_bone_r' );
  $( 'card-tab-landmarks' ).click();
  const local = [ ...pins.points ].filter( ( [ , set ] ) => set.visible ).map( ( [ id ] ) => id );
  test( 'landmarks: tab alone turns on the owning bone pins', sameIds( local, [ 'hip_bone_r' ] ), local );
  viewer.select( null );
  global.click();
  const totalShown = () => [ ...pins.points.values() ].reduce( ( sum, points ) =>
    sum + points.geometry.getAttribute( 'shown' ).array.reduce( ( count, on ) => count + on, 0 ), 0 );
  const coreShown = totalShown();
  const coreCount = [ ...byId.values() ].filter( ( item ) => item.card.depth === 'core' ).length;
  depthControl( 'all' ).click();
  const allShown = totalShown();
  const hollow = [ ...pins.points.values() ].reduce( ( sum, points ) =>
    sum + points.geometry.getAttribute( 'hollow' ).array.reduce( ( count, ring ) => count + ring, 0 ), 0 );
  test( 'landmarks: all-only pins are hollow and excluded at core depth', allShown === byId.size && coreShown === coreCount
    && hollow === allShown - coreShown && hollow > 0, { coreShown, allShown, hollow } );
  test( 'landmarks: pins use depth testing', pins.material.depthTest && ! pins.material.depthWrite );
  test( 'landmarks: global On shows every owning set', [ ...pins.points.values() ].every( ( set ) => set.visible ) );

  const scale0 = viewer.renderer.getPixelRatio();
  const sizes = [];
  for ( const ratio of [ 1, 2 ] ) {
    viewer.renderer.setPixelRatio( ratio );
    viewer.renderNow();
    sizes.push( pins.material.uniforms.uSize.value / ratio );
  }
  viewer.renderer.setPixelRatio( scale0 );
  viewer.renderNow();
  test( 'landmarks: pin diameter is six CSS pixels at either render ratio', sizes.every( ( size ) => Math.abs( size - 6 ) < 0.01 ), sizes );

  const eligible = ( position ) => position && [ position.x, position.y ].every( Number.isFinite )
    && position.x > 60 && position.x < viewer.width - 60 && position.y > 85 && position.y < viewer.height - 45;
  const pick = ( p, hit ) => idOf( feature.pickAt( p.x, p.y, hit ) );
  const hit = ( p ) => viewer.pick( p.x, p.y );
  let nearest, empty, crowded;
  for ( const view of [ 'front', 'right', 'left', 'back' ] ) {
    viewer.view( view, 0 );
    viewer.renderNow();
    const points = [ ...byId.keys() ].map( ( id ) => ( { id, p: pins.project( id ) } ) ).filter( ( { p } ) => eligible( p ) )
      .filter( ( { id, p } ) => { const part = hit( p ); return part && pick( p, part ) === id; } );
    nearest ||= points[ 0 ];
    for ( const a of points ) {
      if ( ! empty ) {
        for ( const d of [ 5, 10, 15, 20 ] ) {
          for ( const [ x, y ] of [ [ d, 0 ], [ - d, 0 ], [ 0, d ], [ 0, - d ] ] ) {
            const p = { x: a.p.x + x, y: a.p.y + y };
            if ( eligible( p ) && ! hit( p ) ) { empty = { pin: a.id, distance: d, picked: pick( p, null ) }; break; }
          }
          if ( empty ) break;
        }
      }
      if ( ! crowded ) {
        const b = points.find( ( other ) => other !== a && distance( a.p, other.p ) > 2 && distance( a.p, other.p ) < 20 );
        if ( b ) crowded = { near: a.id, alternative: b.id, distance: distance( a.p, b.p ), picked: pick( a.p, hit( a.p ) ) };
      }
      if ( empty && crowded ) break;
    }
    if ( nearest && empty && crowded ) break;
  }
  evidence.picking = { nearest: nearest?.id, empty, crowded };
  test( 'landmarks: a nearby visible pin wins on the model', !! nearest, evidence.picking );
  test( 'landmarks: empty space near a pin remains empty', !! empty && ! empty.picked, empty );
  test( 'landmarks: crowded pins choose the nearest visible centre', !! crowded && crowded.picked === crowded.near, crowded );
}

async function checkCovered( app, feature, test, evidence ) {
  const { viewer } = app;
  const id = 'femur.fovea', item = feature.byId.get( id );
  const all = viewer.shownCount();
  feature.select( id, { source: 'list', ms: 0 } );
  const isolated = await until( () => viewer.shownCount() === 1 && viewer._soloPart() === item.part );
  const firstNote = notice();
  const bone = app.manifest.parts.find( ( part ) => part.id === item.part );
  const noteText = fill( t( 'landmark_alone' ), { name: nameOf( bone ) } );
  const noteMatches = !! firstNote && ! $( 'notice' ).hidden && $( 'notice' ).textContent.includes( noteText );
  const point = feature.pins.project( id );
  const visible = point && point.x >= 0 && point.x <= viewer.width && point.y >= 0 && point.y <= viewer.height;
  test( 'landmarks: the covered fovea opens its femur alone and is framed', isolated && visible
    && feature.active === id && currentCard()?.dataset.landmarkId === id && $( 'card-tab-landmarks' ).getAttribute( 'aria-selected' ) === 'true' );
  test( 'landmarks: the covered-bone notice appears once', noteMatches );
  $( 'btn-showall' ).click();
  const returned = viewer.shownCount() === all;
  test( 'landmarks: Show all brings back the whole leg', returned, { all, after: viewer.shownCount() } );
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

async function checkAttachmentAndTint( app, feature, test, evidence ) {
  const { viewer } = app, { pins, byId } = feature;
  const shown = $( 'show-landmarks' );
  if ( shown.getAttribute( 'aria-pressed' ) !== 'true' ) shown.click();
  await app.spreadReady;
  const id = 'femur.patellar_surface', item = byId.get( id ), bone = item.part;
  const startLevel = viewer.level;
  const before = pins.worldPoint( id ).clone();
  const shiftOf = ( part ) => viewer.parts.get( part ).mesh.getWorldPosition( new Vector3() );
  viewer.select( bone );
  viewer.setApart( true, 0 );
  const offsets = [ ...viewer.apart.offsets.keys() ];
  const other = [ ...byId.values() ].find( ( mark ) => offsets.includes( mark.part ) && mark.part !== bone );
  const current = other && pins.worldPoint( other.id );
  const expected = other && viewer.parts.get( other.part ).mesh.localToWorld( new Vector3().fromArray( other.n ).normalize().multiplyScalar( 0.0015 ).add( new Vector3().fromArray( other.p ) ) );
  test( 'landmarks: a pin has the moved owning mesh position during spread', !! other && current.distanceTo( expected ) < 1e-7
    && pins.points.get( other.part ).parent === viewer.parts.get( other.part ).mesh, { movedPart: other?.part } );
  const beforeRail = shiftOf( bone );
  const went = viewer.rails.length > 0 && viewer.railTo( 0, viewer.rails[ 0 ].len / 2, 0 );
  const railDelta = shiftOf( bone ).sub( beforeRail );
  const pinDelta = pins.worldPoint( id ).sub( before );
  test( 'landmarks: a rail slide carries its pin by the same displacement', went && railDelta.length() > 0.001 && railDelta.distanceTo( pinDelta ) < 1e-7,
    { travelled: railDelta.length(), error: railDelta.distanceTo( pinDelta ) } );
  viewer.setApart( false, 0 );
  feature.select( id, { source: 'pin', ms: 0 } );
  const activeTint = pins.tint;
  if ( shown.getAttribute( 'aria-pressed' ) === 'true' ) shown.click();
  const wasShown = pins.byId.get( id ).shown;
  $( 'card-tab-overview' ).click();
  const overviewHidden = ! pins.byId.get( id ).shown && feature.active === id && pins.tint === activeTint;
  $( 'card-tab-landmarks' ).click();
  test( 'landmarks: selected area remains tinted when its pin is hidden by Overview', !! activeTint && wasShown
    && overviewHidden && pins.byId.get( id ).shown && pins.tint === activeTint );
  if ( shown.getAttribute( 'aria-pressed' ) !== 'true' ) shown.click();
  if ( activeTint ) {
    viewer.showAll();
    viewer.setApart( true, 0 );
    const tintBefore = activeTint.getWorldPosition( new Vector3() );
    const partBefore = shiftOf( bone );
    const moved = viewer.rails.length > 0 && viewer.railTo( 0, viewer.rails[ 0 ].len / 2, 0 );
    const tintDelta = activeTint.getWorldPosition( new Vector3() ).sub( tintBefore );
    const partDelta = shiftOf( bone ).sub( partBefore );
    test( 'landmarks: a rail slide carries the tint with the mesh', moved && partDelta.length() > 0.001
      && partDelta.distanceTo( tintDelta ) < 1e-7 && activeTint === pins.tint );
    viewer.setApart( false, 0 );
  } else test( 'landmarks: a rail slide carries the tint with the mesh', false );
  test( 'landmarks: tint is a depth-tested overlay at forty-five percent opacity', pins.tintMaterial.depthTest
    && ! pins.tintMaterial.depthWrite && pins.tintMaterial.polygonOffsetFactor === -1
    && pins.tintMaterial.polygonOffsetUnits === -1 && pins.tintMaterial.opacity === 0.45 );
  const levels = {};
  let previousTint = null;
  for ( const level of [ 'low', 'medium', 'full' ] ) {
    if ( viewer.level !== level ) await app.setLevel( level );
    const tint = pins.tint, mesh = viewer.parts.get( bone ).mesh;
    const real = tint?.geometry.getAttribute( 'position' )?.count / 3;
    const triangles = item.tris[ level ];
    levels[ level ] = { count: real, expected: triangles.length, attached: tint?.parent === mesh, rebuilt: tint !== previousTint };
    test( 'landmarks: selected area uses the correct triangles at ' + level, real === triangles.length && tint?.parent === mesh
      && tint !== previousTint && feature.active === id, levels[ level ] );
    previousTint = tint;
    await until( () => !! mesh.geometry.boundsTree );
    pins.setDisplay( { selected: null } );
    pins.setDisplay( { selected: id } );
    const sampleIndices = [ 0, Math.floor( triangles.length / 2 ), triangles.length - 1 ];
    const fromFile = await sourceFaceSamples( app.manifest.levels[ level ].file, bone, sampleIndices.map( ( i ) => triangles[ i ] ) );
    const position = pins.tint?.geometry.getAttribute( 'position' )?.array;
    const fromTint = sampleIndices.flatMap( ( i ) => position ? Array.from( position.subarray( i * 9, i * 9 + 9 ) ) : [] );
    const exact = fromTint.length === fromFile.length && fromTint.every( ( value, i ) => Math.abs( value - fromFile[ i ] ) < 1e-7 );
    levels[ level ].preservedFaceOrder = exact && mesh.geometry.boundsTree?.indirect === true;
    test( 'landmarks: tinted vertices agree with GLB face order after building the BVH at ' + level, levels[ level ].preservedFaceOrder );
  }
  if ( viewer.level !== startLevel ) await app.setLevel( startLevel );
  const originalSide = viewer.ghostSide;
  const point = pins.worldPoint( id ).clone();
  const opposite = originalSide === 'left' ? 'right' : 'left';
  viewer.setGhostSide( opposite );
  const mirror = pins.worldPoint( id );
  const plane = app.manifest.ghost.mirror_x;
  test( 'landmarks: mirror reflects the same pin with its owning studied bone', Math.abs( mirror.x + point.x - 2 * plane ) < 1e-7
    && Math.abs( mirror.y - point.y ) < 1e-7 && Math.abs( mirror.z - point.z ) < 1e-7
    && pins.points.get( bone ).parent === viewer.parts.get( bone ).mesh );
  viewer.setGhostSide( originalSide );
  evidence.area = levels;
}
