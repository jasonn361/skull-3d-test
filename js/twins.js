// Twins (the pelvis view, 2026-12-17): a landmark card that lies on several parts has one record per part
// ("<card>@<part>", model.card names the card: the pelvic brim on the sacrum and on both hip bones, the
// pubic symphysis on both pubic bones, a skull suture on each bone it joins). While one of those records is
// selected, its twins on the other parts are painted too, in the selected style, so the whole item shows at
// once and not only the piece on the selected bone. Only cards that ask for it (card.whole: true; a pair of
// mirrored landmarks, one per side, is not one item and keeps showing one side at a time). Only while landmarks are painted at all (the "Show on
// model" switch). Painted regions reuse the regions' own cut of each part's mesh (js/regions.js); drawn lines
// are tubes as js/curves.js draws them. Everything here is a child of the twin part's mesh, so it follows a
// spread and a rail slide; nothing is pickable (a tap on a twin picks its own bone, as before).
import * as THREE from 'three';

const RADIUS = 0.0009;    // as js/curves.js
const INK = 0.0015;
const noRaycast = () => {};

export function installTwins( feature ) {
  const viewer = feature.viewer, regions = feature.regions;
  const shown = [];   // { mesh, dispose }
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

  const paintRegion = ( twin, mesh ) => {
    const record = regions.byId.get( twin.id );
    if ( ! record ) return;
    const cut = regions._cut( record, viewer.level, mesh.geometry );
    if ( ! cut ) return;
    const position = mesh.geometry.getAttribute( 'position' ), normal = mesh.geometry.getAttribute( 'normal' );
    const total = cut.ribbon ? cut.ribbon.count : cut.corners.length;
    if ( ! total ) return;
    const P = new Float32Array( total * 3 ), N = new Float32Array( total * 3 ), C = new Float32Array( total * 3 );
    const G = new Float32Array( total ), M = new Float32Array( total * 2 );
    const colour = new THREE.Color( record.colour );
    for ( let o = 0; o < total; o ++ ) {
      if ( cut.ribbon ) {
        P.set( cut.ribbon.P.subarray( o * 3, o * 3 + 3 ), o * 3 );
        N.set( cut.ribbon.N.subarray( o * 3, o * 3 + 3 ), o * 3 );
        G[ o ] = cut.ribbon.G[ o ];
      } else {
        const v = cut.corners[ o ];
        P[ o * 3 ] = position.getX( v ); P[ o * 3 + 1 ] = position.getY( v ); P[ o * 3 + 2 ] = position.getZ( v );
        if ( normal ) { N[ o * 3 ] = normal.getX( v ); N[ o * 3 + 1 ] = normal.getY( v ); N[ o * 3 + 2 ] = normal.getZ( v ); }
        G[ o ] = cut.g[ o ];
      }
      C[ o * 3 ] = colour.r; C[ o * 3 + 1 ] = colour.g; C[ o * 3 + 2 ] = colour.b;
      M[ o * 2 ] = 0; M[ o * 2 + 1 ] = record.zone ? 2 : 0;   // region 0, drawn as the selected one (uSel 0)
    }
    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute( 'position', new THREE.BufferAttribute( P, 3 ) );
    geometry.setAttribute( 'normal', new THREE.BufferAttribute( N, 3 ) );
    geometry.setAttribute( 'tint', new THREE.BufferAttribute( C, 3 ) );
    geometry.setAttribute( 'g', new THREE.BufferAttribute( G, 1 ) );
    geometry.setAttribute( 'mark', new THREE.BufferAttribute( M, 2 ) );
    const material = regions.material.clone();
    material.uniforms.uSel.value = 0;
    const paint = new THREE.Mesh( geometry, material );
    paint.renderOrder = 6;
    paint.raycast = noRaycast;
    paint.userData = { landmarkTwin: twin.id };
    paint.onBeforeRender = ( renderer ) => { material.uniforms.uPx.value = renderer.getPixelRatio(); };
    mesh.add( paint );
    shown.push( { mesh: paint, dispose: () => { geometry.dispose(); material.dispose(); } } );
  };

  const paintCurve = ( twin, mesh ) => {
    const lines = twin.curve[ viewer.level ] || twin.curve.full;
    const colour = new THREE.Color( regions.colourOf( twin.id ) || '#cccccc' ).lerp( new THREE.Color( 1, 1, 1 ), 0.1 );
    const mat = new THREE.MeshBasicMaterial( { toneMapped: false, color: colour } );
    const ink = new THREE.MeshBasicMaterial( { toneMapped: false, depthWrite: false, color: new THREE.Color( 0.015, 0.012, 0.02 ) } );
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
    shown.push( { mesh: group, dispose: () => { geometries.forEach( ( g ) => g.dispose() ); mat.dispose(); ink.dispose(); } } );
  };

  const update = ( display ) => {
    const sel = display && display.part && display.ids?.length ? display.selected : null;
    const key = sel ? sel + '|' + viewer.level : null;
    if ( key === current ) return;
    clear();
    current = key;
    if ( ! sel ) { viewer.requestRender?.(); return; }
    for ( const twin of twinsOf( sel ) ) {
      const mesh = viewer.parts.get( twin.part ).mesh;
      if ( twin.curve ) paintCurve( twin, mesh ); else paintRegion( twin, mesh );
    }
    viewer.requestRender?.();
  };

  // only when some card here asks for it (card.whole: one item across several bones) and lies on several parts
  if ( ! [ ...feature.byCard.values() ].some( ( list ) => list[ 0 ].card.whole === true && new Set( list.map( ( e ) => e.part ) ).size > 1 ) ) return null;
  const setDisplay = regions.setDisplay.bind( regions );
  let last = null;
  regions.setDisplay = ( display ) => { setDisplay( display ); last = display; update( display ); };
  viewer.on( 'level', () => { current = null; update( last ); } );
  return { twinsOf, shown: () => shown.map( ( item ) => item.mesh.userData.landmarkTwin ) };
}
