// ?selftest=1 : checks the page end to end and writes one JSON object into <pre id="selftest">.
import * as THREE from 'three';
import { runSpeedTest } from './speedtest.js';
import { FpsMeter } from './viewer.js';
import { runSectionCases } from './cases_sections.js';
import { runPartsCases } from './cases_parts.js';
import { DetailGovernor, LEVELS, SCALES } from './detail.js';
import { Guard, readGuard, writeGuard, afterDeath, bannedAt, allowedAt, offAt, firstLevel, GUARD_KEY, RISK_KEY } from './guard.js';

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
// until the picture is at rest (a glide after a drag lasts a fixed time, not a number of frames),
// at most `ms`
async function untilRest( viewer, ms = 4000 ) {
  const t0 = performance.now();
  while ( ( viewer.moving || viewer._raf ) && performance.now() - t0 < ms ) await nextFrame();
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
  // the stages select parts without spreading (as with spread=button in the address); the
  // Spread apart cases check the default themselves, and it is back at the end
  viewer.cancelApartSoon(); viewer.setApart( false, 0 );
  viewer.spreadOnSelect = false;
  // the stages expect the camera to stay at a selection; the pivot has its own cases at the end
  viewer.pivotOnSelect = false;
  const out = { ok: true, failures: [], ua: navigator.userAgent, three: THREE.REVISION };
  const pre = document.getElementById( 'selftest' );
  // every stage starts with the parts unmoved: a spread is switched off at once
  const stage = ( name ) => { viewer.setApart( false, 0 ); out.stage = name; pre.textContent = JSON.stringify( { running: name, now: Math.round( performance.now() ), date: Date.now() - Math.round( performance.timeOrigin ), frames: viewer.frameCount, trees: viewer.treesReady, level: viewer.level } ); };
  const check = ( name, pass, detail ) => { out.checks = ( out.checks || 0 ) + 1; if ( ! pass ) { out.ok = false; out.failures.push( name + ( detail ? ': ' + detail : '' ) ); } };
  const hooks = { check, stage, out, readFrame, tapBox }; // what the case files get
  const forcedToon = new URLSearchParams( location.search ).get( 'shader' ) === 'toon';
  // the sheet's height at the first selection of the visit (checked in the stage 'card')
  viewer.on( 'select', ( id ) => { if ( id && ! ( 'firstSheet' in out ) ) out.firstSheet = app.sheet.height; } );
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
    // what the address asked for, as the page took it (option runs read this)
    out.startState = { query: location.search, lang: app.state.lang, look: app.state.look, theme: app.state.theme, outlines: app.state.outlines, level: viewer.level, fallback: !! viewer.fallback,
      drawer: ! document.getElementById( 'parts-drawer' ).hidden, listFolded: !! app.state.listFolded, listStays: matchMedia( app.WIDE ).matches && ! matchMedia( app.FEW ).matches };
    // how many times the parts tree's rows were built once its file is in (checked in the stage 'layout')
    await app.treeReady;
    out.treeBuildsAtStart = app.tree.builds;
    out.viewNameAtStart = viewer.viewName(); // checked in the stage 'view mark'
    // the view buttons drawn as pressed at the start (checked in the stage 'layout')
    out.viewMarkAtStart = [ ...document.querySelectorAll( '#views button' ) ].filter( ( b ) => b.getAttribute( 'aria-pressed' ) === 'true' ).map( ( b ) => b.dataset.view );
    // &stages=layout,card: only these, for work on one piece of the page (tests/ipad/README.md)
    const only = ( new URLSearchParams( location.search ).get( 'stages' ) || '' ).split( ',' ).filter( Boolean );
    if ( only.length ) {
      const file = ( url ) => async () => ( await import( url ) ).runCases( app, hooks );
      const all = { 'view mark': () => runViewMarkCases( app, check, out ), layout: () => runLayoutCases( app, check, out ), card: () => runCardCases( app, check, out ),
        section: () => runSectionCases( app, hooks ), regions: file( './cases_regions.js' ), language: file( './cases_language.js' ),
        features: async () => { for ( const url of app.section.caseModules || [] ) await file( url )(); }, notes: file( './notes_cases.js' ), parts: () => runPartsCases( app, hooks ) };
      for ( const name of only ) { stage( name ); if ( all[ name ] ) await all[ name ](); else check( 'stage ' + name + ' exists', false, Object.keys( all ).join( ', ' ) ); }
      return finish();
    }
    // the crash guard's marker as the page found it (a marker left by an earlier visit stays: the
    // guard is off in the self-test)
    let riskAtStart = null;
    try { riskAtStart = sessionStorage.getItem( RISK_KEY ); } catch ( e ) { riskAtStart = 'unreadable'; }

    stage( 'parts' );
    // 1. every manifest part found in the GLB
    out.partsInManifest = manifest.parts.length;
    out.partsFound = manifest.parts.length - viewer.lastLoad.missing.length;
    check( 'all parts found', viewer.lastLoad.missing.length === 0, viewer.lastLoad.missing.join( ',' ) );
    if ( ! new URLSearchParams( location.search ).has( 'level' ) ) check( 'starts at Medium', viewer.level === 'medium', String( viewer.level ) );
    check( 'triangles match manifest', viewer.levelTriangles === manifest.levels[ viewer.level ].triangles, viewer.levelTriangles + ' vs ' + manifest.levels[ viewer.level ].triangles );
    if ( ! app.section.legacyCases ) {
      await sectionCases();
      return finish();
    }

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
    out.treeWay = viewer.treeWay; out.treeLongestMs = Math.round( ( viewer.treeLongestMs || 0 ) * 10 ) / 10; // brief 07
    out.picks = targets.map( pickAt );
    const good = out.picks.filter( ( p ) => p.hit === p.want ).length;
    check( 'picks hit the expected parts', good >= 2, good + ' of 3' );
    check( 'picks hit something', out.picks.every( ( p ) => p.hit ) );
    // a real tap (pointer down and up on the canvas) on empty space keeps the selection and its
    // card; a tap on another part switches to it; the card's X clears (OrbitControls is off for
    // the taps: it cannot capture synthetic pointers)
    {
      const card = document.getElementById( 'card' );
      const tap = ( x, y ) => {
        for ( const type of [ 'pointerdown', 'pointerup' ] ) {
          viewer.canvas.dispatchEvent( new PointerEvent( type, { pointerId: 61, pointerType: 'touch', isPrimary: true, clientX: x, clientY: y, button: 0, buttons: type === 'pointerup' ? 0 : 1, bubbles: true, cancelable: true, composed: true } ) );
        }
      };
      viewer.select( 'frontal_bone' );
      await settle( viewer ); // the picture shifts beside the card
      const r = viewer.canvas.getBoundingClientRect();
      const ex = r.left + r.width - 60, ey = r.top + r.height - 30;
      out.emptyPick = viewer.pick( ex, ey );
      check( 'the empty spot is empty', out.emptyPick === null, String( out.emptyPick ) );
      viewer.controls.enabled = false;
      try {
        tap( ex, ey );
        check( 'tap on empty space keeps the selection and the card', viewer.selected === 'frontal_bone' && ! card.hidden, String( viewer.selected ) );
        const other = [ 'zygomatic_bone_l', 'maxilla_r' ].map( pickAt ).find( ( p ) => p.hit === p.want );
        check( 'a part to tap on', !! other );
        if ( other ) {
          tap( other.x, other.y );
          check( 'tap on another part switches', viewer.selected === other.want && ! card.hidden, String( viewer.selected ) );
        }
      } finally { viewer.controls.enabled = true; }
      document.getElementById( 'card-close' ).click();
      check( 'the card\'s X clears the selection', viewer.selected === null && card.hidden, String( viewer.selected ) );
    }
    viewer.select( 'mandible' );

    stage( 'colour' );
    // 3. colouring; while a part is selected every part keeps its own colours in both colourings
    // (2026-12-07.11: no blue selection colour and no greyed-out rest; the blue outline marks it)
    viewer.select( null );
    const before = viewer.parts.get( 'frontal_bone' ).mat.uniforms.uBase.value.getHexString();
    app.setLook( app.state.look === 'coded' ? 'natural' : 'coded' );
    const after = viewer.parts.get( 'frontal_bone' ).mat.uniforms.uBase.value.getHexString();
    check( 'colouring switch changes tones', before !== after );
    {
      const own = () => {
        const bad = [];
        for ( const [ id, p ] of viewer.parts ) {
          const src = app.state.look === 'coded' ? p.coded : p.natural, u = p.mat.uniforms;
          if ( ! [ 'base', 'mid', 'shade', 'cavity', 'line' ].every( ( k ) => u[ 'u' + k[ 0 ].toUpperCase() + k.slice( 1 ) ].value.equals( src[ k ] ) ) || u.uFx.value !== 1
            || ! p.hullMat.uniforms.uColor.value.equals( src.outline ) ) bad.push( id );
        }
        return bad;
      };
      viewer.select( 'mandible' );
      const tones = {};
      tones[ app.state.look ] = { frontal: viewer.parts.get( 'frontal_bone' ).mat.uniforms.uBase.value.getHexString(), mandible: viewer.parts.get( 'mandible' ).mat.uniforms.uBase.value.getHexString(), notOwn: own() };
      out.pixelsColoured = await readFrame( viewer );
      app.setLook( app.state.look === 'coded' ? 'natural' : 'coded' );
      tones[ app.state.look ] = { frontal: viewer.parts.get( 'frontal_bone' ).mat.uniforms.uBase.value.getHexString(), mandible: viewer.parts.get( 'mandible' ).mat.uniforms.uBase.value.getHexString(), notOwn: own() };
      out.selectedTones = tones;
      const n = tones.natural, c = tones.coded;
      check( 'while a part is selected every part keeps its own colours (both colourings)', n.notOwn.length === 0 && c.notOwn.length === 0 && n.frontal !== c.frontal && n.mandible !== c.mandible, JSON.stringify( tones ) );
      // the blue outline and its dark rim go round the selected part (and the x-ray), in both colourings
      const h = viewer.highlight;
      const f = out.selectedLook = { line: viewer.selLine.visible, rim: viewer.selRim.visible, xray: viewer.xray.visible, color: viewer.selLine.material.uniforms.uColor.value.getHexString(),
        want: h.color.getHexString(), width: viewer.selLine.material.uniforms.uWidth.value, rimWidth: viewer.selRim.material.uniforms.uWidth.value, xrayColor: viewer.xray.material.uniforms.uColor.value.getHexString(),
        geom: viewer.selLine.geometry === viewer.parts.get( 'mandible' ).mesh.geometry,
        glow: viewer.selGlow.length > 0 && viewer.selGlow.every( ( m, i ) => m.visible && m.geometry === viewer.selLine.geometry && m.material.uniforms.uColor.value.equals( h.color )
          && m.material.uniforms.uWidth.value > ( i ? h.glow[ i - 1 ][ 0 ] : h.rimWidth ) ) };
      check( 'the selected part has the blue outline with its rim, a glow round it and the blue x-ray', viewer.fallback || ( f.line && f.rim && f.glow && f.xray && f.geom && f.color === f.want && f.xrayColor === f.want
        && f.width >= 2 && f.width <= 3 && f.rimWidth > f.width ), JSON.stringify( f ) );
      // a new selection pulses once: the outline a little wider for a moment, then back to its
      // width and nothing left running (none with prefers-reduced-motion)
      {
        const reduce = matchMedia( '(prefers-reduced-motion: reduce)' ).matches;
        const grow = () => viewer.selLine.material.uniforms.uGrow.value;
        viewer.select( 'frontal_bone' );
        const started = !! viewer._pulse, t0 = performance.now();
        let peak = 0;
        while ( ( viewer._pulse || performance.now() - t0 < 100 ) && performance.now() - t0 < viewer.highlight.pulseMs + 1500 ) { await nextFrame(); peak = Math.max( peak, grow() ); }
        const p = out.selectPulse = { reduce, testing: viewer.testing, started, peak: + peak.toFixed( 2 ), after: grow(), left: !! viewer._pulse, ms: Math.round( performance.now() - t0 ),
          xrayAlpha: viewer.xray.material.uniforms.uAlpha.value };
        check( 'a new selection pulses once, then the outline is back to its width', viewer.fallback || viewer.testing || ( reduce ? ! started && p.peak === 0
          : started && p.peak > 1 && p.after === 0 && ! p.left && p.ms < viewer.highlight.pulseMs + 1500 ), JSON.stringify( p ) );
        viewer.select( 'mandible' );
        await settle( viewer );
      }
    }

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
    // the remaining level is parsed and kept WITHOUT being shown: nothing on screen changes
    // (same level, same triangles drawn); its baked attributes are checked with the others
    {
      const rest = [ 'low', 'medium', 'full' ].find( ( lv ) => ! viewer.loaded( lv ) );
      if ( rest ) {
        const dl = await viewer.download( rest );
        viewer.renderNow();
        const before = { level: viewer.level, drawn: viewer.lastInfo.triangles, file: viewer.levelTriangles };
        const parsed = await viewer.prepare( rest, dl );
        viewer.renderNow();
        const after = { level: viewer.level, drawn: viewer.lastInfo.triangles, file: viewer.levelTriangles };
        out.prepare = { level: rest, parsed, before, after, loaded: viewer.loaded( rest ) };
        check( 'prepare keeps a level without showing it', parsed && JSON.stringify( before ) === JSON.stringify( after ) && viewer.loaded( rest ), JSON.stringify( out.prepare ) );
      }
    }
    for ( const lv of [ 'low', 'medium', 'full' ] ) if ( ! viewer.attrCheck?.[ lv ] ) { await app.setLevel( lv ); await settle( viewer ); }
    // every level is kept in memory: going back to one does not parse again and takes under 30 ms
    {
      const parses = viewer.parseCount, times = {};
      let right = true;
      for ( const lv of [ 'full', other, first ] ) {
        const t0 = performance.now();
        await app.setLevel( lv );
        times[ lv ] = + ( performance.now() - t0 ).toFixed( 1 );
        right = right && viewer.level === lv && viewer.levelTriangles === manifest.levels[ lv ].triangles;
        await settle( viewer );
      }
      out.levelsBack = { times, parses: viewer.parseCount - parses };
      check( 'kept levels come back at once, without parsing (under 30 ms)', right && viewer.parseCount === parses && Object.values( times ).every( ( x ) => x < 30 ), JSON.stringify( out.levelsBack ) );
      // and they are three distinct sets of geometry
      const sets = [ 'low', 'medium', 'full' ].map( ( lv ) => viewer.kept.get( lv ) );
      const distinct = sets.every( Boolean ) && manifest.parts.every( ( d ) => {
        const g = sets.map( ( s ) => s.geoms.get( d.id ) );
        return g.every( Boolean ) && new Set( g ).size === 3;
      } );
      check( 'kept levels: three distinct geometries for every part', distinct );
    }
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
    // from a known state (outline=0 in the address starts with them off); the address's setting
    // comes back afterwards
    const outlinesWere = app.state.outlines;
    // the inner lines (one draw call for the whole skull) are found while nothing moves
    const inner = viewer.innerLines;
    for ( let i = 0; i < 100 && inner && ! forcedToon && ! inner.facts[ viewer.level ]; i ++ ) await wait( 50 );
    // the named anatomy lines (a section with namedLinesUrl): one more draw call, laid on the
    // level's surfaces once their search trees are there
    const wantNamed = !! viewer.section.namedLinesUrl && ! forcedToon;
    for ( let i = 0; i < 160 && wantNamed && inner && ! ( inner.namedFacts && inner._namedReady() ); i ++ ) { viewer.requestRender(); await wait( 50 ); }
    const innerOn = () => ( inner && inner.mesh.visible ? 1 : 0 ) + ( inner && inner.namedMesh.visible ? 1 : 0 );
    const named1 = () => ( inner && inner.namedMesh.visible ? 1 : 0 );
    // (counted with every part drawn on its own; js/together.js draws the same parts in a few calls, counted after it)
    const tog = viewer.together, togWas = tog.off;
    tog.off = true;
    app.setOutlines( true );
    viewer.renderNow();
    // (the selected part's blue line, its rim and the bands of the glow: one call each)
    const marks = () => [ viewer.selLine, viewer.selRim, ...viewer.selGlow || [] ].filter( ( m ) => m?.visible ).length;
    const callsOn = viewer.lastInfo.calls, hullsOn = hulls(), linesOn = innerOn(), namedOn = named1(), marksOn = marks();
    // the ink outlines (edge-ink.js): one full-screen pass, and the parts drawn once more off
    // screen in place of the hulls (as many draws as there were hulls)
    const ink = viewer.ink, inkOn = ink && ink.mesh.visible ? 1 : 0;
    const inkFacts = ink ? ink.facts() : null, buf = viewer.renderer.getDrawingBufferSize( viewer.camera.position.clone() );
    app.setOutlines( false );
    viewer.renderNow();
    const callsOff = viewer.lastInfo.calls, hullsOff = hulls(), linesOff = innerOn(), marksOff = marks();
    const inkOff = ink && ink.mesh.visible ? 1 : 0;
    tog.off = togWas;
    app.setOutlines( true );
    viewer.renderNow();
    const few = out.together = { ...tog.facts(), calls: viewer.lastInfo.calls };
    check( 'the parts drawn together', forcedToon || togWas || ( few.on && few.parts + few.alone >= hullsOn && few.calls < callsOn / 2 ), JSON.stringify( few ) + ', one by one ' + callsOn );
    out.drawCalls = { outlinesOn: callsOn, outlinesOff: callsOff };
    out.innerLines = inner ? inner.facts : null;
    // every hull goes, the selected part's too, and the inner lines' one call; the blue line round it stays (person
    // 2026-12-22: "no outlines should not apply to the blue highlight"); the fallback toon
    // material draws no outlines, so with shader=toon the toggle changes nothing (an unforced
    // fallback fails here and in 'cel shader in use')
    check( 'outlines toggle', forcedToon ? callsOff === callsOn
      : ( ! viewer.fallback && hullsOff === 0 && marksOff === marksOn && hullsOn > hullsOff && callsOn - callsOff === hullsOn - hullsOff + linesOn - linesOff + inkOn - inkOff + marksOn - marksOff ),
    callsOn + ' -> ' + callsOff + ', hulls ' + hullsOn + ' -> ' + hullsOff + ', inner lines ' + linesOn + ' -> ' + linesOff + ', ink ' + inkOn + ' -> ' + inkOff + ', blue line and rim ' + marksOn + ' -> ' + marksOff );
    // ink outlines: on with the outlines (not with the fallback look or ink=0), their off-screen
    // picture as large as the frame, every shown part drawn into it; off with the outlines
    out.ink = inkFacts;
    check( 'ink outlines', forcedToon || ( ink && ! ink.enabled ) ? inkOn === 0 && inkOff === 0
      : ( inkOn === 1 && inkOff === 0 && ! inkFacts.failed && inkFacts.w === buf.x && inkFacts.h === buf.y && inkFacts.calls === hullsOn ),
    JSON.stringify( inkFacts ) + ', frame ' + buf.x + ' x ' + buf.y + ', parts ' + hullsOn );
    // inner lines: found for the level on screen, drawn with the outlines, gone with them
    check( 'inner lines', forcedToon ? linesOn === 0
      : ( !! inner?.facts[ viewer.level ]?.edges && linesOn === 1 + namedOn && linesOff === 0 ),
    JSON.stringify( inner?.facts[ viewer.level ] || null ) + ', drawn ' + linesOn + ' -> ' + linesOff );
    out.namedLines = inner ? inner.namedFacts : null;
    if ( wantNamed ) check( 'named anatomy lines: read, laid on the level on screen and drawn with the outlines',
      namedOn === 1 && inner.namedFacts.level === viewer.level && inner.namedFacts.edges > 200, JSON.stringify( inner.namedFacts ) + ', drawn ' + namedOn );
    app.setOutlines( outlinesWere );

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
      // the same spot while the frontal is selected (no blue fill) and while another part is
      // selected (no grey fade): the same base tone (projected again: the card may shift the picture)
      const at = async ( id ) => {
        viewer.select( id );
        await settle( viewer );
        const s = viewer.toClient( new THREE.Vector3().fromArray( fb.min ).add( new THREE.Vector3().fromArray( fb.max ) ).multiplyScalar( 0.5 ) );
        const q = await readPixel( viewer, s.x, s.y );
        return { at: [ Math.round( s.x ), Math.round( s.y ) ], pixel: q, diff: Math.max( ...[ 1, 3, 5 ].map( ( i, k ) => Math.abs( parseInt( want.slice( i, i + 2 ), 16 ) - q[ k ] ) ) ) };
      };
      out.toneSelected = { self: await at( 'frontal_bone' ), other: await at( 'mandible' ) };
      viewer.select( null );
      await settle( viewer );
      check( 'the frontal keeps its base tone when selected and when another part is selected', out.toneSelected.self.diff <= 12 && out.toneSelected.other.diff <= 12, JSON.stringify( out.toneSelected ) );
      if ( was !== 'natural' ) app.setLook( was );
    }

    stage( 'tips' );
    // memory tips (the skull pack's tips.json, real tips only): the section card's shared tip box
    // (js/tips_view.js): the gold box first, its "More", "More tips (N)"; a part whose card has
    // no tip shows no box; every shown tip names where it comes from; the region cards carry the
    // class tips; the parts tree shows none
    {
      const $ = ( id ) => document.getElementById( id );
      const content = await Promise.race( [ app.contentReady, wait( 8000 ).then( () => null ) ] );
      check( 'tips: the skull pack content loads (cards, facts, tips)', !! content && content.cards.size > 0 && Object.keys( content.tips ).length > 0 );
      if ( content ) {
        const { bestTip } = await import( './tips_view.js' );
        const box = () => document.querySelector( '#card .tipbox' );
        const toggle = () => document.querySelector( '#card .tipbox-more-toggle' );
        const text = () => document.querySelector( '#card .tipbox .tip-more' );
        const langBtn = ( l ) => document.querySelector( `#lang-seg button[data-lang="${ l }"]` ).click();
        const was = { lang: app.state.lang };
        // every part: a box exactly when its card has a shown tip in the language
        const bad = [], real = [];
        let withBox = 0, without = 0;
        for ( const l of [ 'vi', 'en' ] ) {
          langBtn( l );
          for ( const p of manifest.parts ) {
            viewer.select( p.id );
            const card = content.cardForPart( p.id, app.sectionCard.groups );
            const tips = card ? content.tipLines( card, app.state.crude !== false, l ).tips : [];
            const shown = !! box();
            if ( shown !== tips.length > 0 ) bad.push( p.id + ' ' + l );
            if ( shown ) {
              withBox ++;
              const best = bestTip( tips, l, card.id, content.facts );
              if ( box().querySelector( '.tipbox-main .tip-hook' )?.textContent !== best.text[ l ] ) bad.push( p.id + ' ' + l + ' text' );
            } else without ++;
            for ( const tip of tips ) {
              const ok = [ 'circulating-en', 'circulating-vi', 'name-meaning', 'textbook-simile', 'adapted-vi' ].includes( tip.origin?.type )
                && ( tip.origin.sources || [] ).some( ( row ) => content.sources.get( row.ref )?.url );
              if ( ! ok ) real.push( tip.id );
            }
          }
        }
        out.tips = { withBox, without, bad: bad.slice( 0, 6 ) };
        check( 'tips: a part shows the tip box exactly when its card has a tip, with the best tip for the language', ! bad.length && withBox > 0, JSON.stringify( out.tips ) );
        check( 'tips: every shown tip is a real one (an origin with a source page)', ! real.length, real.slice( 0, 6 ).join( ',' ) );
        langBtn( 'vi' );
        // a part that has a tip in Vietnamese (the English-only mnemonics are not shown in vi)
        const viPart = app.manifest.parts.find( ( p ) => { const c = content.cardForPart( p.id, app.sectionCard.groups ); return c && ( ( b ) => !! b )( bestTip( content.tipLines( c, app.state.crude !== false, 'vi' ).tips, 'vi', c.id, content.facts ) ); } );
        viewer.select( viPart ? viPart.id : 'frontal_bone' );
        check( 'card shows the tip box first in the Overview, under the name and its group', ! $( 'card' ).hidden && !! box()
          && box().compareDocumentPosition( $( 'card-facts' ) ) === Node.DOCUMENT_POSITION_PRECEDING );
        if ( toggle()?.getAttribute( 'aria-expanded' ) === 'true' ) toggle().click(); // start closed
        check( 'tip closed (when the tip has a why line)', ! toggle() || ( text().hidden && toggle().getAttribute( 'aria-expanded' ) === 'false' ) );
        toggle()?.click();
        check( 'More opens the why line', ! toggle() || ( ! text().hidden && toggle().getAttribute( 'aria-expanded' ) === 'true' && text().textContent.length > 0 ) );
        // layout is measured at rest: the card rises 6 px into place when it appears (a 170 ms
        // animation), and a rectangle read during it is up to 6 px lower than the card's place
        const still = async () => {
          await Promise.race( [ Promise.all( $( 'card' ).getAnimations().map( ( a ) => a.finished.catch( () => {} ) ) ), wait( 1500 ) ] );
          await nextFrame();
        };
        await still();
        // layout: the card stays in its place and off the other controls; the button is big enough
        const R = ( id ) => $( id ).getBoundingClientRect();
        const overlap = ( a, b ) => a.left < b.right - 0.5 && b.left < a.right - 0.5 && a.top < b.bottom - 0.5 && b.top < a.bottom - 0.5;
        const drawerOpen = () => ! $( 'parts-drawer' ).hidden;
        // the tab acts like a keyboard press here (a synthetic click has no pointer)
        const setDrawer = ( open ) => { if ( drawerOpen() !== open ) $( 'parts-tab' ).click(); };
        // (redesign) wide, the card is the window's right column; upright, a sheet on the window's bottom edge
        // that leaves the model 140 px under the stage's top strip
        const cardPlace = () => ( matchMedia( app.WIDE ).matches ? { top: 0, bottom: innerHeight } : { top: stripBottom() + 140, bottom: innerHeight } );
        const layoutRule = () => {
          const bad = [], c = R( 'card' ), d = drawerOpen() ? R( 'parts-drawer' ) : null, w = matchMedia( app.WIDE ).matches;
          const inWin = ( r ) => r.left >= - 0.5 && r.top >= - 0.5 && r.right <= innerWidth + 0.5 && r.bottom <= innerHeight + 0.5;
          if ( ! inWin( c ) ) bad.push( 'card leaves the window' );
          if ( d && ! inWin( d ) ) bad.push( 'list leaves the window' );
          if ( d && overlap( c, d ) ) bad.push( 'card over list' );
          if ( overlap( c, R( 'rail' ) ) ) bad.push( 'card over the rail' );
          if ( d && overlap( d, R( 'rail' ) ) ) bad.push( 'list over the rail' );
          // the stage's strips: the chips at its top, the views at its foot (upright the open list lies over them)
          for ( const el of stageControls() ) {
            const r = el.getBoundingClientRect(), name = el.id || el.className;
            if ( ! inWin( r ) ) bad.push( name + ' leaves the window' );
            if ( overlap( c, r ) ) bad.push( 'card over ' + name );
            if ( d && w && overlap( d, r ) ) bad.push( 'list over ' + name );
          }
          return bad;
        };
        const cr = R( 'card' ), sr = cardPlace();
        out.tipLayout = { card: [ Math.round( cr.top ), Math.round( cr.bottom ) ], place: [ Math.round( sr.top ), Math.round( sr.bottom ) ], button: Math.round( toggle().getBoundingClientRect().height ) };
        check( 'tip button at least 44 px tall', toggle().getBoundingClientRect().height >= 44, String( out.tipLayout.button ) );
        check( 'card stays in its place', cr.top >= sr.top - 1 && cr.bottom <= sr.bottom + 1, JSON.stringify( out.tipLayout ) );
        check( 'card covers no other control', ! layoutRule().length, layoutRule().join( ', ' ) );
        // with the parts drawer open too: the card keeps its name, buttons and some of the tip, in its place
        viewer.select( 'sphenoid_bone' ); // a long card
        setDrawer( true );
        await still();
        check( 'card and open drawer cover nothing', ! layoutRule().length, layoutRule().join( ', ' ) );
        {
          const c2 = R( 'card' ), s2 = cardPlace(), d2 = R( 'parts-drawer' ), body = $( 'card-body' ), act = document.querySelector( '#card .card-actions' ).getBoundingClientRect();
          out.tipLayoutDrawerOpen = { card: [ Math.round( c2.left ), Math.round( c2.top ), Math.round( c2.bottom ) ], body: body.clientHeight, actionsBottom: Math.round( act.bottom ), place: [ Math.round( s2.top ), Math.round( s2.bottom ) ], drawer: [ Math.round( d2.right ), Math.round( d2.top ), Math.round( d2.bottom ) ] };
          const apart = matchMedia( app.WIDE ).matches ? d2.right <= c2.left + 1 : d2.bottom <= c2.top + 1;
          check( 'card and open drawer side by side (wide) or the drawer above the card (upright)', c2.bottom <= s2.bottom + 1 && act.bottom <= c2.bottom + 1 && body.clientHeight >= 100 && d2.height >= 150 && apart, JSON.stringify( out.tipLayoutDrawerOpen ) );
        }
        // the card's buttons and the hint line under them stay in view with the tip open or closed,
        // in both languages, with the drawer open or closed; a long card scrolls in its middle
        {
          const bad = [];
          out.cardFit = [];
          for ( const l of [ 'vi', 'en' ] ) {
            langBtn( l );
            for ( const open of [ true, false ] ) {
              if ( toggle() && ( toggle().getAttribute( 'aria-expanded' ) === 'true' ) !== open ) toggle().click();
              for ( const list of [ true, false ] ) {
                setDrawer( list );
                await nextFrame();
                const c = R( 'card' ), sd = cardPlace(), act = document.querySelector( '#card .card-actions' ).getBoundingClientRect(), h = R( 'keep-hint' ), body = $( 'card-body' );
                const tag = l + ( open ? ' tip open' : ' tip closed' ) + ( list ? ' drawer open' : ' drawer closed' );
                const row = { tag, card: [ c.top, c.bottom ].map( Math.round ), place: [ sd.top, sd.bottom ].map( Math.round ), actions: [ act.top, act.bottom ].map( Math.round ), hint: [ h.top, h.bottom ].map( Math.round ), body: [ body.clientHeight, body.scrollHeight ] };
                out.cardFit.push( row );
                const inCard = ( r ) => r.top >= c.top - 1 && r.bottom <= c.bottom + 1 && r.height > 0;
                if ( ! inCard( act ) || ! inCard( h ) || c.bottom > sd.bottom + 1 || c.top < sd.top - 1 || h.height < 36 ) bad.push( JSON.stringify( row ) );
                if ( body.scrollHeight > body.clientHeight + 1 && getComputedStyle( body ).overflowY !== 'auto' ) bad.push( tag + ': card cut without scrolling' );
                const rule = layoutRule();
                if ( rule.length ) bad.push( tag + ': ' + rule.join( ', ' ) );
              }
            }
          }
          check( 'card buttons and hint line in view (tip open / closed, vi / en, drawer open / closed)', ! bad.length, bad.join( '; ' ) );
          langBtn( 'vi' );
          if ( toggle()?.getAttribute( 'aria-expanded' ) !== 'true' ) toggle()?.click();
          setDrawer( true );
        }
        toggle()?.click();
        check( 'Less closes the why line', ! toggle() || ( !! text() && text().hidden && toggle().getAttribute( 'aria-expanded' ) === 'false' ) );
        // the class tips: on the region cards the Parts panel links (cranial, facial, teeth)
        {
          const regionBad = [];
          for ( const id of [ 'cranial', 'facial', 'teeth' ] ) {
            const link = document.querySelector( `#parts-tree .intro .lk[data-card="${ id }"]` );
            if ( ! link ) { regionBad.push( id + ' no link' ); continue; }
            app.tree.ui.reveal( [ ...app.tree.ui.groups.values() ].find( ( g ) => g.node.card === id )?.parts[ 0 ], false );
            link.click();
            await nextFrame();
            const tips = content.tipLines( content.cards.get( id ), true, 'vi' ).tips;
            if ( app.sectionCard.group !== id || ! box() !== ! tips.length ) regionBad.push( id + ' card' );
            $( 'card-close' ).click();
            await nextFrame();
          }
          check( 'tips: the region cards (cranial, facial, teeth) open from the Parts panel and show their class tips', ! regionBad.length, regionBad.join( ',' ) );
        }
        // the Parts panel shows no memory tip (tips are on the cards)
        out.classTips = document.querySelectorAll( '#parts-tree .tip-list, #parts-tree .tr-tip, #parts-tree .tip' ).length;
        check( 'no memory tip in the parts tree (tips are on the cards)', out.classTips === 0, String( out.classTips ) );
        setDrawer( false );
        langBtn( was.lang );
        viewer.select( null );
      }
    }

    stage( 'focus' );
    // a part picked from the parts tree (or select=) faces the viewer and the whole skull stays
    // inside the free area (clear of the top bar, the card and the drawer: upright, a framing that
    // starts with the drawer open frames right of it); the card's middle has no needless
    // scrollbar; the row and the class tip above it are not cut in half (adapted from the old list:
    // a real tap on the tree's row, then the flight)
    {
      const $ = ( id ) => document.getElementById( id );
      $( 'parts-tab' ).click();
      await nextFrame();
      out.focus = {};
      for ( const id of [ 'tooth_17', 'sphenoid_bone', 'frontal_bone' ] ) {
        $( 'parts-tree' ).scrollTop = 0;
        app.tree.ui.reveal( id, false ); // its groups open, as a search or the user's own taps would
        document.querySelector( `#parts-tree .tr-part[data-id="${ id }"] .part-name` ).click(); // the row scrolls into view
        for ( let i = 0; i < 100 && ( viewer.tween || viewer._offT ); i ++ ) await wait( 30 );
        await settle( viewer );
        const b = outlineBox( viewer ), ins = viewer.insets, W = viewer.width, H = viewer.height;
        const f = out.focus[ id ] = { box: [ b.x0, b.y0, b.x1, b.y1 ].map( Math.round ), free: [ ins.left, ins.top, W - ins.right, H - ins.bottom ].map( Math.round ) };
        // the skull's outline lies inside the free rectangle, and that rectangle (canvas px ->
        // page px) is clear of the card, the open drawer and its tab, whether they stand at the side or below
        {
          const cv = viewer.canvas.getBoundingClientRect();
          const free = { left: cv.left + ins.left, top: cv.top + ins.top, right: cv.left + W - ins.right, bottom: cv.top + H - ins.bottom };
          const clear = ( el ) => { const r = el.getBoundingClientRect(); return free.right <= r.left + 1 || r.right <= free.left + 1 || free.bottom <= r.top + 1 || r.bottom <= free.top + 1; };
          f.card = [ 'left', 'top', 'right', 'bottom' ].map( ( k ) => Math.round( $( 'card' ).getBoundingClientRect()[ k ] ) );
          check( 'picked ' + id + ': whole skull inside the free area', viewer.selected === id && b.x0 >= ins.left - 1 && b.y0 >= ins.top - 1 && b.x1 <= W - ins.right + 1 && b.y1 <= H - ins.bottom + 1
            && clear( $( 'card' ) ) && clear( $( 'parts-drawer' ) ) && clear( $( 'parts-tab' ) ), JSON.stringify( f ) );
        }
        {
          // the card keeps its full height whenever its place has room for it; only when it has
          // not does the card's middle scroll (the card at its greatest height)
          const body = $( 'card-body' ), card = $( 'card' );
          const natural = card.offsetHeight + body.scrollHeight - body.clientHeight;
          // (the sheet, upright: its height now is at most what its height's limit allows)
          const sheet = app.sheet.height, barB = $( 'topbar' ).getBoundingClientRect().bottom;
          const room = sheet ? { peek: card.offsetHeight, half: Math.round( innerHeight / 3 ), tall: innerHeight - 41 - barB - 140 }[ sheet ] : parseFloat( getComputedStyle( card ).maxHeight ) || ( innerHeight - 12 - barB - 8 );
          f.body = { scroll: body.scrollHeight, client: body.clientHeight, cardNatural: natural, room: Math.round( room ), card: card.offsetHeight };
          f.body.fits = natural <= room + 1;
          check( 'card middle scrolls only when it must (' + id + ', drawer open, tip closed)', f.body.fits ? body.scrollHeight <= body.clientHeight + 1 : card.offsetHeight >= room - 1, JSON.stringify( f.body ) );
        }
        if ( id === 'tooth_17' ) {
          const lr = $( 'parts-tree' ).getBoundingClientRect();
          const tr = document.querySelector( '#parts-tree .tg[data-gid="teeth_q1"] > .tr-group' ).getBoundingClientRect();
          const rr = document.querySelector( '#parts-tree .tr-part[data-id="tooth_17"]' ).getBoundingClientRect();
          const inside = ( r ) => r.top >= lr.top - 1 && r.bottom <= lr.bottom + 1, outside = ( r ) => r.bottom <= lr.top + 1 || r.top >= lr.bottom - 1;
          f.list = [ lr.top, lr.bottom, tr.top, tr.bottom, rr.top, rr.bottom ].map( Math.round );
          check( 'selected row in view, the group heading above it not cut', inside( rr ) && ( inside( tr ) || outside( tr ) ), JSON.stringify( f.list ) );
        }
      }
      $( 'parts-tab' ).click();
      viewer.select( null );
      await settle( viewer );
    }

    stage( 'isolate' );
    // "Only this" with the real button: the part alone, in the middle of the free area and
    // filling it, and the camera turns about the part; then "Show all" and "Reset"
    {
      const $ = ( id ) => document.getElementById( id );
      const flight = async () => {
        for ( let i = 0; i < 100 && ( viewer.tween || viewer._offT ); i ++ ) await wait( 30 );
        await nextFrame();
      };
      // the part's own vertices (all of them) on the canvas (CSS px, as in outlineBox), and its world box
      const partBox = ( id ) => {
        const p = viewer.parts.get( id ), cam = viewer.camera, W = viewer.width, H = viewer.height;
        const a = p.mesh.geometry.getAttribute( 'position' ).array;
        const world = new THREE.Box3(), v = new THREE.Vector3();
        let x0 = Infinity, x1 = - Infinity, y0 = Infinity, y1 = - Infinity;
        cam.updateMatrixWorld();
        cam.updateProjectionMatrix();
        for ( let i = 0; i < a.length; i += 3 ) {
          v.set( a[ i ], a[ i + 1 ], a[ i + 2 ] ).applyMatrix4( p.mesh.matrixWorld );
          world.expandByPoint( v );
          v.project( cam );
          const px = ( v.x + 1 ) / 2 * W, py = ( 1 - v.y ) / 2 * H;
          x0 = Math.min( x0, px ); x1 = Math.max( x1, px ); y0 = Math.min( y0, py ); y1 = Math.max( y1, py );
        }
        return { x0, x1, y0, y1, world };
      };
      const dirNow = () => viewer._toFrame( viewer.camera.position.clone().sub( viewer.controls.target ) );
      const angle = ( a, b ) => Math.abs( Math.atan2( Math.sin( a - b ), Math.cos( a - b ) ) );
      const allShown = () => [ ...viewer.parts.values() ].every( ( p ) => ! p.hidden && ( ! p.mesh || p.missing || p.mesh.visible ) );
      const r1 = ( x ) => + x.toFixed( 1 );
      out.isolate = {};
      const cases = [ [ 'tooth_44', 'home' ], [ 'tooth_11', 'front' ], [ 'lacrimal_bone_r', 'home' ], [ 'vomer', 'left' ],
        [ 'mandible', 'home' ], [ 'frontal_bone', 'top' ], [ 'hyoid_bone', 'below' ] ];
      for ( const [ id, start ] of cases ) {
        if ( ! viewer.parts.has( id ) ) { check( 'only ' + id + ': part exists', false ); continue; }
        viewer.reset( 0 );
        viewer.view( start, 0 );
        await settle( viewer );
        viewer.select( id );
        await settle( viewer );
        $( 'btn-isolate' ).click();
        await flight();
        const b = partBox( id ), ins = viewer.insets, W = viewer.width, H = viewer.height;
        const fw = W - ins.left - ins.right, fh = H - ins.top - ins.bottom;
        const dx = ( b.x0 + b.x1 ) / 2 - ( ins.left + fw / 2 ), dy = ( b.y0 + b.y1 ) / 2 - ( ins.top + fh / 2 );
        const fill = Math.max( ( b.x1 - b.x0 ) / fw, ( b.y1 - b.y0 ) / fh );
        const mid = b.world.getCenter( new THREE.Vector3() ), half = b.world.getSize( new THREE.Vector3() ).length() / 2;
        const pivot = viewer.controls.target.distanceTo( mid );
        const big = id === 'mandible' || id === 'frontal_bone';
        const f = out.isolate[ id ] = { from: start, off: [ r1( dx ), r1( dy ) ], fill: + fill.toFixed( 3 ), pivotMm: r1( pivot * 1000 ), halfDiagMm: r1( half * 1000 ),
          box: [ b.x0, b.y0, b.x1, b.y1 ].map( Math.round ), free: [ ins.left, ins.top, W - ins.right, H - ins.bottom ].map( Math.round ) };
        check( 'only ' + id + ': in the middle of the free area', Math.abs( dx ) <= 3 && Math.abs( dy ) <= 3, JSON.stringify( f ) );
        check( 'only ' + id + ': inside the free area, filling it', b.x0 >= ins.left - 1 && b.y0 >= ins.top - 1 && b.x1 <= W - ins.right + 1 && b.y1 <= H - ins.bottom + 1
          && ( big ? fill >= 0.76 && fill <= 0.84 : fill >= 0.30 && fill <= 0.84 ), JSON.stringify( f ) );
        check( 'only ' + id + ': the camera turns about the part', pivot <= half, JSON.stringify( f ) );
        check( 'only ' + id + ': alone', viewer._soloPart() === id, String( viewer._soloPart() ) );
      }
      // "Show all" after the last part on its own: the whole skull back in the free area, same side
      {
        const before = dirNow();
        viewer.select( null );   // with a part selected Show all keeps the camera on it; with none it frames the whole skull
        $( 'btn-showall' ).click();
        await flight();
        const after = dirNow();
        const b = outlineBox( viewer ), ins = viewer.insets, W = viewer.width, H = viewer.height;
        const f = out.isolate.showAll = { box: [ b.x0, b.y0, b.x1, b.y1 ].map( Math.round ), free: [ ins.left, ins.top, W - ins.right, H - ins.bottom ].map( Math.round ),
          minDistance: viewer.controls.minDistance, dTheta: + angle( after.theta, before.theta ).toFixed( 4 ), dPhi: + Math.abs( after.phi - before.phi ).toFixed( 4 ) };
        check( 'show all: the whole skull is back inside the free area', b.x0 >= ins.left - 1 && b.y0 >= ins.top - 1 && b.x1 <= W - ins.right + 1 && b.y1 <= H - ins.bottom + 1
          && allShown() && viewer.controls.minDistance === 0.12 && f.dTheta <= 0.02 && f.dPhi <= 0.02, JSON.stringify( f ) );
      }
      // "Reset" after a tooth on its own: every part back, the home view
      {
        viewer.select( 'tooth_44' );
        await settle( viewer );
        $( 'btn-isolate' ).click();
        await flight();
        document.querySelector( '#views button.reset' ).click();
        await flight();
        const pos = viewer.camera.position.clone(), tgt = viewer.controls.target.clone();
        const shown = allShown();
        viewer.view( 'home', 0 );
        await settle( viewer );
        const dPos = pos.distanceTo( viewer.camera.position ), dTgt = tgt.distanceTo( viewer.controls.target );
        const f = out.isolate.reset = { allShown: shown, dPos: + dPos.toExponential( 2 ), dTarget: + dTgt.toExponential( 2 ), minDistance: viewer.controls.minDistance };
        check( 'reset: every part back, home view', shown && dPos <= 1e-4 && dTgt <= 1e-4, JSON.stringify( f ) );
      }

      // the outline box (canvas px) of the points given, and how it sits in the free area
      const boxOf = ( pts ) => {
        const cam = viewer.camera, W = viewer.width, H = viewer.height, v = new THREE.Vector3();
        cam.updateMatrixWorld();
        cam.updateProjectionMatrix();
        let x0 = Infinity, x1 = - Infinity, y0 = Infinity, y1 = - Infinity;
        for ( let i = 0; i < pts.length; i += 3 ) {
          v.set( pts[ i ], pts[ i + 1 ], pts[ i + 2 ] ).applyMatrix4( viewer.root.matrixWorld ).project( cam );
          const px = ( v.x + 1 ) / 2 * W, py = ( 1 - v.y ) / 2 * H;
          x0 = Math.min( x0, px ); x1 = Math.max( x1, px ); y0 = Math.min( y0, py ); y1 = Math.max( y1, py );
        }
        const ins = viewer.insets, fw = W - ins.left - ins.right, fh = H - ins.top - ins.bottom;
        return { dx: r1( ( x0 + x1 ) / 2 - ( ins.left + fw / 2 ) ), dy: r1( ( y0 + y1 ) / 2 - ( ins.top + fh / 2 ) ),
          fill: + Math.max( ( x1 - x0 ) / fw, ( y1 - y0 ) / fh ).toFixed( 3 ), box: [ x0, y0, x1, y1 ].map( Math.round ), free: [ ins.left, ins.top, W - ins.right, H - ins.bottom ].map( Math.round ) };
      };
      const framedWell = ( f ) => Math.abs( f.dx ) <= 2 && Math.abs( f.dy ) <= 2 && f.fill >= 0.76 && f.fill <= 0.84;
      const camDist = () => viewer.camera.position.distanceTo( viewer.controls.target );
      // the end of a flight, at once (the state a flight ends in, as flyTo( ..., 0 ) does)
      const land = () => { viewer._stepTween( Infinity ); viewer._stepOffset( Infinity ); viewer.renderNow(); };

      // "Only this" on EVERY part: its outline (the points the fit uses) in the middle of the free
      // area within 2 px, filling 0.76 to 0.84 of it; the camera distance is the fit's radius,
      // unless the zoom limits clamped it
      {
        const bad = { centre: [], fill: [], dist: [] };
        let clamped = 0;
        for ( const def of manifest.parts ) {
          const id = def.id;
          viewer.reset( 0 );
          viewer.select( id );
          land();
          viewer.isolate( id );
          land();
          const f = boxOf( viewer._partPoints( id ) );
          const c = viewer.controls, fit = viewer.lastFit;
          const want = fit ? THREE.MathUtils.clamp( fit.radius, c.minDistance, c.maxDistance ) : NaN;
          // held back by the zoom limit: the fit itself stops there (and centres for that distance)
          const isClamped = fit && Math.abs( camDist() - c.minDistance ) <= 1e-6;
          if ( isClamped ) clamped ++;
          if ( ! ( Math.abs( f.dx ) <= 2 && Math.abs( f.dy ) <= 2 ) ) bad.centre.push( id + ' ' + f.dx + ',' + f.dy );
          if ( ! ( f.fill >= 0.76 && f.fill <= 0.84 ) && ! ( isClamped && f.fill <= 0.84 ) ) bad.fill.push( id + ' ' + f.fill );
          if ( ! ( Math.abs( camDist() - want ) <= 1e-6 ) ) bad.dist.push( id + ' ' + camDist().toFixed( 5 ) + ' vs ' + want );
        }
        out.isolate.every = { parts: manifest.parts.length, clamped, bad };
        check( 'only (every part): outline in the middle of the free area within 2 px', ! bad.centre.length, bad.centre.join( '; ' ) );
        check( 'only (every part): outline fills 0.76 to 0.84', ! bad.fill.length, bad.fill.join( '; ' ) );
        check( 'only (every part): camera distance is the fit radius', ! bad.dist.length, bad.dist.join( '; ' ) );
      }

      // every tooth alone, seen from above: centred for the distance the camera really uses (a
      // tooth held back by the zoom limit fills less, honestly, but is still in the middle)
      {
        const bad = [];
        let limited = 0;
        for ( const def of manifest.parts.filter( ( d ) => d.material === 'tooth' ) ) {
          viewer.reset( 0 );
          viewer.select( def.id );
          land();
          viewer.isolate( def.id );
          land();
          viewer.view( 'top', 0 );
          land();
          const f = boxOf( viewer._partPoints( def.id ) );
          const atLimit = Math.abs( camDist() - viewer.controls.minDistance ) <= 1e-6;
          if ( atLimit ) limited ++;
          if ( ! ( Math.abs( f.dx ) <= 2 && Math.abs( f.dy ) <= 2 && f.fill <= 0.84 && ( f.fill >= 0.76 || atLimit ) ) ) bad.push( def.id + ' ' + f.dx + ',' + f.dy + ' fill ' + f.fill + ( atLimit ? ' (at the zoom limit)' : '' ) );
        }
        out.isolate.teethTop = { limited, bad };
        check( 'only (every tooth, from above): centred within 2 px, fill at most 0.84 (at least 0.76 unless at the zoom limit)', ! bad.length, bad.join( '; ' ) );
      }

      // a pick of the part (focusPart) while parts are kept frames the parts shown, not the skull
      {
        viewer.reset( 0 );
        viewer.select( 'vomer' );
        land();
        viewer.isolate( 'vomer' );
        land();
        viewer.focusPart( 'vomer', 0 );
        land();
        const f = boxOf( viewer._partPoints( 'vomer' ) );
        const g = viewer.parts.get( 'vomer' ).mesh.geometry;
        if ( ! g.boundingBox ) g.computeBoundingBox();
        const inside = g.boundingBox.clone().applyMatrix4( viewer.parts.get( 'vomer' ).mesh.matrixWorld ).containsPoint( viewer.controls.target );
        out.isolate.focusKept = { ...f, pivotInside: inside };
        check( 'focusPart while keeping frames the part shown (vomer)', framedWell( f ) && inside, JSON.stringify( out.isolate.focusKept ) );
      }

      // the window changes shape but the insets stay the same: a part alone is framed again
      {
        const app$ = $( 'app' );
        viewer.reset( 0 );
        viewer.select( 'vomer' );
        land();
        viewer.isolate( 'vomer' );
        land();
        const ins0 = { ...viewer.insets };
        const W0 = app$.getBoundingClientRect().width, H0 = app$.getBoundingClientRect().height;
        const style0 = app$.getAttribute( 'style' );
        try {
          // like shot=WxH: the app pinned to a size, here 80 px lower (the insets do not change)
          Object.assign( app$.style, { right: 'auto', bottom: 'auto', width: W0 + 'px', height: ( H0 - 80 ) + 'px' } );
          window.dispatchEvent( new Event( 'resize' ) );
          land();
          const f = boxOf( viewer._partPoints( 'vomer' ) );
          const same = [ 'left', 'right', 'top', 'bottom' ].every( ( k ) => Math.abs( viewer.insets[ k ] - ins0[ k ] ) <= 0.5 );
          out.isolate.resized = { ...f, sameInsets: same, height: viewer.height };
          check( 'a resize with the same insets frames the part alone again', framedWell( f ) && viewer.height === Math.round( H0 - 80 ), JSON.stringify( out.isolate.resized ) );
        } finally {
          if ( style0 === null ) app$.removeAttribute( 'style' ); else app$.setAttribute( 'style', style0 );
          window.dispatchEvent( new Event( 'resize' ) );
          land();
        }
      }

      // "Show all" and "Reset" fly from where the camera is: no jump to the zoom limit first
      {
        for ( const how of [ 'showAll', 'reset' ] ) {
          viewer.reset( 0 );
          viewer.select( 'tooth_44' );
          land();
          viewer.isolate( 'tooth_44' );
          land();
          const d = camDist();
          viewer[ how ]();
          const a = viewer.tween ? viewer.tween.a.radius : NaN;
          out.isolate[ how + 'Start' ] = { distance: + d.toFixed( 6 ), flightStart: + a.toFixed( 6 ) };
          check( how + ': the flight starts at the camera distance (no jump)', Math.abs( a - d ) <= 1e-6, JSON.stringify( out.isolate[ how + 'Start' ] ) );
          land();
        }
      }

      // a plain tap leaves the framing marker set; a drag clears it (real pointer events on the
      // canvas with OrbitControls on; pointer capture is stubbed for the synthetic pointer)
      {
        viewer.reset( 0 );
        viewer.select( 'tooth_44' );
        land();
        viewer.isolate( 'tooth_44' );
        land();
        const cv = viewer.canvas, r = cv.getBoundingClientRect();
        const ex = r.left + 40, ey = r.top + r.height - 40;
        const ev = ( type, x, y ) => new PointerEvent( type, { pointerId: 1, pointerType: 'mouse', isPrimary: true, clientX: x, clientY: y, button: 0, buttons: type === 'pointerup' ? 0 : 1, bubbles: true, cancelable: true, composed: true } );
        cv.setPointerCapture = cv.releasePointerCapture = () => {};
        try {
          const before = viewer.fitId;
          cv.dispatchEvent( ev( 'pointerdown', ex, ey ) );
          cv.dispatchEvent( ev( 'pointerup', ex, ey ) );
          const afterTap = viewer.fitId;
          out.isolate.tap = { before, afterTap, selected: viewer.selected };
          check( 'a plain tap keeps the framing marker', before === 'tooth_44' && afterTap === 'tooth_44' && viewer.selected === 'tooth_44', JSON.stringify( out.isolate.tap ) );
          cv.dispatchEvent( ev( 'pointerdown', ex, ey ) );
          for ( let k = 1; k <= 6; k ++ ) cv.dispatchEvent( ev( 'pointermove', ex + k * 20, ey - k * 6 ) );
          cv.dispatchEvent( ev( 'pointerup', ex + 120, ey - 36 ) );
          out.isolate.tap.afterDrag = viewer.fitId;
          check( 'a drag clears the framing marker', viewer.fitId === null && ! viewer.framed, JSON.stringify( out.isolate.tap ) );
        } finally { delete cv.setPointerCapture; delete cv.releasePointerCapture; }
        await untilRest( viewer ); // the glide after the drag
      }

      // a tap that moves a pixel or two is still a tap (the rule of wirePointer: at most 8 px
      // within 300 ms): the framing marker stays, and the next "Hide" frames the part left again;
      // a drag of 30 px clears the marker
      {
        viewer.reset( 0 );
        viewer.select( 'tooth_44' );
        land();
        viewer.isolate( 'tooth_44' );
        land();
        app.pickFromList( 'tooth_45' );
        land();
        const cv = viewer.canvas, r = cv.getBoundingClientRect();
        const ex = r.left + 40, ey = r.top + r.height - 40;
        const ev = ( type, x, y ) => new PointerEvent( type, { pointerId: 2, pointerType: 'mouse', isPrimary: true, clientX: x, clientY: y, button: 0, buttons: type === 'pointerup' ? 0 : 1, bubbles: true, cancelable: true, composed: true } );
        const gesture = ( pts ) => {
          cv.dispatchEvent( ev( 'pointerdown', pts[ 0 ][ 0 ], pts[ 0 ][ 1 ] ) );
          for ( const [ x, y ] of pts.slice( 1 ) ) cv.dispatchEvent( ev( 'pointermove', x, y ) );
          const [ x, y ] = pts[ pts.length - 1 ];
          cv.dispatchEvent( ev( 'pointerup', x, y ) );
        };
        cv.setPointerCapture = cv.releasePointerCapture = () => {};
        try {
          const before = viewer.framed, shown = viewer.shownCount();
          gesture( [ [ ex, ey ], [ ex + 1, ey ], [ ex + 2, ey ] ] );
          const afterTap = viewer.framed, selected = viewer.selected;
          $( 'btn-hide' ).click(); // hides tooth_45: tooth_44 is left
          land();
          const f = boxOf( viewer._partPoints( 'tooth_44' ) );
          const t2 = out.isolate.tap2px = { before, shown, afterTap, selected, afterHide: { ...f, framed: viewer.framed, alone: viewer._soloPart() } };
          check( 'a tap that moves 2 px keeps the framing marker', before && shown === 2 && afterTap && selected === 'tooth_45', JSON.stringify( t2 ) );
          check( 'after a 2 px tap, "Hide" frames the part left again', viewer._soloPart() === 'tooth_44' && viewer.framed && Math.abs( f.dx ) <= 2 && Math.abs( f.dy ) <= 2, JSON.stringify( t2 ) );
          gesture( [ [ ex, ey ], [ ex + 10, ey ], [ ex + 20, ey ], [ ex + 30, ey ] ] );
          t2.afterDrag30 = { framed: viewer.framed, fitId: viewer.fitId };
          check( 'a drag of 30 px clears the framing marker', ! viewer.framed && viewer.fitId === null, JSON.stringify( t2 ) );
          // a tap during a flight does not stop it: "Only this" on a tooth, a tap on empty space
          // 100 ms later (still, and moving 2 px): the flight ends where it ends without a tap,
          // still framed; a drag of 30 px during the flight takes the camera over at once
          const endOf = async ( during ) => {
            viewer.reset( 0 );
            viewer.select( 'tooth_44' );
            land();
            $( 'btn-isolate' ).click();
            const flying = !! viewer.tween;
            await wait( 100 );
            const still = !! viewer.tween;
            if ( during ) during();
            const after = !! viewer.tween;
            await flight();
            return { flying, still, after, pos: viewer.camera.position.clone(), framed: viewer.framed };
          };
          const plain = await endOf( null );
          const runs = {
            tap: await endOf( () => gesture( [ [ ex, ey ] ] ) ),
            tap2px: await endOf( () => gesture( [ [ ex, ey ], [ ex + 2, ey ] ] ) ),
            drag30: await endOf( () => gesture( [ [ ex, ey ], [ ex + 10, ey ], [ ex + 20, ey ], [ ex + 30, ey ] ] ) ),
          };
          const fl = out.isolate.tapInFlight = { plain: { flying: plain.flying, still: plain.still, framed: plain.framed } };
          for ( const [ k, v ] of Object.entries( runs ) ) fl[ k ] = { flyingWhenTouched: v.still, flightAfter: v.after, framed: v.framed, offMm: + ( v.pos.distanceTo( plain.pos ) * 1000 ).toFixed( 4 ) };
          check( 'a tap during a flight does not stop it (the flight ends where it would have ended)', plain.flying && plain.still && plain.framed
            && [ 'tap', 'tap2px' ].every( ( k ) => runs[ k ].still && runs[ k ].after && runs[ k ].framed && fl[ k ].offMm <= 0.001 ), JSON.stringify( fl ) );
          check( 'a drag of 30 px during a flight cancels it', runs.drag30.still && ! runs.drag30.after && ! runs.drag30.framed && fl.drag30.offMm > 0.1, JSON.stringify( fl ) );
        } finally { delete cv.setPointerCapture; delete cv.releasePointerCapture; }
        await untilRest( viewer ); // the glide after the drag
      }

      // A tap that wobbles 2 or 4 px ON a part, with a marker to put back (the whole skull turned
      // to a part picked from the list): the camera is put back and the pick that follows casts its
      // ray from that camera, so the part under the finger is selected, not a neighbour. Then a
      // tap on empty space while the model still glides after a drag, with no marker: the camera
      // is not thrown back to where the tap began, and the glide goes on.
      {
        const cv = viewer.canvas;
        const ev = ( type, x, y ) => new PointerEvent( type, { pointerId: 3, pointerType: 'mouse', isPrimary: true, clientX: x, clientY: y, button: 0, buttons: type === 'pointerup' ? 0 : 1, bubbles: true, cancelable: true, composed: true } );
        cv.setPointerCapture = cv.releasePointerCapture = () => {};
        try {
          // a spot on a front tooth (tooth_12, else a neighbour) where the tap's start, its end 4 px
          // further and 2 px around them hit the same part, from the view a pick of the frontal
          // bone gives (on a small upright picture a tooth is only a few pixels wide)
          const marked = () => { viewer.reset( 0 ); land(); app.pickFromList( 'frontal_bone' ); land(); land(); };
          marked();
          const r = cv.getBoundingClientRect();
          let spot = null, tooth = null;
          for ( const id of [ 'tooth_12', 'tooth_11', 'tooth_21', 'tooth_22' ] ) {
            const c = viewer.toClient( viewer.partCenter( id ) );
            let best = 0;
            for ( let dy = - 40; dy <= 40; dy += 2 ) {
              for ( let dx = - 40; dx <= 40; dx += 2 ) {
                const x = c.x + dx, y = c.y + dy;
                if ( x <= r.left || y <= r.top || x >= r.right - 8 || y >= r.bottom - 8 || viewer.pick( x, y ) !== id ) continue;
                const near = [ [ 2, 1 ], [ 4, 2 ], [ - 2, 0 ], [ 0, - 2 ], [ 0, 2 ], [ 6, 3 ], [ 2, - 1 ], [ 4, 4 ] ].filter( ( [ a, b ] ) => viewer.pick( x + a, y + b ) === id ).length;
                if ( near > best && near >= 6 && [ [ 2, 1 ], [ 4, 2 ] ].every( ( [ a, b ] ) => viewer.pick( x + a, y + b ) === id ) ) { best = near; spot = [ x, y ]; }
              }
            }
            if ( spot ) { tooth = id; break; }
          }
          const wob = {};
          for ( const m of [ 2, 4 ] ) {
            marked();
            const markBefore = viewer.focusId;
            if ( spot ) {
              const [ x, y ] = spot;
              cv.dispatchEvent( ev( 'pointerdown', x, y ) );
              for ( let k = 1; k <= m; k ++ ) cv.dispatchEvent( ev( 'pointermove', x + k, y + k / 2 ) );
              cv.dispatchEvent( ev( 'pointerup', x + m, y + m / 2 ) );
            }
            wob[ m ] = { markBefore, selected: viewer.selected };
          }
          out.isolate.wobbleOnPart = { tooth, spot: spot && spot.map( Math.round ), wob };
          check( 'a tap that wobbles 2 px or 4 px on a part selects that part (a front tooth, a marker set)', !! spot && [ 2, 4 ].every( ( m ) => wob[ m ].markBefore === 'frontal_bone' && wob[ m ].selected === tooth ), JSON.stringify( out.isolate.wobbleOnPart ) );
          await untilRest( viewer );

          // the glide: no marker (the home view), a quick drag to the right, then a 2 px tap on
          // empty space held for about 80 ms while the model glides
          viewer.reset( 0 );
          viewer.select( null );
          land();
          await untilRest( viewer );
          const ex = r.left + 40, ey = r.top + r.height - 40;
          const th = () => dirNow().theta;
          const diff = ( a, b ) => Math.atan2( Math.sin( a - b ), Math.cos( a - b ) );
          const t0 = th();
          cv.dispatchEvent( ev( 'pointerdown', ex, ey ) );
          for ( let k = 1; k <= 6; k ++ ) { cv.dispatchEvent( ev( 'pointermove', ex + k * 25, ey ) ); await nextFrame(); }
          cv.dispatchEvent( ev( 'pointerup', ex + 150, ey ) );
          await nextFrame();
          await nextFrame();
          const empty = viewer.pick( ex, ey ) === null && viewer.pick( ex + 2, ey ) === null;
          const tA = th();
          cv.dispatchEvent( ev( 'pointerdown', ex, ey ) );
          await wait( 80 );
          cv.dispatchEvent( ev( 'pointermove', ex + 1, ey ) );
          cv.dispatchEvent( ev( 'pointermove', ex + 2, ey ) );
          const tB = th(); // right before the tap ends
          cv.dispatchEvent( ev( 'pointerup', ex + 2, ey ) );
          const tC = th(); // right after
          for ( let k = 0; k < 3; k ++ ) await nextFrame();
          const tD = th();
          const dir = Math.sign( diff( tA, t0 ) );
          const g = out.isolate.glideTap = { empty, dir, glided: + diff( tA, t0 ).toFixed( 4 ), duringTap: + diff( tB, tA ).toFixed( 5 ), atTapEnd: + diff( tC, tB ).toFixed( 5 ), after: + diff( tD, tC ).toFixed( 5 ), selected: viewer.selected };
          check( 'a tap on a gliding model: no jump back, the glide goes on', empty && dir !== 0 && dir * g.duringTap > 0 && dir * g.atTapEnd >= - 1e-9 && dir * g.after > 1e-6 && viewer.selected === null, JSON.stringify( g ) );
          await untilRest( viewer );
        } finally { delete cv.setPointerCapture; delete cv.releasePointerCapture; }
        await settle( viewer );
      }

      // A tap picks what was under the pointer when it went DOWN, seen from the camera of that
      // moment, whatever is held: (a) no marker and (b) a marker set, a tap that wobbles 4 or 7 px
      // on a front tooth selects that tooth; (c) a tap on a model gliding after a drag selects what
      // was under the down point at the down, the camera does not jump back and the glide goes on
      // (frames driven by hand with fixed times, so the machine's speed does not count); (d) after
      // a tap with nothing held the camera's position, target and world matrix are those of just
      // before the tap's pick, and with a marker held those of the gesture's start. Each spot is
      // chosen where the lift point, and the camera the wobble left, would pick something else.
      {
        const cv = viewer.canvas, c = viewer.controls, cam = viewer.camera, r = cv.getBoundingClientRect();
        const ev = ( type, x, y ) => new PointerEvent( type, { pointerId: 6, pointerType: 'mouse', isPrimary: true, clientX: x, clientY: y, button: 0, buttons: type === 'pointerup' ? 0 : 1, bubbles: true, cancelable: true, composed: true } );
        const wobble = ( x, y, m ) => { for ( let k = 1; k <= m; k ++ ) cv.dispatchEvent( ev( 'pointermove', x + k, y + k / 2 ) ); };
        const snap = () => ( { pos: cam.position.clone(), quat: cam.quaternion.clone(), target: c.target.clone() } );
        // the world matrix that belongs to a camera state, and a pick from a camera state (put back after)
        const mwOf = ( s ) => new THREE.Matrix4().compose( s.pos, s.quat, cam.scale ).toArray();
        const near = ( a, b, tol ) => a.length === b.length && a.every( ( v, i ) => Math.abs( v - b[ i ] ) <= tol );
        const pickFrom = ( s, x, y ) => {
          const now = snap();
          cam.position.copy( s.pos ); cam.quaternion.copy( s.quat ); cam.updateMatrixWorld();
          const id = viewer.pick( x, y );
          cam.position.copy( now.pos ); cam.quaternion.copy( now.quat ); cam.updateMatrixWorld();
          return id;
        };
        const theta = ( s ) => viewer._toFrame( s.pos.clone().sub( s.target ) ).theta;
        const diff = ( a, b ) => Math.atan2( Math.sin( a - b ), Math.cos( a - b ) );
        const ex = r.left + 40, ey = r.top + r.height - 40;
        // the camera at the entry and at the return of the viewer's tap method (for d)
        const tapOwn = viewer.tap;
        let seen = null;
        viewer.tap = function ( x, y ) {
          const a = snap(), dIn = c._sphericalDelta.clone(), pIn = c._panOffset.clone();
          const id = tapOwn.call( this, x, y );
          seen = { a, dIn, pIn, b: snap(), mwOut: cam.matrixWorld.toArray(), dOut: c._sphericalDelta.clone(), pOut: c._panOffset.clone(), id };
          return id;
        };
        const meter = viewer.fpsMeter, testing = viewer.testing;
        viewer.testing = false; // wirePointer leaves taps alone while a test drives the page
        cv.setPointerCapture = cv.releasePointerCapture = () => {};
        let ts = 0;
        const unschedule = () => { cancelAnimationFrame( viewer._raf ); viewer._raf = 0; clearTimeout( viewer._rafGuard ); };
        const step = ( n ) => { for ( let i = 0; i < n; i ++ ) { unschedule(); ts += 16.7; viewer._frame( ts ); } unschedule(); };
        const home = async () => { viewer.select( null ); viewer.reset( 0 ); land(); await untilRest( viewer ); };
        const marked = async () => { await home(); app.pickFromList( 'frontal_bone' ); land(); land(); await untilRest( viewer ); };
        // the open part of the canvas: right of the drawer's tab while the drawer is open, above the
        // card while it is a sheet (upright)
        const freeLimits = () => {
          const tab = $( 'parts-tab' ).getBoundingClientRect(), cd = $( 'card' );
          return { left: $( 'parts-drawer' ).hidden ? r.left : Math.max( r.left, tab.right ), bottom: ! cd.hidden && ! matchMedia( app.WIDE ).matches ? Math.min( r.bottom, cd.getBoundingClientRect().top ) : r.bottom };
        };
        try {
          // (a) and (b)
          const landed = async ( prepare ) => {
            // where the camera stands when the pointer lifts after a wobble of m px (the turn does
            // not depend on where the pointer is)
            const lifted = {};
            for ( const m of [ 4, 7 ] ) {
              await prepare();
              cv.dispatchEvent( ev( 'pointerdown', ex, ey ) );
              wobble( ex, ey, m );
              lifted[ m ] = snap();
              cv.dispatchEvent( ev( 'pointerup', ex + m, ey + m / 2 ) );
            }
            await prepare();
            // the spot lies on the open model, not under the drawer and its tab or the sheet
            const lim = freeLimits();
            let spot = null, tooth = null, apart = - 1;
            for ( const id of [ 'tooth_11', 'tooth_21', 'tooth_12', 'tooth_22', 'tooth_13', 'tooth_23', 'tooth_41', 'tooth_31', 'tooth_42', 'tooth_32' ] ) {
              const p = viewer.toClient( viewer.partCenter( id ) );
              for ( let dy = - 30; dy <= 30; dy += 2 ) {
                for ( let dx = - 30; dx <= 30; dx += 2 ) {
                  const x = p.x + dx, y = p.y + dy;
                  if ( x <= lim.left + 2 || y <= r.top + 2 || x >= r.right - 10 || y >= lim.bottom - 10 || viewer.pick( x, y ) !== id ) continue;
                  let s = 0;
                  for ( const m of [ 4, 7 ] ) {
                    if ( viewer.pick( x + m, y + m / 2 ) !== id ) s ++;
                    if ( pickFrom( lifted[ m ], x, y ) !== id ) s ++;
                    if ( pickFrom( lifted[ m ], x + m, y + m / 2 ) !== id ) s ++;
                  }
                  if ( s > apart ) { apart = s; spot = [ x, y ]; tooth = id; }
                }
              }
              if ( apart === 6 ) break;
            }
            const wob = {};
            for ( const m of [ 4, 7 ] ) {
              await prepare();
              const w = wob[ m ] = { focusId: viewer.focusId, framed: viewer.framed, tween: !! viewer.tween, want: spot && viewer.pick( spot[ 0 ], spot[ 1 ] ) };
              if ( spot ) {
                const [ x, y ] = spot;
                cv.dispatchEvent( ev( 'pointerdown', x, y ) );
                wobble( x, y, m );
                cv.dispatchEvent( ev( 'pointerup', x + m, y + m / 2 ) );
              }
              w.selected = viewer.selected;
            }
            return { tooth, spot: spot && spot.map( ( v ) => + v.toFixed( 1 ) ), apart, wob };
          };
          const la = out.isolate.tapLanded = await landed( home );
          check( 'a tap with no marker that wobbles 4 or 7 px on a front tooth selects that tooth', !! la.spot && [ 4, 7 ].every( ( m ) => la.wob[ m ].focusId === null && ! la.wob[ m ].framed && ! la.wob[ m ].tween && la.wob[ m ].want === la.tooth && la.wob[ m ].selected === la.tooth ), JSON.stringify( la ) );
          const lb = out.isolate.tapLandedMarked = await landed( marked );
          check( 'a tap with a marker set that wobbles 4 or 7 px on a front tooth selects that tooth', !! lb.spot && [ 4, 7 ].every( ( m ) => lb.wob[ m ].focusId === 'frontal_bone' && ! lb.wob[ m ].tween && lb.wob[ m ].want === lb.tooth && lb.wob[ m ].selected === lb.tooth ), JSON.stringify( lb ) );
          // the same with the parts drawer open (wide: the model sits right of it), and with the
          // parts spread apart around a selected mandible (picks hit the parts where they are)
          const drawerHome = async () => { await home(); app.setDrawerOpen( true ); land(); await untilRest( viewer ); };
          const lc = out.isolate.tapLandedDrawer = await landed( drawerHome );
          app.setDrawerOpen( false );
          check( 'a tap with no marker that wobbles 4 or 7 px on a front tooth selects that tooth (the parts drawer open)', !! lc.spot && [ 4, 7 ].every( ( m ) => lc.wob[ m ].focusId === null && ! lc.wob[ m ].framed && ! lc.wob[ m ].tween && lc.wob[ m ].want === lc.tooth && lc.wob[ m ].selected === lc.tooth ), JSON.stringify( lc ) );
          const spreadHome = async () => { await home(); viewer.select( 'mandible' ); viewer.setApart( true, 0 ); land(); await untilRest( viewer ); };
          const ld = out.isolate.tapLandedApart = await landed( spreadHome );
          ld.apartOn = viewer.apart.on;
          viewer.setApart( false, 0 );
          check( 'a tap with no marker that wobbles 4 or 7 px on a front tooth selects that tooth (the parts spread apart)', ld.apartOn && !! ld.spot && [ 4, 7 ].every( ( m ) => ld.wob[ m ].focusId === null && ! ld.wob[ m ].framed && ! ld.wob[ m ].tween && ld.wob[ m ].want === ld.tooth && ld.wob[ m ].selected === ld.tooth ), JSON.stringify( ld ) );
          // upright, a part selected and its sheet at each of its three heights (the model framed
          // above it; a long body made up for the test gives the sheet its tall height)
          if ( ! matchMedia( app.WIDE ).matches ) {
            const sheetRes = out.isolate.tapLandedSheet = {};
            const filler = document.createElement( 'div' );
            filler.style.height = '900px';
            for ( const hgt of [ 'peek', 'half', 'tall' ] ) {
              let reached = false;
              const sheetHome = async () => {
                await home();
                viewer.select( 'mandible' );
                land();
                if ( hgt === 'tall' && ! filler.isConnected ) { $( 'card-body' ).append( filler ); window.dispatchEvent( new Event( 'resize' ) ); land(); }
                for ( let k = 0; k < 4 && app.sheet.height !== hgt; k ++ ) { $( 'sheet-handle' ).click(); land(); }
                reached = app.sheet.height === hgt;
                viewer.reset( 0 );
                land();
                await untilRest( viewer );
              };
              await sheetHome();
              if ( ! reached ) { sheetRes[ hgt ] = 'no such height'; continue; }
              const ls = sheetRes[ hgt ] = await landed( sheetHome );
              ls.reached = reached;
            }
            filler.remove();
            window.dispatchEvent( new Event( 'resize' ) );
            land();
            const done = Object.values( sheetRes ).filter( ( v ) => typeof v === 'object' );
            check( 'a tap with no marker that wobbles 4 or 7 px on a front tooth selects that tooth (upright, the sheet at peek, half and tall)', done.length === 3 && done.every( ( ls ) => ls.reached && !! ls.spot && [ 4, 7 ].every( ( m ) => ls.wob[ m ].focusId === null && ! ls.wob[ m ].framed && ! ls.wob[ m ].tween && ls.wob[ m ].want === ls.tooth && ls.wob[ m ].selected === ls.tooth ) ), JSON.stringify( sheetRes ) );
          }
          await home();

          // (c) and (d) with nothing held: a quick drag to the right, two frames of glide, the
          // pointer down at ( x, y ), two frames, a 4 px wobble, the pointer up, three frames
          viewer.fpsMeter = new FpsMeter( () => {} );
          const glideTap = ( x, y ) => {
            ts = Math.max( viewer._frameAt || 0, performance.now() ) + 1000;
            c.dampingFactor = 0.14;
            cv.dispatchEvent( ev( 'pointerdown', ex, ey ) );
            for ( let k = 1; k <= 6; k ++ ) cv.dispatchEvent( ev( 'pointermove', ex + k * 25, ey ) );
            cv.dispatchEvent( ev( 'pointerup', ex + 150, ey ) );
            step( 2 );
            const g = { down: snap(), want: viewer.pick( x, y ) };
            seen = null;
            cv.dispatchEvent( ev( 'pointerdown', x, y ) );
            step( 2 );
            wobble( x, y, 4 );
            g.lift = snap();
            cv.dispatchEvent( ev( 'pointerup', x + 4, y + 2 ) );
            unschedule();
            g.after = snap();
            g.seen = seen;
            step( 3 );
            g.later = snap();
            return g;
          };
          // a spot on a part that the glide and the wobble move away from it (a run on empty space first)
          await home();
          const dry = glideTap( ex, ey );
          viewer.requestRender();
          await home();
          let spot = null, apart = - 1;
          for ( let y = r.top + 20; y < r.bottom - 20 && apart < 2; y += 10 ) {
            for ( let x = r.left + 20; x < r.right - 20 && apart < 2; x += 10 ) {
              const id = pickFrom( dry.down, x, y );
              if ( ! id ) continue;
              // (the wobble's own 4 px are judged on the teeth above; well inside the part, because the second run's
              // camera is not quite the first one's)
              const s = ( pickFrom( dry.lift, x, y ) !== id ) + ( pickFrom( dry.lift, x + 4, y + 2 ) !== id );
              const steady = s > apart && [ [ - 8, 0 ], [ 8, 0 ], [ 0, - 8 ], [ 0, 8 ] ].every( ( [ dx, dy ] ) => pickFrom( dry.down, x + dx, y + dy ) === id );
              if ( steady ) { apart = s; spot = [ x, y ]; }
            }
          }
          const g = spot ? glideTap( spot[ 0 ], spot[ 1 ] ) : null;
          const sel = viewer.selected;
          viewer.requestRender();
          if ( g ) {
            const dir = Math.sign( diff( theta( g.lift ), theta( g.down ) ) );
            const s = g.seen;
            const gc = out.isolate.tapGliding = { spot, apart, want: g.want, selected: sel, dir, sameStart: g.down.pos.equals( dry.down.pos ),
              glidedDuringTap: + diff( theta( g.lift ), theta( g.down ) ).toFixed( 5 ), atTapEnd: g.after.pos.distanceTo( g.lift.pos ), after: + diff( theta( g.later ), theta( g.after ) ).toFixed( 5 ) };
            check( 'a tap on a gliding model selects what was under the pointer when it went down; no jump back, the glide goes on', !! g.want && sel === g.want && dir !== 0
              && g.after.pos.equals( g.lift.pos ) && g.after.target.equals( g.lift.target ) && dir * gc.after > 1e-6, JSON.stringify( gc ) );
            const gd = out.isolate.tapNothingHeld = { seen: !! s, id: s && s.id, pos: s && s.b.pos.equals( s.a.pos ), target: s && s.b.target.equals( s.a.target ),
              matrix: s && near( s.mwOut, mwOf( s.a ), 1e-12 ), glide: s && [ 'radius', 'phi', 'theta' ].every( ( k ) => s.dOut[ k ] === s.dIn[ k ] ) && s.pOut.equals( s.pIn ), glideLeft: s && + s.dOut.theta.toFixed( 5 ) };
            check( 'after a tap with nothing held the camera, its target and its world matrix are those of just before the tap, the glide untouched', gd.seen && gd.pos && gd.target && gd.matrix && gd.glide && gd.glideLeft !== 0, JSON.stringify( gd ) );
          } else check( 'a tap on a gliding model selects what was under the pointer when it went down; no jump back, the glide goes on', false, 'no spot' );
          viewer.fpsMeter = meter;
          await untilRest( viewer );

          // (d) with a marker held: a 4 px tap on empty space after a pick from the list
          await marked();
          const e2 = [ [ ex, ey ], [ r.left + 40, r.top + 40 ], [ r.right - 40, r.bottom - 40 ], [ r.right - 40, r.top + 40 ] ].find( ( [ x, y ] ) => viewer.pick( x, y ) === null && viewer.pick( x + 4, y + 2 ) === null );
          const start = snap(), mark = viewer.focusId;
          seen = null;
          let lift = null;
          if ( e2 ) {
            cv.dispatchEvent( ev( 'pointerdown', e2[ 0 ], e2[ 1 ] ) );
            wobble( e2[ 0 ], e2[ 1 ], 4 );
            lift = snap();
            cv.dispatchEvent( ev( 'pointerup', e2[ 0 ] + 4, e2[ 1 ] + 2 ) );
          }
          const s = seen;
          const dm = out.isolate.tapMarkerHeld = { e2, mark, moved: lift && lift.pos.distanceTo( start.pos ), seen: !! s, pos: s && s.b.pos.equals( start.pos ), target: s && s.b.target.equals( start.target ),
            matrix: s && near( s.mwOut, mwOf( start ), 1e-9 ), markAfter: viewer.focusId, glideLeft: + c._sphericalDelta.theta.toFixed( 6 ) };
          check( 'after a tap with a marker held the camera, its target and its world matrix are those of the gesture\'s start', !! e2 && mark === 'frontal_bone' && dm.moved > 0
            && dm.seen && dm.pos && dm.target && dm.matrix && dm.markAfter === 'frontal_bone' && dm.glideLeft === 0, JSON.stringify( dm ) );
          await untilRest( viewer );
        } finally {
          delete viewer.tap;
          viewer.fpsMeter = meter;
          viewer.testing = testing;
          delete cv.setPointerCapture; delete cv.releasePointerCapture;
        }
        await settle( viewer );
      }

      // A change of what is shown measures the free area again (updateInsets, which reads the app's
      // box) from the 'visibility' handler only when the line under the card's buttons changes its
      // form (the hint, the count): a pick from the list while parts are kept does not (a forced
      // layout in the middle of the click); the first "Only this" and "Show all" do, once.
      {
        const appEl = $( 'app' ), box = appEl.getBoundingClientRect;
        let all = 0, inVis = 0, during = false;
        appEl.getBoundingClientRect = function () { all ++; if ( during ) inVis ++; return box.call( this ); };
        const emit = viewer.emit;
        viewer.emit = function ( name, data ) {
          const was = during;
          if ( name === 'visibility' ) during = true;
          try { return emit.call( this, name, data ); } finally { during = was; }
        };
        try {
          viewer.reset( 0 );
          viewer.select( 'tooth_44' );
          land();
          const count = ( f ) => { all = 0; inVis = 0; f(); const n = { all, visibility: inVis }; land(); return n; };
          const res = out.isolate.insetsOnVisibility = {};
          res.isolate = count( () => $( 'btn-isolate' ).click() );
          // (the parts list is the drawer's tree: real taps on its rows)
          app.setDrawerOpen( true );
          land();
          const row = ( id ) => document.querySelector( `#parts-tree .tr-part[data-id="${ id }"] .part-name` );
          res.listPick = count( () => row( 'tooth_45' ).click() );
          res.listPick2 = count( () => row( 'tooth_46' ).click() );
          res.shown = viewer.shownCount();
          res.selected = viewer.selected;
          app.setDrawerOpen( false );
          land();
          res.showAll = count( () => $( 'btn-showall' ).click() );
          check( 'a pick from the parts tree while parts are kept does not measure the free area from the visibility handler', res.shown === 3 && res.selected === 'tooth_46' && res.listPick.visibility === 0 && res.listPick2.visibility === 0, JSON.stringify( res ) );
          check( 'the first "Only this" and "Show all" measure the free area once from the visibility handler', res.isolate.visibility === 1 && res.showAll.visibility === 1, JSON.stringify( res ) );
        } finally { delete appEl.getBoundingClientRect; delete viewer.emit; if ( ! $( 'parts-drawer' ).hidden ) app.setDrawerOpen( false ); }
        await settle( viewer );
      }

      // a part shown alone is drawn plain: its normal tones, normal outline, no see-through overlay
      {
        const was = app.state.look;
        viewer.reset( 0 );
        viewer.view( 'front', 0 );
        viewer.select( 'frontal_bone' );
        land();
        const p = viewer.parts.get( 'frontal_bone' ), q = viewer.parts.get( 'parietal_bone_r' );
        const hex = ( c ) => c.getHexString();
        // (2026-12-07.11) selected: own tones, own thin outline, plus the blue outline (selLine) and the x-ray
        const own = ( x ) => hex( ( app.state.look === 'coded' ? x.coded : x.natural ).base );
        const blue = () => ( { line: viewer.selLine.visible, rim: viewer.selRim.visible, glow: viewer.selGlow.some( ( m ) => m.visible ), xray: viewer.xray.visible } );
        const selWidth = viewer.highlight.width;
        const normalWidth = q.hullMat.uniforms.uWidth.value;
        {
          const f = out.isolate.selectedLook = { base: hex( p.mat.uniforms.uBase.value ), want: own( p ), width: p.hullMat.uniforms.uWidth.value, normalWidth, ...blue() };
          check( 'selected (all parts shown): its own tones and outline, plus the blue outline and x-ray', f.base === f.want && f.width === normalWidth && ( viewer.fallback || ( f.line && f.rim && f.glow && f.xray ) ), JSON.stringify( f ) );
        }
        $( 'btn-isolate' ).click();
        await flight();
        // (its outline follows the Outlines switch, off with outline=0 in the address; the fallback
        // look draws no outlines and no overlay at all)
        for ( const look of [ 'natural', 'coded' ] ) {
          app.setLook( look );
          const src = look === 'coded' ? p.coded : p.natural;
          const u = p.mat.uniforms, h = p.hullMat.uniforms;
          const f = out.isolate[ 'plain_' + look ] = { base: hex( u.uBase.value ), want: hex( src.base ), fx: u.uFx.value, hull: hex( h.uColor.value ), hullWant: hex( src.outline ),
            width: h.uWidth.value, normalWidth, ...blue(), stencil: p.mat.stencilRef, hullShown: p.hullMesh.visible };
          check( 'plain (' + look + '): the part alone has its own tones and outline, no blue outline, no overlay', f.base === f.want && f.fx === 1 && f.hull === f.hullWant
            && f.width === normalWidth && ! f.line && ! f.rim && ! f.glow && ! f.xray && f.stencil === 0 && ( f.hullShown || viewer.fallback || ! app.state.outlines ), JSON.stringify( f ) );
        }
        app.setLook( 'natural' );
        app.setOutlines( false );
        check( 'plain: with Outlines off the part has no outline', ! p.hullMesh.visible );
        app.setOutlines( true );
        {
          await settle( viewer );
          const bb = manifest.parts.find( ( d ) => d.id === 'frontal_bone' ).bbox;
          const s = viewer.toClient( new THREE.Vector3().fromArray( bb.min ).add( new THREE.Vector3().fromArray( bb.max ) ).multiplyScalar( 0.5 ) );
          const px = await readPixel( viewer, s.x, s.y );
          out.isolate.plainPixel = px;
          check( 'plain: the part is not drawn blue', px[ 3 ] > 200 && px[ 0 ] > px[ 2 ], JSON.stringify( px ) );
        }
        // stress copies (developer option) on: the part is no longer the only one drawn, so it is
        // the selection again (blue outline, x-ray); copies off: plain again at once
        {
          viewer.setStress( 2, false );
          const on = { base: hex( p.mat.uniforms.uBase.value ), width: p.hullMat.uniforms.uWidth.value, ...blue() };
          viewer.setStress( 1, false );
          const off = { base: hex( p.mat.uniforms.uBase.value ), width: p.hullMat.uniforms.uWidth.value, ...blue() };
          const f = out.isolate.plainStress = { on, off, natural: hex( p.natural.base ), selWidth };
          check( 'plain follows the stress copies (on: selected look; off: plain)', on.base === f.natural && on.width === normalWidth && ( viewer.fallback || ( on.line && on.xray ) )
            && off.base === f.natural && off.width === normalWidth && ! off.line && ! off.xray, JSON.stringify( f ) );
        }
        // a second part back: the blue outline comes back; the other part keeps its own colours
        viewer.setHidden( manifest.parts.map( ( d ) => d.id ).filter( ( k ) => k !== 'frontal_bone' && k !== 'parietal_bone_r' ) );
        const f = out.isolate.plainEnds = { base: hex( p.mat.uniforms.uBase.value ), want: own( p ), ...blue(), otherBase: hex( q.mat.uniforms.uBase.value ), otherWant: own( q ), otherFx: q.mat.uniforms.uFx.value };
        check( 'plain ends when a second part is shown (blue outline back; the other in its own colours)', f.base === f.want && ( viewer.fallback || ( f.line && f.xray ) ) && f.otherBase === f.otherWant && f.otherFx === 1, JSON.stringify( f ) );
        if ( was !== 'natural' ) app.setLook( was );
      }

      // keeping several parts: "Only this" on a tooth, two more teeth from the list (real rows)
      {
        const { t, fill } = await import( './i18n.js' );
        // (adapted from the old list: the tree's rows; the count on the tab reads 51 or 3/51)
        const row = ( id ) => document.querySelector( `#parts-tree .tr-part[data-id="${ id }"] .part-name` );
        const hint = $( 'keep-hint' ), count = $( 'parts-count' );
        const total = manifest.parts.length;
        viewer.reset( 0 );
        viewer.select( null );
        land();
        viewer.select( 'tooth_11' );
        land();
        check( 'keep hint (all shown)', ! hint.hidden && hint.textContent === fill( t( 'keep_hint' ), { isolate: t( 'isolate' ), parts: t( 'parts' ) } ) && count.textContent === String( total ), asc( hint.textContent ) + ' ' + count.textContent );
        $( 'btn-isolate' ).click();
        await flight();
        check( 'keeping after "Only this"', viewer.keeping === true );
        if ( $( 'parts-drawer' ).hidden ) $( 'parts-tab' ).click();
        row( 'tooth_12' ).click();
        await flight();
        row( 'tooth_21' ).click();
        await flight();
        const kept = [ 'tooth_11', 'tooth_12', 'tooth_21' ];
        const sel = viewer.parts.get( 'tooth_21' );
        const shownIds = [ ...viewer.parts.keys() ].filter( ( k ) => viewer.parts.get( k ).mesh.visible );
        const f3 = boxOf( viewer._shownPoints() );
        const world = new THREE.Box3();
        for ( const k of kept ) { const g = viewer.parts.get( k ).mesh.geometry; if ( ! g.boundingBox ) g.computeBoundingBox(); world.union( g.boundingBox ); }
        const k3 = out.isolate.keep3 = { shown: shownIds, selected: viewer.selected, framed: f3, fitId: viewer.fitId, pivotInside: world.containsPoint( viewer.controls.target ),
          selBase: sel.mat.uniforms.uBase.value.getHexString(), otherFx: kept.slice( 0, 2 ).map( ( k ) => viewer.parts.get( k ).mat.uniforms.uFx.value ), count: count.textContent, hint: asc( hint.textContent ),
          ownTones: kept.every( ( k ) => { const x = viewer.parts.get( k ); return x.mat.uniforms.uBase.value.equals( ( app.state.look === 'coded' ? x.coded : x.natural ).base ); } ),
          blue: { line: viewer.selLine.visible, xray: viewer.xray.visible, on: viewer.selLine.geometry === sel.mesh.geometry },
          minDistance: + viewer.controls.minDistance.toFixed( 4 ) };
        check( 'keep: three teeth shown, the last picked selected', shownIds.length === 3 && kept.every( ( k ) => shownIds.includes( k ) ) && viewer.selected === 'tooth_21', JSON.stringify( k3 ) );
        check( 'keep: all three in their own colours, the selected one with the blue outline', k3.ownTones && sel.mat.uniforms.uFx.value === 1 && k3.otherFx.every( ( x ) => x === 1 )
          && ( viewer.fallback || ( k3.blue.line && k3.blue.xray && k3.blue.on ) ), JSON.stringify( k3 ) );
        check( 'keep: the three framed together (centred within 2 px, filling 0.76 to 0.84)', framedWell( f3 ) && viewer.framed, JSON.stringify( k3 ) );
        check( 'keep: the camera turns inside their common box', k3.pivotInside, JSON.stringify( k3 ) );
        check( 'keep: zoom limit from the kept parts', viewer.controls.minDistance < 0.12 && viewer.controls.minDistance <= Math.min( 0.12, viewer._shownRadius() + 0.02 ) + 1e-9 && viewer.controls.minDistance >= 0.012 - 1e-9, JSON.stringify( k3 ) );
        check( 'keep: parts count (3/' + total + ')', count.textContent === '3/' + total, count.textContent );
        check( 'keep: hint line counts', hint.textContent === fill( t( 'keep_count' ), { n: 3, total, parts: t( 'parts' ) } ), asc( hint.textContent ) );
        // a view button while keeping frames the kept parts from that side
        document.querySelector( '#views button[data-view="left"]' ).click();
        await flight();
        {
          const fv = boxOf( viewer._shownPoints() ), d = dirNow();
          out.isolate.keepView = { ...fv, theta: + d.theta.toFixed( 3 ) };
          check( 'keep: a view button frames the kept parts', framedWell( fv ) && angle( d.theta, Math.PI / 2 ) < 0.02 && viewer.framed, JSON.stringify( out.isolate.keepView ) );
        }
        // "Hide" on the selected: two left, framed again
        $( 'btn-hide' ).click();
        await flight();
        {
          const f2 = boxOf( viewer._shownPoints() );
          out.isolate.keep2 = { ...f2, shown: viewer.shownCount(), selected: viewer.selected, hint: asc( hint.textContent ) };
          check( 'keep: Hide leaves two, framed again', viewer.shownCount() === 2 && framedWell( f2 ) && viewer.keeping, JSON.stringify( out.isolate.keep2 ) );
        }
        viewer.select( 'tooth_12' );
        check( 'keep: Hide enabled with two shown', ! $( 'btn-hide' ).disabled );
        $( 'btn-hide' ).click();
        await flight();
        viewer.select( 'tooth_11' );
        check( 'keep: Hide disabled when the selected part is the only one shown', $( 'btn-hide' ).disabled && viewer.shownCount() === 1 );
        // "Show all": keeping ends, the whole skull framed, the hint line back to how to keep parts
        $( 'btn-showall' ).click();
        await flight();
        {
          const b = outlineBox( viewer ), ins = viewer.insets, W = viewer.width, H = viewer.height;
          const fa = out.isolate.keepEnd = { keeping: viewer.keeping, box: [ b.x0, b.y0, b.x1, b.y1 ].map( Math.round ), free: [ ins.left, ins.top, W - ins.right, H - ins.bottom ].map( Math.round ), count: count.textContent, hideDisabled: $( 'btn-hide' ).disabled };
          check( 'keep: Show all ends keeping and frames the whole skull', ! viewer.keeping && allShown() && b.x0 >= ins.left - 1 && b.y0 >= ins.top - 1 && b.x1 <= W - ins.right + 1 && b.y1 <= H - ins.bottom + 1
            && count.textContent === String( total ) && ! fa.hideDisabled, JSON.stringify( fa ) );
          check( 'keep: hint line back after Show all', hint.textContent === fill( t( 'keep_hint' ), { isolate: t( 'isolate' ), parts: t( 'parts' ) } ), asc( hint.textContent ) );
        }
        if ( ! $( 'parts-drawer' ).hidden ) $( 'parts-tab' ).click();
      }

      // more of S1 to S3, one short case each (each line says what it guards)
      {
        const card = $( 'card' ), cv = viewer.canvas;
        const theta = () => dirNow().theta;
        const keep3 = () => { viewer.reset( 0 ); viewer.select( 'tooth_11' ); land(); $( 'btn-isolate' ).click(); land(); app.pickFromList( 'tooth_12' ); land(); app.pickFromList( 'tooth_21' ); land(); };
        const alone = ( id ) => { viewer.reset( 0 ); viewer.select( id ); land(); $( 'btn-isolate' ).click(); land(); };
        const r = {};
        // Escape clears the selection and closes the card
        viewer.select( 'tooth_11' );
        window.dispatchEvent( new KeyboardEvent( 'keydown', { key: 'Escape', bubbles: true } ) );
        check( 'Escape clears the selection and closes the card', viewer.selected === null && card.hidden, String( viewer.selected ) );
        // several parts kept and framed: no single part is "the framed one"
        keep3();
        r.fitId = { framed: viewer.framed, fitId: viewer.fitId, keeping: viewer.keeping };
        check( 'keep: with several framed, fitId is null', viewer.framed && viewer.keeping && viewer.fitId === null, JSON.stringify( r.fitId ) );
        // "Only this" again while several are kept: the selected part alone
        $( 'btn-isolate' ).click();
        land();
        check( '"Only this" while keeping three: the selected part alone', viewer._soloPart() === 'tooth_21' && viewer.shownCount() === 1, String( viewer.shownCount() ) );
        // every part back (setHidden of none): keeping ends
        keep3();
        viewer.setHidden( [] );
        check( 'keep: every part back ends keeping', ! viewer.keeping && ! viewer.framed, JSON.stringify( { keeping: viewer.keeping, framed: viewer.framed } ) );
        // "Show all" from kept parts seen from the left: the whole skull from the same side
        keep3();
        document.querySelector( '#views button[data-view="left"]' ).click();
        land();
        const th0 = theta();
        viewer.select( null );
        $( 'btn-showall' ).click();
        land();
        r.showAllSide = { before: + th0.toFixed( 3 ), after: + theta().toFixed( 3 ) };
        check( 'keep: Show all comes back from the same side', angle( theta(), th0 ) <= 0.02 && Math.abs( th0 - Math.PI / 2 ) < 0.02, JSON.stringify( r.showAllSide ) );
        // "Reset" ends keeping and the framing marker by itself (even in a state where no part is
        // hidden: here keeping is set by hand, as nothing else could leave it so)
        viewer.select( null );
        land();
        viewer.keeping = true;
        viewer.reset( 0 );
        land();
        check( 'Reset ends keeping and the framing marker', ! viewer.keeping && ! viewer.framed, JSON.stringify( { keeping: viewer.keeping, framed: viewer.framed } ) );
        // the hint line opens the parts drawer at the selected part (every part shown; the tree
        // scrolled to its top first)
        viewer.select( 'tooth_37' );
        land();
        if ( ! $( 'parts-drawer' ).hidden ) app.setDrawerOpen( false );
        $( 'parts-tree' ).scrollTop = 0;
        $( 'keep-hint' ).click();
        await nextFrame();
        {
          const lr = $( 'parts-tree' ).getBoundingClientRect(), rr = document.querySelector( '#parts-tree .tr-part[data-id="tooth_37"]' )?.getBoundingClientRect();
          r.hint = { open: ! $( 'parts-drawer' ).hidden, list: [ lr.top, lr.bottom ].map( Math.round ), row: rr && [ rr.top, rr.bottom ].map( Math.round ) };
          check( 'the hint line opens the parts drawer with the selected row in view', r.hint.open && !! rr && rr.height > 0 && rr.top >= lr.top - 1 && rr.bottom <= lr.bottom + 1, JSON.stringify( r.hint ) );
        }
        // the drawer already open and its tree scrolled away from the selected row: the hint line
        // still brings the row into view
        if ( $( 'parts-drawer' ).hidden ) app.setDrawerOpen( true );
        await nextFrame();
        $( 'parts-tree' ).scrollTop = 0;
        await nextFrame();
        {
          const inView = () => {
            const lr = $( 'parts-tree' ).getBoundingClientRect(), rr = document.querySelector( '#parts-tree .tr-part[data-id="tooth_37"]' )?.getBoundingClientRect();
            return !! rr && rr.height > 0 && rr.top >= lr.top - 1 && rr.bottom <= lr.bottom + 1;
          };
          const before = inView();
          $( 'keep-hint' ).click();
          await nextFrame();
          r.hintOpen = { before, after: inView(), open: ! $( 'parts-drawer' ).hidden };
          check( 'the hint line with the drawer already open scrolls the tree to the selected row', ! r.hintOpen.before && r.hintOpen.after && r.hintOpen.open, JSON.stringify( r.hintOpen ) );
        }
        if ( ! $( 'parts-drawer' ).hidden ) app.setDrawerOpen( false );
        // on a touch screen the hint line is a full-size target and always underlined
        if ( matchMedia( '(hover: none)' ).matches ) {
          const h = $( 'keep-hint' ), cs = getComputedStyle( h );
          r.hintTouch = { height: Math.round( h.getBoundingClientRect().height ), deco: cs.textDecorationLine };
          check( 'touch: the hint line is at least 44 px tall and underlined', r.hintTouch.height >= 44 && /underline/.test( r.hintTouch.deco ), JSON.stringify( r.hintTouch ) );
        }
        // the keyboard nudge (arrow keys on the model) takes the camera: the marker goes
        alone( 'tooth_44' );
        $( 'view' ).dispatchEvent( new KeyboardEvent( 'keydown', { key: 'ArrowLeft', bubbles: true } ) );
        land();
        check( 'the keyboard nudge clears the framing marker', ! viewer.framed && viewer.focusId === null, JSON.stringify( { framed: viewer.framed, focusId: viewer.focusId } ) );
        // with a framing marker, a tap that moves 2 px leaves the camera where it was
        alone( 'tooth_44' );
        {
          const b = cv.getBoundingClientRect(), ex = b.left + 40, ey = b.top + b.height - 40;
          const ev = ( type, x, y ) => new PointerEvent( type, { pointerId: 4, pointerType: 'mouse', isPrimary: true, clientX: x, clientY: y, button: 0, buttons: type === 'pointerup' ? 0 : 1, bubbles: true, cancelable: true, composed: true } );
          cv.setPointerCapture = cv.releasePointerCapture = () => {};
          try {
            const p0 = viewer.camera.position.clone(), t0 = viewer.controls.target.clone();
            cv.dispatchEvent( ev( 'pointerdown', ex, ey ) );
            cv.dispatchEvent( ev( 'pointermove', ex + 1, ey ) );
            cv.dispatchEvent( ev( 'pointermove', ex + 2, ey ) );
            cv.dispatchEvent( ev( 'pointerup', ex + 2, ey ) );
            r.tapCam = { movedMm: + ( viewer.camera.position.distanceTo( p0 ) * 1000 ).toFixed( 5 ), targetMm: + ( viewer.controls.target.distanceTo( t0 ) * 1000 ).toFixed( 5 ), framed: viewer.framed };
            check( 'with a framing marker, a 2 px tap leaves the camera where it was', r.tapCam.movedMm === 0 && r.tapCam.targetMm === 0 && viewer.framed, JSON.stringify( r.tapCam ) );
          } finally { delete cv.setPointerCapture; delete cv.releasePointerCapture; }
        }
        await untilRest( viewer );
        // a part alone stays plain after a theme switch and after another level is shown
        {
          const plainNow = ( id ) => {
            const p = viewer.parts.get( id ), src = app.state.look === 'coded' ? p.coded : p.natural;
            const q = [ ...viewer.parts.values() ].find( ( x ) => x !== p );
            return { base: p.mat.uniforms.uBase.value.getHexString(), want: src.base.getHexString(), hull: p.hullMat.uniforms.uColor.value.getHexString(), hullWant: src.outline.getHexString(),
              width: p.hullMat.uniforms.uWidth.value, normalWidth: q.hullMat.uniforms.uWidth.value, xray: viewer.xray.visible };
          };
          const isPlain = ( f ) => f.base === f.want && f.hull === f.hullWant && f.width === f.normalWidth && ! f.xray;
          alone( 'frontal_bone' );
          // (the theme switch is the Background row of the Display menu)
          const th0 = app.state.theme;
          document.querySelector( `#theme-seg button:not([data-theme="${ th0 }"])` ).click();
          r.plainTheme = { theme: app.state.theme, ...plainNow( 'frontal_bone' ) };
          document.querySelector( `#theme-seg button[data-theme="${ th0 }"]` ).click();
          check( 'plain after a theme switch', r.plainTheme.theme !== th0 && app.state.theme === th0 && isPlain( r.plainTheme ), JSON.stringify( r.plainTheme ) );
          const lv0 = viewer.level, other = [ 'low', 'medium', 'full' ].find( ( l ) => l !== lv0 && viewer.loaded( l ) );
          if ( other ) {
            viewer.show( other );
            r.plainLevel = { level: viewer.level, ...plainNow( 'frontal_bone' ) };
            viewer.show( lv0 );
            check( 'plain after another level is shown', r.plainLevel.level === other && isPlain( r.plainLevel ), JSON.stringify( r.plainLevel ) );
          }
        }
        // "Hide" on the selected part (all shown) closes its card
        viewer.reset( 0 );
        viewer.select( 'frontal_bone' );
        land();
        $( 'btn-hide' ).click();
        r.hideSel = { selected: viewer.selected, cardHidden: card.hidden, hidden: viewer.parts.get( 'frontal_bone' ).hidden };
        check( '"Hide" on the selected part closes its card', r.hideSel.selected === null && r.hideSel.cardHidden && r.hideSel.hidden, JSON.stringify( r.hideSel ) );
        viewer.setHidden( [] );
        // a tap on the part already selected keeps it (and its card)
        viewer.view( 'front', 0 );
        viewer.select( 'frontal_bone' );
        land();
        {
          const s = viewer.toClient( viewer.partCenter( 'frontal_bone' ) );
          const hitHere = viewer.pick( s.x, s.y );
          viewer.controls.enabled = false;
          try {
            for ( const type of [ 'pointerdown', 'pointerup' ] ) cv.dispatchEvent( new PointerEvent( type, { pointerId: 62, pointerType: 'touch', isPrimary: true, clientX: s.x, clientY: s.y, button: 0, buttons: type === 'pointerup' ? 0 : 1, bubbles: true, cancelable: true, composed: true } ) );
          } finally { viewer.controls.enabled = true; }
          r.tapSame = { hitHere, selected: viewer.selected, cardHidden: card.hidden };
          check( 'a tap on the part already selected keeps it', hitHere === 'frontal_bone' && viewer.selected === 'frontal_bone' && ! card.hidden, JSON.stringify( r.tapSame ) );
        }
        // the same rules with the parts drawer and the Display menu open: Escape ends the selection
        // after closing what is open (one thing per press: the menu, the drawer, then the card);
        // the card's X and "Hide" on the selected part close the card and leave the drawer as it
        // is; a tap on the selected part keeps it (with the menu open the press only closes the menu)
        {
          const esc = () => window.dispatchEvent( new KeyboardEvent( 'keydown', { key: 'Escape', bubbles: true, cancelable: true } ) );
          const states = [ [ true, false ], [ false, true ], [ true, true ] ];
          r.openStates = [];
          for ( const [ dr, mn ] of states ) {
            const open = () => { app.setDrawerOpen( dr ); if ( mn ) app.menu.open(); else app.menu.close(); };
            const f = { drawer: dr, menu: mn };
            viewer.reset( 0 );
            viewer.select( 'tooth_11' );
            land();
            open();
            let n = 0;
            while ( viewer.selected && n < 4 ) { esc(); n ++; }
            f.esc = { presses: n, selected: viewer.selected, cardHidden: card.hidden, drawer: ! $( 'parts-drawer' ).hidden, menu: app.menu.isOpen };
            viewer.select( 'tooth_11' );
            land();
            open();
            $( 'card-close' ).click();
            f.x = { selected: viewer.selected, cardHidden: card.hidden, drawer: ! $( 'parts-drawer' ).hidden };
            viewer.select( 'frontal_bone' );
            land();
            open();
            $( 'btn-hide' ).click();
            f.hide = { selected: viewer.selected, cardHidden: card.hidden, hidden: viewer.parts.get( 'frontal_bone' ).hidden, drawer: ! $( 'parts-drawer' ).hidden };
            viewer.setHidden( [] );
            viewer.view( 'front', 0 );
            viewer.select( 'frontal_bone' );
            land();
            open();
            {
              const s = viewer.toClient( viewer.partCenter( 'frontal_bone' ) );
              viewer.controls.enabled = false;
              try {
                for ( const type of [ 'pointerdown', 'pointerup', 'click' ] ) {
                  const init = { pointerId: 63, pointerType: 'touch', isPrimary: true, clientX: s.x, clientY: s.y, button: 0, buttons: type === 'pointerdown' ? 1 : 0, bubbles: true, cancelable: true, composed: true };
                  cv.dispatchEvent( type === 'click' ? new MouseEvent( type, init ) : new PointerEvent( type, init ) );
                }
              } finally { viewer.controls.enabled = true; }
              f.tapSame = { hit: viewer.pick( s.x, s.y ), selected: viewer.selected, cardHidden: card.hidden, menu: app.menu.isOpen };
            }
            app.menu.close();
            app.setDrawerOpen( false );
            r.openStates.push( f );
            await wait( 450 ); // the menu's swallowing of the next click ends (400 ms after the press)
          }
          // (beside the rail the list is part of the page: Escape leaves it as it is; upright it lies over the stage and closes)
          const beside = matchMedia( app.WIDE ).matches;
          check( 'with the drawer or the Display menu open: Escape ends the selection after closing them, one per press (a list beside the rail stays)',
            r.openStates.every( ( f ) => f.esc.presses === 1 + ( f.drawer && ! beside ) + f.menu && f.esc.selected === null && f.esc.cardHidden && f.esc.drawer === ( f.drawer && beside ) && ! f.esc.menu ), JSON.stringify( r.openStates.map( ( f ) => f.esc ) ) );
          check( 'with the drawer or the Display menu open: the card\'s X and "Hide" on the selected part close the card; the drawer stays as it was',
            r.openStates.every( ( f ) => f.x.selected === null && f.x.cardHidden && f.x.drawer === f.drawer && f.hide.selected === null && f.hide.cardHidden && f.hide.hidden && f.hide.drawer === f.drawer ), JSON.stringify( r.openStates.map( ( f ) => [ f.x, f.hide ] ) ) );
          check( 'with the drawer or the Display menu open: a tap on the selected part keeps it and its card',
            r.openStates.every( ( f ) => f.tapSame.hit === 'frontal_bone' && f.tapSame.selected === 'frontal_bone' && ! f.tapSame.cardHidden && ! f.tapSame.menu ), JSON.stringify( r.openStates.map( ( f ) => f.tapSame ) ) );
        }
        // the card's middle keeps the room of its scrollbar whether one shows or not, so its text
        // never rewraps when one comes or goes (a scrollbar that stayed, with "More" cut)
        {
          viewer.reset( 0 );
          viewer.select( 'sphenoid_bone' );
          land();
          const body = $( 'card-body' ), st0 = body.getAttribute( 'style' );
          body.style.overflowY = 'hidden';
          const wNone = body.clientWidth;
          body.style.overflowY = 'auto';
          body.style.maxHeight = '40px';
          const wBar = body.clientWidth, over = body.scrollHeight > body.clientHeight, bar = body.offsetWidth - body.clientWidth;
          if ( st0 === null ) body.removeAttribute( 'style' ); else body.setAttribute( 'style', st0 );
          r.gutter = { wNone, wBar, over, bar };
          check( 'the card\'s middle keeps the room of its scrollbar (its text width does not change when a scrollbar comes)', over && wNone === wBar, JSON.stringify( r.gutter ) );
        }
        // the hint line follows a language switch also when its form and count stay the same
        {
          const { t, fill, getLang } = await import( './i18n.js' );
          const langBtn = ( l ) => document.querySelector( `#lang-seg button[data-lang="${ l }"]` ).click();
          const hint = $( 'keep-hint' ), total = manifest.parts.length, was = getLang(), other = was === 'en' ? 'vi' : 'en';
          keep3();
          const before = hint.textContent;
          langBtn( other );
          const after = hint.textContent, want = fill( t( 'keep_count' ), { n: 3, total, parts: t( 'parts' ) } );
          langBtn( was );
          const back = hint.textContent;
          r.hintLang = { lang: other, changed: before !== after, right: after === want, back: back === before };
          check( 'the hint line follows a language switch (same count)', r.hintLang.changed && r.hintLang.right && r.hintLang.back, JSON.stringify( r.hintLang ) + ' ' + asc( after ) );
        }
        // several kept parts are framed again when the window changes size: three teeth across the
        // arch (wider than tall), nothing selected (so that no part is framed on its own), the
        // window 300 px narrower
        {
          const app$ = $( 'app' );
          viewer.reset( 0 ); viewer.select( 'tooth_16' ); land(); $( 'btn-isolate' ).click(); land();
          app.pickFromList( 'tooth_26' ); land(); app.pickFromList( 'tooth_11' ); land();
          viewer.select( null );
          land();
          const W0 = app$.getBoundingClientRect().width, H0 = app$.getBoundingClientRect().height;
          const style0 = app$.getAttribute( 'style' );
          try {
            Object.assign( app$.style, { right: 'auto', bottom: 'auto', width: ( W0 - 300 ) + 'px', height: H0 + 'px' } );
            window.dispatchEvent( new Event( 'resize' ) );
            land();
            const f = boxOf( viewer._shownPoints() );
            r.keepResized = { ...f, shown: viewer.shownCount(), framed: viewer.framed, width: viewer.width };
            check( 'several kept parts are framed again when the window changes size', r.keepResized.shown === 3 && viewer.framed && framedWell( f ) && viewer.width === Math.round( W0 - 300 ), JSON.stringify( r.keepResized ) );
          } finally {
            if ( style0 === null ) app$.removeAttribute( 'style' ); else app$.setAttribute( 'style', style0 );
            window.dispatchEvent( new Event( 'resize' ) );
            land();
          }
        }
        // a flight that starts while the pointer is down (the window becomes 300 px narrower and
        // 150 px lower, so that a part shown on its own is framed again whichever side limits its
        // framing) is the one a tap puts back: after a 4 px wobble and the lift the part stays
        // framed for the new size, where that framing put the camera, not where the camera stood
        // when the pointer went down
        {
          const app$ = $( 'app' ), b = cv.getBoundingClientRect(), ex = b.left + 40, ey = b.top + b.height - 40;
          const ev = ( type, x, y ) => new PointerEvent( type, { pointerId: 14, pointerType: 'mouse', isPrimary: true, clientX: x, clientY: y, button: 0, buttons: type === 'pointerup' ? 0 : 1, bubbles: true, cancelable: true, composed: true } );
          alone( 'tooth_44' );
          const W0 = app$.getBoundingClientRect().width, H0 = app$.getBoundingClientRect().height;
          const style0 = app$.getAttribute( 'style' );
          const mmTo = ( a, v ) => + ( a.distanceTo( v ) * 1000 ).toFixed( 6 );
          cv.setPointerCapture = cv.releasePointerCapture = () => {};
          try {
            const p0 = viewer.camera.position.clone();
            cv.dispatchEvent( ev( 'pointerdown', ex, ey ) );
            Object.assign( app$.style, { right: 'auto', bottom: 'auto', width: ( W0 - 300 ) + 'px', height: ( H0 - 150 ) + 'px' } );
            window.dispatchEvent( new Event( 'resize' ) );
            const p1 = viewer.camera.position.clone(), t1 = viewer.controls.target.clone(), framed1 = viewer.framed;
            for ( let k = 1; k <= 4; k ++ ) cv.dispatchEvent( ev( 'pointermove', ex + k, ey ) );
            const wobbledMm = mmTo( viewer.camera.position, p1 );
            cv.dispatchEvent( ev( 'pointerup', ex + 4, ey ) );
            land();
            const f = boxOf( viewer._shownPoints() );
            r.flyHeld = { ...f, framedAtResize: framed1, reframedMm: mmTo( p1, p0 ), wobbledMm, framed: viewer.framed, offMm: mmTo( viewer.camera.position, p1 ), targetOffMm: mmTo( viewer.controls.target, t1 ), size: [ viewer.width, viewer.height ] };
            check( 'a part on its own framed again for a new window size while the pointer is down: after a wobbling tap it stays framed for the new size (no jump back to the old framing)',
              framed1 && r.flyHeld.reframedMm > 0.1 && wobbledMm > 0 && viewer.framed && framedWell( f ) && r.flyHeld.offMm <= 1e-3 && r.flyHeld.targetOffMm <= 1e-3 && viewer.width === Math.round( W0 - 300 ) && viewer.height === Math.round( H0 - 150 ), JSON.stringify( r.flyHeld ) );
          } finally {
            delete cv.setPointerCapture; delete cv.releasePointerCapture;
            if ( style0 === null ) app$.removeAttribute( 'style' ); else app$.setAttribute( 'style', style0 );
            window.dispatchEvent( new Event( 'resize' ) );
            land();
          }
          viewer.select( null );
          await untilRest( viewer );
        }
        // the close limit with stress copies: a tooth alone, nothing selected; copies on: the
        // usual limit; copies off: the part's own limit again
        {
          alone( 'tooth_44' );
          viewer.select( null );
          const own = viewer.controls.minDistance;
          viewer.setStress( 2, false );
          const on = viewer.controls.minDistance;
          viewer.setStress( 1, false );
          r.stressLimit = { own, on, off: viewer.controls.minDistance };
          check( 'the close limit follows the stress copies (a part alone: 0.12 with copies, its own without)', own < 0.12 && on === 0.12 && r.stressLimit.off === own, JSON.stringify( r.stressLimit ) );
          land();
        }
        // "Hide" while keeping, after a drag cleared the framing marker, does not frame again
        {
          keep3();
          const b = cv.getBoundingClientRect(), ex = b.left + 40, ey = b.top + b.height - 40;
          const ev = ( type, x, y ) => new PointerEvent( type, { pointerId: 10, pointerType: 'mouse', isPrimary: true, clientX: x, clientY: y, button: 0, buttons: type === 'pointerup' ? 0 : 1, bubbles: true, cancelable: true, composed: true } );
          cv.setPointerCapture = cv.releasePointerCapture = () => {};
          try {
            cv.dispatchEvent( ev( 'pointerdown', ex, ey ) );
            for ( let k = 1; k <= 4; k ++ ) cv.dispatchEvent( ev( 'pointermove', ex + k * 10, ey ) );
            cv.dispatchEvent( ev( 'pointerup', ex + 40, ey ) );
          } finally { delete cv.setPointerCapture; delete cv.releasePointerCapture; }
          await untilRest( viewer );
          const p0 = viewer.camera.position.clone(), t0 = viewer.controls.target.clone(), framed0 = viewer.framed;
          viewer.select( 'tooth_21' );
          $( 'btn-hide' ).click();
          const flying = !! viewer.tween;
          land();
          r.hideNoFrame = { framedBefore: framed0, flying, framed: viewer.framed, shown: viewer.shownCount(), movedMm: + ( viewer.camera.position.distanceTo( p0 ) * 1000 ).toFixed( 4 ), targetMm: + ( viewer.controls.target.distanceTo( t0 ) * 1000 ).toFixed( 4 ) };
          check( '"Hide" while keeping, after a drag cleared the framing marker, does not frame again', ! framed0 && ! flying && ! viewer.framed && r.hideNoFrame.shown === 2
            && r.hideNoFrame.movedMm === 0 && r.hideNoFrame.targetMm === 0, JSON.stringify( r.hideNoFrame ) );
          await untilRest( viewer );
        }
        // a tap during a flight whose wobble stopped it: the flight goes on from where it stood (no
        // frame skips the time the finger was down) and lands where it would have, and the part
        // picked is the one under the pointer when it went down. Frames driven by hand on a
        // made-up clock (the page's clock is put back afterwards); a flight Front to Right, the
        // pointer down about 80 ms into it, 4 px of movement, up about 100 ms later.
        {
          const cam = viewer.camera, pn = performance.now, meter = viewer.fpsMeter;
          const ev = ( type, x, y ) => new PointerEvent( type, { pointerId: 11, pointerType: 'mouse', isPrimary: true, clientX: x, clientY: y, button: 0, buttons: type === 'pointerup' ? 0 : 1, bubbles: true, cancelable: true, composed: true } );
          const unschedule = () => { cancelAnimationFrame( viewer._raf ); viewer._raf = 0; clearTimeout( viewer._rafGuard ); };
          let now = 0;
          const fly = ( tap, twice = false, still = false ) => {
            viewer.reset( 0 ); viewer.select( null ); viewer.view( 'front', 0 ); land(); unschedule();
            viewer._wasMoving = false;
            viewer.view( 'right' );
            const t0 = now, steps = [], tw = viewer.tween, taus = [];
            const g = { steps, lift: - 1, lift2: - 1 };
            let prev = cam.position.clone(), down = false, up = false, down2 = false, up2 = ! ( twice || still );
            for ( let i = 0; i < 200 && ( viewer.tween || ( tap && ! ( up && up2 ) ) || i < 2 ); i ++ ) {
              now += 16.7;
              if ( tap && ! down && now - t0 >= 80 ) {
                cam.updateMatrixWorld();
                const p = viewer.toClient( viewer.controls.target );
                g.at = [ p.x, p.y ];
                g.want = viewer.pick( p.x, p.y );
                cv.dispatchEvent( ev( 'pointerdown', p.x, p.y ) );
                for ( let k = 1; k <= 4; k ++ ) cv.dispatchEvent( ev( 'pointermove', p.x + k, p.y ) );
                g.stopped = ! viewer.tween;
                g.downAt = now;
                g.tauStop = taus[ taus.length - 1 ];
                down = true;
              } else if ( tap && down && ! up && now - g.downAt >= 100 ) {
                cv.dispatchEvent( ev( 'pointerup', g.at[ 0 ] + 4, g.at[ 1 ] ) );
                g.resumed = !! viewer.tween;
                g.lift = steps.length;
                up = true;
                if ( twice ) {
                  // a second tap in the same task, as a busy main thread delivers queued touches:
                  // no frame is drawn between the first lift and the second tap's wobble
                  g.want2 = viewer.pick( g.at[ 0 ], g.at[ 1 ] );
                  cv.dispatchEvent( ev( 'pointerdown', g.at[ 0 ], g.at[ 1 ] ) );
                  for ( let k = 1; k <= 4; k ++ ) cv.dispatchEvent( ev( 'pointermove', g.at[ 0 ] + k, g.at[ 1 ] ) );
                  g.stopped2 = ! viewer.tween;
                  g.down2At = now;
                }
              } else if ( twice && up && ! up2 && now - g.down2At >= 50 ) {
                cv.dispatchEvent( ev( 'pointerup', g.at[ 0 ] + 4, g.at[ 1 ] ) );
                g.resumed2 = !! viewer.tween;
                g.lift2 = steps.length;
                up2 = true;
              } else if ( still && up && ! down2 && tw.t0 + tw.ms - now <= 150 ) {
                // a second tap that does not move, held until after the flight has ended
                cv.dispatchEvent( ev( 'pointerdown', g.at[ 0 ], g.at[ 1 ] ) );
                g.held2 = viewer._held?.tween === tw;
                g.down2At = now;
                down2 = true;
              } else if ( still && down2 && ! up2 && ! viewer.tween && now - g.down2At >= 200 ) {
                cv.dispatchEvent( ev( 'pointerup', g.at[ 0 ], g.at[ 1 ] ) );
                g.stoppedAt2 = tw.stoppedAt;
                g.lift2 = steps.length;
                up2 = true;
              }
              unschedule();
              viewer._frame( now );
              unschedule();
              taus.push( tw.at - tw.t0 );
              steps.push( cam.position.distanceTo( prev ) );
              prev = cam.position.clone();
            }
            g.end = cam.position.clone();
            g.taus = taus;
            return g;
          };
          viewer.fpsMeter = new FpsMeter( () => {} );
          cv.setPointerCapture = cv.releasePointerCapture = () => {};
          // nothing is drawn meanwhile (only the camera's path counts), so the tap stays short in
          // real time on a crowded machine too
          viewer.renderNow = function () { this.frameCount ++; };
          // a tap whose pointer goes down while a card's slide shifts the picture (the free area
          // 400 px narrower on the right), 40 ms into the slide, and lifts 100 ms later without
          // moving; with at null only the shifts at the down and at the lift are noted
          const slideTap = ( at ) => {
            viewer.reset( 0 ); viewer.select( null ); viewer.view( 'front', 0 ); land(); unschedule();
            const ins = { ...viewer.insets }, s = { at };
            viewer.setInsets( { right: ins.right + 400 } );
            const t0 = now;
            let down = false;
            for ( let i = 0; i < 30; i ++ ) {
              now += 16.7;
              if ( ! down && now - t0 >= 40 ) {
                s.offDown = { ...viewer.offset };
                if ( at ) { s.want = viewer.pick( at[ 0 ], at[ 1 ] ); cv.dispatchEvent( ev( 'pointerdown', at[ 0 ], at[ 1 ] ) ); }
                s.downAt = now;
                down = true;
              } else if ( down && now - s.downAt >= 100 ) {
                s.offLift = { ...viewer.offset };
                s.sliding = !! viewer._offT;
                if ( at ) cv.dispatchEvent( ev( 'pointerup', at[ 0 ], at[ 1 ] ) );
                break;
              }
              unschedule();
              viewer._frame( now );
              unschedule();
            }
            s.selected = viewer.selected;
            viewer.select( null );
            viewer.setInsets( ins, false );
            land();
            return s;
          };
          // what is under ( x, y ) with the picture shifted by o (the camera as it is)
          const pickAt = ( o, x, y ) => {
            const keep = viewer.offset;
            viewer.offset = { ...o }; viewer._applyOffset();
            const id = viewer.pick( x, y );
            viewer.offset = keep; viewer._applyOffset();
            return id;
          };
          let plain, tapped, sel, twice, sel2, still, slid = null;
          try {
            now = pn.call( performance );
            performance.now = () => now;
            plain = fly( false );
            tapped = fly( true );
            sel = viewer.selected;
            viewer.select( null );
            // a spot on a part and an empty spot whose answer at the lift's shift is another one
            const dry = slideTap( null );
            viewer.reset( 0 ); viewer.select( null ); viewer.view( 'front', 0 ); land();
            const b = cv.getBoundingClientRect();
            let onPart = null, empty = null;
            for ( let y = b.top + 20; y < b.bottom - 20 && ! ( onPart && empty ); y += 8 ) {
              for ( let x = b.left + 20; x < b.right - 20 && ! ( onPart && empty ); x += 8 ) {
                const dn = pickAt( dry.offDown, x, y );
                if ( dn ? onPart : empty ) continue;
                const up = pickAt( dry.offLift, x, y );
                if ( dn && up !== dn ) onPart = [ x, y ];
                else if ( ! dn && up ) empty = [ x, y ];
              }
            }
            slid = { dry, onPart: onPart && slideTap( onPart ), empty: empty && slideTap( empty ) };
            // the card the first tap opens would slide the picture (the free area) during the
            // second press; held still here, so the second pick is judged against the picture
            // the pointer went down on
            viewer.setInsets = () => false;
            twice = fly( true, true );
            sel2 = viewer.selected;
            viewer.select( null );
            still = fly( true, false, true );
          } finally {
            performance.now = pn;
            delete viewer.renderNow;
            delete viewer.setInsets;
            viewer.fpsMeter = meter;
            delete cv.setPointerCapture; delete cv.releasePointerCapture;
            viewer.requestRender();
          }
          const mm = ( x ) => + ( x * 1000 ).toFixed( 2 );
          const maxPlain = Math.max( ...plain.steps ), atLift = tapped.lift >= 0 ? tapped.steps[ tapped.lift ] : NaN;
          r.tapFlight = { want: tapped.want, selected: sel, stopped: tapped.stopped, resumed: tapped.resumed, maxPlainMm: mm( maxPlain ), atLiftMm: mm( atLift ),
            maxTappedMm: mm( Math.max( ...tapped.steps ) ), endOffMm: + ( tapped.end.distanceTo( plain.end ) * 1000 ).toFixed( 6 ), frames: [ plain.steps.length, tapped.steps.length ] };
          check( 'a tap during a flight that its wobble stopped: no jump at the lift (at most 1.5 times the flight\'s largest step), it lands where it would have, the part under the down point is picked',
            tapped.stopped && tapped.resumed && atLift <= 1.5 * maxPlain && r.tapFlight.endOffMm <= 1e-3 && !! tapped.want && sel === tapped.want, JSON.stringify( r.tapFlight ) );
          // two such taps with no frame between them: the second stop takes the pose the flight
          // stands in after the first tap, so the flight goes on from where it first stood
          const atLift2 = twice.lift2 >= 0 ? twice.steps[ twice.lift2 ] : NaN, tauLift2 = twice.lift2 >= 0 ? twice.taus[ twice.lift2 ] : NaN;
          r.tapFlight2 = { want: twice.want2, selected: sel2, stopped: [ twice.stopped, twice.stopped2 ], resumed: [ twice.resumed, twice.resumed2 ], atLift2Mm: mm( atLift2 ),
            tauStop: + ( twice.tauStop ?? NaN ).toFixed( 3 ), tauLift2: + tauLift2.toFixed( 3 ), endOffMm: + ( twice.end.distanceTo( plain.end ) * 1000 ).toFixed( 6 ), frames: twice.steps.length };
          check( 'two wobbling taps during a flight with no frame between them: the flight goes on from where it first stood (no step back, no jump), lands where it would have, the part under the second down point is picked',
            twice.stopped && twice.resumed && twice.stopped2 && twice.resumed2 && Math.abs( tauLift2 - twice.tauStop ) <= 1e-6 && atLift2 <= 1.5 * maxPlain
            && r.tapFlight2.endOffMm <= 1e-3 && !! twice.want2 && sel2 === twice.want2, JSON.stringify( r.tapFlight2 ) );
          // a wobbling tap that the flight went on after, then a still tap held until the flight
          // has ended: the time the first tap stopped it is cleared, so the lift moves nothing
          // (the flight is not played again from that time)
          const after2 = still.lift2 >= 0 ? still.steps.slice( still.lift2 ) : [ NaN ];
          r.tapFlightStill = { stopped: still.stopped, resumed: still.resumed, held2: still.held2, stoppedAt2: still.stoppedAt2, afterLift2Mm: mm( Math.max( ...after2 ) ),
            endOffMm: + ( still.end.distanceTo( plain.end ) * 1000 ).toFixed( 6 ), frames: still.steps.length };
          check( 'a wobbling tap during a flight, then a still tap held past the flight\'s end: no step after the second lift, the camera stays at the flight\'s end',
            still.stopped && still.resumed && still.held2 && Math.max( ...after2 ) <= 1e-6 && r.tapFlightStill.endOffMm <= 1e-3, JSON.stringify( r.tapFlightStill ) );
          // a tap whose pointer went down during a card's slide picks what was under the pointer
          // at the down, not what the picture shifted under it by the lift: a spot on a part, and
          // an empty spot (each of which has another answer with the shift of the lift)
          const sl = slid || {}, slOff = ( s ) => s && [ s.offDown.x, s.offLift.x ].map( ( v ) => + v.toFixed( 1 ) );
          r.tapSlide = { onPart: sl.onPart && { at: sl.onPart.at, want: sl.onPart.want, selected: sl.onPart.selected, sliding: sl.onPart.sliding, offX: slOff( sl.onPart ) },
            empty: sl.empty && { at: sl.empty.at, want: sl.empty.want, selected: sl.empty.selected, sliding: sl.empty.sliding, offX: slOff( sl.empty ) } };
          check( 'a tap that went down during a card\'s slide picks what was under the pointer at the down (a spot on a part, an empty spot)',
            !! sl.onPart && !! sl.empty && sl.onPart.sliding && sl.empty.sliding && !! sl.onPart.want && sl.onPart.selected === sl.onPart.want
            && sl.empty.want === null && sl.empty.selected === null, JSON.stringify( r.tapSlide ) );
          viewer.select( null );
          await untilRest( viewer );
        }
        // after a movement has come to rest, the first move of a new drag turns 14 % of its
        // amount (the controls still held the damping of the last sharp frame); a drag that
        // starts while the model still glides keeps the damping of the last moving frame
        {
          const c = viewer.controls, b = cv.getBoundingClientRect(), ex = b.left + 40, ey = b.top + b.height - 40;
          const ev = ( type, x, y ) => new PointerEvent( type, { pointerId: 12, pointerType: 'mouse', isPrimary: true, clientX: x, clientY: y, button: 0, buttons: type === 'pointerup' ? 0 : 1, bubbles: true, cancelable: true, composed: true } );
          const unschedule = () => { cancelAnimationFrame( viewer._raf ); viewer._raf = 0; clearTimeout( viewer._rafGuard ); };
          viewer.reset( 0 ); viewer.select( null ); land();
          await untilRest( viewer );
          cv.setPointerCapture = cv.releasePointerCapture = () => {};
          try {
            // a drag let go at speed, its glide to rest (real frames: the sharp frame comes after the rest timer)
            cv.dispatchEvent( ev( 'pointerdown', ex, ey ) );
            for ( let k = 1; k <= 6; k ++ ) { cv.dispatchEvent( ev( 'pointermove', ex + k * 20, ey ) ); await nextFrame(); }
            cv.dispatchEvent( ev( 'pointerup', ex + 120, ey ) );
            await untilRest( viewer );
            const left = c.dampingFactor;
            // the first move of the next drag (30 px)
            const d0 = c._sphericalDelta.theta;
            cv.dispatchEvent( ev( 'pointerdown', ex, ey ) );
            const atStart = c.dampingFactor;
            cv.dispatchEvent( ev( 'pointermove', ex + 30, ey ) );
            const asked = d0 - 2 * Math.PI * 30 * c.rotateSpeed / cv.clientHeight;
            const applied = 1 - c._sphericalDelta.theta / asked;
            cv.dispatchEvent( ev( 'pointerup', ex + 30, ey ) );
            await untilRest( viewer );
            // a drag while the model glides: two frames 33.3 ms apart after the release, then a new drag
            let ts = Math.max( viewer._frameAt || 0, performance.now() ) + 1000;
            cv.dispatchEvent( ev( 'pointerdown', ex, ey ) );
            for ( let k = 1; k <= 6; k ++ ) cv.dispatchEvent( ev( 'pointermove', ex + k * 20, ey ) );
            cv.dispatchEvent( ev( 'pointerup', ex + 120, ey ) );
            for ( let k = 0; k < 2; k ++ ) { unschedule(); ts += 33.3; viewer._frame( ts ); }
            unschedule();
            const gliding = viewer._wasMoving, last = c.dampingFactor;
            cv.dispatchEvent( ev( 'pointerdown', ex, ey ) );
            const kept = c.dampingFactor;
            cv.dispatchEvent( ev( 'pointerup', ex, ey ) );
            viewer.requestRender();
            r.dragStart = { left: + left.toFixed( 4 ), atStart: + atStart.toFixed( 4 ), applied: + applied.toFixed( 4 ), gliding, last: + last.toFixed( 4 ), kept: + kept.toFixed( 4 ) };
            check( 'after a rest the first move of a drag turns 14 % of its amount; a drag started during the glide keeps the last moving frame\'s damping',
              Math.abs( applied - 0.14 ) <= 0.02 && gliding && Math.abs( last - 0.26 ) < 0.01 && kept === last, JSON.stringify( r.dragStart ) );
          } finally { delete cv.setPointerCapture; delete cv.releasePointerCapture; }
          await untilRest( viewer );
        }
        // a pen has no gesture of its own: (a) a pen tap on a part right after a drag (which
        // cleared the marker of a list pick) picks with the camera as it is, leaves it there and
        // does not bring the marker back; (b) a tap more than 100 ms after the controls' end of
        // a gesture does not use what that gesture held
        {
          const b = cv.getBoundingClientRect(), ex = b.left + 40, ey = b.top + b.height - 40;
          const ev = ( type, x, y, kind = 'mouse', id = 13 ) => new PointerEvent( type, { pointerId: id, pointerType: kind, isPrimary: true, clientX: x, clientY: y, button: 0, buttons: type === 'pointerup' ? 0 : 1, pressure: 0.5, bubbles: true, cancelable: true, composed: true } );
          const drag = () => {
            cv.dispatchEvent( ev( 'pointerdown', ex, ey ) );
            for ( let k = 1; k <= 4; k ++ ) cv.dispatchEvent( ev( 'pointermove', ex + k * 10, ey ) );
            cv.dispatchEvent( ev( 'pointerup', ex + 40, ey ) );
          };
          const marked = async () => { viewer.reset( 0 ); viewer.select( null ); land(); app.pickFromList( 'frontal_bone' ); land(); land(); await untilRest( viewer ); };
          cv.setPointerCapture = cv.releasePointerCapture = () => {};
          try {
            await marked();
            const mark = viewer.focusId;
            drag();
            const p0 = viewer.camera.position.clone();
            const s = viewer.toClient( viewer.controls.target ), want = viewer.pick( s.x, s.y );
            viewer.select( null );
            cv.dispatchEvent( ev( 'pointerdown', s.x, s.y, 'pen', 79 ) );
            cv.dispatchEvent( ev( 'pointerup', s.x, s.y, 'pen', 79 ) );
            r.penAfterDrag = { mark, want, selected: viewer.selected, movedMm: + ( viewer.camera.position.distanceTo( p0 ) * 1000 ).toFixed( 4 ), focusId: viewer.focusId, framed: viewer.framed, controls: viewer.controls.enabled };
            check( 'a pen tap right after a drag picks with the camera as it is: no move, the marker stays cleared, the part under the pen selected',
              mark === 'frontal_bone' && !! want && r.penAfterDrag.selected === want && r.penAfterDrag.movedMm === 0 && viewer.focusId === null && ! viewer.framed && viewer.controls.enabled, JSON.stringify( r.penAfterDrag ) );
            await untilRest( viewer );
            await marked();
            drag();
            await untilRest( viewer ); // more than 100 ms after the controls' end
            const p1 = viewer.camera.position.clone();
            const s1 = viewer.toClient( viewer.controls.target );
            viewer.tap( s1.x, s1.y );
            r.staleTap = { movedMm: + ( viewer.camera.position.distanceTo( p1 ) * 1000 ).toFixed( 4 ), focusId: viewer.focusId, framed: viewer.framed };
            check( 'a tap more than 100 ms after a gesture\'s end does not use what it held: no move, no marker back', r.staleTap.movedMm === 0 && viewer.focusId === null && ! viewer.framed, JSON.stringify( r.staleTap ) );
          } finally { delete cv.setPointerCapture; delete cv.releasePointerCapture; }
          viewer.select( null );
          await untilRest( viewer );
        }
        out.isolate.more = r;
        viewer.reset( 0 );
        land();
      }
      viewer.select( null );
      await settle( viewer );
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

    stage( 'view mark' );
    // the marked view (viewer.viewName) and the batch of eyes (viewer.setPartsHidden)
    await runViewMarkCases( app, check, out );

    // ---- "Spread apart" (the Spread apart cases, js/apart_cases.js; fetched only when the self-test runs) ----
    stage( 'apart' );
    {
      const { runApartCases } = await import( './apart_cases.js' );
      await runApartCases( app, { check, out, wait, nextFrame } );
    }
    // ---- end of the "Spread apart" lines ----

    stage( 'layout' );
    // the top bar, the Display menu, the parts tab, drawer and tree, the search (stage 1)
    await runLayoutCases( app, check, out );

    stage( 'card' );
    // the card: the side card and its fold (wide), the sheet and its heights (upright), the four
    // buttons with "Spread apart", the corner strip and the toasts (stage 1, sections 5 to 7)
    await runCardCases( app, check, out );

    stage( 'fps' );
    // the frame-rate readout: the meter fed with made-up frame times, the label on the page, then real frames
    {
      const rep = [];
      // reports: [ fps, live, fresh, ms, n ]
      const m = new FpsMeter( ( fps, live, fresh, ms, n ) => rep.push( [ + fps.toFixed( 2 ), live, fresh, + Number( ms ).toFixed( 2 ), n ] ) );
      let t = 10000;
      const run = ( n, dt, meter = m ) => { for ( let i = 0; i < n; i ++ ) { t += dt; meter.frame( t, true ); } };
      // 1. the first frame of a movement has nothing to count; 25 intervals of 20 ms fill the window
      //    (slower frames than the screen's refresh leave the follow window at the refresh)
      m.frame( t, false );
      run( 25, 20 );
      check( 'fps meter: 20 ms frames read 50', rep.length === 1 && rep[ 0 ].join() === '50,true,true,500,25' && m.period === 1000 / 60 && m.refresh === 1000 / 60, JSON.stringify( rep ) + ' period=' + m.period );
      rep.length = 0;
      // 2. the hand paused: that gap must not count (8 intervals spread over more than half a
      //    second are reported at once); then drop() forgets the rest without a report
      run( 5, 20 );
      t += 700; m.frame( t, false );
      run( 20, 20 );
      check( 'fps meter: a pause is not counted', rep.length === 1 && rep[ 0 ].join() === '50,true,true,160,8', JSON.stringify( rep ) );
      rep.length = 0;
      m.drop();
      check( 'fps meter: drop() reports nothing and keeps the figure', rep.length === 0 && m.n === 0 && m.sum === 0 && m.value === 50 && m.live === true, JSON.stringify( rep ) + ' n=' + m.n );
      // 3. a short movement is reported when it ends (a quarter of a second or more)
      m.frame( t, false );
      run( 12, 25 );
      m.settle();
      check( 'fps meter: a short movement is reported when it ends', rep.length === 1 && rep[ 0 ].join() === '40,false,true,300,12', JSON.stringify( rep ) );
      rep.length = 0;
      // 4. too short to report (with a hitch in it): forgotten when it ends
      t += 100; m.frame( t, false );
      run( 3, 6 );
      t += 182; m.frame( t, true );
      run( 2, 6 );
      m.settle();
      check( 'fps meter: a movement too short to report is forgotten', rep.length === 0 && m.n === 0 && m.sum === 0, JSON.stringify( rep ) + ' n=' + m.n + ' sum=' + m.sum );
      rep.length = 0;
      // 5. the next movement is measured on its own (the hitch of case 4 is not mixed in); being
      //    the only measure of its movement, a tail under a quarter of a second is reported; its
      //    frames come faster than the refresh, so the refresh (and the follow window) follow it
      t += 600; m.frame( t, false );
      run( 28, 6.25 );
      m.settle();
      check( 'fps meter: nothing of an earlier movement is mixed in', rep.length === 1 && rep[ 0 ][ 0 ] === 160 && rep[ 0 ][ 1 ] === false && m.refresh === 6.25 && m.period === 6.25, JSON.stringify( rep ) + ' refresh=' + m.refresh );
      rep.length = 0;
      // 6. a frame started by a timer gives nothing to measure from; 300 ms or more is not a frame time
      m.frame( undefined, true );
      t += 100; m.frame( t, true );
      t += 400; m.frame( t, true );
      m.settle();
      check( 'fps meter: timer frames and stalls are not counted', rep.length === 0 && m.n === 0, JSON.stringify( rep ) + ' n=' + m.n );
      rep.length = 0;
      // 7. the readout dims when the movement ends (the 5 left-over intervals are dropped)
      t += 50; m.frame( t, false );
      run( 30, 20 );
      m.settle();
      check( 'fps meter: the readout dims when the movement ends', rep.length === 2 && rep[ 0 ].join() === '50,true,true,500,25' && rep[ 1 ].join() === '50,false,false,0,0' && m.live === false, JSON.stringify( rep ) );
      rep.length = 0;
      // 8. after a slow spell (45 ms frames) the follow window stays at the refresh: a frame asked
      //    for 30 ms after the previous one ended (a separate wheel notch) does not count
      {
        const m2 = new FpsMeter( () => {} );
        m2.frame( t, false );
        run( 12, 45, m2 );
        const f = { period: m2.period, refresh: m2.refresh, value: + m2.value.toFixed( 2 ), follows30: m2.follows( 30 ) };
        check( 'fps meter: a slow spell does not widen the follow window', m2.value > 0 && m2.period <= m2.refresh && ! f.follows30 && m2.follows( 10 ), JSON.stringify( f ) );
      }
      // 9. a slow, jerky drag (8 counted intervals spread over 600 ms) is reported while it lasts
      {
        const r9 = [];
        const m3 = new FpsMeter( ( fps, live, fresh ) => r9.push( [ + fps.toFixed( 2 ), live, fresh ] ) );
        m3.frame( t, false );
        for ( let i = 0; i < 8; i ++ ) { t += 55; m3.frame( t, false ); t += 20; m3.frame( t, true ); }
        check( 'fps meter: a jerky drag is reported', r9.length === 1 && r9[ 0 ].join() === '50,true,true', JSON.stringify( r9 ) );
        // 10. a 240 ms tail after a live report is dropped: the readout only dims
        r9.length = 0;
        m3.frame( t, false );
        run( 12, 20, m3 );
        m3.settle();
        check( 'fps meter: a short tail after a live report is dropped', r9.length === 1 && r9[ 0 ].join() === '50,false,false' && m3.n === 0, JSON.stringify( r9 ) );
      }
      // 11. the steady figure for the detail governor: the window without its longest tenth of
      //     intervals (a flight that starts with two long frames is not slow)
      {
        const steadyOf = ( dts ) => {
          const r = [];
          const m4 = new FpsMeter( ( fps, live, fresh, ms, n, steady ) => r.push( { fps, steady, fresh, n } ) );
          m4.frame( t, false );
          for ( const d of dts ) { t += d; m4.frame( t, true ); }
          m4.settle();
          return r.find( ( x ) => x.fresh ) || { fps: NaN, steady: NaN };
        };
        const a = steadyOf( [ 70, 70, ...Array( 20 ).fill( 16 ) ] );
        const b = steadyOf( Array( 22 ).fill( 20 ) );
        const c = steadyOf( Array.from( { length: 22 }, ( _, i ) => ( i % 2 ? 33 : 16 ) ) );
        const f = out.fpsSteady = { longStart: [ a.fps, a.steady ].map( ( x ) => + x.toFixed( 2 ) ), even: [ b.fps, b.steady ].map( ( x ) => + x.toFixed( 2 ) ), alternate: [ c.fps, c.steady ].map( ( x ) => + x.toFixed( 2 ) ) };
        check( 'fps meter: steady leaves out two long frames (fps near 48, steady near 62)', Math.abs( a.fps - 48 ) < 1 && Math.abs( a.steady - 62 ) < 1, JSON.stringify( f ) );
        check( 'fps meter: steady equals fps for even frames', Math.abs( b.steady - b.fps ) < 1e-9, JSON.stringify( f ) );
        check( 'fps meter: steady within 12 % of fps for alternating 16 / 33 ms frames', Math.abs( c.steady - c.fps ) <= 0.12 * c.fps, JSON.stringify( f ) );
      }
      // A fresh budget for the sampler (test only): no sample started or completed, no candidate,
      // a sample owed.
      const freshBudget = ( L ) => { L.started = 0; L.done = 0; L.cand = null; L.want = true; };
      // A crowded machine gives the empty frames of a sample on two levels (one refresh and two,
      // such as 6 and 12 ms): the shortest so far then finds no sample that agrees, and the four
      // completed samples are used up with nothing learned. The learning does what it should then
      // (the page keeps 60 a second), but a case that needs the refresh learned from real frames
      // would fail by chance. Called after such a case's wait: when nothing is learned and the
      // limit reached is the four completed samples, the sampler gets a fresh budget, the owed
      // sample is started (it draws nothing and sets no timer) and the case waits again with
      // `again` (the same time limit as its first wait). Never when the twelve counted starts are
      // used up (thrown samples were counted then, which a case must still show by failing), and
      // at most four times per case (empty frames on three levels, such as 6, 12 and 18 ms, can
      // leave two budgets in a row without two samples that agree). Returns the learning state
      // just before each fresh budget (one entry per budget).
      const learnAgain = async ( again ) => {
        const given = [];
        const r2 = ( x ) => x == null ? null : + Number( x ).toFixed( 2 );
        for ( let L = viewer._learn; given.length < 4 && ! viewer.fpsMeter.learned && L.done === 4 && L.started < 12; L = viewer._learn ) {
          given.push( { started: L.started, done: L.done, thrown: L.thrown || 0, cand: r2( L.cand ), last: r2( L.last ) } );
          freshBudget( L );
          viewer._learnTry();
          await again();
        }
        return given;
      };
      // what a case that used learnAgain says in its message
      const budgetsSaid = ( given ) => 'fresh budgets given by the test: ' + given.length + '; ';

      // 12. the real meter learned the screen's refresh after the first frame (from empty frames
      //     at rest: wait for it, at most 6 s, drawing a still frame now and then to give it rests).
      //     A crowded machine can use up the visit's samples without two that agree: then the
      //     sampler gets a fresh budget here (test only, said in the message), and again after the
      //     wait when the four completed samples were used up during it. The start budget is also
      //     given when the visit has room for fewer than five more samples (the self-test's own
      //     moves throw samples, and each throw counts): samples that do not agree could use up the
      //     twelve counted starts during the wait, when no budget may be given any more. Skipped
      //     only when no animation frame at all came during the wait.
      {
        const fm0 = viewer.fpsMeter, L0 = viewer._learn;
        let note = '';
        if ( ! fm0.learned && ( L0.done > 2 || L0.started > 7 ) ) {
          note = 'limits used up (started ' + L0.started + ', done ' + L0.done + '): fresh budget given by the test';
          freshBudget( L0 );
        }
        let rafSeen = false;
        requestAnimationFrame( () => { rafSeen = true; } );
        const rests = async () => { for ( let i = 0; i < 30 && ! fm0.learned; i ++ ) { if ( ! viewer._learn.sampling ) viewer.requestRender(); await wait( 200 ); } };
        await rests();
        const given = await learnAgain( rests );
        if ( rafSeen || fm0.learned ) check( 'refresh interval learned', fm0.learned === true && fm0.refresh > 3 && fm0.refresh < 50 && fm0.period === Math.min( 50, fm0.refresh ),
          budgetsSaid( given ) + JSON.stringify( { learned: fm0.learned, refresh: fm0.refresh, period: fm0.period, learn: { ...viewer._learn, timer: !! viewer._learn.timer }, note, fresh: given.length, given } ) );
        out.learnCase = { learned: fm0.learned, refresh: fm0.refresh, learn: { ...viewer._learn, timer: !! viewer._learn.timer }, note, rafSeen, fresh: given.length, given };
        // ... once the start work was over (the bounds trees of the first level were built), not
        // at the first frame, the busiest moment of the start
        check( 'refresh learned after the bounds trees were built', viewer._learnFrom === 'trees', String( viewer._learnFrom ) );
      }
      // 13. separate wheel notches when drawing takes almost a whole refresh (15 ms on a 16.7 ms
      //     screen; notches 50 ms apart, each just after a refresh, so it arrives within the follow
      //     window of the frame before): no window is reported (counted, they read 20 fps). Real
      //     movement still counts: frames of 40 ms asked for while the one before is drawn, or
      //     just after it was finished, read 20 fps. Driven as the viewer drives the meter.
      {
        const R = 1000 / 60;
        const drive = ( work, gapOf, n ) => {
          const r = [];
          const mm = new FpsMeter( ( fps, live, fresh ) => { if ( fresh ) r.push( + fps.toFixed( 1 ) ); } );
          let endAt = 0, ts = Math.ceil( t / R ) * R;
          for ( let i = 0; i < n; i ++ ) {
            const asked = gapOf( i, ts, endAt );
            if ( i ) ts = Math.max( Math.ceil( asked / R ), Math.ceil( endAt / R ) ) * R; // the next refresh after both
            const f = i > 0 && mm.follows( asked - endAt, ts, endAt );
            mm.frame( ts, f );
            endAt = ts + work;
          }
          mm.settle();
          t = ts + 1000;
          return r;
        };
        // each notch came half a millisecond after a refresh and ran at the next one: the next
        // notch, 50 ms later, also comes half a millisecond after a refresh
        const notches = drive( 15, ( i, ts ) => ts - R + 0.5 + 50, 40 );
        const chained = drive( 40, ( i, ts, endAt ) => endAt - 5, 40 );
        const after = drive( 40, ( i, ts, endAt ) => endAt + 1, 40 );
        const f = out.fpsNotches = { notches, chained, after };
        check( 'fps meter: separate wheel notches are not counted when drawing takes almost a refresh', ! notches.length, JSON.stringify( f ) );
        check( 'fps meter: slow real frames (40 ms) are still counted', chained.length >= 2 && after.length >= 2 && chained.concat( after ).every( ( x ) => Math.abs( x - 20 ) < 0.5 ), JSON.stringify( f ) );
      }

      // 14. the learning of the refresh, from empty frames at rest only, on a fresh meter and a
      //     fresh learning state (both put back afterwards). Empty frames are made late by work
      //     that draws nothing (a busy wait in every animation frame).
      {
        const meter0 = viewer.fpsMeter, from0 = viewer._learnFrom, learn0 = viewer._learn;
        const fresh = () => { clearTimeout( viewer._learn.timer ); viewer.fpsMeter = new FpsMeter( () => {} ); viewer._learnFrom = null; viewer._learn = { started: 0, done: 0, want: false, sampling: false, cand: null, timer: 0 }; };
        const L = () => viewer._learn, fmN = () => viewer.fpsMeter;
        // until the sample owed has been taken (it waits for busy work, such as the bounds trees of
        // kept levels, to end), at most 15 s
        const sampled = async () => { const t0 = performance.now(); while ( ( L().sampling || L().want ) && performance.now() - t0 < 15000 ) await nextFrame(); };
        // until no model file is parsed and no bounds trees are built, and nothing moves
        const idle = async () => { const t0 = performance.now(); while ( ( viewer._learnBusy() || viewer.moving ) && performance.now() - t0 < 15000 ) await nextFrame(); };
        // a still frame drawn (a rest), then the sample it starts
        const rest = async () => { viewer.requestRender(); await nextFrame(); await nextFrame(); await sampled(); };
        const lag = { ms: 0 };
        const lagLoop = () => { if ( ! lag.ms ) return; const t0 = performance.now(); while ( performance.now() - t0 < lag.ms ); requestAnimationFrame( lagLoop ); };
        const lagOn = ( ms ) => { const was = lag.ms; lag.ms = ms; if ( ! was ) requestAnimationFrame( lagLoop ); };
        const r2 = ( x ) => + Number( x ).toFixed( 2 );
        const median = ( a ) => { const q = [ ...a ].sort( ( x, y ) => x - y ); return q.length ? q[ q.length >> 1 ] : NaN; };
        const A = out.learnRules = {};
        await untilRest( viewer );
        try {
          // (i) moving frames slower than a refresh are running when the trees are done: nothing
          //     is sampled and refresh does not change; the next rest learns the screen's
          await idle();
          fresh();
          const proto = Object.getPrototypeOf( viewer );
          // 40 ms of work per moving frame: 0.8 x the frame time (about 32 ms or more) is then above
          // every level the empty frames come on under load (6, 12, 18 ms), so a late refresh
          // learned from two samples that agree still passes, and one learned from moving frames fails
          viewer.renderNow = function () { const t0 = performance.now(); while ( performance.now() - t0 < 40 ); return proto.renderNow.call( this ); };
          let chain = true, last = 0;
          const gaps = [];
          const drive = ( ts ) => { if ( ! chain ) return; if ( last ) gaps.push( ts - last ); last = ts; viewer.requestRender( true ); requestAnimationFrame( drive ); };
          requestAnimationFrame( drive );
          for ( let i = 0; i < 6; i ++ ) await nextFrame();
          const r0 = fmN().refresh;
          viewer._learnOnce( 'trees' );
          for ( let i = 0; i < 20; i ++ ) await nextFrame();
          const during = { learned: fmN().learned, refresh: r2( fmN().refresh ), started: L().started, frameMs: r2( median( gaps ) ) };
          chain = false;
          delete viewer.renderNow;
          await untilRest( viewer );
          await sampled();
          const given1 = await learnAgain( sampled );
          A.i = { r0: r2( r0 ), during, after: { learned: fmN().learned, refresh: r2( fmN().refresh ), started: L().started, done: L().done, want: L().want },
            busy: { parsing: viewer._parsing, trees: viewer._treesBuilding, kept: !! viewer._keptTrees, moving: viewer.moving }, fresh: given1.length, given: given1 };
          check( 'learn (i): moving frames when the trees are done: nothing learned until the next rest, then the screen\'s refresh', ! during.learned && during.refresh === r2( r0 ) && during.started === 0
            && A.i.after.learned && A.i.after.done >= 2 && fmN().refresh < 0.8 * during.frameMs, budgetsSaid( given1 ) + JSON.stringify( A.i ) );

          // (ii) is in case 15 (made-up frame times)

          // (iii) a refused sample (median over 50 ms) is followed by others from the next rest on
          //      (two of them must agree: the second comes by the one-off timer)
          await idle();
          fresh();
          lagOn( 60 );
          viewer._learnOnce( 'trees' );
          for ( let i = 0; i < 300 && ! L().done; i ++ ) await nextFrame(); // the first sample only
          lagOn( 0 );
          const w1 = { learned: fmN().learned, done: L().done, last: r2( L().last ) };
          await nextFrame();
          await rest();
          const given3 = await learnAgain( sampled );
          // done counts the refused sample too, over all budgets (a fresh budget starts after four
          // completed samples); the last budget learned from two samples that agree
          const all3 = L().done + given3.reduce( ( s, g ) => s + g.done, 0 );
          const w2 = { learned: fmN().learned, done: L().done, refresh: r2( fmN().refresh ), doneAll: all3 };
          A.iii = { w1, w2, fresh: given3.length, given: given3 };
          check( 'learn (iii): a refused sample is followed by others at the next rest', ! w1.learned && w1.done === 1 && w1.last > 50 && w2.learned && all3 >= 3 && w2.done >= 2 && w2.refresh < 50,
            budgetsSaid( given3 ) + JSON.stringify( A.iii ) );

          // (iv) after 4 completed samples a rest starts no further sample
          await idle();
          fresh();
          viewer._learnOnce( 'trees' );
          await nextFrame();
          await sampled();
          for ( let k = 0; k < 4; k ++ ) await rest();
          A.iv = { started: L().started, done: L().done, sampling: L().sampling };
          check( 'learn (iv): after 4 completed samples a rest starts no further sample', A.iv.started === 4 && A.iv.done === 4 && ! A.iv.sampling, JSON.stringify( A.iv ) );

          // (v) the learning leaves no animation frame, timer or interval behind (counted from the
          //     arming to 2.5 s after a value was learned): eight frames per completed sample and
          //     one timer after each completed sample that left nothing learned
          await idle();
          fresh();
          const raf0 = window.requestAnimationFrame, st0 = window.setTimeout, si0 = window.setInterval;
          const n = { raf: 0, timeout: 0, interval: 0 };
          const pause = ( ms ) => new Promise( ( r ) => st0.call( window, r, ms ) );
          window.requestAnimationFrame = ( f ) => { n.raf ++; return raf0.call( window, f ); };
          window.setTimeout = ( ...x ) => { n.timeout ++; return st0.apply( window, x ); };
          window.setInterval = ( ...x ) => { n.interval ++; return si0.apply( window, x ); };
          let given5 = [];
          try {
            viewer._learnOnce( 'trees' );
            const settled = async () => { for ( let i = 0; i < 240 && ( L().sampling || L().want ); i ++ ) await pause( 50 ); };
            await settled();
            given5 = await learnAgain( settled );
            await pause( 2500 );
          } finally { window.requestAnimationFrame = raf0; window.setTimeout = st0; window.setInterval = si0; }
          // counted over all budgets: a used-up budget ends its fourth sample without a timer, and a
          // fresh one is started without a frame drawn or a timer
          const all5 = L().done + given5.reduce( ( s, g ) => s + g.done, 0 );
          A.v = { ...n, learned: fmN().learned, done: L().done, started: L().started, thrown: L().thrown || 0, timer: !! L().timer, doneAll: all5, fresh: given5.length, given: given5 };
          check( 'learn (v): the learning leaves no animation frame, timer or interval behind (two samples, one timer between them)', fmN().learned && L().done >= 2 && ! A.v.thrown
            && n.raf === 8 * all5 && n.timeout === all5 - 1 - given5.length && n.interval === 0 && L().started === L().done && given5.every( ( g ) => g.started === g.done ) && ! A.v.timer,
            budgetsSaid( given5 ) + JSON.stringify( A.v ) );

          // (vi) a sample is thrown away when a frame is drawn, or a movement starts, while it is
          //     taken. It is the last one allowed (started at 11), so nothing is learned at all: after
          //     a movement nothing starts any more; a still frame's throw is not counted, and the one
          //     sample that starts again is only a candidate. The frame or the movement is asked for one animation
          //     frame after the sample's start; a movement must throw the sample away at its next
          //     step, before the movement's first frame is drawn.
          A.vi = {};
          for ( const kind of [ 'drawn', 'moving' ] ) {
            await idle();
            fresh();
            L().started = 11;
            let thrown = 0, thrownAt = -1;
            Object.defineProperty( L(), 'thrown', { configurable: true, enumerable: true, get: () => thrown, set: ( v ) => { thrown = v; thrownAt = viewer.frameCount; } } );
            const f0 = viewer.frameCount;
            viewer._learnOnce( 'trees' );
            const began = L().sampling;
            await new Promise( ( r ) => requestAnimationFrame( () => { viewer.requestRender( kind === 'moving' ); r(); } ) );
            await idle();
            for ( let i = 0; i < 12; i ++ ) await nextFrame();
            for ( let i = 0; i < 120 && L().sampling; i ++ ) await nextFrame();
            const R = A.vi[ kind ] = { began, thrown, drawnBeforeThrow: thrownAt - f0, done: L().done, started: L().started, sampling: L().sampling, learned: fmN().learned, refresh: r2( fmN().refresh ), refresh0: r2( new FpsMeter( () => {} ).refresh ),
              cand: L().cand == null ? null : r2( L().cand ), timer: !! L().timer };
            // a still frame: the throw is not counted, so a new sample (the last one allowed) starts
            // at once and completes; one sample is only the candidate, nothing is learned. A
            // movement: the throw is counted, the limit is reached, nothing starts after it.
            const after = kind === 'drawn' ? R.done === 1 && R.cand != null : R.done === 0 && R.cand === null;
            check( 'learn (vi): a sample is thrown away when ' + ( kind === 'drawn' ? 'a frame is drawn' : 'a movement starts (before its first frame)' ) + ' while it is taken; nothing is learned from it',
              R.began && R.thrown === 1 && after && R.started === 12 && ! R.sampling && ! R.timer && ! R.learned && R.refresh === R.refresh0 && ( kind === 'drawn' || R.drawnBeforeThrow === 0 ), JSON.stringify( R ) );
          }
        } finally {
          lag.ms = 0;
          delete viewer.renderNow;
          clearTimeout( viewer._learn.timer );
          viewer.fpsMeter = meter0; viewer._learnFrom = from0; viewer._learn = learn0;
        }
        await untilRest( viewer );
      }

      // 15. the sampler driven with made-up animation-frame times: its own frame requests are held
      //     and run by hand (synchronously, so nothing else can come between); a frame the viewer
      //     itself asks for goes to the browser as usual. A fresh meter and learning state for
      //     each case, both put back afterwards; the one-off timer of a case is cleared, and its
      //     firing is the viewer's own wake-up called by hand.
      {
        await untilRest( viewer );
        const meter0 = viewer.fpsMeter, from0 = viewer._learnFrom, learn0 = viewer._learn, raf0 = window.requestAnimationFrame;
        const r2 = ( x ) => x == null ? null : + Number( x ).toFixed( 2 );
        let q = [], tf = 1000;
        const L = () => viewer._learn;
        const fresh = () => { clearTimeout( L().timer ); viewer.fpsMeter = new FpsMeter( () => {} ); viewer._learnFrom = null; viewer._learn = { started: 0, done: 0, want: false, sampling: false, cand: null, timer: 0 }; q = []; };
        // n made-up frames dt ms apart: every request of the sampler made so far runs at each
        const frames = ( n, dt ) => { for ( let i = 0; i < n; i ++ ) { tf += dt; const cbs = q; q = []; for ( const f of cbs ) f( tf ); } };
        const st = () => { const l = L(), m = viewer.fpsMeter; return { learned: m.learned, refresh: r2( m.refresh ), cand: r2( l.cand ), timer: !! l.timer, sampling: l.sampling, want: l.want,
          started: l.started, done: l.done, thrown: l.thrown || 0, last: r2( l.last ), queued: q.length }; };
        const arm = () => viewer._learnOnce( 'trees' );
        const A = out.learnMade = {};
        const busy0 = viewer._parsing, moving0 = viewer._moving;
        window.requestAnimationFrame = ( f ) => { if ( f === viewer._frame ) return raf0.call( window, f ); q.push( f ); return 0; };
        // the next sample: by the one-off timer when one waits (its firing, by hand), else by a
        // frame drawn at rest
        const next = () => { const l = L(); if ( l.timer ) { clearTimeout( l.timer ); viewer._learnWake( l ); } else viewer._learnAtRest(); };
        // samples one after another, each of eight frames ms apart; the state after each
        const seqOf = ( ...ms ) => { fresh(); arm(); return ms.map( ( x, i ) => { if ( i ) next(); frames( 8, x ); return st(); } ); };
        try {
          // rules 1 and 4: one sample is not believed; it is the candidate, the refresh stays at
          // 16.7, one timer waits and no sample runs (none starts right after a completed one);
          // a second that agrees is learned, and no timer is left
          {
            fresh(); arm(); frames( 8, 33.3 );
            const s1 = st();
            next();
            const s1b = st();
            frames( 8, 33.3 );
            A.one = { s1, s1b, s2: st() };
            check( 'learn A1: one sample of 33.3 is not believed (refresh 16.7, candidate 33.3, one timer, no sample running); a second 33.3 is learned, no timer left',
              ! s1.learned && s1.refresh === 16.67 && s1.cand === 33.3 && s1.timer && ! s1.sampling && s1.queued === 0 && s1.done === 1
              && s1b.sampling && ! s1b.timer && A.one.s2.learned && A.one.s2.refresh === 33.3 && ! A.one.s2.timer && A.one.s2.cand === null, JSON.stringify( A.one ) );
          }
          // rule 2: two samples that agree within 10 % (the shorter of the two is learned); one that
          // does not agree leaves nothing learned and the candidate is the shortest so far
          {
            const a = seqOf( 33.3, 16.7, 16.7 ), b = seqOf( 12.2, 6.1, 6.1 ), c = seqOf( 6.1, 12.2, 6.2 ), d = seqOf( 17.0, 16.7 );
            A.agree = { a, b, c, d };
            check( 'learn A1: 33.3 then 16.7 learns nothing (candidate 16.7); a second 16.7 is learned', ! a[ 1 ].learned && a[ 1 ].cand === 16.7 && a[ 1 ].timer && a[ 2 ].learned && a[ 2 ].refresh === 16.7, JSON.stringify( a ) );
            check( 'learn A1: 12.2, 6.1, 6.1 learns 6.1 at the third', ! b[ 1 ].learned && b[ 2 ].learned && b[ 2 ].refresh === 6.1, JSON.stringify( b ) );
            check( 'learn A1: 6.1, 12.2, 6.2 learns 6.1 at the third (the candidate is the shortest so far)', ! c[ 1 ].learned && c[ 1 ].cand === 6.1 && c[ 2 ].learned && c[ 2 ].refresh === 6.1, JSON.stringify( c ) );
            check( 'learn A1: 17.0 then 16.7 (whole-millisecond clocks) learns 16.7', d[ 1 ].learned && d[ 1 ].refresh === 16.7, JSON.stringify( d ) );
          }
          // (ii), rule 3: once a value is learned a longer sample changes nothing and a shorter one
          // is taken at once (one sample is enough)
          {
            const e = seqOf( 16.7, 16.7, 33.3, 8.33 );
            A.ii = e;
            check( 'learn (ii): after a value is learned a longer sample changes nothing, a shorter one is taken at once', e[ 1 ].learned && e[ 1 ].refresh === 16.7
              && e[ 2 ].refresh === 16.7 && e[ 2 ].last === 33.3 && ! e[ 2 ].timer && e[ 3 ].refresh === 8.33 && ! e[ 3 ].timer && e[ 3 ].done === 4, JSON.stringify( e ) );
          }
          // rule 4: the timer starts nothing while the model moves; the next rest does; a sample
          // that starts clears the timer
          {
            fresh(); arm(); frames( 8, 33.3 );
            const t1 = st(), h = L().timer;
            viewer._moving = true;
            clearTimeout( h ); viewer._learnWake( L() ); // the timer fires while the model moves
            const t2 = st();
            viewer._moving = moving0;
            viewer._learnAtRest();
            const t3 = st();
            fresh(); arm(); frames( 8, 33.3 );
            const h2 = L().timer, ct0 = window.clearTimeout, cleared = [];
            window.clearTimeout = ( x ) => { cleared.push( x ); return ct0.call( window, x ); };
            try { viewer._learnAtRest(); } finally { window.clearTimeout = ct0; }
            const t4 = st();
            A.timer = { t1, t2, t3, t4, clearedOwn: cleared.includes( h2 ) };
            check( 'learn A1: the timer starts nothing while the model moves, the next rest does; a sample that starts clears the timer',
              t1.timer && ! t2.sampling && ! t2.timer && t2.want && t2.started === 1 && t3.sampling && t3.started === 2 && ! t3.timer
              && !! h2 && t4.sampling && ! t4.timer && A.timer.clearedOwn, JSON.stringify( A.timer ) );
          }
          // the limits: four completed samples that never agree leave nothing learned, no timer and
          // nothing owed; a rest then starts nothing
          {
            const g = seqOf( 6, 12, 24, 48 );
            viewer._learnAtRest();
            A.limits = { g, after: st() };
            check( 'learn A1: four samples that never agree: nothing learned, no timer left, a rest starts nothing',
              ! g[ 3 ].learned && g[ 3 ].done === 4 && ! g[ 3 ].timer && ! g[ 3 ].want && ! A.limits.after.sampling && A.limits.after.started === 4, JSON.stringify( A.limits ) );
          }
          // (a) a still frame drawn during a sample: thrown, not counted; a new sample starts at
          //     once and completes
          fresh(); arm(); frames( 3, 20 ); viewer.frameCount ++; frames( 1, 20 );
          const a1 = st();
          frames( 8, 6.1 );
          A.a = { a1, a2: st() };
          check( 'learn (a): a still frame drawn during a sample throws it away without counting it; a new one starts at once and completes',
            a1.thrown === 1 && a1.started === 1 && a1.sampling && A.a.a2.done === 1 && A.a.a2.last === 6.1, JSON.stringify( A.a ) );
          // (b) a moving frame drawn during a sample: thrown and counted, nothing taken from it;
          //     the next sample starts at the rest after the movement
          fresh(); arm(); frames( 3, 20 ); viewer._moving = true; viewer.frameCount ++; frames( 1, 20 );
          const b1 = st();
          frames( 8, 6.1 );
          const b2 = st();
          viewer._moving = moving0;
          viewer._learnAtRest(); // what a frame drawn at rest does
          const b3 = st();
          frames( 8, 6.1 );
          A.b = { b1, b2, b3, b4: st() };
          check( 'learn (b): a moving frame during a sample throws it away and counts it; the next sample starts at the rest after the movement',
            b1.thrown === 1 && b1.started === 1 && ! b1.sampling && b1.want && b2.queued === 0 && b2.done === 0 && b3.sampling && b3.started === 2
            && A.b.b4.done === 1 && A.b.b4.last === 6.1, JSON.stringify( A.b ) );
          // (c) busy work that begins during a sample: thrown and counted; (d) while it runs no
          //     sample starts; after it a new sample starts and completes
          fresh(); arm(); frames( 3, 20 ); viewer._parsing ++; frames( 1, 20 );
          const c1 = st();
          viewer._learnAtRest();
          frames( 8, 6.1 );
          const d1 = st();
          viewer._parsing --;
          viewer._learnTry();
          const c2 = st();
          frames( 8, 6.1 );
          A.c = { c1, d1, c2, c3: st() };
          check( 'learn (c): busy work that begins during a sample throws it away and counts it; after the work a new sample starts and completes',
            c1.thrown === 1 && c1.started === 1 && ! c1.sampling && c2.sampling && c2.started === 2 && A.c.c3.done === 1 && A.c.c3.last === 6.1, JSON.stringify( A.c ) );
          check( 'learn (d): while busy work runs no sample starts', ! d1.sampling && d1.started === 1 && d1.done === 0 && d1.queued === 0, JSON.stringify( A.c ) );
        } finally {
          window.requestAnimationFrame = raf0;
          viewer._parsing = busy0; viewer._moving = moving0;
          clearTimeout( L().timer );
          viewer.fpsMeter = meter0; viewer._learnFrom = from0; viewer._learn = learn0;
        }
        // a window whose size changes at every frame for 50 frames while a sample is owed (each
        // change draws a still frame): the refresh is still learned afterwards
        {
          const c = viewer.canvas, w0 = c.style.width;
          clearTimeout( L().timer ); viewer.fpsMeter = new FpsMeter( () => {} ); viewer._learnFrom = null; viewer._learn = { started: 0, done: 0, want: false, sampling: false, cand: null, timer: 0 };
          const f0 = viewer.frameCount;
          try {
            viewer._learnOnce( 'trees' );
            const W = c.clientWidth;
            for ( let i = 0; i < 50; i ++ ) { c.style.width = ( W - 2 - ( i % 7 ) ) + 'px'; await nextFrame(); }
            c.style.width = w0;
            const learnt = async () => { const t0 = performance.now(); while ( ! viewer.fpsMeter.learned && performance.now() - t0 < 8000 ) await wait( 100 ); };
            await learnt();
            // the state just before a fresh budget is kept in `given` (started and thrown of the
            // still frames are read there)
            const givenR = await learnAgain( learnt );
            const R = A.resize = { learned: viewer.fpsMeter.learned, refresh: r2( viewer.fpsMeter.refresh ), drawn: viewer.frameCount - f0, ...L(), timer: !! L().timer, fresh: givenR.length, given: givenR };
            check( 'learn: a window resized at every frame for 50 frames: the refresh is still learned afterwards', R.learned && R.refresh > 3 && R.refresh < 50, budgetsSaid( givenR ) + JSON.stringify( R ) );
          } finally {
            c.style.width = w0;
            clearTimeout( L().timer );
            viewer.fpsMeter = meter0; viewer._learnFrom = from0; viewer._learn = learn0;
            viewer.resize(); viewer.requestRender();
          }
        }
        await untilRest( viewer );
      }

      // the label on the page follows the viewer's reports (put back afterwards through the same path)
      const el = document.getElementById( 'fps' );
      check( 'fps label on the page', !! el );
      if ( el && ! el.hidden ) {
        viewer.emit( 'fps', { fps: 47.6, live: true } );
        const shown = el.textContent, lit = el.classList.contains( 'live' );
        viewer.emit( 'fps', { fps: 47.6, live: false } );
        check( 'fps label shows the report', shown === '48 fps' && lit && ! el.classList.contains( 'live' ), asc( shown ) );
        viewer.emit( 'fps', { fps: viewer.fpsMeter.value, live: viewer.fpsMeter.live } );
      }

      // real frames: an animated turn must be measured and leave the meter at rest (on a host that
      // stalls animation frames, or draws too few of them, nothing is measured, which is fine)
      const fm = viewer.fpsMeter;
      let reports = 0, lastFresh = null;
      viewer.on( 'fps', ( e ) => { reports ++; if ( e.fresh ) lastFresh = e; } );
      let stalls = viewer.rafStalls || 0, frames = viewer.frameCount;
      reports = 0;
      viewer.view( 'left', 400 );
      for ( let i = 0; i < 60 && viewer.tween; i ++ ) await wait( 50 );
      await wait( 450 ); // the sharp frame ends the movement
      const turnReports = reports;
      const turnFrames = viewer.frameCount - frames;
      check( 'fps meter measured a real turn', ( viewer.rafStalls || 0 ) > stalls || turnFrames < 10 || ( turnReports >= 1 && fm.value > 1 && fm.value < 1000 && fm.live === false && fm.n === 0 ),
        JSON.stringify( { reports: turnReports, frames: turnFrames, value: fm.value, live: fm.live, n: fm.n } ) );
      check( 'fps event carries the steady figure', ( viewer.rafStalls || 0 ) > stalls || turnFrames < 10 || ( !! lastFresh && lastFresh.steady > 0 && lastFresh.steady >= lastFresh.fps - 1e-9 ),
        JSON.stringify( lastFresh ) );
      // zoom by the mouse wheel has no glide: every frame is asked for by the next wheel event
      reports = 0;
      stalls = viewer.rafStalls || 0; frames = viewer.frameCount;
      {
        const cr = viewer.canvas.getBoundingClientRect();
        const cx = cr.left + cr.width / 2, cy = cr.top + cr.height / 2;
        for ( let i = 0; i < 70; i ++ ) {
          const dy = Math.floor( i / 10 ) % 2 ? 12 : - 12;
          viewer.canvas.dispatchEvent( new WheelEvent( 'wheel', { deltaY: dy, clientX: cx, clientY: cy, bubbles: true, cancelable: true } ) );
          await nextFrame();
        }
      }
      await wait( 450 );
      const wheelReports = reports, wheelFrames = viewer.frameCount - frames;
      check( 'fps meter measures wheel zoom', ( viewer.rafStalls || 0 ) > stalls || wheelFrames < 30 || wheelReports >= 1,
        JSON.stringify( { reports: wheelReports, frames: wheelFrames } ) );
      check( 'follow window within the refresh', fm.period >= 4 && fm.period <= 50 && fm.period <= fm.refresh, String( fm.period ) );
      viewer.view( 'home', 0 );
      await settle( viewer );
      const r1 = ( x ) => + Number( x ).toFixed( 1 );
      out.fps = { value: r1( fm.value ), live: fm.live, rafStalls: viewer.rafStalls || 0, reports: turnReports, wheelReports, period: r1( fm.period ), refresh: r1( fm.refresh ), learned: fm.learned };
    }

    // The glide after a drag lasts a fixed time, not a fixed number of frames: the viewer's own
    // frame driven with made-up frame times (the meter set aside, nothing left scheduled).
    {
      const c = viewer.controls, meter = viewer.fpsMeter;
      viewer.view( 'home', 0 );
      await untilRest( viewer );
      const pos0 = viewer.camera.position.clone(), tgt0 = c.target.clone();
      const theta = () => viewer._toFrame( viewer.camera.position.clone().sub( c.target ) ).theta;
      let ts = Math.max( viewer._frameAt, performance.now() ) + 1000;
      const unschedule = () => { cancelAnimationFrame( viewer._raf ); viewer._raf = 0; clearTimeout( viewer._rafGuard ); };
      const step = ( dt ) => { unschedule(); ts += dt; viewer._frame( ts ); unschedule(); };
      // the damping of one frame that follows a moving frame dt ms earlier
      const factorAt = ( dt ) => { viewer._wasMoving = true; viewer._frameAt = ts; step( dt ); return c.dampingFactor; };
      // a release that leaves 0.3 radian to glide (a brisk flick), from the same camera, frames dt ms apart
      const glide = ( dt ) => {
        viewer.camera.position.copy( pos0 ); c.target.copy( tgt0 ); viewer.camera.lookAt( tgt0 );
        c._sphericalDelta.set( 0, 0, 0 ); c._panOffset.set( 0, 0, 0 ); c.update();
        const th0 = theta();
        c._sphericalDelta.theta = 0.3;
        viewer._wasMoving = true; viewer._frameAt = ts;
        let n = 0, last = 0;
        for ( ; n < 3000 && viewer._wasMoving; n ++ ) { step( dt ); if ( viewer._wasMoving ) last = n + 1; }
        return { turn: Math.atan2( Math.sin( theta() - th0 ), Math.cos( theta() - th0 ) ), frames: n, restMs: last * dt + 150 };
      };
      viewer.fpsMeter = new FpsMeter( () => {} );
      let g;
      try {
        const f = { at16: factorAt( 16.7 ), at6: factorAt( 6.06 ), at33: factorAt( 33.3 ), at1000: factorAt( 1000 ) };
        g = out.glide = { factor: f, g6: glide( 6 ), g16: glide( 16.7 ), g100: glide( 100 ) };
        // a rest (the glide has ended), then the first moving frame half a second later
        c._sphericalDelta.theta = 0.1;
        step( 500 );
        f.afterRest = c.dampingFactor;
        for ( let i = 0; i < 3000 && viewer._wasMoving; i ++ ) step( 16.7 );
        // a flick: where the turn ends is known at its release (viewer._endDir), whatever the frames take; the last pixels
        // are covered in a fixed time, nothing is left of the turn, and nothing moves after it
        const px = 2 * Math.PI / c.domElement.clientHeight, away = ( a, b ) => Math.acos( Math.min( 1, a[ 0 ] * b[ 0 ] + a[ 1 ] * b[ 1 ] + a[ 2 ] * b[ 2 ] ) );
        g.ends = [ [ 16.7, 1.2, 0.3 ], [ 33.3, - 2.2, - 0.4 ], [ 100, 0.6, 0.2 ] ].map( ( [ dt, l, u ] ) => {
          viewer.camera.position.copy( pos0 ); c.target.copy( tgt0 ); viewer.camera.lookAt( tgt0 );
          c._sphericalDelta.set( 0, 0, 0 ); c.update();
          c._sphericalDelta.theta = 0.1;
          viewer._glide = { l: l * px, u: u * px, px: 0, py: 0, z: 0 };
          viewer._wasMoving = true; viewer._frameAt = ts; viewer._gapMs = dt;
          const want = viewer._endDir();
          let n = 0, slow = 0;
          for ( ; n < 3000 && ( viewer._glide || c._sphericalDelta.theta || c._sphericalDelta.phi ); n ++ ) { step( dt ); if ( ! viewer._glide ) slow ++; }
          const end = viewer._eyeDir(), seen = viewer._gliding;
          for ( let i = 0; i < 4; i ++ ) step( 150 );
          return { dt, off: + away( want, end ).toFixed( 4 ), endMs: Math.round( slow * dt ), seen, later: + away( end, viewer._eyeDir() ).toFixed( 6 ) };
        } );
        for ( const k in f ) f[ k ] = + f[ k ].toFixed( 4 );
        for ( const k of [ 'g6', 'g16', 'g100' ] ) g[ k ].turn = + g[ k ].turn.toFixed( 4 );
      } finally {
        viewer.fpsMeter = meter;
        viewer.camera.position.copy( pos0 ); c.target.copy( tgt0 ); viewer.camera.lookAt( tgt0 );
        c._sphericalDelta.set( 0, 0, 0 ); c.update();
        viewer._wasMoving = false;
        viewer.requestRender();
      }
      const f = g.factor, turns = [ g.g6.turn, g.g16.turn, g.g100.turn ];
      check( 'glide: damping 0.14 at 16.7 ms, about 0.053 at 6.06 ms, about 0.26 at 33.3 ms', Math.abs( f.at16 - 0.14 ) < 1e-4 && Math.abs( f.at6 - 0.053 ) < 0.002 && Math.abs( f.at33 - 0.26 ) < 0.003, JSON.stringify( g ) );
      check( 'glide: the first moving frame after a rest is damped as at 60 frames a second', Math.abs( f.afterRest - 0.14 ) < 1e-4, JSON.stringify( g ) );
      // a frame after a long gap (a hidden page, a stall) counts as 250 ms at most
      check( 'glide: a frame 1000 ms after the one before is damped as one of 250 ms', Math.abs( f.at1000 - ( 1 - Math.pow( 0.86, 250 / 16.7 ) ) ) < 1e-4, JSON.stringify( g ) );
      check( 'glide: the same release turns as far at 6, 16.7 and 100 ms frames (within 5 %)', turns.every( ( x ) => Math.abs( x ) > 0.2 ) && Math.max( ...turns.map( Math.abs ) ) <= 1.05 * Math.min( ...turns.map( Math.abs ) ), JSON.stringify( g ) );
      check( 'glide: with 100 ms frames the page is at rest within 1.5 s of the release', g.g100.restMs <= 1500, JSON.stringify( g ) );
      check( 'glide: the end of a flick\'s turn is known at its release, and the view stops there at once and for good', g.ends.length === 3 && g.ends.every( ( x ) => x.off < 0.02 && x.endMs <= 600 && ! x.seen && x.later < 1e-4 ), JSON.stringify( g.ends ) );
      await untilRest( viewer );
    }

    stage( 'detail' );
    // automatic detail: the governor on its own (simulated devices and corners), then wired into
    // the page with synthetic frame-rate windows
    {
      const $ = ( id ) => document.getElementById( id );
      const D = app.detail;
      // the self-test stores nothing: the stored state of the governor is the same at the end of
      // this stage, and nothing writes its key meanwhile
      const DKEY = 'skull.detail', setItem0 = Storage.prototype.setItem;
      const storedNow = () => { try { return localStorage.getItem( DKEY ); } catch ( e ) { return 'unreadable'; } };
      const stored0 = storedNow();
      let dWrites = 0;
      Storage.prototype.setItem = function ( k, v ) { if ( k === DKEY ) dWrites ++; return setItem0.call( this, k, v ); };
      let nCases = 0;
      // the noisy devices (cases 11 and 12) with a tenth of their seeds, to stay quick; the case
      // page runs them all
      const figures = {};
      runDetailCases( { DetailGovernor, LEVELS, SCALES }, ( name, pass, detail ) => { nCases ++; check( 'detail ' + name, pass, asc( detail || '' ).slice( 0, 600 ) ); },
        { noise: 0.1, figures: ( name, v ) => { figures[ name ] = v; } } );
      out.detail = { cases: nCases, figures };
      const win = ( fps ) => viewer.emit( 'fps', { fps, live: true, fresh: true, ms: 500, n: 10 } );
      const snap = () => JSON.stringify( D.governor.snapshot() );
      // pinned (level= in the address, the self-test, or setAuto( false )): windows change nothing
      const pinnedCase = ( tag ) => {
        const before = { level: viewer.level, scale: viewer.moveScale, gov: snap() };
        for ( let i = 0; i < 8; i ++ ) win( 15 );
        const after = { level: viewer.level, scale: viewer.moveScale, gov: snap() };
        out.detail[ 'pinned_' + tag ] = { auto: D.auto, before: { level: before.level, scale: before.scale }, after: { level: after.level, scale: after.scale } };
        check( 'detail: pinned (' + tag + '), slow windows change nothing', ! D.auto && JSON.stringify( before ) === JSON.stringify( after ) && viewer.moveScale === 1 && /pinned/.test( $( 'tri-count' ).textContent ), JSON.stringify( out.detail[ 'pinned_' + tag ] ) );
      };
      pinnedCase( new URLSearchParams( location.search ).has( 'level' ) ? 'level= in the address' : 'self-test' );
      if ( ! new URLSearchParams( location.search ).has( 'level' ) ) {
        viewer.reset( 0 );
        viewer.select( null );
        await settle( viewer );
        D.setAuto( true );
        const s0 = D.governor.snapshot();
        check( 'detail: auto on, governor at medium x1', D.auto && s0.L === 1 && s0.s === 2 && s0.mode === 'normal' && viewer.level === 'medium' && viewer.moveScale === 1 && /auto/.test( $( 'tri-count' ).textContent ),
          JSON.stringify( { s0, level: viewer.level, scale: viewer.moveScale, readout: asc( $( 'tri-count' ).textContent ) } ) );
        for ( let i = 0; i < 100 && ! viewer.treesReady; i ++ ) await wait( 50 );
        await wait( 900 ); // windows count only 800 ms after a level was shown
        // the first second and a half of movement after a level was put on screen is left out
        win( 20 ); win( 20 ); win( 20 );
        out.detail.settle = { evidenceMs: D.governor.snapshot().evidenceMs, scale: viewer.moveScale };
        check( 'detail: the first second and a half of movement after a level was shown is not judged', out.detail.settle.evidenceMs === 0 && viewer.moveScale === 1, JSON.stringify( out.detail.settle ) );
        // slow windows: the moving picture goes to 0.75 after 3 s of evidence; no faster there
        // for 3 s: to 0.6; still no faster: back to 1 (the picture size does not help this
        // device); nothing but the mark is noted for saving
        const run = ( fps, n ) => { const got = []; for ( let i = 0; i < n; i ++ ) { win( fps ); got.push( viewer.moveScale ); } return got; };
        const scales = run( 20, 18 );
        out.detail.scales = scales;
        out.detail.saved1 = D.saved;
        check( 'detail: slow windows: moving picture 0.75 after 3 s, then 0.6, then back to 1', scales.join() === '1,1,1,1,1,0.75,0.75,0.75,0.75,0.75,0.75,0.6,0.6,0.6,0.6,0.6,0.6,1'
          && !! D.governor.snapshot( performance.now() ).marks.useless.scale?.active && D.saved === '{"v":2,"L":1,"s":2,"h":{},"u":[1,0]}', JSON.stringify( [ scales, D.saved ] ) );
        // a real gain: twice as fast at 0.75; the control windows back at 1 are slow again: the
        // reduction is confirmed and kept, and the state is noted as "v": 2
        D.restart( null );
        // the same windows one by one: the noted state changes only while the governor's mode is 'normal'
        const saves = [], g1 = [], g2 = [], g3 = [];
        for ( const [ fps, into ] of [ [ 20, g1 ], [ 40, g2 ], [ 20, g3 ] ] ) {
          for ( let i = 0; i < 6; i ++ ) {
            const was = D.saved;
            into.push( ...run( fps, 1 ) );
            saves.push( [ D.governor.snapshot().mode, D.saved !== was ] );
          }
        }
        const sg = D.governor.snapshot();
        out.detail.gain = { g1, g2, g3, mode: sg.mode, saved: D.saved, saves: saves.map( ( [ m, c ] ) => m + ( c ? '*' : '' ) ).join() };
        check( 'detail: the state is noted for saving only while the governor is in mode normal (gain sequence)', saves.some( ( [ , c ] ) => c ) && saves.every( ( [ m, c ] ) => ! c || m === 'normal' )
          && saves.some( ( [ m ] ) => m !== 'normal' ), out.detail.gain.saves );
        check( 'detail: a gain confirmed by its control: 0.75, back to 1 for the control, then 0.75 kept and noted as v 2',
          g1.join() === '1,1,1,1,1,0.75' && g2.join() === '0.75,0.75,0.75,0.75,0.75,1' && g3.join() === '1,1,1,1,1,0.75' && viewer.moveScale === 0.75 && sg.mode === 'normal'
          && D.saved === '{"v":2,"L":1,"s":1,"h":{},"u":[0,0]}', JSON.stringify( out.detail.gain ) );
        // a short slow spell: the windows at 0.75 are fast, and so are the control windows at 1:
        // the gain was not real (a fast reduced state counts only while the control is still
        // slow); the page stays at 1 and nothing but the mark is noted
        D.restart( null );
        const n1 = run( 20, 6 ), n2 = run( 60, 6 ), n3 = run( 60, 6 );
        const sn = D.governor.snapshot( performance.now() );
        out.detail.noGain = { n1, n2, n3, mode: sn.mode, saved: D.saved };
        check( 'detail: a control as fast as the reduction: not confirmed, stays at 1, only the mark noted',
          n1.join() === '1,1,1,1,1,0.75' && n2.join() === '0.75,0.75,0.75,0.75,0.75,1' && n3.join() === '1,1,1,1,1,1' && viewer.moveScale === 1 && sn.mode === 'normal'
          && sn.L === 1 && sn.s === 2 && !! sn.marks.useless.scale?.active && D.saved === '{"v":2,"L":1,"s":2,"h":{},"u":[1,0]}', JSON.stringify( out.detail.noGain ) );
        D.restart( null );
        // the first second and a half of every movement that follows a rest is left out: after the
        // picture came to rest, three windows of 500 ms do not reach the governor, the next one does
        {
          const evidence = () => D.governor.snapshot().evidenceMs;
          viewer.emit( 'rest' );
          const e0 = evidence();
          win( 20 ); win( 20 ); win( 20 );
          const e1 = evidence();
          win( 20 );
          const e2 = evidence();
          out.detail.afterRest = { e0, e1, e2 };
          check( 'detail: the first second and a half of movement after a rest does not reach the governor, the next window does', e0 === 0 && e1 === 0 && e2 === 500, JSON.stringify( out.detail.afterRest ) );
          D.restart( null );
          // the page comes back from being hidden (nothing was drawn meanwhile: a rest): after the
          // second of quiet, the settle time is left out again
          let rests = 0;
          const onRest = () => { rests ++; };
          viewer.on( 'rest', onRest );
          let hid = false;
          Object.defineProperty( document, 'hidden', { configurable: true, get: () => hid } );
          try {
            win( 20 ); // the settle of the last rest is used up: this one counts
            const h0 = evidence();
            hid = true; document.dispatchEvent( new Event( 'visibilitychange' ) );
            hid = false; document.dispatchEvent( new Event( 'visibilitychange' ) );
            await wait( 1100 );
            const h1 = evidence();
            win( 20 ); win( 20 ); win( 20 );
            const h2 = evidence();
            win( 20 );
            const h3 = evidence();
            out.detail.afterHidden = { h0, h1, h2, h3, rests };
            check( 'detail: back from hidden, the first second and a half of movement does not reach the governor', h0 === 500 && h1 === 500 && h2 === 500 && h3 === 1000 && rests === 0, JSON.stringify( out.detail.afterHidden ) );
          } finally {
            delete document.hidden;
            viewer.listeners.rest.splice( viewer.listeners.rest.indexOf( onRest ), 1 );
            D.restart( null );
          }
        }
        // "Only this" on a tooth asks for Full; with Full not in memory it is loaded in the
        // background (no progress bar, no message) and shown once loaded
        viewer.forget( 'full' );
        viewer.select( 'tooth_11' );
        await settle( viewer );
        $( 'btn-isolate' ).click();
        const at = viewer.level;
        let bar = false, notice = false, n = 0;
        for ( ; n < 300 && viewer.level !== 'full'; n ++ ) {
          bar = bar || ! $( 'progress' ).hidden;
          notice = notice || ! $( 'notice' ).hidden;
          await wait( 50 );
        }
        out.detail.only = { right: at, then: viewer.level, ms: n * 50, bar, notice };
        check( 'detail: "Only this" on a tooth shows Full once it is loaded (quietly)', at === 'medium' && viewer.level === 'full' && ! bar && ! notice, JSON.stringify( out.detail.only ) );
        await settle( viewer );
        // "Show all": the governed level again, at once
        $( 'btn-showall' ).click();
        out.detail.showAll = viewer.level;
        check( 'detail: "Show all" returns to the governed level', viewer.level === 'medium', String( viewer.level ) );
        await settle( viewer );
        // a level pinned (developer action) while the background load of the same level is still
        // busy waits for that load: one download of the file, and the level shown
        {
          const count = { full: 0 }, orig = viewer.download;
          viewer.forget( 'full' );
          viewer.download = function ( name, ...rest ) { if ( name in count ) count[ name ] ++; return orig.call( this, name, ...rest ); };
          try {
            viewer.select( 'tooth_11' );
            $( 'btn-isolate' ).click(); // Full is wanted and loaded in the background
            const started = count.full;
            await app.setLevel( 'full' );
            await settle( viewer );
            out.detail.pinWhileLoading = { started, downloads: count.full, level: viewer.level, auto: D.auto };
            check( 'detail: a level pinned while its background load is busy is downloaded once', started === 1 && count.full === 1 && viewer.level === 'full', JSON.stringify( out.detail.pinWhileLoading ) );
          } finally { delete viewer.download; }
          // back as the next cases expect: Medium, everything shown, automatic detail on
          await app.setLevel( 'medium' );
          $( 'btn-showall' ).click();
          D.setAuto( true );
          await settle( viewer );
        }
        viewer.select( null );
        D.setAuto( false );
        pinnedCase( 'setAuto( false )' );
        check( 'detail: setAuto( false ) leaves Medium, full moving picture', viewer.level === 'medium' && viewer.moveScale === 1 && ! D.auto, viewer.level + ' ' + viewer.moveScale );
        // saved states start the governor as a reload would (pinned now, so nothing is shown):
        // an old "v": 1 state, and a "v": 2 state with the counts of its marks (a bad piece left out)
        const v1 = D.restart( '{"v":1,"L":0,"s":1}' );
        const v2 = D.restart( '{"v":2,"L":2,"s":1,"h":{"2,2":2,"9,9":1},"u":[1,"a"]}' );
        const v2m = D.governor.snapshot( performance.now() );
        D.governor.shownChanged( performance.now() ); // the first call with a time arms the counts
        const v2a = D.governor.snapshot( performance.now() );
        const bad = D.restart( '{"v":2,"L":3,"s":1,"h":{"2,2":2}}' );
        out.detail.restart = { v1: v1.save, v2: v2.save, armed: v2a.marks, bad: bad.save };
        check( 'detail: a saved v 1 state and a saved state with marks start the governor; a bad L ignores the whole state',
          v1.L === 0 && v1.s === 1 && v1.mode === 'normal' && JSON.stringify( v1.save.heavy ) === '{}'
          && v2.L === 2 && v2.s === 1 && JSON.stringify( v2.save ) === '{"L":2,"s":1,"heavy":{"2,2":2},"useless":{"scale":1,"level":0}}'
          && JSON.stringify( v2m.marks.heavy ) === '{}' && v2a.marks.heavy[ '2,2' ]?.n === 2 && v2a.marks.heavy[ '2,2' ].active && v2a.marks.useless.scale?.n === 1 && v2a.marks.useless.scale.active
          && bad.L === 1 && bad.s === 2 && JSON.stringify( bad.save.heavy ) === '{}' && viewer.level === 'medium' && viewer.moveScale === 1,
          JSON.stringify( out.detail.restart ) );
        D.restart( null );
      }
      Storage.prototype.setItem = setItem0;
      out.detail.storage = { writes: dWrites, same: storedNow() === stored0 };
      check( 'detail: the self-test writes nothing to the stored state of the governor', dWrites === 0 && out.detail.storage.same, JSON.stringify( out.detail.storage ) );
      // the readout as the meter has it (the synthetic windows changed it)
      viewer.emit( 'fps', { fps: viewer.fpsMeter.value, live: viewer.fpsMeter.live } );
      viewer.view( 'home', 0 );
      await settle( viewer );
    }

    stage( 'guard' );
    // the crash guard: its rules with hand-made storage and clock, the inline script's first file
    // against main.js's, then wired into the page (the guard is off in the self-test; a test hook
    // switches it on for these cases only, and every storage key is put back afterwards)
    {
      const $ = ( id ) => document.getElementById( id );
      const Gd = app.detail.guard;
      const st0 = Gd.state();
      let riskKey = null;
      try { riskKey = sessionStorage.getItem( RISK_KEY ); } catch ( e ) { riskKey = 'unreadable'; }
      check( 'guard: off in the self-test (no marker written, nothing banned)', ! st0.on && st0.risk === null && riskKey === riskAtStart && ! st0.banned.length, JSON.stringify( { st0, riskKey, riskAtStart } ) );
      let nGuard = 0;
      runGuardCases( ( name, pass, detail ) => { nGuard ++; check( 'guard ' + name, pass, detail ); } );
      out.guard = { cases: nGuard };
      // rule 3, the first file: the inline script and main.js choose the same for every saved L
      // (none, 0, 1, 2), every set of banned levels and every set of proved levels, with level=
      // and in the self-test too
      {
        const now = Date.now(), names = [ 'low', 'medium', 'full' ], pick = S.guard?.pick, diff = [];
        let n = 0;
        for ( const L of [ null, 0, 1, 2 ] ) {
          for ( let mask = 0; mask < 8; mask ++ ) {
            for ( let pm = 0; pm < 8; pm ++ ) {
              const bad = {};
              names.forEach( ( k, i ) => { if ( mask & ( 1 << i ) ) bad[ k ] = { n: 1, until: now + 86400000 }; else if ( mask === 0 ) bad[ k ] = { n: 2, until: now - 1 }; } );
              const dt = L === null ? null : JSON.stringify( { v: 2, L, s: 2, h: {}, u: [ 0, 0 ] } );
              const gt = JSON.stringify( { v: 1, ok: names.filter( ( k, i ) => pm & ( 1 << i ) ), bad } );
              for ( const [ lq, stt ] of [ [ null, false ], [ 'full', false ], [ 'low', false ], [ null, true ] ] ) {
                n ++;
                const a = typeof pick === 'function' ? pick( lq, stt, dt, gt, now ) : 'no inline';
                const b = Gd.first( dt, gt, now, lq, stt );
                if ( a !== b ) diff.push( [ L, mask, pm, lq, stt, a, b ] );
              }
            }
          }
        }
        const until = now + 1e6;
        const spot = typeof pick === 'function' ? [
          pick( null, false, '{"v":2,"L":1,"s":2}', '{"v":1,"ok":[],"bad":{"medium":{"n":1,"until":' + until + '}}}', now ),
          pick( null, false, '{"v":1,"L":0,"s":2}', '{"v":1,"ok":[],"bad":{"low":{"n":1,"until":' + until + '}}}', now ),
          pick( null, false, null, '{"v":1,"ok":[],"bad":{"low":{"n":1,"until":' + until + '},"medium":{"n":1,"until":' + until + '},"full":{"n":3,"until":' + until + '}}}', now ),
          pick( 'full', false, null, '{"v":1,"ok":[],"bad":{"full":{"n":1,"until":' + until + '}}}', now ),
          pick( null, false, '{"v":1,"L":0,"s":2}', '{"v":1,"ok":["medium"],"bad":{"low":{"n":1,"until":' + until + '}}}', now ),
          pick( null, false, null, '{"v":1,"ok":["low","full"],"bad":{"medium":{"n":1,"until":' + until + '}}}', now ),
        ] : [];
        out.guard.firstFile = { combinations: n, differ: diff.slice( 0, 5 ), spot };
        check( 'guard: the inline script and main.js choose the same first model', n === 1024 && ! diff.length && spot.join() === 'low,,,full,medium,low', JSON.stringify( out.guard.firstFile ) );
      }
      // wired: real storage, the page's own events
      const keep = {};
      const keys = [ [ 'sessionStorage', RISK_KEY ], [ 'localStorage', GUARD_KEY ], [ 'sessionStorage', 'skull.running' ] ];
      for ( const [ s, k ] of keys ) keep[ s + k ] = window[ s ].getItem( k );
      const proveMs = Gd.proveMs;
      let hidden = false;
      Object.defineProperty( document, 'hidden', { configurable: true, get: () => hidden } );
      const risk = () => sessionStorage.getItem( RISK_KEY );
      const setHidden = ( h ) => { hidden = h; document.dispatchEvent( new Event( 'visibilitychange' ) ); };
      const w = {};
      try {
        sessionStorage.removeItem( RISK_KEY );
        localStorage.removeItem( GUARD_KEY );
        $( 'btn-showall' ).click();
        viewer.select( null );
        if ( viewer.level !== 'medium' ) await app.setLevel( 'medium' );
        await settle( viewer );
        Gd.test( true );
        w.onScreen = risk();
        setHidden( true ); w.hidden = risk();
        setHidden( false ); w.visible = risk();
        window.dispatchEvent( new PageTransitionEvent( 'pagehide', { persisted: true } ) ); w.pagehide = risk();
        window.dispatchEvent( new PageTransitionEvent( 'pageshow', { persisted: true } ) ); w.pageshow = risk();
        check( 'guard: a level not proved on screen sets the marker; hidden or left clears it; visible or back sets it again',
          w.onScreen === 'medium' && w.hidden === null && w.visible === 'medium' && w.pagehide === null && w.pageshow === 'medium', JSON.stringify( w ) );
        // a lost WebGL context draws nothing: no proving while it lasts, the marker stays; the
        // proving time starts again when it is back
        const lose = viewer.renderer.getContext().getExtension( 'WEBGL_lose_context' );
        if ( lose ) {
          const once = ( name ) => new Promise( ( r ) => canvas.addEventListener( name, r, { once: true } ) );
          const lost = once( 'webglcontextlost' ), restored = once( 'webglcontextrestored' );
          lose.loseContext();
          await Promise.race( [ lost, wait( 2000 ) ] );
          // a short proving time, started again (hidden and back) while the context is lost
          Gd.proveMs = 300;
          setHidden( true ); setHidden( false );
          await wait( 600 );
          w.ctxLost = { risk: risk(), ok: Gd.state().ok, proving: Gd.state().proving };
          lose.restoreContext();
          await Promise.race( [ restored, wait( 3000 ) ] );
          await wait( 30 );
          w.ctxBack = { risk: risk(), ok: Gd.state().ok, proving: Gd.state().proving };
          await wait( 600 );
          w.ctxProved = { risk: risk(), ok: Gd.state().ok };
          check( 'guard: while the WebGL context is lost nothing is proved and the marker stays; the proving starts again when it is back',
            w.ctxLost.risk === 'medium' && ! w.ctxLost.ok.includes( 'medium' ) && w.ctxLost.proving === null && w.ctxBack.risk === 'medium' && ! w.ctxBack.ok.includes( 'medium' )
            && w.ctxBack.proving === 'medium' && w.ctxProved.ok.includes( 'medium' ) && w.ctxProved.risk === null, JSON.stringify( { lost: w.ctxLost, back: w.ctxBack, proved: w.ctxProved } ) );
          // as before: Medium not proved, for the cases that follow
          Gd.proveMs = proveMs;
          localStorage.removeItem( GUARD_KEY );
          Gd.test( false ); Gd.test( true );
          await settle( viewer );
        }
        // a shortened proving time; becoming visible starts it again
        Gd.proveMs = 300;
        setHidden( true ); setHidden( false );
        await wait( 150 );
        w.early = { risk: risk(), ok: Gd.state().ok };
        await wait( 400 );
        w.proved = { risk: risk(), ok: Gd.state().ok, stored: localStorage.getItem( GUARD_KEY ), proving: Gd.state().proving };
        check( 'guard: on screen for the proving time, the level is proved and the marker cleared',
          w.early.risk === 'medium' && ! w.early.ok.includes( 'medium' ) && w.proved.risk === null && w.proved.ok.includes( 'medium' ) && JSON.parse( w.proved.stored || '{}' ).ok?.includes( 'medium' ) && w.proved.proving === null,
          JSON.stringify( { early: w.early, proved: w.proved } ) );
        // Full for one tooth only: at risk while on screen, never proved
        viewer.select( 'tooth_11' );
        viewer.isolate( 'tooth_11' );
        await app.setLevel( 'full' );
        await settle( viewer );
        w.tooth = { level: viewer.level, risk: risk(), proving: Gd.state().proving };
        await wait( 600 );
        w.tooth.after = { risk: risk(), ok: Gd.state().ok };
        check( 'guard: a level shown for one tooth only is at risk and not proved',
          w.tooth.level === 'full' && w.tooth.risk === 'full' && w.tooth.proving === null && w.tooth.after.risk === 'full' && ! w.tooth.after.ok.includes( 'full' ), JSON.stringify( w.tooth ) );
        // the whole model at Full: proved; Medium back on screen sets nothing (proved)
        $( 'btn-showall' ).click();
        await wait( 600 );
        await app.setLevel( 'medium' );
        w.full = { ok: Gd.state().ok, risk: risk() };
        check( 'guard: Full proved with the whole model shown; a proved level is not marked again',
          w.full.ok.includes( 'full' ) && w.full.ok.includes( 'medium' ) && w.full.risk === null, JSON.stringify( w.full ) );
      } finally {
        Gd.test( false );
        Gd.proveMs = proveMs;
        delete document.hidden;
        for ( const [ s, k ] of keys ) { if ( keep[ s + k ] === null ) window[ s ].removeItem( k ); else window[ s ].setItem( k, keep[ s + k ] ); }
        $( 'btn-showall' ).click();
        viewer.select( null );
        if ( viewer.level !== 'medium' ) await app.setLevel( 'medium' );
        await settle( viewer );
      }
      out.guard.wired = w;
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
    await sectionCases();
  } catch ( e ) {
    check( 'exception', false, ( e && e.stack ) ? String( e.stack ).slice( 0, 500 ) : String( e ) );
  }
  return finish();

  async function sectionCases() {
    await runSectionCases( app, hooks );
    // brief 06 B4: the region picker, the Region line, the layer buttons, the search in other regions
    await ( await import( './cases_regions.js' ) ).runCases( app, hooks );
    // 2026-12-15: disclaimers, hints, notices and the update banner follow the VI/EN switch, open or not
    await ( await import( './cases_language.js' ) ).runCases( app, hooks );
    for ( const url of app.section.caseModules || [] ) {
      const { runCases } = await import( url );
      await runCases( app, hooks );
    }
    // stage 3a: the notes' cases, in every section
    await ( await import( './notes_cases.js' ) ).runCases( app, hooks );
    // the Parts panel's own list, last: it opens cards and rows, which the cases above do not expect
    await runPartsCases( app, hooks );
    // the pivot (the page's default), last
    await pivotCases();
  }

  // The selected part is the camera's pivot: a selection (here by the viewer's own call, as a tap
  // on the model makes it) glides the view to centre on the part, a turn of the camera then keeps
  // the part where it stands on screen, a pick from the list centres too, and after the
  // deselection the pivot glides back to the middle of the model. Two parts far from the middle.
  async function pivotCases() {
    const v = viewer, f = {}, testing = v.testing;
    const pause = ( ms ) => new Promise( ( r ) => setTimeout( r, ms ) );
    try {
      v.testing = false;
      v.showAll(); v.select( null ); v.reset( 0 );
      v.pivotOnSelect = true;
      const mid = v.center.clone().applyMatrix4( v.root.matrixWorld );
      const far = manifest.parts.map( ( d ) => d.id ).filter( ( id ) => v.parts.get( id )?.mesh )
        .sort( ( a, b ) => v.partCenter( b ).distanceTo( mid ) - v.partCenter( a ).distanceTo( mid ) );
      const [ a, b ] = [ far[ 0 ], far.find( ( id ) => v.partCenter( id ).distanceTo( v.partCenter( far[ 0 ] ) ) > 0.05 ) || far[ 1 ] ];
      const gap = ( id ) => + ( v.controls.target.distanceTo( v.partCenter( id ) ) * 1000 ).toFixed( 3 );
      const at = ( id ) => { const q = v.partCenter( id ).project( v.camera ); return [ ( q.x + 1 ) * v.width / 2, ( 1 - q.y ) * v.height / 2 ]; };
      const settle = async () => { for ( let i = 0; i < 60; i ++ ) { await pause( 50 ); if ( ! v.tween && ! v._ap.anim && ! v._moving && ! v._restTimer ) break; } };
      f.ids = [ a, b ];
      f.startGap = gap( a );
      v.select( a ); await pause( 600 ); await settle();
      f.tap = gap( a );
      const dir0 = v.camera.position.clone().sub( v.controls.target ).normalize();
      const s0 = at( a );
      v.nudge( 0.6, 0.1 ); v.requestRender( true ); await pause( 600 ); await settle();
      const s1 = at( a );
      f.turn = { gap: gap( a ), moved: + Math.hypot( s1[ 0 ] - s0[ 0 ], s1[ 1 ] - s0[ 1 ] ).toFixed( 2 ), turned: + dir0.angleTo( v.camera.position.clone().sub( v.controls.target ).normalize() ).toFixed( 3 ) };
      app.pickFromList( b ); await pause( 600 ); await settle();
      f.list = gap( b );
      // a sideways move of hers (the controls' own events around a move of target and camera, as a
      // two-finger drag gives): the view stays where she put it, also once the drag is over
      {
        const c = v.controls, side = new THREE.Vector3( 0.03, 0.01, 0 );
        c.dispatchEvent( { type: 'start' } );
        c.target.add( side ); v.camera.position.add( side ); c.dispatchEvent( { type: 'change' } );
        c.dispatchEvent( { type: 'end' } );
        const moved = c.target.clone();
        v.requestRender( true ); await pause( 700 ); await settle();
        f.pan = { gap: gap( b ), kept: + ( c.target.distanceTo( moved ) * 1000 ).toFixed( 3 ) };
      }
      v.select( null ); await pause( 600 ); await settle();
      f.back = + ( v.controls.target.distanceTo( mid ) * 1000 ).toFixed( 3 );
      check( 'pivot: a selection centres the view on the part, a turn goes round it (it stays put on screen), a list pick centres too, a sideways move of hers stays where she put it, and after the deselection the pivot is back in the middle of the model',
        f.startGap > 5 && f.tap < 0.2 && f.turn.gap < 0.2 && f.turn.moved < 2 && f.turn.turned > 0.3 && f.list < 0.2 && f.pan.gap > 20 && f.pan.kept < 0.01 && f.back < 0.2, JSON.stringify( f ) );
    } finally {
      v.select( null ); v.reset( 0 );
      v.testing = testing;
    }
  }

  function finish() {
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
    viewer.spreadOnSelect = true;
    document.title = out.ok ? 'SELFTEST DONE' : 'SELFTEST FAIL';
    return out;
  }
}

// The crash guard's rules (js/guard.js) with hand-made storage, clock and timers: no browser
// storage is touched. check( name, pass, detail ).
function runGuardCases( check ) {
  const DAY = 86400000, T0 = 1.8e12;
  const store = ( init = {} ) => {
    const m = new Map( Object.entries( init ) );
    return { m, getItem: ( k ) => ( m.has( k ) ? m.get( k ) : null ), setItem: ( k, v ) => { m.set( k, String( v ) ); }, removeItem: ( k ) => { m.delete( k ); } };
  };
  const throwing = { getItem() { throw new Error( 'no storage' ); }, setItem() { throw new Error( 'no storage' ); }, removeItem() { throw new Error( 'no storage' ); } };
  // a world: storage, a clock and one-shot timers that run when the clock is moved on
  const world = ( { local = store(), session = store(), on = true } = {} ) => {
    const w = { local, session, now: T0, timers: [], seq: 0, warns: [], made: 0 };
    w.guard = new Guard( { on, local, session, now: () => w.now,
      setTimer: ( fn, ms ) => { w.made ++; const id = ++ w.seq; w.timers.push( { id, fn, at: w.now + ms } ); return id; },
      clearTimer: ( id ) => { w.timers = w.timers.filter( ( x ) => x.id !== id ); },
      warn: ( text ) => w.warns.push( text ) } );
    w.to = ( t ) => {
      for ( ;; ) {
        const due = w.timers.filter( ( x ) => x.at <= T0 + t ).sort( ( a, b ) => a.at - b.at )[ 0 ];
        if ( ! due ) break;
        w.timers = w.timers.filter( ( x ) => x !== due );
        w.now = due.at;
        due.fn();
      }
      w.now = T0 + t;
    };
    w.risk = () => session.m ? session.m.get( RISK_KEY ) ?? null : null;
    w.saved = () => ( local.m && local.m.has( GUARD_KEY ) ? JSON.parse( local.m.get( GUARD_KEY ) ) : null );
    return w;
  };
  const J = JSON.stringify;

  // 1. a first visit: the first model at risk while parsed and on screen, proved after 5 s in a row
  {
    const w = world();
    w.guard.start();
    w.guard.parsing( 'medium' );
    const a = w.risk();
    w.guard.screen( 'medium', 1, true );
    w.guard.parsed( 'medium' );
    const b = w.risk();
    w.to( 4999 );
    const c = { risk: w.risk(), ok: w.guard.state().ok.slice() };
    w.to( 5000 );
    const d = { risk: w.risk(), saved: w.saved(), timers: w.timers.length };
    check( '1 first visit: marked while parsed and shown, proved after 5 s, nothing left running', a === 'medium' && b === 'medium' && c.risk === 'medium' && ! c.ok.length
      && d.risk === null && J( d.saved ) === '{"v":1,"ok":["medium"],"bad":{}}' && d.timers === 0, J( { a, b, c, d } ) );
  }
  // 2. a parse names its level while it runs; then the parsed level, not shown, stays at risk 2 s
  // even when the level on screen is not proved either (a death right after a parse is the
  // parse's); then the level on screen
  {
    const w = world();
    w.guard.start();
    w.guard.screen( 'medium', 1, true );
    w.to( 1000 ); w.guard.parsing( 'full' ); const a = w.risk();
    w.to( 4000 ); w.guard.parsed( 'full' ); const b = w.risk();
    w.to( 5000 ); const c = w.risk(); // medium proved: Full's 2 s are not over
    w.to( 5999 ); const d = w.risk();
    w.to( 6000 ); const e = { risk: w.risk(), timers: w.timers.length, ok: w.guard.state().ok };
    w.to( 7000 ); w.guard.parsing( 'low' ); w.to( 7500 ); w.guard.parsed( 'low' ); const f = w.risk();
    w.to( 9500 ); const g = w.risk();
    check( '2 a parse, then the 2 s after it (before an unproved level on screen), then the screen', a === 'full' && b === 'full' && c === 'full' && d === 'full'
      && e.risk === null && e.timers === 0 && J( e.ok ) === '["medium"]' && f === 'low' && g === null, J( { a, b, c, d, e, f, g } ) );
  }
  // 3. hidden clears the marker and stops the proving; visible starts the 5 s again; pagehide
  // (visible false) the same
  {
    const w = world();
    w.guard.start();
    w.guard.screen( 'medium', 1, true );
    w.to( 3000 ); w.guard.screen( 'medium', 1, false ); const a = { risk: w.risk(), timers: w.timers.length };
    w.to( 4000 ); w.guard.screen( 'medium', 1, true ); const b = w.risk();
    w.to( 8999 ); const c = w.guard.state().ok.length;
    w.to( 9000 ); const d = { ok: w.guard.state().ok, risk: w.risk() };
    check( '3 hidden: marker cleared, proving stopped; visible again: the 5 s start again', a.risk === null && a.timers === 0 && b === 'medium' && c === 0 && J( d.ok ) === '["medium"]' && d.risk === null, J( { a, b, c, d } ) );
  }
  // 4. a level shown for a few parts is at risk and never proved; fewer than nine tenths shown stops
  // the proving; a level leaving the screen stops it too
  {
    const w = world();
    w.guard.start();
    w.guard.screen( 'full', 0.01, true );
    w.to( 60000 ); const a = { risk: w.risk(), ok: w.guard.state().ok.length, timers: w.timers.length };
    w.guard.screen( 'full', 1, true );
    w.to( 64000 ); w.guard.screen( 'full', 0.89, true ); const b = w.timers.length;
    w.to( 70000 ); const c = { risk: w.risk(), ok: w.guard.state().ok.length };
    w.guard.screen( 'full', 0.9, true );
    w.to( 72000 ); w.guard.screen( 'medium', 1, true ); const d = { risk: w.risk(), proving: w.guard.state().proving };
    w.to( 75000 ); const e = w.guard.state().ok.slice();
    w.to( 77000 ); const f = w.guard.state().ok.slice();
    check( '4 one tooth never proved; under 9/10 or another level on screen stops the proving', a.risk === 'full' && a.ok === 0 && a.timers === 0 && b === 0 && c.risk === 'full' && c.ok === 0
      && d.risk === 'medium' && d.proving === 'medium' && ! e.length && J( f ) === '["medium"]', J( { a, b, c, d, e, f } ) );
  }
  // 5. a proved level is never marked again
  {
    const w = world( { local: store( { [ GUARD_KEY ]: '{"v":1,"ok":["medium","full"],"bad":{}}' } ) } );
    w.guard.start();
    w.guard.parsing( 'medium' ); const a = w.risk();
    w.guard.screen( 'medium', 1, true ); w.guard.parsed( 'medium' );
    w.guard.parsing( 'full' ); w.guard.parsed( 'full' ); const b = { risk: w.risk(), made: w.made };
    w.guard.parsing( 'low' ); const c = w.risk();
    w.guard.parsed( 'low' ); const d = w.risk();
    w.to( 2000 ); const e = { risk: w.risk(), timers: w.timers.length };
    check( '5 proved levels are never marked; an unproved parse is', a === null && b.risk === null && b.made === 0 && c === 'low' && d === 'low' && e.risk === null && e.timers === 0, J( { a, b, c, d, e } ) );
  }
  // 6. rule 2: a marker at the start of a visit is a death: 3 days, 30, 180, 180 ...; the level
  // leaves ok; the marker is removed; one warning
  {
    const runs = [];
    let local = store( { [ GUARD_KEY ]: '{"v":1,"ok":["medium","full"],"bad":{}}' } );
    for ( let i = 0; i < 4; i ++ ) {
      const w = world( { local, session: store( { [ RISK_KEY ]: 'full' } ) } );
      const banned = w.guard.start();
      const s = w.saved();
      runs.push( { banned, n: s.bad.full.n, days: ( s.bad.full.until - T0 ) / DAY, ok: s.ok, risk: w.risk(), warns: w.warns.length } );
      // the next death comes after this ban has ended
      s.bad.full.until = T0 - 1;
      local = store( { [ GUARD_KEY ]: J( s ) } );
    }
    check( '6 a death bans the level 3, 30, 180, 180 days; it leaves ok; marker removed; one warning',
      J( runs.map( ( r ) => [ r.n, r.days ] ) ) === '[[1,3],[2,30],[3,180],[4,180]]' && runs.every( ( r ) => J( r.banned ) === '["full"]' && J( r.ok ) === '["medium"]' && r.risk === null && r.warns === 1 ), J( runs ) );
  }
  // 7. rule 3 and 4: bans in the future count, ended ones do not (their entries stay)
  {
    const text = J( { v: 1, ok: [], bad: { low: { n: 1, until: T0 + 10 }, medium: { n: 2, until: T0 - 10 }, full: { n: 1, until: T0 + DAY } } } );
    const w = world( { local: store( { [ GUARD_KEY ]: text } ) } );
    const banned = w.guard.start();
    const st = w.guard.state();
    check( '7 only bans in the future count; ended ones stay noted', J( banned ) === '["low","full"]' && w.guard.isOff( 'full' ) && st.bad.medium?.n === 2 && w.saved() !== null, J( { banned, st } ) );
  }
  // 8. a marker that names no level is removed and noted as nothing
  {
    const w = world( { session: store( { [ RISK_KEY ]: 'banana' } ) } );
    const banned = w.guard.start();
    check( '8 a marker that names no level: removed, nothing noted', ! banned.length && w.risk() === null && w.saved() === null && ! w.warns.length, J( { banned, warns: w.warns } ) );
  }
  // 9. off (level= in the address, the self-test): nothing at all, storage untouched
  {
    const local = store( { [ GUARD_KEY ]: J( { v: 1, ok: [], bad: { full: { n: 1, until: T0 + DAY } } } ) } );
    const w = world( { local, session: store( { [ RISK_KEY ]: 'medium' } ), on: false } );
    const banned = w.guard.start();
    w.guard.parsing( 'full' ); w.guard.screen( 'full', 1, true ); w.guard.parsed( 'full' );
    w.to( 10000 );
    check( '9 off: no marker, no bans, no timers, storage untouched', ! banned.length && ! w.guard.isOff( 'full' ) && ! w.guard.state().off.length && w.risk() === 'medium' && w.made === 0
      && local.m.get( GUARD_KEY ) === J( { v: 1, ok: [], bad: { full: { n: 1, until: T0 + DAY } } } ) && w.guard.state().risk === null, J( w.guard.state() ) );
  }
  // 10. malformed stored state: each piece on its own
  {
    const now = T0;
    const cases = [
      [ 'not json', '{"ok":[],"bad":{}}' ], [ 'null', '{"ok":[],"bad":{}}' ], [ '[1,2]', '{"ok":[],"bad":{}}' ], [ '7', '{"ok":[],"bad":{}}' ],
      [ '{"ok":["full"],"bad":{}}', '{"ok":[],"bad":{}}' ], [ '{"v":2,"ok":["full"]}', '{"ok":[],"bad":{}}' ],
      [ '{"v":1,"ok":"full","bad":[]}', '{"ok":[],"bad":{}}' ],
      [ '{"v":1,"ok":["high",3,null,"low","low","full"],"bad":"x"}', '{"ok":["low","full"],"bad":{}}' ],
      [ '{"v":1,"ok":[],"bad":{"full":{"n":0,"until":5},"medium":{"n":1.5,"until":5},"low":{"n":"2","until":5}}}', '{"ok":[],"bad":{}}' ],
      [ '{"v":1,"ok":[],"bad":{"full":{"n":1,"until":"x"},"medium":{"n":1},"low":[1],"huge":{"n":1,"until":5}}}', '{"ok":[],"bad":{}}' ],
      [ '{"v":1,"ok":["medium"],"bad":{"full":{"n":2,"until":' + ( now + 999 * DAY ) + '},"low":{"n":1,"until":7}}}', '{"ok":["medium"],"bad":{"low":{"n":1,"until":7},"full":{"n":2,"until":' + ( now + 30 * DAY ) + '}}}' ],
      // a stored end is cut to the length of THAT ban from now (3, 30 or 180 days by its count)
      [ '{"v":1,"ok":[],"bad":{"low":{"n":1,"until":' + ( now + 999 * DAY ) + '},"medium":{"n":3,"until":' + ( now + 999 * DAY ) + '},"full":{"n":7,"until":' + ( now + 170 * DAY ) + '}}}',
        '{"ok":[],"bad":{"low":{"n":1,"until":' + ( now + 3 * DAY ) + '},"medium":{"n":3,"until":' + ( now + 180 * DAY ) + '},"full":{"n":7,"until":' + ( now + 170 * DAY ) + '}}}' ],
      // a first death noted while the clock was a year ahead: 3 days from the right time, not 180
      [ J( { v: 1, ok: [], bad: { full: { n: 1, until: now + 365 * DAY + 3 * DAY } } } ), '{"ok":[],"bad":{"full":{"n":1,"until":' + ( now + 3 * DAY ) + '}}}' ],
    ];
    const bad = cases.filter( ( [ text, want ] ) => J( readGuard( text, now ) ) !== want ).map( ( [ text ] ) => [ text, readGuard( text, now ) ] );
    const inline = window.__skull?.guard?.read;
    const differ = typeof inline === 'function' ? cases.filter( ( [ text ] ) => J( inline( text, now ) ) !== J( readGuard( text, now ) ) ).map( ( [ text ] ) => text ) : [ 'no inline copy' ];
    check( '10 malformed pieces are ignored one by one (and the inline copy reads the same)', ! bad.length && ! differ.length, J( { bad, differ } ).slice( 0, 600 ) );
  }
  // 11. a storage that throws never stops anything
  {
    let ok = true, err = '';
    try {
      const w = world( { local: throwing, session: throwing } );
      w.guard.start();
      w.guard.parsing( 'medium' ); w.guard.screen( 'medium', 1, true ); w.guard.parsed( 'medium' );
      w.to( 6000 );
      ok = w.guard.state().ok.includes( 'medium' ) && ! w.guard.banned.length;
    } catch ( e ) { ok = false; err = String( e ); }
    check( '11 a storage that throws: nothing throws, the guard goes on in memory', ok, err );
  }
  // 12. rule 3: the first model
  {
    const rows = [
      [ 'medium', [], 'medium' ], [ 'medium', [ 'medium' ], 'low' ], [ 'medium', [ 'medium', 'low' ], 'full' ], [ 'medium', [ 'low' ], 'medium' ],
      [ 'medium', [ 'full' ], 'medium' ], [ 'low', [ 'low' ], 'medium' ], [ 'low', [ 'low', 'medium' ], 'full' ], [ 'low', [ 'low', 'medium', 'full' ], null ],
      [ 'medium', [ 'low', 'medium', 'full' ], null ],
    ];
    const bad = rows.filter( ( [ b, ban, want ] ) => firstLevel( b, ban ) !== want );
    const g = afterDeath( { ok: [ 'low' ], bad: {} }, 'low', T0 );
    check( '12 the first model: base, else nearest poorer, else nearest richer, else none', ! bad.length && J( bannedAt( g, T0 ) ) === '["low"]' && ! g.ok.length && J( bannedAt( g, T0 + 3 * DAY ) ) === '[]', J( bad ) );
  }
  // 13. rule 3: a death holds back everything richer that has not proved itself. Rows: usual
  // choice, banned, proved -> first model, the levels not allowed
  {
    const N = { L: 'low', M: 'medium', F: 'full' };
    const list = ( t ) => [ ...t ].filter( ( c ) => N[ c ] ).map( ( c ) => N[ c ] );
    const rows = [
      [ 'M', '', '', 'medium', '' ], [ 'M', 'F', '', 'medium', 'F' ], [ 'M', 'M', '', 'low', 'MF' ], [ 'M', 'L', '', null, 'LMF' ],
      [ 'M', 'LM', '', null, 'LMF' ], [ 'M', 'L', 'M', 'medium', 'LF' ], [ 'M', 'F', 'M', 'medium', 'F' ], [ 'M', 'L', 'MF', 'medium', 'L' ],
      [ 'M', 'M', 'F', 'low', 'M' ], [ 'M', 'LM', 'F', 'full', 'LM' ], [ 'M', 'LMF', 'LMF', null, 'LMF' ], [ 'L', '', '', 'low', '' ],
      [ 'L', 'L', '', null, 'LMF' ], [ 'L', 'L', 'M', 'medium', 'LF' ], [ 'L', 'L', 'F', 'full', 'LM' ], [ 'L', 'M', '', 'low', 'MF' ],
    ];
    const bad = [];
    for ( const [ base, ban, ok, first, off ] of rows ) {
      const g = { ok: list( ok ), bad: Object.fromEntries( list( ban ).map( ( k ) => [ k, { n: 1, until: T0 + DAY } ] ) ) };
      const got = { first: firstLevel( N[ base ], offAt( g, T0 ) ), off: offAt( g, T0 ), allowed: allowedAt( g, T0 ) };
      if ( got.first !== first || J( got.off ) !== J( list( off ) ) || got.allowed.length + got.off.length !== 3 ) bad.push( [ base, ban, ok, got ] );
    }
    // the guard: the levels not allowed are decided at the start of the visit
    const w = world( { local: store( { [ GUARD_KEY ]: J( { v: 1, ok: [ 'medium' ], bad: { low: { n: 1, until: T0 + DAY } } } ) } ) } );
    w.guard.start();
    const st = w.guard.state();
    const okGuard = J( st.banned ) === '["low"]' && J( st.off ) === '["low","full"]' && w.guard.isOff( 'full' ) && ! w.guard.isOff( 'medium' );
    check( '13 a death holds back everything richer that has not proved itself', ! bad.length && okGuard, J( { bad, st } ).slice( 0, 600 ) );
  }
  // 14. the guard card's button (the inline script's own, it must work without the modules): every
  // ban ends now, the counts stay, proved levels stay proved, a ban already over is left as it is
  {
    const endBans = window.__skull?.guard?.endBans, pick = window.__skull?.guard?.pick;
    let r = 'no inline endBans', ok = false;
    if ( typeof endBans === 'function' && typeof pick === 'function' ) {
      const text = J( { v: 1, ok: [ 'medium' ], bad: { low: { n: 2, until: T0 + 20 * DAY }, medium: { n: 1, until: T0 + DAY }, full: { n: 4, until: T0 - 5 } } } );
      r = endBans( text, T0 );
      const want = J( { v: 1, ok: [ 'medium' ], bad: { low: { n: 2, until: T0 }, medium: { n: 1, until: T0 }, full: { n: 4, until: T0 - 5 } } } );
      // before the press no level is allowed (the card); after it the usual choice comes back
      ok = r === want && pick( null, false, null, text, T0 ) === null && pick( null, false, null, r, T0 + 1 ) === 'medium';
    }
    check( '14 the card\'s button ends every ban now; the counts and the proved levels stay', ok, String( r ).slice( 0, 400 ) );
  }
  // 15. a ban end that was cut is written back at the start of a visit (else the cut is worked out
  // again from every visit's clock and the ban never ends); one write at most, none when nothing
  // is stored or the text is already the guard's own
  {
    const counted = ( init ) => { const s = store( init ); s.writes = 0; const set = s.setItem; s.setItem = ( k, v ) => { s.writes ++; set( k, v ); }; return s; };
    const r = {};
    // a first death noted while the clock was a year ahead
    const local = counted( { [ GUARD_KEY ]: J( { v: 1, ok: [], bad: { full: { n: 1, until: T0 + 368 * DAY } } } ) } );
    const w1 = world( { local } );
    r.first = { banned: w1.guard.start(), days: ( w1.saved().bad.full.until - T0 ) / DAY, writes: local.writes };
    const w2 = world( { local } );
    w2.to( 4 * DAY );
    r.later = { banned: w2.guard.start(), writes: local.writes };
    // the guard's own text: not written again; nothing stored: nothing written
    const same = counted( { [ GUARD_KEY ]: '{"v":1,"ok":["medium"],"bad":{"low":{"n":1,"until":' + ( T0 + DAY ) + '},"full":{"n":2,"until":' + ( T0 + DAY ) + '}}}' } );
    world( { local: same } ).guard.start();
    const none = counted();
    world( { local: none } ).guard.start();
    r.writes = { same: same.writes, none: none.writes };
    // a death and a cut in the same visit: one write that holds both (the cut does not undo the death)
    const both = counted( { [ GUARD_KEY ]: J( { v: 1, ok: [ 'medium' ], bad: { full: { n: 1, until: T0 + 400 * DAY } } } ) } );
    const w3 = world( { local: both, session: store( { [ RISK_KEY ]: 'medium' } ) } );
    w3.guard.start();
    r.both = { writes: both.writes, text: both.m.get( GUARD_KEY ) };
    // a storage that throws on writing: the same bans, nothing thrown
    const ro = store( { [ GUARD_KEY ]: J( { v: 1, ok: [], bad: { full: { n: 1, until: T0 + 368 * DAY } } } ) } );
    ro.setItem = () => { throw new Error( 'full' ); };
    let thrown = null;
    try { const w4 = world( { local: ro } ); r.ro = { banned: w4.guard.start(), off: w4.guard.state().off }; } catch ( e ) { thrown = String( e ); }
    const ok = J( r.first.banned ) === '["full"]' && r.first.days === 3 && r.first.writes === 1 && ! r.later.banned.length && r.later.writes === 1
      && r.writes.same === 0 && r.writes.none === 0
      && r.both.writes === 1 && r.both.text === '{"v":1,"ok":[],"bad":{"medium":{"n":1,"until":' + ( T0 + 3 * DAY ) + '},"full":{"n":1,"until":' + ( T0 + 3 * DAY ) + '}}}'
      && thrown === null && J( r.ro?.banned ) === '["full"]' && J( r.ro?.off ) === '["full"]';
    check( '15 a ban end that was cut is stored; one write at most, none when nothing changes', ok, J( { r, thrown } ).slice( 0, 600 ) );
  }
  // 16. the inline script and guard.js write the same text for the same state (each writes back only
  // what differs from its own text, so neither rewrites the other's on every visit)
  {
    const now = T0, read = window.__skull?.guard?.read, write = window.__skull?.guard?.write;
    const texts = [
      null, 'not json', '{"v":1,"ok":["full","medium"],"bad":{}}',
      J( { v: 1, ok: [], bad: { full: { n: 2, until: now + DAY }, low: { n: 1, until: now - 5 } } } ),
      J( { v: 1, ok: [ 'low' ], bad: { medium: { n: 4, until: now + 900 * DAY, x: 1 } }, extra: true } ),
      J( afterDeath( { ok: [ 'medium' ], bad: { full: { n: 1, until: now + DAY } } }, 'low', now ) ),
    ];
    let differ = [ 'no inline copy' ];
    if ( typeof read === 'function' && typeof write === 'function' ) {
      differ = texts.filter( ( t ) => write( read( t, now ) ) !== writeGuard( readGuard( t, now ) ) );
      // the text written is the text read back: a second visit writes nothing
      differ.push( ...texts.filter( ( t ) => { const a = writeGuard( readGuard( t, now ) ); return writeGuard( readGuard( a, now + 1000 ) ) !== a; } ).map( ( t ) => 'unstable ' + t ) );
    }
    check( '16 the inline script and guard.js write the same text; a text written is not written again', ! differ.length, J( differ ).slice( 0, 600 ) );
  }
}

// The marked view (viewer.viewName() and the event 'viewname') and the batch of eyes
// (viewer.setPartsHidden). check( name, pass, detail ); results go into out.viewMark.
async function runViewMarkCases( app, check, out ) {
  const { viewer, manifest } = app;
  const { VIEWS } = await import( './viewer.js' );
  const J = JSON.stringify;
  const r4 = ( x ) => + Number( x ).toFixed( 4 );
  const $ = ( id ) => document.getElementById( id );
  const land = () => { viewer._stepTween( Infinity ); viewer._stepOffset( Infinity ); viewer.renderNow(); };
  const flight = async () => {
    for ( let i = 0; i < 100 && ( viewer.tween || viewer._offT ); i ++ ) await wait( 30 );
    await nextFrame();
  };
  // a view's camera orientation, worked out here from the view's direction (as lookAt sets it)
  const viewQ = ( name ) => {
    const v = VIEWS[ name ], eye = viewer._fromFrame( new THREE.Spherical( 1, v.phi, v.theta ) );
    return new THREE.Quaternion().setFromRotationMatrix( new THREE.Matrix4().lookAt( eye, new THREE.Vector3(), viewer.camera.up ) );
  };
  const off = ( name ) => viewer.camera.quaternion.angleTo( viewQ( name ) );
  const names = [];
  let listening = true;
  viewer.on( 'viewname', ( n ) => { if ( listening ) names.push( n ); } );
  const take = () => names.splice( 0 );
  // pointer gestures on the canvas with OrbitControls on (pointer capture stubbed for the
  // synthetic pointer); button 2 pans
  const cv = viewer.canvas;
  const gesture = ( pts, button = 0 ) => {
    const ev = ( type, x, y ) => new PointerEvent( type, { pointerId: 93, pointerType: 'mouse', isPrimary: true, clientX: x, clientY: y, button,
      buttons: type === 'pointerup' ? 0 : ( button === 2 ? 2 : 1 ), bubbles: true, cancelable: true, composed: true } );
    cv.setPointerCapture = cv.releasePointerCapture = () => {};
    try {
      cv.dispatchEvent( ev( 'pointerdown', pts[ 0 ][ 0 ], pts[ 0 ][ 1 ] ) );
      for ( const [ x, y ] of pts.slice( 1 ) ) cv.dispatchEvent( ev( 'pointermove', x, y ) );
      const [ x, y ] = pts[ pts.length - 1 ];
      cv.dispatchEvent( ev( 'pointerup', x, y ) );
    } finally { delete cv.setPointerCapture; delete cv.releasePointerCapture; }
  };
  const cr = cv.getBoundingClientRect();
  const gx = cr.left + 40, gy = cr.top + cr.height - 40;
  const o = out.viewMark = {};
  try {
    // at the start: nothing marked, or the view= of the address
    {
      const v = new URLSearchParams( location.search ).get( 'view' );
      const want = [ 'front', 'back', 'right', 'left', 'top', 'below' ].includes( v ) ? v : null;
      o.atStart = { name: out.viewNameAtStart, want };
      check( 'view mark: none at the start (the view= of the address when given)', out.viewNameAtStart === want, J( o.atStart ) );
    }
    // the six view buttons: marked from the press (during the flight too), and when the flight
    // has ended the camera is within 0.002 rad of the view; one event per change
    o.buttons = {};
    for ( const name of [ 'front', 'back', 'right', 'left', 'top', 'below' ] ) {
      viewer.reset( 0 );
      land();
      take();
      document.querySelector( `#views button[data-view="${ name }"]` ).click();
      const pressed = viewer.viewName(), flying = !! viewer.tween;
      await nextFrame();
      const midFlight = viewer.viewName(), stillFlying = !! viewer.tween;
      await flight();
      const f = o.buttons[ name ] = { pressed, flying, midFlight, stillFlying, after: viewer.viewName(), offRad: r4( off( name ) ), events: take() };
      check( 'view mark: ' + name + ' marked from the press, during the flight and after it; camera within 0.002 rad of the view',
        pressed === name && flying && midFlight === name && f.after === name && off( name ) <= 0.002 && J( f.events ) === J( [ name ] ), J( f ) );
    }
    // Reset and the home view mark nothing
    {
      viewer.view( 'front', 0 );
      land();
      take();
      viewer.reset();
      const now = viewer.viewName();
      await flight();
      viewer.view( 'front', 0 );
      land();
      viewer.view( 'home', 0 );
      land();
      const f = o.reset = { afterReset: now, afterHome: viewer.viewName(), events: take() };
      check( 'view mark: none after Reset and after the home view', now === null && f.afterHome === null && J( f.events ) === J( [ null, 'front', null ] ), J( f ) );
    }
    // kept: a zoom (+ key, wheel), a pan, a tap that moves 2 px, a turn of 0.03 rad
    {
      viewer.view( 'front', 0 );
      land();
      take();
      const dist = () => viewer.camera.position.distanceTo( viewer.controls.target );
      const f = o.kept = {};
      let d0 = dist();
      viewer.nudge( 0, 0, 0.85 ); // the + key
      await flight();
      f.key = { name: viewer.viewName(), zoomed: r4( dist() / d0 ) };
      d0 = dist();
      cv.dispatchEvent( new WheelEvent( 'wheel', { deltaY: - 120, deltaMode: 0, clientX: cr.left + cr.width / 2, clientY: cr.top + cr.height / 2, bubbles: true, cancelable: true } ) );
      await settle( viewer );
      f.wheel = { name: viewer.viewName(), zoomed: r4( dist() / d0 ) };
      const t0 = viewer.controls.target.clone();
      gesture( [ [ gx, gy ], [ gx + 15, gy - 5 ], [ gx + 30, gy - 10 ], [ gx + 45, gy - 15 ] ], 2 );
      await settle( viewer );
      f.pan = { name: viewer.viewName(), movedMm: r4( viewer.controls.target.distanceTo( t0 ) * 1000 ) };
      gesture( [ [ gx, gy ], [ gx + 1, gy ], [ gx + 2, gy ] ] );
      await settle( viewer );
      f.tap2px = { name: viewer.viewName() };
      viewer.spin( 0.03 );
      viewer.renderNow();
      f.turn003 = { name: viewer.viewName(), offRad: r4( off( 'front' ) ) };
      f.events = take();
      check( 'view mark: kept after a zoom (+ key, wheel), a pan, a 2 px tap and a turn of 0.03 rad',
        [ f.key, f.wheel, f.pan, f.tap2px, f.turn003 ].every( ( x ) => x.name === 'front' ) && f.key.zoomed < 0.95 && f.wheel.zoomed < 0.99 && f.pan.movedMm > 0.1
        && f.turn003.offRad > 0.02 && ! f.events.length, J( f ) );
    }
    // gone: a turn of 0.2 rad, and it does not come back when the camera turns back
    {
      viewer.view( 'front', 0 );
      land();
      take();
      viewer.spin( 0.2 );
      viewer.renderNow();
      const turned = viewer.viewName();
      viewer.spin( - 0.2 );
      viewer.renderNow();
      await settle( viewer );
      const f = o.turn02 = { turned, back: viewer.viewName(), backOffRad: r4( off( 'front' ) ), events: take() };
      check( 'view mark: gone after a turn of 0.2 rad, not back when the camera returns', turned === null && f.back === null && off( 'front' ) < 0.002 && J( f.events ) === J( [ null ] ), J( f ) );
    }
    // at the top view a spin about the view's own axis counts as a turn (the viewing direction
    // hardly changes): 0.03 rad keeps the mark, 0.2 rad ends it
    {
      const dirOf = () => viewer.camera.getWorldDirection( new THREE.Vector3() );
      viewer.view( 'top', 0 );
      land();
      take();
      const d0 = dirOf();
      viewer.spin( 0.03 );
      viewer.renderNow();
      const small = viewer.viewName();
      viewer.view( 'top', 0 );
      land();
      viewer.spin( 0.2 );
      viewer.renderNow();
      const f = o.topSpin = { small, big: viewer.viewName(), dirRad: r4( dirOf().angleTo( d0 ) ), events: take() };
      check( 'view mark: at the top view a spin of 0.03 rad keeps it, 0.2 rad ends it (the direction moved under 0.1 rad)',
        small === 'top' && f.big === null && f.dirRad < 0.1 && J( f.events ) === J( [ null ] ), J( f ) );
    }
    // gone: a drag of 80 px, an arrow key, a pick that flies to another side
    {
      viewer.view( 'front', 0 );
      land();
      take();
      gesture( [ [ gx, gy ], [ gx + 20, gy ], [ gx + 40, gy ], [ gx + 60, gy ], [ gx + 80, gy ] ] );
      await settle( viewer );
      const drag = viewer.viewName();
      viewer.view( 'front', 0 );
      land();
      viewer.nudge( 0.26, 0, 1 ); // an arrow key
      viewer.renderNow();
      const arrow = viewer.viewName();
      await flight();
      viewer.view( 'front', 0 );
      land();
      viewer.focusPart( 'occipital_bone' );
      viewer.renderNow(); // the first frame of the flight: its end is on the other side
      const pick = viewer.viewName();
      await flight();
      const f = o.gone = { drag, arrow, pick, events: take() };
      check( 'view mark: gone after a drag of 80 px, an arrow key and a pick seen from another side (at the flight\'s first frame)',
        drag === null && arrow === null && pick === null && J( f.events ) === J( [ null, 'front', null, 'front', null ] ), J( f ) );
    }
    // during a view's flight: a tap that moves 2 px, with frames drawn while the pointer is down,
    // keeps the mark (the flight is put back); a drag of 40 px ends it
    {
      const slow = async ( pts ) => {
        const ev = ( type, x, y ) => new PointerEvent( type, { pointerId: 94, pointerType: 'mouse', isPrimary: true, clientX: x, clientY: y, button: 0,
          buttons: type === 'pointerup' ? 0 : 1, bubbles: true, cancelable: true, composed: true } );
        cv.setPointerCapture = cv.releasePointerCapture = () => {};
        try {
          cv.dispatchEvent( ev( 'pointerdown', pts[ 0 ][ 0 ], pts[ 0 ][ 1 ] ) );
          for ( const [ x, y ] of pts.slice( 1 ) ) { cv.dispatchEvent( ev( 'pointermove', x, y ) ); await nextFrame(); }
          const [ x, y ] = pts[ pts.length - 1 ];
          cv.dispatchEvent( ev( 'pointerup', x, y ) );
        } finally { delete cv.setPointerCapture; delete cv.releasePointerCapture; }
      };
      const run = async ( pts ) => {
        viewer.view( 'front', 0 );
        land();
        take();
        viewer.view( 'back' );
        await wait( 80 );
        const flying = !! viewer.tween, f0 = viewer.frameCount;
        await slow( pts );
        const drawn = viewer.frameCount - f0;
        await flight();
        await settle( viewer );
        return { flying, drawn, name: viewer.viewName(), events: take() };
      };
      const f = o.inFlight = { tap: await run( [ [ gx, gy ], [ gx + 1, gy ], [ gx + 2, gy ] ] ), drag: await run( [ [ gx, gy ], [ gx + 10, gy ], [ gx + 20, gy ], [ gx + 30, gy ], [ gx + 40, gy ] ] ) };
      check( 'view mark: a 2 px tap during the flight keeps it (frames drawn while pressed), a 40 px drag during the flight ends it',
        f.tap.flying && f.tap.drawn >= 1 && f.tap.name === 'back' && J( f.tap.events ) === J( [ 'back' ] ) && f.drag.flying && f.drag.name === null && J( f.drag.events ) === J( [ 'back', null ] ), J( f ) );
    }

    // ---- setPartsHidden ----
    const vis = { n: 0 };
    viewer.on( 'visibility', () => { vis.n ++; } );
    const counted = ( fn ) => {
      const av = viewer.applyVisibility, rf = viewer.reframe;
      const c = { av: 0, reframe: 0, vis: vis.n };
      viewer.applyVisibility = function () { c.av ++; return av.apply( this, arguments ); };
      viewer.reframe = function () { c.reframe ++; return rf.apply( this, arguments ); };
      try { c.ret = fn(); } finally { delete viewer.applyVisibility; delete viewer.reframe; }
      c.vis = vis.n - c.vis;
      return c;
    };
    const shown = ( id ) => { const p = viewer.parts.get( id ); return ! p.hidden && p.mesh.visible; };
    const allIds = manifest.parts.map( ( d ) => d.id );
    {
      viewer.reset( 0 );
      viewer.select( null );
      land();
      const three = [ 'nasal_bone_l', 'nasal_bone_r', 'vomer' ];
      const hide = counted( () => viewer.setPartsHidden( three, true ) );
      const hidden = three.every( ( id ) => ! shown( id ) ) && viewer.shownCount() === allIds.length - 3;
      const again = counted( () => viewer.setPartsHidden( three, true ) );
      const show = counted( () => viewer.setPartsHidden( three, false ) );
      const f = o.batch = { hide, hidden, again, show, back: three.every( shown ) };
      check( 'setPartsHidden: three parts in one call, one applyVisibility and one visibility event each way; a call that changes nothing returns false',
        hide.ret === true && hide.av === 1 && hide.vis === 1 && hidden && again.ret === false && again.av === 0 && again.vis === 0
        && show.ret === true && show.av === 1 && show.vis === 1 && f.back, J( f ) );
    }
    {
      viewer.select( 'tooth_12' );
      land();
      const q1 = allIds.filter( ( id ) => /^tooth_1\d$/.test( id ) );
      const sel = { n: 0 };
      viewer.on( 'select', () => { sel.n ++; } );
      const was = sel.n;
      const c = counted( () => viewer.setPartsHidden( q1, true ) );
      const f = o.group = { ...c, parts: q1.length, selected: viewer.selected, cardHidden: $( 'card' ).hidden, selectEvents: sel.n - was, hidden: q1.every( ( id ) => ! shown( id ) ) };
      check( 'setPartsHidden: hiding a group that holds the selected part deselects it (card closed), one batch',
        c.ret === true && f.selected === null && f.cardHidden && f.selectEvents === 1 && f.hidden && c.av === 1 && c.vis === 1, J( f ) );
      viewer.setPartsHidden( q1, false );
    }
    {
      const all = counted( () => viewer.setPartsHidden( allIds, true ) );
      const allState = viewer.shownCount();
      viewer.setHidden( allIds.filter( ( id ) => id !== 'frontal_bone' ) );
      const last = counted( () => viewer.setPartsHidden( [ 'frontal_bone', 'vomer' ], true ) );
      const f = o.empty = { all, allShownAfter: allState, last, frontalShown: shown( 'frontal_bone' ), vomerHidden: viewer.parts.get( 'vomer' ).hidden };
      check( 'setPartsHidden: a call that would empty the screen returns false and changes nothing',
        all.ret === false && all.av === 0 && all.vis === 0 && allState === allIds.length && last.ret === false && last.av === 0 && last.vis === 0 && f.frontalShown && f.vomerHidden, J( f ) );
    }
    // while parts are kept and the framing marker is set: re-framed once; the part left alone
    // and selected is drawn plain; the zoom limit follows; not re-framed once the user moved the camera
    {
      const partBox = ( id ) => {
        const pts = viewer._partPoints( id ), cam = viewer.camera, W = viewer.width, H = viewer.height, v = new THREE.Vector3();
        cam.updateMatrixWorld();
        cam.updateProjectionMatrix();
        let x0 = Infinity, x1 = - Infinity, y0 = Infinity, y1 = - Infinity;
        for ( let i = 0; i < pts.length; i += 3 ) {
          v.set( pts[ i ], pts[ i + 1 ], pts[ i + 2 ] ).applyMatrix4( viewer.root.matrixWorld ).project( cam );
          const px = ( v.x + 1 ) / 2 * W, py = ( 1 - v.y ) / 2 * H;
          x0 = Math.min( x0, px ); x1 = Math.max( x1, px ); y0 = Math.min( y0, py ); y1 = Math.max( y1, py );
        }
        const ins = viewer.insets, fw = W - ins.left - ins.right, fh = H - ins.top - ins.bottom;
        return { dx: + ( ( x0 + x1 ) / 2 - ( ins.left + fw / 2 ) ).toFixed( 1 ), dy: + ( ( y0 + y1 ) / 2 - ( ins.top + fh / 2 ) ).toFixed( 1 ) };
      };
      viewer.reset( 0 );
      viewer.select( 'tooth_11' );
      land();
      viewer.isolate( 'tooth_11' );
      land();
      app.pickFromList( 'tooth_12' );
      land();
      app.pickFromList( 'tooth_21' );
      land();
      viewer.select( 'tooth_11' );
      land();
      const before = { keeping: viewer.keeping, framed: viewer.framed, shown: viewer.shownCount() };
      const p = viewer.parts.get( 'tooth_11' );
      const c = counted( () => viewer.setPartsHidden( [ 'tooth_12', 'tooth_21' ], true ) );
      const flying = !! viewer.tween;
      land();
      const b = partBox( 'tooth_11' );
      const plain = p.mat.uniforms.uBase.value.getHexString() === ( app.state.look === 'coded' ? p.coded : p.natural ).base.getHexString()
        && p.mat.uniforms.uFx.value === 1 && ! viewer.xray.visible && p.mat.stencilRef === 0;
      const zoomOk = viewer.controls.minDistance <= Math.min( 0.12, viewer._shownRadius() + 0.02 ) + 1e-9 && viewer.controls.minDistance >= 0.012 - 1e-9 && viewer.controls.minDistance < 0.12;
      const f = o.keptFramed = { before, ...c, flying, box: b, alone: viewer._soloPart(), selected: viewer.selected, plain, zoomOk, framed: viewer.framed };
      check( 'setPartsHidden: while parts are kept and framed, one re-framing; the part left is centred, drawn plain, zoom limit from it',
        before.keeping && before.framed && before.shown === 3 && c.ret && c.av === 1 && c.vis === 1 && c.reframe === 1 && flying && f.alone === 'tooth_11'
        && f.selected === 'tooth_11' && Math.abs( b.dx ) <= 2 && Math.abs( b.dy ) <= 2 && plain && zoomOk && viewer.framed, J( f ) );
      // the user turns the camera: no re-framing any more
      viewer.setPartsHidden( [ 'tooth_12', 'tooth_21' ], false );
      land();
      gesture( [ [ gx, gy ], [ gx + 10, gy ], [ gx + 20, gy ], [ gx + 30, gy ] ] );
      await settle( viewer );
      // (the glide of that drag may still turn the camera a little: the point it turns about is compared)
      const pos = viewer.controls.target.clone();
      const c2 = counted( () => viewer.setPartsHidden( [ 'tooth_21' ], true ) );
      const flying2 = !! viewer.tween;
      await settle( viewer );
      const g = o.keptMoved = { keeping: viewer.keeping, framed: viewer.framed, ...c2, flying: flying2, targetMovedMm: r4( viewer.controls.target.distanceTo( pos ) * 1000 ) };
      check( 'setPartsHidden: no re-framing once the user moved the camera', g.keeping && ! g.framed && c2.ret && c2.vis === 1 && c2.reframe === 0 && ! flying2 && g.targetMovedMm < 1e-3, J( g ) );
    }
  } finally {
    listening = false;
    viewer.reset( 0 );
    viewer.select( null );
    land();
    await settle( viewer );
  }
}

// Stage 1 layout cases: the top bar, the view mark on the buttons, the Display menu, the parts tab
// and drawer, the tree (groups, counts, tips, dots, eyes, remembered open groups, the fallback),
// the search, the Escape order, the credits link, the 44 px targets and the new strings. Synthetic
// events only: real touch and mouse input is checked by the 'layoutinput' scenario of
// tools/cdp_run.py.
// (redesign) the page's frame: the rail at the left (a phone: at the foot), the parts list beside it, the
// model's stage with its strips (#topbar at the top, #stage-foot with the views), the card at the right
// (wide) or as a sheet over the stage's foot (upright)
const onPage = ( el ) => !! el && ! el.hidden && el.getClientRects().length > 0;
const stageControls = () => [ ...document.querySelectorAll( '#topbar > *, #views' ) ].filter( ( el ) => onPage( el ) && el.offsetHeight > 0 );
const stripBottom = () => Math.max( 0, ...[ ...document.querySelectorAll( '#topbar > *' ) ].filter( ( el ) => onPage( el ) && el.offsetHeight > 0 ).map( ( el ) => el.getBoundingClientRect().bottom ) );
// what a finger can hit of a control: its box, and the see-through area some small ones have around it (a chip's or an
// eye's ::after, a link's ::before)
function tapBox( el ) {
  const r = el.getBoundingClientRect(), b = { left: r.left, top: r.top, right: r.right, bottom: r.bottom };
  for ( const part of [ '::before', '::after' ] ) {
    const c = getComputedStyle( el, part );
    if ( c.content === 'none' || c.position !== 'absolute' ) continue;
    const over = ( side ) => Math.max( 0, - ( parseFloat( c[ side ] ) || 0 ) );
    b.left = Math.min( b.left, r.left - over( 'left' ) ); b.top = Math.min( b.top, r.top - over( 'top' ) );
    b.right = Math.max( b.right, r.right + over( 'right' ) ); b.bottom = Math.max( b.bottom, r.bottom + over( 'bottom' ) );
  }
  return { ...b, width: b.right - b.left, height: b.bottom - b.top };
}
// a menu or a card at rest (they come in with a short movement)
const atRest = ( el ) => Promise.race( [ Promise.all( el.getAnimations( { subtree: true } ).map( ( a ) => a.finished.catch( () => {} ) ) ), wait( 1500 ) ] );
// the credits are a row of the Display menu: its button on the rail is in reach wherever the page is, and with the
// menu open the row itself
function creditsInReach( log, where ) {
  const a = document.getElementById( where === 'menu' ? 'menu-credits' : 'btn-display' );
  if ( where === 'menu' ) a.scrollIntoView( { block: 'nearest' } );
  const r = a.getBoundingClientRect(), hit = document.elementFromPoint( r.left + r.width / 2, r.top + r.height / 2 ), ok = !! hit && a.contains( hit );
  log[ where ] = ok ? a.id : ( hit ? hit.id || hit.className || hit.tagName : 'none' );
  return ok;
}

async function runLayoutCases( app, check, out ) {
  const { viewer, manifest } = app;
  const { t, fill, textIn } = await import( './i18n.js' );
  const { fold } = await import( './tree.js' );
  const J = JSON.stringify;
  const $ = ( id ) => document.getElementById( id );
  const ui = app.tree.ui;
  const o = out.layout = {};
  const wide = matchMedia( app.WIDE ).matches;
  o.wide = wide;
  const land = () => { viewer._stepTween( Infinity ); viewer._stepOffset( Infinity ); viewer.renderNow(); };
  const flight = async () => {
    for ( let i = 0; i < 100 && ( viewer.tween || viewer._offT ); i ++ ) await wait( 30 );
    await nextFrame();
  };
  const rect = ( el ) => el.getBoundingClientRect();
  const visible = ( el ) => !! el && el.getClientRects().length > 0;
  const drawerOpen = () => ! $( 'parts-drawer' ).hidden;
  const setDrawer = async ( open ) => { if ( drawerOpen() !== open ) $( 'parts-tab' ).click(); await nextFrame(); };
  const search = ( text ) => { const f = $( 'parts-search' ); f.value = text; f.dispatchEvent( new Event( 'input', { bubbles: true } ) ); };
  const shownRows = () => [ ...ui.rows.keys() ].filter( ( id ) => ui.rowVisible( id ) );
  const vis = { n: 0 };
  let listening = true;
  viewer.on( 'visibility', () => { if ( listening ) vis.n ++; } );
  const lang0 = app.state.lang;
  const setLangTo = async ( l ) => { document.querySelector( `#lang-seg button[data-lang="${ l }"]` ).click(); await nextFrame(); };
  const creditsOk = ( where ) => creditsInReach( o.credits ||= {}, where );
  const raw = await ( await fetch( 'content/skull/tree.json' ) ).json();
  try {
    await app.treeReady;
    await Promise.race( [ Promise.all( [ app.featuresReady, app.notesReady ] ), wait( 15000 ) ] ); // (the rail's "Notes" and "Review")
    viewer.select( null );
    viewer.showAll?.();
    viewer.reset( 0 );
    land();
    await setDrawer( false );
    check( 'credits in reach (nothing open)', creditsOk( 'none' ), J( o.credits ) );

    // ---- the rail and the stage's strips: in the window, nothing cut off, the six views in one row, in both languages ----
    o.frame = {};
    for ( const l of [ 'vi', 'en' ] ) {
      await setLangTo( l );
      const W = document.documentElement.clientWidth, H = document.documentElement.clientHeight;
      const rail = [ ...document.querySelectorAll( '#rail button' ) ].filter( visible ), six = [ ...document.querySelectorAll( '#views button:not(.reset)' ) ].filter( visible );
      const reset = document.querySelector( '#views .reset' );
      const off = ( el ) => { const r = rect( el ); return r.left < - 0.5 || r.top < - 0.5 || r.right > W + 0.5 || r.bottom > H + 0.5; };
      const f = o.frame[ l ] = { rail: rail.length, six: six.length, tops: [ ...new Set( six.map( ( b ) => Math.round( rect( b ).top ) ) ) ],
        bad: [ ...rail, ...six, reset, ...stageControls() ].filter( ( el ) => off( el ) || el.scrollWidth > el.clientWidth + 1 ).map( ( el ) => el.id || el.dataset.view || el.className ),
        page: [ document.documentElement.scrollWidth, W ] };
      check( 'the rail, the top strip and the views (' + l + '): inside the window, nothing cut off, the six views in one row',
        f.rail >= 5 && f.six === 6 && f.tops.length === 1 && ! f.bad.length && f.page[ 0 ] <= W, J( f ) );
      // the spoken names; every place of the rail has its word; the developer's read-out stands in the list (dev=1)
      const g = f.names = { aria: reset.getAttribute( 'aria-label' ), title: reset.title, display: $( 'btn-display' ).getAttribute( 'aria-label' ),
        words: [ 'rail-home', 'rail-model', 'my-notes-quick', 'btn-review', 'btn-display' ].map( ( id ) => $( id )?.querySelector( '.rail-word' )?.textContent || '' ),
        dev: document.documentElement.classList.contains( 'dev' ), tri: visible( $( 'tri-count' ) ) };
      check( 'the frame (' + l + '): Reset named "' + t( 'reset_full' ) + '", Display named, a word under every place of the rail; the developer read-out only with dev=1',
        g.aria === t( 'reset_full' ) && g.title === t( 'reset_full' ) && g.display === t( 'display' ) && g.words.every( Boolean ) && ( g.dev || ! g.tri ), J( g ) );
    }
    await setLangTo( lang0 );

    // ---- the list at the start: open beside the rail when wide (unless it was folded away), closed upright and on a phone's side ----
    {
      const q = new URLSearchParams( location.search ), asked = q.get( 'drawer' ) === '1' || q.get( 'panel' ) === 'parts';
      const f = o.listAtStart = { open: out.startState.drawer, asked, stays: out.startState.listStays, folded: out.startState.listFolded };
      check( 'list: at the start open beside the rail (wide, not folded away before), else closed (unless drawer=1 or panel=parts)', f.open === ( asked || ( f.stays && ! f.folded ) ), J( f ) );
      // touch-action of the panels and the model (section 12)
      const ta = ( id ) => getComputedStyle( $( id ) ).touchAction;
      const g = o.touchAction = { tree: ta( 'parts-tree' ), body: ta( 'card-body' ), menu: ta( 'display-menu' ), view: ta( 'view' ), handle: ta( 'sheet-handle' ) };
      check( 'touch-action: the tree, the card body and the Display menu pan-y; the model none' + ( wide ? '' : '; the sheet\'s handle none' ),
        g.tree === 'pan-y' && g.body === 'pan-y' && g.menu === 'pan-y' && g.view === 'none' && ( wide || g.handle === 'none' ), J( g ) );
    }

    // ---- the view mark drawn on the buttons (aria-pressed), Reset never ----
    {
      const pressed = () => [ ...document.querySelectorAll( '#views button' ) ].filter( ( b ) => b.getAttribute( 'aria-pressed' ) === 'true' ).map( ( b ) => b.dataset.view );
      const f = o.viewButtons = { atStart: out.viewMarkAtStart, after: {} };
      const want = out.viewNameAtStart ? [ out.viewNameAtStart ] : [];
      let ok = J( out.viewMarkAtStart ) === J( want );
      for ( const name of [ 'front', 'back', 'right', 'left', 'top', 'below' ] ) {
        document.querySelector( `#views button[data-view="${ name }"]` ).click();
        const now = pressed();
        await flight();
        f.after[ name ] = [ now, pressed() ];
        ok = ok && J( now ) === J( [ name ] ) && J( pressed() ) === J( [ name ] );
      }
      document.querySelector( '#views button.reset' ).click();
      f.reset = [ pressed(), document.querySelector( '#views button.reset' ).getAttribute( 'aria-pressed' ) ];
      await flight();
      f.afterReset = pressed();
      check( 'view buttons: the marked view pressed (from the press, after the flight; the address view= at the start), Reset never',
        ok && ! f.reset[ 0 ].length && f.reset[ 1 ] !== 'true' && ! f.afterReset.length, J( f ) );
    }

    // ---- the Display menu ----
    {
      const menu = $( 'display-menu' ), btn = $( 'btn-display' );
      const f = o.menu = {};
      btn.click();
      await nextFrame();
      await atRest( menu );
      const mr = rect( menu ), br = rect( btn ), W = document.documentElement.clientWidth, H = document.documentElement.clientHeight;
      f.open = { hidden: menu.hidden, expanded: btn.getAttribute( 'aria-expanded' ), controls: btn.getAttribute( 'aria-controls' ), box: [ mr.left, mr.top, mr.right, mr.bottom ].map( Math.round ), btnRight: Math.round( br.right ) };
      // (redesign) beside its button on the rail; on a phone, where the rail is a bar at the foot, above that bar
      const bar = matchMedia( app.PHONE ).matches;
      check( 'menu: the button opens it ' + ( bar ? 'above the bar' : 'beside itself, at most 320 px wide' ) + ', on screen', ! menu.hidden && f.open.expanded === 'true' && f.open.controls === 'display-menu'
        && ( bar || mr.width <= 320.5 ) && mr.left >= 0 && mr.top >= - 0.5 && mr.right <= W + 0.5 && mr.bottom <= H + 0.5 && ( bar ? mr.bottom <= br.top + 0.5 : mr.left >= br.right - 0.5 ), J( f.open ) );
      // its rows, in order, each at least 44 px; the picture view was dropped, so no row for it
      const rows = [ ...menu.querySelectorAll( '.menu-row, .menu-link' ) ].filter( visible );
      f.rows = rows.map( ( r ) => [ r.id || r.className, Math.round( rect( r ).height ) ] );
      f.pictureRow = !! $( 'menu-pictures' );
      const targets = [ ...menu.querySelectorAll( 'button, a' ) ].filter( visible );
      check( 'menu: colouring, outlines, background, credits (no picture row); rows and their controls at least 44 px',
        rows.length >= 4 && rows.every( ( r ) => rect( r ).height >= 43.5 ) && targets.every( ( b ) => rect( b ).height >= 43.5 )
        && ! f.pictureRow && $( 'menu-credits' ).getAttribute( 'href' ) === 'credits.html'
        && menu.getAttribute( 'aria-label' ) === t( 'display_menu' ), J( f ) );
      check( 'credits in reach (menu open)', creditsOk( 'menu' ), J( o.credits ) );
      // each setting changes and the menu stays open
      const s0 = { look: app.state.look, outlines: app.state.outlines, theme: app.state.theme };
      document.querySelector( `#look-seg button:not([data-look="${ s0.look }"])` ).click();
      const look1 = app.state.look, open1 = ! menu.hidden;
      $( 'btn-outlines' ).click();
      const out1 = app.state.outlines, open2 = ! menu.hidden;
      document.querySelector( `#theme-seg button:not([data-theme="${ s0.theme }"])` ).click();
      const theme1 = app.state.theme, open3 = ! menu.hidden;
      f.settings = { s0, look1, out1, theme1, open: [ open1, open2, open3 ], saved: JSON.parse( app.savedSettings || '{}' ) };
      check( 'menu: each setting changes (and is saved as before) and the menu stays open', look1 !== s0.look && out1 !== s0.outlines && theme1 !== s0.theme && open1 && open2 && open3
        && f.settings.saved.look === look1 && f.settings.saved.outlines === out1 && f.settings.saved.theme === theme1, J( f.settings ) );
      document.querySelector( `#look-seg button[data-look="${ s0.look }"]` ).click();
      $( 'btn-outlines' ).click();
      document.querySelector( `#theme-seg button[data-theme="${ s0.theme }"]` ).click();
      // Escape closes; the button closes; a change of the window's size closes
      window.dispatchEvent( new KeyboardEvent( 'keydown', { key: 'Escape', bubbles: true, cancelable: true } ) );
      const esc = menu.hidden && btn.getAttribute( 'aria-expanded' ) === 'false';
      btn.click();
      btn.click();
      const byButton = menu.hidden;
      btn.click();
      window.dispatchEvent( new Event( 'resize' ) );
      const byResize = menu.hidden;
      f.close = { esc, byButton, byResize };
      check( 'menu: closed by Escape, by its button and by a change of the window size', esc && byButton && byResize, J( f.close ) );

      // the outside press: closes only (no pick, no turn, no card closed, no control pressed), the
      // click after it swallowed; the credits link closes it and works
      viewer.select( 'frontal_bone' );
      land();
      await nextFrame();
      const cv = viewer.canvas, cr = rect( cv );
      const seen = { canvas: 0, clicks: 0, cardClose: 0 };
      const onCanvas = () => { seen.canvas ++; };
      const onClick = () => { seen.clicks ++; };
      cv.addEventListener( 'pointerdown', onCanvas );
      window.addEventListener( 'click', onClick );
      const pe = ( type, x, y ) => new PointerEvent( type, { pointerId: 71, pointerType: 'touch', isPrimary: true, clientX: x, clientY: y, button: 0, buttons: type === 'pointerup' ? 0 : 1, bubbles: true, cancelable: true, composed: true } );
      const q0 = viewer.camera.quaternion.clone(), closed0 = app.menu.closedByPress;
      try {
        btn.click();
        seen.clicks = 0; // (the click that opened it)
        const x = cr.left + cr.width / 2, y = cr.top + cr.height / 2;
        const down = pe( 'pointerdown', x, y );
        cv.dispatchEvent( down );
        cv.dispatchEvent( pe( 'pointerup', x, y ) );
        cv.dispatchEvent( new MouseEvent( 'click', { bubbles: true, cancelable: true, clientX: x, clientY: y } ) );
        await nextFrame();
        f.outside = { closed: menu.hidden, canvasSaw: seen.canvas, prevented: down.defaultPrevented, clicksSeen: seen.clicks, selected: viewer.selected, card: ! $( 'card' ).hidden,
          turned: + viewer.camera.quaternion.angleTo( q0 ).toFixed( 5 ), closedByPress: app.menu.closedByPress - closed0 };
        // on the card's X: the card stays open
        btn.click();
        const xr = rect( $( 'card-close' ) );
        $( 'card-close' ).dispatchEvent( pe( 'pointerdown', xr.left + 5, xr.top + 5 ) );
        $( 'card-close' ).dispatchEvent( pe( 'pointerup', xr.left + 5, xr.top + 5 ) );
        $( 'card-close' ).click();
        f.outsideX = { closed: menu.hidden, selected: viewer.selected, card: ! $( 'card' ).hidden };
        // on a view button: no flight, no mark
        btn.click();
        const vb = document.querySelector( '#views button[data-view="back"]' ), vr = rect( vb );
        vb.dispatchEvent( pe( 'pointerdown', vr.left + 5, vr.top + 5 ) );
        vb.dispatchEvent( pe( 'pointerup', vr.left + 5, vr.top + 5 ) );
        vb.click();
        f.outsideView = { closed: menu.hidden, flying: !! viewer.tween, pressed: vb.getAttribute( 'aria-pressed' ) };
        // a press with no click after it: a click 100 ms after its pointerup is still swallowed;
        // the swallow ends 400 ms after the pointerup: a later click works again
        const pressOnly = () => {
          btn.click();
          cv.dispatchEvent( pe( 'pointerdown', cr.left + 30, cr.top + cr.height - 30 ) );
          cv.dispatchEvent( pe( 'pointerup', cr.left + 30, cr.top + cr.height - 30 ) );
        };
        pressOnly();
        await wait( 100 );
        let before = seen.clicks;
        document.body.click();
        f.within400 = seen.clicks - before;
        pressOnly();
        await wait( 450 );
        before = seen.clicks;
        document.body.click();
        f.afterSwallow = seen.clicks - before;
        // the next press ends the swallowing at once: a click right after it is not lost
        pressOnly();
        document.body.dispatchEvent( pe( 'pointerdown', 5, 5 ) );
        before = seen.clicks;
        document.body.click();
        f.afterNextDown = seen.clicks - before;
        document.body.dispatchEvent( pe( 'pointerup', 5, 5 ) );
        // (redesign) on another place of the rail: it only closes the menu too
        btn.click();
        const rb = $( 'rail-home' ), lr = rect( rb ), cd = pe( 'pointerdown', lr.left + 5, lr.top + 5 );
        rb.dispatchEvent( cd );
        rb.dispatchEvent( pe( 'pointerup', lr.left + 5, lr.top + 5 ) );
        rb.click();
        f.rail = { closed: menu.hidden, prevented: cd.defaultPrevented, page: document.documentElement.dataset.page || 'model', closedByPress: app.menu.closedByPress - closed0 };
      } finally {
        cv.removeEventListener( 'pointerdown', onCanvas );
        window.removeEventListener( 'click', onClick );
      }
      check( 'menu: an outside press on the model only closes it (the model gets no press, no pick, the click swallowed)',
        f.outside.closed && f.outside.canvasSaw === 0 && f.outside.prevented && f.outside.clicksSeen === 0 && f.outside.selected === 'frontal_bone' && f.outside.card
        && f.outside.turned === 0 && f.outside.closedByPress === 1, J( f.outside ) );
      check( 'menu: an outside press on the card\'s X or a view button only closes it', f.outsideX.closed && f.outsideX.selected === 'frontal_bone' && f.outsideX.card
        && f.outsideView.closed && ! f.outsideView.flying && f.outsideView.pressed !== 'true', J( [ f.outsideX, f.outsideView ] ) );
      check( 'menu: the swallowed click ends 400 ms after the pointerup, or at once at the next press', f.within400 === 0 && f.afterSwallow === 1 && f.afterNextDown === 1,
        J( [ f.within400, f.afterSwallow, f.afterNextDown ] ) );
      check( 'menu: a press on another place of the rail only closes it', f.rail.closed && f.rail.prevented && f.rail.page !== 'home' && f.rail.closedByPress === 7, J( f.rail ) );
      viewer.select( null );
      land();
    }

    // ---- the list and the chip that opens it (the chip shows while the list is closed) ----
    {
      const tab = $( 'parts-tab' ), drawer = $( 'parts-drawer' ), f = o.drawer = {}, phone = matchMedia( app.PHONE ).matches;
      const railR = phone ? 0 : Math.round( rect( $( 'rail' ) ).right ), W0 = document.documentElement.clientWidth;
      const dw = phone ? W0 : wide ? ( W0 > 1180 ? 300 : 260 ) : Math.min( 320, Math.floor( ( W0 - railR ) * 0.85 ) );
      viewer.reset( 0 );
      land();
      const ins0 = { ...viewer.insets };
      await setDrawer( true );
      await flight();
      const dr = rect( drawer );
      f.open = { width: Math.round( dr.width ), dw, left: Math.round( dr.left ), railR, top: Math.round( dr.top ), bottom: Math.round( dr.bottom ), foot: phone ? Math.round( rect( $( 'rail' ) ).top ) : innerHeight,
        expanded: tab.getAttribute( 'aria-expanded' ), controls: tab.getAttribute( 'aria-controls' ), label: tab.getAttribute( 'aria-label' ), inset: viewer.insets.left, inset0: ins0.left };
      check( 'list: opened by its chip; its width; beside the rail from the window\'s top to its foot (a phone: the whole stage)',
        Math.abs( dr.width - dw ) <= 1 && Math.abs( dr.left - railR ) <= 1 && dr.top <= 0.5 && Math.abs( dr.bottom - f.open.foot ) <= 1
        && f.open.expanded === 'true' && f.open.controls === 'parts-drawer' && f.open.label === t( 'parts_close' ), J( f.open ) );
      // wide: the free area starts right of the list; upright: opening moves nothing
      check( wide ? 'list (wide): the left inset = the rail and the list while open, the rail alone while closed' : 'list (upright): opening it moves nothing (the left inset stays the rail)',
        Math.abs( ins0.left - railR ) <= 0.5 && Math.abs( viewer.insets.left - ( wide ? railR + dw : railR ) ) <= 0.5, J( f.open ) );
      check( 'credits in reach (drawer open)', creditsOk( 'drawer' ), J( o.credits ) );
      // upright: a framing that starts while the drawer is open frames right of it, until it closes
      if ( ! wide ) {
        document.querySelector( '#views button[data-view="front"]' ).click();
        const leftAfterView = viewer.insets.left;
        await flight();
        f.upright = { leftAfterView };
        await setDrawer( false );
        f.upright.leftClosed = viewer.insets.left;
        check( 'drawer (upright): a view pressed while it is open frames right of it; closed, the inset is 0 again',
          phone ? leftAfterView === 0 && f.upright.leftClosed === 0 : Math.abs( leftAfterView - ( railR + dw + 6 ) ) <= 0.5 && Math.abs( f.upright.leftClosed - railR ) <= 0.5, J( f.upright ) );
        await setDrawer( true );
      }
      // wide: a picked part is framed again in the new free area when the drawer opens or closes
      {
        await setDrawer( false );
        app.pickFromList( 'zygomatic_bone_l' );
        await flight();
        await settle( viewer );
        await setDrawer( true );
        await flight();
        await settle( viewer );
        const b = outlineBox( viewer ), ins = viewer.insets, W = viewer.width, H = viewer.height;
        f.reframed = { box: [ b.x0, b.y0, b.x1, b.y1 ].map( Math.round ), ins: [ ins.left, ins.top, ins.right, ins.bottom ].map( Math.round ), W, H,
          drawerBottom: Math.round( rect( drawer ).bottom ), cardTop: $( 'card' ).offsetTop + Math.round( rect( $( 'app' ) ).top ) };
        // upright with the card open, the list ends at the sheet's top (a phone's list is a page over it)
        check( 'drawer (upright): with the card open it ends above the card', wide || phone || f.reframed.drawerBottom <= f.reframed.cardTop + 1, J( f.reframed ) );
        check( 'drawer: a picked part stays framed in the free area when it opens (whole skull inside, clear of the drawer when wide)',
          b.x0 >= ins.left - 1 && b.y0 >= ins.top - 1 && b.x1 <= W - ins.right + 1 && b.y1 <= H - ins.bottom + 1 && ( ! wide || ins.left >= railR + dw ), J( f.reframed ) );
        check( 'credits in reach (drawer and card open)', creditsOk( 'drawerCard' ), J( o.credits ) );
        viewer.select( null );
        land();
      }
      // the X closes; a drag that starts on the tab does not open it
      $( 'drawer-close' ).click();
      const byX = ! drawerOpen();
      const pe = ( type, x, y ) => new PointerEvent( type, { pointerId: 72, pointerType: 'touch', isPrimary: true, clientX: x, clientY: y, button: 0, buttons: type === 'pointerup' ? 0 : 1, bubbles: true, cancelable: true, composed: true } );
      const tr2 = rect( tab ), x = tr2.left + 20, y = tr2.top + 40;
      tab.dispatchEvent( pe( 'pointerdown', x, y ) );
      tab.dispatchEvent( pe( 'pointermove', x + 30, y ) );
      tab.dispatchEvent( pe( 'pointerup', x + 30, y ) );
      tab.dispatchEvent( new MouseEvent( 'click', { bubbles: true, cancelable: true, detail: 1, clientX: x + 30, clientY: y } ) );
      const afterDrag = drawerOpen();
      tab.dispatchEvent( pe( 'pointerdown', x, y ) );
      tab.dispatchEvent( pe( 'pointerup', x + 4, y + 3 ) );
      tab.dispatchEvent( new MouseEvent( 'click', { bubbles: true, cancelable: true, detail: 1, clientX: x + 4, clientY: y + 3 } ) );
      const afterTap = drawerOpen();
      f.closeAndTap = { byX, afterDrag, afterTap, labelClosed: null };
      await setDrawer( false );
      f.closeAndTap.labelClosed = tab.getAttribute( 'aria-label' );
      check( 'drawer: the X closes it; the tab acts on a tap (within 10 px), not on a drag', byX && ! afterDrag && afterTap && f.closeAndTap.labelClosed === t( 'parts_open' ), J( f.closeAndTap ) );
      // the chip: 44 px or more, at the start of the stage's top strip, with its word unless the window is narrow; the count of the parts in the list's head
      const tr3 = rect( tab );
      f.tab = { box: [ tr3.left, tr3.top, tr3.width, tr3.height ].map( Math.round ), railR, word: visible( tab.querySelector( '.tab-word' ) ), count: $( 'parts-count' ).textContent };
      check( 'list: its chip at the start of the stage\'s top strip (upright: at its end), 44 px high; the count "' + manifest.parts.length + '" in the list\'s head',
        ( wide || phone ? tr3.left >= railR && tr3.left <= railR + 16 : tr3.right >= W0 - 16 && tr3.right <= W0 ) && tr3.top >= 0 && tr3.top <= 16 && tr3.height >= 43.5 && tr3.width >= 43.5 && f.tab.count === String( manifest.parts.length ), J( f.tab ) );
    }

    // ---- the tree ----
    {
      const f = o.tree = {};
      await setDrawer( true );
      viewer.select( null );
      ui.userOpen.clear();
      ui.autoOpen.clear();
      ui._applyOpen();
      const top = [ ...$( 'parts-tree' ).children ].filter( visible ).map( ( e ) => e.dataset.gid || e.dataset.id );
      const closed = [ ...ui.groups.values() ].every( ( g ) => g.kids.hidden );
      f.first = { top, closed };
      check( 'tree: first visit, four rows (Sọ não, Sọ mặt, Răng, the hyoid as a part row), every region closed', J( top ) === J( [ 'neurocranium', 'facial_skeleton', 'teeth', 'hyoid_bone' ] ) && closed, J( f.first ) );
      // the rows are built once, when the file arrives (no flat list built first); with drawer=1 or
      // panel=parts the drawer opens before the file can be in, so twice there
      {
        const q = new URLSearchParams( location.search ), asked = q.get( 'drawer' ) === '1' || q.get( 'panel' ) === 'parts';
        f.builds = { atStart: out.treeBuildsAtStart, asked };
        check( 'tree: its rows built once on a plain visit (no flat list first)', asked ? f.builds.atStart <= 2 : f.builds.atStart === 1, J( f.builds ) );
      }
      const cnt = ( gid ) => ui.groups.get( gid ).cnt.textContent;
      f.counts = { cranial: cnt( 'neurocranium' ), facial: cnt( 'facial_skeleton' ), teeth: cnt( 'teeth' ), upper: cnt( 'teeth_upper' ), lower: cnt( 'teeth_lower' ), q1: cnt( 'teeth_q1' ) };
      check( 'tree: region and group counts', J( f.counts ) === J( { cranial: '8', facial: '14', teeth: '28', upper: '14', lower: '14', q1: '7' } ), J( f.counts ) );
      // colour dots: the part's colour
      const toRgb = ( c ) => { const d = document.createElement( 'span' ); d.style.color = c; document.body.append( d ); const s = getComputedStyle( d ).color; d.remove(); return s; };
      const badDots = manifest.parts.filter( ( p ) => getComputedStyle( ui.rows.get( p.id ).el.querySelector( '.dot' ) ).backgroundColor !== toRgb( p.color ) ).map( ( p ) => p.id );
      check( 'tree: every part row has its colour dot', ! badDots.length, badDots.join( ',' ) );
      // the user's own tap on a chevron opens a group and is remembered; a selection opens groups but is not remembered
      ui.groups.get( 'neurocranium' ).chev.click();
      const saved1 = JSON.parse( app.savedSettings || '{}' ).open;
      // (the skull has no cards yet: an open region starts with its first part, no tip box)
      // (the region's intro, when its card has one, comes first; then its first part)
      const tipFirst = [ ...ui.groups.get( 'neurocranium' ).kids.children ].find( ( e ) => ! e.classList.contains( 'intro' ) )?.classList.contains( 'tr-part' );
      const text1 = app.savedSettings;
      viewer.select( 'tooth_36' );
      land();
      const auto = { teeth: ui.isOpen( 'teeth' ) && ui.isOpen( 'teeth_lower' ), q3: ui.isOpen( 'teeth_q3' ), on: ui.rows.get( 'tooth_36' ).el.classList.contains( 'on' ), pressed: ui.rows.get( 'tooth_36' ).name.getAttribute( 'aria-pressed' ) };
      f.open = { saved1, tipFirst, auto, unchanged: app.savedSettings === text1 };
      // the remembered groups come back when the tree is built again (unknown ids left out)
      ui.build( ui.data, [ 'neurocranium', 'nope' ] );
      f.open.rebuilt = [ ...ui.userOpen ];
      ui.groups.get( 'neurocranium' ).nm.click();
      f.open.saved2 = JSON.parse( app.savedSettings || '{}' ).open;
      check( 'tree: a chevron tap opens the region (its first part first) and is remembered; the selected row is filled and its groups open, not remembered; unknown ids left out',
        J( saved1 ) === J( { skull: [ 'neurocranium' ] } ) && tipFirst && auto.teeth && auto.q3 && auto.on && auto.pressed === 'true' && f.open.unchanged
        && J( f.open.rebuilt ) === J( [ 'neurocranium' ] ) && J( f.open.saved2 ) === J( { skull: [] } ), J( f.open ) );
      viewer.select( null );
      land();
      // an eye on a part: one batch, the row struck through, the counts follow; again: shown
      const row = ui.rows.get( 'nasal_bone_l' );
      let n0 = vis.n;
      row.eye.click();
      const st = getComputedStyle( row.name.querySelector( '.nm' ) );
      f.eyePart = { events: vis.n - n0, hidden: viewer.parts.get( 'nasal_bone_l' ).hidden, cls: row.el.classList.contains( 'is-hidden' ), strike: st.textDecorationLine,
        tag: row.name.querySelector( '.tag' ).textContent === t( 'hidden' ), label: row.eye.getAttribute( 'aria-label' ).startsWith( fill( t( 'eye_show' ), { name: '' } ).trim().split( ' ' )[ 0 ] ),
        state: row.eye.dataset.state, group: cnt( 'facial_skeleton' ), groupEye: ui.groups.get( 'facial_skeleton' ).eye.dataset.state, tab: $( 'parts-count' ).textContent };
      n0 = vis.n;
      row.eye.click();
      f.eyePart.back = { events: vis.n - n0, hidden: viewer.parts.get( 'nasal_bone_l' ).hidden, group: cnt( 'facial_skeleton' ) };
      const total = manifest.parts.length;
      check( 'tree: an eye on a part hides it in one batch (struck through, crossed eye, "hidden"), counts 13/14 and ' + ( total - 1 ) + '/' + total + '; again shows it',
        f.eyePart.events === 1 && f.eyePart.hidden && f.eyePart.cls && /line-through/.test( f.eyePart.strike ) && f.eyePart.tag && f.eyePart.state === 'off'
        && f.eyePart.group === '13/14' && f.eyePart.groupEye === 'half' && f.eyePart.tab === ( total - 1 ) + '/' + total
        && f.eyePart.back.events === 1 && ! f.eyePart.back.hidden && f.eyePart.back.group === '14', J( f.eyePart ) );
      // an eye on a group: the whole group in one batch, then all back
      const teeth = ui.groups.get( 'teeth' );
      n0 = vis.n;
      teeth.eye.click();
      f.eyeGroup = { events: vis.n - n0, hidden: teeth.parts.filter( ( id ) => viewer.parts.get( id ).hidden ).length, count: cnt( 'teeth' ), state: teeth.eye.dataset.state };
      n0 = vis.n;
      teeth.eye.click();
      f.eyeGroup.back = { events: vis.n - n0, hidden: teeth.parts.filter( ( id ) => viewer.parts.get( id ).hidden ).length, state: teeth.eye.dataset.state };
      check( 'tree: an eye on a group hides the whole group in one batch (0/28, crossed), again shows it all',
        f.eyeGroup.events === 1 && f.eyeGroup.hidden === 28 && f.eyeGroup.count === '0/28' && f.eyeGroup.state === 'off'
        && f.eyeGroup.back.events === 1 && f.eyeGroup.back.hidden === 0 && f.eyeGroup.back.state === 'on', J( f.eyeGroup ) );
      // the selected part hidden by an eye: its card closes
      viewer.select( 'vomer' );
      land();
      ui.rows.get( 'vomer' ).eye.click();
      f.eyeSelected = { selected: viewer.selected, card: $( 'card' ).hidden };
      ui.rows.get( 'vomer' ).eye.click();
      check( 'tree: hiding the selected part with its eye closes its card', f.eyeSelected.selected === null && f.eyeSelected.card, J( f.eyeSelected ) );
      // no eye can empty the screen
      viewer.setHidden( manifest.parts.map( ( p ) => p.id ).filter( ( id ) => id !== 'frontal_bone' ) );
      ui.refresh();
      f.lastShown = { part: ui.rows.get( 'frontal_bone' ).eye.disabled, cranial: ui.groups.get( 'neurocranium' ).eye.disabled, facial: ui.groups.get( 'facial_skeleton' ).eye.disabled, other: ui.rows.get( 'vomer' ).eye.disabled };
      n0 = vis.n;
      ui.rows.get( 'frontal_bone' ).eye.click(); // disabled: nothing happens
      ui.groups.get( 'neurocranium' ).eye.click();
      f.lastShown.events = vis.n - n0;
      f.lastShown.shown = viewer.shownCount();
      viewer.setHidden( [] );
      ui.refresh();
      check( 'tree: the eye of the last part shown and of a group holding every shown part are disabled (the screen never empties)',
        f.lastShown.part && f.lastShown.cranial && ! f.lastShown.facial && ! f.lastShown.other && f.lastShown.events === 0 && f.lastShown.shown >= 1, J( f.lastShown ) );
      // names in the drawer's width (300 or 320 px): with only teeth 35, 36 and 37 kept (every other
      // row struck through) no part name takes more than 2 lines; a quadrant's FDI digit is a
      // number chip before its name (the range "(21–27)" left the name)
      {
        const keep = [ 'tooth_35', 'tooth_36', 'tooth_37' ];
        viewer.setHidden( manifest.parts.map( ( p ) => p.id ).filter( ( id ) => ! keep.includes( id ) ) );
        ui.refresh();
        ui.userOpen = new Set( ui.groups.keys() );
        ui._applyOpen();
        await nextFrame();
        const lines = ( el ) => Math.round( rect( el ).height / parseFloat( getComputedStyle( el ).lineHeight ) );
        const tall = [ ...ui.rows.values() ].filter( ( r ) => visible( r.el ) ).map( ( r ) => [ r.part.id, lines( r.name.querySelector( '.nm' ) ) ] ).filter( ( x ) => x[ 1 ] > 2 );
        const spans = [ ...$( 'parts-tree' ).querySelectorAll( '.tr-group > .num' ) ].filter( visible );
        const broken = [ ...spans.map( ( s ) => s.textContent ).filter( ( x, i ) => x !== String( i + 1 ) ),
          ...[ ...ui.groups.values() ].map( ( g ) => g.nm.textContent ).filter( ( x ) => /[()]/.test( x ) ) ];
        // the word "hidden" of a struck-through row: spoken (in the row's name), never drawn
        const hiddenRows = [ ...ui.rows.values() ].filter( ( r ) => visible( r.el ) && ! keep.includes( r.part.id ) );
        const drawn = hiddenRows.filter( ( r ) => { const b = rect( r.name.querySelector( '.tag' ) ); return b.width > 1 || b.height > 1; } ).map( ( r ) => r.part.id );
        const unspoken = hiddenRows.filter( ( r ) => r.name.querySelector( '.tag' ).textContent !== t( 'hidden' ) || ! r.name.textContent.includes( t( 'hidden' ) ) ).map( ( r ) => r.part.id );
        const g = f.names = { drawer: Math.round( rect( $( 'parts-drawer' ) ).width ), rows: [ ...ui.rows.values() ].filter( ( r ) => visible( r.el ) ).length, tall, ranges: spans.length, broken,
          hiddenRows: hiddenRows.length, drawn: drawn.slice( 0, 5 ), unspoken: unspoken.slice( 0, 5 ) };
        viewer.setHidden( [] );
        ui.refresh();
        ui.userOpen = new Set();
        ui._applyOpen();
        check( 'tree: with three teeth kept, no part name over 2 lines; the four quadrants carry their FDI digit as a chip (1 to 4), no range in a name',
          g.rows === manifest.parts.length && ! tall.length && g.ranges === 4 && ! broken.length, J( g ) );
        check( 'tree: the word "' + t( 'hidden' ) + '" of a hidden row is spoken only (in the row\'s name, its box at most 1 x 1 px)',
          g.hiddenRows === manifest.parts.length - keep.length && ! drawn.length && ! unspoken.length, J( g ) );
      }
      // the fallback: a wrong tree file gives one flat group per class, never an empty tree
      // an unknown id in place of a part (the count of parts is right)
      // (the page warns on the console for each wrong file: those two warnings are this case's
      // own, so they are caught here and counted instead of reaching the console)
      const swapped = JSON.parse( JSON.stringify( raw ).replace( '"frontal_bone"', '"nope"' ) );
      const warnOwn = console.warn, warned = [];
      console.warn = ( ...a ) => { warned.push( a.join( ' ' ) ); };
      let bad;
      try {
        f.unknownId = app.tree.build( swapped ).fallback;
        bad = app.tree.build( { version: 2, section: { id: 'skull' }, label: { vi: 'a', en: 'b' }, nodes: [ { kind: 'region', id: 'x', label: { vi: 'a', en: 'b' }, children: [ { kind: 'layer', layer: 'bone', children: [ 'frontal_bone', 'nope' ] } ] } ] } );
      } finally { console.warn = warnOwn; }
      // a tap on a chevron of the flat list never writes over the remembered open groups
      {
        const text0 = app.savedSettings, g0 = [ ...ui.groups.values() ][ 0 ];
        g0.chev.click();
        f.fallbackTap = { opened: ui.isOpen( g0.node.id ), saved: app.savedSettings === text0 };
        g0.chev.click();
        f.fallbackTap.savedAfterTwo = app.savedSettings === text0;
        check( 'tree: the flat list (a wrong tree file): a chevron tap opens its group and saves nothing', f.fallbackTap.opened && f.fallbackTap.saved && f.fallbackTap.savedAfterTwo, J( f.fallbackTap ) );
      }
      f.warned = warned.length === 2 && warned.every( ( w ) => /^parts tree: the file does not match/.test( w ) );
      const classes = new Set( manifest.parts.map( ( p ) => p.class ) );
      f.fallback = { fallback: bad.fallback, groups: bad.nodes.length, classes: classes.size, rows: ui.rows.size,
        flat: bad.nodes.every( ( g ) => g.kind === 'region' && g.children.length === 1 && g.children[ 0 ].kind === 'layer' && g.children[ 0 ].children.every( ( c ) => c.kind === 'part' ) ) };
      const none = app.tree.build( null );
      f.fallback.none = none.fallback;
      const good = app.tree.build( raw );
      f.fallback.good = ! good.fallback && good.nodes.length === 4;
      check( 'tree: a wrong or missing tree file gives one region per class (all parts); the real file builds the tree again',
        f.unknownId && f.warned && f.fallback.fallback && f.fallback.groups === classes.size && f.fallback.rows === manifest.parts.length && f.fallback.flat && f.fallback.none && f.fallback.good, J( f.fallback ) );
      // a group the user closed stays closed when the page refreshes the selection quietly (a
      // language switch), even when it holds the selected part
      {
        viewer.select( 'vomer' );
        land();
        const opened = ui.isOpen( 'facial_skeleton' );
        ui.groups.get( 'facial_skeleton' ).chev.click();
        const closed = ui.groups.get( 'facial_skeleton' ).kids.hidden;
        await setLangTo( lang0 === 'vi' ? 'en' : 'vi' );
        const afterLang = ui.groups.get( 'facial_skeleton' ).kids.hidden;
        await setLangTo( lang0 );
        const afterBack = ui.groups.get( 'facial_skeleton' ).kids.hidden;
        f.closedByUser = { opened, closed, afterLang, afterBack };
        check( 'tree: a group closed by the user that holds the selected part stays closed over a language switch', opened && closed && afterLang && afterBack, J( f.closedByUser ) );
        ui.userOpen = new Set();
        ui.autoOpen.clear();
        ui._applyOpen();
        viewer.select( null );
        land();
      }
      // 44 px targets in the drawer
      ui.userOpen = new Set( [ 'neurocranium', 'teeth', 'teeth_upper', 'teeth_q1' ] );
      ui._applyOpen();
      const small = [ ...$( 'parts-drawer' ).querySelectorAll( 'button, .tr, input' ) ].filter( visible ).filter( ( e ) => {
        const r = tapBox( e );
        if ( e.matches( '.part-name, .tr' ) ) return r.height < 43.5;
        if ( e.matches( 'input' ) ) return r.height < 43.5;
        return r.height < 43.5 || r.width < 43.5;
      } ).map( ( e ) => ( e.className || e.id ) + ' ' + Math.round( rect( e ).width ) + 'x' + Math.round( rect( e ).height ) );
      check( 'drawer: rows, chevrons, eyes, the X and the field at least 44 px', ! small.length, small.slice( 0, 6 ).join( '; ' ) );
      ui.userOpen = new Set();
      ui._applyOpen();
    }

    // ---- search ----
    {
      const f = o.search = {};
      const field = $( 'parts-search' );
      const cs = getComputedStyle( field );
      f.field = { font: parseFloat( cs.fontSize ), inputmode: field.getAttribute( 'inputmode' ), ac: field.getAttribute( 'autocomplete' ), cap: field.getAttribute( 'autocapitalize' ),
        corr: field.getAttribute( 'autocorrect' ), spell: field.getAttribute( 'spellcheck' ), label: !! document.querySelector( 'label[for="parts-search"]' ), ph: field.placeholder === t( 'search_placeholder' ) };
      check( 'search field: 16 px or more, a label, inputmode search, no autocomplete, autocapitalize, autocorrect or spellcheck',
        f.field.font >= 16 && f.field.inputmode === 'search' && f.field.ac === 'off' && f.field.cap === 'off' && f.field.corr === 'off' && f.field.spell === 'false' && f.field.label && f.field.ph, J( f.field ) );
      const p = manifest.parts.find( ( x ) => x.id === 'frontal_bone' );
      const withD = manifest.parts.find( ( x ) => /[\u0111\u0110]/.test( x.vi ) );
      // the name with its tone marks and the d with stroke taken off here, not by the page's own fold
      const plainD = withD ? withD.vi.normalize( 'NFD' ).replace( /[\u0300-\u036f]/g, '' ).replace( /[\u0111\u0110]/g, 'd' ) : '';
      const res = {};
      const q = ( key, text ) => { search( text ); res[ key ] = shownRows(); return res[ key ]; };
      q( 'tones', p.vi );
      q( 'noTones', fold( p.vi ) );
      q( 'upper', fold( p.vi ).toUpperCase() );
      if ( withD ) { q( 'd', withD.vi ); q( 'dFolded', plainD ); }
      const words = p.en.toLowerCase().split( /\s+/ );
      q( 'twoWords', words.slice().reverse().join( '  ' ) );
      q( 'plain', p.en.toLowerCase() );
      q( 'trailing', p.en.toLowerCase() + ' ' );
      q( 'tooth37', '37' );
      q( 'digit3', '3' );
      const want3 = manifest.parts.filter( ( x ) => x.fdi && String( x.fdi ).includes( '3' ) ).map( ( x ) => x.id ).sort();
      f.res = { tones: res.tones, noTones: res.noTones, upper: res.upper, d: withD ? [ withD.id, res.d, res.dFolded ] : 'no part name with d-stroke', twoWords: res.twoWords, trailing: res.trailing.length, tooth37: res.tooth37, digit3: res.digit3.length };
      check( 'search: with and without tone marks, any case, the d with stroke', res.tones.includes( 'frontal_bone' ) && J( res.noTones ) === J( res.tones ) && J( res.upper ) === J( res.tones )
        && ( ! withD || ( res.d.includes( withD.id ) && J( res.dFolded ) === J( res.d ) ) ), J( f.res ) );
      check( 'search: two words in any order; a trailing space changes nothing', res.twoWords.includes( 'frontal_bone' ) && J( res.trailing ) === J( res.plain ), J( f.res ) );
      check( 'search: "37" shows tooth 37 alone; "3" every tooth whose number holds a 3', J( res.tooth37 ) === J( [ 'tooth_37' ] ) && J( res.digit3.slice().sort() ) === J( want3 ), J( f.res ) );
      // a group's name shows all its parts; group rows are plain headings (no eye; a tap does nothing, nothing saved)
      const teethName = fold( ui.groups.get( 'teeth' ).names.en );
      // teeth opened by a tap (remembered): a tap while filtering must not close it
      search( '' );
      ui.autoOpen.clear();
      ui.userOpen.delete( 'teeth' );
      ui._applyOpen();
      ui.groups.get( 'teeth' ).chev.click();
      f.teethSaved = JSON.parse( app.savedSettings || '{}' ).open?.skull?.includes( 'teeth' );
      search( teethName );
      const savedBefore = app.savedSettings;
      ui.groups.get( 'teeth' ).chev.click();
      ui.groups.get( 'teeth_q2' ).nm.click();
      f.group = { rows: shownRows().length, eyes: [ ...ui.groups.values() ].filter( ( g ) => visible( g.eye ) ).length, open: ui.groups.get( 'teeth_q2' ).kids.hidden === false,
        saved: app.savedSettings === savedBefore, tips: [ ...$( 'parts-tree' ).querySelectorAll( '.tr-tip, .tip, .intro' ) ].filter( visible ).length,
        partEyes: [ ...ui.rows.values() ].filter( ( r ) => visible( r.el ) && visible( r.eye ) ).length };
      check( 'search: a group name shows all its parts; group rows are plain headings (no eye, a tap does nothing, nothing saved), no tips; part rows keep their eyes',
        f.teethSaved && f.group.rows === 28 && f.group.eyes === 0 && f.group.open && f.group.saved && f.group.tips === 0 && f.group.partEyes === 28, J( f.group ) );
      // nothing found
      search( 'zzqxw' );
      f.none = { rows: shownRows().length, none: visible( $( 'parts-none' ) ), text: $( 'parts-none' ).textContent === t( 'nothing_found' ) };
      check( 'search: nothing found', f.none.rows === 0 && f.none.none && f.none.text, J( f.none ) );
      // a selected part that does not match is not added; cleared: remembered groups, the selected part's groups open, its row in view
      viewer.select( 'tooth_36' );
      land();
      search( p.en.toLowerCase() );
      f.selNotAdded = ! ui.rowVisible( 'tooth_36' );
      $( 'search-clear' ).click();
      await nextFrame();
      const lr = rect( $( 'parts-tree' ) ), rr = rect( ui.rows.get( 'tooth_36' ).el );
      f.restore = { value: field.value, clearHidden: $( 'search-clear' ).hidden, rows: shownRows().length, open: [ ...ui.groups.keys() ].filter( ( g ) => ui.isOpen( g ) ),
        inView: rr.top >= lr.top - 1 && rr.bottom <= lr.bottom + 1, none: $( 'parts-none' ).hidden, filtering: $( 'parts-tree' ).classList.contains( 'filtering' ) };
      check( 'search: the selected part is not added to a filter it does not match; clearing shows the groups again, the selected part\'s groups open and its row in view',
        f.selNotAdded && f.restore.value === '' && f.restore.clearHidden && J( f.restore.open ) === J( [ 'teeth', 'teeth_lower', 'teeth_q3' ] ) && f.restore.inView && f.restore.none && ! f.restore.filtering, J( f.restore ) );
      // typing never turns the model; Enter takes the focus off the field and keeps the filter; closing the drawer keeps the text
      field.focus();
      search( '37' );
      const q0 = viewer.camera.quaternion.clone();
      for ( const key of [ 'ArrowLeft', 'ArrowUp', '+', '-' ] ) field.dispatchEvent( new KeyboardEvent( 'keydown', { key, bubbles: true, cancelable: true } ) );
      await nextFrame();
      // angleTo() of a quaternion with itself is not 0 when its length is a hair under 1, so the
      // camera is compared exactly
      const turned = viewer.camera.quaternion.equals( q0 ) ? 0 : viewer.camera.quaternion.angleTo( q0 ), flying = !! viewer.tween;
      field.dispatchEvent( new KeyboardEvent( 'keydown', { key: 'Enter', bubbles: true, cancelable: true } ) );
      f.keys = { turned, flying, focused: document.activeElement === field, value: field.value, rows: shownRows().length, selected: viewer.selected };
      await setDrawer( false );
      await setDrawer( true );
      f.keys.kept = field.value === '37' && J( shownRows() ) === J( [ 'tooth_37' ] );
      check( 'search: keys typed in the field turn nothing; Enter takes the focus off and keeps the filter (selects nothing); the drawer keeps the text when closed',
        turned === 0 && ! flying && ! f.keys.focused && f.keys.value === '37' && f.keys.rows === 1 && f.keys.selected === 'tooth_36' && f.keys.kept, J( f.keys ) );
      // a tap on a part row while the field has focus takes the focus off (the filter stays)
      field.focus();
      ui.rows.get( 'tooth_37' ).name.click();
      await flight();
      f.tapBlur = { focused: document.activeElement === field, value: field.value, selected: viewer.selected };
      check( 'search: a tap on a part row while the field has focus takes the focus off it; the filter stays', ! f.tapBlur.focused && f.tapBlur.value === '37' && f.tapBlur.selected === 'tooth_37', J( f.tapBlur ) );
    }

    // ---- Escape closes one thing per press: the menu, the search text, the drawer, the card ----
    {
      const esc = () => { const e = new KeyboardEvent( 'keydown', { key: 'Escape', bubbles: true, cancelable: true } ); window.dispatchEvent( e ); return e.defaultPrevented; };
      $( 'btn-display' ).click();
      const st = () => ( { menu: ! $( 'display-menu' ).hidden, text: $( 'parts-search' ).value, drawer: drawerOpen(), card: ! $( 'card' ).hidden } );
      const f = o.escape = [ st() ];
      esc(); f.push( st() );
      const prevented = esc(); f.push( st() );
      esc(); f.push( st() );
      esc(); f.push( st() );
      await settle( viewer );
      const J0 = ( s ) => [ s.menu, !! s.text, s.drawer, s.card ].map( Number ).join( '' );
      // (redesign: a list that stands beside the stage stays; one that lies over it is closed before the card)
      const stays = wide && ! matchMedia( app.FEW ).matches;
      check( 'Escape closes one thing per press: the menu, the search text (prevented), ' + ( stays ? 'the card (the list beside the stage stays)' : 'the drawer, the card' ),
        f.map( J0 ).join( ' ' ) === ( stays ? '1111 0111 0011 0010 0010' : '1111 0111 0011 0001 0000' ) && prevented, J( f ) );
    }

    // ---- the keep-hint line opens the drawer and scrolls the tree to the selected part ----
    {
      viewer.select( 'tooth_47' );
      land();
      viewer.isolate( 'tooth_47' );
      land();
      await nextFrame();
      $( 'parts-tree' ).scrollTop = 0;
      const hint = $( 'keep-hint' );
      const shownHint = visible( hint );
      hint.click();
      await nextFrame();
      const lr = rect( $( 'parts-tree' ) ), rr = rect( ui.rows.get( 'tooth_47' ).el );
      const f = o.keepHint = { shownHint, drawer: drawerOpen(), inView: rr.top >= lr.top - 1 && rr.bottom <= lr.bottom + 1, row: [ rr.top, rr.bottom, lr.top, lr.bottom ].map( Math.round ) };
      check( 'the keep-hint line opens the drawer with the selected part\'s row in view', shownHint && f.drawer && f.inView, J( f ) );
      viewer.showAll();
      viewer.select( null );
      land();
      await setDrawer( false );
    }

    // ---- the focus after a close (Enter or Space on the X of the drawer and of the card, on Hide):
    // never lost to the page; the two X buttons' spoken names; the live regions ----
    {
      const keyTap = ( el ) => el.dispatchEvent( new MouseEvent( 'click', { bubbles: true, cancelable: true, detail: 0 } ) );
      const lost = () => { const a = document.activeElement; return ! a || a === document.body || a === document.documentElement || ! visible( a ) || !! a.closest( '[hidden]' ); };
      const where = () => { const a = document.activeElement; return a ? a.id || a.className || a.tagName : null; };
      const f = o.focus = {};
      await setDrawer( true );
      $( 'drawer-close' ).focus();
      keyTap( $( 'drawer-close' ) );
      await nextFrame();
      f.drawerX = { closed: ! drawerOpen(), at: where(), tab: document.activeElement === $( 'parts-tab' ) };
      for ( const [ name, id, drawer ] of [ [ 'cardX', 'card-close', false ], [ 'cardXDrawer', 'card-close', true ], [ 'hide', 'btn-hide', false ] ] ) {
        await setDrawer( drawer );
        viewer.select( 'vomer' );
        land();
        await nextFrame();
        $( id ).focus();
        const had = document.activeElement === $( id );
        keyTap( $( id ) );
        await nextFrame();
        f[ name ] = { had, closed: $( 'card' ).hidden, at: where(), lost: lost() };
        viewer.showAll();
        viewer.select( null );
        land();
      }
      await setDrawer( false );
      check( 'focus: the drawer\'s X gives it to the tab; the card\'s X (drawer closed and open) and Hide give it to a visible control, never to the page',
        f.drawerX.closed && f.drawerX.tab && [ 'cardX', 'cardXDrawer', 'hide' ].every( ( k ) => f[ k ].had && f[ k ].closed && ! f[ k ].lost ), J( f ) );
      const g = o.names = { drawerX: $( 'drawer-close' ).getAttribute( 'aria-label' ), cardX: $( 'card-close' ).getAttribute( 'aria-label' ),
        hint: [ $( 'hint' ).getAttribute( 'role' ), $( 'hint' ).getAttribute( 'aria-live' ) ], notice: [ $( 'notice' ).getAttribute( 'role' ), $( 'notice' ).getAttribute( 'aria-live' ) ] };
      check( 'spoken names: the card\'s X "' + t( 'deselect' ) + '", the drawer\'s X "' + t( 'parts_close' ) + '" (two different names)', g.cardX === t( 'deselect' ) && g.drawerX === t( 'parts_close' ) && g.cardX !== g.drawerX, J( g ) );
      check( 'live regions: the hint and the notice are role=status, polite', J( g.hint ) === J( [ 'status', 'polite' ] ) && J( g.notice ) === J( [ 'status', 'polite' ] ), J( g ) );
    }

    // ---- 44 px targets on the rail and the stage's strips ----
    {
      const small = [ ...document.querySelectorAll( '#topbar button, #rail button, #views button' ) ].filter( visible ).filter( ( e ) => tapBox( e ).height < 43.5 || tapBox( e ).width < 43.5 )
        .map( ( e ) => ( e.id || e.dataset.view || e.dataset.lang || e.className ) + ' ' + Math.round( rect( e ).width ) + 'x' + Math.round( rect( e ).height ) );
      check( 'the buttons of the rail, the top strip and the views at least 44 x 44', ! small.length, small.join( '; ' ) );
    }

    // ---- every new string in both languages ----
    {
      const keys = [ 'apart', 'card_fold', 'card_unfold', 'credits', 'deselect', 'display', 'display_menu', 'eye_hide', 'eye_show', 'group_close', 'group_open', 'nothing_found', 'parts_close',
        'parts_open', 'rail_home', 'rail_out', 'reset_full', 'search_clear', 'search_label', 'search_placeholder', 'sheet_handle', 'slow_model', 'together' ];
      // read from the table itself, language by language: t() would give the English text for a key
      // with no Vietnamese one
      const missing = [];
      for ( const l of [ 'vi', 'en' ] ) for ( const k of keys ) { const s = textIn( k, l ).trim(); if ( ! s || s === k ) missing.push( l + ':' + k ); }
      // the two languages differ (a text copied into the other language's place), except for words
      // that are the same in both
      const same = keys.filter( ( k ) => textIn( k, 'vi' ) === textIn( k, 'en' ) );
      check( 'every key of the stage 1 strings exists in both languages (each read on its own, no fall-back), and the two differ', ! missing.length && ! same.length, missing.concat( same.map( ( k ) => 'same:' + k ) ).join( ',' ) );
    }
  } finally {
    listening = false;
    search( '' );
    viewer.showAll?.();
    viewer.select( null );
    viewer.reset( 0 );
    land();
    if ( ! $( 'display-menu' ).hidden ) app.menu.close();
    await setDrawer( false );
    await setLangTo( lang0 );
    await settle( viewer );
  }
}

// The card (stage 1, sections 5 to 7.1): the side card and its fold (wide), the sheet and its
// heights (upright), the four buttons with "Spread apart" and the rows of its table that the page
// takes part in, the corner strip and the toasts, the page's rules on them. check( name, pass,
// detail ); results go into out.card. Real input (drags, flicks, pen, the device turned) is in the
// scenario 'cardinput' of tools/cdp_run.py.
async function runCardCases( app, check, out ) {
  const { viewer, manifest } = app;
  const { t } = await import( './i18n.js' );
  const ui = await import( './ui.js' );
  const J = JSON.stringify;
  const $ = ( id ) => document.getElementById( id );
  const R = ( el ) => ( typeof el === 'string' ? $( el ) : el ).getBoundingClientRect();
  const o = out.card = {};
  const wide = matchMedia( app.WIDE ).matches;
  o.wide = wide;
  const card = $( 'card' ), body = $( 'card-body' ), foldBtn = $( 'card-fold' ), handle = $( 'sheet-handle' ), hint = $( 'keep-hint' );
  const btns = [ ...document.querySelectorAll( '#card .card-actions button' ) ];
  const ab = $( 'btn-apart' );
  const land = () => { viewer._stepTween( Infinity ); viewer._stepOffset( Infinity ); viewer._stepApart( Infinity ); viewer.renderNow(); };
  const flight = async () => {
    for ( let i = 0; i < 150 && ( viewer.tween || viewer._offT || viewer._ap.anim ); i ++ ) await wait( 30 );
    await nextFrame();
  };
  // the card rises 6 px as it appears and the sheet settles after a drag: measured at rest
  const still = async () => {
    await Promise.race( [ Promise.all( card.getAnimations().map( ( a ) => a.finished.catch( () => {} ) ) ), wait( 1500 ) ] );
    await nextFrame();
  };
  const drawerOpen = () => ! $( 'parts-drawer' ).hidden;
  const setDrawer = async ( open ) => { if ( drawerOpen() !== open ) $( 'parts-tab' ).click(); await nextFrame(); };
  // Enter or Space on a button: a click without a pointer (detail 0)
  const keyTap = ( el ) => el.dispatchEvent( new MouseEvent( 'click', { bubbles: true, cancelable: true, detail: 0 } ) );
  const esc = () => window.dispatchEvent( new KeyboardEvent( 'keydown', { key: 'Escape', bubbles: true, cancelable: true } ) );
  const setLangTo = async ( l ) => { document.querySelector( `#lang-seg button[data-lang="${ l }"]` ).click(); await nextFrame(); };
  const lang0 = app.state.lang;
  // the tip box's "More" of the card shown now (js/tips_view.js); it opens and closes per card
  const tipToggle = () => document.querySelector( '#card .tipbox-more-toggle' );
  const setTip = ( open ) => { const b = tipToggle(); if ( b && ( b.getAttribute( 'aria-expanded' ) === 'true' ) !== open ) b.click(); };
  const barB = stripBottom;
  const overlap = ( a, b ) => a.left < b.right - 0.5 && b.left < a.right - 0.5 && a.top < b.bottom - 0.5 && b.top < a.bottom - 0.5;
  const inside = ( r, c ) => r.top >= c.top - 1 && r.bottom <= c.bottom + 1 && r.left >= c.left - 1 && r.right <= c.right + 1 && r.height > 0;
  const visible = ( el ) => !! el && el.getClientRects().length > 0 && R( el ).height > 0;
  const coarse = matchMedia( '(hover: none), (pointer: coarse)' ).matches;
  const creditsOk = ( where ) => creditsInReach( o.credits ||= {}, where );
  // the buttons that show and the line under them (where it shows): inside the card and the window, no label cut, no
  // text under 13 px, 44 px high (the line: 44 px on a touch screen)
  // (the open sheet scrolls as one, "content first": the line at its end is measured scrolled into view)
  const controlsBad = () => {
    const c = R( card ), bad = [];
    for ( const b of [ ...btns, hint ].filter( visible ) ) {
      const at = card.scrollTop;
      if ( b === hint ) b.scrollIntoView( { block: 'nearest' } );
      const r = R( b );
      card.scrollTop = at;
      if ( ! inside( r, c ) || r.bottom > innerHeight + 0.5 || r.top < 0 ) bad.push( b.id + ' outside' );
      if ( b !== hint && b.scrollWidth > b.clientWidth + 0.5 ) bad.push( b.id + ' cut' );
      if ( parseFloat( getComputedStyle( b ).fontSize ) < 13 ) bad.push( b.id + ' text under 13 px' );
      if ( r.height < 43.5 && ( b !== hint || coarse ) ) bad.push( b.id + ' under 44 px' );
    }
    return bad;
  };
  const tapCanvas = ( x, y ) => {
    for ( const type of [ 'pointerdown', 'pointerup' ] ) {
      viewer.canvas.dispatchEvent( new PointerEvent( type, { pointerId: 62, pointerType: 'touch', isPrimary: true, clientX: x, clientY: y, button: 0, buttons: type === 'pointerup' ? 0 : 1, bubbles: true, cancelable: true, composed: true } ) );
    }
  };
  // a spot of the canvas with no part under it, in the free area and clear of every panel
  const emptySpot = () => {
    const r = R( viewer.canvas ), ins = viewer.insets;
    const panels = [ ...[ 'card', 'parts-drawer', 'rail', 'spread-amount' ].map( $ ).filter( visible ), ...stageControls() ].map( R );
    for ( const [ fx, fy ] of [ [ 0.1, 0.1 ], [ 0.9, 0.1 ], [ 0.1, 0.9 ], [ 0.9, 0.9 ], [ 0.5, 0.04 ], [ 0.04, 0.5 ], [ 0.96, 0.5 ] ] ) {
      const x = r.left + ins.left + fx * ( r.width - ins.left - ins.right ), y = r.top + ins.top + fy * ( r.height - ins.top - ins.bottom );
      if ( viewer.pick( x, y ) === null && ! panels.some( ( p ) => x >= p.left && x <= p.right && y >= p.top && y <= p.bottom ) ) return [ x, y ];
    }
    return null;
  };
  const shownBox = () => {
    const pts = viewer._shownPoints(), cam = viewer.camera, v = new THREE.Vector3();
    let x0 = Infinity, x1 = - Infinity, y0 = Infinity, y1 = - Infinity;
    cam.updateMatrixWorld();
    cam.updateProjectionMatrix();
    for ( let i = 0; i < pts.length; i += 3 ) {
      v.set( pts[ i ], pts[ i + 1 ], pts[ i + 2 ] ).applyMatrix4( viewer.root.matrixWorld ).project( cam );
      const px = ( v.x + 1 ) / 2 * viewer.width, py = ( 1 - v.y ) / 2 * viewer.height;
      x0 = Math.min( x0, px ); x1 = Math.max( x1, px ); y0 = Math.min( y0, py ); y1 = Math.max( y1, py );
    }
    return { x0, x1, y0, y1 };
  };
  const hiddenKey = () => [ ...viewer.parts.values() ].map( ( p ) => ( p.hidden ? 1 : 0 ) ).join( '' );
  // the page's rule: a tap on empty space changes nothing (selection, card, what is shown, camera,
  // spread, the sheet's height, the fold, the drawer)
  const emptyTap = async ( tag ) => {
    land();
    const p = emptySpot();
    if ( ! p ) return tag + ': no empty spot';
    const snap = () => ( { sel: viewer.selected, card: ! card.hidden, hidden: hiddenKey(), apart: viewer.apart.on, apartId: viewer.apart.id, sheet: app.sheet.height,
      folded: card.classList.contains( 'folded' ), drawer: drawerOpen(), h: Math.round( card.offsetHeight ) } );
    const a = snap(), q = viewer.camera.quaternion.clone(), pos = viewer.camera.position.clone();
    viewer.controls.enabled = false;
    try { tapCanvas( p[ 0 ], p[ 1 ] ); } finally { viewer.controls.enabled = true; }
    await nextFrame();
    const b = snap();
    const turned = viewer.camera.quaternion.angleTo( q ), moved = viewer.camera.position.distanceTo( pos );
    return J( a ) === J( b ) && turned < 1e-6 && moved < 1e-7 && ! viewer.tween ? '' : tag + ': ' + J( { a, b, turned, moved } );
  };
  // the whole skull's outline (or, shown: the parts shown) inside the free area, and how far its middle is from the free area's
  const outlineIn = ( shown ) => {
    const b = shown ? shownBox() : outlineBox( viewer ), ins = viewer.insets, W = viewer.width, H = viewer.height;
    return { ok: b.x0 >= ins.left - 1 && b.y0 >= ins.top - 1 && b.x1 <= W - ins.right + 1 && b.y1 <= H - ins.bottom + 1,
      box: [ b.x0, b.y0, b.x1, b.y1 ].map( Math.round ), ins: [ ins.left, ins.top, ins.right, ins.bottom ].map( Math.round ),
      dx: Math.round( ( b.x0 + b.x1 ) / 2 - ( ins.left + ( W - ins.left - ins.right ) / 2 ) ), dy: Math.round( ( b.y0 + b.y1 ) / 2 - ( ins.top + ( H - ins.top - ins.bottom ) / 2 ) ) };
  };
  // the spread button follows the viewer: pressed and "Put back" while spread, greyed while it cannot spread
  const apartButton = () => {
    const on = viewer.apart.on, word = ab.querySelector( '.apart-word' ).textContent;
    return { on, pressed: ab.getAttribute( 'aria-pressed' ), word: word === t( on ? 'together' : 'apart' ), disabled: ab.disabled, can: viewer.canApart() };
  };
  const apartSync = ( s ) => s.pressed === String( s.on ) && s.word && s.disabled === ( ! s.on && ! s.can );
  const long = document.createElement( 'div' );
  long.className = 'test-long';
  long.style.height = '1400px';
  try {
    viewer.select( null );
    viewer.showAll();
    viewer.reset( 0 );
    land();
    await setDrawer( false );

    // ---- the four buttons: Hide, Only this, Spread apart, Show all ----
    {
      app.pickFromList( 'frontal_bone' );
      // the cases below measure the Overview; the card keeps its tab from part to part, and an
      // earlier tap may have opened a landmark (the Landmarks tab) on a section with landmarks
      app.sectionCard?.showTab?.( 'overview' );
      setTip( false );
      await flight();
      await still();
      const f = o.buttons = { order: btns.map( ( b ) => b.id ), langs: {} };
      for ( const l of [ 'vi', 'en' ] ) {
        await setLangTo( l );
        await still();
        const four = btns.slice( 0, 4 ), tops = [ ...new Set( four.map( ( b ) => Math.round( R( b ).top ) ) ) ];
        f.langs[ l ] = { bad: controlsBad(), rows: tops.length, twoRows: document.querySelector( '#card .card-actions' ).classList.contains( 'two-rows' ),
          widths: btns.map( ( b ) => [ b.scrollWidth, b.clientWidth ] ) };
      }
      await setLangTo( lang0 );
      const rowsOk = ( l ) => ( wide ? f.langs[ l ].rows === 2 : f.langs[ l ].rows === ( f.langs[ l ].twoRows ? 2 : 1 ) );
      check( 'card: Hide, Only this, Spread apart, Show all (third: spread); every label whole, 13 px or more, 44 px high, inside the card, in both languages; '
        + ( wide ? 'two rows of two' : 'one row when they fit' ), J( f.order.slice( 0, 4 ) ) === J( [ 'btn-hide', 'btn-isolate', 'btn-apart', 'btn-showall' ] )
        && ! f.langs.vi.bad.length && ! f.langs.en.bad.length && rowsOk( 'vi' ) && rowsOk( 'en' ) && ( wide || innerWidth < 700 || ! f.langs.vi.twoRows ), J( f ) );
    }

    if ( wide ) {
      // ---- wide: the side card, its fold, the auto-fold ----
      const W = innerWidth, H = innerHeight, cw = parseFloat( getComputedStyle( document.documentElement ).getPropertyValue( '--card-w' ) ), low = matchMedia( app.FEW ).matches;
      {
        const c = R( card );
        const f = o.side = { card: [ c.left, c.top, c.right, c.bottom, c.width ].map( Math.round ), cw: Math.round( cw ), ins: { ...viewer.insets } };
        // (redesign) the window's right column, 31.5 % of its width but 320 to 420 px; the stage ends at its left edge
        check( 'side card (wide): the window\'s right column from top to bottom, 320 to 420 px wide; right inset = the card',
          Math.abs( c.width - cw ) <= 1 && cw >= 320 && cw <= 420 && c.top <= 0.5 && Math.abs( c.bottom - H ) <= 1 && Math.abs( c.right - W ) <= 1 && Math.abs( viewer.insets.right - cw ) <= 1.5, J( f ) );
      }
      // the user's fold: the chevron; a box of the head, the buttons and the line; the inset 0; framed again
      {
        const top0 = R( card ).top;
        foldBtn.click();
        await flight();
        await still();
        const c = R( card ), hr = R( document.querySelector( '#card .card-actions' ) );
        const f = o.fold = { folded: card.classList.contains( 'folded' ), body: visible( body ), top: [ Math.round( top0 ), Math.round( c.top ) ], bottom: Math.round( c.bottom ), buttonsBottom: Math.round( hr.bottom ),
          right: viewer.insets.right, expanded: foldBtn.getAttribute( 'aria-expanded' ), label: foldBtn.getAttribute( 'aria-label' ) === t( 'card_unfold' ), bad: controlsBad(), outline: outlineIn() };
        check( 'side card: the chevron folds it to its head and buttons (a box at the top right, the body gone), right inset 0, the part framed again in the wider area',
          f.folded && ! f.body && c.top >= top0 && c.top - top0 <= 16 && c.right <= W && c.width <= 340.5 && c.bottom - hr.bottom <= 16 && f.right === 0 && f.expanded === 'false' && f.label && ! f.bad.length && f.outline.ok, J( f ) );
        // the fold is for this visit only: nothing new in the saved settings
        const savedKeys = Object.keys( JSON.parse( app.savedSettings || '{}' ) );
        check( 'side card: the fold is not saved (no key of its own among the saved settings)', ! savedKeys.some( ( k ) => /card|fold$/i.test( k ) ), J( savedKeys ) );
        check( 'credits in reach (side card folded)', creditsOk( 'folded' ), J( o.credits ) );
        const e = await emptyTap( 'folded' );
        check( 'a tap on empty space keeps the folded card folded and everything else', ! e, e );
        // the user's fold lasts for the visit: another part, the card closed and opened again
        viewer.select( 'vomer' );
        land();
        const a1 = card.classList.contains( 'folded' );
        viewer.select( null );
        viewer.select( 'frontal_bone' );
        land();
        const a2 = card.classList.contains( 'folded' );
        // the name opens it again
        card.querySelector( '.card-title' ).click();
        await flight();
        const g = o.unfold = { kept: [ a1, a2 ], folded: card.classList.contains( 'folded' ), right: viewer.insets.right, expanded: foldBtn.getAttribute( 'aria-expanded' ) };
        check( 'side card: the user\'s fold stays for another part and a card opened again; a tap on the name opens it (inset back)',
          a1 && a2 && ! g.folded && Math.abs( g.right - cw ) <= 1.5 && g.expanded === 'true', J( g ) );
      }
      // the auto-fold at this width, from the numbers (free = the window less the rail, the list and the card)
      {
        const free = W - R( 'rail' ).right - ( matchMedia( app.PHONE ).matches ? W : W > 1180 ? 300 : 260 ) - cw;
        await setDrawer( true );
        await flight();
        const f = o.autoFold = { W, free: Math.round( free ), folds: free < 340, folded: card.classList.contains( 'folded' ), right: viewer.insets.right };
        check( 'side card: auto-fold at ' + W + ' px (free width ' + Math.round( free ) + ': ' + ( free < 340 ? 'folded' : 'not folded' ) + ')', f.folded === f.folds, J( f ) );
        check( 'credits in reach (drawer and side card open)', creditsOk( 'drawerSide' ), J( o.credits ) );
        await setDrawer( false );
      }
    } else {
      // ---- upright: the sheet ----
      const W = innerWidth, H = innerHeight;
      check( 'sheet: the first selection of the visit opened it at half', out.firstSheet === 'half', J( out.firstSheet ) );
      // (redesign) from the rail to the window's right edge, on the window's foot (a phone: on the bar); the views stand on it
      const phone = matchMedia( app.PHONE ).matches, foot = phone ? Math.round( R( 'rail' ).top ) : H, side = phone ? 0 : Math.round( R( 'rail' ).right );
      const place = ( tag ) => {
        const c = R( card ), hs = app.sheet.heights(), name = app.sheet.height, v = onPage( $( 'views' ) ) ? R( 'views' ) : null;
        return { tag, name, hs, c: [ c.left, c.top, c.right, c.bottom ].map( Math.round ), h: card.offsetHeight, views: v && [ v.top, v.bottom ].map( Math.round ), bottomInset: Math.round( viewer.insets.bottom ),
          ok: Math.abs( c.left - side ) <= 1 && Math.abs( c.right - W ) <= 1 && Math.abs( c.bottom - foot ) <= 1 && !! hs && Math.abs( card.offsetHeight - hs[ name ] ) <= 1
            && ( ! v || v.bottom <= c.top + 0.5 ) && Math.abs( viewer.insets.bottom - ( H - ( v ? v.top : c.top ) + 6 ) ) <= 1.5 };
      };
      // the stage's strips and the rail keep clear of the sheet at every height
      const clear = () => { const c = R( card ); return ! overlap( R( 'rail' ), c ) && stageControls().every( ( el ) => ! overlap( R( el ), c ) ); };
      let tallNow = false;
      // half: content-sized ("at most"), two columns when 700 px wide, the model's bottom inset from it
      {
        const p = place( 'half' ), hs = p.hs;
        // (redesign) the overview at the left, the open section (Landmarks, Relations or Notes) at the right
        const colA = document.querySelector( '#card .card-main' ), colB = document.querySelector( '#card .card-side' );
        const f = o.half = { ...p, two: card.classList.contains( 'two-col' ), cols: [ colA, colB ].map( ( e ) => ( visible( e ) ? [ R( e ).left, R( e ).right ].map( Math.round ) : null ) ), scroll: [ body.scrollHeight, body.clientHeight ], half46: phone ? hs.half : Math.round( H / 3 ) };
        card.classList.add( 'measuring' ); // the card's own height, set by its content
        f.natural = card.offsetHeight;
        card.classList.remove( 'measuring' );
        check( 'sheet: at half, from the rail to the window\'s edge, on its foot; the views on it; the model\'s bottom inset above the views', p.name === 'half' && p.ok, J( f ) );
        // a card longer than 46 % (the section card's Overview) already has tall; a short one has not
        tallNow = hs.tall !== null;
        check( 'sheet: heights are "at most": half no taller than its content and than a third of the height; tall only when the content is longer than half (' + ( tallNow ? 'long' : 'short' ) + ' card)',
          hs.peek < hs.half && hs.half <= f.half46 + 1 && hs.half <= f.natural + 1
          && ( tallNow ? Math.abs( hs.half - f.half46 ) <= 1 && f.natural > f.half46 : body.scrollHeight <= body.clientHeight + 1 ), J( f ) );
        check( 'sheet: two columns (the overview left, the open section right) when at least 700 px wide', card.offsetWidth < 700 ? ! f.two : f.two && !! f.cols[ 0 ] && ( ! f.cols[ 1 ] || f.cols[ 1 ][ 0 ] >= f.cols[ 0 ][ 1 ] - 1 ), J( f ) );
        check( 'sheet: the rail and the stage\'s strips keep clear of it; credits in reach (half)', clear() && creditsOk( 'half' ), J( o.credits ) );
        const e = await emptyTap( 'half' );
        check( 'a tap on empty space with the sheet at half changes nothing', ! e, e );
      }
      // peek: the chevron; the body gone, the buttons and the line still there
      {
        foldBtn.click();
        await still();
        const p = place( 'peek' );
        const f = o.peek = { ...p, body: visible( body ), bad: controlsBad(), expanded: foldBtn.getAttribute( 'aria-expanded' ), label: foldBtn.getAttribute( 'aria-label' ) === t( 'card_unfold' ) };
        check( 'sheet: the chevron takes it to peek: no body; the four buttons and the keep-hint line in view', p.name === 'peek' && p.ok && ! f.body && ! f.bad.length && f.expanded === 'false' && f.label, J( f ) );
        check( 'sheet: the rail, the strips and the credits at peek', clear() && creditsOk( 'peek' ), J( o.credits ) );
        const e = await emptyTap( 'peek' );
        check( 'a tap on empty space with the sheet at peek changes nothing', ! e, e );
        // the height used last is kept for the next part (never taller than half)
        viewer.select( 'vomer' );
        land();
        await still();
        const next = app.sheet.height;
        // (this part's own card: tall exists only when its content is longer than half, which is
        // now a fixed 46 % of the height: audit idea 3)
        const tallNext = app.sheet.heights().tall !== null;
        // the handle (keyboard: Enter or Space): the next height up, from the tallest back to peek
        const seq = [];
        for ( let i = 0; i < 3; i ++ ) { keyTap( handle ); await nextFrame(); seq.push( app.sheet.height ); }
        const chevron = [];
        for ( let i = 0; i < 2; i ++ ) { foldBtn.click(); await nextFrame(); chevron.push( app.sheet.height ); }
        f.after = { next, seq, chevron };
        check( 'sheet: the next part opens at the height used last (peek); the handle goes up and from the tallest back to peek; the chevron down to peek and from peek to half',
          next === 'peek' && J( seq ) === J( tallNext ? [ 'half', 'tall', 'peek' ] : [ 'half', 'peek', 'half' ] ) && J( chevron ) === J( tallNext ? [ 'half', 'peek' ] : [ 'peek', 'half' ] ), J( f.after ) );
        if ( app.sheet.height === 'peek' ) { keyTap( handle ); await still(); }
      }
      // a long body (made up for the test): tall exists; tall's top 140 px under the top bar; the
      // next part opens no taller than half
      {
        body.append( long );
        window.dispatchEvent( new Event( 'resize' ) );
        await nextFrame();
        const hs = app.sheet.heights(), views = $( 'views' ).offsetHeight + 18, tallWant = Math.round( foot - barB() - ( phone ? 120 : 140 + views ) );
        const f = o.long = { hs, half46: phone ? hs.half : Math.round( H / 3 ), tallWant, name: app.sheet.height };
        keyTap( handle );
        await still();
        const c = R( card );
        f.tall = { ...place( 'tall' ), top: Math.round( c.top ), want: Math.round( foot - tallWant ), bad: controlsBad(), scrolls: [ body, card ].some( ( e ) => e.scrollHeight > e.clientHeight + 1 ) };
        check( 'sheet: with a long body, half is a third of the height and tall leaves the model 140 px between the strip and the views; the body scrolls, the buttons and the line stay',
          Math.abs( hs.half - f.half46 ) <= 1 && Math.abs( hs.tall - tallWant ) <= 1 && f.name === 'half' && f.tall.name === 'tall' && f.tall.ok && Math.abs( c.top - f.tall.want ) <= 1
          && ! f.tall.bad.length && f.tall.scrolls, J( f ) );
        check( 'sheet: the rail, the strips and the credits when tall', clear() && creditsOk( 'tall' ), J( o.credits ) );
        const e = await emptyTap( 'tall' );
        check( 'a tap on empty space with the sheet tall changes nothing', ! e, e );
        viewer.select( 'frontal_bone' );
        land();
        await still();
        f.nextPart = app.sheet.height;
        check( 'sheet: after tall, the next part opens at half (never taller)', f.nextPart === 'half', J( f.nextPart ) );
        // the drawer and a tall sheet are never open together
        keyTap( handle );
        await nextFrame();
        const before = app.sheet.height;
        await setDrawer( true );
        await still();
        const withDrawer = app.sheet.height, seq = [];
        for ( let i = 0; i < 3; i ++ ) { keyTap( handle ); await nextFrame(); seq.push( app.sheet.height ); }
        const dr = R( 'parts-drawer' );
        f.drawer = { before, withDrawer, seq, drawerBottom: Math.round( dr.bottom ), sheetTop: Math.round( R( card ).top ) };
        const e2 = await emptyTap( 'drawer' );
        await setDrawer( false );
        f.drawer.closed = app.sheet.height;
        check( 'sheet: opening the drawer brings a tall sheet down to half; while it is open, no higher than half; the drawer ends above the sheet',
          before === 'tall' && withDrawer === 'half' && ! seq.includes( 'tall' ) && f.drawer.drawerBottom <= f.drawer.sheetTop + 0.5 && f.drawer.closed !== 'tall', J( f.drawer ) );
        check( 'a tap on empty space with the drawer and the sheet open changes nothing', ! e2, e2 );
        // the content shrinks again: tall no longer exists, the sheet snaps to the nearest
        keyTap( handle ); // (at most half while the drawer was open: now up)
        await nextFrame();
        if ( app.sheet.height !== 'tall' ) { keyTap( handle ); await nextFrame(); }
        const wasTall = app.sheet.height;
        long.remove();
        window.dispatchEvent( new Event( 'resize' ) );
        await nextFrame();
        f.shrunk = { wasTall, now: app.sheet.height, hs: app.sheet.heights(), ok: place( 'shrunk' ).ok };
        if ( tallNow ) check( 'sheet: when the content gets shorter but is still longer than half, tall stays', wasTall === 'tall' && f.shrunk.now === 'tall' && f.shrunk.hs.tall !== null && f.shrunk.ok, J( f.shrunk ) );
        else check( 'sheet: when the content gets shorter, a height that no longer exists snaps to the nearest', wasTall === 'tall' && f.shrunk.now === 'half' && f.shrunk.hs.tall === null && f.shrunk.ok, J( f.shrunk ) );
        if ( app.sheet.height === 'tall' ) { foldBtn.click(); await still(); if ( app.sheet.height === 'peek' ) { keyTap( handle ); await still(); } }
      }
      // "Only this": framed again when the sheet's height changes (the page's own framing); left
      // alone once the user moved the camera
      {
        viewer.isolate( 'frontal_bone' );
        await flight();
        const framed = viewer.framed;
        foldBtn.click(); // half -> peek
        const flying = !! viewer.tween;
        await flight();
        const a = outlineIn( true );
        viewer.nudge( 0.3, 0, 1 );
        await flight();
        const tgt = viewer.controls.target.clone(), q = viewer.camera.quaternion.clone();
        foldBtn.click(); // peek -> half
        const flying2 = !! viewer.tween;
        await flight();
        const f = o.onlyThis = { framed, flying, outline: a, framedAfterMove: viewer.framed, flying2, targetMm: + ( viewer.controls.target.distanceTo( tgt ) * 1000 ).toFixed( 3 ),
          turned: + viewer.camera.quaternion.angleTo( q ).toFixed( 6 ) };
        check( 'sheet: a part framed by "Only this" is framed again when the sheet\'s height changes; left alone after the user moved the camera',
          framed && flying && a.ok && Math.abs( a.dy ) <= 3 && Math.abs( a.dx ) <= 3 && ! f.framedAfterMove && ! flying2 && f.targetMm < 1e-3 && f.turned < 1e-6, J( f ) );
        viewer.showAll();
        await flight();
      }
      // the language: the heights worked out again; the buttons fit at peek and half; the handle
      // ends at least 6 px above the card's X and chevron (a press on the handle never lands on them)
      {
        const bad = [], gaps = {};
        for ( const l of [ 'vi', 'en' ] ) {
          await setLangTo( l );
          for ( const want of [ 'peek', 'half' ] ) {
            if ( app.sheet.height !== want ) { foldBtn.click(); await nextFrame(); }
            const p = place( l + ' ' + want );
            if ( ! p.ok || app.sheet.height !== want ) bad.push( J( p ) );
            const cb = controlsBad();
            if ( cb.length ) bad.push( l + ' ' + want + ': ' + cb.join( ',' ) );
            const hb = R( handle ).bottom;
            gaps[ l + ' ' + want ] = [ R( 'card-close' ).top - hb, R( foldBtn ).top - hb ].map( ( v ) => Math.round( v * 10 ) / 10 );
          }
        }
        await setLangTo( lang0 );
        check( 'sheet: in both languages the heights fit the content and the buttons and the line fit (peek, half)', ! bad.length, bad.join( '; ' ) );
        check( 'sheet: the handle ends at least 6 px above the card\'s X and chevron (peek, half, both languages)', Object.values( gaps ).every( ( g ) => g[ 0 ] >= 5.9 && g[ 1 ] >= 5.9 ), J( gaps ) );
      }
      // a drag of the handle changes only the transform while it moves: the strip under the sheet
      // (--sheet-under) is set once, at the press, not at every move
      {
        if ( app.sheet.height !== 'half' ) { foldBtn.click(); await nextFrame(); }
        const style = card.style, own = style.setProperty;
        let writes = 0;
        style.setProperty = function ( k, ...a ) { if ( k === '--sheet-under' ) writes ++; return own.call( this, k, ...a ); };
        const hr = R( handle ), x = hr.left + hr.width / 2, y = hr.top + hr.height / 2;
        const pe = ( type, yy ) => new PointerEvent( type, { pointerId: 64, pointerType: 'mouse', isPrimary: true, clientX: x, clientY: yy, button: 0, buttons: type === 'pointerup' ? 0 : 1, bubbles: true, cancelable: true, composed: true } );
        let moved = null;
        try {
          handle.dispatchEvent( pe( 'pointerdown', y ) );
          for ( let i = 1; i <= 10; i ++ ) { handle.dispatchEvent( pe( 'pointermove', y - 3 * i ) ); if ( i === 5 ) moved = card.style.transform; }
          handle.dispatchEvent( pe( 'pointerup', y - 30 ) );
        } finally { delete style.setProperty; }
        await still();
        const f = o.dragWrites = { writes, moved, after: app.sheet.height, transform: card.style.transform };
        check( 'sheet: during a drag only the transform changes (the strip under it set once per drag)', writes === 1 && /^translateY\(/.test( moved || '' ) && f.transform === '', J( f ) );
      }
    }

    // ---- "Spread apart": the button follows the viewer; the rows of its table ----
    {
      const rows = o.apartRows = {};
      const row = ( name, extra = {} ) => { const s = apartButton(); rows[ name ] = { ...s, ...extra }; return apartSync( s ); };
      let ok = true;
      // a press before the spread's preparation is done starts it when that is done (viewer.setApartSoon)
      const started = async () => { for ( let i = 0; i < 200 && viewer.apartPending; i ++ ) await wait( 25 ); };
      const on = async () => { if ( ! viewer.apart.on ) ab.click(); await started(); land(); await nextFrame(); };
      viewer.reset( 0 );
      app.pickFromList( 'mandible' );
      await flight();
      ok = row( 'selected' ) && rows.selected.on === false && ! rows.selected.disabled && ok;
      ab.click();
      await started();
      await nextFrame();
      ok = row( 'pressed' ) && rows.pressed.on && ok;
      const camQ = viewer.camera.quaternion.clone();
      await flight();
      const e = await emptyTap( 'spread' );
      ab.click();
      await flight();
      ok = row( 'again', { cam: + viewer.camera.quaternion.angleTo( camQ ).toFixed( 6 ) } ) && ! rows.again.on && rows.again.cam < 1e-6 && ok;
      check( 'spread button: "Spread apart", pressed and "Put back" while spread, back again; the camera stays', ok, J( rows ) );
      check( 'a tap on empty space while spread changes nothing', ! e, e );
      // the card's X, Escape, Hide on the selected part: everything goes back, the card closes
      const closes = {};
      for ( const how of [ 'x', 'escape', 'hide' ] ) {
        viewer.showAll();
        app.pickFromList( 'mandible' );
        await flight();
        await on();
        if ( how === 'x' ) $( 'card-close' ).click();
        else if ( how === 'escape' ) esc();
        else $( 'btn-hide' ).click();
        closes[ how ] = { on: viewer.apart.on, sel: viewer.selected, card: ! card.hidden, animating: !! viewer._ap.anim };
      }
      await flight();
      check( 'spread: the card\'s X, Escape and Hide on the selected part put everything back (animated) and close the card',
        Object.values( closes ).every( ( c ) => ! c.on && c.sel === null && ! c.card && c.animating ), J( closes ) );
      viewer.showAll();
      // Reset: the selection and the card stay, the button reads "Spread apart"
      app.pickFromList( 'mandible' );
      await flight();
      await on();
      document.querySelector( '#views button.reset' ).click();
      const reset = row( 'reset', { sel: viewer.selected, card: ! card.hidden } );
      await flight();
      check( 'spread: Reset puts everything back; the selection and the card stay; the button reads "Spread apart"', reset && ! rows.reset.on && rows.reset.sel === 'mandible' && rows.reset.card, J( rows.reset ) );
      // the eye of another part: the spread stays, nothing re-framed
      await on();
      await flight(); // (the spread's own framing, where the selected part itself comes to move: the mandible below the cranium that stays)
      const tgt = viewer.controls.target.clone();
      app.tree.ui.rows.get( 'vomer' ).eye.click();
      const eye = row( 'eyeOther', { flying: !! viewer.tween, hidden: viewer.parts.get( 'vomer' ).hidden } );
      app.tree.ui.rows.get( 'vomer' ).eye.click();
      check( 'spread: the eye of another part hides and shows it in its spread place; the spread stays, nothing re-framed',
        eye && rows.eyeOther.on && ! rows.eyeOther.flying && rows.eyeOther.hidden && ! viewer.parts.get( 'vomer' ).hidden && viewer.controls.target.distanceTo( tgt ) < 1e-9, J( rows.eyeOther ) );
      // fewer than two parts shown: at once off, the button off and greyed
      {
        const others = manifest.parts.map( ( p ) => p.id ).filter( ( id ) => id !== 'mandible' && id !== 'vomer' );
        viewer.setPartsHidden( others, true );
        land();
        const two = row( 'twoShown' );
        app.tree.ui.rows.get( 'vomer' ).eye.click();
        const one = row( 'oneShown', { t: viewer.apart.t, anim: !! viewer._ap.anim } );
        check( 'spread: fewer than two parts shown ends it at once; the button off and greyed', two && rows.twoShown.on && one && ! rows.oneShown.on && rows.oneShown.disabled
          && rows.oneShown.t === 0 && ! rows.oneShown.anim, J( [ rows.twoShown, rows.oneShown ] ) );
        viewer.showAll();
        await flight();
      }
      // Only this: everything back at once, then "Only this"; the button greyed
      app.pickFromList( 'mandible' );
      await flight();
      await on();
      $( 'btn-isolate' ).click();
      const iso = row( 'onlyThis', { t: viewer.apart.t, shown: viewer.shownCount() } );
      await flight();
      check( 'spread: "Only this" puts everything back at once; the button greyed', iso && ! rows.onlyThis.on && rows.onlyThis.disabled && rows.onlyThis.t === 0 && rows.onlyThis.shown === 1, J( rows.onlyThis ) );
      // Show all: the spread stays on
      $( 'btn-showall' ).click();
      await flight();
      await on();
      viewer.setPartsHidden( [ 'vomer' ], true );
      $( 'btn-showall' ).click();
      const sa = row( 'showAll', { vomer: viewer.parts.get( 'vomer' ).hidden } );
      await flight();
      check( 'spread: Show all brings hidden parts back; the spread stays on', sa && rows.showAll.on && ! rows.showAll.vomer, J( rows.showAll ) );
      // a pick on the model (on a moved part): re-centred on it, the camera does not move; a pick in the tree: re-centred
      {
        land();
        const id = [ 'maxilla_r', 'zygomatic_bone_l', 'frontal_bone', 'maxilla_l' ].find( ( x ) => { const s = viewer.toClient( viewer.partCenter( x ) ); return viewer.pick( s.x, s.y ) === x; } );
        const s = id && viewer.toClient( viewer.partCenter( id ) );
        const q = viewer.camera.quaternion.clone(), p = viewer.camera.position.clone();
        if ( s ) { viewer.controls.enabled = false; try { tapCanvas( s.x, s.y ); } finally { viewer.controls.enabled = true; } }
        const pick = row( 'pickModel', { id, centre: viewer.apart.id, sel: viewer.selected, flying: !! viewer.tween } );
        await flight();
        rows.pickModel.moved = + viewer.camera.position.distanceTo( p ).toFixed( 9 ) + viewer.camera.quaternion.angleTo( q );
        app.tree.ui.rows.get( 'occipital_bone' ).name.click();
        const tree = row( 'pickTree', { centre: viewer.apart.id, sel: viewer.selected } );
        await flight();
        check( 'spread: a tap on a moved part re-centres the spread on it (the camera stays); a pick in the tree re-centres it too',
          !! id && pick && rows.pickModel.on && rows.pickModel.centre === id && rows.pickModel.sel === id && rows.pickModel.moved < 1e-6
          && tree && rows.pickTree.on && rows.pickTree.centre === 'occipital_bone', J( [ rows.pickModel, rows.pickTree ] ) );
      }
      // a view button, the language: the spread stays
      document.querySelector( '#views button[data-view="left"]' ).click();
      await flight();
      const view = row( 'view' );
      await setLangTo( lang0 === 'vi' ? 'en' : 'vi' );
      const lang = row( 'lang' );
      await setLangTo( lang0 );
      check( 'spread: a view button and the language change nothing of it (button still "Put back")', view && lang && rows.view.on && rows.lang.on, J( [ rows.view, rows.lang ] ) );
      check( 'credits in reach (spread)', creditsOk( 'spread' ), J( o.credits ) );
      // nothing selected: the button off; greyed with stress copies
      viewer.select( null );
      await flight();
      check( 'spread: off with nothing selected', ! viewer.apart.on && card.hidden, J( apartButton() ) );
    }

    // ---- the toasts: between the insets, never over a button of the card, the drawer, the corner ----
    {
      const bad = [];
      const look = async ( tag ) => {
        ui.notice( 'A long notice for the test: it must wrap inside the free width and never cover a button of the card, the drawer or the corner strip, nor the frame-rate readout.', 0 );
        await nextFrame();
        const n = R( 'notice' );
        const targets = [ ...document.querySelectorAll( '#card button, #parts-drawer button, #parts-drawer input, #parts-tab, #corner a, #fps' ) ].filter( visible ).filter( ( e ) => ! e.closest( '[hidden]' ) );
        const hit = targets.filter( ( e ) => overlap( n, R( e ) ) ).map( ( e ) => e.id || e.className );
        const s = getComputedStyle( $( 'notice' ) );
        if ( hit.length || n.right > innerWidth + 0.5 || n.left < -0.5 || s.whiteSpace === 'nowrap' ) bad.push( tag + ': ' + hit.join( ',' ) + ' ' + J( [ n.left, n.top, n.right, n.bottom ].map( Math.round ) ) );
      };
      await look( 'nothing open' );
      app.pickFromList( 'frontal_bone' );
      await flight();
      await still();
      await look( 'card' );
      await setDrawer( true );
      await still();
      await look( 'card and drawer' );
      await setDrawer( false );
      if ( ! wide ) { foldBtn.click(); await still(); await look( 'peek' ); foldBtn.click(); await still(); }
      ui.notice( '', 1 );
      check( 'toasts never over a button of the card, the drawer, the tab or the corner strip, nor the readout; they wrap', ! bad.length, bad.join( '; ' ) );
    }
  } finally {
    long.remove();
    ui.notice( '', 1 );
    viewer.setApart( false, 0 );
    viewer.showAll();
    viewer.select( null );
    viewer.reset( 0 );
    land();
    await setDrawer( false );
    viewer.select( 'frontal_bone' );
    if ( card.classList.contains( 'folded' ) ) card.querySelector( '.card-title' ).click();
    setTip( false );
    viewer.select( null );
    await setLangTo( lang0 );
    window.dispatchEvent( new Event( 'resize' ) );
    await settle( viewer );
  }
}

// ---- the detail governor's own cases (simulated devices and corners; written with detail.js) ----
// Cases of the detail governor (js/detail.js): simulated devices and corners. No imports, no
// side effects, no clock and no Math.random: every case is the same on every run (the noisy
// devices use their own seeded generator).
// runDetailCases( { DetailGovernor, LEVELS, SCALES }, check, opts ): check( name, pass, detail ).
// opts.noise: the share of the noisy runs of cases 11 and 12 to run (1 = all: 2,000 and 500
// seeds; the page's self-test runs a smaller share to stay quick). opts.figures( name, value )
// gets the measured figures (counts, shares) for a report.
function runDetailCases( { DetailGovernor, LEVELS, SCALES }, check, opts ) {

  const TRI = { low: 39657, medium: 71594, full: 136583 }; // whole skull
  const MANDIBLE = { low: 5084, medium: 9416, full: 18834 };
  const CRANIAL = { low: 15113, medium: 27994, full: 55991 };
  const MIN = 60000;
  const noiseShare = opts && opts.noise > 0 ? Math.min( 1, opts.noise ) : 1;
  const figure = ( name, value ) => { if ( opts && opts.figures ) opts.figures( name, value ); };
  const make = ( extra ) => new DetailGovernor( { triangles: { ...TRI }, ...( extra || {} ) } );
  const same = ( a, b ) => JSON.stringify( a ) === JSON.stringify( b );
  const show = ( v ) => JSON.stringify( v );
  // Index of a level name (the level on screen).
  const idx = ( name ) => LEVELS.indexOf( name );
  // The lines at refresh 16.7 ms: R = 59.88, slow 44.91, trial 49.70, fast 53.89.

  // Feeds windows as the page would: the level on screen is always the wanted one and the
  // moving scale the governor's own. f( Lscreen, s, t ) gives the fps of the window that ends at
  // t. Returns the trace: one entry { t, L, s, mode } for every change of L, s or mode.
  function sim( gov, o ) {
    const ms = o.ms || 500;
    const shown = o.shown || TRI;
    const trace = [];
    let t = o.from || 0;
    let prev = gov.snapshot();
    let changes = 0;
    while ( t + ms <= o.until ) {
      t += ms;
      const level = gov.wanted( shown );
      const before = gov.snapshot();
      const fps = o.f( idx( level ), gov.s, t );
      const ret = gov.window( { fps, ms, level, scale: gov.scale, shown, refresh: o.refresh === undefined ? 16.7 : o.refresh, now: t } );
      const snap = gov.snapshot();
      if ( snap.L !== prev.L || snap.s !== prev.s || snap.mode !== prev.mode ) trace.push( { t, L: snap.L, s: snap.s, mode: snap.mode } );
      if ( snap.L !== before.L || snap.s !== before.s ) changes ++;
      if ( ret !== ( snap.L !== before.L || snap.s !== before.s ) ) trace.push( { t, bad: 'return value ' + ret } );
      if ( o.each ) o.each( before, snap, t, fps );
      prev = snap;
    }
    return { trace, changes, t };
  }
  const T = ( t, L, s, mode ) => ( { t, L, s, mode } );
  const expectTrace = ( name, got, want ) => check( name, same( got.trace, want ), 'got ' + show( got.trace ) + ' want ' + show( want ) );

  // A seeded generator (mulberry32): the noisy devices and the random monotone devices.
  const seeded = ( seed ) => {
    let a = seed | 0;
    return () => {
      a = ( a + 0x6D2B79F5 ) | 0;
      let x = a;
      x = Math.imul( x ^ ( x >>> 15 ), x | 1 );
      x ^= x + Math.imul( x ^ ( x >>> 7 ), x | 61 );
      return ( ( x ^ ( x >>> 14 ) ) >>> 0 ) / 4294967296;
    };
  };

  // ---- 1. Always 60: medium x1 -> full x1 after 4 s of evidence and a passed trial; stable.
  {
    const g = make();
    const r = sim( g, { f: () => 60, until: 6500 + 6 * MIN } );
    expectTrace( 'D1 always 60: trial of full after 4 s, kept, stable 6 min', r, [ T( 4000, 2, 2, 'trial' ), T( 6500, 2, 2, 'normal' ) ] );
    // (2026-12-23) a whole model with more triangles than the device should hold (js/main.js TRY_MOST): never tried, and a part alone
    // still in full; from an earlier visit that ended there, it stays
    const small = make( { most: 100000 } ), r2 = sim( small, { f: () => 60, until: 6 * MIN } );
    expectTrace( 'D1 always 60, full above the most for this device: never tried', r2, [] );
    check( 'D1 with a most: the mandible alone still in full', small.wanted( MANDIBLE ) === 'full', small.wanted( MANDIBLE ) );
    const kept = make( { most: 100000, start: { L: 2, s: 2 } } );
    check( 'D1 with a most: a visit that starts at full stays there', kept.wanted( TRI ) === 'full', kept.wanted( TRI ) );
  }

  // ---- 2. Limited by picture size: fps = min( 60, 33 / scale^2 ): 33 at x1, 58.67 at x0.75,
  // 60 at x0.6. x0.75 looks helped (58.67 >= 1.25 x 33), the control at x1 measures 33 again:
  // confirmed. Then full x0.75 is tried and kept; full x1 fails and is retried once per mark.
  {
    const g = make();
    const f = ( L, s ) => Math.min( 60, 33 / ( SCALES[ s ] * SCALES[ s ] ) );
    const r = sim( g, { f, until: 1820000 + 6 * MIN } );
    expectTrace( 'D2 picture-size limited: x0.75 confirmed by its control; ends full x0.75, scale 1 retried once per mark period (10, 20 min)', r, [
      T( 3000, 1, 1, 'verify' ), T( 6000, 1, 2, 'confirm' ), T( 9000, 1, 1, 'normal' ),
      T( 13000, 2, 1, 'trial' ), T( 15500, 2, 1, 'normal' ),
      T( 17000, 2, 2, 'trial' ), T( 18000, 2, 1, 'normal' ),
      T( 618000, 2, 2, 'trial' ), T( 619000, 2, 1, 'normal' ),
      T( 1819000, 2, 2, 'trial' ), T( 1820000, 2, 1, 'normal' ),
    ] );
    const sn = g.snapshot( 1820000 + 6 * MIN );
    const m = sn.marks.heavy[ '2,2' ];
    check( 'D2 third heavy mark lasts 40 min; medium x1 has one strike; save holds the counts', !! m && m.n === 3 && m.until === 1820000 + 40 * MIN && sn.marks.strikes[ '1,2' ] === 1 &&
      same( sn.save, { L: 2, s: 1, heavy: { '2,2': 3 }, useless: { scale: 0, level: 0 } } ), show( sn ) );
  }

  // ---- 3. Limited by triangles: 30 at medium, 55 at low, 14 at full, whatever the scale.
  // (D7.7f: from low x1, medium x0.75 and then medium x0.6 are the last candidates; each is
  // tried 4 s after the one before failed, fails too, and medium x0.6 blocks the other two until
  // its own mark ends; hand trace in RULES.md.)
  {
    const g = make();
    const f = ( L ) => [ 55, 30, 14 ][ L ];
    const r = sim( g, { f, until: 656000 + 6 * MIN } );
    expectTrace( 'D3 triangle limited: x0.75, x0.6 no gain, undone; low confirmed and kept; medium x1 retried after 8 s, heavy; medium x0.75 and x0.6 after 4 s each, heavy; all three once more; low x1 stable', r, [
      T( 3000, 1, 1, 'verify' ), T( 6000, 1, 0, 'verify' ), T( 9000, 1, 2, 'normal' ),
      T( 12000, 0, 2, 'verify' ), T( 15000, 1, 2, 'confirm' ), T( 18000, 0, 2, 'normal' ),
      T( 26000, 1, 2, 'trial' ), T( 27000, 0, 2, 'normal' ),
      T( 31000, 1, 1, 'trial' ), T( 32000, 0, 2, 'normal' ),
      T( 36000, 1, 0, 'trial' ), T( 37000, 0, 2, 'normal' ),
      T( 637000, 1, 2, 'trial' ), T( 638000, 0, 2, 'normal' ),
      T( 646000, 1, 1, 'trial' ), T( 647000, 0, 2, 'normal' ),
      T( 655000, 1, 0, 'trial' ), T( 656000, 0, 2, 'normal' ),
    ] );
    const sn = g.snapshot( 656000 );
    check( 'D3 marks: scale axis useless (set at 9 s), medium x1, x0.75 and x0.6 heavy twice', sn.marks.useless.scale && sn.marks.useless.scale.until === 9000 + 10 * MIN && sn.marks.heavy[ '1,2' ]?.n === 2 && sn.marks.heavy[ '1,2' ]?.until === 638000 + 20 * MIN
      && sn.marks.heavy[ '1,1' ]?.n === 2 && sn.marks.heavy[ '1,1' ]?.until === 647000 + 20 * MIN && sn.marks.heavy[ '1,0' ]?.n === 2 && sn.marks.heavy[ '1,0' ]?.until === 656000 + 20 * MIN, show( sn.marks ) );
  }

  // ---- 4. Nothing helps: fps 30 always. Both axes tried, both undone, at most 5 changes, stable;
  // the scale axis mark ends exactly at its end (9 s + 10 min).
  {
    const g = make();
    const r = sim( g, { f: () => 30, until: 609000 } );
    expectTrace( 'D4 nothing helps: both axes undone and useless, 5 changes, stable until the first mark ends', r, [
      T( 3000, 1, 1, 'verify' ), T( 6000, 1, 0, 'verify' ), T( 9000, 1, 2, 'normal' ),
      T( 12000, 0, 2, 'verify' ), T( 15000, 1, 2, 'normal' ),
      T( 609000, 1, 1, 'verify' ),
    ] );
    check( 'D4 at most 5 changes before the marks end', r.changes === 6 && r.trace.filter( ( e ) => e.t < 609000 ).length === 5, 'changes ' + r.changes );
  }

  // ---- 5. Capped at 30 by the device (refresh 33.3, fps 30): rises to full x1, stable.
  {
    const g = make();
    const r = sim( g, { f: () => 30, refresh: 33.3, until: 6500 + 6 * MIN } );
    expectTrace( 'D5 30 Hz cap: rises to full x1, stable', r, [ T( 4000, 2, 2, 'trial' ), T( 6500, 2, 2, 'normal' ) ] );
  }

  // ---- 6. wanted
  {
    const res = [];
    for ( let L = 0; L <= 2; L ++ ) {
      const g = make( { start: { L, s: 2 } } );
      res.push( [ g.wanted( MANDIBLE ), g.wanted( TRI ), g.wanted( CRANIAL ) ] );
    }
    check( 'D6 wanted: mandible full at every L; whole skull = governed; cranial full at medium, medium at low', same( res, [
      [ 'full', 'low', 'medium' ], [ 'full', 'medium', 'full' ], [ 'full', 'full', 'full' ] ] ), show( res ) );
  }

  // ---- 7. Windows of another state are ignored; shownChanged in VERIFY / TRIAL goes back without marks.
  {
    const g = make();
    const base = { fps: 20, ms: 500, shown: TRI, refresh: 16.7, now: 500 };
    const r1 = g.window( { ...base, level: 'full', scale: 1 } );
    const r2 = g.window( { ...base, level: 'medium', scale: 0.75 } );
    const r3 = g.window( { ...base, level: 'low', scale: 1 } );
    check( 'D7 windows at another level or scale are ignored', ! r1 && ! r2 && ! r3 && g.snapshot().evidenceN === 0, show( g.snapshot() ) );
    g.window( { ...base, level: 'medium', scale: 1 + 1e-7 } );
    check( 'D7 a scale within 1e-6 counts', g.snapshot().evidenceN === 1, show( g.snapshot() ) );

    const v = make();
    sim( v, { f: () => 20, until: 3000 } );
    const inVerify = v.snapshot().mode === 'verify' && v.s === 1;
    const back = v.shownChanged( 3100 );
    const sv = v.snapshot( 3100 );
    check( 'D7 shownChanged in VERIFY: back to medium x1, no marks', inVerify && back === true && sv.mode === 'normal' && sv.L === 1 && sv.s === 2 && sv.evidenceMs === 0 &&
      ! sv.marks.useless.scale && ! sv.marks.useless.level && same( sv.marks.strikes, {} ) && same( sv.marks.heavy, {} ), show( sv ) );

    const t = make();
    sim( t, { f: () => 60, until: 4000 } );
    const inTrial = t.snapshot().mode === 'trial' && t.L === 2;
    const back2 = t.shownChanged( 4100 );
    const st = t.snapshot( 4100 );
    check( 'D7 shownChanged in TRIAL: back to medium x1, no marks', inTrial && back2 === true && st.mode === 'normal' && st.L === 1 && st.s === 2 && same( st.marks.heavy, {} ) && same( st.marks.strikes, {} ), show( st ) );
    const r = sim( t, { f: () => 60, from: 4000, until: 8000 } );
    expectTrace( 'D7 after an abandoned trial the trial comes again after 4 s', r, [ T( 8000, 2, 2, 'trial' ) ] );
  }

  // ---- 8. Vsync steps: c = 4 + 28 x scale^2 x k; 60 at <= 16.7 ms, 30 at <= 33.3, else 20.
  // medium: x1 30, x0.75 30, x0.6 60; full: x0.6 60, x0.75 30.
  const vsync = ( L, s ) => {
    const c = 4 + 28 * SCALES[ s ] * SCALES[ s ] * [ 0.8, 0.9, 1 ][ L ];
    return c <= 16.7 ? 60 : c <= 33.3 ? 30 : 20;
  };
  {
    const lines = [];
    const g = make( { log: ( text ) => lines.push( text ) } );
    const r = sim( g, { f: vsync, until: 21000 + 6 * MIN } );
    expectTrace( 'D8 vsync: x0.75 no gain, second step x0.6 looks helped, confirmed by its control; full x0.6 kept; full x0.75 heavy; stable', r, [
      T( 3000, 1, 1, 'verify' ), T( 6000, 1, 0, 'verify' ), T( 9000, 1, 2, 'confirm' ), T( 12000, 1, 0, 'normal' ),
      T( 16000, 2, 0, 'trial' ), T( 18500, 2, 0, 'normal' ),
      T( 20000, 2, 1, 'trial' ), T( 21000, 2, 0, 'normal' ),
    ] );
    check( 'D8 log: one ASCII line per change of state', lines.length === r.trace.length && lines.every( ( l ) => /^detail: [\x20-\x7e]+$/.test( l ) ), show( lines ) );
    check( 'D8 log: the control lines as written', /^detail: looks helped 60\.0 \(before 30\.0\): control at medium x1$/.test( lines[ 2 ] ) && /^detail: confirmed \(control 30\.0\): keep medium x0\.6$/.test( lines[ 3 ] ), show( lines ) );
  }

  // ---- 9. Random monotone devices (seeded): at most 20 changes in 10 minutes (proof in
  // RULES.md; the second step after a refused control of D7.7b makes a kept reduction cost up to
  // 5 changes, but an axis still costs at most 6; the trials of D7.7f, a level up with the moving
  // picture one or two sizes smaller, make the trial phase cost at most 7: 19 in all), never more than
  // 6 s of evidence in VERIFY,
  // CONFIRM or TRIAL, never a kept
  // reduction that its control did not confirm.
  {
    let maxChanges = 0, worst = '', badChanges = '', badLong = '', badKeep = '', badEnd = '';
    const N = 240;
    for ( let seed = 1; seed <= N; seed ++ ) {
      const rng = seeded( seed * 7919 );
      const u = rng();
      const refresh = u < 0.7 ? 16.7 : u < 0.85 ? 33.3 : 8.33;
      const R = Math.min( 60, 1000 / refresh );
      const v = [ 0, 1, 2 ].map( () => [ 0, 1, 2 ].map( () => 10 + rng() * 65 ) );
      const quant = seed % 3 === 0;
      const table = [ 0, 1, 2 ].map( ( L ) => [ 0, 1, 2 ].map( ( s ) => {
        let m = Infinity;
        for ( let l = 0; l <= L; l ++ ) for ( let t = 0; t <= s; t ++ ) m = Math.min( m, v[ l ][ t ] );
        if ( quant ) m = m >= 60 ? 60 : m >= 30 ? 30 : m >= 20 ? 20 : 15;
        return Math.min( m, R );
      } ) );
      const start = { L: Math.floor( rng() * 3 ), s: Math.floor( rng() * 3 ) };
      const variable = seed % 2 === 1;
      const g = make( { start } );
      const fast = 0.9 * R, slow = 0.75 * R;
      let t = 0, changes = 0;
      while ( t < 10 * MIN ) {
        const ms = variable ? 300 + Math.floor( rng() * 500 ) : 500;
        t += ms;
        const before = g.snapshot();
        const level = g.wanted( TRI );
        const fps = table[ idx( level ) ][ g.s ];
        g.window( { fps, ms, level, scale: g.scale, shown: TRI, refresh, now: t } );
        const after = g.snapshot();
        if ( after.L !== before.L || after.s !== before.s ) changes ++;
        if ( after.mode !== 'normal' && after.evidenceMs > 6000 && ! badLong ) badLong = 'seed ' + seed + ' t ' + t;
        // A poorer state reached in NORMAL mode is a kept reduction: it must come from a control
        // that confirmed it (the reduced state beat the state left behind by 25 %, or is fast
        // while that one is slow).
        // (A failed trial going back is not a reduction.)
        if ( before.mode !== 'trial' && after.mode === 'normal' && ( after.L < before.L || after.s < before.s ) ) {
          const a = table[ before.L ][ before.s ], b = table[ after.L ][ after.s ];
          const ok = before.mode === 'confirm' && ( b >= 1.25 * a - 1e-9 || ( b >= fast - 1e-9 && a < slow ) );
          if ( ! ok && ! badKeep ) badKeep = 'seed ' + seed + ' t ' + t + ' from ' + show( before ) + ' kept ' + b + ' control ' + a;
        }
      }
      const end = g.snapshot();
      if ( end.mode !== 'normal' && end.evidenceMs > 6000 && ! badEnd ) badEnd = 'seed ' + seed;
      if ( changes > maxChanges ) { maxChanges = changes; worst = 'seed ' + seed + ' start ' + show( start ) + ' table ' + show( table ); }
      if ( changes > 20 && ! badChanges ) badChanges = 'seed ' + seed + ': ' + changes;
    }
    figure( 'D9 largest number of changes', maxChanges );
    check( 'D9 random monotone devices (' + N + '): at most 20 changes in 10 min', ! badChanges, badChanges || ( 'max ' + maxChanges + ' (' + worst + ')' ) );
    check( 'D9 never more than 6 s of evidence in VERIFY, CONFIRM or TRIAL', ! badLong && ! badEnd, badLong || badEnd || 'ok' );
    check( 'D9 never keeps a reduction that its control did not confirm', ! badKeep, badKeep || 'ok' );
  }

  // ---- 10. Marks end: after a failed trial the same state is tried again only after 10 minutes,
  // exactly when no mark blocks it any more, and after a second failure only after 20 more
  // minutes. (D7.7f: full x0.75 and full x0.6 are the last candidates of medium x1 and fail too;
  // the mark of full x0.6, which also covers the other two, ends last; hand trace in RULES.md.)
  {
    const g = make();
    const f = ( L ) => L <= 1 ? 60 : 30;
    const r = sim( g, { f, until: 1853000 + MIN } );
    expectTrace( 'D10 failed trials retried exactly when no mark blocks them any more (10 min, then 20 min)', r, [
      T( 4000, 2, 2, 'trial' ), T( 5000, 1, 2, 'normal' ),
      T( 9000, 2, 1, 'trial' ), T( 10000, 1, 2, 'normal' ),
      T( 14000, 2, 0, 'trial' ), T( 15000, 1, 2, 'normal' ),
      T( 615000, 2, 2, 'trial' ), T( 616000, 1, 2, 'normal' ),
      T( 624000, 2, 1, 'trial' ), T( 625000, 1, 2, 'normal' ),
      T( 633000, 2, 0, 'trial' ), T( 634000, 1, 2, 'normal' ),
      T( 1834000, 2, 2, 'trial' ), T( 1835000, 1, 2, 'normal' ),
      T( 1843000, 2, 1, 'trial' ), T( 1844000, 1, 2, 'normal' ),
      T( 1852000, 2, 0, 'trial' ), T( 1853000, 1, 2, 'normal' ),
    ] );
    const h = make();
    sim( h, { f, until: 5000 } );
    const a = h.snapshot( 604999 ).marks.heavy[ '2,2' ], b = h.snapshot( 605000 ).marks.heavy[ '2,2' ];
    check( 'D10 a mark blocks until 1 ms before its end and not at its end', a?.active === true && b?.active === false && h.snapshot().marks.strikes[ '2,2' ] === 1, show( [ a, b ] ) );
  }

  // ---- Noisy devices (cases 11 and 12): each 500 ms window reports the true rate times a factor
  // drawn evenly from [ lo, hi ]. Returns counts over the seeds: ended with a reduction kept,
  // ever kept one (settled, in NORMAL mode, in a state poorer than the start medium x1), and the
  // committed scale index at the end (the state a judgement in progress would go back to).
  const noisy = ( seeds, minutes, lo, hi, trueRate ) => {
    let endKept = 0, everKept = 0, maxChanges = 0;
    const endScale = [ 0, 0, 0 ];
    for ( let seed = 1; seed <= seeds; seed ++ ) {
      const rng = seeded( seed * 104729 + Math.round( lo * 1000 ) );
      const g = make();
      let t = 0, kept = false, changes = 0;
      while ( t < minutes * MIN ) {
        t += 500;
        const s0 = g.s;
        const level = g.wanted( TRI );
        const fps = trueRate( idx( level ), s0 ) * ( lo + ( hi - lo ) * rng() );
        if ( g.window( { fps, ms: 500, level, scale: g.scale, shown: TRI, refresh: 16.7, now: t } ) ) changes ++;
        if ( g.mode === 'normal' && ( g.L < 1 || g.s < 2 ) ) kept = true;
      }
      const sn = g.snapshot();
      const at = sn.mode === 'verify' || sn.mode === 'confirm' ? sn.probe.from : sn.mode === 'trial' ? sn.trialOf.from : sn;
      if ( at.L < 1 || at.s < 2 ) endKept ++;
      if ( kept ) everKept ++;
      endScale[ at.s ] ++;
      maxChanges = Math.max( maxChanges, changes );
    }
    return { seeds, endKept, everKept, endScale, maxChanges };
  };

  // ---- 11. Nothing helps, with noise: 12.3 fps in every state.
  {
    const seeds = Math.max( 1, Math.round( 2000 * noiseShare ) );
    const flat = () => 12.3;
    const a = noisy( seeds, 60, 0.88, 1.12, flat );
    const b = noisy( seeds, 60, 0.8, 1.2, flat );
    const c = noisy( seeds, 60, 0.65, 1.35, flat );
    figure( 'D11 factors 0.88 to 1.12', a );
    figure( 'D11 factors 0.8 to 1.2', b );
    figure( 'D11 factors 0.65 to 1.35 (no pass mark)', c );
    check( 'D11 nothing helps, noise 0.88 to 1.12 (' + seeds + ' seeds x 60 min): no run ends with a reduction kept; kept ever in under 0.2 % of runs',
      a.endKept === 0 && a.everKept < 0.002 * seeds, show( a ) );
    check( 'D11 the same with noise 0.8 to 1.2: no run ends with a reduction kept; kept ever in under 0.2 % of runs',
      b.endKept === 0 && b.everKept < 0.002 * seeds, show( b ) );
  }

  // ---- 12. Real gain, with noise: 20 fps at x1, 32 at x0.75, 50 at x0.6, whatever the level.
  {
    const seeds = Math.max( 1, Math.round( 500 * noiseShare ) );
    const r = noisy( seeds, 10, 0.8, 1.2, ( L, s ) => [ 50, 32, 20 ][ s ] );
    figure( 'D12 picture-size limited, factors 0.8 to 1.2', r );
    check( 'D12 real gain with noise (' + seeds + ' seeds x 10 min): at least 95 % hold a scale below 1', r.endScale[ 0 ] + r.endScale[ 1 ] >= 0.95 * seeds, show( r ) );
  }

  // ---- 13. Drift: the device gets faster on its own, whatever the state: 20 fps rising evenly to
  // 60 over the first 40 s, then 60. The x0.6 step looks helped (27.75 against 21.75 before),
  // but its control at x1 measures 30.75: not confirmed. The evidence stays, so the next window
  // tries the level (31.25 slow): no gain. Full comes once the device is fast.
  {
    const g = make();
    const f = ( L, s, t ) => 20 + 40 * Math.min( t, 40000 ) / 40000;
    const r = sim( g, { f, until: 6 * MIN } );
    expectTrace( 'D13 drift: the reduction is not confirmed, the level step shows no gain; ends full x1', r, [
      T( 3000, 1, 1, 'verify' ), T( 6000, 1, 0, 'verify' ), T( 9000, 1, 2, 'confirm' ), T( 12000, 1, 2, 'normal' ),
      T( 12500, 0, 2, 'verify' ), T( 15500, 1, 2, 'normal' ),
      T( 36000, 2, 2, 'trial' ), T( 38500, 2, 2, 'normal' ),
    ] );
    check( 'D13 ends at full x1', g.L === 2 && g.s === 2 && g.mode === 'normal', show( g.snapshot() ) );
  }

  // ---- 14. A slow spell: 30 fps for the first 4 s of windows, then 60 for ever. The step to
  // x0.75 looks helped (50 against 30), the control at x1 measures 60: not confirmed.
  {
    const g = make();
    const f = ( L, s, t ) => t <= 4000 ? 30 : 60;
    const r = sim( g, { f, until: 6 * MIN } );
    expectTrace( 'D14 slow spell: the reduction is not confirmed; full x1 follows', r, [
      T( 3000, 1, 1, 'verify' ), T( 6000, 1, 2, 'confirm' ), T( 9000, 1, 2, 'normal' ),
      T( 10000, 2, 2, 'trial' ), T( 12500, 2, 2, 'normal' ),
    ] );
    const sn = g.snapshot( 6 * MIN );
    check( 'D14 the scale axis is useless for 10 minutes from 9 s', sn.marks.useless.scale && sn.marks.useless.scale.active && sn.marks.useless.scale.until === 9000 + 10 * MIN && sn.save.useless.scale === 1, show( sn.marks ) );

    // D7.7b: the control is fast, so no second step is taken: it stays at x1
    const lines4 = [];
    const h4 = make( { log: ( text ) => lines4.push( text ) } );
    sim( h4, { f, until: 9000 } );
    check( 'D14 4 s spell: log says not confirmed (control 60.0, reduced 50.0): stay, no second step',
      lines4[ 2 ] === 'detail: not confirmed (control 60.0, reduced 50.0): stay at medium x1, scale axis useless' && h4.L === 1 && h4.s === 2, show( lines4 ) );

    // A spell of exactly 3 s (6 windows of 30, then 60): x0.75 measures 60, which is fast, and so
    // is the control at x1. "B fast" alone must not keep B: the second rule needs A still slow.
    const lines = [];
    const h = make( { log: ( text ) => lines.push( text ) } );
    const r2 = sim( h, { f: ( L, s, t ) => t <= 3000 ? 30 : 60, until: 6 * MIN } );
    expectTrace( 'D14 3 s spell: B fast and the control fast too: not confirmed; full x1 follows', r2, [
      T( 3000, 1, 1, 'verify' ), T( 6000, 1, 2, 'confirm' ), T( 9000, 1, 2, 'normal' ),
      T( 10000, 2, 2, 'trial' ), T( 12500, 2, 2, 'normal' ),
    ] );
    check( 'D14 3 s spell: log says not confirmed (control 60.0, reduced 60.0); scale axis useless',
      lines[ 2 ] === 'detail: not confirmed (control 60.0, reduced 60.0): stay at medium x1, scale axis useless' && h.snapshot().save.useless.scale === 1, show( lines ) );
  }

  // ---- 15. Counts carried over from an earlier visit.
  {
    // full x1 failed twice before: blocked for 10 minutes from the first call (t = 500; D7.7f:
    // a carried heavy count arms 10 minutes whatever it is), then tried with 8 s of evidence (it
    // has one strike), passes, and forgets its mark and strike. Meanwhile full x0.75, the last
    // candidate of medium x1, is tried after 4 s and kept.
    const g = make( { start: { L: 1, s: 2, heavy: { '2,2': 2 } } } );
    const s0 = g.snapshot();
    const r = sim( g, { f: () => 60, until: 603000 + 6 * MIN } );
    expectTrace( 'D15 heavy 2,2 counted 2: full x0.75 meanwhile; full x1 tried 10 min after the first call, passes', r, [
      T( 4000, 2, 1, 'trial' ), T( 6500, 2, 1, 'normal' ), T( 600500, 2, 2, 'trial' ), T( 603000, 2, 2, 'normal' ) ] );
    const s1 = g.snapshot();
    check( 'D15 the carried count is saved until it is armed; a passed trial removes mark and strike', same( s0.save.heavy, { '2,2': 2 } ) && same( s1.save.heavy, {} ) && ! s1.marks.strikes[ '2,2' ],
      show( [ s0.save, s1.save, s1.marks ] ) );

    // the scale axis was useless once before, on the device of case 12 without noise: for the
    // first 10 minutes only the level axis is tried (and given up), then the scale reductions are
    // tried, confirmed, and the useless count of the scale axis is 0 again.
    const h = make( { start: { L: 1, s: 2, useless: { scale: 1 } } } );
    const f = ( L, s ) => [ 50, 32, 20 ][ s ];
    const r2 = sim( h, { f, until: 615500 + 6 * MIN } );
    expectTrace( 'D15 useless scale counted 1: scale left alone for 10 min, then x0.75 and x0.6 confirmed', r2, [
      T( 3000, 0, 2, 'verify' ), T( 6000, 1, 2, 'normal' ),
      T( 600500, 1, 1, 'verify' ), T( 603500, 1, 2, 'confirm' ), T( 606500, 1, 1, 'normal' ),
      T( 609500, 1, 0, 'verify' ), T( 612500, 1, 1, 'confirm' ), T( 615500, 1, 0, 'normal' ),
    ] );
    const sh = h.snapshot();
    check( 'D15 save: scale useless 0 after the confirmation; the level count stays', same( sh.save, { L: 1, s: 0, heavy: {}, useless: { scale: 0, level: 1 } } ) && sh.marks.useless.scale === null, show( sh.save ) );

    // A carried useless count of 2 (an earlier visit of 10 minutes or more on which nothing
    // helped) blocks the axis for the first 10 minutes only, not 20: the same trace as count 1.
    // A 20 minute block would cover the whole of a 20 minute visit, every visit, for good.
    const h2 = make( { start: { L: 1, s: 2, useless: { scale: 2 } } } );
    const r2b = sim( h2, { f, until: 615500 + 6 * MIN } );
    expectTrace( 'D15 useless scale counted 2: still left alone for 10 min only, then x0.75 and x0.6 confirmed', r2b, [
      T( 3000, 0, 2, 'verify' ), T( 6000, 1, 2, 'normal' ),
      T( 600500, 1, 1, 'verify' ), T( 603500, 1, 2, 'confirm' ), T( 606500, 1, 1, 'normal' ),
      T( 609500, 1, 0, 'verify' ), T( 612500, 1, 1, 'confirm' ), T( 615500, 1, 0, 'normal' ),
    ] );
    check( 'D15 count 2: save scale useless 0 after the confirmation', same( h2.snapshot().save, { L: 1, s: 0, heavy: {}, useless: { scale: 0, level: 1 } } ), show( h2.snapshot().save ) );

    // Nothing helps (30 fps everywhere), carried useless counts 2 and 3: both axes wait 10
    // minutes from the first call (t = 500), are tried once more, fail, and their next marks are
    // numbers 3 and 4 (40 and 80 minutes).
    const n2 = make( { start: { L: 1, s: 2, useless: { scale: 2, level: 3 } } } );
    const rn = sim( n2, { f: () => 30, until: 612500 + 5 * MIN } );
    expectTrace( 'D15 nothing helps, useless counted 2 and 3: tried again after 10 min, fail, marks 3 and 4', rn, [
      T( 600500, 1, 1, 'verify' ), T( 603500, 1, 0, 'verify' ), T( 606500, 1, 2, 'normal' ),
      T( 609500, 0, 2, 'verify' ), T( 612500, 1, 2, 'normal' ),
    ] );
    const sn2 = n2.snapshot( 612500 + 5 * MIN );
    check( 'D15 nothing helps: scale mark n 3 for 40 min, level mark n 4 for 80 min; saved 3 and 4',
      sn2.marks.useless.scale?.n === 3 && sn2.marks.useless.scale.until === 606500 + 40 * MIN && sn2.marks.useless.level?.n === 4 && sn2.marks.useless.level.until === 612500 + 80 * MIN
      && same( sn2.save.useless, { scale: 3, level: 4 } ), show( sn2.marks ) );

    // a carried heavy state has one strike: a confirmed reduction from it makes it heavy again,
    // as number n + 1 (D7.7f: after full x0.75 failed, full x0.6, the last candidate of medium
    // x0.75, is tried and fails too)
    const k = make( { start: { L: 1, s: 2, heavy: { '1,2': 1 } } } );
    const fk = ( L, s ) => ( L === 1 && s === 2 ) || L === 2 ? 30 : 60;
    const r3 = sim( k, { f: fk, until: 19000 + 5 * MIN } );
    expectTrace( 'D15 carried heavy 1,2 (one strike): the confirmed reduction from it is its second strike', r3, [
      T( 3000, 1, 1, 'verify' ), T( 6000, 1, 2, 'confirm' ), T( 9000, 1, 1, 'normal' ),
      T( 13000, 2, 1, 'trial' ), T( 14000, 1, 1, 'normal' ),
      T( 18000, 2, 0, 'trial' ), T( 19000, 1, 1, 'normal' ),
    ] );
    const sk = k.snapshot( 19000 );
    check( 'D15 heavy 1,2 now n 2 for 20 min from 9 s', sk.marks.heavy[ '1,2' ]?.n === 2 && sk.marks.heavy[ '1,2' ]?.until === 9000 + 20 * MIN && same( sk.save.heavy, { '1,2': 2, '2,1': 1, '2,0': 1 } ), show( sk.marks ) );

    // armed at the first call that carries a numeric now, whichever it is
    const m = make( { start: { heavy: { '2,2': 1 }, useless: { level: 2 } } } );
    m.window( { fps: 60, ms: 500, level: 'medium', scale: 1, shown: TRI, refresh: 16.7 } ); // no now: not armed
    const m0 = m.snapshot( 0 );
    m.shownChanged( 7000 );
    const m1 = m.snapshot( 7000 );
    check( 'D15 carried marks are armed at the first call with a numeric now (here shownChanged at 7 s); a useless count of 2 for 10 minutes',
      same( m0.marks.heavy, {} ) && m0.marks.useless.level === null && same( m0.save.useless, { scale: 0, level: 2 } ) &&
      m1.marks.heavy[ '2,2' ]?.until === 7000 + 10 * MIN && m1.marks.strikes[ '2,2' ] === 1 && m1.marks.useless.level?.until === 7000 + 10 * MIN && m1.marks.useless.level?.n === 2,
      show( [ m0.marks, m1.marks ] ) );
    const q = make( { start: { useless: { scale: 30 } } } );
    q.setAvailable( 'full', true, 100 );
    const sq = q.snapshot( 100 );
    check( 'D15 a carried count above 9 counts as 9 (a useless mark is armed for 10 minutes whatever its count); setAvailable arms too', sq.marks.useless.scale?.n === 9 && sq.marks.useless.scale?.until === 100 + 10 * MIN && sq.save.useless.scale === 9, show( sq.marks ) );
  }

  // ---- 16. Malformed carried counts: ignored piece by piece, no exception, the state intact.
  {
    const heavies = [ undefined, null, 'x', 5, true, [], [ 1, 2 ], { '9,9': 1, '2,2': - 3, '1,1': 2.5, '2,1': 40, '0,0': '1', ' 1,1': 1, '1,1 ': 1, '1,1,1': 1, '1;1': 1, '0,1': 1, '1,0': 0, '0,2': NaN, '2,0': Infinity, '1,2': null, '2,2': {} },
      JSON.parse( '{"__proto__":1,"constructor":2,"0,0":3}' ), Object.create( { '1,1': 2 } ) ];
    const uselesses = [ undefined, null, 7, 'x', [ 1, 2 ], { scale: 0, level: 3 }, { scale: '1', level: - 1 }, { scale: 1.5, level: 12 }, { foo: 1, scale: 2 }, Object.create( { scale: 2 } ) ];
    const want = [ {}, {}, {}, {}, {}, {}, {}, { '2,1': 9, '0,1': 1 }, { '0,0': 3 }, {} ];
    const wantU = [ [ 0, 0 ], [ 0, 0 ], [ 0, 0 ], [ 0, 0 ], [ 0, 0 ], [ 0, 3 ], [ 0, 0 ], [ 0, 9 ], [ 2, 0 ], [ 0, 0 ] ];
    let bad = '';
    heavies.forEach( ( hv, i ) => uselesses.forEach( ( us, j ) => {
      try {
        const g = make( { start: { L: 0, s: 1, heavy: hv, useless: us } } );
        const sv = g.snapshot().save;
        const wantSave = { L: 0, s: 1, heavy: want[ i ], useless: { scale: wantU[ j ][ 0 ], level: wantU[ j ][ 1 ] } };
        if ( ! same( sv, wantSave ) && ! bad ) bad = 'heavy ' + i + ' useless ' + j + ': ' + show( sv ) + ' want ' + show( wantSave );
        sim( g, { f: () => 20, until: 20000 } ); // and it still governs
      } catch ( e ) { if ( ! bad ) bad = 'heavy ' + i + ' useless ' + j + ': ' + e; }
    } ) );
    let thrown = '';
    try {
      const nasty = { L: 2, s: 0, get heavy() { throw new Error( 'no' ); }, get useless() { throw new Error( 'no' ); } };
      const g = make( { start: nasty } );
      if ( g.L !== 2 || g.s !== 0 || ! same( g.snapshot().save, { L: 2, s: 0, heavy: {}, useless: { scale: 0, level: 0 } } ) ) thrown = show( g.snapshot().save );
    } catch ( e ) { thrown = String( e ); }
    check( 'D16 malformed carried counts are ignored piece by piece; no exception; L and s intact', ! bad && ! thrown, bad || thrown );
  }

  // ---- 17. 'confirm' corners.
  {
    // a device on which x0.75 is twice as fast: the control comes at 6 s
    const twice = ( L, s ) => s === 2 ? 20 : 40;
    const a = make();
    sim( a, { f: twice, until: 6000 } );
    const sa = a.snapshot();
    const inConfirm = sa.mode === 'confirm' && sa.L === 1 && sa.s === 2 && sa.probe.axis === 'scale' && sa.probe.after === 40 && sa.probe.before === 20 && same( sa.probe.to, { L: 1, s: 1 } );
    // a window measured in the reduced state (x0.75) during the control is ignored
    const rB = a.window( { fps: 40, ms: 500, level: 'medium', scale: 0.75, shown: TRI, refresh: 16.7, now: 6500 } );
    const ign = rB === false && a.snapshot().evidenceN === 0 && a.mode === 'confirm';
    const back = a.shownChanged( 6600 );
    const sb = a.snapshot( 6600 );
    check( 'D17 in confirm: probe has after and to; a window of the reduced state is ignored; shownChanged ends the control without marks, state stays',
      inConfirm && ign && back === false && sb.mode === 'normal' && sb.L === 1 && sb.s === 2 && sb.evidenceMs === 0 && ! sb.marks.useless.scale && same( sb.marks.strikes, {} ),
      show( [ sa, sb ] ) );

    // the level axis: low twice as fast; during its control, Low becomes unavailable
    const lv = ( L ) => L === 0 ? 40 : 20;
    const b = make( { start: { L: 1, s: 0 } } );
    sim( b, { f: lv, until: 6000 } );
    const wasB = b.mode === 'confirm' && b.L === 1 && b.s === 0;
    const rLow = b.window( { fps: 40, ms: 500, level: 'low', scale: 0.6, shown: TRI, refresh: 16.7, now: 6500 } );
    const rAv = b.setAvailable( 'low', false, 6600 );
    const sl = b.snapshot( 6600 );
    check( 'D17 level control: a window at Low is ignored; Low unavailable: normal, state stays, level axis useless',
      wasB && rLow === false && rAv === false && sl.mode === 'normal' && sl.L === 1 && sl.s === 0 && sl.marks.useless.level && sl.marks.useless.level.until === 6600 + 10 * MIN,
      show( sl ) );

    // scale control: another level lost changes nothing; the governed level lost: the control is
    // left without marks and the nearest level below is governed
    const c = make();
    sim( c, { f: twice, until: 6000 } );
    const r1 = c.setAvailable( 'full', false, 6100 );
    const stay = r1 === false && c.mode === 'confirm';
    const r2 = c.setAvailable( 'medium', false, 6200 );
    const sc = c.snapshot( 6200 );
    check( 'D17 scale control: Full lost changes nothing; the governed level lost: control dropped without marks, governs low',
      stay && r2 === true && sc.mode === 'normal' && sc.L === 0 && sc.s === 2 && ! sc.marks.useless.scale && ! sc.marks.useless.level, show( sc ) );

    // a control that does not confirm keeps its evidence: the next slow window moves to the level
    // axis at once (9.5 s), without waiting 3 s again. Started at x0.75, so that the reduction
    // refused is x0.6 and no second step exists (D7.7b).
    const d = make( { start: { L: 1, s: 1 } } );
    const r = sim( d, { f: ( L, s, t ) => t <= 3000 ? 20 : 40, until: 9500 } );
    expectTrace( 'D17 not confirmed: evidence kept, the next slow window tries the level axis', r, [
      T( 3000, 1, 0, 'verify' ), T( 6000, 1, 1, 'confirm' ), T( 9000, 1, 1, 'normal' ), T( 9500, 0, 1, 'verify' ),
    ] );
    const sd = d.snapshot( 9500 );
    check( 'D17 not confirmed: scale axis useless, no strike', sd.marks.useless.scale && sd.marks.useless.scale.until === 9000 + 10 * MIN && same( sd.marks.strikes, {} ), show( sd.marks ) );
    // the same device from x1: the control (40) is slow and x0.75 has a step below, so x0.6 is
    // tried against the control (D7.7b); it shows no gain, the axis is given up (evidence cleared
    // by the change back), and the level axis follows 3 s later
    const d2 = make();
    const r2b = sim( d2, { f: ( L, s, t ) => t <= 3000 ? 20 : 40, until: 18000 + 5 * MIN } );
    expectTrace( 'D17 from x1: refused x0.75 is followed by x0.6, no gain, then the level axis', r2b, [
      T( 3000, 1, 1, 'verify' ), T( 6000, 1, 2, 'confirm' ), T( 9000, 1, 0, 'verify' ), T( 12000, 1, 2, 'normal' ),
      T( 15000, 0, 2, 'verify' ), T( 18000, 1, 2, 'normal' ),
    ] );

    // confirmed by "fast while the control is slow": x1 at 44.5 (slow, under 44.91) and x0.75 at
    // 55 (fast, over 53.89, but under 1.25 x 44.5 = 55.6): kept by the second rule only.
    const e = make();
    const re = sim( e, { f: ( L, s ) => s === 2 ? 44.5 : 55, until: 9000 } );
    expectTrace( 'D17 confirmed because the reduced state is fast and the control slow', re, [ T( 3000, 1, 1, 'verify' ), T( 6000, 1, 2, 'confirm' ), T( 9000, 1, 1, 'normal' ) ] );
  }

  // ---- 18. (D7.7b) A first step that its control did not confirm, while the control is under
  // the trial line, is followed by the second step on the same axis, judged against the control
  // figure.
  // Hand traces in RULES.md.
  {
    // the checker's device: fps = 3000 / ( level cost 25, 40, 70 + 30 x scale^2 ): medium x1
    // 42.86, x0.75 52.75, x0.6 59.06; low x1 54.55; full x0.6 37.13
    const dev = ( L, s ) => Math.min( 60, 3000 / ( [ 25, 40, 70 ][ L ] + 30 * SCALES[ s ] * SCALES[ s ] ) );
    // windows by hand: a low 'before' (41.5), x0.75 at 52 (looks helped only against 41.5), an
    // honest control (44.2), then the device
    const byHand = ( L, s, t ) => t <= 3000 ? 41.5 : t <= 6000 ? 52 : t <= 9000 ? 44.2 : dev( L, s );
    const lines = [];
    const g = make( { log: ( text ) => lines.push( text ) } );
    const r = sim( g, { f: byHand, until: 26500 + 6 * MIN } );
    expectTrace( 'D18 test 1: x0.75 refused by a slow control, x0.6 tried against it, confirmed; then full x0.6 fails, x0.75 passes; never Low', r, [
      T( 3000, 1, 1, 'verify' ), T( 6000, 1, 2, 'confirm' ), T( 9000, 1, 0, 'verify' ), T( 12000, 1, 2, 'confirm' ), T( 15000, 1, 0, 'normal' ),
      T( 19000, 2, 0, 'trial' ), T( 20000, 1, 0, 'normal' ), T( 24000, 1, 1, 'trial' ), T( 26500, 1, 1, 'normal' ),
    ] );
    check( 'D18 test 1: log lines of the second step', lines[ 2 ] === 'detail: not confirmed (control 44.2, reduced 52.0): scale down again to medium x0.6'
      && lines[ 3 ] === 'detail: looks helped 59.1 (before 44.2): control at medium x1' && lines[ 4 ] === 'detail: confirmed (control 42.9): keep medium x0.6', show( lines ) );
    const sg = g.snapshot( 26500 + 6 * MIN );
    check( 'D18 test 1: never Low, no useless mark on the scale axis, medium x1 one strike, 5 changes for the scale episode',
      r.trace.every( ( e ) => e.L !== 0 ) && sg.marks.useless.scale === null && sg.save.useless.scale === 0 && sg.marks.strikes[ '1,2' ] === 1 && r.changes === 8,
      show( [ sg.marks, r.changes ] ) );
    // the probe of the second step: from medium x1, before = the control, no after / to
    const p = make();
    sim( p, { f: byHand, until: 9000 } );
    const sp = p.snapshot();
    check( 'D18 test 1: in the second step the probe keeps axis and from, before is the control figure',
      sp.mode === 'verify' && sp.L === 1 && sp.s === 0 && same( Object.keys( sp.probe ), [ 'axis', 'from', 'before' ] ) && sp.probe.axis === 'scale'
      && same( sp.probe.from, { L: 1, s: 2 } ) && Math.abs( sp.probe.before - 44.2 ) < 1e-9 && sp.evidenceMs === 0, show( sp ) );

    // test 2a: after the first control every state gives 44.2: x0.6 shows no gain (VERIFY's own
    // rule: back, scale useless, evidence cleared), the level axis 3 s later, also no gain
    const alike = ( L, s, t ) => t <= 3000 ? 41.5 : t <= 6000 ? 52 : 44.2;
    const a = make();
    const ra = sim( a, { f: alike, until: 611500 } );
    expectTrace( 'D18 test 2a: B2 does not help either: scale useless, then the level axis, nothing kept', ra, [
      T( 3000, 1, 1, 'verify' ), T( 6000, 1, 2, 'confirm' ), T( 9000, 1, 0, 'verify' ), T( 12000, 1, 2, 'normal' ),
      T( 15000, 0, 2, 'verify' ), T( 18000, 1, 2, 'normal' ),
    ] );
    const sa = a.snapshot( 611500 );
    check( 'D18 test 2a: both axes useless (10 min from 12 s and 18 s), no strike, saved u [ 1, 1 ]', sa.marks.useless.scale?.until === 12000 + 10 * MIN && sa.marks.useless.level?.until === 18000 + 10 * MIN
      && same( sa.marks.strikes, {} ) && same( sa.save, { L: 1, s: 2, heavy: {}, useless: { scale: 1, level: 1 } } ), show( sa ) );

    // test 2b: x0.6 looks helped (56 >= 1.25 x 44.2) but its control (45.5) does not confirm it:
    // no third step; stay at x1, scale useless, the evidence stays, and the next window (40)
    // brings the mean under the line: the level axis at once
    const lines2 = [];
    const unlucky = ( L, s, t ) => t <= 3000 ? 41.5 : t <= 6000 ? 52 : t <= 9000 ? 44.2 : t <= 12000 ? 56 : t <= 15000 ? 45.5 : 40;
    const b = make( { log: ( text ) => lines2.push( text ) } );
    const rb = sim( b, { f: unlucky, until: 614500 } );
    expectTrace( 'D18 test 2b: the second control does not confirm: stay, evidence kept, the level axis at the next window', rb, [
      T( 3000, 1, 1, 'verify' ), T( 6000, 1, 2, 'confirm' ), T( 9000, 1, 0, 'verify' ), T( 12000, 1, 2, 'confirm' ), T( 15000, 1, 2, 'normal' ),
      T( 15500, 0, 2, 'verify' ), T( 18500, 1, 2, 'normal' ),
    ] );
    check( 'D18 test 2b: log of the second refusal; scale useless from 15 s, never kept', lines2[ 4 ] === 'detail: not confirmed (control 45.5, reduced 56.0): stay at medium x1, scale axis useless'
      && b.snapshot( 614500 ).marks.useless.scale?.until === 15000 + 10 * MIN && same( b.snapshot().marks.strikes, {} ), show( lines2 ) );

    // the level axis: a step below B that would not change what is drawn is not taken. Shown:
    // full at L 2, medium at L 1 and at L 0 (the full set does not fit the medium budget, the
    // medium set fits the low one).
    const SH = { low: 20000, medium: 38000, full: 75000 };
    const c = make( { start: { L: 2, s: 0 } } );
    const rc = sim( c, { f: ( L, s, t ) => t <= 3000 ? 30 : t <= 6000 ? 39 : 32, shown: SH, until: 9000 + 5 * MIN } );
    expectTrace( 'D18 level axis: no second step when the step below B draws the same; level useless, stay', rc, [
      T( 3000, 1, 0, 'verify' ), T( 6000, 2, 0, 'confirm' ), T( 9000, 2, 0, 'normal' ),
    ] );
    check( 'D18 level axis: level useless from 9 s, wanted at L 1 and L 0 both medium', c.snapshot( 9000 ).marks.useless.level?.until === 9000 + 10 * MIN
      && make( { start: { L: 1, s: 0 } } ).wanted( SH ) === 'medium' && make( { start: { L: 0, s: 0 } } ).wanted( SH ) === 'medium', show( c.snapshot( 9000 ).marks ) );

    // the level axis, a second step that IS taken: the scale axis blocked by a carried useless
    // count, whole skull, start full x1. Full 41.5 (the low before), medium 52 (looks helped
    // only against 41.5), the control at full 44.2 (slow): low is tried against 44.2. After 9 s
    // the device by the level drawn: low 59, medium 52.75, full 42.86.
    const lvHand = ( L, s, t ) => t <= 3000 ? 41.5 : t <= 6000 ? 52 : t <= 9000 ? 44.2 : [ 59, 52.75, 42.86 ][ L ];
    const lines3 = [];
    const lp = make( { start: { L: 2, s: 2, useless: { scale: 1 } }, log: ( text ) => lines3.push( text ) } );
    const rlp = sim( lp, { f: lvHand, until: 21500 + 5 * MIN } );
    expectTrace( 'D18 level axis: medium refused by a slow control, low tried against it, confirmed; medium then passes its trial', rlp, [
      T( 3000, 1, 2, 'verify' ), T( 6000, 2, 2, 'confirm' ), T( 9000, 0, 2, 'verify' ), T( 12000, 2, 2, 'confirm' ), T( 15000, 0, 2, 'normal' ),
      T( 19000, 1, 2, 'trial' ), T( 21500, 1, 2, 'normal' ),
    ] );
    check( 'D18 level axis: log lines of the second level step', lines3[ 2 ] === 'detail: not confirmed (control 44.2, reduced 52.0): level down again to low x1'
      && lines3[ 3 ] === 'detail: looks helped 59.0 (before 44.2): control at full x1' && lines3[ 4 ] === 'detail: confirmed (control 42.9): keep low x1'
      && lines3[ 5 ] === 'detail: fast 59.0 >= 53.9: trial of medium x1' && lines3[ 6 ] === 'detail: trial passed: keep medium x1', show( lines3 ) );

    // D7.7b as amended: the second step is taken while the control is under the TRIAL line
    // (49.70), not only under the slow line (44.91). Test 1 with the control at 47: the same trace
    // as test 1 (x0.6 is tried against 47: 59.06 >= 1.25 x 47 = 58.75).
    const mid = ( L, s, t ) => t <= 3000 ? 41.5 : t <= 6000 ? 52 : t <= 9000 ? 47 : dev( L, s );
    const lines4 = [];
    const m4 = make( { log: ( text ) => lines4.push( text ) } );
    const rm = sim( m4, { f: mid, until: 26500 + 6 * MIN } );
    expectTrace( 'D18 control 47 (between the slow and the trial line): x0.6 still tried, confirmed; never Low', rm, [
      T( 3000, 1, 1, 'verify' ), T( 6000, 1, 2, 'confirm' ), T( 9000, 1, 0, 'verify' ), T( 12000, 1, 2, 'confirm' ), T( 15000, 1, 0, 'normal' ),
      T( 19000, 2, 0, 'trial' ), T( 20000, 1, 0, 'normal' ), T( 24000, 1, 1, 'trial' ), T( 26500, 1, 1, 'normal' ),
    ] );
    check( 'D18 control 47: log lines of the second step', lines4[ 2 ] === 'detail: not confirmed (control 47.0, reduced 52.0): scale down again to medium x0.6'
      && lines4[ 3 ] === 'detail: looks helped 59.1 (before 47.0): control at medium x1' && lines4[ 4 ] === 'detail: confirmed (control 42.9): keep medium x0.6', show( lines4 ) );
    // The control at 49.8, just over the trial line: medium x1 is fine, nothing more is tried on
    // the scale axis: stay, scale useless, evidence kept. The device's 42.86 then pulls the 3 s
    // mean under the slow line at 11.5 s ( 49.8 + 5 x 42.86 ) / 6 = 44.01: the level axis.
    const over = ( L, s, t ) => t <= 3000 ? 41.5 : t <= 6000 ? 52 : t <= 9000 ? 49.8 : dev( L, s );
    const lines5 = [];
    const o5 = make( { log: ( text ) => lines5.push( text ) } );
    const ro = sim( o5, { f: over, until: 11500 } );
    expectTrace( 'D18 control 49.8 (just over the trial line): no second step; scale useless, the level axis when the mean is slow again', ro, [
      T( 3000, 1, 1, 'verify' ), T( 6000, 1, 2, 'confirm' ), T( 9000, 1, 2, 'normal' ), T( 11500, 0, 2, 'verify' ),
    ] );
    check( 'D18 control 49.8: log says stay, scale axis useless (until 9 s + 10 min)', lines5[ 2 ] === 'detail: not confirmed (control 49.8, reduced 52.0): stay at medium x1, scale axis useless'
      && o5.snapshot( 11500 ).marks.useless.scale?.until === 9000 + 10 * MIN, show( lines5 ) );
  }

  // ---- 19. (D7.7f) The way back from a poorer state: the next level with the moving picture one
  // size smaller, and then two sizes smaller, are the last candidates, and a carried heavy count
  // is armed for 10 minutes whatever it is. Hand traces in RULES.md (cases a to k). Carried
  // counts are armed by the first window, at 500.
  {
    // (a) low x1, medium x1 heavy and active: the trial is of medium x0.75, which passes (50, just
    // over the trial line 49.70) and is kept
    const devA = ( L, s ) => [ 60, [ 56, 50, 40 ][ s ], 30 ][ L ];
    const la = [];
    const a = make( { start: { L: 0, s: 2, heavy: { '1,2': 1 } }, log: ( text ) => la.push( text ) } );
    const ra = sim( a, { f: devA, until: 6500 + 6 * MIN } );
    expectTrace( 'D19 (a) low x1 with medium x1 heavy: medium x0.75 tried after 4 s, passes, kept', ra, [ T( 4000, 1, 1, 'trial' ), T( 6500, 1, 1, 'normal' ) ] );
    const sa = a.snapshot( 6500 );
    check( 'D19 (a) the log names medium x0.75; medium x1 still heavy and active at 6.5 s', la[ 0 ] === 'detail: fast 60.0 >= 53.9: trial of medium x0.75' && la[ 1 ] === 'detail: trial passed: keep medium x0.75'
      && sa.marks.heavy[ '1,2' ]?.active === true && sa.marks.heavy[ '1,2' ]?.until === 600500 && ! sa.marks.heavy[ '1,1' ], show( [ la, sa.marks ] ) );

    // (b) the same with medium plainly slow at every size: medium x0.75 heavy, back at low x1;
    // then medium x0.6, the last candidate, fails too; no trial while the marks are active; then
    // medium x1 (count 1 + 1: 20 min), medium x0.75 and medium x0.6 once more
    const devB = ( L ) => [ 60, 40, 30 ][ L ];
    const lb = [];
    const b = make( { start: { L: 0, s: 2, heavy: { '1,2': 1 } }, log: ( text ) => lb.push( text ) } );
    const rb = sim( b, { f: devB, until: 629000 + 5 * MIN } );
    expectTrace( 'D19 (b) medium plainly slow: x0.75 then x0.6 heavy, back to low x1, no trial while the marks are active', rb, [
      T( 4000, 1, 1, 'trial' ), T( 5000, 0, 2, 'normal' ), T( 9000, 1, 0, 'trial' ), T( 10000, 0, 2, 'normal' ),
      T( 610000, 1, 2, 'trial' ), T( 611000, 0, 2, 'normal' ), T( 619000, 1, 1, 'trial' ), T( 620000, 0, 2, 'normal' ),
      T( 628000, 1, 0, 'trial' ), T( 629000, 0, 2, 'normal' ),
    ] );
    const sb = b.snapshot( 629000 );
    check( 'D19 (b) log of the failures; medium x1 n 2 for 20 min, medium x0.75 and x0.6 n 2', lb[ 1 ] === 'detail: trial failed: 1,1 heavy, back to low x1'
      && lb[ 2 ] === 'detail: fast 60.0 >= 53.9: trial of medium x0.6' && lb[ 3 ] === 'detail: trial failed: 1,0 heavy, back to low x1'
      && sb.marks.heavy[ '1,2' ]?.n === 2 && sb.marks.heavy[ '1,2' ]?.until === 611000 + 20 * MIN && sb.marks.heavy[ '1,1' ]?.n === 2 && sb.marks.heavy[ '1,1' ]?.until === 620000 + 20 * MIN
      && sb.marks.heavy[ '1,0' ]?.n === 2 && sb.marks.heavy[ '1,0' ]?.until === 629000 + 20 * MIN,
      show( [ lb, sb.marks ] ) );

    // (c) low x1 with nothing heavy: medium x1 is the candidate, exactly as before
    const lc = [];
    const c = make( { start: { L: 0, s: 2 }, log: ( text ) => lc.push( text ) } );
    const rc = sim( c, { f: () => 60, until: 10500 + 5 * MIN } );
    expectTrace( 'D19 (c) low x1, nothing heavy: medium x1 first, then full x1, as before', rc, [ T( 4000, 1, 2, 'trial' ), T( 6500, 1, 2, 'normal' ), T( 8000, 2, 2, 'trial' ), T( 10500, 2, 2, 'normal' ) ] );
    check( 'D19 (c) log: trial of medium x1', lc[ 0 ] === 'detail: fast 60.0 >= 53.9: trial of medium x1', show( lc ) );

    // (d) low x0.6 with medium x0.6 and low x0.75 heavy: s - 1 does not exist, so nothing is tried
    // until the marks end; then medium x0.6 first
    const d = make( { start: { L: 0, s: 0, heavy: { '1,0': 1, '0,1': 1 } } } );
    const rd = sim( d, { f: () => 60, until: 600500 } );
    expectTrace( 'D19 (d) low x0.6: no third candidate; medium x0.6 when the marks end', rd, [ T( 600500, 1, 0, 'trial' ) ] );

    // (e) medium x0.75 with medium x1 heavy: full x0.75, then (medium x1 blocked) full x0.6
    const devE = ( L, s ) => L < 2 ? 60 : [ 50, 40, 30 ][ s ];
    const le = [];
    const e = make( { start: { L: 1, s: 1, heavy: { '1,2': 1 } }, log: ( text ) => le.push( text ) } );
    const re = sim( e, { f: devE, until: 11500 + 15 * MIN } );
    expectTrace( 'D19 (e) medium x0.75, medium x1 heavy: full x0.75 fails, full x0.6 passes and is kept', re, [
      T( 4000, 2, 1, 'trial' ), T( 5000, 1, 1, 'normal' ), T( 9000, 2, 0, 'trial' ), T( 11500, 2, 0, 'normal' ),
    ] );
    check( 'D19 (e) log: the candidates in order', same( le, [ 'detail: fast 60.0 >= 53.9: trial of full x0.75', 'detail: trial failed: 2,1 heavy, back to medium x0.75',
      'detail: fast 60.0 >= 53.9: trial of full x0.6', 'detail: trial passed: keep full x0.6' ] ), show( le ) );

    // (f) a carried count of 3 on medium x1: blocked until exactly 10 minutes after the first
    // window, one strike (8 s of fast evidence), and its next failure is number 4 (80 minutes).
    // Full is unavailable (a call without now does not arm), so medium x1 is the only candidate.
    const devF = ( L, s ) => L === 1 && s === 2 ? 40 : 60;
    const makeF = () => { const x = make( { start: { L: 1, s: 1, heavy: { '1,2': 3 } } } ); x.setAvailable( 'full', false ); return x; };
    const f0 = makeF();
    const s00 = f0.snapshot( 0 );
    sim( f0, { f: devF, until: 600000 } );
    const m1 = f0.snapshot( 600499 ).marks, m2 = f0.snapshot( 600500 ).marks;
    check( 'D19 (f) count 3 armed at the first window for 10 minutes: active at 600499, not at 600500; one strike', same( s00.marks.heavy, {} ) && same( s00.save.heavy, { '1,2': 3 } )
      && m1.heavy[ '1,2' ]?.n === 3 && m1.heavy[ '1,2' ]?.until === 600500 && m1.heavy[ '1,2' ]?.active === true && m2.heavy[ '1,2' ]?.active === false && m1.strikes[ '1,2' ] === 1,
      show( [ s00.marks, m1, m2 ] ) );
    const f1 = makeF();
    const rf1 = sim( f1, { f: devF, until: 601500 + 5 * MIN } );
    expectTrace( 'D19 (f) medium x1 tried at 600500 exactly, fails', rf1, [ T( 600500, 1, 2, 'trial' ), T( 601500, 1, 1, 'normal' ) ] );
    const sf1 = f1.snapshot( 601500 );
    check( 'D19 (f) the next failure is number 4: 80 minutes; saved 4', sf1.marks.heavy[ '1,2' ]?.n === 4 && sf1.marks.heavy[ '1,2' ]?.until === 601500 + 80 * MIN && same( sf1.save.heavy, { '1,2': 4 } ), show( sf1.marks ) );
    const f2 = makeF();
    sim( f2, { f: devF, until: 596500 } );
    f2.shownChanged( 596500 );
    const rf2 = sim( f2, { f: devF, from: 596500, until: 605500 + 5 * MIN } );
    expectTrace( 'D19 (f) with 4 s of evidence at 600500 no trial (one strike: 8 s needed); tried at 604500', rf2, [ T( 604500, 1, 2, 'trial' ), T( 605500, 1, 1, 'normal' ) ] );

    // (g) a carried heavy count and a carried useless count together: both armed at the first
    // window for 10 minutes; the level axis is tried meanwhile; full x0.75 is tried and kept once
    // the device is fast; full x1 exactly at 10 minutes; the useless count stays
    const devG = ( L, s, t ) => t <= 20000 ? 30 : 60;
    const gg = make( { start: { L: 1, s: 2, heavy: { '2,2': 2 }, useless: { scale: 2 } } } );
    const rg1 = sim( gg, { f: devG, until: 600000 } );
    const mg = gg.snapshot( 600000 ).marks;
    const rg2 = sim( gg, { f: devG, from: 600000, until: 603000 + 5 * MIN } );
    expectTrace( 'D19 (g) carried heavy and useless counts: level tried, full x0.75 kept, full x1 at 10 min', { trace: [ ...rg1.trace, ...rg2.trace ] }, [
      T( 3000, 0, 2, 'verify' ), T( 6000, 1, 2, 'normal' ), T( 23500, 2, 1, 'trial' ), T( 26000, 2, 1, 'normal' ),
      T( 600500, 2, 2, 'trial' ), T( 603000, 2, 2, 'normal' ),
    ] );
    check( 'D19 (g) marks at 10 min minus 500 ms: heavy 2,2 n 2 and scale n 2 until 600500, level n 1; save at the end keeps the useless count only',
      mg.heavy[ '2,2' ]?.n === 2 && mg.heavy[ '2,2' ]?.until === 600500 && mg.useless.scale?.n === 2 && mg.useless.scale?.until === 600500 && mg.useless.level?.n === 1 && mg.useless.level?.until === 606000
      && same( gg.snapshot().save, { L: 2, s: 2, heavy: {}, useless: { scale: 2, level: 1 } } ) && ! gg.snapshot().marks.strikes[ '2,2' ], show( [ mg, gg.snapshot().save ] ) );

    // (h) the picture step comes before the new candidates: medium x0.75 with full x0.75 heavy,
    // 60 everywhere. The level step is blocked; the picture step (medium x1) and full x0.6 are
    // both free: medium x1 is tried first. From medium x1 full x1 and full x0.75 are blocked by
    // the heavy full x0.75: full x0.6 (two sizes smaller) is tried and kept.
    const lh = [];
    const hh = make( { start: { L: 1, s: 1, heavy: { '2,1': 1 } }, log: ( text ) => lh.push( text ) } );
    const rh = sim( hh, { f: () => 60, until: 10500 + 5 * MIN } );
    expectTrace( 'D19 (h) level step blocked, picture step and new candidate free: the picture step first', rh, [
      T( 4000, 1, 2, 'trial' ), T( 6500, 1, 2, 'normal' ), T( 8000, 2, 0, 'trial' ), T( 10500, 2, 0, 'normal' ),
    ] );
    check( 'D19 (h) log: trial of medium x1 first, then full x0.6', lh[ 0 ] === 'detail: fast 60.0 >= 53.9: trial of medium x1' && lh[ 2 ] === 'detail: fast 60.0 >= 53.9: trial of full x0.6', show( lh ) );

    // (i) the same from low x0.75 with medium x0.75 heavy: low x1 first (not medium x0.6); from low
    // x1 medium x1 and medium x0.75 are blocked: medium x0.6, then full x0.6
    const hi = make( { start: { L: 0, s: 1, heavy: { '1,1': 1 } } } );
    const ri = sim( hi, { f: () => 60, until: 14500 + 5 * MIN } );
    expectTrace( 'D19 (i) from low x0.75: low x1 first, then medium x0.6 (two sizes smaller), then full x0.6', ri, [
      T( 4000, 0, 2, 'trial' ), T( 6500, 0, 2, 'normal' ), T( 8000, 1, 0, 'trial' ), T( 10500, 1, 0, 'normal' ), T( 12000, 2, 0, 'trial' ), T( 14500, 2, 0, 'normal' ),
    ] );

    // (j) the way back from Low when medium x0.75 is still too slow (attack 4): low 60, medium x0.6
    // 56, x0.75 48 (under the trial line), x1 40, full 30. Medium x1 fails, medium x0.75 fails
    // its trial at 2.5 s, medium x0.6 passes and is kept; full x0.6 then fails.
    const devJ = ( L, s ) => [ 60, [ 56, 48, 40 ][ s ], 30 ][ L ];
    const lj = [];
    const hj = make( { start: { L: 0, s: 2 }, log: ( text ) => lj.push( text ) } );
    const rj = sim( hj, { f: devJ, until: 20500 + 5 * MIN } );
    expectTrace( 'D19 (j) low x1: medium x1 and x0.75 fail, medium x0.6 passes and is kept, full x0.6 fails', rj, [
      T( 4000, 1, 2, 'trial' ), T( 5000, 0, 2, 'normal' ), T( 9000, 1, 1, 'trial' ), T( 11500, 0, 2, 'normal' ),
      T( 15500, 1, 0, 'trial' ), T( 18000, 1, 0, 'normal' ), T( 19500, 2, 0, 'trial' ), T( 20500, 1, 0, 'normal' ),
    ] );
    check( 'D19 (j) log: trial of medium x0.6 passed and kept', lj[ 4 ] === 'detail: fast 60.0 >= 53.9: trial of medium x0.6' && lj[ 5 ] === 'detail: trial passed: keep medium x0.6'
      && lj[ 7 ] === 'detail: trial failed: 2,0 heavy, back to medium x0.6', show( lj ) );

    // (k) at x0.75 there is no candidate two sizes smaller: low x0.75 with medium x0.6 and low x1
    // heavy (both until 600500): nothing is tried before 600500, then medium x0.75
    const hk = make( { start: { L: 0, s: 1, heavy: { '1,0': 1, '0,2': 1 } } } );
    const rk = sim( hk, { f: () => 60, until: 600500 } );
    expectTrace( 'D19 (k) low x0.75: no candidate two sizes smaller; medium x0.75 when the marks end', rk, [ T( 600500, 1, 1, 'trial' ) ] );
  }

  // ---- Corners

  // Bad start values: each value that is not 0, 1 or 2 takes its default (L 1, s 2).
  {
    const starts = [ undefined, null, 5, {}, { L: 5, s: - 1 }, { L: '1', s: 1.5 }, { L: NaN, s: Infinity }, { L: 0, s: 0 }, { L: 2 }, { s: 0 }, { L: 0, s: 3 } ];
    const got = starts.map( ( st ) => { const g = make( { start: st } ); return [ g.L, g.s, g.level, g.scale ]; } );
    const want = [ [ 1, 2 ], [ 1, 2 ], [ 1, 2 ], [ 1, 2 ], [ 1, 2 ], [ 1, 2 ], [ 1, 2 ], [ 0, 0 ], [ 2, 2 ], [ 1, 0 ], [ 0, 2 ] ].map( ( [ L, s ] ) => [ L, s, LEVELS[ L ], SCALES[ s ] ] );
    check( 'C bad start values take the defaults', same( got, want ), show( got ) );
    const n = new DetailGovernor();
    check( 'C no arguments at all: medium x1, normal', n.level === 'medium' && n.scale === 1 && n.mode === 'normal', show( n.snapshot() ) );
  }

  // Windows that cannot count: fps 0 or below, ms under 100, nothing a number, no clock.
  {
    const g = make();
    const ok = { fps: 30, ms: 500, level: 'medium', scale: 1, shown: TRI, refresh: 16.7, now: 1000 };
    const bad = [ null, 5, { ...ok, fps: 0 }, { ...ok, fps: - 3 }, { ...ok, fps: NaN }, { ...ok, fps: '30' }, { ...ok, ms: 99 }, { ...ok, ms: 0 }, { ...ok, ms: '500' }, { ...ok, now: undefined }, { ...ok, now: NaN }, { ...ok, scale: undefined }, { ...ok, level: undefined } ];
    const rets = bad.map( ( w ) => g.window( w ) );
    check( 'C windows with fps 0, ms under 100 or bad fields are ignored', rets.every( ( x ) => x === false ) && g.snapshot().evidenceN === 0, show( g.snapshot() ) );
    g.window( { ...ok, ms: 100 } );
    check( 'C a window of exactly 100 ms counts', g.snapshot().evidenceN === 1 && g.snapshot().evidenceMs === 100, show( g.snapshot() ) );
    // A missing or malformed shown means the whole model.
    const m = make();
    m.window( { ...ok, shown: undefined } );
    m.window( { ...ok, shown: { low: 1 } } );
    check( 'C a window without shown counts as the whole model', m.snapshot().evidenceN === 2, show( m.snapshot() ) );
  }

  // Evidence is trimmed at 12,000 ms of summed window lengths.
  {
    const g = make( { start: { L: 2, s: 2 } } ); // nothing richer to try: only evidence moves
    sim( g, { f: () => 60, until: 15000 } );
    const a = g.snapshot();
    const h = make( { start: { L: 2, s: 2 } } );
    sim( h, { f: () => 60, ms: 700, until: 28000 } );
    const b = h.snapshot();
    const k = make( { start: { L: 2, s: 2 } } );
    const w = { fps: 60, level: 'full', scale: 1, shown: TRI, refresh: 16.7 };
    k.window( { ...w, ms: 13000, now: 13000 } );
    k.window( { ...w, ms: 500, now: 13500 } );
    const c = k.snapshot();
    check( 'C evidence trimmed at 12,000 ms (500 ms windows: 24 kept; 700 ms: 18 kept, 12,600 ms; an old window goes only when the newer ones hold 12 s)',
      a.evidenceMs === 12000 && a.evidenceN === 24 && b.evidenceMs === 12600 && b.evidenceN === 18 && c.evidenceN === 2 && c.evidenceMs === 13500, show( [ a.evidenceMs, a.evidenceN, b.evidenceMs, b.evidenceN, c.evidenceMs, c.evidenceN ] ) );
  }

  // The lines follow the refresh: none given means 60.
  {
    const run = ( fps, refresh ) => sim( make(), { f: () => fps, refresh, until: 20000 } ).trace;
    const none50 = run( 50, undefined ), cap50 = run( 50, 33.3 ), hz120 = run( 50, 8.33 ), none44 = run( 44, undefined ), bad50 = run( 50, - 1 );
    check( 'C lines: 50 fps neither slow nor fast at 60 Hz (also with refresh missing, 120 Hz or bad); fast at 30 Hz; 44 slow',
      same( none50, [] ) && same( hz120, [] ) && same( bad50, [] ) && same( cap50.slice( 0, 2 ), [ T( 4000, 2, 2, 'trial' ), T( 6500, 2, 2, 'normal' ) ] ) && same( none44[ 0 ], T( 3000, 1, 1, 'verify' ) ),
      show( [ none50, cap50, hz120, none44, bad50 ] ) );
  }

  // setAvailable in every mode.
  {
    // NORMAL: Full cannot be loaded: no trial of it, wanted never says full; when it can again,
    // the trial follows at the next window (the evidence is there).
    const g = make();
    const r0 = g.setAvailable( 'full', false, 0 );
    const r = sim( g, { f: () => 60, until: 20000 } );
    const w0 = g.wanted( MANDIBLE );
    const r1 = g.setAvailable( 'full', true, 20000 );
    const r2 = sim( g, { f: () => 60, from: 20000, until: 20500 } );
    check( 'C setAvailable NORMAL: full unavailable blocks its trial and is never wanted; available again: trial', r0 === false && same( r.trace, [] ) && w0 === 'medium' && r1 === false && same( r2.trace, [ T( 20500, 2, 2, 'trial' ) ] ), show( [ r.trace, w0, r2.trace ] ) );

    // NORMAL with the governed level itself unavailable: govern the nearest level below.
    const h = make( { start: { L: 2, s: 2 } } );
    const rh = h.setAvailable( 'full', false, 0 );
    check( 'C setAvailable NORMAL: governed level unavailable -> nearest below', rh === true && h.L === 1 && h.mode === 'normal', show( h.snapshot() ) );

    // VERIFY on the level axis towards low: back, level axis useless.
    const v = make( { start: { L: 1, s: 0 } } );
    sim( v, { f: () => 30, until: 3000 } );
    const was = v.mode === 'verify' && v.L === 0;
    const rv = v.setAvailable( 'low', false, 3500 );
    const sv = v.snapshot( 3500 );
    check( 'C setAvailable VERIFY level axis towards it: back, level axis useless', was && rv === true && sv.L === 1 && sv.s === 0 && sv.mode === 'normal' && sv.marks.useless.level?.active && sv.marks.useless.level?.until === 3500 + 10 * MIN, show( sv ) );

    // VERIFY on the scale axis: nothing to do.
    const vs = make();
    sim( vs, { f: () => 30, until: 3000 } );
    const rvs = vs.setAvailable( 'low', false, 3100 );
    check( 'C setAvailable VERIFY scale axis: unchanged', rvs === false && vs.mode === 'verify' && vs.L === 1 && vs.s === 1, show( vs.snapshot() ) );

    // TRIAL towards full: back, full x1 heavy.
    const t = make();
    sim( t, { f: () => 60, until: 4000 } );
    const rt = t.setAvailable( 'full', false, 4200 );
    const st = t.snapshot( 4200 );
    check( 'C setAvailable TRIAL towards it: back, the state tried is heavy', rt === true && st.L === 1 && st.s === 2 && st.mode === 'normal' && st.marks.heavy[ '2,2' ]?.until === 4200 + 10 * MIN, show( st ) );

    // TRIAL on the scale axis at medium, medium lost: back, heavy, then govern low.
    const u = make( { start: { L: 1, s: 1 } } );
    u.setAvailable( 'full', false, 0 );
    sim( u, { f: () => 60, until: 4000 } );
    const wasT = u.mode === 'trial' && u.L === 1 && u.s === 2;
    const ru = u.setAvailable( 'medium', false, 4100 );
    const su = u.snapshot( 4100 );
    check( 'C setAvailable TRIAL with the lost level: back, heavy, governs low', wasT && ru === true && su.L === 0 && su.s === 1 && su.mode === 'normal' && !! su.marks.heavy[ '1,2' ], show( su ) );

    const z = make();
    check( 'C setAvailable with an unknown level name changes nothing', z.setAvailable( 'ultra', false, 0 ) === false && same( z.snapshot().available, { low: true, medium: true, full: true } ), show( z.snapshot() ) );
  }

  // shownChanged in NORMAL: evidence cleared, nothing else.
  {
    const g = make();
    sim( g, { f: () => 60, until: 2000 } );
    const n0 = g.snapshot().evidenceMs;
    const r = g.shownChanged( 2000 );
    const s = g.snapshot();
    check( 'C shownChanged in NORMAL: evidence cleared, state unchanged', n0 === 2000 && r === false && s.evidenceMs === 0 && s.L === 1 && s.s === 2 && s.mode === 'normal', show( s ) );
  }

  // One part alone: a level step would not change what is drawn, so it is never taken; and its
  // movement is not representative, so it never starts a trial.
  {
    const g = make();
    const r = sim( g, { f: () => 20, shown: MANDIBLE, until: 9000 + 5 * MIN } );
    expectTrace( 'C mandible alone, slow: only the scale axis is tried; no level step', r, [ T( 3000, 1, 1, 'verify' ), T( 6000, 1, 0, 'verify' ), T( 9000, 1, 2, 'normal' ) ] );
    const h = make();
    const r2 = sim( h, { f: () => 60, shown: MANDIBLE, until: 5 * MIN } );
    check( 'C mandible alone, fast: no trial (not representative)', same( r2.trace, [] ), show( r2.trace ) );
    const c = make( { start: { L: 1, s: 0 } } );
    const r3 = sim( c, { f: () => 20, shown: CRANIAL, until: 3000 } );
    check( 'C cranial bones at medium, slow: the level step changes the drawing (full -> medium) and is taken', same( r3.trace, [ T( 3000, 0, 0, 'verify' ) ] ) && c.wanted( CRANIAL ) === 'medium', show( r3.trace ) );
  }

  // wanted() when a level is unavailable.
  {
    const g = make();
    g.setAvailable( 'medium', false, 0 );
    const a = [ g.wanted( TRI ), g.wanted( MANDIBLE ), g.wanted( CRANIAL ) ];
    const h = make();
    h.setAvailable( 'low', false, 0 );
    h.setAvailable( 'medium', false, 0 );
    const b = [ h.wanted( TRI ), h.wanted( MANDIBLE ) ];
    const k = make( { start: { L: 0, s: 2 } } );
    k.setAvailable( 'medium', false, 0 );
    const c = [ k.wanted( CRANIAL ), k.wanted( MANDIBLE ) ];
    const m = make();
    m.setAvailable( 'full', false, 0 );
    const d = [ m.wanted( MANDIBLE ), m.wanted( TRI ) ];
    // g: governed medium was lost, so g now governs low (nearest below); see setAvailable.
    check( 'C wanted with unavailable levels: nearest below, else above; richer parts still fit',
      same( a, [ 'low', 'full', 'low' ] ) && same( b, [ 'full', 'full' ] ) && same( c, [ 'low', 'full' ] ) && same( d, [ 'medium', 'medium' ] ),
      show( [ a, b, c, d ] ) );
  }

  // No valid triangle counts: the governed level is drawn for everything.
  {
    const g = new DetailGovernor( { triangles: { low: 1 } } );
    check( 'C without triangle counts wanted is the governed level', g.wanted( MANDIBLE ) === 'medium' && g.wanted( TRI ) === 'medium', g.wanted( MANDIBLE ) );
  }

  // The governor keeps no reference to its arguments.
  {
    const tri = { ...TRI };
    const heavy = { '2,2': 1 }, useless = { scale: 1 };
    const start = { L: 1, s: 2, heavy, useless };
    const g = new DetailGovernor( { triangles: tri, start } );
    tri.medium = 1; start.L = 0; heavy[ '2,2' ] = 5; heavy[ '1,1' ] = 2; useless.scale = 4;
    const shown = { ...CRANIAL };
    g.window( { fps: 60, ms: 500, level: 'full', scale: 1, shown, refresh: 16.7, now: 500 } );
    shown.full = 1e9;
    const sn = g.snapshot();
    sn.marks.strikes[ '1,2' ] = 5;
    sn.save.heavy[ '0,0' ] = 3;
    check( 'C no references kept to triangles, start (and its counts), shown or snapshots', g.wanted( CRANIAL ) === 'full' && g.L === 1 && g.snapshot().evidenceN === 1 && ! g.snapshot().marks.strikes[ '1,2' ] &&
      same( g.snapshot().save.heavy, { '2,2': 1 } ) && g.snapshot().save.useless.scale === 1, show( g.snapshot() ) );
  }
}
