// Twins (the pelvis view, 2026-12-17): a landmark card that lies on several parts has one record per part
// ("<card>@<part>", model.card names the card: the pelvic brim on the sacrum and on both hip bones, the
// pubic symphysis on both pubic bones, a skull suture on each bone it joins). While one of those records is
// selected, its twins on the other parts are painted too, in the selected style, so the whole item shows at
// once and not only the piece on the selected bone (cards with card.whole: true). And (2026-12-17, the person:
// paired landmarks show on both sides) where a model has both sides of a bone as real parts (hip_bone_r and
// hip_bone_l), the selected bone's landmarks are painted on its other side as well. Only while landmarks are painted at all (the "Show on
// model" switch). Painted regions reuse the regions' own cut of each part's mesh (js/regions.js); drawn lines
// are tubes as js/curves.js draws them. Everything here is a child of the twin part's mesh, so it follows a
// spread and a rail slide, and a muscle's motion bends it with the part (js/follow.js); nothing is pickable (a tap on a
// twin picks its own bone, as before).
import * as THREE from 'three';
import { Paint } from './regions.js';
import { followPaint } from './follow.js';
import { shared } from './cel-material.js';
import { FADES, nearness } from './far.js';

const RADIUS = 0.0009;    // as js/curves.js
const INK = 0.0015;
const noRaycast = () => {};

export function installTwins( feature ) {
  const viewer = feature.viewer, regions = feature.regions;
  const shown = [];   // { mesh, dispose, line: a drawn line's { mats, middle, picked } }
  let current = null;  // the selected record's id while its twins are drawn

  const twinsOf = ( id ) => {
    const entry = feature.byId.get( id );
    if ( ! entry || entry.card.whole !== true ) return [];
    return ( feature.byCard.get( entry.card.id ) || [] ).filter( ( e ) => e.part !== entry.part && viewer.parts.get( e.part )?.mesh );
  };

  const clear = () => {
    for ( const item of shown ) { item.mesh.removeFromParent(); item.dispose(); }
    shown.length = 0;
  };

  // the same landmark on the bone's other side, when the model has both sides as real parts (the pelvis's
  // two hip bones; a region with a faint mirror shows the other side through the mirror instead)
  const otherSide = ( part ) => { const m = /_(r|l)$/.exec( part || '' ); return m ? part.slice( 0, -1 ) + ( m[ 1 ] === 'r' ? 'l' : 'r' ) : null; };
  const mirrorOf = ( id ) => {
    const entry = feature.byId.get( id ), other = otherSide( entry?.part );
    if ( ! other || ! viewer.parts.get( other )?.mesh ) return null;
    return ( feature.byCard.get( entry.card.id ) || [] ).find( ( e ) => e.part === other ) || null;
  };

  // colour: the one its landmark is given (a review question, the Relations tab), else its own
  const paintRegion = ( twin, mesh, index = 0, sel = 0, given = null ) => {
    const record = regions.byId.get( twin.id );
    if ( ! record ) return;
    const cut = regions._cut( record, viewer.level, mesh.geometry );
    if ( ! cut ) return;
    const total = cut.ribbon ? cut.ribbon.count : cut.corners.length;
    if ( ! total ) return;
    const buffers = new Paint( total, mesh.geometry );
    buffers.lay( cut, new THREE.Color( given || record.colour ), index, record.zone ? 2 : 0 );   // region 0 with uSel 0: drawn as the selected one
    const geometry = buffers.geometry();
    const material = regions.material.clone();
    for ( const k of [ 'uViewport', 'uNearer', 'uLines' ] ) material.uniforms[ k ] = regions.material.uniforms[ k ];
    material.uniforms.uSel.value = sel;
    const paint = new THREE.Mesh( geometry, material );
    paint.renderOrder = record.zone ? 5 : 6;
    paint.raycast = noRaycast;
    paint.userData = { landmarkTwin: twin.id };
    const follow = followPaint( paint, mesh, buffers.src );
    paint.onBeforeRender = ( renderer ) => { material.uniforms.uPx.value = renderer.getPixelRatio(); follow(); };
    mesh.add( paint );
    shown.push( { mesh: paint, dispose: () => { geometry.dispose(); material.dispose(); } } );
  };

  // picked: the landmark that is picked is one of its card's (its line stays from far off)
  const paintCurve = ( twin, mesh, given = null, picked = false ) => {
    const lines = twin.curve[ viewer.levelOf( twin.part ) ] || twin.curve.full;
    const colour = new THREE.Color( given || regions.colourOf( twin.id ) || '#cccccc' ).lerp( new THREE.Color( 1, 1, 1 ), 0.1 );
    const mat = new THREE.MeshBasicMaterial( { toneMapped: false, color: colour, ...FADES } );
    const ink = new THREE.MeshBasicMaterial( { toneMapped: false, depthWrite: false, color: new THREE.Color( 0.015, 0.012, 0.02 ), ...FADES } );
    const group = new THREE.Group();
    group.userData.landmarkTwin = twin.id;
    const geometries = [];
    for ( const line of lines || [] ) {
      if ( line.length < 2 ) continue;
      const curve = new THREE.CatmullRomCurve3( line.map( ( p ) => new THREE.Vector3( p[ 0 ], p[ 1 ], p[ 2 ] ) ), false, 'centripetal' );
      const n = Math.max( 64, Math.min( 120, Math.round( curve.getLength() * 700 ) ) );
      const a = new THREE.TubeGeometry( curve, n, INK, 6, false ), b = new THREE.TubeGeometry( curve, n, RADIUS, 6, false );
      const inkMesh = new THREE.Mesh( a, ink ), tube = new THREE.Mesh( b, mat );
      inkMesh.renderOrder = 10; tube.renderOrder = 11;
      inkMesh.raycast = noRaycast; tube.raycast = noRaycast;
      group.add( inkMesh, tube );
      geometries.push( a, b );
    }
    mesh.add( group );
    const middle = new THREE.Vector3().fromArray( lines?.[ 0 ]?.[ lines[ 0 ].length >> 1 ] || [ 0, 0, 0 ] );
    shown.push( { mesh: group, line: { mats: [ mat, ink ], middle, picked }, dispose: () => { geometries.forEach( ( g ) => g.dispose() ); mat.dispose(); ink.dispose(); } } );
  };

  const update = ( display ) => {
    const on = !! ( display && display.part && display.ids?.length );
    const sel = on ? display.selected : null;
    const given = ( id ) => display.colours?.get( id ) || null;
    const key = on ? display.part + '|' + display.ids.join() + '|' + sel + '|' + viewer.shapes + '|' + ( display.colours ? display.ids.map( given ).join() : '' ) : null;
    if ( key === current ) return;
    clear();
    current = key;
    // every bone that is painted: the picked one, its other side, and the other bones of a joint's card (the cartilage on them goes see-through)
    const painted = ( id ) => [ mirrorOf( id ), ...( id === sel ? twinsOf( id ) : [] ) ].map( ( twin ) => twin?.part );
    viewer.setBare?.( on ? [ display.part, ...display.ids.flatMap( painted ) ].filter( Boolean ) : [] );
    if ( ! on ) { viewer.requestRender?.(); return; }
    // the bone's landmarks on its other side: the selected one as selected, the rest as the bone's own
    const selMirror = sel && mirrorOf( sel );
    for ( const id of display.ids ) {
      const twin = mirrorOf( id );
      if ( ! twin ) continue;
      const mesh = viewer.parts.get( twin.part ).mesh;
      if ( twin.curve ) paintCurve( twin, mesh, given( id ), twin === selMirror ); else paintRegion( twin, mesh, twin === selMirror ? 0 : 1, sel ? 0 : - 1, given( id ) );
    }
    if ( sel ) for ( const twin of twinsOf( sel ) ) {
      if ( twin === selMirror ) continue;
      const mesh = viewer.parts.get( twin.part ).mesh;
      if ( twin.curve ) paintCurve( twin, mesh, given( sel ), true ); else paintRegion( twin, mesh, 0, 0, given( sel ) );
    }
    stepBack();
    viewer.requestRender?.();
    // (a finer level's paint may still be on its way: once it is read they are painted, as the picked side's are)
    const late = [ ...new Set( display.ids.flatMap( painted ) ) ].filter( ( part ) => part && ! regions.isRead( part ) );
    if ( late.length ) regions.readFor( late ).then( () => { if ( current === key ) { current = null; update( last ); } }, () => {} );
  };
  // (they step back with the picked side's colours while the muscle plays in red: js/feat_landmarks.js)
  const stepBack = () => { for ( const item of shown ) item.mesh.visible = ! regions.quiet; };
  // (and from far off the drawn lines go, as the picked side's do: js/curves.js)
  const at = new THREE.Vector3();
  const fade = ( camera ) => {
    for ( const { mesh, line } of shown ) if ( line ) {
      const near = line.picked || last?.lines ? 1 : nearness( camera, at.copy( line.middle ).applyMatrix4( mesh.matrixWorld ), shared.uViewport.value.y );
      mesh.visible = ! regions.quiet && near > 0;
      for ( const m of line.mats ) m.opacity = near;
    }
  };

  // only when some card here lies on several parts: one item across several bones (card.whole), or the same
  // landmark on both sides of a pair of real parts
  if ( ! [ ...feature.byCard.values() ].some( ( list ) => new Set( list.map( ( e ) => e.part ) ).size > 1 ) ) return null;
  const setDisplay = regions.setDisplay.bind( regions );
  let last = null;
  regions.setDisplay = ( display ) => { setDisplay( display ); last = display; update( display ); };
  const setQuiet = regions.setQuiet.bind( regions );
  regions.setQuiet = ( on ) => { setQuiet( on ); stepBack(); };
  viewer.on( 'level', () => { current = null; update( last ); } );
  const prev = viewer.scene.onBeforeRender;
  viewer.scene.onBeforeRender = ( ...args ) => { prev.apply( viewer.scene, args ); fade( args[ 2 ] ); };
  return { twinsOf, shown: () => shown.map( ( item ) => item.mesh.userData.landmarkTwin ) };
}
