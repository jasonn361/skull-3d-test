// ?selftest=1 : checks the page end to end and writes one JSON object into <pre id="selftest">.
import * as THREE from 'three';
import { runSpeedTest } from './speedtest.js';
import { tipFor } from './tips.js';

const wait = ( ms ) => new Promise( ( r ) => setTimeout( r, ms ) );
// failure details stay ASCII (Vietnamese text as \u escapes)
const asc = ( s ) => String( s ).replace( /[^\x20-\x7e]/g, ( c ) => '\\u' + c.charCodeAt( 0 ).toString( 16 ).padStart( 4, '0' ) );
// an animation frame, or 100 ms if the host stalls animation frames
const nextFrame = () => new Promise( ( r ) => {
  const g = setTimeout( r, 100 );
  requestAnimationFrame( () => { clearTimeout( g ); r(); } );
} );

// The skull's outline on the canvas (CSS px), from the same surface points the fitting uses.
function outlineBox( viewer ) {
  const cam = viewer.camera, W = viewer.width, H = viewer.height;
  const pts = viewer._outlinePoints();
  let x0 = Infinity, x1 = - Infinity, y0 = Infinity, y1 = - Infinity;
  const v = new THREE.Vector3();
  cam.updateMatrixWorld();
  cam.updateProjectionMatrix();
  for ( let i = 0; i < pts.length; i += 3 ) {
    v.set( pts[ i ], pts[ i + 1 ], pts[ i + 2 ] ).applyMatrix4( viewer.root.matrixWorld ).project( cam );
    const px = ( v.x + 1 ) / 2 * W, py = ( 1 - v.y ) / 2 * H;
    x0 = Math.min( x0, px ); x1 = Math.max( x1, px ); y0 = Math.min( y0, py ); y1 = Math.max( y1, py );
  }
  return { x0, x1, y0, y1 };
}

async function settle( viewer ) {
  for ( let i = 0; i < 40 && ( viewer.tween || viewer._raf ); i ++ ) await nextFrame();
  await nextFrame();
}

// Render once and read the pixels straight after (same task), via a 2D canvas.
function readFrame( viewer ) {
  return new Promise( ( resolve ) => {
    viewer.afterRender = () => {
      const src = viewer.renderer.domElement;
      const w = 240, h = Math.max( 1, Math.round( 240 * src.height / src.width ) );
      const c = document.createElement( 'canvas' );
      c.width = w; c.height = h;
      const ctx = c.getContext( '2d', { willReadFrequently: true } );
      ctx.drawImage( src, 0, 0, w, h );
      const d = ctx.getImageData( 0, 0, w, h ).data;
      let opaque = 0;
      const colours = new Set();
      for ( let i = 0; i < d.length; i += 4 ) {
        if ( d[ i + 3 ] > 200 ) {
          opaque ++;
          colours.add( ( d[ i ] >> 4 ) << 8 | ( d[ i + 1 ] >> 4 ) << 4 | ( d[ i + 2 ] >> 4 ) );
        }
      }
      resolve( { opaqueFraction: + ( opaque / ( w * h ) ).toFixed( 3 ), distinctColours: colours.size } );
    };
    viewer.renderNow();
  } );
}

// Render once and read one pixel (client coordinates) as sRGB 0..255.
function readPixel( viewer, x, y ) {
  return new Promise( ( resolve ) => {
    viewer.afterRender = () => {
      const src = viewer.renderer.domElement, r = src.getBoundingClientRect();
      const sx = Math.round( ( x - r.left ) * src.width / r.width ), sy = Math.round( ( y - r.top ) * src.height / r.height );
      const c = document.createElement( 'canvas' );
      c.width = c.height = 1;
      const ctx = c.getContext( '2d', { willReadFrequently: true } );
      ctx.drawImage( src, sx, sy, 1, 1, 0, 0, 1, 1 );
      const d = ctx.getImageData( 0, 0, 1, 1 ).data;
      resolve( [ d[ 0 ], d[ 1 ], d[ 2 ], d[ 3 ] ] );
    };
    viewer.renderNow();
  } );
}

export async function runSelfTest( app ) {
  const { viewer, manifest } = app;
  const S = window.__skull;
  const out = { ok: true, failures: [], ua: navigator.userAgent, three: THREE.REVISION };
  const pre = document.getElementById( 'selftest' );
  const stage = ( name ) => { out.stage = name; pre.textContent = JSON.stringify( { running: name, now: Math.round( performance.now() ), date: Date.now() - Math.round( performance.timeOrigin ), frames: viewer.frameCount, trees: viewer.treesReady, level: viewer.level } ); };
  const check = ( name, pass, detail ) => { if ( ! pass ) { out.ok = false; out.failures.push( name + ( detail ? ': ' + detail : '' ) ); } };
  const forcedToon = new URLSearchParams( location.search ).get( 'shader' ) === 'toon';
  try {
    stage( 'wait first frame' );
    for ( let i = 0; i < 100 && ! viewer.firstFrameAt; i ++ ) await wait( 50 );
    check( 'first frame', !! viewer.firstFrameAt );
    out.firstFrameMs = Math.round( viewer.firstFrameAt );
    out.load = viewer.lastLoad;
    out.shader = viewer.shaderPath;
    out.antialias = viewer.antialias;
    out.gpu = viewer.gpuString();

    out.style = viewer.style;

    stage( 'parts' );
    // 1. every manifest part found in the GLB
    out.partsInManifest = manifest.parts.length;
    out.partsFound = manifest.parts.length - viewer.lastLoad.missing.length;
    check( 'all parts found', viewer.lastLoad.missing.length === 0, viewer.lastLoad.missing.join( ',' ) );
    if ( ! new URLSearchParams( location.search ).has( 'level' ) ) check( 'starts at Medium', viewer.level === 'medium', String( viewer.level ) );
    check( 'triangles match manifest', viewer.levelTriangles === manifest.levels[ viewer.level ].triangles, viewer.levelTriangles + ' vs ' + manifest.levels[ viewer.level ].triangles );

    stage( 'picks' );
    // 2. pick three parts at the projected centres of their bounding boxes (front view)
    viewer.view( 'front', 0 );
    await settle( viewer );
    const pickAt = ( id ) => {
      const bb = manifest.parts.find( ( p ) => p.id === id ).bbox;
      const c = new THREE.Vector3().fromArray( bb.min ).add( new THREE.Vector3().fromArray( bb.max ) ).multiplyScalar( 0.5 );
      const s = viewer.toClient( c );
      const t0 = performance.now();
      const hit = viewer.pick( s.x, s.y );
      return { want: id, hit, x: Math.round( s.x ), y: Math.round( s.y ), ms: + ( performance.now() - t0 ).toFixed( 2 ), bvh: viewer.treesReady };
    };
    const targets = [ 'frontal_bone', 'maxilla_r', 'zygomatic_bone_l' ];
    // plain raycasting (no bounds trees yet, or trees set aside for this check)
    {
      const geoms = [ ...viewer.parts.values() ].filter( ( p ) => p.mesh ).map( ( p ) => p.mesh.geometry );
      const kept = geoms.map( ( g ) => g.boundsTree );
      geoms.forEach( ( g ) => { g.boundsTree = undefined; } );
      try { out.picksBeforeTrees = targets.map( pickAt ).map( ( p ) => ( { ...p, bvh: false } ) ); } finally { geoms.forEach( ( g, i ) => { if ( kept[ i ] && ! g.boundsTree ) g.boundsTree = kept[ i ]; } ); }
      const goodPlain = out.picksBeforeTrees.filter( ( p ) => p.hit === p.want ).length;
      check( 'plain raycast picks', goodPlain >= 2, goodPlain + ' of 3' );
    }
    for ( let i = 0; i < 100 && ! viewer.treesReady; i ++ ) await wait( 50 );
    check( 'bounds trees built', viewer.treesReady );
    out.treeMs = Math.round( viewer.treeMs || 0 );
    out.picks = targets.map( pickAt );
    const good = out.picks.filter( ( p ) => p.hit === p.want ).length;
    check( 'picks hit the expected parts', good >= 2, good + ' of 3' );
    check( 'picks hit something', out.picks.every( ( p ) => p.hit ) );
    // clicking empty space clears
    viewer.select( out.picks[ 0 ].hit );
    const r = viewer.canvas.getBoundingClientRect();
    const empty = viewer.pick( r.left + r.width - 60, r.top + r.height - 30 );
    out.emptyPick = empty;
    viewer.select( empty );
    check( 'empty pick clears selection', viewer.selected === null );
    viewer.select( 'mandible' );

    stage( 'colour' );
    // 3. colouring (on an unselected bone with nothing selected: while a part is selected every
    // other part recedes into the same grey in both colourings)
    viewer.select( null );
    const before = viewer.parts.get( 'frontal_bone' ).mat.uniforms.uBase.value.getHexString();
    app.setLook( app.state.look === 'coded' ? 'natural' : 'coded' );
    const after = viewer.parts.get( 'frontal_bone' ).mat.uniforms.uBase.value.getHexString();
    check( 'colouring switch changes tones', before !== after );
    viewer.select( 'mandible' );
    const fadedCoded = viewer.parts.get( 'frontal_bone' ).mat.uniforms.uBase.value.getHexString();
    out.pixelsColoured = await readFrame( viewer );
    app.setLook( app.state.look === 'coded' ? 'natural' : 'coded' );
    const fadedNatural = viewer.parts.get( 'frontal_bone' ).mat.uniforms.uBase.value.getHexString();
    out.fadedTone = fadedNatural;
    check( 'receded parts take the same grey in both colourings', fadedCoded === fadedNatural && fadedNatural !== before && fadedNatural !== after );

    stage( 'levels' );
    // 4. another level and back (Low when starting at Medium), keeping camera, selection and hidden parts
    out.startLevel = viewer.level;
    const first = viewer.level, other = first === 'medium' ? 'low' : 'medium';
    viewer.hide( 'hyoid_bone' );
    const cam = viewer.camera.position.clone();
    await app.setLevel( other );
    await settle( viewer );
    out.otherLevel = { level: other, triangles: viewer.levelTriangles, missing: viewer.lastLoad.missing, downloadMs: Math.round( viewer.lastLoad.downloadMs ), parseMs: Math.round( viewer.lastLoad.parseMs ) };
    check( other + ' loaded', viewer.level === other && viewer.levelTriangles === manifest.levels[ other ].triangles );
    check( 'selection kept', viewer.selected === 'mandible' );
    check( 'hidden kept', viewer.parts.get( 'hyoid_bone' ).hidden && ! viewer.parts.get( 'hyoid_bone' ).mesh.visible );
    check( 'camera kept', viewer.camera.position.distanceTo( cam ) < 1e-6 );
    // the remaining level too, so the baked attributes are checked at every level
    for ( const lv of [ 'low', 'medium', 'full' ] ) if ( ! viewer.attrCheck?.[ lv ] ) { await app.setLevel( lv ); await settle( viewer ); }
    await app.setLevel( first );
    await settle( viewer );
    check( 'back to ' + first, viewer.level === first && viewer.levelTriangles === manifest.levels[ first ].triangles );
    viewer.showAll();
    // shape normal and shading data on all 51 meshes at every level
    out.attributes = viewer.attrCheck;
    for ( const lv of [ 'low', 'medium', 'full' ] ) {
      const a = viewer.attrCheck?.[ lv ];
      check( 'baked attributes at ' + lv, !! a && a.meshes === manifest.parts.length && a.snormal === a.meshes && a.aux === a.meshes, JSON.stringify( a ) );
    }

    stage( 'outlines' );
    // 5. outlines on / off
    await settle( viewer );
    const hulls = () => [ ...viewer.parts.values() ].filter( ( p ) => p.hullMesh && p.hullMesh.visible ).length;
    viewer.renderNow();
    const callsOn = viewer.lastInfo.calls, hullsOn = hulls();
    app.setOutlines( false );
    viewer.renderNow();
    const callsOff = viewer.lastInfo.calls, hullsOff = hulls();
    app.setOutlines( true );
    out.drawCalls = { outlinesOn: callsOn, outlinesOff: callsOff };
    // exactly the hulls of the parts that are not selected go (103 -> 53 with the mandible
    // selected); the fallback toon material draws no outlines, so with shader=toon the toggle
    // changes nothing (an unforced fallback fails here and in 'cel shader in use')
    check( 'outlines toggle', forcedToon ? callsOff === callsOn
      : ( ! viewer.fallback && hullsOff === ( viewer.selected ? 1 : 0 ) && hullsOn > hullsOff && callsOn - callsOff === hullsOn - hullsOff ),
    callsOn + ' -> ' + callsOff + ', hulls ' + hullsOn + ' -> ' + hullsOff );

    stage( 'pen' );
    // pen (Apple Pencil): a tap selects, a drag never turns the model
    viewer.view( 'front', 0 );
    await settle( viewer );
    viewer.select( null );
    const canvas = viewer.canvas;
    const fb = manifest.parts.find( ( p ) => p.id === 'frontal_bone' ).bbox;
    const fp = viewer.toClient( new THREE.Vector3().fromArray( fb.min ).add( new THREE.Vector3().fromArray( fb.max ) ).multiplyScalar( 0.5 ) );
    const pen = ( type, x, y ) => new PointerEvent( type, { pointerId: 77, pointerType: 'pen', isPrimary: true, clientX: x, clientY: y, button: 0, buttons: type === 'pointerup' ? 0 : 1, pressure: 0.5, bubbles: true, cancelable: true, composed: true } );
    canvas.dispatchEvent( pen( 'pointerdown', fp.x, fp.y ) );
    canvas.dispatchEvent( pen( 'pointerup', fp.x, fp.y ) );
    out.penTap = viewer.selected;
    check( 'pen tap selects', viewer.selected === 'frontal_bone', String( viewer.selected ) );
    const cam0 = viewer.camera.position.clone();
    canvas.dispatchEvent( pen( 'pointerdown', fp.x, fp.y ) );
    for ( let k = 1; k <= 6; k ++ ) canvas.dispatchEvent( pen( 'pointermove', fp.x + k * 25, fp.y + k * 10 ) );
    canvas.dispatchEvent( pen( 'pointerup', fp.x + 150, fp.y + 60 ) );
    await settle( viewer );
    out.penDragMoved = viewer.camera.position.distanceTo( cam0 );
    check( 'pen drag does not orbit', out.penDragMoved < 1e-9 );
    check( 'controls enabled after pen', viewer.controls.enabled === true );

    stage( 'touch and mouse' );
    // our own tap logic (OrbitControls is switched off here: it cannot capture synthetic pointers)
    viewer.controls.enabled = false;
    const ptr = ( type, kind, id, x, y, button = 0 ) => new PointerEvent( type, { pointerId: id, pointerType: kind, isPrimary: true, clientX: x, clientY: y, button, buttons: type === 'pointerup' ? 0 : ( button === 2 ? 2 : 1 ), bubbles: true, cancelable: true, composed: true } );
    const gesture = ( kind, id, pts, button = 0 ) => {
      canvas.dispatchEvent( ptr( 'pointerdown', kind, id, pts[ 0 ][ 0 ], pts[ 0 ][ 1 ], button ) );
      for ( let k = 1; k < pts.length; k ++ ) canvas.dispatchEvent( ptr( 'pointermove', kind, id, pts[ k ][ 0 ], pts[ k ][ 1 ], button ) );
      const last = pts[ pts.length - 1 ];
      canvas.dispatchEvent( ptr( 'pointerup', kind, id, last[ 0 ], last[ 1 ], button ) );
    };
    viewer.select( null );
    gesture( 'touch', 81, [ [ fp.x, fp.y ] ] );
    out.touchTap = viewer.selected;
    check( 'touch tap selects', viewer.selected === 'frontal_bone', String( viewer.selected ) );
    viewer.select( null );
    gesture( 'touch', 82, [ [ fp.x, fp.y ], [ fp.x + 20, fp.y ], [ fp.x + 60, fp.y + 10 ] ] );
    check( 'touch drag does not select', viewer.selected === null, String( viewer.selected ) );
    gesture( 'mouse', 1, [ [ fp.x, fp.y ], [ fp.x + 30, fp.y ], [ fp.x + 90, fp.y + 20 ] ] );
    check( 'mouse drag does not select', viewer.selected === null, String( viewer.selected ) );
    gesture( 'mouse', 1, [ [ fp.x, fp.y ] ], 2 );
    check( 'right click does not select', viewer.selected === null, String( viewer.selected ) );
    // two fingers down together (pinch), lifted where they started: no selection
    canvas.dispatchEvent( ptr( 'pointerdown', 'touch', 91, fp.x, fp.y ) );
    canvas.dispatchEvent( ptr( 'pointerdown', 'touch', 92, fp.x + 40, fp.y ) );
    canvas.dispatchEvent( ptr( 'pointerup', 'touch', 91, fp.x, fp.y ) );
    canvas.dispatchEvent( ptr( 'pointerup', 'touch', 92, fp.x + 40, fp.y ) );
    check( 'pinch does not select', viewer.selected === null, String( viewer.selected ) );
    viewer.controls.enabled = true;

    stage( 'tone' );
    // a known spot (centre of the frontal bone, front view, nothing selected) must show the
    // frontal's natural base tone (it is open and faces the light in every style): catches
    // wrong shading or a doubled sRGB step
    {
      const was = app.state.look;
      if ( was !== 'natural' ) app.setLook( 'natural' );
      await settle( viewer );
      // project again: the picture shifted when the name card closed
      const fq = viewer.toClient( new THREE.Vector3().fromArray( fb.min ).add( new THREE.Vector3().fromArray( fb.max ) ).multiplyScalar( 0.5 ) );
      out.toneAt = [ Math.round( fq.x ), Math.round( fq.y ) ];
      const px = await readPixel( viewer, fq.x, fq.y );
      const p = viewer.parts.get( 'frontal_bone' );
      const want = '#' + p.natural.base.getHexString();
      // getHexString() gives sRGB, the same space as the canvas pixels
      const dist = Math.max( ...[ 1, 3, 5 ].map( ( i, k ) => Math.abs( parseInt( want.slice( i, i + 2 ), 16 ) - px[ k ] ) ) );
      out.tone = { pixel: px, base: want, maxChannelDiff: dist };
      check( 'frontal shows its base tone', dist <= 12, JSON.stringify( out.tone ) );
      if ( was !== 'natural' ) app.setLook( was );
    }

    stage( 'tips' );
    // memory tips: file loads, every part resolves, exact texts on the card in both
    // languages, upper and lower teeth differ, More / Less, class tips in the parts list
    {
      const $ = ( id ) => document.getElementById( id );
      const tips = await Promise.race( [ app.tipsReady, wait( 8000 ).then( () => null ) ] );
      check( 'tips file loads', !! tips );
      if ( tips ) {
        const missing = [], boneTips = new Set(), toothTips = new Set();
        let bones = 0, teeth = 0;
        for ( const p of manifest.parts ) {
          const tip = tipFor( p );
          if ( ! ( tip && [ 'vi', 'en' ].every( ( l ) => tip.hook[ l ] && tip.more[ l ] ) ) ) { missing.push( p.id ); continue; }
          if ( p.fdi ) { teeth ++; toothTips.add( tip ); } else { bones ++; boneTips.add( tip ); }
        }
        out.tips = { parts: manifest.parts.length, boneParts: bones, boneTips: boneTips.size, teeth, toothTips: toothTips.size };
        check( 'every part has a tip', ! missing.length, missing.join( ',' ) );
        check( 'tip counts (23 bones / 15 tips, 28 teeth / 14 tips)', bones === 23 && boneTips.size === 15 && teeth === 28 && toothTips.size === 14, JSON.stringify( out.tips ) );

        const was = { lang: app.state.lang, open: app.state.tipOpen };
        const langBtn = ( l ) => document.querySelector( `#lang-seg button[data-lang="${ l }"]` ).click();
        const hook = () => $( 'card-tip-hook' ).textContent;
        const toggle = $( 'card-tip-toggle' ), text = $( 'card-tip-text' );
        langBtn( 'vi' );
        viewer.select( 'frontal_bone' );
        check( 'card shows the tip', ! $( 'card' ).hidden && ! $( 'card-tip' ).hidden );
        check( 'frontal hook (vi) exact', hook() === tips.bones.frontal_bone.hook.vi, asc( hook() ) );
        check( 'tip label (vi)', $( 'card-tip-label' ).textContent === tips.label.vi, asc( $( 'card-tip-label' ).textContent ) );
        langBtn( 'en' );
        check( 'frontal hook (en) exact', hook() === tips.bones.frontal_bone.hook.en, asc( hook() ) );
        check( 'tip label (en)', $( 'card-tip-label' ).textContent === tips.label.en, asc( $( 'card-tip-label' ).textContent ) );
        langBtn( 'vi' );
        viewer.select( 'tooth_11' );
        const h11 = hook();
        viewer.select( 'tooth_41' );
        const h41 = hook();
        check( 'tooth_11 hook = teeth 1 upper', h11 === tips.teeth[ '1' ].upper.hook.vi, asc( h11 ) );
        check( 'tooth_41 hook = teeth 1 lower', h41 === tips.teeth[ '1' ].lower.hook.vi, asc( h41 ) );
        check( 'upper and lower tooth hooks differ', h11 !== h41 );
        if ( app.state.tipOpen ) toggle.click(); // start closed
        check( 'tip closed', text.hidden && toggle.getAttribute( 'aria-expanded' ) === 'false' && toggle.textContent === tips.more_label.vi, asc( toggle.textContent ) );
        toggle.click();
        check( 'More opens the text', ! text.hidden && text.textContent === tips.teeth[ '1' ].lower.more.vi && toggle.getAttribute( 'aria-expanded' ) === 'true' && toggle.textContent === tips.less_label.vi, asc( toggle.textContent ) );
        viewer.select( 'frontal_bone' );
        check( 'open state carries to the next part', ! text.hidden && text.textContent === tips.bones.frontal_bone.more.vi );
        await nextFrame();
        // layout: the card stays in its column and off the other controls; the button is big enough
        const R = ( id ) => $( id ).getBoundingClientRect();
        const overlap = ( a, b ) => a.left < b.right && b.left < a.right && a.top < b.bottom && b.top < a.bottom;
        const cr = R( 'card' ), sr = R( 'side' );
        out.tipLayout = { card: [ Math.round( cr.top ), Math.round( cr.bottom ) ], side: [ Math.round( sr.top ), Math.round( sr.bottom ) ], button: Math.round( toggle.getBoundingClientRect().height ) };
        check( 'tip button at least 44 px tall', toggle.getBoundingClientRect().height >= 44, String( out.tipLayout.button ) );
        check( 'card stays in its column', cr.top >= sr.top - 1 && cr.bottom <= sr.bottom + 1, JSON.stringify( out.tipLayout ) );
        check( 'card covers no other control', ! overlap( cr, R( 'views' ) ) && ! overlap( cr, R( 'tools' ) ) && ! overlap( cr, R( 'topbar' ) ) );
        // with the parts list open too: the card keeps its name, buttons and some of the tip, inside the column
        viewer.select( 'sphenoid_bone' ); // the longest "more" text
        $( 'parts-toggle' ).click();
        await nextFrame();
        {
          const c2 = R( 'card' ), s2 = R( 'side' ), body = $( 'card-body' ), act = document.querySelector( '#card .card-actions' ).getBoundingClientRect();
          out.tipLayoutListOpen = { card: [ Math.round( c2.top ), Math.round( c2.bottom ) ], body: body.clientHeight, actionsBottom: Math.round( act.bottom ), side: [ Math.round( s2.top ), Math.round( s2.bottom ) ], parts: Math.round( R( 'parts' ).height ) };
          check( 'card and open list share the column', c2.bottom <= s2.bottom + 1 && act.bottom <= c2.bottom + 1 && body.clientHeight >= 100 && R( 'parts' ).height >= 150 && R( 'parts' ).bottom <= s2.bottom + 1, JSON.stringify( out.tipLayoutListOpen ) );
        }
        $( 'parts-toggle' ).click();
        toggle.click();
        check( 'Less closes the text', text.hidden && toggle.textContent === tips.more_label.vi );
        // class tips in the parts list: cranial, facial and the teeth tip once
        const boxes = [ ...document.querySelectorAll( '#parts-list .tip-list' ) ].filter( ( b ) => ! b.hidden );
        out.classTips = boxes.map( ( b ) => b.dataset.tipCls );
        check( 'class tips in the parts list', out.classTips.join() === 'cranial,facial,teeth', out.classTips.join() );
        const cranial = boxes.find( ( b ) => b.dataset.tipCls === 'cranial' );
        check( 'cranial class hook exact', !! cranial && cranial.querySelector( '.tip-hook' ).textContent === tips.classes.cranial.hook.vi );
        if ( cranial ) {
          const b = cranial.querySelector( '.tip-toggle' ), m = cranial.querySelector( '.tip-more' );
          b.click();
          const opened = ! m.hidden && m.textContent === tips.classes.cranial.more.vi;
          b.click();
          check( 'class tip More / Less', opened && m.hidden );
        }
        if ( app.state.tipOpen !== was.open ) toggle.click();
        langBtn( was.lang );
        viewer.select( null );
      }
    }

    stage( 'focus' );
    // a part picked from the list (or select=) faces the viewer and the whole skull stays inside
    // the free area (clear of the top bar, the view pill, the card and the list); the card's
    // middle has no needless scrollbar; the row and the class tip above it are not cut in half
    {
      const $ = ( id ) => document.getElementById( id );
      const closeTip = app.state.tipOpen;
      if ( closeTip ) $( 'card-tip-toggle' ).click();
      $( 'parts-toggle' ).click();
      await nextFrame();
      out.focus = {};
      for ( const id of [ 'tooth_17', 'sphenoid_bone', 'frontal_bone' ] ) {
        $( 'parts-list' ).scrollTop = 0;
        viewer.select( id ); // like a pick from the list: the row scrolls into view
        viewer.focusPart( id, 0 );
        await settle( viewer );
        const b = outlineBox( viewer ), ins = viewer.insets, W = viewer.width, H = viewer.height;
        const f = out.focus[ id ] = { box: [ b.x0, b.y0, b.x1, b.y1 ].map( Math.round ), free: [ ins.left, ins.top, W - ins.right, H - ins.bottom ].map( Math.round ) };
        check( 'picked ' + id + ': whole skull inside the free area', b.x0 >= ins.left - 1 && b.y0 >= ins.top - 1 && b.x1 <= W - ins.right + 1 && b.y1 <= H - ins.bottom + 1 && W - ins.right < $( 'card' ).getBoundingClientRect().left + 1, JSON.stringify( f ) );
        {
          // the card keeps its full height whenever the column has room for it next to the list
          // at its smallest; only when it has not does the card's middle scroll (list at its minimum)
          const body = $( 'card-body' ), side = $( 'side' ), parts = $( 'parts' );
          const natural = $( 'card' ).offsetHeight + body.scrollHeight - body.clientHeight;
          const partsMin = parseFloat( getComputedStyle( parts ).minHeight ) || 0;
          const room = side.clientHeight - parseFloat( getComputedStyle( side ).rowGap || '0' ) - partsMin;
          f.body = { scroll: body.scrollHeight, client: body.clientHeight, cardNatural: natural, room: Math.round( room ), parts: Math.round( parts.offsetHeight ) };
          f.body.fits = natural <= room + 1;
          check( 'card middle scrolls only when it must (' + id + ', list open, tip closed)', f.body.fits ? body.scrollHeight <= body.clientHeight + 1 : parts.offsetHeight <= partsMin + 1, JSON.stringify( f.body ) );
        }
        if ( id === 'tooth_17' ) {
          const lr = $( 'parts-list' ).getBoundingClientRect();
          const tr = document.querySelector( '#parts-list .tip-list[data-tip-cls="teeth"]' ).getBoundingClientRect();
          const rr = document.querySelector( '#parts-list .part-btn[data-id="tooth_17"]' ).getBoundingClientRect();
          const inside = ( r ) => r.top >= lr.top - 1 && r.bottom <= lr.bottom + 1, outside = ( r ) => r.bottom <= lr.top + 1 || r.top >= lr.bottom - 1;
          f.list = [ lr.top, lr.bottom, tr.top, tr.bottom, rr.top, rr.bottom ].map( Math.round );
          check( 'selected row in view, class tip above it not cut', inside( rr ) && ( inside( tr ) || outside( tr ) ), JSON.stringify( f.list ) );
        }
      }
      $( 'parts-toggle' ).click();
      if ( closeTip ) $( 'card-tip-toggle' ).click();
      viewer.select( null );
    }

    stage( 'home' );
    // the home view: upright (camera up = Frankfurt up), 10 to 15 degrees above the
    // Frankfurt horizontal, from the front-right, outline about 80 % of the free area
    viewer.view( 'home', 0 );
    await settle( viewer );
    {
      const cam = viewer.camera, off = cam.position.clone().sub( viewer.controls.target );
      const up = cam.up.clone().normalize();
      const elev = THREE.MathUtils.radToDeg( Math.asin( off.clone().normalize().dot( up ) ) );
      const W = viewer.width, H = viewer.height, ins = viewer.insets;
      const { x0, x1, y0, y1 } = outlineBox( viewer );
      const fw = W - ins.left - ins.right, fh = H - ins.top - ins.bottom;
      const fill = Math.max( ( x1 - x0 ) / fw, ( y1 - y0 ) / fh );
      const dx = ( ( x0 + x1 ) / 2 - ( ins.left + fw / 2 ) ) / fw, dy = ( ( y0 + y1 ) / 2 - ( ins.top + fh / 2 ) ) / fh;
      // anterior of the skull (Frankfurt front) points towards the camera's side, right of the skull = -X
      out.home = { elevationDeg: + elev.toFixed( 1 ), fill: + fill.toFixed( 3 ), centreOff: [ + dx.toFixed( 3 ), + dy.toFixed( 3 ) ], fromRight: off.x < 0, fromFront: off.z > 0, upY: + up.y.toFixed( 4 ), upZ: + up.z.toFixed( 4 ) };
      check( 'home view 10-15 deg above Frankfurt', elev >= 10 && elev <= 15, JSON.stringify( out.home ) );
      check( 'home view from the front-right', off.x < 0 && off.z > 0 );
      check( 'home view upright (Frankfurt up)', up.z > 0.05 && up.y > 0.99 );
      check( 'home view fills about 80 %', fill > 0.76 && fill < 0.84 && Math.abs( dx ) < 0.03 && Math.abs( dy ) < 0.03, JSON.stringify( out.home ) );
    }

    stage( 'speed' );
    // 6. one-second speed test
    viewer.view( 'home', 0 );
    await settle( viewer );
    const sp = await runSpeedTest( viewer, { moveSec: 0.67, restSec: 0.33 } );
    out.speed = sp.phases.map( ( p ) => ( { name: p.name, ratio: p.ratio, frames: p.frames, fps: + p.fps.toFixed( 1 ), p95: + p.p95.toFixed( 1 ), renderMs: + p.renderMs.toFixed( 2 ) } ) );
    check( 'speed test drew frames', sp.phases.every( ( p ) => p.frames > 0 ) );

    stage( 'pixels' );
    // 7. pixels: not blank, more than one colour
    await settle( viewer );
    out.pixels = await readFrame( viewer );
    check( 'frame not blank', out.pixels.opaqueFraction > 0.02, String( out.pixels.opaqueFraction ) );
    check( 'frame has several colours', out.pixels.distinctColours > 1, String( out.pixels.distinctColours ) );

    // 8. context lost and restored
    stage( 'context' );
    const gl = viewer.renderer.getContext();
    const lose = gl.getExtension( 'WEBGL_lose_context' );
    if ( lose ) {
      const once = ( name ) => new Promise( ( r ) => canvas.addEventListener( name, r, { once: true } ) );
      const lost = once( 'webglcontextlost' ), restored = once( 'webglcontextrestored' );
      lose.loseContext();
      await Promise.race( [ lost, wait( 2000 ) ] );
      await wait( 50 );
      lose.restoreContext();
      await Promise.race( [ restored, wait( 3000 ) ] );
      await settle( viewer );
      await wait( 50 );
      out.context = { lost: viewer.contextLost, restored: viewer.contextRestored, pixels: await readFrame( viewer ) };
      check( 'context restored and drawing', viewer.contextRestored >= 1 && out.context.pixels.opaqueFraction > 0.02, JSON.stringify( out.context ) );
    } else out.context = 'WEBGL_lose_context not available';
    out.canvas = viewer.renderer.domElement.width + 'x' + viewer.renderer.domElement.height;
    out.pixelRatio = viewer.renderer.getPixelRatio();
  } catch ( e ) {
    check( 'exception', false, ( e && e.stack ) ? String( e.stack ).slice( 0, 500 ) : String( e ) );
  }
  out.shader = viewer.shaderPath;
  if ( viewer.shaderError ) out.shaderError = viewer.shaderError;
  // the custom cel shader must be in use, unless shader=toon asked for the fallback (a compile
  // or link failure switches to the fallback silently, so it is checked here)
  check( 'cel shader in use', forcedToon ? !! viewer.fallback : ( ! viewer.fallback && ! viewer.shaderError ), asc( viewer.shaderPath + ' ' + ( viewer.shaderError || '' ) ) );
  out.windowErrors = S.errors.slice();
  out.consoleErrors = S.consoleErrors.slice();
  check( 'no window errors', ! out.windowErrors.length );
  check( 'no console errors', ! out.consoleErrors.length );
  pre.textContent = JSON.stringify( out );
  pre.hidden = false;
  document.title = out.ok ? 'SELFTEST DONE' : 'SELFTEST FAIL';
  return out;
}
