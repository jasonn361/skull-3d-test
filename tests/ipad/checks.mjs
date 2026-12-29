// The flows a student goes through on an iPad, each run in a fresh tab (empty storage) in portrait
// and in landscape. A check records what it saw with t.ok(); any failure fails the release gate.
import * as L from './lib.mjs';
import { carriedCheck, movedCheck } from './layers_fn.mjs';
import { jointButtons, LIMITS, KNOWN } from './joints_fn.mjs';
import { LAYOUT_CHECKS } from './checks_layout.mjs';
import { seenAsked, seenNamed } from './seen_fn.mjs';
import { markNow, markRest } from './mark_fn.mjs';
import { noteHand, over } from './notes_hand.mjs';
import { everyPlay, tendonsSeen } from './play_fn.mjs';
import { rectusOpen } from './rectus_fn.mjs';
import { blueEdge } from './edge_fn.mjs';
import { PAIR, aged, look, make, ready as readyToTry } from './joined_fn.mjs';
import { maskSame, maskSaid } from './mask_fn.mjs';
import { togetherSame, togetherFine, togetherSaid } from './together_fn.mjs';
import { hiddenTurn } from './hidden_fn.mjs';
import { onceSame, keptWatch } from './moving_fn.mjs';
import { goClose, goesBy } from './close_fn.mjs';
import { firstUse } from './first_fn.mjs';
import { oneLayerAsked, spreadMeasured } from './spread_fn.mjs';
import { playSame, playRuns, playTapped } from './playchip_fn.mjs';
import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const SECTION = '?section=lower_limb'; // the region with every feature (cards, notes, review, exam)
const rx = ( vi, en ) => new RegExp( vi + '|' + en, 'i' );

// the part of the screen where the model is free (not under the card or the review panel)
async function freeBox( page ) {
  const vp = page.viewportSize();
  let box = { x: 50, y: 70, width: vp.width - 50, height: vp.height - 70 };
  for ( const sel of [ '#card', '#review-panel' ] ) {
    const el = await L.visible( page, sel );
    if ( ! el ) continue;
    const r = await el.boundingBox();
    if ( ! r ) continue;
    if ( r.y > vp.height * 0.3 ) box.height = Math.min( box.height, r.y - box.y - 4 ); // a bottom sheet
    else if ( r.x > vp.width * 0.3 ) box.width = Math.min( box.width, r.x - box.x - 4 ); // a side panel
  }
  return box;
}

async function tapBone( t ) {
  const pt = await L.bonePoint( t.page, await freeBox( t.page ) );
  t.ok( !! pt, 'the model is drawn (bone found on screen)' );
  if ( ! pt ) return false;
  await t.page.touchscreen.tap( pt.x, pt.y );
  await t.page.waitForTimeout( 1500 );
  return true;
}

async function cardShown( page ) {
  return page.evaluate( () => { const c = document.getElementById( 'card' ); if ( ! c ) return false; const r = c.getBoundingClientRect(), s = getComputedStyle( c ); return r.height > 40 && r.bottom > 0 && r.top < innerHeight && s.visibility !== 'hidden' && s.display !== 'none' && ! c.hidden; } );
}

async function openNotePage( t, kind ) {
  const p = t.page;
  if ( ! await tapBone( t ) ) return false;
  await L.dismissHints( p );
  await L.openCardTab( p, 'notes' );
  await p.tap( '#note-page-add' ); await p.waitForTimeout( 700 );
  await p.locator( '.note-bg-row', { hasText: kind } ).first().tap();
  await p.waitForTimeout( 1500 );
  return true;
}

// every flight, slide and spread has ended
const zoomCalm = ( p ) => p.evaluate( async () => { const v = window.skullApp.viewer; for ( let i = 0, n = 0; i < 200 && n < 4; i ++ ) { await new Promise( ( r ) => setTimeout( r, 150 ) ); n = ! v._planJob && ! v._turn && ! v._ap.anim && ! v.tween && ! v._offT && ! v._apartWait && ! v._glide ? n + 1 : 0; } } );
// Where the camera stands. out: how many of the model's points (where its parts stand, spread too; part: that part's alone)
// lie outside the free part of the picture or are cut off at the back, of all; tall: their height on the screen
const zoomState = ( p, part = null ) => p.evaluate( ( part ) => {
  const v = window.skullApp.viewer, c = v.camera, n = v.insets, pts = part ? v._partPoints( part ) : v._outlinePoints(), q = c.position.clone(), eye = c.position;
  c.updateMatrixWorld();
  let out = 0, top = Infinity, bottom = - Infinity;
  for ( let i = 0; i < pts.length; i += 3 ) {
    q.set( pts[ i ], pts[ i + 1 ], pts[ i + 2 ] ).applyMatrix4( v.root.matrixWorld );
    const cut = q.distanceTo( eye ) > c.far; q.project( c );
    const x = ( q.x + 1 ) / 2 * v.width, y = ( 1 - q.y ) / 2 * v.height;
    if ( cut || x < n.left || x > v.width - n.right || y < n.top || y > v.height - n.bottom ) out ++;
    top = Math.min( top, y ); bottom = Math.max( bottom, y );
  }
  return { out, of: pts.length / 3, away: + eye.distanceTo( v.controls.target ).toFixed( 3 ), limit: + v.controls.maxDistance.toFixed( 3 ), at: v.controls.target.toArray().map( ( x ) => + x.toFixed( 3 ) ), tall: Math.round( bottom - top ), sel: v.selected, spread: v.apart.on };
}, part );

// Every question that highlights something, measured (seen_fn.mjs), in every region with all its layers (where most is
// covered) and, for the parts, in every cut view (where only the area counts: a cut view shows each part as its builder
// set it, a thin shell of bone with an enlarged piece beside it). What lies under a bar or the panel does not count.
const SEEN_PART = 0.25, SEEN_PART_PX = 250, SEEN_PLACE_PX = 200;
async function seenIn( t, places ) {
  const views = await t.page.evaluate( () => {
    const all = window.__skull?.registry?.regions || [], ORDER = [ 'muscle', 'ligament', 'nerve', 'vessel', 'organ' ];
    const soft = ( id ) => ORDER.filter( ( l ) => all.some( ( r ) => r.status === 'member' && ( r.layer_of || [] ).includes( id ) && ( r.layers || [] ).includes( l ) ) );
    const own = all.filter( ( r ) => r.status === 'ready' && ! r.members?.length && ! r.mix );
    return { regions: own.filter( ( r ) => ! r.cut_of ).map( ( r ) => 'mix-' + r.id + '--' + [ 'bone', ...soft( r.id ) ].join( '-' ) ), cuts: own.filter( ( r ) => r.cut_of ).map( ( r ) => r.id ) };
  } );
  t.ok( views.regions.length >= 6 && views.cuts.length >= 7, 'the regions and the cut views are listed (' + views.regions.length + ', ' + views.cuts.length + ')' );
  const small = ( r, cut = false ) => ( places ? r.px < SEEN_PLACE_PX : r.px < SEEN_PART_PX || ! cut && r.share < SEEN_PART );
  const list = ( rows ) => rows.slice( 0, 8 ).map( ( r ) => r.item + ' ' + r.px + ' px2' + ( r.share === null ? '' : ' ' + Math.round( r.share * 100 ) + '%' ) ).join( ' | ' );
  // the model has moved into its place on the screen (measured on the way there, a mark was half its size)
  const still = async ( page ) => { await page.waitForTimeout( 1200 ); await page.waitForFunction( () => ! window.skullApp.viewer.moving, null, { timeout: 60000 } ).catch( () => {} ); await L.dismissHints( page ); };
  const one = async ( id ) => {
    const { ctx, page } = await t.open( '?section=' + id );
    await L.dismissHints( page );
    await page.waitForFunction( () => window.skullApp?.review?.runner && window.skullApp.review.engine?.q?.size && window.skullApp.viewer.treesReady, null, { timeout: 90000 } ).catch( () => {} );
    await page.evaluate( () => document.getElementById( 'btn-review' ).click() ); await page.waitForTimeout( 900 );
    // (questions are asked in a round, where the model has its own place on the screen)
    await page.evaluate( () => window.skullApp.review.begin() ); await still( page );
    const rows = await page.evaluate( seenAsked, { places } );
    t.ok( rows.length > 0, id + ': its ' + ( places ? 'landmarks' : 'parts' ) + ' are asked by name (' + rows.length + ')' );
    const bad = rows.filter( ( r ) => small( r, views.cuts.includes( id ) ) );
    t.ok( ! bad.length, id + ': enough of every one shows' + ( rows.length ? ' (least ' + Math.min( ...rows.map( ( r ) => r.px ) ) + ' px2' + ( places ? '' : ', ' + Math.round( 100 * Math.min( ...rows.map( ( r ) => r.share ) ) ) + '%' ) + ')' : '' ), bad.length + ': ' + list( bad.sort( ( a, b ) => a.px - b.px ) ) );
    // a part that a question names ("which bone does the sartorius insert on?") is in view, all of it (2026-12-22: the
    // view stayed where the question before had left it)
    if ( ! places && views.regions.includes( id ) ) {
      for ( const after of [ false, true ] ) {
        if ( after ) { await page.evaluate( () => window.skullApp.review.backToDash() ); await still( page ); }
        const named = await page.evaluate( seenNamed, { after } ), out = named.filter( ( r ) => r.share < 0.95 );
        t.ok( ! out.length, id + ': a part ' + ( after ? 'looked at after a test or from the lists' : 'that a question names' ) + ' is in view (' + named.length + ')', out.length + ': ' + out.slice( 0, 8 ).map( ( r ) => r.item + ' ' + Math.round( 100 * r.share ) + '%' ).join( ' | ' ) );
      }
    }
    if ( ! places && id === views.regions.find( ( x ) => x.includes( 'skull' ) ) ) {
      // in a test only what a question calls highlighted is marked: the number of "the highlighted tooth" is asked too
      // (2026-12-22: 270 such questions had nothing highlighted)
      await page.evaluate( () => {
        const f = window.skullApp.review, q = [ ...f.engine.q.values() ].find( ( x ) => x.item === 'tooth_47' && x.kind === 'mcq' && x.template === 'number' );
        f.beginExam( 1, null, { only: new Set( [ q.item ] ), kind: 'quick', timed: false, label: '' } );
        f.seq = new f.seq.constructor( f.runner, 'exam', [ { id: q.item, q } ], {} ); f.showCurrent();
      } );
      await page.waitForTimeout( 1500 );
      const [ tooth ] = await page.evaluate( seenAsked, { now: true } );
      t.ok( tooth?.item === 'tooth_47' && ! small( tooth ), id + ': a test marks the highlighted tooth whose number it asks', JSON.stringify( tooth || null ) );
      await t.shot( 'tooth-in-a-test', page );
    }
    if ( id === views.regions.find( ( x ) => x.includes( 'lower_limb' ) ) ) {
      // a layer switched off: its parts are still asked, and each is shown for its own question
      if ( ! places ) for ( const layer of [ 'ligament', 'nerve' ] ) {
        const less = await page.evaluate( seenAsked, { layer } ), lost = less.filter( ( r ) => small( r ) );
        t.ok( less.length > 0 && ! lost.length, id + ': the ' + layer + ' layer switched off: a part of it is shown for its question (' + less.length + ')', lost.length + ': ' + list( lost ) );
      }
      // one question as she meets it: opened, turned to, at rest
      const item = places ? 'femur.fovea' : 'lig.anterior_cruciate';
      await page.evaluate( ( item ) => { const f = window.skullApp.review, kinds = f.saved.kinds; f.saved.kinds = [ 'name_it' ]; f.beginExam( 1, null, { only: new Set( [ item ] ), kind: 'quick', timed: false, label: '' } ); f.saved.kinds = kinds; }, item );
      await page.waitForTimeout( 3500 );
      const [ met ] = await page.evaluate( seenAsked, { places, now: true } );
      t.ok( met?.item === item && ! small( met ), id + ': a question opened in the review shows it too (' + item + ')', JSON.stringify( met || null ) );
      await t.shot( 'question', page );
    }
    await ctx.close();
  };
  // two views at a time: without a graphics card the skull alone takes over two minutes
  const queue = [ ...views.regions, ...( places ? [] : views.cuts ) ];
  await Promise.all( [ 1, 2 ].map( async () => { while ( queue.length ) await one( queue.shift() ); } ) );
}

export const CHECKS = [
  {
    // (person, 2026-12-21, on 9.21.0: "you remove the blue highlight": after a pick the top of the 3D picture was
    // not drawn, so the picked bone and its blue outline were gone, while its landmark labels floated over nothing.)
    // After a pick, the points of the picked part that the screen shows (nothing of the page over them) are drawn,
    // in the shot of the whole page as the person sees it, and it has its outline.
    id: 'picked', title: 'A picked part is drawn whole with its blue outline', orientations: [ 'portrait' ],
    async run( t ) {
      for ( const [ q, id ] of [ [ 'lower_limb', 'femur_r' ], [ 'mix-pelvis-lower_limb--bone-muscle', 'muscle.rectus_femoris_r' ] ] ) {
        // (the dark look: "drawn" is told from the background by its brightness)
        const { ctx, page } = await t.open( '?section=' + q, ( p ) => p.emulateMedia( { colorScheme: 'dark' } ) );
        await L.dismissHints( page );
        const ok = await page.evaluate( async ( id ) => {
          const app = window.skullApp, v = app.viewer, wait = ( ms ) => new Promise( ( r ) => setTimeout( r, ms ) );
          if ( ! v.parts.has( id ) ) return false;
          app.pickFromList( id );
          const t0 = performance.now();
          while ( ! ( v.selected === id && v._ap.on && v._ap.id === id && v._ap.plan && ! v._planJob && ! v._turn && ! v._ap.anim && ! v.tween ) && performance.now() - t0 < 120000 ) await wait( 200 );
          await wait( 1500 );
          return true;
        }, id );
        t.ok( ok, q + ': ' + id + ' is there to pick' );
        if ( ! ok ) { await ctx.close(); continue; }
        const s = await L.shot( page );
        const r = await page.evaluate( async ( [ s, id ] ) => {
          const v = window.skullApp.viewer, p = v.parts.get( id ), m = p.mesh, cam = v.camera, canvas = v.renderer.domElement, box = canvas.getBoundingClientRect();
          const im = await new Promise( ( ok ) => { const i = new Image(); i.onload = () => ok( i ); i.src = 'data:image/png;base64,' + s; } );
          const c = document.createElement( 'canvas' ); c.width = im.width; c.height = im.height; const x = c.getContext( '2d' ); x.drawImage( im, 0, 0 );
          const d = x.getImageData( 0, 0, im.width, im.height ).data, W = im.width, H = im.height;
          const pos = m.geometry.attributes.position, step = Math.max( 1, Math.floor( pos.count / 400 ) ), V = new m.position.constructor();
          let free = 0, drawn = 0;
          m.updateMatrixWorld( true );
          for ( let i = 0; i < pos.count; i += step ) {
            V.fromBufferAttribute( pos, i ).applyMatrix4( m.matrixWorld ).project( cam );
            if ( Math.abs( V.x ) > 0.98 || Math.abs( V.y ) > 0.98 || V.z > 1 ) continue;
            const px = Math.round( box.left + ( V.x + 1 ) / 2 * box.width ), py = Math.round( box.top + ( 1 - V.y ) / 2 * box.height );
            if ( px < 2 || py < 2 || px >= W - 2 || py >= H - 2 || document.elementFromPoint( px, py ) !== canvas ) continue;
            free ++;
            // drawn: anything but the dark background around it (a bone, a muscle, a landmark colour, the outline)
            let hit = false;
            for ( let dy = - 2; dy <= 2 && ! hit; dy ++ ) for ( let dx = - 2; dx <= 2 && ! hit; dx ++ ) {
              const k = ( ( py + dy ) * W + px + dx ) * 4, R = d[ k ], G = d[ k + 1 ], B = d[ k + 2 ];
              if ( 0.3 * R + 0.59 * G + 0.11 * B > 75 || Math.abs( R - G ) + Math.abs( G - B ) > 60 ) hit = true;
            }
            if ( hit ) drawn ++;
          }
          return { free, drawn, rim: !! ( v.selected === id && v.selRim?.visible ) };
        }, [ s, id ] );
        t.ok( r.rim, q + ': ' + id + ' has its blue outline' );
        t.ok( r.free >= 20 && r.drawn >= 0.85 * r.free, q + ': ' + id + ' is drawn on the screen where it stands (' + r.drawn + ' of ' + r.free + ' points)' );
        await t.shot( 'picked-' + q + '-' + id, page );
        await ctx.close();
      }
    },
  },
  {
    // (2026-12-18, thread "Fix lag in the 3D view") the person: blur while turning, a muscle's outline late after a
    // tap, the frame rate falling while a muscle plays, a laggy spread slider, lag in the background. Budgets are for
    // the cloud's software-drawn browser (slower than an iPad): numbers well over them mean a regression.
    id: 'perf', title: 'Speed: quiet at rest, sharp while turning, quick highlight, light animation and slider', orientations: [ 'portrait' ],
    query: '?section=mix-pelvis-lower_limb--bone-muscle',
    async run( t ) {
      const p = t.page;
      await L.dismissHints( p );
      // (these tests run in Chrome's engine: what only Safari's is slow at is looked for in the style files themselves)
      const rules = spawnSync( process.execPath, [ fileURLToPath( new URL( '../style_rules.mjs', import.meta.url ) ) ], { encoding: 'utf8' } );
      t.ok( rules.status === 0, 'data: no style rule asks with :has( ... ) and goes on to another element, or asks whether another element is hidden: Safari goes through the whole page for it at every change (tests/style_rules.mjs)', ( rules.stdout || rules.stderr || '' ).trim().split( '\n' ).slice( - 8 ).join( ' | ' ) );
      const cdp = L.inSafari( p ) ? null : await p.context().newCDPSession( p );
      await cdp?.send( 'Performance.enable' );
      const busy = async () => cdp ? ( await cdp.send( 'Performance.getMetrics' ) ).metrics.find( ( m ) => m.name === 'TaskDuration' ).value : 0;
      // 1. at rest: once the start work is over (the bounds trees, the spread's solids of every layer, the graphics chip's
      // programs: one with a frame at rest until all are made, js/ahead.js), nothing is drawn and the page does next to nothing
      await p.waitForFunction( () => { const v = window.skullApp.viewer; return v.treesReady && ! v._solidsBusy && ! v.moving && ! v.ahead.left.length; }, null, { timeout: 90000, polling: 500 } ).catch( () => {} );
      await p.waitForTimeout( 1500 );
      const f0 = await p.evaluate( () => window.skullApp.viewer.frameCount ), b0 = await busy();
      await p.waitForTimeout( 5000 );
      const f1 = await p.evaluate( () => window.skullApp.viewer.frameCount ), b1 = await busy();
      const idlePct = Math.round( ( b1 - b0 ) / 5 * 100 );
      t.ok( f1 - f0 === 0, 'at rest nothing is drawn (' + ( f1 - f0 ) + ' frames in 5 s)' );
      t.ok( idlePct <= 10, 'at rest the page is quiet (' + idlePct + ' % busy over 5 s, budget 10 %)' );
      // 2. a turn on a sharp (2x) screen: the picture keeps its size while moving (no blur, no canvas re-made)
      const turn = await p.evaluate( async () => {
        const v = window.skullApp.viewer, wait = ( ms ) => new Promise( ( ok ) => setTimeout( ok, ms ) );
        Object.defineProperty( window, 'devicePixelRatio', { configurable: true, get: () => 2 } );
        v.renderer.setPixelRatio( v.highRatio ); v.requestRender(); await wait( 300 );
        const seen = new Set(); const off = () => seen.add( v.renderer.getPixelRatio() );
        v.on( 'frame', off );
        for ( let i = 0; i < 8; i ++ ) { v.controls._rotateLeft( 0.05 ); v.controls.update(); v.requestRender( true ); await wait( 60 ); }
        for ( let i = 0; i < 40 && v.moving; i ++ ) await wait( 250 ); // (the sharp frame at rest)
        for ( let i = 0; i < 40 && v.renderer.getPixelRatio() !== v.highRatio; i ++ ) await wait( 250 ); // (a slow software frame)
        v.listeners.frame = v.listeners.frame.filter( ( f ) => f !== off );
        const out = { ratios: [ ...seen ], high: v.highRatio, scale: v.moveScale, rest: v.renderer.getPixelRatio() };
        delete window.devicePixelRatio; v.renderer.setPixelRatio( v.highRatio ); v.requestRender();
        return out;
      } );
      // (perf pass 2: the moving picture follows the frame rate, sharp down to 1x in a few steps; the slow cloud browser
      // steps down; at rest it is sharp again)
      t.ok( turn.scale < 1 || ( turn.ratios.every( ( r ) => r >= 1 && r <= turn.high ) && turn.ratios.length <= 4 && turn.rest === turn.high ), 'turning on a 2x screen: never under 1x, a few sizes at most, sharp at rest (seen ' + turn.ratios.join( ', ' ) + '; at rest ' + turn.rest + 'x)' );
      // 3. a tap on a muscle: its outline is on screen soon after, before the spread is worked out
      const pt = await p.evaluate( () => {
        const v = window.skullApp.viewer;
        for ( const id of [ 'muscle.rectus_femoris_r', 'muscle.sartorius_r', 'muscle.vastus_lateralis_r', 'muscle.tibialis_anterior_r' ] ) {
          if ( ! v.parts.has( id ) ) continue;
          const c = v.toClient( v.partCenter( id ) );
          for ( let dx = -30; dx <= 30; dx += 10 ) for ( let dy = -60; dy <= 60; dy += 10 ) { const x = c.x + dx, y = c.y + dy; if ( x > 20 && x < innerWidth - 20 && y > 100 && y < innerHeight - 100 && v.pick( x, y ) === id ) return { x, y, id }; }
        }
        return null;
      } );
      t.ok( !! pt, 'a thigh muscle is on screen to tap' );
      if ( ! pt ) return;
      await p.evaluate( () => { const v = window.skullApp.viewer; window.__selAt = 0; v.on( 'frame', () => { if ( ! window.__selAt && v.selected && v.selRim?.visible ) window.__selAt = performance.now(); } ); } );
      const tapAt = await p.evaluate( () => performance.now() );
      await p.touchscreen.tap( pt.x, pt.y );
      await p.waitForTimeout( 2500 );
      const sel = await p.evaluate( ( t0 ) => ( { id: window.skullApp.viewer.selected, ms: window.__selAt ? Math.round( window.__selAt - t0 ) : null } ), tapAt );
      t.ok( sel.id === pt.id && sel.ms !== null && sel.ms < 900, 'a tap on ' + pt.id + ' draws its outline in ' + sel.ms + ' ms (budget 900; 1600 before the fix)' );
      await t.shot( 'muscle-selected' );
      // 4. a muscle's motion: the work of one frame (bending the muscles, moving their lines)
      const anim = await p.evaluate( async ( maskFn ) => {
        const M = await import( './js/muscle_motion.js' ), v = window.skullApp.viewer, urls = [].concat( v.section.motionsUrl || [] );
        if ( ! urls.length ) return null;
        const data = {};
        for ( const x of await Promise.all( urls.map( ( u ) => fetch( u ).then( ( r ) => r.json() ) ) ) ) for ( const [ k, val ] of Object.entries( x ) ) data[ k ] = Array.isArray( val ) ? [ ...( data[ k ] || [] ), ...val ] : val && typeof val === 'object' ? { ...( data[ k ] || {} ), ...val } : val;
        const m = new M.MuscleMotion( v, data, [ v.selected ] );
        if ( ! m.ok ) return null;
        m.set( 0.2 ); m.set( 0.25 ); // (the first frames make the caches)
        const t0 = performance.now();
        for ( let i = 0; i < 30; i ++ ) m.set( 0.3 + 0.02 * i );
        const ms = ( performance.now() - t0 ) / 30;
        // (2026-12-23) the outlines' pass goes by the box of each part's points as the motion has bent them:
        // the same picture as with the pass on the whole screen, at two poses and with the parts put back
        const same = new Function( 'return ( ' + maskFn + ' )' )(), masks = [];
        for ( const at of [ 0.5, 1 ] ) { m.set( at ); masks.push( same( 1 ) ); }
        m.stop();
        masks.push( same( 1 ) );
        return { ms: +ms.toFixed( 1 ), parts: m.plan.size, masks };
      }, maskSame.toString() );
      t.ok( !! anim, 'the muscle has a motion to play' );
      if ( anim ) t.ok( anim.ms < 10, 'one animation frame of the muscle\'s motion takes ' + anim.ms + ' ms of work (budget 10)' );
      if ( anim ) t.ok( anim.masks.every( ( r ) => r.active && r.inked > 2000 && r.differ === 0 ), 'while the motion has bent the muscles (two poses) and after it put them back, the outlines drawn only where a line can be give the same picture to the pixel (' + anim.masks.map( maskSaid ).join( '; ' ) + ')' );
      // 5. the spread slider: no picture-size change and little work per move
      const slide = await p.evaluate( async () => {
        const v = window.skullApp.viewer, r = document.getElementById( 'spread-range' ), wait = ( ms ) => new Promise( ( ok ) => setTimeout( ok, ms ) );
        if ( ! r ) return null;
        if ( ! v.apart?.on ) { v.setApart( true, 0 ); await wait( 500 ); }
        Object.defineProperty( window, 'devicePixelRatio', { configurable: true, get: () => 2 } ); // (a sharp screen, as in 2.)
        v.renderer.setPixelRatio( v.highRatio ); v.requestRender(); await wait( 300 );
        const ratios = new Set(); const off = () => ratios.add( v.renderer.getPixelRatio() ); v.on( 'frame', off );
        let work = 0;
        for ( let i = 0; i <= 20; i ++ ) { const a = performance.now(); r.value = String( 0.5 + 2.5 * i / 20 ); r.dispatchEvent( new Event( 'input', { bubbles: true } ) ); work += performance.now() - a; await wait( 40 ); }
        await wait( 500 );
        v.listeners.frame = v.listeners.frame.filter( ( f ) => f !== off );
        delete window.devicePixelRatio; v.renderer.setPixelRatio( v.highRatio ); v.requestRender();
        return { on: !! v.apart?.on, ms: +( work / 21 ).toFixed( 1 ), ratios: [ ...ratios ] };
      } );
      t.ok( !! slide, 'the spread slider is there' );
      if ( slide ) {
        t.ok( slide.ms < 8, 'a move of the spread slider takes ' + slide.ms + ' ms of work (budget 8)' );
        t.ok( slide.ratios.length <= 4 && slide.ratios.every( ( r ) => r >= 1 ), 'the slider keeps the picture at 1x or sharper, a few sizes at most (' + slide.ratios.join( ', ' ) + ')' );
      }
      await t.shot( 'spread-slider' );
      // (2026-12-22, live 9.26.1) nothing touched, nothing drawn: a view with too few parts for the outlines'
      // batch (under 64) kept asking for one, a draw every 0.65 s for ever (9 in 6 s on the skull and on the
      // arm with the collarbone picked)
      for ( const q of [ '?section=skull', '?section=upper_limb&select=clavicle_r' ] ) {
        await p.goto( new URL( q, p.url() ).href ); await L.waitReady( p ); await L.dismissHints( p );
        await p.waitForTimeout( 8000 );
        const f0 = await p.evaluate( () => window.skullApp.viewer.frameCount );
        await p.waitForTimeout( 6000 );
        const still = await p.evaluate( ( f0 ) => { const v = window.skullApp.viewer; return { draws: v.frameCount - f0, parts: v.parts.size, ink: v.ink.active }; }, f0 );
        t.ok( still.ink && still.draws === 0, q + ' (' + still.parts + ' parts, outlines on): left alone for 6 s, the 3D view is not drawn again (' + still.draws + ' draws)' );
        // (2026-12-22) and what then stands there is the finished picture: drawn again, it stays the same. The skull's
        // fine lines were laid exactly on the bone only when a later draw noticed that the search trees were built, so
        // with nothing drawn at rest they could stay rough (0.15 % of the picture changed at the next draw)
        const a = await L.shot( p );
        for ( let i = 0; i < 3; i ++ ) { await p.evaluate( () => window.skullApp.viewer.requestRender() ); await p.waitForTimeout( 600 ); }
        const changed = await L.diff( p, a, await L.shot( p ) );
        t.ok( changed < 0.0001, q + ': the picture at rest is the finished one (drawn again, ' + ( changed * 100 ).toFixed( 3 ) + ' % of it changes)' );
        // the same whatever the timing was: the trees taken away and built again with nothing else drawn (of every shape in memory: with
        // some parts in full detail, the lines come from two levels, js/inner-lines.js _mix)
        const lines = await p.evaluate( async () => {
          const v = window.skullApp.viewer, I = v.innerLines, wait = ( ms ) => new Promise( ( ok ) => setTimeout( ok, ms ) ), now = () => ( v.near ? v._set.lines : I.levels.get( v.level ) );
          for ( const s of [ v._set, v._set.base, v._set.near, ...v.kept?.values() || [] ] ) for ( const g of s?.geoms.values() || [] ) g.boundsTree = null;
          // (the trees are not begun before the lines were laid without them: the two went side by side, and either could be first)
          v.treesReady = false; I.rebuild(); // (asks for one draw)
          const t0 = performance.now(); let rough = false;
          while ( performance.now() - t0 < 30000 && ! rough ) { await wait( 20 ); rough = [ ...I.levels.values() ].some( ( L ) => L.raw ); }
          v._needTrees = true; v.requestRender(); // (the last draw that is asked for here)
          while ( performance.now() - t0 < 60000 && ! v.treesReady ) await wait( 20 );
          v._keptTreesSoon(); // (and the trees of the shapes in memory that are not on screen, as after loading them)
          while ( performance.now() - t0 < 60000 && ! I.settled ) await wait( 20 );
          await wait( 1500 );
          return { near: !! v.near, trees: v.treesReady, rough, raw: now()?.raw, shown: I.mesh.geometry === now()?.geom, after: Math.round( performance.now() - t0 ) };
        } );
        t.ok( lines.trees && lines.rough && lines.raw === false && lines.shown, q + ': the fine lines are laid on the bones once the search trees are built, with nothing touched', JSON.stringify( lines ) );
      }
    },
  },
  {
    // (2026-12-28) Every iPad runs Safari's engine, and some things hold the page there that Chrome's does at once: up to 11.7.1 a word typed in the
    // search held it for 9 to 30 s, the first tap on Play for 1 s, and every test passed. For both engines (--browser webkit), alone on the machine. The
    // drawing is left out: what counts is the longest time for which the page's own work lets nothing else in (L.longestHold)
    id: 'holds', title: 'No tap holds the page for long, in Safari\'s engine neither', orientations: [ 'portrait' ],
    query: '?section=mix-skull-vertebral_column-pelvis-thorax-upper_limb-lower_limb--bone-muscle-ligament-nerve-vessel',
    async run( t ) {
      const p = t.page, does = ( f, a ) => p.evaluate( f, a ), MOST = 300, all = [];
      const calm = () => does( async () => { const v = window.skullApp.viewer; for ( let i = 0, n = 0; i < 300 && n < 4; i ++ ) { await new Promise( ( ok ) => setTimeout( ok, 100 ) ); n = v.treesReady && ! v._solidsBusy && ! v.moving && ! v.tween && ! v._planJob ? n + 1 : 0; } } );
      const holds = async ( what, act, ms ) => {
        const h = await L.longestHold( p, act, ms ); all.push( h );
        t.ok( h.tasks > 0 && h.own <= MOST, what + ': the page is held for ' + h.own + ' ms at most', h.tasks ? 'more than ' + MOST : 'nothing was measured' );
        await calm();
      };
      const tap = async ( sel ) => { const e = await L.visible( p, sel ); if ( ! e ) throw new Error( 'not there: ' + sel ); await e.tap(); };
      const type = ( word ) => does( ( word ) => { const s = document.getElementById( 'parts-search' ); s.focus(); s.value = word; s.dispatchEvent( new Event( 'input', { bubbles: true } ) ); }, word );
      await L.noDrawing( p );
      // (first with the tip about the Home Screen still there, as at a first visit: with it on the page the search was slowest)
      await p.waitForFunction( () => document.querySelector( '.ih-ok' ), null, { timeout: 12000 } ).catch( () => {} );
      await calm();
      await holds( 'the parts list opened', () => tap( '#parts-tab' ) );
      await holds( '"biceps" typed in its search, letter by letter', async () => { for ( let i = 1; i <= 6; i ++ ) { await type( 'biceps'.slice( 0, i ) ); await p.waitForTimeout( 200 ); } } );
      await holds( 'cleared again', () => type( '' ) );
      await holds( 'the list closed', () => tap( '#drawer-close' ) );
      await L.dismissHints( p );
      const box = await does( () => { const v = window.skullApp.viewer, i = v.insets, b = v.canvas.getBoundingClientRect(); return [ b.left + ( i.left + v.width - i.right ) / 2, b.top + ( i.top + v.height - i.bottom ) / 2 ]; } );
      await holds( 'the first tap on a part', () => p.touchscreen.tap( box[ 0 ], box[ 1 ] - 60 ), 2000 );
      t.ok( await does( () => !! window.skullApp.viewer.selected ), 'the tap picked a part' );
      await holds( 'the next part', () => tap( '#step-next' ), 2000 );
      await holds( 'only this', () => tap( '#btn-isolate' ) );
      await holds( 'all shown again', () => does( () => document.getElementById( 'btn-showall' ).click() ) );
      await holds( 'a turn with a finger', () => L.fingerPath( p, L.line( box[ 0 ] - 60, box[ 1 ], box[ 0 ] + 60, box[ 1 ], 12 ), 30, 0 ) );
      for ( const [ id, name ] of [ [ 'muscle.masseter_r', 'masseter' ], [ 'muscle.biceps_brachii_r', 'biceps' ] ] ) {
        await does( ( id ) => window.skullApp.pickFromList( id ), id ); await calm();
        await does( async () => { const a = window.skullApp.viewer.motionAhead, t0 = performance.now(); while ( ! a.done && performance.now() - t0 < 30000 ) await new Promise( ( ok ) => setTimeout( ok, 50 ) ); } );
        await p.waitForTimeout( 1500 );
        await holds( 'the first tap on Play: ' + name, () => tap( '#motion-play' ), 2500 );
        await does( () => document.getElementById( 'motion-play' ).click() ); await calm();
      }
      // the review from the part's card: its first question, an answer, the next one (2026-12-28: 0.35 s at that tap)
      await does( () => window.skullApp.pickFromList( 'femur_r' ) ); await calm(); await p.waitForTimeout( 1000 );
      await holds( 'the review of a part, from its card', () => tap( '#card-review-part' ), 2000 );
      t.ok( await does( () => !! document.querySelector( '#review-panel .rv-prompt' ) && document.body.classList.contains( 'rv-focus' ) ), 'its first question stands there' );
      await holds( 'a question answered', () => does( () => ( document.querySelector( '#review-panel .rv-dunno' ) || document.querySelector( '#review-panel .rv-option' ) ).click() ) );
      await holds( 'the next question', () => does( () => document.querySelector( '#review-panel .rv-next' )?.click() ), 2000 );
      const list = ( k ) => all.map( ( h ) => h[ k ] ).join( ', ' );
      console.log( '   ' + all.length + ' things done, the page held for ' + Math.max( ...all.map( ( h ) => h.own ) ) + ' ms at most (' + list( 'own' ) + ')' + ( L.inSafari( p ) ? '; drawing, which an iPad\'s chip does: ' + list( 'drawn' ) : '' ) );
    },
  },
  {
    // (person, 2026-12-22: "Just interacting with the model in general is laggy and slow") all of a pick's work stood between
    // the finger's lift and the picture with the highlight: the card, the list, the landmarks' names, and on an iPad the
    // chip's programs, which are made when something is drawn with them for the first time
    id: 'tapfirst', title: 'A tap draws its highlight first, the card and the list follow, and no program is made at it', orientations: [ 'portrait' ],
    query: '?section=mix-pelvis-lower_limb--bone-muscle-nerve',
    async run( t ) {
      const p = t.page;
      await L.dismissHints( p );
      // 1. the programs are made while the app is left alone after it opened (js/ahead.js)
      await p.waitForFunction( () => { const v = window.skullApp.viewer; return v.treesReady && ! v._solidsBusy && ! v.moving && ! v.ahead.left.length; }, null, { timeout: 90000, polling: 500 } ).catch( () => {} );
      const programs = () => p.evaluate( () => ( { last: Math.max( ...window.skullApp.viewer.renderer.info.programs.map( ( q ) => q.id ) ), names: window.skullApp.viewer.renderer.info.programs.map( ( q ) => q.name ) } ) );
      const calm = () => p.evaluate( async () => { const v = window.skullApp.viewer; for ( let i = 0, n = 0; i < 150 && n < 3; i ++ ) { await new Promise( ( ok ) => setTimeout( ok, 100 ) ); n = ! v.moving && ! v._raf && ! v._pulse && ! v._planJob && ! v._turn && ! v.apartPending ? n + 1 : 0; } } );
      const made = await programs();
      const ahead = await p.evaluate( () => ( { left: window.skullApp.viewer.ahead.left.length, done: window.skullApp.viewer.ahead.done.length } ) );
      t.ok( ahead.left === 0 && ahead.done >= 5 && [ 'xray', 'outline', 'landmark regions' ].every( ( n ) => made.names.includes( n ) ), 'soon after opening every program a first tap needs is made (' + ahead.done + ' ahead, ' + ahead.left + ' left)', JSON.stringify( made.names ) );
      // 2. a tap low on the leg, where the card's sheet comes up: in this order the highlight, the card, the list
      const pt = await p.evaluate( () => {
        const v = window.skullApp.viewer, c = document.getElementById( 'view' );
        for ( let y = innerHeight - 220; y > 200; y -= 12 ) for ( let x = 120; x < innerWidth - 40; x += 12 ) { if ( document.elementFromPoint( x, y ) !== c ) continue; const id = v.pick( x, y ); if ( id && id === v.pick( x + 6, y ) && id === v.pick( x - 6, y ) && document.elementFromPoint( x, y + 8 ) === c ) return { x, y, id }; }
        return null;
      } );
      t.ok( !! pt, 'a part is on screen to tap' );
      if ( ! pt ) return;
      await p.evaluate( () => {
        const v = window.skullApp.viewer, log = window.__log = [], tree = window.skullApp.tree.ui, refresh = tree.refresh;
        v.on( 'frame', () => log.push( v.selected && v.selRim.visible ? 'lit' : 'frame' ) );
        v.on( 'select', () => log.push( 'told' ) );
        tree.refresh = function ( ...a ) { log.push( 'list' ); return refresh.apply( this, a ); };
        for ( const k of [ 'mousedown', 'click' ] ) window.addEventListener( k, ( e ) => log.push( k + ' on ' + ( e.target.id || e.target.className || e.target.tagName ) ), true );
        const show = v.select; v.select = function ( ...a ) { log.push( 'picked' ); return show.apply( this, a ); };
      } );
      await p.touchscreen.tap( pt.x, pt.y );
      await p.waitForTimeout( 1500 ); await calm();
      const seen = await p.evaluate( () => ( { log: window.__log.slice(), id: window.skullApp.viewer.selected, card: ! document.getElementById( 'card' ).hidden, name: document.getElementById( 'card-name' ).textContent, on: [ ...window.skullApp.tree.ui.rows ].filter( ( [ , r ] ) => r.el.classList.contains( 'on' ) ).map( ( [ id ] ) => id ) } ) );
      const at = ( what, from = 0 ) => seen.log.indexOf( what, from ), short = seen.log.filter( ( x, i, a ) => x !== a[ i - 1 ] ).slice( 0, 12 ).join( ', ' );
      t.ok( seen.id === pt.id && at( 'lit' ) > at( 'picked' ) && at( 'told' ) > at( 'lit' ), 'a tap on ' + pt.id + ': the frame with its highlight is drawn before the page is told of the pick (' + short + ')' );
      t.ok( at( 'list', at( 'picked' ) ) > at( 'lit', at( 'told' ) ) && at( 'lit', at( 'told' ) ) > 0, 'the card has its turn then, and the parts list the one after the next frame' );
      t.ok( seen.card && !! seen.name && seen.on.join() === pt.id, 'the card and the list then show that part (' + seen.name + '; ' + seen.on.join() + ')' );
      const stray = seen.log.filter( ( x ) => / on /.test( x ) && ! / on view$/.test( x ) );
      t.ok( ! stray.length, 'the tap\'s own late mouse events reach the model, not a button that came under the finger with the card', stray.join( ', ' ) );
      await t.shot( 'tapped' );
      const after = await programs();
      t.ok( after.last === made.last, 'no program was made at the tap', after.names.join() );
      // 3. what comes in that moment finds the page told; a pick by anything but a tap is told at once
      const quick = await p.evaluate( async () => {
        const v = window.skullApp.viewer, wait = ( ms ) => new Promise( ( ok ) => setTimeout( ok, ms ) ), told = [], drawn = v._afterDrawn;
        v.on( 'select', ( id ) => told.push( id ) );
        const [ a, b, c, d ] = [ ...v.parts.keys() ].filter( ( id ) => id !== v.selected );
        v._afterDrawn = () => {};                       // (no frame tells the page here)
        v.select( a, { soon: true } ); const before = told.length;
        window.dispatchEvent( new PointerEvent( 'pointerdown', { pointerId: 77 } ) ); window.dispatchEvent( new PointerEvent( 'pointerup', { pointerId: 77 } ) );
        const finger = told.join();
        v.select( b, { soon: true } ); await wait( 400 ); const timer = told.join();
        v.select( c, { soon: true } ); v.select( d ); const instead = told.join();
        v.select( null, { soon: true } ); v.select( null ); const taken = told.map( String ).join();
        v._afterDrawn = drawn;
        await wait( 400 );
        return { ok: before === 0 && finger === a && timer === [ a, b ].join() && instead === [ a, b, d ].join() && taken === [ a, b, d, 'null' ].join() && told.length === 4, told, before, finger, timer, instead };
      } );
      t.ok( quick.ok, 'a finger set down or a key at once tells the page first; no frame for a quarter of a second does too; a pick by the list or the app is told at once and takes the place of an untold one', JSON.stringify( quick ) );
      // 4. the programs stay: bones with drawn lines picked one after the other, a layer switched off and on, "Only this"
      const steps = await p.evaluate( async () => {
        const app = window.skullApp, v = app.viewer, wait = ( ms ) => new Promise( ( ok ) => setTimeout( ok, ms ) ), last = () => Math.max( ...v.renderer.info.programs.map( ( q ) => q.id ) );
        const lined = [ ...new Set( [ ...app.landmarks.curves.byId.values() ].map( ( r ) => r.part ) ) ].slice( 0, 3 ), out = { lined, from: last() };
        for ( const id of [ ...lined, null, ...lined ] ) { v.select( id ); await wait( 500 ); }
        out.lines = last();
        v.setLayerOff( 'muscle', true ); await wait( 900 ); v.setLayerOff( 'muscle', false ); await wait( 900 );
        out.layer = last();
        v.select( lined[ 0 ] || 'femur_r' ); await wait( 300 ); v.isolate( v.selected ); await wait( 900 ); v.showAll(); await wait( 900 );
        out.only = last();
        return out;
      } );
      t.ok( steps.lined.length > 1 && steps.lines === steps.from, 'bones with drawn lines, picked one after the other: no program is made again (' + steps.lined.join( ', ' ) + ')', JSON.stringify( steps ) );
      t.ok( steps.layer === steps.from, 'nor when a layer is switched off and on', JSON.stringify( steps ) );
      t.ok( steps.only === steps.from, 'nor for "Only this" and "Show all"', JSON.stringify( steps ) );
      // 5. the spread of a tap is worked out from the moment the finger rests on the part (viewer.tapAhead), dropped when it turns
      // the model instead, and the same as the one worked out after the pick
      const send = await L.finger( p ), touch = ( type, x, y ) => send( type, type === 'touchEnd' ? [] : [ { x, y, id: 1 } ] );
      const fresh = () => p.evaluate( () => { const v = window.skullApp.viewer; v.select( null ); v.reset(); } ).then( calm ).then( () => p.evaluate( () => {
        const v = window.skullApp.viewer, W = v._world( null ), c = document.getElementById( 'view' ); W._plans.clear(); W._shelf.clear();
        for ( let y = 260; y < innerHeight - 200; y += 12 ) for ( let x = 120; x < innerWidth - 40; x += 12 ) { if ( document.elementFromPoint( x, y ) !== c ) continue; const id = v.pick( x, y ); if ( id && id === v.pick( x + 8, y + 8 ) && ! W.ready( id ) ) return { x: x + 4, y: y + 4, id }; }
        return null;
      } ) );
      // (begun: its steps on the page, or a question the worker has, answered or not: on a busy machine the answer takes longer than the finger rests)
      const now = () => p.evaluate( () => { const v = window.skullApp.viewer, W = v._world( null ); return { on: v._tap?.id || null, begun: !! v._tap && ( !! v._tap.g || !! v._tap.q || W.ready( v._tap.id ) ), selected: v.selected, eye: ( W.eye || [] ).map( ( n ) => n.toFixed( 4 ) ).join() }; } );
      const spot = await fresh(), idle = await now();
      await touch( 'touchStart', spot.x, spot.y ); await p.waitForTimeout( 150 ); const rests = await now();
      await touch( 'touchMove', spot.x + 30, spot.y ); await p.waitForTimeout( 80 ); const turns = await now();
      await touch( 'touchEnd' ); await calm();
      t.ok( rests.on === spot.id && rests.begun && rests.selected === null && turns.on === null && turns.eye === idle.eye, 'while a finger rests on ' + spot.id + ' its spread is worked out ahead; once the finger turns the model that is dropped', JSON.stringify( { idle, rests, turns } ) );
      const come = () => p.evaluate( () => { const v = window.skullApp.viewer, a = v._ap; return { id: a.id, plan: !! a.plan, to: [ ...a.to ].map( ( [ k, x ] ) => k + ' ' + x.toArray().map( ( n ) => n.toFixed( 6 ) ).join( ' ' ) ).sort().join( '; ' ), moved: a.to.size }; } );
      const again = await fresh();
      await touch( 'touchStart', again.x, again.y ); await p.waitForTimeout( 150 ); await touch( 'touchEnd' ); await p.waitForTimeout( 600 ); await calm();
      const tapped = await come();
      await fresh(); await p.evaluate( ( id ) => window.skullApp.viewer.select( id ), again.id ); await p.waitForTimeout( 600 ); await calm();
      const chosen = await come();
      t.ok( tapped.id === again.id && tapped.plan && tapped.moved > 0 && tapped.to === chosen.to, 'a tap then spreads the parts exactly as a pick by the page does (' + tapped.moved + ' parts around ' + again.id + ')', JSON.stringify( { tapped: tapped.to.slice( 0, 200 ), chosen: chosen.to.slice( 0, 200 ) } ) );
      // 6. and then nothing is drawn any more
      await p.evaluate( () => window.skullApp.viewer.select( null ) ); await calm(); await p.waitForTimeout( 1500 );
      const f0 = await p.evaluate( () => window.skullApp.viewer.frameCount ); await p.waitForTimeout( 4000 );
      const f1 = await p.evaluate( () => window.skullApp.viewer.frameCount );
      t.ok( f1 === f0, 'left alone, nothing is drawn (' + ( f1 - f0 ) + ' frames in 4 s)' );
    },
  },
  {
    // (2026-12-28: the first landmark whose place varies, and the end of the first Play, each made the page wait on an iPad for a program the chip did not have yet)
    id: 'firstuse', title: 'After the opening no tap makes the graphics chip build something new', orientations: [ 'portrait' ],
    query: '?section=mix-pelvis-lower_limb--bone-muscle-ligament-nerve-vessel&selftime=0',
    setup: ( page ) => page.addInitScript( firstUse ),
    async run( t ) {
      const p = t.page, does = ( f, a ) => p.evaluate( f, a ), hand = noteHand( p );
      await L.dismissHints( p );
      const still = () => does( async () => { const v = window.skullApp.viewer; for ( let i = 0, n = 0; i < 150 && n < 3; i ++ ) { await new Promise( ( ok ) => setTimeout( ok, 100 ) ); n = v.treesReady && ! v.moving && ! v.tween && ! v._ap?.anim && ! v._planJob && ! v._pulse ? n + 1 : 0; } } );
      await p.waitForFunction( () => { const v = window.skullApp.viewer; return v.treesReady && ! v.ahead.left.length; }, null, { timeout: 90000, polling: 500 } ).catch( () => {} );
      await still(); await p.waitForTimeout( 1500 );
      const made = await does( () => window.__first.length );
      t.ok( made > 12, 'all that is known to be needed is made while the page rests after opening (' + made + ')' );
      const pick = ( id ) => does( ( id ) => window.skullApp.pickFromList( id ), id ), tap = async ( sel, ms = 1000 ) => { const b = await L.visible( p, sel ); if ( ! b ) throw new Error( 'not there: ' + sel ); await b.tap(); await p.waitForTimeout( ms ); };
      const menu = async ( sel ) => { if ( ! await L.visible( p, '#display-menu' ) ) await tap( '#btn-display', 600 ); await tap( sel ); };
      const steps = {
        'the thigh bone picked': () => pick( 'femur_r' ),
        'all its landmarks': () => tap( '#landmark-depth button:nth-child(2)' ),
        'Only this, its switch, Show all': async () => { await tap( '#btn-isolate' ); await tap( '#rest-pale' ); await tap( '#rest-pale' ); await tap( '#btn-showall' ); },
        'put back and spread again': async () => { await pick( 'femur_r' ); await still(); await tap( '#btn-apart', 1500 ); await tap( '#btn-apart', 1500 ); },
        'a muscle\'s Play, stopped': async () => { await pick( 'muscle.gluteus_maximus_r' ); await still(); await p.waitForTimeout( 1000 ); await tap( '#motion-play', 1800 ); await tap( '#motion-play' ); },
        'the Play of a deep muscle, back to rest': async () => { await pick( 'muscle.piriformis_r' ); await still(); await p.waitForTimeout( 1000 ); await tap( '#motion-play', 1800 ); await tap( '#motion-play' ); await does( () => window.skullApp.viewer.select( null ) ); },
        'a nerve, a vessel, a ligament': async () => { for ( const of of [ '^nerve\\.', '^artery\\.', '^ligament\\.' ] ) { await pick( await does( ( of ) => [ ...window.skullApp.viewer.parts.keys() ].find( ( id ) => new RegExp( of ).test( id ) ), of ) ); await still(); } },
        'outlines, colours, dark or light': async () => { await menu( '#btn-outlines' ); await menu( '#btn-outlines' ); await menu( '#look-seg button:nth-child(2)' ); await menu( '#look-seg button:nth-child(1)' ); await p.keyboard.press( 'Escape' ); await tap( '#mode-toggle' ); await tap( '#mode-toggle' ); },
        'the 3D window of a note page': async () => {
          await pick( 'femur_r' ); await still(); await p.waitForTimeout( 600 ); await L.openCardTab( p, 'notes' ); await tap( '#note-page-add' );
          await p.locator( '.note-bg-row', { hasText: /kẻ dòng|lined/i } ).first().tap(); await p.waitForTimeout( 2000 ); await hand.mode( 'mini' );
        },
      };
      for ( const [ name, go ] of Object.entries( steps ) ) {
        const from = await does( ( name ) => { window.__step = name; return window.__first.length; }, name );
        await go(); await still(); await p.waitForTimeout( 400 );
        const news = await does( ( from ) => window.__first.slice( from ), from );
        t.ok( ! news.length, name + ': nothing new for the chip', news.map( ( x ) => x.name + ': ' + x.fresh.map( ( k ) => ( k === 'program' ? 'the program' : 'other ' + k + ' ' + ( x.now[ k ] || '' ) ) ).join( ', ' ) ).join( ' | ' ) );
      }
    },
  },
  {
    // (2026-12-28) The full detail of the whole body is 36 files, 90 MB; one bone on its own needs one of them (js/viewer.js "a level of which
    // only some files are there"). All of them made the page hold 440 MB: more than a tablet may let it.
    id: 'alonefiles', title: 'A part shown alone in a large view: only the files that hold it are loaded for its full detail', orientations: [ 'portrait' ],
    query: '?section=mix-skull-vertebral_column-pelvis-thorax-upper_limb-lower_limb--bone-muscle-ligament-nerve-vessel&selftime=0', // (js/selftime.js times itself at rest in a browser that does not say it draws in software: Safari's engine)
    async run( t ) {
      const p = t.page, does = ( f, a ) => p.evaluate( f, a ); let asked = [];
      p.on( 'request', ( q ) => { const f = /models\/([^?]+)_full\.(mo\.)?glb/.exec( q.url() ); if ( f ) asked.push( f[ 1 ].split( '/' )[ 0 ] ); } );
      await L.dismissHints( p );
      const still = () => does( async () => { const v = window.skullApp.viewer; for ( let i = 0, n = 0; i < 300 && n < 4; i ++ ) { await new Promise( ( ok ) => setTimeout( ok, 100 ) ); n = v.treesReady && ! v._solidsBusy && ! v.moving && ! v.tween && ! v._planJob ? n + 1 : 0; } } );
      const facts = () => does( () => {
        const v = window.skullApp.viewer, count = ( q ) => q.mesh.geometry.index.count / 3, all = [ ...v.parts.values() ], shown = all.filter( ( q ) => ! q.hidden );
        return { level: v.level, shown: shown.length, full: shown.filter( ( q ) => count( q ) === q.def.triangles.full ).length, none: all.filter( ( q ) => ! q.mesh?.geometry && ! q.missing ).length, files: v._set.files ? v._set.files.size : 0 };
      } );
      // these parts alone, until they stand there in full detail
      const alone = async ( ids ) => {
        asked = [];
        await does( async ( ids ) => {
          const v = window.skullApp.viewer; v.select( null ); v.setHidden( [ ...v.parts.keys() ].filter( ( id ) => ! ids.includes( id ) ) );
          for ( let i = 0; i < 600 && ! ( v.level === 'full' && ids.every( ( id ) => v.ownShape( id ) ) ); i ++ ) await new Promise( ( ok ) => setTimeout( ok, 50 ) );
        }, ids );
        await still();
        return { ...await facts(), asked: [ ...new Set( asked ) ].sort() };
      };
      // (the painted landmarks of a bone that is not among them, mm2 each)
      const paint = () => does( async () => { const app = window.skullApp; await app.featuresReady; const R = app.landmarks.regions; return ( R.byPart.get( 'humerus_r' ) || [] ).map( ( { id } ) => Math.round( [ ...( R.facesOf( id )?.values() || [] ) ].reduce( ( a, b ) => a + b, 0 ) ) ).join( ' ' ); } );
      await still();
      const before = await facts(), painted = await paint(), many = await does( () => window.skullApp.viewer.manifest.levels.full.files.length );
      const femur = await alone( [ 'femur_r' ] );
      t.ok( femur.level === 'full' && femur.full === 1 && femur.asked.join() === 'lower_limb', 'the thigh bone alone: in full detail, from one file of ' + many, JSON.stringify( femur ) );
      const same = await does( togetherSame );
      t.ok( togetherFine( same ) && same.drawn > 500, 'drawn as if it stood there on its own (' + togetherSaid( same ) + ')', JSON.stringify( same ) );
      // (its own lines and a program made ahead still bring a picture each, later in a slower engine: a second without one, ten at most, then two more)
      const f0 = await does( async () => { const v = window.skullApp.viewer; let f = - 1; for ( let i = 0, n = 0; i < 100 && n < 10; i ++ ) { await new Promise( ( ok ) => setTimeout( ok, 100 ) ); n = v.frameCount === f ? n + 1 : 0; f = v.frameCount; } return f; } );
      await p.waitForTimeout( 2000 );
      t.ok( await does( () => window.skullApp.viewer.frameCount ) === f0, 'left alone, nothing is drawn' );
      await does( () => window.skullApp.landmarks.regions.loadLevel( 'full' ) );
      t.ok( /[1-9]/.test( painted ) && await paint() === painted, 'the landmarks of a hidden bone still lie where they lay on its lighter shape', painted + ' / ' + await paint() );
      const muscle = await alone( [ 'muscle.masseter_r' ] );
      // (its Play reckons with the muscles and bones round it, hidden or not: those in the same detail, and nothing from further off)
      t.ok( muscle.full === 1 && [ 'head_muscles', 'neck_muscles' ].every( ( f ) => muscle.asked.includes( f ) ) && ! muscle.asked.some( ( f ) => /limb|pelvi|nerve|vessel/.test( f ) ), 'then a muscle: its own file and those of the muscles and bones round it (' + muscle.asked.join( ', ' ) + ')', JSON.stringify( muscle ) );
      const back = await alone( [ 'femur_r' ] ), two = await alone( [ 'femur_r', 'muscle.masseter_r' ] );
      t.ok( back.full === 1 && two.full === 2 && ! back.asked.length && ! two.asked.length, 'the thigh bone again, then both: nothing is loaded twice', JSON.stringify( [ back, two ] ) );
      // what draws hidden parts (a label page, a picture of a group) finds each in one level of detail
      const page = await does( () => { const v = window.skullApp.viewer; v.cover( [ 'humerus_r' ] ); return v.level; } );
      t.ok( page === before.level, 'a picture with another part in it is made of the level before (' + page + ')' );
      asked = [];
      await does( () => window.skullApp.viewer.showAll() ); await still();
      const all = await facts();
      t.ok( all.level === before.level && all.shown === before.shown && ! all.none && ! asked.length, 'everything shown again: as before, and nothing loaded for it (' + all.level + ', ' + all.shown + ' parts)', JSON.stringify( [ before, all, asked ] ) );
      // chosen by hand, the full detail is all of it
      await does( () => window.skullApp.setLevel( 'full' ) ); await still();
      const pinned = await facts();
      t.ok( pinned.level === 'full' && ! pinned.files && pinned.full > pinned.shown * 0.99 && ! pinned.none, '"Full" chosen by hand: every part of it (' + pinned.full + ' of ' + pinned.shown + ' have the triangles that the list of parts says)', JSON.stringify( pinned ) );
    },
  },
  {
    // (2026-12-28) With the whole body on, two thirds of the parts in the view lie hidden behind others, and every picture was made of all their triangles, twice
    // over. While the model moves they are drawn light now (js/seen.js): fewer triangles, and nothing of it to be seen
    id: 'hidden', title: 'What lies hidden behind other parts is drawn light while the model moves, and nobody sees a difference', orientations: [ 'portrait' ],
    query: '?section=mix-skull-vertebral_column-pelvis-thorax-upper_limb-lower_limb--bone-muscle-ligament-nerve-vessel&selftime=0&level=medium&near=0',
    async run( t ) {
      const p = t.page, does = ( f, a ) => p.evaluate( f, a );
      await L.dismissHints( p );
      // a look at rest, once, a moment after the last picture; then nothing more is done
      const ready = () => does( async () => {
        const v = window.skullApp.viewer, G = v.together, wait = ( ms ) => new Promise( ( ok ) => setTimeout( ok, ms ) );
        for ( let i = 0; i < 1500 && ! ( v.treesReady && ! v.moving && ! v._solidsBusy && G.table?.light && G.seen.fresh && ! v.ahead.left.length ) && ! G.seen.off; i ++ ) await wait( 100 );
        const f0 = v.frameCount, l0 = G.seen.looks; await wait( 1500 );
        return { ...G.facts().seen, drawn: v.frameCount - f0, more: G.seen.looks - l0, inView: G.last.parts };
      } );
      const rest = await ready();
      t.ok( rest.on && rest.known && rest.hidden > 300 && rest.hidden < rest.inView, 'at rest the app knows which parts lie hidden: ' + rest.hidden + ' of ' + rest.inView, JSON.stringify( rest ) );
      t.ok( ! rest.drawn && ! rest.more, 'and then nothing is drawn any more', JSON.stringify( rest ) );
      const sees = ( await does( togetherSame ) );
      t.ok( togetherFine( sees ), 'the finished picture is the same as with every part drawn on its own (' + togetherSaid( sees ) + ')', JSON.stringify( sees ) );
      const said = ( r ) => { const s = ( a ) => a.reduce( ( x, y ) => x + y, 0 ); return { fewer: Math.round( 100 - 100 * s( r.light ) / s( r.all ) ), most: Math.max( ...r.part ) }; };
      const slow = await does( hiddenTurn, [ 0.3, 12 ] ), a = said( slow );
      t.ok( a.fewer >= 15 && a.most <= 0.6, 'a slow turn: ' + a.fewer + ' % fewer triangles, and ' + a.most + ' % of the model\'s dots differ at the most', JSON.stringify( slow ) );
      t.ok( slow.looks >= 1 && slow.pieces >= 2, 'the app goes on looking as it turns, a piece with each picture (' + slow.looks + ' looks, ' + slow.pieces + ' pictures with a piece)', JSON.stringify( slow ) );
      // the back from close by, a faster turn
      await does( () => { const v = window.skullApp.viewer, c = v.camera, at = v.controls.target, b = v.parts.get( 'vertebra_l1' )?.def.bbox || v.parts.get( [ ...v.parts.keys() ].find( ( x ) => /l1$/.test( x ) ) ).def.bbox;
        v.root.updateWorldMatrix( true, false ); at.set( ...[ 0, 1, 2 ].map( ( k ) => ( b.min[ k ] + b.max[ k ] ) / 2 ) ).applyMatrix4( v.root.matrixWorld ); c.position.set( at.x + 0.24, at.y + 0.08, at.z - 0.76 ); c.up.set( 0, 1, 0 ); c.lookAt( at ); v.controls.update(); v.requestRender(); } );
      await p.waitForTimeout( 1500 ); const back = await ready(), fast = await does( hiddenTurn, [ 1.5, 14 ] ), b = said( fast );
      t.ok( back.known && b.fewer >= 40 && b.most <= 0.3, 'the back from close by, turned fast: ' + b.fewer + ' % fewer triangles, ' + b.most + ' % of the dots differ at the most', JSON.stringify( [ back, fast ] ) );
      // a part taken away: what lay behind it is not taken for hidden any more
      const gone = await does( async () => {
        const v = window.skullApp.viewer, S = v.together.seen, wait = ( ms ) => new Promise( ( ok ) => setTimeout( ok, ms ) ), big = [ ...S.dots.of ].map( ( n, i ) => [ n, i ] ).sort( ( x, y ) => y[ 0 ] - x[ 0 ] )[ 0 ][ 1 ], id = [ ...v._slots ].find( ( [ , n ] ) => n === big )[ 0 ];
        const before = S.dots; v.setHidden( [ id ], true ); v.renderNow(); const after = S.known; for ( let i = 0; i < 300 && ( ! S.dots || S.dots === before ); i ++ ) await wait( 50 );
        const n = S.facts().hidden; v.setHidden( [ id ], false ); return { id, after, again: S.known, n };
      } );
      t.ok( gone.after === false && gone.again && gone.n < back.hidden, 'the part that covers most (' + gone.id + ') is hidden: at once every part counts as seen, and a moment later fewer are known to lie hidden', JSON.stringify( [ gone, back ] ) );
      // a device that cannot tell: as before, and no error
      const off = await does( async () => {
        const v = window.skullApp.viewer, S = v.together.seen, gl = v.renderer.getContext(), wait = ( ms ) => new Promise( ( ok ) => setTimeout( ok, ms ) );
        gl.getBufferSubData = () => { throw new Error( 'not on this device' ); };
        for ( let i = 0; i < 4 && ! S.off; i ++ ) { S.forget(); S.atRest(); for ( let k = 0; k < 200 && S._asked; k ++ ) await wait( 50 ); }
        delete gl.getBufferSubData; v.renderNow();
        return { off: S.off, why: S.why, hides: S.hidden( v.camera ) };
      } );
      t.ok( off.off && off.hides === null, 'a device that cannot say what is seen draws every part as before', JSON.stringify( off ) );
    },
  },
  {
    // (2026-12-28, timed on an Apple chip) While the model moved, every part was drawn twice: for the map that the outlines are read from, and
    // for the picture, with four samples a point. Now once, both in one go (js/once.js): about half the triangles, and nobody may see it
    id: 'drawnonce', title: 'While the model moves every part is drawn once, and the picture is the same', orientations: [ 'portrait' ],
    async run( t ) {
      const { page: p } = await t.open( '?section=mix-lower_limb--bone-muscle-ligament-nerve-vessel&selftime=0', null, 'phone' ), does = ( f, a ) => p.evaluate( f, a );
      await L.dismissHints( p );
      const still = () => does( async () => { const v = window.skullApp.viewer; for ( let i = 0, n = 0; i < 900 && n < 4; i ++ ) { await new Promise( ( ok ) => setTimeout( ok, 100 ) ); n = v.treesReady && ! v._solidsBusy && ( ! v.moving || v._motionPoses ) && ! v._planJob && ! v._ap.anim && ! v.ahead.left.length ? n + 1 : 0; } } );
      const facts = () => does( () => { const O = window.skullApp.viewer.once; return { next: O.next(), ...O.facts() }; } );
      await still();
      const ready = await facts();
      t.ok( ready.on && ready.next, 'while the page rests after the opening the chip gets all that it needs for it (' + ready.has.length + ' kinds of parts)', JSON.stringify( ready ) );
      const turn = async () => {
        const c = await does( () => { const v = window.skullApp.viewer, r = v.canvas.getBoundingClientRect(), i = v.insets; return { x: r.left + ( i.left + v.width - i.right ) / 2, y: r.top + ( i.top + v.height - i.bottom ) / 2 }; } );
        const n = ( await facts() ).times;
        await L.fingerPath( p, L.line( c.x - 90, c.y, c.x + 90, c.y + 20, 14 ), 40, 0 ); await still();
        const f = await facts(); return { ...f, times: f.times - n };
      };
      const first = await turn();
      t.ok( first.times >= 3 && ! first.why, 'the first turn with a finger is drawn so (' + first.times + ' pictures)', JSON.stringify( first ) );
      // the same moment drawn both ways
      const same = async ( what ) => {
        const s = await does( onceSame );
        t.ok( s.once && ! s.error && s.model > 5000 && s.off <= s.model * 0.002 && s.plain <= s.model * 0.0003, what + ': of ' + s.model + ' points ' + s.off + ' differ, ' + s.plain + ' of them plainly', JSON.stringify( s ) );
        return s;
      };
      const s = await same( 'nothing picked' );
      t.ok( s.k[ 1 ] <= s.k[ 0 ] * 0.6, 'and ' + s.k[ 1 ] + ' thousand triangles instead of ' + s.k[ 0 ] );
      await does( () => window.skullApp.pickFromList( 'muscle.biceps_femoris_r' ) ); await p.waitForTimeout( 1500 ); await still();
      await same( 'a muscle picked, what covers it see-through' );
      await does( () => document.getElementById( 'motion-play' ).click() );
      await p.waitForFunction( () => window.skullApp.viewer._motionPoses, null, { timeout: 30000 } ).catch( () => {} ); await p.waitForTimeout( 700 );
      const plays = await does( () => !! window.skullApp.viewer._motionPoses ), n0 = ( await facts() ).times; await p.waitForTimeout( 1500 );
      const n1 = ( await facts() ).times;
      t.ok( plays && n1 > n0, 'a Play is drawn so too (' + ( n1 - n0 ) + ' pictures in 1.5 s)' );
      await same( 'in the middle of the Play' );
      // (a look at what lies hidden is drawn in pieces, one with each picture; the shapes of the Play may be thrown away in between)
      const cut = await does( async () => {
        const v = window.skullApp.viewer, G = v.together, S = G.seen, gl = v.renderer.getContext(); while ( gl.getError() ) { /* old ones */ }
        for ( let i = 0; i < 200 && ! G.table.posed?.mapDraw?.visible; i ++ ) await new Promise( ( ok ) => setTimeout( ok, 20 ) );
        S._now = null; S._take( G, v.camera, { rest: false, key: '', reach: 0.1 }, 8 );
        const had = !! S._now?.runs.some( ( q ) => q.row === G.table.posed ); G.unpose(); for ( let i = 0; i < 8; i ++ ) S.goesOn();
        return { had, over: ! S._now, error: gl.getError() };
      } );
      t.ok( cut.had && cut.over && ! cut.error, 'the shapes of a Play thrown away in the middle of a look at what lies hidden: the look is over, and the chip refuses nothing', JSON.stringify( cut ) );
      await does( () => document.getElementById( 'motion-play' ).click() ); await p.waitForTimeout( 600 );
      await does( () => { const v = window.skullApp.viewer; v.keepOnly( [ 'muscle.biceps_femoris_r' ] ); v.setRestPale( true ); } ); await p.waitForTimeout( 1500 ); await still();
      await same( 'Only this, the other parts faded' );
      await does( () => { const v = window.skullApp.viewer; v.setRestPale( false ); v.showAll(); v.select( null ); } ); await still();
      // the chip loses everything (an iPad does that to a page left in the background): made again, and then as before
      const back = await does( async () => { const v = window.skullApp.viewer, x = v.renderer.getContext().getExtension( 'WEBGL_lose_context' ), wait = ( ms ) => new Promise( ( ok ) => setTimeout( ok, ms ) ); if ( ! x ) return false; x.loseContext(); await wait( 300 ); x.restoreContext(); await wait( 1500 ); return true; } );
      if ( back ) { await still(); const again = await turn(); t.ok( again.on && again.times >= 3 && ! again.why, 'after the drawing was lost and given back it goes on so (' + again.times + ' pictures of a turn)', JSON.stringify( again ) ); await same( 'and then' ); }
    },
  },
  {
    // (2026-12-28) A turn asked every part anew, picture after picture, how it is to be drawn, though nothing but the view had changed. Now the
    // answer is kept (js/together.js _holds) until somebody says that something else has: whoever forgets to say so leaves an old picture.
    id: 'keptorder', title: 'What is kept from one picture to the next is what the app would find anew, whatever is done', orientations: [ 'portrait' ],
    query: '?section=mix-lower_limb--bone-muscle-nerve&level=low&selftime=0',
    async run( t ) {
      const p = t.page, does = ( f, a ) => p.evaluate( f, a );
      await L.dismissHints( p );
      await does( async () => { const v = window.skullApp.viewer; for ( let i = 0; i < 600 && ! ( v.treesReady && v.together.table && ! v.moving && ! v.ahead.left.length ); i ++ ) await new Promise( ( ok ) => setTimeout( ok, 100 ) ); } );
      await L.noDrawing( p ); await does( keptWatch );
      const app = ( f ) => () => does( f ), press = ( id ) => () => does( ( id ) => document.getElementById( id ).click(), id );
      const play = app( () => document.getElementById( 'motion-play' ).click() );
      const steps = [
        [ 'a turn', app( () => {} ) ],
        [ 'a bone picked', app( () => window.skullApp.pickFromList( 'femur_r' ) ) ],
        [ 'its landmarks', app( () => document.querySelector( '#landmark-depth button:nth-child(2)' )?.click() ) ],
        [ 'a muscle picked', app( () => window.skullApp.pickFromList( 'muscle.gluteus_medius_r' ) ), 1500 ],
        [ 'put back', press( 'btn-apart' ), 1200 ],
        [ 'its Play', play, 1500 ],
        [ 'the Play paused', play ],
        [ 'the slider of the Play', app( () => { const s = document.getElementById( 'motion-range' ) || document.querySelector( '#card input[type=range]' ); if ( s ) { s.value = ( + s.min + + s.max ) / 2; s.dispatchEvent( new Event( 'input', { bubbles: true } ) ); } } ) ],
        [ 'a nerve picked', app( () => window.skullApp.pickFromList( [ ...window.skullApp.viewer.parts.keys() ].find( ( id ) => id.startsWith( 'nerve.' ) ) ) ), 1500 ],
        [ 'a part hidden', app( () => window.skullApp.viewer.setHidden( [ 'femur_r' ], true ) ) ],
        [ 'Only this', app( () => window.skullApp.viewer.keepOnly( [ 'tibia_r' ] ) ) ],
        [ 'the others faded', app( () => window.skullApp.viewer.setRestPale( true ) ) ],
        [ 'all shown again', app( () => window.skullApp.viewer.showAll() ) ],
        [ 'nothing picked', app( () => window.skullApp.viewer.select( null ) ) ],
        [ 'the outlines off', press( 'btn-outlines' ) ], [ 'the outlines on', press( 'btn-outlines' ) ],
        [ 'other colours', app( () => document.querySelector( '#look-seg button:nth-child(2)' ).click() ) ], [ 'the natural colours', app( () => document.querySelector( '#look-seg button:nth-child(1)' ).click() ) ],
        [ 'a finer model', app( () => window.skullApp.setLevel( 'medium' ) ), 2500 ],
        [ 'a bone picked again', app( () => window.skullApp.pickFromList( 'tibia_r' ) ), 1200 ],
        [ 'Reset', app( () => window.skullApp.viewer.reset() ), 1200 ],
      ];
      for ( const [ name, act, ms = 500 ] of steps ) {
        await does( ( name ) => { window.__step = name; }, name );
        await act(); await p.waitForTimeout( ms );
        // (the view turned for some pictures: what is kept is used while nothing but the view changes)
        await does( async () => { const v = window.skullApp.viewer, c = v.controls; for ( let i = 0; i < 6; i ++ ) { const n = v.frameCount; c._rotateLeft( 0.05 ); v.requestRender( true, true ); for ( let k = 0; k < 40 && v.frameCount === n; k ++ ) await new Promise( ( ok ) => setTimeout( ok, 10 ) ); } } );
      }
      const kept = await does( () => window.__kept );
      t.ok( kept.kept > 3 * steps.length, 'while only the view changes the answer is kept (' + kept.kept + ' pictures of ' + ( kept.kept + kept.asked ) + ')' );
      t.ok( ! kept.bad.length, steps.length + ' things done, and each time it was what the app found anew', kept.bad.join( ' | ' ) );
    },
  },
  {
    // (2026-12-28, timed on a Mac) About a second after the last picture the chip puts aside what the model is made of: the next turn, tap or Play began
    // with a stop of 60 to 380 ms. For a minute it is kept at hand now, by pictures of a few triangles that never come onto the screen (js/awake.js)
    id: 'athand', title: 'For a minute after a touch the model is kept at hand on the graphics chip: nobody sees it, and it ends', orientations: [ 'portrait' ],
    async run( t ) {
      const { page: p } = await t.open( '?section=mix-lower_limb--bone-muscle-nerve-vessel&level=low&selftime=0', null, 'phone' ), does = ( f, a ) => p.evaluate( f, a );
      await L.dismissHints( p );
      await does( async () => { const v = window.skullApp.viewer; for ( let i = 0, n = 0; i < 600 && n < 5; i ++ ) { await new Promise( ( ok ) => setTimeout( ok, 100 ) ); n = v.treesReady && ! v._solidsBusy && ! v.moving && ! v.ahead.left.length ? n + 1 : 0; } } );
      const now = () => does( () => { const v = window.skullApp.viewer, A = v.awake; return { ...A.facts(), frames: v.frameCount, error: v.renderer.getContext().getError() }; } );
      const a = await now(), seen = await p.screenshot(); await p.waitForTimeout( 4000 ); const b = await now(), then = await p.screenshot();
      t.ok( b.on && b.times - a.times >= 4 && b.times - a.times <= 10, 'at rest it is used again and again (' + ( b.times - a.times ) + ' times in 4 s, ' + b.ms + ' ms of the page at the most)', JSON.stringify( [ a, b ] ) );
      t.ok( b.frames === a.frames && ! b.error && then.equals( seen ), 'nothing comes onto the screen (' + ( b.frames - a.frames ) + ' pictures), which stays as it is' );
      const spent = await does( () => { const A = window.skullApp.viewer.awake; A._until = 0; return A.times; } ); await p.waitForTimeout( 700 );
      const c = await now(); await p.waitForTimeout( 3000 ); const d = await now();
      t.ok( c.times <= spent + 1 && d.times === c.times, 'the minute over: nothing at all is done any more (' + ( d.times - c.times ) + ' times in 3 s)' );
      const spot = await does( () => { const v = window.skullApp.viewer, r = v.canvas.getBoundingClientRect(), i = v.insets; return { x: r.left + ( i.left + v.width - i.right ) / 2, y: r.top + ( i.top + v.height - i.bottom ) / 2 }; } );
      const touch = await L.finger( p ); await touch( 'touchStart', [ { ...spot, id: 1, radiusX: 6, radiusY: 6, force: 1 } ] ); await p.waitForTimeout( 60 );
      const e = await now(); await touch( 'touchEnd', [] );
      t.ok( e.times > d.times, 'a finger that lands on the model brings it back at once' );
      await does( () => { Object.defineProperty( document, 'hidden', { configurable: true, get: () => true } ); } ); await p.waitForTimeout( 300 );
      const f = await now(); await p.waitForTimeout( 1500 ); const g = await now(); await does( () => { delete document.hidden; } );
      t.ok( g.times === f.times, 'a page in the background does nothing' );
    },
  },
  {
    // (2026-12-28) With much of the body on, everything was drawn on the medium level, close up too. Now what is looked at from close by gets its
    // full detail: only the files that hold it are loaded, while the page rests, and they come on in one go (js/main.js lookClose, js/viewer.js lay)
    id: 'closeup', title: 'With everything on, what is looked at from close by stands there in full detail, and only that', orientations: [ 'portrait' ],
    query: '?section=mix-skull-vertebral_column-pelvis-thorax-upper_limb-lower_limb--bone-muscle-ligament-nerve-vessel&selftime=0', setup: L.smallMemory,
    async run( t ) {
      const p = t.page, does = ( f, a ) => p.evaluate( f, a ); let asked = [];
      p.on( 'request', ( q ) => { const f = /models\/([^?]+)_full\.(mo\.)?glb/.exec( q.url() ); if ( f ) asked.push( f[ 1 ].split( '/' )[ 0 ] ); } );
      await L.dismissHints( p );
      const still = () => does( async () => { const v = window.skullApp.viewer; for ( let i = 0, n = 0, f = - 1; i < 600 && n < 12; i ++ ) { await new Promise( ( ok ) => setTimeout( ok, 100 ) ); n = v.treesReady && ! v._solidsBusy && ! v.moving && v.frameCount === f ? n + 1 : 0; f = v.frameCount; } } );
      const go = ( id, dist ) => does( goClose, [ id, dist ] );
      const facts = () => does( () => {
        const v = window.skullApp.viewer, count = ( q ) => q.mesh.geometry.index.count / 3, all = [ ...v.parts.entries() ].filter( ( [ , q ] ) => ! q.hidden && ! q.missing );
        const fine = all.filter( ( [ id, q ] ) => v.levelOf( id ) === 'full' && count( q ) === q.def.triangles.full ).map( ( [ id ] ) => id );
        return { level: v.level, shown: all.length, none: all.filter( ( [ , q ] ) => ! q.mesh?.geometry ).length, fine, wrong: all.filter( ( [ id, q ] ) => count( q ) !== q.def.triangles[ v.levelOf( id ) ] ).length, drawnFine: v.together.last.fine, bent: v.riders.bent.size, triangles: v.lastInfo.triangles };
      } );
      await still(); await p.waitForTimeout( 1500 );
      const whole = await facts();   // (wrong: the two latissimus dorsi, which the app makes finer itself)
      t.ok( whole.level === 'medium' && ! whole.fine.length && ! asked.length, 'the whole body in view: on the medium level, and no file of the full one is asked for', JSON.stringify( [ whole.level, whole.fine.length, asked ] ) );
      const came = await go( 'patella_r', 0.3 ); await still();
      const knee = await facts(), files = [ ...new Set( asked ) ].sort();
      t.ok( came && knee.level === 'medium' && [ 'patella_r', 'femur_r', 'tibia_r' ].every( ( id ) => knee.fine.includes( id ) ) && ! knee.fine.includes( 'mandible' ), 'close to the knee: its bones stand there in full detail (' + knee.fine.length + ' of ' + knee.shown + ' parts), the jaw does not', JSON.stringify( { came, ...knee, fine: knee.fine.length } ) );
      t.ok( files.length && files.every( ( f ) => /lower_limb|leg|pelvi/.test( f ) ), 'only files of the leg were loaded for it (' + files.join( ', ' ) + ')' );
      t.ok( ! knee.none && knee.wrong === whole.wrong && knee.drawnFine > 10, 'every part has all the triangles that the list of parts says for its level (' + knee.drawnFine + ' drawn from the full one)', JSON.stringify( { ...knee, fine: 0 } ) );
      const same = await does( togetherSame );
      t.ok( togetherFine( same ) && same.drawn > 500, 'the picture is the same as with every part drawn on its own (' + togetherSaid( same ) + ')', JSON.stringify( same ) );
      await still(); const f0 = await does( () => window.skullApp.viewer.frameCount ); await p.waitForTimeout( 2500 );
      t.ok( await does( () => window.skullApp.viewer.frameCount ) === f0, 'left alone, nothing is drawn' );
      // a tap finds what is seen, and its landmarks lie on it
      const box = await does( () => { const v = window.skullApp.viewer, i = v.insets, b = v.canvas.getBoundingClientRect(); return { x: b.left + ( i.left + v.width - i.right ) / 2, y: b.top + ( i.top + v.height - i.bottom ) / 2 }; } );
      const under = await does( ( { x, y } ) => window.skullApp.viewer.pick?.( x, y )?.id ?? null, box );
      await p.touchscreen.tap( box.x, box.y ); await still();
      const tapped = await does( () => { const v = window.skullApp.viewer, id = v.selected; return { id, level: id && v.levelOf( id ) }; } );
      t.ok( tapped.id && ( ! under || under === tapped.id ) && tapped.level === 'full', 'a tap picks the part under the finger (' + tapped.id + '), in full detail', JSON.stringify( [ under, tapped ] ) );
      const paint = () => does( async () => { const app = window.skullApp; await app.featuresReady; app.viewer.select( 'femur_r' ); const R = app.landmarks.regions; await R.readFor( [ 'femur_r' ] ); return ( R.byPart.get( 'femur_r' ) || [] ).map( ( { id } ) => Math.round( [ ...( R.facesOf( id )?.values() || [] ) ].reduce( ( a, b ) => a + b, 0 ) ) ).filter( Boolean ); } );
      const areas = await paint();
      t.ok( areas.length > 5, 'the landmarks of the thigh bone are painted on that shape (' + areas.length + ' with an area)', areas.join() );
      // far away again: drawn with the whole level's shapes, as if the finer ones were not there (but for the few sheets that a spread has bent: they
      // are drawn as they stand on screen), and nothing is loaded
      await does( () => window.skullApp.viewer.select( null ) ); await still();   // (the view glides back to the middle of the model)
      await go( 'patella_r', 0.3 ); await still(); const close = await facts();
      asked = [];
      await go( 'sacrum', 2.4 ); await still();
      const far = await facts(), plain = await does( () => {
        const v = window.skullApp.viewer, gl = v.renderer.getContext(), W = gl.drawingBufferWidth, H = gl.drawingBufferHeight, shot = () => { const a = new Uint8Array( W * H * 4 ); v.renderNow(); gl.readPixels( 0, 0, W, H, gl.RGBA, gl.UNSIGNED_BYTE, a ); return a; };
        const a = shot(), had = v.unlay(), b = shot(); let differ = 0, drawn = 0;
        for ( let i = 0; i < a.length; i += 4 ) { if ( Math.max( ...[ 0, 1, 2 ].map( ( k ) => Math.abs( b[ i + k ] - b[ k ] ) ) ) > 8 ) drawn ++; if ( Math.max( ...[ 0, 1, 2 ].map( ( k ) => Math.abs( a[ i + k ] - b[ i + k ] ) ) ) > 8 ) differ ++; }
        return { had, near: !! v.near, triangles: v.lastInfo.triangles, differ, drawn };
      } );
      t.ok( far.drawnFine <= far.bent && Math.abs( far.triangles / plain.triangles - 1 ) < 0.03 && plain.had && ! plain.near && ! asked.length, 'seen from far off it is drawn with the medium level\'s triangles again', JSON.stringify( { ...far, fine: far.fine.length, plain, asked } ) );
      t.ok( plain.drawn > 100000 && plain.differ < plain.drawn * 0.002, 'and that picture is the one of the medium level alone (' + plain.differ + ' of ' + plain.drawn + ' dots differ)', JSON.stringify( plain ) );
      // and back: at once, from memory
      await go( 'patella_r', 0.3 ); await still();
      const back = await facts();
      t.ok( back.triangles === close.triangles && Math.abs( back.drawnFine - close.drawnFine ) <= back.bent && ! asked.length, 'close to the knee again: in full detail, nothing loaded for it', JSON.stringify( { ...back, fine: back.fine.length, close: [ close.drawnFine, close.triangles ], asked } ) );
    },
  },
  {
    // (2026-12-23) Seen whole, most of the body's triangles are smaller than a pixel. While the model moves each part is
    // drawn from a lighter list of corners that is off by less than half a pixel (js/lighter.js); at rest from its full one.
    id: 'lighter', title: 'A model that moves is drawn with fewer triangles, the finished picture with all of them', orientations: [ 'portrait' ],
    query: '?section=mix-pelvis-lower_limb--bone-muscle-ligament-nerve-vessel',
    async run( t ) {
      const p = t.page, does = ( f, a ) => p.evaluate( f, a );
      await L.dismissHints( p );
      const ready = await does( async () => {
        const v = window.skullApp.viewer, G = v.together, wait = ( ms ) => new Promise( ( ok ) => setTimeout( ok, ms ) );
        for ( let i = 0; i < 300 && ! ( v.treesReady && ! v._solidsBusy && ! v.moving && ! v.ahead.left.length ); i ++ ) await wait( 100 );
        // (what comes last after opening, the lines inside the parts, brings a picture of its own: a second without one)
        for ( let i = 0, n = 0, f = - 1; i < 100 && n < 10 && ! G.table?.light; i ++ ) { n = v.frameCount === f ? n + 1 : 0; f = v.frameCount; await wait( 100 ); }
        const f0 = v.frameCount, t0 = performance.now();
        for ( let i = 0; i < 1500 && ! G.table?.light && ! G.lighter.off; i ++ ) await wait( 100 );
        return { ...G.facts().lighter, frames: v.frameCount - f0, waited: Math.round( performance.now() - t0 ), full: G.table.corners };
      } );
      t.ok( ready.on && ready.corners > ready.full * 0.4, 'the lighter lists are made while the page rests (' + ready.corners + ' corners beside the ' + ready.full + ' of the full ones)', JSON.stringify( ready ) );
      t.ok( ready.frames === 0, 'nothing is drawn for them (' + ready.frames + ' frames)' );
      t.ok( ready.ms < 400, 'they take less than 400 ms of the page\'s time, a few at a time (' + ready.ms + ')' );
      // the finished picture: as ever, with the new corners' buffer in place
      const r = await does( togetherSame );
      t.ok( togetherFine( r ) && r.drawn > 2000, 'the finished picture is the same as with every part drawn on its own (' + togetherSaid( r ) + ')', JSON.stringify( r ) );
      // a turn with the finger: its pictures are made of fewer triangles, the last one of all
      const box = await does( () => {
        const v = window.skullApp.viewer, G = v.together, i = v.insets, b = v.canvas.getBoundingClientRect(), draw = v.renderNow.bind( v ), log = window.__light = [];
        v.renderNow = () => { const move = G.onTheMove; draw(); log.push( { move, drawn: G.last.drawn, moved: Math.round( G.lighter.moved * 10 ) / 10 } ); };
        return { x: b.left + ( i.left + v.width - i.right ) / 2, y: b.top + ( i.top + v.height - i.bottom ) / 2 };
      } );
      await L.fingerPath( p, L.line( box.x - 120, box.y, box.x + 120, box.y, 16 ), 30, 0 );
      await p.waitForFunction( () => ! window.skullApp.viewer.moving, null, { timeout: 60000 } );
      await p.waitForTimeout( 400 );
      const log = await does( () => { const a = window.__light; delete window.skullApp.viewer.renderNow; return a; } );
      const turn = log.filter( ( x ) => x.move ), end = log[ log.length - 1 ], few = Math.min( ...turn.map( ( x ) => x.drawn ) ), most = Math.max( ...turn.map( ( x ) => x.drawn ) );
      t.ok( turn.length > 3 && end && ! end.move, 'a turn with the finger is drawn (' + turn.length + ' pictures) and ends with a finished one' );
      t.ok( most < end.drawn * 0.97 && few < end.drawn * 0.75, 'its pictures are made of ' + Math.round( 100 * few / end.drawn ) + ' to ' + Math.round( 100 * most / end.drawn ) + ' % of the triangles, the finished one of all', JSON.stringify( log.slice( 0, 6 ) ) );
      const again = await does( togetherSame );
      t.ok( togetherFine( again ), 'after the turn too the finished picture is the full one (' + togetherSaid( again ) + ')', JSON.stringify( again ) );
      // the picture of a slow turn beside the finished one, at the same place
      const near = await does( () => {
        const v = window.skullApp.viewer, G = v.together, gl = v.renderer.getContext(), W = gl.drawingBufferWidth, H = gl.drawingBufferHeight, ask = v.requestRender;
        const shot = ( light ) => { G.onTheMove = light; v.renderNow(); G.onTheMove = false; const a = new Uint8Array( W * H * 4 ); gl.readPixels( 0, 0, W, H, gl.RGBA, gl.UNSIGNED_BYTE, a ); return a; };
        v.requestRender = () => {};
        const A = shot( false ), B = shot( true ), drawn = G.last.drawn; shot( false ); v.requestRender = ask;
        let model = 0, off = 0, far = 0;
        for ( let i = 0; i < A.length; i += 4 ) { if ( A[ i + 3 ] || B[ i + 3 ] ) model ++; const d = Math.max( Math.abs( A[ i ] - B[ i ] ), Math.abs( A[ i + 1 ] - B[ i + 1 ] ), Math.abs( A[ i + 2 ] - B[ i + 2 ] ) ); if ( d > 32 ) off ++; if ( d > 96 ) far ++; }
        return { model, off: 100 * off / model, far: 100 * far / model, part: 100 * drawn / G.last.drawn };
      } );
      t.ok( near.off < 3 && near.far < 0.6, 'a slow turn\'s picture (' + near.part.toFixed( 0 ) + ' % of the triangles) looks like the finished one: ' + near.off.toFixed( 2 ) + ' % of the model\'s pixels are off by more than an eighth, ' + near.far.toFixed( 2 ) + ' % by more than three eighths', JSON.stringify( near ) );
      const f0 = await does( () => window.skullApp.viewer.frameCount ); await p.waitForTimeout( 2500 );
      const f1 = await does( () => window.skullApp.viewer.frameCount );
      t.ok( f1 === f0, 'left alone, nothing is drawn (' + ( f1 - f0 ) + ' frames in 2.5 s)' );
      // no worker: every picture from the full lists, and nothing else is different
      await p.route( '**/lighter_worker.js*', ( q ) => q.abort() );
      await p.reload(); await L.waitReady( p ); await L.dismissHints( p );
      const none = await does( async () => {
        const v = window.skullApp.viewer, G = v.together;
        for ( let i = 0; i < 600 && ! G.lighter.off; i ++ ) await new Promise( ( ok ) => setTimeout( ok, 100 ) );
        G.onTheMove = true; v.renderNow(); const move = G.last.drawn; G.onTheMove = false; v.renderNow();
        return { off: G.lighter.off, why: G.lighter.why, on: G.facts().on, move, rest: G.last.drawn };
      } );
      t.ok( none.off && none.on && none.move === none.rest, 'without the worker the parts are still drawn together, a turn from the full lists (' + none.why + ')', JSON.stringify( none ) );
      p.problems.splice( 0, p.problems.length, ...p.problems.filter( ( x ) => ! /lighter_worker\.js/.test( x ) ) );   // (the file held back on purpose is no error)
    },
  },
  {
    // (2026-12-28) The picture of a movement is smaller than the one at rest. That was the size of the canvas itself until then: at the start and the
    // end of every turn the browser threw away the memory behind it and made it anew (50 to 110 ms in Safari's engine, measured in the cloud). Now the
    // canvas keeps the size of the sharp picture and the model is drawn into memory of the app's own (js/picture.js; own=0: the browser's, as before).
    id: 'onesize', title: 'The canvas keeps its size through a turn and shows the picture that the browser\'s own memory gives', orientations: [ 'portrait' ],
    query: '?section=skull&level=low',
    async run( t ) {
      const sharp = ( page ) => page.addInitScript( () => Object.defineProperty( window, 'devicePixelRatio', { configurable: true, get: () => 2 } ) );
      // (a phone's window: without a graphics card a picture as large as an iPad's takes over a second)
      const [ a, b ] = ( await Promise.all( [ '', '&own=0' ].map( ( own ) => t.open( '?section=skull&level=low' + own, sharp, 'phone' ) ) ) ).map( ( x ) => x.page );
      const calm = ( p ) => p.evaluate( async () => { const v = window.skullApp.viewer; for ( let i = 0; i < 200 && ! ( v.treesReady && ! v.moving && ! v.ahead.left.length ); i ++ ) await new Promise( ( ok ) => setTimeout( ok, 100 ) ); } );
      await Promise.all( [ a, b ].map( async ( p ) => { await L.dismissHints( p ); await calm( p ); } ) );
      const kinds = await Promise.all( [ a, b ].map( ( p ) => p.evaluate( () => !! window.skullApp.viewer.picture.gl ) ) );
      t.ok( kinds[ 0 ] && ! kinds[ 1 ], 'the model is drawn into the app\'s own memory, with own=0 in the address into the browser\'s' );
      // a turn with the finger, with the smallest picture of a movement
      const box = await a.evaluate( () => {
        const v = window.skullApp.viewer, c = v.canvas, P = v.picture, i = v.insets, r = c.getBoundingClientRect(), draw = v.renderNow.bind( v ), W = window.__one = { set: 0, frames: [] };
        W.seen = new MutationObserver( ( l ) => { W.set += l.length; } ); W.seen.observe( c, { attributes: true, attributeFilter: [ 'width', 'height' ] } );
        v.renderNow = () => { draw(); W.frames.push( [ P.w, P.h, c.width, c.height, P.sets.length ] ); };
        v.moveSize.turn.step = 3;
        return { x: r.left + ( i.left + v.width - i.right ) / 2, y: r.top + ( i.top + v.height - i.bottom ) / 2 };
      } );
      // (on a slow computer one picture takes over half a second, and two turns may hold only three smaller ones: it turns until there are four)
      const smaller = () => a.evaluate( () => window.__one.frames.filter( ( f ) => f[ 0 ] < f[ 2 ] ).length );
      let turns = 0;
      for ( let way = 1; turns < 2 || ( turns < 8 && await smaller() < 4 ); way = - way ) {
        await L.fingerPath( a, L.line( box.x - 110 * way, box.y, box.x + 110 * way, box.y, 14 ), 30, 0 );
        await a.waitForFunction( () => ! window.skullApp.viewer.moving, null, { timeout: 60000 } );
        await a.waitForTimeout( 900 );
        turns ++;
      }
      const one = await a.evaluate( () => { const v = window.skullApp.viewer, W = window.__one; W.seen.disconnect(); delete v.renderNow; return { set: W.set, frames: W.frames }; } );
      const small = one.frames.filter( ( f ) => f[ 0 ] < f[ 2 ] ), end = one.frames[ one.frames.length - 1 ], sizes = new Set( one.frames.map( ( f ) => f[ 2 ] + 'x' + f[ 3 ] ) );
      t.ok( small.length > 3 && end[ 0 ] === end[ 2 ] && end[ 1 ] === end[ 3 ], turns + ' turns with the finger: ' + small.length + ' smaller pictures (' + ( small[ 0 ] || [] ).slice( 0, 2 ).join( 'x' ) + '), and at rest the sharp one (' + end.slice( 0, 2 ).join( 'x' ) + ')', JSON.stringify( one.frames.slice( 0, 6 ) ) );
      t.ok( one.set === 0 && sizes.size === 1, 'the size of the canvas is never set meanwhile (' + one.set + ' times; ' + [ ...sizes ].join( ', ' ) + ')' );
      t.ok( one.frames.every( ( f ) => f[ 4 ] <= 2 ), 'memory for two pictures at most' );
      // the same view in both pages: the sharp picture, and the small one of a movement as it is stretched over the canvas
      const still = ( p, ratio ) => p.evaluate( ( ratio ) => { const v = window.skullApp.viewer; v.forcedRatio = ratio; v.setRatioNow( ratio || v.highRatio ); v.renderNow(); const out = v.canvas.toDataURL(); v.forcedRatio = 0; v.requestRender(); return out; }, ratio );
      const front = ( p ) => p.evaluate( () => { window.skullApp.viewer.view( 'front', 0 ); } );
      const apart = ( x, y ) => a.evaluate( async ( [ x, y ] ) => {
        const load = ( s ) => new Promise( ( ok, bad ) => { const i = new Image(); i.onload = () => ok( i ); i.onerror = bad; i.src = s; } ), [ A, B ] = await Promise.all( [ load( x ), load( y ) ] );
        const px = ( im ) => { const c = document.createElement( 'canvas' ); c.width = A.width; c.height = A.height; const g = c.getContext( '2d' ); g.drawImage( im, 0, 0, A.width, A.height ); return g.getImageData( 0, 0, A.width, A.height ).data; };
        const p = px( A ), q = px( B ); let model = 0, off = 0, most = 0;
        for ( let i = 0; i < p.length; i += 4 ) { if ( p[ i + 3 ] || q[ i + 3 ] ) model ++; const u = p[ i + 3 ] / 255, w = q[ i + 3 ] / 255, d = Math.round( Math.max( Math.abs( p[ i ] * u - q[ i ] * w ), Math.abs( p[ i + 1 ] * u - q[ i + 1 ] * w ), Math.abs( p[ i + 2 ] * u - q[ i + 2 ] * w ), 255 * Math.abs( u - w ) ) ); if ( d > 6 ) off ++; most = Math.max( most, d ); }
        return { size: [ A.width, A.height, B.width, B.height ], model, off, most };
      }, [ x, y ] );
      const said = ( d ) => d.off + ' of the model\'s ' + d.model + ' points are off, the most by ' + d.most + ' of 255';
      await Promise.all( [ front( a ), front( b ) ] ); await Promise.all( [ calm( a ), calm( b ) ] ); await a.waitForTimeout( 900 );
      const [ A, B ] = await Promise.all( [ still( a, 0 ), still( b, 0 ) ] ), sharpest = await apart( A, B );
      t.ok( sharpest.model > 20000 && sharpest.off <= sharpest.model * 0.0002, 'the sharp picture is the one that the browser\'s own memory gives: ' + said( sharpest ), JSON.stringify( sharpest ) );
      const [ C, D ] = await Promise.all( [ still( a, 1 ), still( b, 1 ) ] ), moving = await apart( C, D );
      t.ok( moving.size[ 0 ] === 2 * moving.size[ 2 ] && moving.off <= moving.model * 0.005, 'the smaller picture is stretched over the canvas as the browser stretched it: ' + said( moving ), JSON.stringify( moving ) );
      // the chip loses everything (an iPad does that to a page left in the background), and gives it back
      const back = await a.evaluate( async () => {
        const v = window.skullApp.viewer, x = v.renderer.getContext().getExtension( 'WEBGL_lose_context' ), wait = ( ms ) => new Promise( ( ok ) => setTimeout( ok, ms ) );
        if ( ! x ) return null;
        x.loseContext(); await wait( 300 ); x.restoreContext(); await wait( 1500 );
        return v.picture.sets.map( ( s ) => s.w + 'x' + s.h );
      } );
      if ( back ) { const same = await apart( A, await still( a, 0 ) ); t.ok( same.off <= same.model * 0.0002, 'after the drawing was lost and given back the picture is the same: ' + said( same ), JSON.stringify( [ same, back ] ) ); }
      await t.shot( 'own-memory', a );
      await a.waitForTimeout( 1500 ); await calm( a );
      const f0 = await a.evaluate( () => window.skullApp.viewer.frameCount ); await a.waitForTimeout( 2500 );
      const f1 = await a.evaluate( () => window.skullApp.viewer.frameCount );
      t.ok( f1 === f0, 'left alone, nothing is drawn (' + ( f1 - f0 ) + ' frames in 2.5 s)' );
    },
  },
  {
    // (2026-12-23) The person: "starting and playing animations is also slow". A frame of a Play worked out up to 156,000 points, their
    // normals and lines, and sent them all to the graphics chip. Now that is done ahead for a few places (js/play_ahead.js), sent once,
    // and the chip puts every picture together itself (js/together.js pose): the same picture as the engine's own.
    id: 'playchip', title: 'A Play is put together by the graphics chip: the same picture, little to do in a frame', orientations: [ 'landscape' ],
    query: '?section=mix-upper_limb--bone-muscle-ligament-nerve-vessel',
    async run( t ) {
      const p = t.page, id = 'muscle.biceps_brachii_r', does = ( f, a ) => p.evaluate( f, a );
      await L.dismissHints( p );
      const still = () => does( async () => { const v = window.skullApp.viewer; for ( let i = 0, n = 0; i < 300 && n < 3; i ++ ) { await new Promise( ( ok ) => setTimeout( ok, 100 ) ); n = v.treesReady && ! v._solidsBusy && ! v.moving && ! v.tween && ! v._ap?.anim && ! v._planJob && ! v._turn && ! v._pulse && ! v.ahead.left.length && ! v._raf ? n + 1 : 0; } } );
      const shapes = () => does( () => { let h = 0; for ( const [ , q ] of window.skullApp.viewer.parts ) { if ( ! q.mesh ) continue; for ( const a of [ q.mesh.geometry.attributes.position.array, q.mesh.matrix.elements ] ) { const b = new Uint32Array( new Float32Array( a ).buffer ); for ( let i = 0; i < b.length; i ++ ) h = ( Math.imul( h, 31 ) + b[ i ] ) | 0; } } return h; } );
      const slide = ( x ) => does( ( x ) => { const r = document.getElementById( 'motion-range' ); r.value = String( x ); r.dispatchEvent( new Event( 'input' ) ); }, x );
      // (mm: a strap that comes to lie on a tendon does so within a moment, the biceps' own near the end of its Play: 0.9 mm off for that moment)
      const same = ( r, mm = 1 ) => !! r && r.chip && r.drawn > 2000 && r.far <= 60 && r.off <= mm && ! r.error, says = ( r ) => r ? r.differ + ' of ' + r.drawn + ' pixels differ, ' + r.far + ' of them by a step one could see; no point is ' + ( r.off ? 'more than ' + r.off.toFixed( 2 ) + ' mm ' : '' ) + 'off' + ( r.off ? ' (' + r.worst + ')' : '' ) + '; ' + r.calls[ 0 ] + ' draws' : 'no Play';
      await still();
      const was = await shapes();
      await does( ( id ) => { window.skullApp.viewer.motionAhead.off = true; window.skullApp.pickFromList( id ); }, id );
      await still();
      const rest = await shapes();   // (the arm spread round the muscle picked, nothing made ready)
      await does( ( id ) => { const v = window.skullApp.viewer; v.select( null ); v.motionAhead.off = false; }, id ); await still();
      await does( ( id ) => window.skullApp.pickFromList( id ), id );
      await still();
      const ready = await does( async () => { const a = window.skullApp.viewer.motionAhead, t0 = performance.now(); while ( ! a.done && performance.now() - t0 < 30000 ) await new Promise( ( ok ) => setTimeout( ok, 50 ) ); return { done: a.done, lines: !! a.m?.poses?.lined, row: !! window.skullApp.viewer.together.table.posed }; } );
      t.ok( ready.done && ready.lines && ready.row, 'with the card open the movement is made ready while the page rests', JSON.stringify( ready ) );
      await still();
      t.ok( await shapes() === rest, 'and nothing has moved for that' );
      // the Play itself
      const runs = does( playRuns, 2500 ); await p.waitForTimeout( 50 );
      await does( () => document.getElementById( 'motion-play' ).click() );
      const r = await runs;
      t.ok( r.chip > 3 && r.chip === r.pictures, 'every picture of the Play comes from the graphics chip (' + r.chip + ' of ' + r.pictures + ')', JSON.stringify( r ) );
      t.ok( r.sent < 60e3 && r.most < 600e3 && r.calls <= 40, 'a picture takes ' + Math.round( r.sent / 1024 ) + ' kB sent to it (the largest ' + Math.round( r.most / 1024 ) + ') and ' + r.calls + ' draws at most', JSON.stringify( r ) );
      t.ok( r.programs === 0, 'and none of its programs had to be made meanwhile (' + r.programs + ')' );
      await does( () => document.getElementById( 'motion-play' ).click() );
      await still(); await p.waitForTimeout( 600 ); await still();
      const stood = await does( playSame );
      t.ok( same( stood, 0 ) && stood.exact, 'paused: every point where the engine puts it (' + says( stood ) + ')', JSON.stringify( stood ) );
      for ( const x of [ 0.06, 0.44, 0.81 ] ) {
        await slide( x );
        const at = await does( playSame );
        t.ok( same( at ), 'the slider pulled to ' + x + ', between two places: the same picture (' + says( at ) + ')', JSON.stringify( at ) );
      }
      // away from a place where it stood, and back there while that other place is still being worked out (11.9.0 to 11.9.3: a page error, and a picture or two left out)
      const back = await does( async () => {
        const v = window.skullApp.viewer, r = document.getElementById( 'motion-range' ), poses = v.motionAhead.m.poses;
        const until = async ( f ) => { for ( let i = 0; i < 1000 && ! f(); i ++ ) await new Promise( ( ok ) => setTimeout( ok, 5 ) ); return f(); };
        const to = ( x ) => { r.value = String( x ); r.dispatchEvent( new Event( 'input' ) ); };
        to( 1 ); if ( ! await until( () => poses.holds( 1, 1 ) ) ) return 'it never stood at the end';
        to( 0.3 ); if ( ! await until( () => poses.job ) ) return 'the other place was not worked out';
        to( 1 ); await until( () => ! poses.job );
        try { v.renderNow(); return 'drawn'; } catch ( e ) { return e.message; }
      } );
      const again = back === 'drawn' ? await does( playSame ) : null;
      t.ok( same( again ), 'the slider pulled from the end and back at once: every picture is drawn, and the same one (' + back + '; ' + says( again ) + ')', JSON.stringify( again ) );
      await does( () => window.skullApp.viewer.setTheme( window.skullApp.viewer.theme === 'light' ? 'dark' : 'light' ) ); await still();
      const other = await does( playSame );
      t.ok( same( other ), 'in the other theme too (' + says( other ) + ')', JSON.stringify( other ) );
      await does( () => window.skullApp.viewer.setTheme( window.skullApp.viewer.theme === 'light' ? 'dark' : 'light' ) );
      // left: every shape as it was, and all drawn together again
      await does( () => window.skullApp.viewer.select( null ) ); await still(); await p.waitForTimeout( 1200 ); await still();
      const after = await does( () => { const v = window.skullApp.viewer; v.renderNow(); return { ...v.together.facts(), chip: !! v._motionPoses, row: !! v.together.table.posed }; } );
      t.ok( ! after.chip && ! after.row && after.alone === 0, 'with the card closed nothing of it is left, and every part is drawn with the others (' + after.parts + ')', JSON.stringify( after ) );
      t.ok( await shapes() === was, 'every part lies exactly as before' );
      const f0 = await does( () => window.skullApp.viewer.frameCount ); await p.waitForTimeout( 2000 );
      t.ok( await does( () => window.skullApp.viewer.frameCount ) === f0, 'left alone, nothing is drawn' );
      // a muscle of the fingers: while its movement is worked out its bones stand apart, and the sheets of cartilage of their joints with them
      await does( () => window.skullApp.pickFromList( 'muscle.flexor_digitorum_profundus_r' ) ); await still();
      const sheets = await does( async () => { const v = window.skullApp.viewer, a = v.motionAhead, t0 = performance.now(); while ( ! a.done && performance.now() - t0 < 30000 ) await new Promise( ( ok ) => setTimeout( ok, 50 ) ); return { done: a.done, apart: [ ...v.riders.bent.keys() ].length }; } );
      await slide( 0.5 ); await still();
      await does( () => window.skullApp.viewer.select( null ) ); await still(); await p.waitForTimeout( 1200 ); await still();
      t.ok( sheets.done && sheets.apart > 0 && await shapes() === was, 'and so after a muscle of the fingers, whose joints\' cartilage stood apart with the bones while its movement was made ready (' + sheets.apart + ' sheets)', JSON.stringify( sheets ) );
      // the slider pulled while the movement is still being worked out
      await does( ( id ) => window.skullApp.pickFromList( id ), id ); await still();
      await does( async () => { const a = window.skullApp.viewer.motionAhead, t0 = performance.now(); while ( ! a.done && performance.now() - t0 < 30000 ) await new Promise( ( ok ) => setTimeout( ok, 50 ) ); } );
      const tapped = await does( playTapped, [ id, 15 ] );
      t.ok( tapped.off < 0.001, 'pulled at 15 moments while it is still being worked out, the slider changes nothing in it (' + ( tapped.off ? tapped.off.toFixed( 3 ) + ' mm' : 'the same' ) + ')', JSON.stringify( tapped ) );
    },
  },
  {
    // (2026-12-28) The person: "starting and playing animations is also slow". The tap on Play held the page for 50 to 600 ms: where the
    // Play is looked at from, and what goes see-through for it, was worked out in it. Now that is found out while the card is open, or
    // after the first picture, a little at a time (js/motion_ui.js viewSteps); what comes out is the same.
    id: 'playtap', title: 'A tap on Play: where it is looked at from is known by then, or found a little at a time', orientations: [ 'portrait' ],
    query: '?section=mix-upper_limb--bone-muscle',
    async run( t ) {
      const p = t.page, id = 'muscle.pectoralis_minor_r', does = ( f, a ) => p.evaluate( f, a );
      await L.dismissHints( p );
      const still = ( playing = false ) => does( async ( playing ) => { const v = window.skullApp.viewer; for ( let i = 0, n = 0; i < 300 && n < 3; i ++ ) { await new Promise( ( ok ) => setTimeout( ok, 100 ) ); n = v.treesReady && ! v._solidsBusy && ( playing || ! v.moving ) && ! v.tween && ! v._focusWait && ! v._ap?.anim && ! v.apartPending ? n + 1 : 0; } }, playing );
      // its card open, looked at from so many degrees round the body (180: from behind, where the shoulder blade hides it; 0: the pectoralis major does)
      const open = async ( from ) => {
        await does( () => window.skullApp.viewer.select( null ) ); await still();
        await does( ( id ) => window.skullApp.pickFromList( id ), id ); await still();
        await does( ( [ id, from ] ) => { const v = window.skullApp.viewer; if ( v.apart?.on ) v.setApart( false, 0 ); v.flyTo( { theta: from * Math.PI / 180, phi: 85 * Math.PI / 180, radius: 1.4, target: v.partCenter( id ) }, 0 ); }, [ id, from ] ); await still();
        await does( () => { const v = window.skullApp.viewer; v.motionView = null; window.__tap = null; window.addEventListener( 'click', ( e ) => { window.__tap = { hers: e.isTrusted, known: !! v.motionView, looking: !! v._focusWait?.steps }; if ( window.__off ) for ( const type of [ 'start', 'end' ] ) v.controls.dispatchEvent( { type } ); }, { once: true } ); } );
      };
      const ready = () => does( async () => { const a = window.skullApp.viewer.motionAhead, t0 = performance.now(); while ( ! ( a.done && ! a.more ) && performance.now() - t0 < 30000 ) await new Promise( ( ok ) => setTimeout( ok, 50 ) ); return a.done && ! a.more; } );
      const tap = async () => { const b = await L.visible( p, '#motion-play' ); await b.tap(); };
      const now = async () => { await still( true ); return does( () => { const v = window.skullApp.viewer, d = v._direction(), r = ( x ) => Math.round( x * 1000 ) / 1000; return { ...window.__tap, did: v.motionView?.did || null, through: [ ...v.seeThrough || [] ].sort().join( ' ' ), eye: [ r( d.theta ), r( d.phi ), r( v.camera.position.distanceTo( v.controls.target ) ) ].join( ' ' ) }; } ); };
      const same = ( a, b ) => a.did === b.did && a.through === b.through && a.eye === b.eye, says = ( a ) => a.did + ', from ' + a.eye + ', through ' + ( a.through || 'nothing' );
      await still(); await open( 180 );
      await does( () => document.getElementById( 'motion-play' ).click() );
      const want = await now();
      t.ok( want.did === 'turned' && want.known, 'from behind, where it is hidden, the view turns to the muscle (' + says( want ) + ')', JSON.stringify( want ) );
      await open( 180 );
      const made = await ready(); await tap();
      const known = await now();
      t.ok( made && known.hers && known.known, 'with the card open for a moment, the side to look from is known when Play is tapped', JSON.stringify( known ) );
      t.ok( same( known, want ), 'and it is the same one (' + says( known ) + ')', JSON.stringify( [ known, want ] ) );
      // (nothing of it made ready from here on; and a small muscle far away is hidden, so that nothing is known from before)
      await does( () => { const v = window.skullApp.viewer; v.motionAhead.also = () => {}; v.hide( 'muscle.pronator_quadratus_r' ); } );
      await open( 180 ); await tap();
      const found = await now();
      t.ok( found.hers && ! found.known && found.looking, 'tapped at once, it is looked for after the tap, not in it', JSON.stringify( found ) );
      t.ok( same( found, want ), 'and the same is found (' + says( found ) + ')', JSON.stringify( [ found, want ] ) );
      // from in front, where the pectoralis major covers it, and a hand on the model right after the tap
      await open( 0 ); await does( () => document.getElementById( 'motion-play' ).click() );
      const front = await now();
      await does( () => window.skullApp.viewer.hide( 'muscle.palmaris_longus_r' ) );
      await open( 0 ); const before = await does( () => window.skullApp.viewer.camera.position.toArray().map( ( x ) => x.toFixed( 4 ) ).join( ' ' ) );
      await does( () => { window.__off = true; } ); await tap(); await p.waitForTimeout( 1500 );
      const off = await now(), after = await does( () => window.skullApp.viewer.camera.position.toArray().map( ( x ) => x.toFixed( 4 ) ).join( ' ' ) );
      t.ok( off.looking && off.did === null && before === after, 'a hand on the model calls the look off: the view stays where she has it', JSON.stringify( { off, before, after } ) );
      t.ok( front.through !== '' && off.through === front.through, 'and what covers the muscle goes see-through all the same (' + ( off.through || 'nothing' ) + ')', JSON.stringify( [ off, front ] ) );
      await does( () => { window.__off = false; const v = window.skullApp.viewer; v.select( null ); v.setHidden( [] ); } ); await still();
      const left = await does( () => { const v = window.skullApp.viewer; return { through: v.seeThrough?.size || 0, wait: !! v._focusWait, bent: !! v._motionParts }; } );
      t.ok( ! left.through && ! left.wait && ! left.bent, 'with the card closed nothing of it is left', JSON.stringify( left ) );
    },
  },
  {
    // (2026-12-28) A movement bends the muscles by what lies round them. With some of that in full detail and some of it medium, points went up to 13 mm astray:
    // so it is made ready, and begins, on shapes of one level only (js/viewer.js even)
    id: 'evenplay', title: 'A movement looked at from close by goes by shapes of one level of detail, asked for at once or later', orientations: [ 'portrait' ],
    query: '?section=mix-skull-vertebral_column-pelvis-thorax-upper_limb-lower_limb--bone-muscle-ligament-nerve-vessel&selftime=0', setup: L.smallMemory,
    async run( t ) {
      const p = t.page, id = 'muscle.biceps_brachii_r', does = ( f, a ) => p.evaluate( f, a );
      await L.dismissHints( p );
      const until = ( f, ms = 60000 ) => p.waitForFunction( f, null, { timeout: ms, polling: 100 } ).then( () => true, () => false );
      const rest = () => until( () => { const v = window.skullApp.viewer; return v.treesReady && ! v._solidsBusy && ! v.moving && ! v.tween && ! v._focusWait; } );
      const tap = async ( sel ) => { const b = await L.visible( p, sel ); await b.tap(); }, says = ( r ) => r && r.moves + ' muscles and bones move, ' + ( r.levels || 'none' ) + ', ' + r.fine + ' of ' + r.files + ' files in full';
      const moves = async () => { await until( () => window.skullApp.viewer._motionParts?.size > 20 && window.skullApp.viewer.motionAhead.m.t > 0.05 ); return does( goesBy ); };
      await rest(); await does( goClose, [ id, 0.3 ] );
      // picked, and Play tapped before the rest of the full detail can be there
      await does( ( id ) => window.skullApp.pickFromList( id ), id );
      const first = await does( goesBy );
      t.ok( first && ! first.even && first.fine > 0 && ! first.ready, 'close to the arm the biceps is picked: only part of what its Play goes by is there in full detail, and it is not made ready on that', JSON.stringify( first ) );
      await tap( '#motion-play' );
      const early = await moves();
      t.ok( early.levels === 'medium' && early.moves > 20, 'Play, tapped at once: ' + says( early ), JSON.stringify( early ) );
      await does( () => window.skullApp.viewer.select( null ) ); await rest();
      // the view stays close: the rest comes, then it is made ready, on that
      await does( ( id ) => window.skullApp.pickFromList( id ), id ); await rest(); await does( goClose, [ id, 0.3 ] );
      await until( () => window.skullApp.viewer.motionAhead.done );
      const later = await does( goesBy );
      t.ok( later.even && later.ready && later.fine === later.files, 'left alone, all of it comes in full detail (' + later.fine + ' files), and the Play is made ready on that', JSON.stringify( later ) );
      await tap( '#motion-play' );
      const full = await moves();
      t.ok( full.levels === 'full' && full.moves === early.moves, 'Play then: ' + says( full ), JSON.stringify( full ) );
      await does( () => window.skullApp.viewer.select( null ) ); await rest();
      // a joint's movement: the bones that it turns, and the muscles at them
      await does( goClose, [ 'patella_r', 0.3 ] );
      const joint = await does( async () => {
        const app = window.skullApp, wait = ( ms ) => new Promise( ( ok ) => setTimeout( ok, ms ) );
        await app.featuresReady; app.joints.load();
        for ( let i = 0; i < 100 && ! app.joints.data?.muscles; i ++ ) await wait( 100 );
        const e = [ ...app.landmarks.byId.values() ].find( ( e ) => ( e.card?.id || e.id ) === app.joints.data.joints.knee_r.card && e.part === 'tibia_r' );
        if ( ! e ) return null;
        app.pickFromList( e.part ); await wait( 600 ); app.landmarks.select( e.id );
        for ( let i = 0; i < 50 && ! document.querySelector( '#joint-moves .joint-move' ); i ++ ) await wait( 100 );
        return e.id;
      } );
      await rest(); await does( goClose, [ 'patella_r', 0.3 ] ); await until( () => window.skullApp.viewer.motionAhead?.done );
      const knee = await does( goesBy );
      t.ok( joint && knee?.even && knee.ready && knee.fine === knee.files, 'the card of the knee\'s joint: all that its movement goes by comes in full detail (' + knee?.fine + ' files), and it is made ready on that', JSON.stringify( [ joint, knee ] ) );
      await tap( '#joint-moves .joint-move' );
      const bends = await moves();
      t.ok( bends.levels === 'full' && bends.moves > 20, 'its movement: ' + says( bends ), JSON.stringify( bends ) );
      await does( () => window.skullApp.viewer.select( null ) ); await rest();
    },
  },
  {
    // (2026-12-28) Play was tapped, then Pause, and just then finer models came on the screen: all that bends had to be worked out anew on
    // them in one go, and the page stood for 0.3 to 0.8 s. A joint's movement even fell back to rest by itself. Now it stays where it is, and
    // finer models wait until the page has not been touched for four seconds (js/main.js applyDetail).
    id: 'playlevel', title: 'Finer models come while a movement stands: it stays where it is, and they wait for a quiet moment', orientations: [ 'portrait' ],
    query: '?section=mix-upper_limb--bone-muscle',
    async run( t ) {
      const p = t.page, id = 'muscle.biceps_brachii_r', does = ( f, a ) => p.evaluate( f, a );
      await L.dismissHints( p );
      const still = () => does( async () => { const v = window.skullApp.viewer; for ( let i = 0, n = 0; i < 300 && n < 3; i ++ ) { await new Promise( ( ok ) => setTimeout( ok, 100 ) ); n = v.treesReady && ! v.moving && ! v.tween && ! v._focusWait && ! v._ap?.anim && ! v.apartPending ? n + 1 : 0; } } );
      const ready = () => does( async () => { const a = window.skullApp.viewer.motionAhead, t0 = performance.now(); while ( ! ( a.done && ! a.more ) && performance.now() - t0 < 30000 ) await new Promise( ( ok ) => setTimeout( ok, 50 ) ); return a.done; } );
      const shapes = () => does( () => { let h = 0; for ( const [ , q ] of window.skullApp.viewer.parts ) { if ( ! q.mesh ) continue; for ( const a of [ q.mesh.geometry.attributes.position.array, q.mesh.matrix.elements ] ) { const b = new Uint32Array( new Float32Array( a ).buffer ); for ( let i = 0; i < b.length; i ++ ) h = ( Math.imul( h, 31 ) + b[ i ] ) | 0; } } return h; } );
      // (which level the app wants is said here; when each came, and when the page was touched last)
      const both = await does( async () => {
        const app = window.skullApp, v = app.viewer, wait = ( ms ) => new Promise( ( ok ) => setTimeout( ok, ms ) );
        window.__levels = []; window.__touched = 0;
        for ( const type of [ 'pointerdown', 'pointermove', 'touchstart' ] ) window.addEventListener( type, () => { window.__touched = performance.now(); }, true );
        v.on( 'level', ( e ) => window.__levels.push( { level: e.level, after: performance.now() - window.__touched } ) );
        app.detail.governor.wanted = () => window.__want || v.level;
        window.__wants = ( level ) => { window.__want = level; window.__levels.length = 0; app.detail.apply( 'test' ); };
        window.__wants( 'full' );
        for ( let i = 0; i < 600 && v.level !== 'full'; i ++ ) await wait( 100 );
        window.__wants( 'medium' );
        for ( let i = 0; i < 600 && v.level !== 'medium'; i ++ ) await wait( 100 );
        return v.level === 'medium' && v.loaded( 'full' );
      } );
      t.ok( both, 'both levels are there, the lighter one on the screen' );
      await still();
      const rest = await shapes();
      const place = () => does( () => { const v = window.skullApp.viewer, m = v.motionAhead.m; return { level: v.level, t: m?.t, moved: v._motionParts?.size || 0, at: [ ...( m?.plan || [] ) ].filter( ( [ , e ] ) => e.M ).slice( 0, 3 ).map( ( [ id ] ) => id + ' ' + v.parts.get( id ).mesh.matrix.elements.map( ( x ) => x.toFixed( 9 ) ).join( ' ' ) ).join( '; ' ), levels: window.__levels.map( ( x ) => x.level + ' ' + Math.round( x.after ) ).join( ', ' ) }; } );
      const come = ( level ) => does( async ( level ) => { const v = window.skullApp.viewer; for ( let i = 0; i < 200 && v.level !== level; i ++ ) await new Promise( ( ok ) => setTimeout( ok, 50 ) ); return window.__levels.find( ( x ) => x.level === level )?.after ?? null; }, level );
      const says = ( r ) => r.level + ', ' + r.moved + ' parts, at ' + ( + r.t ).toFixed( 3 );
      const tap = async ( sel ) => { const b = await L.visible( p, sel ); await b.tap(); };
      // while a movement stands: the finer level comes late, the lighter one at once, and either way it stands where it stood
      const stands = async ( what ) => {
        const was = await place();
        await does( () => window.__wants( 'full' ) ); await p.waitForTimeout( 1500 );
        const soon = await place();
        t.ok( was.moved > 0 && soon.level === 'medium' && soon.t === was.t, what + ': finer models do not come on the screen right after the tap (' + says( soon ) + ')', JSON.stringify( soon ) );
        const after = await come( 'full' ), now = await place();
        t.ok( after >= 3900 && now.level === 'full', what + ': they come when the page has not been touched for 4 s (' + Math.round( after ) + ' ms)', JSON.stringify( now ) );
        t.ok( now.moved === was.moved && now.t === was.t && now.at === was.at, what + ': the movement stands where it stood (' + says( now ) + ')', JSON.stringify( [ was, now ] ) );
        const same = await does( ( id ) => {
          // (as a movement puts it that has never seen the other level)
          const v = window.skullApp.viewer, m = v.motionAhead.m, k = Object.fromEntries( [ 't', 'lead', 'drape' ].map( ( x ) => [ x, m[ x ] ] ) );
          const lies = () => [ ...v.parts ].filter( ( [ , q ] ) => q.mesh ).map( ( [ id, q ] ) => [ id, q.mesh.geometry.attributes.position.array.slice(), [ ...q.mesh.matrix.elements ] ] ), here = lies();
          m.stop();
          const own = new m.constructor( v, m.data, m.acting.size ? [ id ] : m.motions.map( ( x ) => x.id ), m.data.plays?.[ id ] );
          Object.assign( own, k ).set( k.t );
          const there = lies(), off = [];
          own.stop(); m.set( k.t );
          here.forEach( ( [ id, a, M ], i ) => { const [ , b, N ] = there[ i ]; let far = 0; for ( let j = 0; j < a.length; j ++ ) far = Math.max( far, Math.abs( a[ j ] - b[ j ] ) ); if ( far > 1e-6 || M.some( ( x, j ) => Math.abs( x - N[ j ] ) > 1e-9 ) ) off.push( id + ' ' + ( far * 1000 ).toFixed( 3 ) + ' mm' ); } );
          return { parts: here.length, off };
        }, id );
        t.ok( ! same.off.length, what + ': on the finer models each of ' + same.parts + ' parts lies as in a movement begun on them', same.off.slice( 0, 6 ).join( ', ' ) );
        await does( () => window.__wants( 'medium' ) );
        const back = await place();
        t.ok( back.level === 'medium' && back.moved === was.moved && back.t === was.t && back.at === was.at, what + ': lighter ones come at once, and it stands where it stood (' + says( back ) + ')', JSON.stringify( [ was, back ] ) );
      };
      await does( ( id ) => window.skullApp.pickFromList( id ), id ); await still(); await ready();
      await tap( '#motion-play' ); await p.waitForTimeout( 1200 ); await tap( '#motion-play' );
      await stands( 'a muscle\'s Play, paused' );
      await t.shot( 'play-stands' );
      await does( () => window.skullApp.viewer.select( null ) ); await still();
      t.ok( await shapes() === rest, 'with the card closed every part lies as before' );
      // a joint's movement: played from its card, paused; then it goes on
      const joint = await does( async () => {
        const app = window.skullApp, v = app.viewer, wait = ( ms ) => new Promise( ( ok ) => setTimeout( ok, ms ) );
        await app.featuresReady; app.joints.load();
        for ( let i = 0; i < 100 && ! app.joints.data?.muscles; i ++ ) await wait( 100 );
        const f = app.landmarks;
        for ( const e of f.byId.values() ) {
          const cid = e.card?.id || e.id;
          if ( e.part !== 'humerus_r' || ! Object.values( app.joints.data.joints ).some( ( j ) => ( j.card === cid || j.cards?.includes( cid ) ) && j.bones.includes( e.part ) && j.moving.includes( 'ulna_r' ) && ( j.motions || [] ).length ) ) continue;
          app.pickFromList( e.part ); await wait( 600 );
          if ( f.select( e.id ) ) { await wait( 1500 ); if ( document.querySelector( '#joint-moves .joint-move' ) ) return e.id; }
        }
        return null;
      } );
      t.ok( joint, 'the card of the elbow\'s joint is open (' + joint + ')' );
      await still(); await ready();
      await tap( '#joint-moves .joint-move' ); await p.waitForTimeout( 1200 ); await tap( '#joint-moves .joint-move' );
      await stands( 'a joint\'s movement, paused' );
      await tap( '#joint-moves .joint-move' );
      const on = await does( async () => { const m = window.skullApp.viewer.motionAhead.m, a = m?.t; await new Promise( ( ok ) => setTimeout( ok, 1500 ) ); return { a, b: m?.t, pressed: document.querySelector( '#joint-moves .joint-move' ).getAttribute( 'aria-pressed' ) }; } );
      t.ok( on.a !== on.b && on.pressed === 'true', 'and tapped again it goes on', JSON.stringify( on ) );
      await does( () => window.skullApp.viewer.select( null ) ); await still();
      t.ok( await shapes() === rest, 'with its card closed every part lies as before' );
    },
  },
  {
    // (2026-12-23) With every region and layer on, a frame set up 904 parts one by one, twice. Now the parts that look
    // alike are drawn together (js/together.js), each still in its own place: the same picture to the pixel, in a few draws.
    id: 'together', title: 'The parts are drawn together: the same picture, in a few draws', orientations: [ 'portrait' ],
    query: '?section=mix-lower_limb--bone-muscle-ligament-nerve-vessel',
    async run( t ) {
      const p = t.page;
      await L.dismissHints( p );
      const still = () => p.evaluate( async () => { const v = window.skullApp.viewer; for ( let i = 0, n = 0; i < 300 && n < 3; i ++ ) { await new Promise( ( ok ) => setTimeout( ok, 100 ) ); n = v.treesReady && ! v._solidsBusy && ! v.moving && ! v._planJob && ! v._turn && ! v._pulse && ! v.ahead.left.length && ! v.together.lighter.T ? n + 1 : 0; } } );
      await still();
      // (what may never happen on an iPad, and what this browser does not show: js/together.js, its rules for shaders)
      await p.evaluate( () => {
        const gl = window.skullApp.viewer.renderer.getContext(), to = gl.ELEMENT_ARRAY_BUFFER, sub = gl.bufferSubData;
        // (a new row, a Play's too, is filled a piece at a time before anything is drawn from it: that is no writing again)
        const drawn = new WeakSet(), many = gl.getExtension( 'WEBGL_multi_draw' ), corners = () => gl.getParameter( gl.ELEMENT_ARRAY_BUFFER_BINDING );
        for ( const [ on, names ] of [ [ gl, [ 'drawElements', 'drawElementsInstanced', 'drawRangeElements' ] ], [ many, [ 'multiDrawElementsWEBGL', 'multiDrawElementsInstancedWEBGL' ] ] ] ) for ( const n of on ? names : [] ) {
          const draw = on[ n ];
          on[ n ] = function ( ...a ) { const b = corners(); if ( b ) drawn.add( b ); return draw.apply( this, a ); };
        }
        window.__corners = 0;
        gl.bufferSubData = function ( target, ...a ) { if ( target === to && drawn.has( corners() ) ) window.__corners ++; return sub.call( this, target, ...a ); };
      } );
      const programs = () => p.evaluate( () => Math.max( ...window.skullApp.viewer.renderer.info.programs.map( ( q ) => q.id ) ) );
      const made = await programs();
      const see = async ( name, most = 60 ) => {
        const r = await p.evaluate( togetherSame );
        t.ok( togetherFine( r ) && r.drawn > 2000, name + ': the same picture as with every part drawn on its own (' + togetherSaid( r ) + '; outlines\' map: ' + r.map + ')', JSON.stringify( r ) );
        if ( most ) t.ok( r.calls <= most, name + ': ' + r.parts + ' parts drawn together and ' + r.alone + ' alone, ' + r.calls + ' draws a frame (at most ' + most + ')' );
        return r;
      };
      const does = ( f, a ) => p.evaluate( f, a );
      const first = await see( 'just opened', 40 );
      t.ok( first.parts > 150 && first.alone === 0, 'every part shown is drawn together with others (' + first.parts + ')' );
      const pick = await does( () => [ 'muscle.rectus_femoris_r', 'muscle.biceps_femoris_long_r' ].find( ( k ) => window.skullApp.viewer.parts.has( k ) ) );
      await does( ( id ) => window.skullApp.pickFromList( id ), pick ); await still();
      await see( 'a muscle picked and the rest spread' );
      await does( () => { const v = window.skullApp.viewer; v.controls._rotateLeft( 0.9 ); v.controls._rotateUp( 0.2 ); v.controls.update(); } ); await still();
      await see( 'and turned' );
      await does( () => document.getElementById( 'btn-isolate' ).click() ); await still();
      const drawn = () => does( () => { const on = [ ...window.skullApp.viewer.parts.values() ].filter( ( q ) => q.mesh?.visible ); return [ on.length, on.filter( ( q ) => q.away ).length ]; } );
      const alone = await drawn(); t.ok( alone[ 0 ] === 1, '"Only this" leaves nothing but the muscle', JSON.stringify( alone ) );
      const lone = await does( togetherSame ); t.ok( togetherFine( lone ), '"Only this": the same picture as with every part drawn on its own (' + togetherSaid( lone ) + ')', JSON.stringify( lone ) );
      await does( () => document.getElementById( 'rest-pale' ).click() ); await still();
      const pale = await drawn(); t.ok( pale[ 1 ] > 50 && pale[ 0 ] === pale[ 1 ] + 1, 'its switch brings the other layers back see-through (' + pale[ 1 ] + ' parts)', JSON.stringify( pale ) );
      await see( '"Only this" with the other layers faded' );
      await does( () => document.getElementById( 'btn-showall' ).click() ); await still();
      await does( () => window.skullApp.viewer.setLook( 'coded' ) ); await still();
      await see( 'Colour by bone' );
      await does( () => { const v = window.skullApp.viewer; v.setLook( 'natural' ); v.setTheme( v.theme === 'light' ? 'dark' : 'light' ); } ); await still();
      await see( 'the other theme' );
      t.ok( await programs() === made, 'none of these had to make a program of the graphics chip: they were ready (js/ahead.js)' );
      // a part's colour changed by some other code that says nothing to the row
      const told = await does( () => {
        const v = window.skullApp.viewer, T = v.together.table, q = T.list.find( ( s ) => s.p.mesh.visible && s.id !== v.selected ), u = q.p.mat.uniforms.uTendonCol, was = u.value.getHex(), had = q.look;
        const as = () => q.look.material.uniforms.uTendonCol.value.getHex();
        u.value.setHex( 0x00c000 ); v.renderNow(); const now = as();
        u.value.setHex( was ); v.renderNow();
        return { now, back: as() === was, same: q.look === had };
      } );
      t.ok( told.now === 0x00c000 && told.back && told.same, 'a colour changed without a word is in the very next picture', JSON.stringify( told ) );
      await does( () => { const v = window.skullApp.viewer; v.setTheme( v.theme === 'light' ? 'dark' : 'light' ); v.setOutlines( false ); } ); await still();
      await see( 'without outlines', 0 );
      await does( () => window.skullApp.viewer.setOutlines( true ) ); await still();
      // a Play bends its muscle and what goes along: those are drawn on their own, in the same picture
      const plays = await does( () => { const b = document.getElementById( 'motion-play' ); b?.click(); return !! b; } );
      t.ok( plays, 'the muscle\'s Play starts' );
      await p.waitForTimeout( 1500 );
      const bent = await see( 'a Play under way', 0 );
      t.ok( bent.bent > 0, 'the parts it bends are drawn from points of their own meanwhile (' + bent.bent + ', ' + bent.posed + ' of them put together by the graphics chip)' );
      await does( () => window.__motion?.stop?.() ); await still(); await p.waitForTimeout( 1500 ); await still();
      const after = await see( 'after the Play' );
      t.ok( after.alone <= 2, 'afterwards they are drawn together again (' + after.alone + ' alone: the picked one)' );
      const facts = await does( () => {
        const v = window.skullApp.viewer, R = v.renderer, gl = R.getContext(), flat = new Set();
        for ( const q of R.info.programs ) for ( const sh of gl.getAttachedShaders( q.program ) || [] ) if ( /\bflat\s+(varying|in|out)\b/.test( gl.getShaderSource( sh ) || '' ) ) flat.add( q.name );
        // (the count tried: nothing at all written into the corners that every picture is drawn from)
        const corners = window.__corners, to = gl.ELEMENT_ARRAY_BUFFER, bound = gl.getParameter( gl.VERTEX_ARRAY_BINDING );
        gl.bindVertexArray( null ); gl.bindBuffer( to, v.together.table.buffers.get( 'index' ).buffer ); gl.bufferSubData( to, 0, new Uint8Array( 0 ) ); gl.bindBuffer( to, null ); gl.bindVertexArray( bound );
        return { flat: [ ...flat ], corners, tried: window.__corners - corners, programs: R.info.programs.length };
      } );
      t.ok( facts.flat.length === 0, 'no shader hands a value on "flat" (iPads write the corners of every such draw anew): ' + ( facts.flat.join( ', ' ) || 'none of ' + facts.programs ) );
      t.ok( facts.corners === 0 && facts.tried === 1, 'the corners of the shapes are never written again once something was drawn from them (' + facts.corners + ' times)', JSON.stringify( facts ) );
      // nothing is drawn at rest
      const f0 = await does( () => window.skullApp.viewer.frameCount ); await p.waitForTimeout( 3000 );
      const f1 = await does( () => window.skullApp.viewer.frameCount );
      t.ok( f1 === f0, 'left alone, nothing is drawn (' + ( f1 - f0 ) + ' frames in 3 s)' );
      // the chip loses everything (an iPad does that to a page left in the background), and gives it back
      const lost = await does( async () => {
        const v = window.skullApp.viewer, x = v.renderer.getContext().getExtension( 'WEBGL_lose_context' ), wait = ( ms ) => new Promise( ( ok ) => setTimeout( ok, ms ) );
        if ( ! x ) return null;
        x.loseContext(); await wait( 300 ); x.restoreContext(); await wait( 1500 );
        return v.together.facts();
      } );
      await still();
      if ( lost ) { t.ok( lost.on, 'after the drawing was lost and given back, the parts are drawn together again' ); await see( 'after that' ); }
      // and when it cannot be: every part on its own, and the page goes on
      const out = await does( () => { const v = window.skullApp.viewer, say = console.error; console.error = () => {}; try { v.together.fail( 'tried by the check' ); } finally { console.error = say; } v.renderNow(); return { on: v.together.facts().on, calls: v.lastInfo.calls, ink: v.ink.active }; } );
      t.ok( ! out.on && out.calls > 100 && out.ink, 'should it fail on a device, every part is drawn on its own again (' + out.calls + ' draws)' );
    },
  },
  {
    // (perf pass 2, 2026-12-18: "super laggy even with muscles + bones + all regions") the whole body with every layer:
    // the page's work after it opened is over soon (no spread worked out ahead), the detailed copy is not loaded ahead,
    // a frame's own work and a muscle's motion frame fit their budgets
    id: 'perfbig', title: 'Speed of the whole body with every layer: quiet soon after opening, light frames', orientations: [ 'portrait' ],
    query: '?section=mix-skull-vertebral_column-pelvis-thorax-upper_limb-lower_limb--bone-muscle-ligament-nerve',
    async run( t ) {
      const p = t.page;
      await L.dismissHints( p );
      await p.evaluate( () => { window.__lt = []; new PerformanceObserver( ( l ) => { for ( const e of l.getEntries() ) window.__lt.push( [ e.startTime, e.duration ] ); } ).observe( { type: 'longtask' } ); } );
      const t0 = await p.evaluate( () => performance.now() );
      await p.waitForTimeout( 20000 );
      const t1 = await p.evaluate( () => performance.now() );
      const f1 = await p.evaluate( () => window.skullApp.viewer.frameCount );
      await p.waitForTimeout( 10000 );
      const still = await p.evaluate( ( f1 ) => { const v = window.skullApp.viewer; return { draws: v.frameCount - f1, ink: v.ink.active }; }, f1 );
      t.ok( still.ink && still.draws === 0, 'left alone from 20 to 30 s after opening, with outlines on, the whole body is not drawn again (' + still.draws + ' draws)' );
      const late = await p.evaluate( ( t1 ) => window.__lt.filter( ( x ) => x[ 0 ] > t1 ).reduce( ( a, x ) => a + x[ 1 ], 0 ), t1 );
      t.ok( late < 500, '20 to 30 s after opening the page is quiet (' + Math.round( late ) + ' ms of long tasks, budget 500)' );
      const r = await p.evaluate( async () => {
        const v = window.skullApp.viewer, R = v.renderer, w = v.width, h = v.height;
        R.setSize( 1, 1, false );
        const ts = [];
        for ( let i = 0; i < 20; i ++ ) { v.controls._rotateLeft( 0.02 ); v.controls.update(); const a = performance.now(); v.renderNow(); ts.push( performance.now() - a ); }
        R.setSize( w, h, false ); v.width = 0; v.resize();
        ts.sort( ( a, b ) => a - b );
        return { parts: v.parts.size, kept: [ ...v.kept.keys() ], frame: +ts[ 10 ].toFixed( 1 ) };
      } );
      t.ok( ! r.kept.includes( 'full' ), 'the detailed copy of the whole body is not loaded ahead (in memory: ' + r.kept.join( ', ' ) + ')' );
      t.ok( r.frame < 15, 'one frame of ' + r.parts + ' parts takes ' + r.frame + ' ms of the page\'s own work (budget 15)' );
      await t.shot( 'whole-body' );
      // (person, 2026-12-21: "optimize performance ... so outlines can be used with all layers and regions turned
      // on".) The outlines' off-screen picture drew every part once more, one draw each (534 draws, about as much
      // of the page's own work again as the frame itself). Now the parts go as one batch: a handful of draws, and
      // the picture is the same to the pixel as drawing them one by one, at rest, with a part picked and spread.
      // (2026-12-22) The rim of the picture, 8 pixels wide, is counted apart. The cloud's software drawing cuts a
      // triangle off at the picture's edge, and on a sliver thinner than a pixel it then sets a stray pixel with a
      // made-up number and distance, another one in the batch than one by one (430, 5 on every run since 10.2.0).
      // Move the edge a few rows away, same camera and same pixels, and it is gone; such pixels lay up to 6 from the
      // edge at this distance. Up to 2 a picture are let through there; inside the rim not one is, and the check
      // tries itself on pixels changed on purpose (`tried`).
      const inkCheck = () => p.evaluate( async () => {
        const v = window.skullApp.viewer, R = v.renderer, ink = v.ink;
        const grab = () => { const g = ink.target, px = new Uint8Array( g.width * g.height * 4 ); R.readRenderTargetPixels( g, 0, 0, g.width, g.height, px ); return px; };
        // (at rest: a sheet of cartilage that bends with its bones in the spread is drawn on its own until it has stood
        // still for a moment; where it lies exactly on a bone the two ways may then name the other of the two)
        let looks = 0;
        do { v.renderNow(); await new Promise( ( ok ) => setTimeout( ok, 250 ) ); } while ( ++ looks < 40 && ( ! v.together.facts().on || ink.lastCalls > 4 ) );
        const RIM = 8, W = () => ink.target.width, H = () => ink.target.height;
        const compare = ( A, B ) => {
          const w = W(), h = H(), out = { inside: 0, rim: 0, at: [] };
          for ( let i = 0; i < A.length; i += 4 ) if ( A[ i ] !== B[ i ] || A[ i + 1 ] !== B[ i + 1 ] || A[ i + 2 ] !== B[ i + 2 ] || A[ i + 3 ] !== B[ i + 3 ] ) {
            const x = ( i / 4 ) % w, y = Math.floor( i / 4 / w );
            if ( Math.min( x, y, w - 1 - x, h - 1 - y ) < RIM ) out.rim ++; else out.inside ++;
            if ( out.at.length < 5 ) out.at.push( x + ',' + y );
          }
          return out;
        };
        // one value of one pixel changed by 1: in the middle and in the four corners just inside the rim it counts, on the rim's last pixels it is the rim's
        const tryIt = ( B ) => {
          const w = W(), h = H(), one = ( x, y, c ) => { const A = B.slice(); A[ ( y * w + x ) * 4 + c ] ^= 1; return compare( A, B ); }, a = RIM, x1 = w - 1 - RIM, y1 = h - 1 - RIM;
          return [ [ w >> 1, h >> 1 ], [ a, a ], [ x1, a ], [ a, y1 ], [ x1, y1 ] ].every( ( [ x, y ], i ) => { const q = one( x, y, i % 4 ); return q.inside === 1 && q.rim === 0; } )
            && [ [ a - 1, h >> 1 ], [ x1 + 1, h >> 1 ], [ w >> 1, a - 1 ], [ w >> 1, y1 + 1 ] ].every( ( [ x, y ], i ) => { const q = one( x, y, i % 4 ); return q.inside === 0 && q.rim === 1; } );
        };
        let diff = 0, rim = 0, tried = false, drawn = 0, calls = 0, batched = 0; const at = [];
        for ( let k = 0; k < 3; k ++ ) {
          v.controls._rotateLeft( 0.8 ); v.controls.update();
          v.renderNow(); const A = grab(); calls = Math.max( calls, ink.lastCalls ); batched = ink.lastBatched;
          ink.oneByOne = v.together.off = true; v.renderNow(); const B = grab(); ink.oneByOne = v.together.off = false;
          const c = compare( A, B ); diff += c.inside; rim = Math.max( rim, c.rim ); at.push( ...c.at );
          if ( ! k ) tried = tryIt( B );
          for ( let i = 0; i < B.length; i += 4 ) if ( B[ i ] !== 255 ) drawn ++;
        }
        v.controls._rotateLeft( - 2.4 ); v.controls.update(); v.renderNow();
        let shown = 0; for ( const q of v.parts.values() ) if ( q.mesh && q.mesh.visible && ! q.faded ) shown ++;
        return { active: ink.active, diff, rim, tried, where: at.length ? ', at ' + at.join( ' ' ) : '', drawn, calls, batched, shown };
      } );
      const ink0 = await inkCheck();
      t.ok( ink0.active && ink0.batched === ink0.shown && ink0.calls <= 4, 'with outlines on, the outlines\' picture of ' + ink0.shown + ' parts takes ' + ink0.calls + ' draws (' + ink0.batched + ' parts drawn together; 534 draws before)' );
      t.ok( ink0.drawn > 50000 && ink0.diff === 0 && ink0.rim <= 2, 'the outlines\' picture is the same to the pixel as with every part drawn on its own (' + ink0.diff + ' pixels differ, ' + ink0.rim + ' more on the outermost 8 rows and columns, where 2 are allowed' + ink0.where + '; ' + ink0.drawn + ' compared on the model, 3 angles)' );
      t.ok( ink0.tried, 'that comparison sees a single pixel changed by one step, right up to the rim' );
      // (2026-12-23) The outlines' pass itself is drawn only on the squares a line can reach, no longer on every pixel
      // (three quarters of the screen are background with the whole body in view): the same picture to the pixel
      const mask0 = await p.evaluate( maskSame, 3 );
      t.ok( mask0.active && mask0.inked > 5000 && mask0.differ === 0, 'the outlines drawn only where a line can be: the finished picture is the same to the pixel as with the pass on the whole screen (3 angles: ' + maskSaid( mask0 ) + ')' );
      t.ok( mask0.masked === 3 && mask0.squares < 0.6, 'with the whole body in view the outlines\' pass takes ' + Math.round( mask0.squares * 100 ) + ' % of the screen at most (all of it before)' );
      const inkMs = await p.evaluate( () => {
        const v = window.skullApp.viewer, R = v.renderer, w = v.width, h = v.height, was = v.outlines;
        R.setSize( 1, 1, false );
        const on = [], off = [];
        for ( let i = 0; i < 80; i ++ ) {
          v.outlines = i % 2 === 0; v.applyVisibility();
          v.controls._rotateLeft( 0.01 ); v.controls.update();
          const a = performance.now(); v.renderNow(); ( v.outlines ? on : off ).push( performance.now() - a );
        }
        v.outlines = was; v.applyVisibility();
        R.setSize( w, h, false ); v.width = 0; v.resize();
        const med = ( x ) => { x.sort( ( a, b ) => a - b ); return x[ x.length >> 1 ]; };
        return { on: +med( on ).toFixed( 1 ), off: +med( off ).toFixed( 1 ) };
      } );
      t.ok( inkMs.on - inkMs.off < Math.max( 2, inkMs.off * 0.6 ), 'outlines add ' + ( inkMs.on - inkMs.off ).toFixed( 1 ) + ' ms to a frame\'s own work of ' + inkMs.off + ' ms (they added about 3 ms, as much as 80% again, before)' );
      // (2026-12-22) A part's fine lines go by its own number: from the 257th part on they followed another part, so the lines of
      // hidden ribs and vertebrae hung in the air as loose strokes, and a spread part's lines stayed behind
      const own = await p.evaluate( () => {
        const v = window.skullApp.viewer, I = v.innerLines, g = I.mesh.geometry, S = g.getAttribute( 'aPart' ), ends = [ g.getAttribute( 'aA' ), g.getAttribute( 'aB' ) ], near = 0.0045, seen = new Set(), off = new Set();
        for ( let i = 0; i < g.instanceCount; i ++ ) {
          const id = I.ids[ S.getX( i ) ], shape = v.parts.get( id )?.mesh?.geometry;
          seen.add( id );
          if ( ! shape ) { off.add( id ); continue; }
          if ( ! shape.boundingBox ) shape.computeBoundingBox();
          const b = shape.boundingBox;
          for ( const e of ends ) if ( e.getX( i ) < b.min.x - near || e.getX( i ) > b.max.x + near || e.getY( i ) < b.min.y - near || e.getY( i ) > b.max.y + near || e.getZ( i ) < b.min.z - near || e.getZ( i ) > b.max.z + near ) off.add( id );
        }
        // (2026-12-28) from as far off as the whole body stands the fine lines go (js/far.js, check farlines): none is drawn
        // here, and all are when they are asked for as in a figure
        const nearer = I.material.uniforms.uNearer, drawn = ( x ) => { const was = nearer.value; nearer.value = x; v.renderNow(); nearer.value = was; return I.mesh.visible; };
        const shown = drawn( 1e6 ), far = drawn( 1 );
        return { shown, far, parts: I.ids.length, seen: seen.size, late: [ ...seen ].filter( ( id ) => I.slot.get( id ) > 255 ).length, off: [ ...off ].slice( 0, 6 ) };
      } );
      t.ok( ! own.far, 'with the whole body in view no fine line is drawn: from far off they go' );
      t.ok( own.shown && own.late > 20 && own.off.length === 0, 'the fine lines of ' + own.seen + ' of the ' + own.parts + ' parts lie on their own part (' + own.late + ' of them after the 256th)', JSON.stringify( own ) );
      // (person, 2026-12-19: "when selecting a part with a lot of layer on, the spread ... lags and freezes for 10s+";
      // it was 30 to 67 s here.) Picking a bone and a muscle: the pick itself is quick, the page never stops for
      // long while the spread is worked out, and the spread comes, with no two parts left inside each other.
      // (The drawing itself is left out: in the cloud every frame of this view takes about a second of software
      // drawing, which a real screen does on its graphics chip; its own work is the frame check above.)
      const picks = await p.evaluate( async () => {
        const app = window.skullApp, v = app.viewer, draw = v.renderNow, wait = ( ms ) => new Promise( ( ok ) => setTimeout( ok, ms ) );
        v.renderNow = function () { this.frameCount = ( this.frameCount || 0 ) + 1; if ( this._drawnQ?.length ) { const q = this._drawnQ; this._drawnQ = []; for ( const f of q ) setTimeout( f, 0 ); } };
        const out = [];
        await wait( 3000 ); // (the last real frame done)
        try {
          for ( const id of [ 'femur_r', 'muscle.rectus_femoris_r', 'humerus_r' ].filter( ( k ) => v.parts.has( k ) ) ) {
            window.__lt = [];
            const t0 = performance.now();
            app.pickFromList( id );
            const sync = performance.now() - t0;
            // (person, 2026-12-21, on 9.20.6: "you remove the blue highlight": while the plan was on its way the other
            // layers stayed solid in front of the selected part and its blue outline.) At once: the part is selected
            // with its outline, and the spread is on for it.
            // (2026-12-23: several layers are one world for the spread, and the person chose that everything around the
            // selected part opens up, "I think b look better". No layer goes see-through for it any more: until the
            // parts have moved, the selected part's blue shape and outline are drawn through whatever covers it.)
            while ( ! ( v._ap.on && v._ap.id === id ) && performance.now() - t0 < 60000 ) await wait( 20 );
            const on = performance.now() - t0;
            const faded = [ ...v.parts.values() ].filter( ( p ) => p.mesh?.visible && p.faded && ! p.def.on ).length; // (not the cartilage over a picked bone's painted joint surfaces: check cartfade)
            const rim = !! ( v.selected === id && v.selRim?.visible ), through = !! ( v.xray?.visible && v.xray.geometry === v.parts.get( id ).mesh.geometry );
            while ( ! ( v._ap.on && v._ap.id === id && v._ap.plan && ! v._planJob && ! v._turn ) && performance.now() - t0 < 60000 ) await wait( 100 );
            const came = performance.now() - t0;
            await wait( 500 );
            const W = v._world(), to = new Map( [ ...v._ap.to ].map( ( [ k, x ] ) => [ k, x.toArray() ] ) );
            out.push( { id, on: Math.round( on ), faded, rim, through, sync: Math.round( sync ), came: Math.round( came ), spread: !! ( v._ap.on && v._ap.id === id && v._ap.plan ), worst: Math.round( Math.max( 0, ...window.__lt.filter( ( x ) => x[ 0 ] >= t0 - 1 ).map( ( x ) => x[ 1 ] ) ) ), left: ( v._ap.plan?.left || [] ).length,
              moved: to.size, put: ! to.has( id ), covered: Math.round( 100 * W.covered( id, v._ap.plan?.eye || W.eye, to, ( k ) => ! v.parts.get( k )?.mesh?.visible ) ) } );
          }
        } finally { v.renderNow = draw; }
        return out;
      } );
      t.ok( picks.length === 3, 'three parts to pick (' + picks.map( ( x ) => x.id ).join( ', ' ) + ')' );
      for ( const x of picks ) {
        t.ok( x.sync < 300, x.id + ': the pick itself takes ' + x.sync + ' ms (budget 300)' );
        t.ok( x.worst < 400, x.id + ': the page never stops for long while the spread is worked out (longest ' + x.worst + ' ms, budget 400)' );
        t.ok( x.rim, x.id + ': selected with its blue outline' );
        t.ok( x.on < 1000 && x.through && x.faded === 0, x.id + ': at once (' + x.on + ' ms) the spread is on and its blue shape shows through what covers it; no layer is drawn see-through (' + x.faded + ' parts)' );
        t.ok( x.spread && x.moved > 0 && x.put, x.id + ': the spread comes (' + x.came + ' ms): ' + x.moved + ' parts open up around it and it stays put' );
        t.ok( x.covered <= 20, x.id + ': then it is seen (' + x.covered + '% of it covered, at most 20)' );
        t.ok( ! x.left, x.id + ': no two parts are left inside each other (' + x.left + ')' );
      }
      // the outlines' picture again with the last part picked and spread (parts moved)
      const ink1 = await inkCheck();
      t.ok( ink1.batched === ink1.shown && ink1.calls <= 4 && ink1.drawn > 20000 && ink1.diff === 0 && ink1.rim <= 2 && ink1.tried, 'with a part picked and spread, the outlines\' picture (' + ink1.shown + ' parts, ' + ink1.calls + ' draws) is the same to the pixel as with every part drawn on its own (' + ink1.diff + ' pixels differ of ' + ink1.drawn + ', ' + ink1.rim + ' more on the rim' + ink1.where + ')' );
      const mask1 = await p.evaluate( maskSame, 3 );
      t.ok( mask1.active && mask1.inked > 2000 && mask1.differ === 0 && mask1.masked === 3, 'with a part picked and spread, the outlines drawn only where a line can be give the same picture to the pixel (3 angles: ' + maskSaid( mask1 ) + ')' );
      // (2026-12-22) What this browser lets pass and a tablet does not: a shader may take 1024 uniform vectors there (WebGL 2
      // promises 256). The fine lines' shader took two for every part, 1744 with every layer on, so on an iPad the whole body
      // lost its outlines, tendons and smooth shading (the plain look a failed shader falls back to). Asked last, so that the
      // shaders of a picked part and its spread are there too.
      const most = await p.evaluate( () => {
        const R = window.skullApp.viewer.renderer, gl = R.getContext(), out = { vectors: 0, name: '' };
        for ( const x of R.info.programs ) {
          let n = 0;
          for ( let i = 0; i < gl.getProgramParameter( x.program, gl.ACTIVE_UNIFORMS ); i ++ ) { const u = gl.getActiveUniform( x.program, i ); n += u.size * ( u.type === gl.FLOAT_MAT4 ? 4 : u.type === gl.FLOAT_MAT3 ? 3 : 1 ); }
          if ( n > out.vectors ) { out.vectors = n; out.name = x.name; }
        }
        return out;
      } );
      t.ok( most.vectors > 0 && most.vectors <= 256, 'every shader of the whole body fits a tablet: the largest (' + most.name + ') takes ' + most.vectors + ' uniform vectors of the 256 every device has' );
    },
  },
  {
    // (2026-12-23, the steady 60 frames a second goal: "the app times itself".) Two things the app now does to find
    // its own limits on the device in the student's hands. (1) The size of the moving picture (js/movesize.js): what
    // a visit learns is stored per view at rest and the next visit begins from it (every visit began sharp and went
    // down again); a stored "the small picture buys nothing" keeps the picture sharp; a Play's frames have a ladder
    // of their own. The rules themselves are tested on made-up devices in tests/move_size.mjs. (2) The frame's
    // stages timed once per view while the page is left alone (js/selftime.js): never in a browser that draws in
    // software (this one), unless forced; it leaves the picture as it was to the pixel, stores its numbers on the
    // device, shows nothing, is not run twice, and gives up after one frame that takes over 150 ms.
    id: 'selftime', title: 'The app finds its own limits: the moving picture\'s size is remembered, the frame is timed while idle', orientations: [ 'portrait' ],
    query: '?section=mix-pelvis-lower_limb--bone-muscle',
    async run( t ) {
      const VIEW = 'mix-pelvis-lower_limb--bone-muscle', KEY = VIEW + '.move';
      const settle = async ( page ) => {
        await L.dismissHints( page );
        await page.waitForFunction( () => { const v = window.skullApp.viewer; return v.treesReady && ! v._solidsBusy && ! v.moving; }, null, { timeout: 90000, polling: 500 } ).catch( () => {} );
        await page.waitForTimeout( 1000 );
      };
      // a screen of 2x from the first moment of the page (the tests' own screens are 1x, where there is one size only)
      const sharpScreen = ( page ) => page.addInitScript( () => Object.defineProperty( window, 'devicePixelRatio', { configurable: true, get: () => 2 } ) );
      // in the page: unbroken movement for `ms` (every frame asks for the next, as a drag does), and on until
      // `settled()` if that is given (five times `ms` at most); what each frame was
      const tools = ( page ) => page.evaluate( () => {
        const v = window.skullApp.viewer;
        window.__drive = ( ms, each, settled ) => new Promise( ( done ) => {
          const t0 = performance.now(), seen = [];
          const go = () => { if ( each ) each(); else { v.controls._rotateLeft( 0.02 ); v.requestRender( true ); } };
          const on = () => {
            seen.push( [ v.renderer.getPixelRatio(), v._dynKind, v._dyn ] );
            const t = performance.now() - t0;
            if ( t > ms && ( ! settled || settled() || t > ms * 5 ) ) { v.listeners.frame = v.listeners.frame.filter( ( f ) => f !== on ); done( seen ); return; }
            go();
          };
          v.on( 'frame', on ); go();
        } );
        window.__rest = async () => { for ( let i = 0; i < 200 && ( v.moving || v.renderer.getPixelRatio() !== v.highRatio ); i ++ ) await new Promise( ( r ) => setTimeout( r, 200 ) ); await new Promise( ( r ) => setTimeout( r, 400 ) ); };
        window.__hash = () => {
          const gl = v.renderer.getContext(), w = gl.drawingBufferWidth, h = gl.drawingBufferHeight;
          v.renderNow();
          const a = new Uint8Array( w * h * 4 ); gl.readPixels( 0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, a );
          let x = 0; for ( let i = 0; i < a.length; i ++ ) x = ( x * 31 + a[ i ] ) | 0;
          return w + 'x' + h + ':' + x;
        };
      } );
      const said = ( seen ) => { const m = {}; for ( const s of seen ) { const k = s[ 0 ] + 'x ' + s[ 1 ]; m[ k ] = ( m[ k ] || 0 ) + 1; } return Object.entries( m ).map( ( [ k, n ] ) => n + ' at ' + k ).join( ', ' ); };

      // 1. this browser draws in software: nothing is timed, nothing drawn for it, nothing stored
      const p = t.page;
      await settle( p );
      await p.waitForTimeout( 3500 );
      const off = await p.evaluate( ( k ) => { const s = window.skullApp.selfTime; return { state: s.state, why: s.why, frames: s.frames, time: localStorage.getItem( 'skull.selftime' ), run: localStorage.getItem( 'skull.selftime.run' ), move: localStorage.getItem( k ) }; }, KEY );
      t.ok( off.state === 'off' && off.frames === 0 && off.time === null && off.run === null, 'a browser that draws in software is not timed: nothing drawn, nothing stored', JSON.stringify( off ) );
      t.ok( off.move === null, 'a visit in which the moving picture learned nothing stores nothing about it', off.move );

      // 2. a frame that takes over 150 ms ends the timing after that frame, for good
      const slow = await p.evaluate( async () => {
        const M = await import( './js/selftime.js' ), v = window.skullApp.viewer;
        const m = new Map(), store = { getItem: ( k ) => ( m.has( k ) ? m.get( k ) : null ), setItem: ( k, x ) => { m.set( k, String( x ) ); }, removeItem: ( k ) => { m.delete( k ); } };
        const gpu = v.gpuString, draw = v.renderNow;
        v.gpuString = () => 'Apple GPU';
        v.renderNow = function () { const t0 = performance.now(); draw.call( this ); while ( performance.now() - t0 < 300 ); }; // (a device far too slow)
        let tm, c0 = v.frameCount; const begun = []; // (why a run before was cut short, if one was)
        try {
          tm = new M.StageTimer( v, { id: 'a-view', version: 'x', store } );
          const begin = tm._begin.bind( tm ); tm._begin = () => { begun.push( tm.why ); begin(); };
          tm.poke();
          for ( let i = 0; i < 150 && ( tm.state === 'wait' || tm.state === 'run' ); i ++ ) await new Promise( ( ok ) => setTimeout( ok, 200 ) );
          await new Promise( ( ok ) => setTimeout( ok, 2500 ) );
        } finally { v.gpuString = gpu; v.renderNow = draw; }
        const again = new M.StageTimer( v, { id: 'a-view', version: 'x', store } );
        return { on: v.together.facts().on, state: tm.state, slow: tm.result?.slow === true, frames: tm.frames, drawn: v.frameCount - c0, begun, again: again.state, run: m.get( 'skull.selftime.run' ) || null, kept: !! m.get( 'skull.selftime' ) };
      } );
      // (the frame, one with some of the parts drawn together and one with them drawn one by one, and the finished one again)
      t.ok( slow.state === 'done' && slow.slow && slow.frames === 4 && slow.drawn === 4 && slow.on, 'on a device whose frame takes over 150 ms the timing draws four frames, finds that drawing the parts together is not why, and stops', JSON.stringify( slow ) );
      t.ok( slow.again === 'done' && slow.kept && slow.run === null, 'and that view is not timed again', JSON.stringify( slow ) );

      // 3. the moving picture on a 2x screen: slow frames (this browser's) make it smaller, and what was learned is
      // stored at rest under the view's own name
      // (level=medium pins the level: the detail governor, which would also answer slow frames with a smaller
      // picture of its own, stays out of it)
      const a = await t.open( '?section=' + VIEW + '&level=medium', sharpScreen );
      await settle( a.page ); await tools( a.page );
      const first = await a.page.evaluate( async ( k ) => {
        const v = window.skullApp.viewer, begin = { step: v.moveSize.turn.step, low: v.lowRatio, high: v.highRatio };
        // (on until the ladder has made up its mind: where even the smallest picture is slow it measures the
        // sharp one once more before it keeps the small one, and a stop in the middle of that leaves nothing learned)
        const seen = await window.__drive( 9000, null, () => v.moveSize.turn.mode === 'normal' ); await window.__rest();
        return { begin, seen, verdict: v.moveSize.turn.verdict, step: v.moveSize.turn.save().d, rest: v.renderer.getPixelRatio(), text: localStorage.getItem( k ), keys: Object.keys( localStorage ).filter( ( x ) => /\.move$/.test( x ) ) };
      }, KEY );
      t.ok( first.begin.step === 0 && first.begin.low === 2 && first.begin.high === 2, 'a first visit begins with the sharp moving picture', JSON.stringify( first.begin ) );
      t.ok( first.step >= 1 && first.seen.some( ( s ) => s[ 0 ] < 2 ) && first.seen.every( ( s ) => s[ 0 ] >= 1 ) && first.rest === 2, 'slow frames make the moving picture smaller, never under 1x, and at rest it is sharp (' + said( first.seen ) + '; ' + first.verdict + ')', 'step ' + first.step + ', at rest ' + first.rest + 'x' );
      let kept = null; try { kept = JSON.parse( first.text ); } catch ( e ) { /* reported below */ }
      t.ok( kept && kept.v === 1 && kept.t && kept.t.d === first.step && first.keys.length === 1 && first.keys[ 0 ] === KEY, 'what the visit learned is stored at rest under the view\'s own name', String( first.text ) + ' ' + first.keys.join() );
      // the next visit begins there: its first moving frame is drawn at the stored size
      await a.page.reload(); await L.waitReady( a.page ); await settle( a.page ); await tools( a.page );
      const next = await a.page.evaluate( async ( want ) => {
        const v = window.skullApp.viewer, begin = v.moveSize.turn.step, low = v.lowRatio;
        const seen = await window.__drive( 1200 ); await window.__rest();
        return { begin, low, seen, want: Math.round( ( 2 - want / 3 ) * 100 ) / 100 };
      }, first.step );
      t.ok( next.begin === first.step && next.low === next.want && next.seen.length > 0 && next.seen[ 0 ][ 0 ] === next.want, 'the next visit begins at the stored size: step ' + next.begin + ', its first moving frame at ' + ( next.seen[ 0 ] || [] )[ 0 ] + 'x (stored ' + next.want + 'x; before, every visit began sharp)' );
      // a stored "the small picture buys nothing" keeps the picture sharp, however slow the frames
      await a.page.evaluate( ( k ) => localStorage.setItem( k, '{"v":1,"t":{"d":0,"f":0,"n":1,"h":0},"p":{"d":0,"f":0,"n":0,"h":0}}' ), KEY );
      await a.page.reload(); await L.waitReady( a.page ); await settle( a.page ); await tools( a.page );
      const sharp = await a.page.evaluate( async () => { const seen = await window.__drive( 6000 ); await window.__rest(); return seen; } );
      t.ok( sharp.length >= 4 && sharp.every( ( s ) => s[ 0 ] === 2 ), 'with the mark "a smaller picture buys nothing here" the picture stays sharp while it turns (' + said( sharp ) + ')' );
      // a malformed store counts as nothing learned
      await a.page.evaluate( ( k ) => localStorage.setItem( k, '{"v":1,"t":{"d":"x"},"p":7' ), KEY );
      await a.page.reload(); await L.waitReady( a.page ); await settle( a.page ); await tools( a.page );
      const bad = await a.page.evaluate( () => { const v = window.skullApp.viewer; return [ v.moveSize.turn.step, v.moveSize.play.step ]; } );
      t.ok( bad[ 0 ] === 0 && bad[ 1 ] === 0, 'a malformed store counts as nothing learned', bad.join() );

      // 4. a Play's frames go to the Play's own ladder; a Play that stands still, turned by hand, is plain turning.
      // (The viewer tells a Play's frame by the new set of parts that MuscleMotion.set makes for every pose,
      // viewer._motionParts: if this fails after a change of the engine, see Viewer._frame.)
      const play = await a.page.evaluate( async () => {
        const M = await import( './js/muscle_motion.js' ), v = window.skullApp.viewer, urls = [].concat( v.section.motionsUrl || [] );
        const data = {};
        for ( const x of await Promise.all( urls.map( ( u ) => fetch( u ).then( ( r ) => r.json() ) ) ) ) for ( const [ k, val ] of Object.entries( x ) ) data[ k ] = Array.isArray( val ) ? [ ...( data[ k ] || [] ), ...val ] : val && typeof val === 'object' ? { ...( data[ k ] || {} ), ...val } : val;
        const id = [ 'muscle.rectus_femoris_r', 'muscle.sartorius_r', 'muscle.vastus_lateralis_r' ].find( ( k ) => v.parts.has( k ) );
        const m = id && new M.MuscleMotion( v, data, [ id ] );
        if ( ! m || ! m.ok ) return null;
        let at = 0.1;
        const during = await window.__drive( 2500, () => { at = Math.min( 1, at + 0.03 ); m.set( at ); } );
        await new Promise( ( r ) => setTimeout( r, 500 ) );
        const held = await window.__drive( 2000 );
        m.stop(); await window.__rest();
        const after = await window.__drive( 1200 ); await window.__rest();
        return { during, held, after };
      } );
      t.ok( !! play, 'the view has a Play to run' );
      if ( play ) {
        t.ok( play.during.length >= 2 && play.during.slice( 1 ).every( ( s ) => s[ 1 ] === 'play' ), 'while a Play moves the muscles its frames are judged on their own (' + said( play.during ) + ')' );
        t.ok( play.held.length >= 2 && play.held.slice( - 1 )[ 0 ][ 1 ] === 'turn' && play.after.every( ( s ) => s[ 1 ] === 'turn' ), 'a Play that stands still, turned by hand, and turning after it are plain turning (' + said( play.held ) + '; ' + said( play.after ) + ')' );
      }

      // 5. the timing itself, forced in this browser, on a 2x screen: every stage gets its number, the picture and
      // its size are as before, the numbers are on the device, nothing shows, and it is not done twice
      const b = await t.open( '?section=' + VIEW + '&level=medium&selftime=1', sharpScreen );
      await settle( b.page ); await tools( b.page );
      const before = await b.page.evaluate( () => window.__hash() );
      await b.page.waitForFunction( () => { const s = window.skullApp.selfTime.state; return s !== 'wait' && s !== 'run'; }, null, { timeout: 240000, polling: 500 } ).catch( () => {} );
      const done = await b.page.evaluate( () => {
        const s = window.skullApp.selfTime, v = window.skullApp.viewer;
        const shows = [ ...document.querySelectorAll( 'body *' ) ].filter( ( e ) => e.children.length === 0 && e.offsetParent !== null && /Timed while idle|selftime/i.test( e.textContent || '' ) ).length;
        return { state: s.state, why: s.why, r: s.result, frames: s.frames, count: v.frameCount, ratio: v.renderer.getPixelRatio(), high: v.highRatio, masked: v.ink.masked, noInk: !! v._noInkPass, hash: window.__hash(),
          stored: localStorage.getItem( 'skull.selftime' ), run: localStorage.getItem( 'skull.selftime.run' ), shows, panel: ! document.getElementById( 'speed' ).hidden };
      } );
      const r = done.r || {};
      t.ok( done.state === 'done' && ! r.slow && [ 'page', 'frame', 'map', 'model', 'ink', 'inkWhole', 'small' ].every( ( k ) => Number.isFinite( r[ k ] ) && r[ k ] >= 0 ) && Array.isArray( r.remade )
        && Array.isArray( r.ways ) && r.ways.length === 4 && r.ways.every( ( x ) => x > 0 ) && r.other === 0,
        'left alone, the page times its frame: every stage has its number (' + JSON.stringify( r ) + ')', done.state + ' ' + done.why );
      t.ok( r.frame >= r.page && r.frame >= r.small && r.inkWhole >= r.ink, 'the numbers hang together: the page\'s own work lies inside the frame (' + r.page + ' of ' + r.frame + ' ms), the small picture is not slower (' + r.small + '), the outlines on the whole screen not faster than on their squares (' + r.inkWhole + ' against ' + r.ink + ')' );
      t.ok( done.ratio === done.high && done.masked === true && ! done.noInk && done.hash === before, 'afterwards the view is as it was: sharp, the outlines on their squares, the picture the same to the pixel', JSON.stringify( { ratio: done.ratio, masked: done.masked, noInk: done.noInk, same: done.hash === before } ) );
      let all = null; try { all = JSON.parse( done.stored ); } catch ( e ) { /* reported below */ }
      t.ok( all && all.v === 1 && all.views && all.views[ VIEW ] && all.views[ VIEW ].frame === r.frame && done.run === null, 'the numbers are kept on the device under the view\'s name', String( done.stored ).slice( 0, 160 ) );
      t.ok( done.shows === 0 && ! done.panel, 'nothing of it shows on the page', done.shows + ' places' );
      await b.page.waitForTimeout( 5000 );
      const later = await b.page.evaluate( () => window.skullApp.viewer.frameCount );
      t.ok( later === done.count + 1, 'once it is done nothing more is drawn at rest (' + ( later - done.count - 1 ) + ' frames in 5 s)' ); // (+1: the picture read for this check)
      await b.page.reload(); await L.waitReady( b.page ); await settle( b.page );
      await b.page.waitForTimeout( 4000 );
      const again = await b.page.evaluate( () => { const s = window.skullApp.selfTime; return { state: s.state, frames: s.frames, at: s.result?.at }; } );
      t.ok( again.state === 'done' && again.frames === 0 && again.at === r.at, 'the next visit of the view does not time it again', JSON.stringify( again ) );
      // a touch in the middle of a run stops it; it comes to its end at a later rest. (The timing is held back,
      // as by any work of the page's own, until the finger is ready: it takes seconds in this browser and was
      // over before the finger came down when the page took its time to open.)
      await b.page.evaluate( () => localStorage.removeItem( 'skull.selftime' ) );
      await b.page.reload();
      await b.page.waitForFunction( () => {
        const s = window.skullApp?.selfTime; if ( ! s ) return false;
        const busy = s.busy; s.busy = () => true;
        window.__go = () => { s.busy = busy; s.poke(); };
        return true;
      }, null, { timeout: 90000, polling: 20 } );
      await L.waitReady( b.page ); await settle( b.page );
      const box = await b.page.evaluate( () => { const q = document.getElementById( 'view' ).getBoundingClientRect(); return { x: q.left + q.width / 2, y: q.top + q.height / 2 }; } );
      const held = await b.page.evaluate( () => { const s = window.skullApp.selfTime, was = { state: s.state, tries: s.tries, frames: s.frames }; window.__go(); return was; } );
      t.ok( held.state === 'wait' && held.tries === 0 && held.frames === 0, 'while the page has work of its own the timing waits', JSON.stringify( held ) );
      await b.page.waitForFunction( () => window.skullApp.selfTime.state === 'run', null, { timeout: 120000, polling: 50 } ).catch( () => {} );
      await L.fingerPath( b.page, L.line( box.x, box.y, box.x + 50, box.y, 5 ), 30, 0 );
      await b.page.waitForTimeout( 600 );
      const cut = await b.page.evaluate( () => { const s = window.skullApp.selfTime, v = window.skullApp.viewer; return { state: s.state, why: s.why, tries: s.tries, masked: v.ink.masked, noInk: !! v._noInkPass }; } );
      t.ok( cut.state === 'wait' && /used/.test( cut.why ) && cut.masked === true && ! cut.noInk, 'a touch in the middle of the timing stops it at once', JSON.stringify( cut ) );
      await b.page.waitForFunction( () => window.skullApp.selfTime.state === 'done', null, { timeout: 240000, polling: 500 } ).catch( () => {} );
      const end = await b.page.evaluate( () => { const s = window.skullApp.selfTime, v = window.skullApp.viewer; return { state: s.state, tries: s.tries, ratio: v.renderer.getPixelRatio(), high: v.highRatio, masked: v.ink.masked, run: localStorage.getItem( 'skull.selftime.run' ) }; } );
      t.ok( end.state === 'done' && end.tries === 2 && end.ratio === end.high && end.masked === true && end.run === null, 'and it comes to its end at the next rest', JSON.stringify( end ) );
      // 6. a device that is slower at drawing the parts together (js/together.js) goes back to one by one, by itself, the
      // picture the same, and stays so until the app's next version
      // (the page's own timing above may have found that already, when this machine was held up in the middle of it: begun anew then)
      if ( ! await b.page.evaluate( () => window.skullApp.viewer.together.facts().on ) ) {
        await b.page.evaluate( () => localStorage.removeItem( 'skull.selftime.apart' ) );
        await b.page.reload(); await L.waitReady( b.page ); await settle( b.page );
      }
      await tools( b.page );
      const apart = await b.page.evaluate( async () => {
        const M = await import( './js/selftime.js' ), v = window.skullApp.viewer, md = v.renderer.extensions.get( 'WEBGL_multi_draw' ), own = md.multiDrawElementsWEBGL;
        const m = new Map(), store = { getItem: ( k ) => ( m.has( k ) ? m.get( k ) : null ), setItem: ( k, x ) => { m.set( k, String( x ) ); }, removeItem: ( k ) => { m.delete( k ); } };
        const was = v.together.facts().on, before = window.__hash();
        md.multiDrawElementsWEBGL = function ( ...x ) { const t0 = performance.now(); own.apply( this, x ); while ( performance.now() - t0 < 80 ); };
        const tm = new M.StageTimer( v, { id: 'a-view', version: 'x', store, force: true } );
        try { tm.poke(); for ( let i = 0; i < 600 && ( tm.state === 'wait' || tm.state === 'run' ); i ++ ) await new Promise( ( ok ) => setTimeout( ok, 200 ) ); } finally { md.multiDrawElementsWEBGL = own; }
        const f = v.together.facts();
        return { was, on: f.on, why: f.why, state: tm.state, ways: tm.result?.ways, apart: tm.result?.apart === true, same: window.__hash() === before, kept: M.fasterApart( store, 'x' ), next: M.fasterApart( store, 'y' ), rows: v.together.tables.size, line: M.timeLine( tm.result ).includes( 'one by one here' ) };
      } );
      t.ok( apart.was && ! apart.on && /slower/.test( apart.why ) && apart.state === 'done' && apart.apart && apart.line && apart.rows === 0, 'a device that is slower at drawing the parts together (' + ( apart.ways || [] ).slice( 0, 2 ).join( ' against ' ) + ' ms) goes back to one by one', JSON.stringify( apart ) );
      t.ok( apart.same, 'and the picture is the same to the pixel' );
      t.ok( apart.kept && ! apart.next, 'it is remembered for this version of the app, and tried again with the next', JSON.stringify( apart ) );
      const opens = {};
      for ( const mark of [ 'this', 'older' ] ) {
        await b.page.evaluate( ( x ) => localStorage.setItem( 'skull.selftime.apart', x === 'this' ? window.skullApp.version : '1.0.0' ), mark );
        await b.page.reload(); await L.waitReady( b.page ); await settle( b.page );
        opens[ mark ] = await b.page.evaluate( () => window.skullApp.viewer.together.facts().on );
      }
      t.ok( opens.this === false && opens.older === true, 'the next visit begins with it', JSON.stringify( opens ) );
      // 7. ... and so does one that makes another picture of them (here half of every part is missing)
      const odd = await b.page.evaluate( async () => {
        const M = await import( './js/selftime.js' ), v = window.skullApp.viewer, md = v.renderer.extensions.get( 'WEBGL_multi_draw' ), own = md.multiDrawElementsWEBGL, gpu = v.gpuString;
        const m = new Map(), store = { getItem: ( k ) => ( m.has( k ) ? m.get( k ) : null ), setItem: ( k, x ) => { m.set( k, String( x ) ); }, removeItem: ( k ) => { m.delete( k ); } };
        v.gpuString = () => 'Apple GPU'; // (not forced: it stops at this browser's first slow frame, right after the look at both ways)
        md.multiDrawElementsWEBGL = function ( mode, counts, ...x ) { own.call( this, mode, counts.map( ( n ) => Math.floor( n / 6 ) * 3 ), ...x ); };
        const tm = new M.StageTimer( v, { id: 'a-view', version: 'x', store } );
        try { tm.poke(); for ( let i = 0; i < 300 && ( tm.state === 'wait' || tm.state === 'run' ); i ++ ) await new Promise( ( ok ) => setTimeout( ok, 200 ) ); } finally { md.multiDrawElementsWEBGL = own; v.gpuString = gpu; }
        const f = v.together.facts();
        return { on: f.on, why: f.why, state: tm.state, other: tm.result?.other, kept: M.fasterApart( store, 'x' ) };
      } );
      t.ok( ! odd.on && /picture/.test( odd.why ) && odd.other > 5 && odd.kept, 'a device that makes another picture of the parts drawn together goes back to one by one too', JSON.stringify( odd ) );
      t.ok( ! a.page.problems.length && ! b.page.problems.length, 'no errors on the pages opened for this check', [ ...a.page.problems, ...b.page.problems ].slice( 0, 6 ).join( ' | ' ) );
    },
  },
  {
    id: 'boot', title: 'App opens, model drawn, no errors',
    async run( t ) {
      t.ok( await t.page.locator( 'canvas' ).count() > 0, '3D canvas present' );
      t.ok( !! await L.bonePoint( t.page ), 'model visible on screen' );
      await t.shot( 'opened' );
    },
  },
  {
    id: 'view3d', title: '3D view: drag turns it, flick glides then rests, view buttons',
    async run( t ) {
      const p = t.page, vp = p.viewportSize();
      await L.dismissHints( p );
      const cx = vp.width / 2, cy = vp.height * 0.45;
      const a = await L.shot( p );
      await L.slowDrag( p, [ cx - 120, cy ], [ cx + 120, cy ] );
      await p.waitForTimeout( 2500 );
      const b = await L.shot( p );
      t.ok( await L.diff( p, a, b ) > 0.01, 'one-finger drag turns the model' );
      const held = await L.turnDuring( p, 1200 ); // after a drag that stops before lifting: almost still
      // a software-drawn page (no GPU) is slow, so a flick can reach it too late to count as one:
      // up to three tries, as a finger would try again
      let glide = null;
      for ( let i = 0; i < 3 && ! ( glide > 5 ); i ++ ) { // a fast iPad glides tens of degrees; the slow cloud browser a few
        await L.flick( p, [ cx + 200, cy ], [ cx - 200, cy ] );
        glide = await L.turnDuring( p, 1500 );
        if ( ! ( glide > 5 ) ) await p.waitForTimeout( 1500 );
        if ( glide > 1 && glide > 3 * ( held || 0 ) ) break;
      }
      t.ok( glide !== null && glide > 1 && glide > 3 * ( held || 0 ), 'after a flick the model keeps turning, then slows (' + ( glide ?? 0 ).toFixed( 1 ) + ' deg after lifting; ' + ( held ?? 0 ).toFixed( 1 ) + ' after a held drag)', null, 'momentum' );
      await p.waitForTimeout( 2500 );
      const d0 = await L.shot( p ); await p.waitForTimeout( 500 ); const d1 = await L.shot( p );
      t.ok( await L.diff( p, d0, d1 ) < 0.001, 'the glide comes to rest (no endless redraw)' );
      const btn = p.locator( '#views button' ).first();
      await btn.tap(); await p.waitForTimeout( 2000 );
      const e = await L.shot( p );
      t.ok( await L.diff( p, d1, e ) > 0.01, 'a view button (' + ( await btn.textContent() ).trim() + ') turns the model' );
      await t.shot( 'after-view-button' );
    },
  },
  {
    id: 'card', title: 'Tap a part: its card opens, every tab opens, card closes',
    async run( t ) {
      // The data first (tools/sources/check.mjs): the lists that the cards are read from name every id once, and every
      // source that a card cites is listed. (Of two sources with one id the app shows the later one and says nothing:
      // since 11.8.0 18 sources stood in the list twice, two of them under two titles.)
      const repo = path.resolve( path.dirname( fileURLToPath( import.meta.url ) ), '..', '..' );
      const listed = spawnSync( process.execPath, [ path.join( repo, 'tools', 'sources', 'check.mjs' ) ], { encoding: 'utf8' } );
      t.ok( listed.status === 0, 'data: every source, card and fact is listed once, and every source that a card cites is listed (tools/sources/check.mjs)',
        ( listed.stdout || listed.stderr || '' ).trim().split( '\n' ).slice( 0, 8 ).join( ' | ' ) );
      const p = t.page;
      if ( ! await tapBone( t ) ) return;
      await L.dismissHints( p );
      t.ok( await cardShown( p ), 'card opens on a tap' );
      t.ok( ( await p.textContent( '#card-name' ) || '' ).trim().length > 1, 'card shows the part name' );
      const tabs = await L.cardTabs( p );
      t.ok( tabs.length >= 2, 'card has sections (' + tabs.map( ( x ) => x.name ).join( ', ' ) + ')' );
      for ( const [ i, { id, name } ] of tabs.entries() ) {
        await L.openCardTab( p, id );
        t.ok( ( await p.innerText( '#card-panel-' + id ) ).trim().length > 0, 'section "' + name + '" shows something' );
        if ( i === 1 ) await t.shot( 'card-tab-' + ( i + 1 ) );
      }
      await p.tap( '#card-close' ); await p.waitForTimeout( 800 );
      t.ok( ! await cardShown( p ), 'X closes the card' );
    },
  },
  {
    id: 'notes', title: 'Notes: new page saved at once, finger drawing, sticky note, scrolling, all kept after reload',
    async run( t ) {
      const p = t.page;
      // (notes pinned before the wrist was set right on the forearm: each still on its bone)
      const spots = spawnSync( process.execPath, [ path.join( path.dirname( fileURLToPath( import.meta.url ) ), '..', 'places.mjs' ) ], { encoding: 'utf8' } );
      t.ok( spots.status === 0, 'data: a note pinned to a hand made before 2026-12-23 stays on its bone (tests/places.mjs)', ( spots.stdout || spots.stderr || '' ).trim().split( '\n' ).slice( - 8 ).join( ' | ' ) );
      if ( ! await openNotePage( t, rx( 'kẻ dòng', 'lined' ) ) ) return;
      let st = await L.notesStore( p );
      const pg = st.pages.find( ( x ) => ! x.deleted );
      t.ok( !! pg, 'a new page is saved the moment it opens, before anything is written', JSON.stringify( st.pages ) );
      // draw with a finger (turn the finger button on if it is off)
      const finger = await L.visible( p, '#np-finger' );
      t.ok( !! finger, '"Draw with finger" is on the toolbar' );
      if ( finger && await finger.getAttribute( 'aria-pressed' ) !== 'true' ) { await finger.tap(); await p.waitForTimeout( 300 ); }
      const vp = p.viewportSize(), x0 = vp.width * 0.38, x1 = vp.width * 0.62, y0 = vp.height * 0.3, y1 = vp.height * 0.45;
      await L.fingerPath( p, L.line( x0, y0, x1, y1 ) ); await L.fingerPath( p, L.line( x0, y1, x1, y0 ) );
      await p.waitForTimeout( 1500 );
      st = await L.notesStore( p );
      const strokes = st.blobs.filter( ( b ) => b.type === 'stroke' && ! b.deleted ).length;
      t.ok( strokes >= 2, 'finger strokes are saved (' + strokes + ')' );
      await t.shot( 'drawn' );
      // a sticky note
      const add = await L.visible( p, '.np-tool[aria-label="Thêm"], .np-tool[aria-label="Add"], .np-tool[title="Thêm"], .np-tool[title="Add"]' );
      t.ok( !! add, 'the + (add) tool is on the toolbar' );
      if ( add ) {
        await add.tap(); await p.waitForTimeout( 600 );
        const stick = await L.visible( p, '#np-add-sticky' );
        t.ok( !! stick, 'the add menu offers a sticky note' );
        if ( stick ) {
          await stick.tap(); await p.waitForTimeout( 800 );
          const ta = await L.visible( p, '.np-sticky' );
          t.ok( !! ta, 'a sticky note appears on the page' );
          if ( ta ) { await ta.fill( 'kiểm tra' ); await p.waitForTimeout( 300 ); }
          await t.shot( 'sticky' );
          await p.touchscreen.tap( 30, vp.height - 30 ); await p.waitForTimeout( 1500 );
          st = await L.notesStore( p );
          t.ok( st.blobs.some( ( b ) => b.type === 'box' && b.note && ! b.deleted ), 'the sticky note is saved' );
        }
      }
      // the scroll handle (finger drawing on): dragging its knob moves the page
      const thumb = await L.visible( p, '.ink-scroll-thumb' );
      t.ok( !! thumb, 'a scroll handle shows while drawing with a finger' );
      if ( thumb ) {
        const before = await L.shot( p );
        const bb = await thumb.boundingBox();
        await L.fingerPath( p, L.line( bb.x + bb.width / 2, bb.y + bb.height / 2, bb.x + bb.width / 2, bb.y + bb.height / 2 + 250 ), 30, 300 );
        await p.waitForTimeout( 1200 );
        t.ok( await L.diff( p, before, await L.shot( p ) ) > 0.02, 'dragging the scroll handle scrolls the page' );
      }
      // finger drawing off: one finger scrolls the page
      if ( finger ) {
        await finger.tap(); await p.waitForTimeout( 400 );
        const before = await L.shot( p );
        await L.fingerPath( p, L.line( vp.width / 2, vp.height * 0.4, vp.width / 2, vp.height * 0.75 ), 30, 300 );
        await p.waitForTimeout( 1200 );
        t.ok( await L.diff( p, before, await L.shot( p ) ) > 0.02, 'with finger drawing off, one finger scrolls the page' );
        const strokesNow = ( await L.notesStore( p ) ).blobs.filter( ( b ) => b.type === 'stroke' && ! b.deleted ).length;
        t.ok( strokesNow === strokes, 'scrolling does not draw' );
      }
      // leave, reload: everything is still there (notes are never lost)
      const kept = await L.notesStore( p );
      await p.tap( '.np-back' ).catch( () => {} ); await p.waitForTimeout( 800 );
      await p.reload(); await L.waitReady( p );
      const after = await L.notesStore( p );
      const lost = kept.blobs.filter( ( b ) => ! b.deleted && ! after.blobs.some( ( a ) => a.id === b.id && ! a.deleted ) );
      const lostPages = kept.pages.filter( ( x ) => ! x.deleted && ! after.pages.some( ( a ) => a.id === x.id && ! a.deleted ) );
      t.ok( ! lost.length && ! lostPages.length, 'after a reload every page, stroke and sticky note is still there', JSON.stringify( { lost, lostPages } ) );
      const mine = await L.visible( p, '#my-notes-quick' );
      if ( mine ) { await L.dismissHints( p ); await mine.tap(); await p.waitForTimeout( 1500 ); await t.shot( 'my-notes-after-reload' ); }
    },
  },
  {
    // (2026-12-22, live 9.28.0) A new picture on a note page, whatever brought it (a stroke or a note on the split or
    // full screen 3D, a camera button, a photo), landed in the middle of what showed, on top of what was written there.
    // And every stroke inside a picture's frame went along when it was moved, made smaller or turned, and was erased
    // with it: also writing that was there before the picture.
    // Here by real touches: with writing in the middle, a stroke on the split 3D, the small window's camera and a
    // photo each bring a picture to a free place (so do a new sticky note and a new checklist, which had the same
    // fault); an empty page still gets it in the middle. A picture dragged over
    // writing, then moved, made smaller, turned and deleted takes only what was drawn on it, and Undo puts everything
    // back. A page written full takes no picture: the stroke stays on the 3D, a message says why, and its button
    // brings a new page that takes the stroke. (Where the free place is: node tests/page_room.mjs. Pages made on the
    // live version: notes_gate.mjs.)
    id: 'picroom', title: 'Notes: a new picture or note goes where the page is free, and writing that was there first is never taken along or erased with it',
    async run( t ) {
      const p = t.page, J = JSON.stringify, h = noteHand( p ), ok = ( c, what, more ) => t.ok( c, what, more );
      if ( ! await openNotePage( t, rx( 'kẻ dòng', 'lined' ) ) ) return;
      const inside = ( s, r ) => Object.keys( s.strokes ).filter( ( id ) => { const q = s.strokes[ id ]; return q[ 0 ] >= r[ 0 ] - 3 && q[ 2 ] <= r[ 2 ] + 3 && q[ 1 ] >= r[ 1 ] - 3 && q[ 3 ] <= r[ 3 ] + 3; } );
      // the picture that came between a and b lies on nothing, and nothing that was there changed
      const clear = ( a, b, what, strokes = 0 ) => {
        const fresh = h.pics( b ).filter( ( x ) => ! a.boxes[ x.id ] ), q = fresh[ 0 ];
        t.ok( fresh.length === 1, what + ' brings one picture', J( { before: h.pics( a ).length, after: h.pics( b ).length, notice: b.notice } ) );
        if ( ! q ) return null;
        const hit = [ ...Object.values( a.strokes ), ...Object.values( a.boxes ).map( ( x ) => x.rect ) ].filter( ( r ) => over( r, q.rect ) );
        t.ok( ! hit.length && q.rect[ 0 ] >= 0 && q.rect[ 1 ] >= 0 && q.rect[ 2 ] <= a.sheet[ 0 ] && q.rect[ 3 ] <= a.sheet[ 1 ], what + ': the picture lies on free paper', hit.length + ' of what is on the page lies under it; picture ' + J( q.rect ) );
        t.ok( Object.keys( a.strokes ).every( ( id ) => J( a.strokes[ id ] ) === J( b.strokes[ id ] ) ) && Object.keys( a.boxes ).every( ( id ) => J( a.boxes[ id ] ) === J( b.boxes[ id ] ) ), what + ': everything on the page is where it was' );
        if ( strokes ) t.ok( inside( b, q.rect ).length === strokes && Object.keys( b.strokes ).length === Object.keys( a.strokes ).length + strokes, what + ': the stroke lies on the picture', J( { onIt: inside( b, q.rect ).length, strokes: [ Object.keys( a.strokes ).length, Object.keys( b.strokes ).length ] } ) );
        return q;
      };
      // an empty page: in the middle of what shows, as it always was
      await h.pen();
      t.ok( await h.mode( 'mini' ), 'the small 3D window opens' );
      const e0 = await h.read();
      await h.tap( '#np-mini-snap' );
      const e1 = await h.until( ( s ) => h.pics( s ).length === 1 ), e = h.pics( e1 )[ 0 ], area = await p.locator( '#np-area' ).boundingBox(), v = e0.view;
      const mid = e && [ ( area.width / 2 - v.ox ) / v.scale - ( e.rect[ 0 ] + e.rect[ 2 ] ) / 2, ( area.height / 2 - v.oy ) / v.scale - ( e.rect[ 1 ] + e.rect[ 3 ] ) / 2 ];
      t.ok( !! mid && Math.abs( mid[ 0 ] ) < 2 && Math.abs( mid[ 1 ] ) < 2, 'an empty page gets its picture in the middle of what shows', J( { picture: e && e.rect, off: mid } ) );
      await h.undo();
      t.ok( ! h.pics( await h.read() ).length, 'Undo takes it off again' );
      await h.off();

      // three rows of writing in the middle, then a picture each way
      const rows = [];
      for ( const y of [ 520, 560, 600 ] ) for ( const x of [ 180, 330, 480 ] ) rows.push( [ x, y, 110 ] );
      const older = await h.write( rows );
      t.ok( older.length === rows.length, 'nine words written with a finger in the middle of the page', older.length );
      // a sticky note and a checklist from the Add menu: on free paper too
      for ( const [ what, id ] of [ [ 'a sticky note', '#np-add-sticky' ], [ 'a checklist', '#np-add-checklist' ] ] ) {
        const had = await h.read();
        await h.tap( '.np-tool[data-tool="add"]' ); await h.tap( id, 600 );
        await p.keyboard.type( 'Ôn lại' ); await h.wait( 300 );
        const typing = await L.onTop( p, '.np-box-edit' ), others = typing && Object.keys( typing.cover ).filter( ( x ) => ! /^\.np-box-(grip|del)/.test( x ) ); // (its own grips stand on its edges)
        await p.touchscreen.tap( 30, p.viewportSize().height - 30 ); await h.wait( 500 );
        const now = await h.read(), box = Object.keys( now.boxes ).filter( ( x ) => ! had.boxes[ x ] ).map( ( x ) => now.boxes[ x ].rect )[ 0 ];
        const hit = box ? Object.values( had.strokes ).filter( ( r ) => over( r, box ) ).length : - 1;
        t.ok( !! box && ! hit && Object.keys( had.strokes ).every( ( x ) => J( had.strokes[ x ] ) === J( now.strokes[ x ] ) ), what + ' lies on free paper, the writing is where it was', J( { box, onStrokes: hit } ) );
        t.ok( !! typing && ! others.length && typing.box[ 1 ] > 100 && typing.box[ 1 ] + typing.box[ 3 ] < p.viewportSize().height, what + ' is typed in where it shows', J( typing ) );
        if ( id === '#np-add-sticky' ) await t.shot( 'picroom-sticky' );
        await h.undo();
        t.ok( J( ( await h.read() ).boxes ) === J( had.boxes ), 'Undo takes ' + what + ' off again' );
      }
      t.ok( await h.mode( 'split' ), 'the split 3D opens' );
      let a = await h.read();
      await h.on3d( 0.42, 0.42, 0.58, 0.5 );
      let b = await h.until( ( s ) => h.pics( s ).length === 1 && Object.keys( s.strokes ).length > Object.keys( a.strokes ).length );
      const first = clear( a, b, 'a stroke on the split 3D', 1 );
      await t.shot( 'picroom-split' );
      await h.off();
      await h.mode( 'mini' );
      a = await h.read();
      await h.tap( '#np-mini-snap' );
      b = await h.until( ( s ) => h.pics( s ).length === 2 );
      clear( a, b, 'the small window\'s camera' );
      await h.off();
      const jpg = await p.evaluate( () => { const c = document.createElement( 'canvas' ); c.width = 800; c.height = 600; const x = c.getContext( '2d' ); x.fillStyle = '#2f8f6b'; x.fillRect( 0, 0, 800, 600 ); return c.toDataURL( 'image/jpeg', 0.8 ).split( ',' )[ 1 ]; } );
      a = await h.read();
      const chooser = p.waitForEvent( 'filechooser', { timeout: 8000 } );
      await h.tap( '.np-tool[data-tool="add"]' ); await h.tap( '#np-add-photo' );
      await ( await chooser ).setFiles( { name: 'photo.jpg', mimeType: 'image/jpeg', buffer: Buffer.from( jpg, 'base64' ) } );
      b = await h.until( ( s ) => h.pics( s ).length === 3 );
      clear( a, b, 'a photo' );
      await t.shot( 'picroom-three-pictures' );
      await h.undo(); await h.undo();

      // the 3D picture dragged over the writing by hand, one more stroke on it; then it is changed in each way
      if ( first ) {
        t.ok( await h.choose( first.id ), 'a tap with the text tool chooses the picture' );
        const r = first.rect;
        await h.move( first.id, 322 - r[ 0 ], 500 - r[ 1 ] );
        let s = await h.read();
        const q = h.pics( s )[ 0 ], under = older.filter( ( id ) => inside( s, q.rect ).includes( id ) );
        t.ok( under.length >= 4 && older.every( ( id ) => s.strokes[ id ] ), 'the picture is dragged over the writing (' + under.length + ' words under it), all of it still there', J( { picture: q.rect, under: under.length } ) );
        const more = await h.write( [ [ q.rect[ 0 ] + 20, q.rect[ 3 ] - 14, 90 ] ] );
        s = await h.read();
        const own = inside( s, q.rect ).filter( ( id ) => ! older.includes( id ) );
        t.ok( more.length === 1 && own.length === 2, 'two strokes were drawn on the picture itself (one on the 3D, one on the page)', J( { own: own.length, more: more.length } ) );
        await h.changePicture( ok, 'a picture over writing', older, own );
        await t.shot( 'picroom-over-writing' );
        // deleted for good: the page is as the writing left it
        if ( await h.choose( h.pics( await h.read() )[ 0 ].id ) ) await h.remove();
        s = await h.read();
        t.ok( ! h.pics( s ).length && J( Object.keys( s.strokes ).sort() ) === J( [ ...older ].sort() ), 'the picture deleted for good: all the writing is on the page and nothing else', J( Object.keys( s.strokes ).length ) );
        await t.shot( 'picroom-picture-deleted' );
      }

      // a page written full
      const lines = await p.evaluate( async () => {
        const g = ( await import( './js/note_page.js' ) ).openPage(), W = g.page.sheet.w, H = g.page.sheet.h;
        let n = 0;
        for ( let y = 40; y < H - 10; y += 40 ) { const q = []; for ( let k = 0; k <= 60; k ++ ) q.push( { x: 24 + ( W - 48 ) * k / 60, y: y + 8 * Math.sin( k * 1.7 ), t: k * 8 } ); if ( g.ink.addStroke( q, 0 ) ) n ++; }
        return n;
      } );
      await h.mode( 'split' );
      a = await h.read();
      await h.on3d( 0.42, 0.42, 0.58, 0.5, 2500 );
      b = await h.read();
      t.ok( lines > 20 && ! h.pics( b ).length && J( b.strokes ) === J( a.strokes ), 'a page written full: a stroke on the 3D brings no picture and changes nothing on the page', J( { pictures: h.pics( b ).length, strokes: [ Object.keys( a.strokes ).length, Object.keys( b.strokes ).length ] } ) );
      t.ok( b.paint > a.paint, 'the stroke stays on the 3D', J( [ a.paint, b.paint ] ) );
      t.ok( b.notice === 'Trang này không còn chỗ trống cho hình. Nét vừa vẽ vẫn ở trên mô hình 3D. Trang mới', 'a message in Vietnamese says why, with a "New page" button', b.notice );
      const top = b.notice ? await L.onTop( p, '#notice' ) : null, tools = await L.onTop( p, '#np-full .np-full-head' );
      t.ok( !! top && top.top === top.points && !! tools && tools.top === tools.points, 'the message lies on top and leaves the 3D\'s buttons free', J( [ top, tools ] ) );
      await t.shot( 'picroom-full-page' );
      await h.undo(); const u = await h.read(); await h.redo(); const w = await h.read();
      t.ok( u.paint === a.paint && w.paint === b.paint && J( w.strokes ) === J( a.strokes ), 'Undo takes that stroke off the 3D, Redo puts it back', J( [ a.paint, b.paint, u.paint, w.paint ] ) );
      await h.on3d( 0.45, 0.6, 0.6, 0.55, 1200 );
      const button = await p.locator( '#notice button' ).tap( { timeout: 4000 } ).then( () => true, () => false );
      if ( button ) { await h.wait( 500 ); await h.tap( '#np-new-menu [data-bg="lined"]' ); }
      const n = await h.until( ( s ) => s.id !== a.id && h.pics( s ).length === 1 && Object.keys( s.strokes ).length === 2, 15000 ), np = n && h.pics( n )[ 0 ];
      t.ok( button && !! np && n.id !== a.id && inside( n, np.rect ).length === 2 && n.shown === 'split' && n.paint > 0, 'its button brings a new page, whose picture has both strokes on it', J( n && { newPage: n.id !== a.id, pictures: h.pics( n ).length, strokes: Object.keys( n.strokes ).length, shown: n.shown } ) );
      await t.shot( 'picroom-new-page' );

      // leave and reload: every page, stroke and picture is still there
      await h.wait( 1200 );
      const kept = await L.notesStore( p );
      await p.tap( '.np-back' ).catch( () => {} ); await p.waitForTimeout( 800 );
      await p.reload(); await L.waitReady( p );
      const after = await L.notesStore( p ), lost = [ 'pages', 'blobs' ].flatMap( ( k ) => kept[ k ].filter( ( x ) => ! x.deleted && ! after[ k ].some( ( y ) => y.id === x.id && ! y.deleted ) ) );
      t.ok( ! lost.length && kept.pages.length === 2, 'after a reload every page, stroke and picture is still there', J( lost ) );
      t.ok( ! p.problems.length, 'no errors', p.problems.slice( 0, 5 ).join( ' | ' ) );
    },
  },
  {
    id: 'fillin', title: 'Fill-in (label) page: figures made, all pages at once, Show answers',
    async run( t ) {
      const p = t.page;
      if ( ! await openNotePage( t, rx( 'Điền chú thích', 'Fill in|Label' ) ) ) return;
      const go = await L.visible( p, '.lg-go' );
      t.ok( !! go, 'the fill-in chooser has a Create button' );
      if ( ! go ) return;
      await go.tap();
      await p.waitForSelector( '.np-label-fig', { timeout: 90000 } ).catch( () => {} );
      await p.waitForTimeout( 2000 );
      const figs = await p.locator( '.np-label-fig' ).count();
      t.ok( figs >= 1, 'figures are drawn (' + figs + ' on screen)' );
      const sub = ( await p.locator( '.np-label-sub' ).first().textContent().catch( () => '' ) ) || '';
      const m = sub.match( /(\d+)\s*\/\s*(\d+)/ );
      const st = await L.notesStore( p );
      const label = st.pages.filter( ( x ) => ! x.deleted );
      if ( m ) t.ok( label.length >= + m[ 2 ], 'all ' + m[ 2 ] + ' figure pages made at once (' + label.length + ' saved)' );
      // (2026-12-23: with a second sheet the bar went on saying 1/1)
      const bar = ( await p.locator( '#np-place' ).textContent().catch( () => '' ) || '' ).trim(), own = label.filter( ( x ) => x.part === label[ 0 ].part ).length;
      t.ok( bar.replace( /\s/g, '' ) === '1/' + own, 'the page\'s bar counts them all (' + bar + ')', own + ' pages of this part' );
      // a number on a figure is a button (2026-12-23). A finger needs room: its tap up to 22 px from the middle is the
      // number's; the Pencil and a finger that draws write right beside it, a finger that scrolls may begin on it
      const page = () => p.evaluate( async () => {
        const g = ( await import( './js/note_page.js' ) ).openPage(), v = innerHeight;
        const hits = [ ...document.querySelectorAll( '.np-tag-hit' ) ].map( ( b ) => { const r = b.getBoundingClientRect(); return { n: b.dataset.n, x: r.left + r.width / 2, y: r.top + r.height / 2 }; } );
        // the place 19 px to the side of a number, where no other is as near
        const beside = hits.flatMap( ( h ) => [ -19, 19 ].map( ( d ) => ( { n: h.n, on: [ h.x, h.y ], x: h.x + d, y: h.y, d } ) ) )
          .filter( ( q ) => q.y > 150 && q.y < v - 120 && hits.every( ( o ) => o.n === q.n || Math.hypot( o.x - q.x, o.y - q.y ) > 26 ) );
        return { hits, beside, lines: g.ink.recs.filter( ( r ) => ! r.erased ).length, finger: !! g.ink.finger, oy: g.ink.getView().oy };
      } );
      const says = async () => {
        await p.waitForTimeout( 450 );
        const head = await p.locator( '#np-tag-menu .np-menu-head' ).textContent( { timeout: 1500 } ).catch( () => '' ) || '';
        if ( head ) { await p.keyboard.press( 'Escape' ); await p.waitForTimeout( 400 ); }
        return head.match( /\d+/ )?.[ 0 ] || '';
      };
      const tapBeside = async ( who ) => {
        const a = await page(), q = a.beside[ 0 ];
        await p.touchscreen.tap( q.x, q.y );
        const n = await says(), b = await page();
        t.ok( n === q.n && b.lines === a.lines, who + ': a tap 19 px beside the number ' + q.n + ' is the number\'s, no dot', JSON.stringify( { says: n, lines: [ a.lines, b.lines ] } ) );
        return q;
      };
      const a0 = await page();
      t.ok( a0.hits.length > 1 && a0.beside.length > 0 && a0.finger, 'numbers on the figures, and a finger that draws', JSON.stringify( a0 ) );
      if ( a0.beside.length ) {
        const q = await tapBeside( 'finger drawing on' ), way = Math.sign( q.d );
        const near = a0.hits.flatMap( ( a, k ) => a0.hits.slice( k + 1 ).map( ( b ) => [ Math.hypot( a.x - b.x, a.y - b.y ), a, b ] ) ).filter( ( r ) => Math.min( r[ 1 ].y, r[ 2 ].y ) > 150 && Math.max( r[ 1 ].y, r[ 2 ].y ) < p.viewportSize().height - 120 ).sort( ( a, b ) => a[ 0 ] - b[ 0 ] )[ 0 ];
        for ( const h of near ? near.slice( 1 ) : [] ) { await p.touchscreen.tap( h.x, h.y ); const n = await says(); t.ok( n === h.n, 'of the two numbers closest to each other a tap on ' + h.n + ' is its own', n || 'no menu' ); }
        await L.fingerPath( p, L.line( q.x, q.y, q.x + way * 40, q.y + 24 ) ); await p.waitForTimeout( 500 );
        const a1 = await page();
        t.ok( a1.lines === a0.lines + 1, 'a line the finger begins there is drawn', JSON.stringify( [ a0.lines, a1.lines ] ) );
        await L.penPath( p, L.line( q.x, q.y + 3, q.x + way * 40, q.y + 30 ) ); await p.waitForTimeout( 500 );
        const a2 = await page();
        t.ok( a2.lines === a1.lines + 1 && ! a2.finger, 'and one the Pencil begins there (fingers scroll from then on)', JSON.stringify( { lines: [ a1.lines, a2.lines ], finger: a2.finger } ) );
        for ( let k = 0; k < 2; k ++ ) { await p.tap( '.np-tool[data-tool="undo"]' ); await p.waitForTimeout( 300 ); }
        await tapBeside( 'finger drawing off' );
        const h = ( await page() ).beside[ 0 ].on;
        await L.slowDrag( p, h, [ h[ 0 ], h[ 1 ] - 90 ] ); await p.waitForTimeout( 700 );
        const a3 = await page(), n3 = await says();
        t.ok( a2.oy - a3.oy > 40 && ! n3 && a3.lines === a0.lines, 'a scroll may begin on a number', JSON.stringify( { moved: a2.oy - a3.oy, menu: n3, lines: a3.lines } ) );
        const h4 = a3.beside[ 0 ];
        await p.touchscreen.tap( ...h4.on );
        t.ok( await says() === h4.n, 'and a tap on it is still its own' );
        await L.slowDrag( p, [ h[ 0 ], 400 ], [ h[ 0 ], 560 ] ); await p.waitForTimeout( 700 );
      }
      t.ok( ! await L.visible( p, 'button:text-matches("Hình tiếp|Next figures", "i")' ), 'no "Next figures" button (pages scroll)' );
      await t.shot( 'label-page' );
      const ans = await L.visible( p, '#np-answers' );
      t.ok( !! ans, 'a Show answers button' );
      if ( ans ) {
        const before = await L.shot( p );
        await ans.tap(); await p.waitForTimeout( 1200 );
        t.ok( await L.diff( p, before, await L.shot( p ) ) > 0.002, 'Show answers writes the answers in' );
        // (2026-12-22: all but the first were painted white)
        const faint = await L.faintLines( p );
        t.ok( ! faint.length, 'every numbered line to write on can be seen', 'not seen: ' + faint.join( ', ' ) );
        // (2026-12-26: "Linea supracondylaris me…"; a long answer had no Latin name at all)
        const words = await p.evaluate( async () => {
          const { latinOf } = await import( './js/content.js' ), pins = ( await import( './js/note_page.js' ) ).openPage().label.pins;
          const all = ( sel ) => [ ...document.querySelectorAll( '.np-label.answers ' + sel ) ];
          return { want: pins.map( ( q ) => latinOf( q.id ) ).filter( Boolean ), latin: all( '.np-label-latin' ).map( ( e ) => e.textContent ),
            cut: [ ...all( '.np-label-answer' ), ...all( '.np-label-latin' ) ].filter( ( e ) => e.scrollWidth > e.clientWidth ).map( ( e ) => e.textContent ) };
        } );
        // (2026-12-26: the head of the femur was a blank whose answer was "hip joint")
        const ids = await p.evaluate( async () => { const { labelEntries } = await import( './js/note_page.js' ); return labelEntries( window.skullApp, 'femur_r' ).map( ( e ) => e.id ); } );
        t.ok( ids.includes( 'femur.head' ) && ! ids.some( ( id ) => /^(joint\.hip|joint\.knee|space\.popliteal_fossa)@/.test( id ) ), 'the page asks for the bone\'s own places, not for a joint painted over them', ids.join( ' ' ) );
        t.ok( words.want.length > 0 && words.want.join() === words.latin.join() && ! words.cut.length, 'every answer has its whole Latin name, none cut', JSON.stringify( words ) );
        await t.shot( 'label-answers' );
      }
    },
  },
  {
    id: 'review', title: 'Daily review: answer every question to the end, back to the dashboard',
    async run( t ) {
      const p = t.page;
      await L.dismissHints( p );
      await p.tap( '#btn-review' ); await p.waitForTimeout( 1500 );
      const start = await L.visible( p, '#review-start' );
      t.ok( !! start, 'the dashboard offers today\'s review' );
      if ( ! start ) return;
      await start.tap(); await p.waitForTimeout( 1500 );
      let steps = 0, shotTaken = false, finished = false;
      const kinds = new Set();
      for ( ; steps < 120; steps ++ ) {
        await L.dismissHints( p );
        if ( steps > 2 && await L.visible( p, '#review-start, .dash-nav-btn' ) && ! await L.visible( p, '#review-panel .rv-option, #review-panel .rv-check' ) ) { finished = true; break; }
        const did = await L.answerStep( p, await freeBox( p ) );
        if ( ! did ) break;
        kinds.add( did.split( ' ' )[ 0 ] );
        if ( ! shotTaken && steps === 2 ) { await t.shot( 'question' ); shotTaken = true; }
        if ( /Về bảng|dashboard|Back to/i.test( did ) ) { await p.waitForTimeout( 800 ); finished = true; break; }
        await p.waitForTimeout( 450 );
      }
      t.ok( finished, 'the review runs to its end and returns to the dashboard (' + steps + ' taps; ' + [ ...kinds ].join( ', ' ) + ')' );
      t.ok( ! await L.visible( p, 'button:text-matches("Remembered|Not yet|Đã nhớ|Chưa nhớ", "i")' ), 'no "Remembered / Not yet" self-rating' );
      await t.shot( 'review-done' );
    },
  },
  {
    // (joined_fn.mjs; joined_gate.mjs does the same by hand on an older build that still has both cards)
    id: 'onecard', title: 'Two cards of one place became one: what was made on the card that went stands on the card that stays', orientations: [ 'portrait' ], query: '?section=' + PAIR.sec + '&lang=vi',
    async run( t ) {
      const p = t.page, url = p.url(), ok = ( c, what, more ) => { t.ok( c, what, more ); return !! c; };
      await readyToTry( p );
      const made = await make( ok, p, PAIR.now, [ [ 21, true ], [ 12, false ], [ 3, true ] ], 'on the card that went' );
      await aged( p, url.replace( /\?.*$/, '' ) ); // now it is stored as the version with both cards left it
      await p.goto( url ); await readyToTry( p );
      made.push( ...await make( ok, p, PAIR.now, [ [ 20, true ], [ 12, true ], [ 1, false ] ], 'on the card that stays' ) );
      await look( ok, p, made, { days: 6, tests: 2 }, ( name ) => t.shot( name ) ); // (days 21, 20, 12, 3, 1 and today)
    },
  },
  {
    // (2026-12-23) A landmark can have an area on several parts: the left and the right hip bone, both bones of a suture, all
    // those round a hollow. The review looked for the right one's area alone, so a tap on the left ilium was marked wrong
    // unless it lay close to its pin. Here every area of every landmark a "tap it" question asks for gets a tap on the
    // painted triangle that lies furthest from its pins. (The crown of another tooth is not the one asked for.)
    id: 'everyside', title: 'A tap on the asked landmark is right on every bone it lies on, left and right', orientations: [ 'portrait' ],
    async run( t ) {
      for ( const section of [ 'pelvis', 'skull', 'mix-thorax--bone-muscle-ligament' ] ) {
        const { ctx, page: p } = await t.open( '?section=' + section + '&level=low' );
        await p.waitForFunction( () => window.skullApp?.review?.engine?.q?.size && window.skullApp.landmarks?.regions && window.skullApp.viewer.level, null, { timeout: 240000 } );
        const r = await p.evaluate( () => {
          const { viewer: v, review: f, landmarks: lm } = window.skullApp, off = [], Place = lm.regions.byId.values().next().value.anchor.constructor; let asked = 0, areas = 0;
          for ( const q of f.engine.q.values() ) {
            if ( q.kind !== 'point_it' || f.engine.items.get( q.item )?.type !== 'landmark' ) continue;
            asked ++;
            for ( const e of lm.byCard.get( q.item ) || [] ) {
              const rec = lm.regions.byId.get( e.id ), mesh = v.parts.get( e.part )?.mesh, home = e.card.part;
              if ( ! rec || ! mesh || home.startsWith( 'tooth' ) && home !== e.part ) continue;
              const cut = lm.regions._cut( rec, v.level, mesh.geometry ), at = mesh.geometry.getAttribute( 'position' ), pins = [ rec.anchor, ...( lm.pins.byPart.get( e.part ) || [] ).filter( ( x ) => x.record.id === e.id ).map( ( x ) => x.local ) ];
              let best = null;
              for ( let n = 0; n < ( cut?.tris?.length || 0 ); n ++ ) {
                if ( [ 0, 1, 2 ].some( ( i ) => cut.g[ n * 3 + i ] >= 0 ) || [ 0, 1, 2 ].reduce( ( sum, i ) => sum + cut.g[ n * 3 + i ] / 3 + ( cut.bow?.[ n * 3 + i ] || 0 ) * 4 / 9, 0 ) >= 0 ) continue;   // (its middle, as valueAt in js/regions.js)
                const mid = new Place(); for ( const i of [ 0, 1, 2 ] ) mid.addScaledVector( new Place().fromBufferAttribute( at, cut.corners[ n * 3 + i ] ), 1 / 3 );
                const far = Math.min( ...pins.map( ( x ) => x.distanceTo( mid ) ) ); if ( ! best || far > best.far ) best = { far, mid, face: cut.tris[ n ] };
              }
              if ( cut?.line ) {   // (a thin line or a dot: its place farthest from the pins, on the triangle of the bone under it)
                for ( const { at: mid, n } of cut.line.ways.flat() ) { const far = Math.min( ...pins.map( ( x ) => x.distanceTo( mid ) ) ); if ( ! best || far > best.far ) best = { far, mid, n }; }
                const ix = mesh.geometry.index, c = [ 0, 1, 2 ].map( () => new Place() ), mid = new Place();
                for ( let k = 0, near = Infinity; best && k < ( ix || at ).count / 3; k ++ ) {
                  c.forEach( ( q, i ) => q.fromBufferAttribute( at, ix ? ix.getX( k * 3 + i ) : k * 3 + i ) ); mid.copy( c[ 0 ] ).add( c[ 1 ] ).add( c[ 2 ] ).divideScalar( 3 );
                  const far = mid.distanceTo( best.mid ); if ( far < near && c[ 1 ].sub( c[ 0 ] ).cross( c[ 2 ].sub( c[ 0 ] ) ).normalize().dot( best.n ) > 0.3 ) { near = far; best.face = k; }
                }
              }
              if ( ! best ) continue;
              areas ++;
              const area = f.model.areaHit( q.item, e.part, mesh, best.face, best.mid );
              if ( ! f.engine.judge( q, { tap: { part: e.part.replace( /_[rl]$/, '' ), landmark: null, dist: null, anchor: null, area } } ).ok ) off.push( q.item + ' on ' + e.part );
            }
          }
          return { asked, areas, off };
        } );
        t.ok( r.areas > r.asked / 2 && ! r.off.length, section + ': a tap in the ' + r.areas + ' areas of the ' + r.asked + ' landmarks asked for is right', r.off.length + ' wrong: ' + r.off.slice( 0, 8 ).join( ', ' ) );
        await ctx.close();
      }
    },
  },
  {
    // (2026-12-22: "The acromion joins …" left unanswered was listed with the answer "acromion", a tooth's number question
    // with "tooth_11") The data of every view first (tools/right_answers/check.mjs), then on the screen: a test with one
    // question of every sort, none answered, its list of misses, and the same test opened again from the dashboard.
    id: 'answers', title: 'After a test every question is listed with its own right answer', orientations: [ 'portrait' ], query: '?section=upper_limb&lang=vi&level=low',
    async run( t ) {
      const repo = path.resolve( path.dirname( fileURLToPath( import.meta.url ) ), '..', '..' );
      const r = spawnSync( process.execPath, [ path.join( repo, 'tools', 'right_answers', 'check.mjs' ) ], { encoding: 'utf8' } );
      const lines = ( r.stdout + r.stderr ).trim().split( '\n' );
      t.ok( r.status === 0, 'data: in every view and both languages the listed answer is the question\'s own, in words (tools/right_answers/check.mjs)', lines.slice( 0, 8 ).join( ' | ' ) );
      const p = t.page;
      for ( const lang of [ 'vi', 'en' ] ) {
        await L.dismissHints( p );
        if ( lang === 'en' ) {
          await L.closeReview( p );
          await L.setLanguage( p, 'en' );
        }
        await p.waitForFunction( () => window.skullApp?.review?.engine?.q?.size && ! document.getElementById( 'btn-review' )?.hidden, null, { timeout: 60000 } ).catch( () => {} );
        await p.tap( '#btn-review' ); await p.waitForTimeout( 900 );
        const want = await p.evaluate( () => {
          const f = window.skullApp.review, e = f.engine, lang = document.documentElement.lang, sorts = new Map();
          for ( const q of e.q.values() ) { const k = q.kind + ' ' + q.template; if ( ! sorts.has( k ) || /^scapula\.acromion$/.test( q.item ) ) sorts.set( k, q ); }
          const named = ( q, keys ) => keys.map( ( k ) => e.answerName( q.id, k )?.[ lang ] || '(' + k + ' has no name)' ).join( ', ' );
          const right = ( q ) => named( q, e.view( q ).options.map( ( o ) => o.key ).filter( ( k ) => e.judge( q, { pick: k } ).ok ) );
          const out = [ ...sorts ].map( ( [ sort, q ] ) => ( { sort, id: q.id, answer: q.kind === 'mcq' || q.kind === 'name_it' ? right( q ) : q.kind === 'choose_all' ? named( q, q.right )
            : q.kind === 'point_it' ? named( q, [ q.item ] ) : q.kind === 'true_false' ? ( e.judge( q, { pick: true } ).ok ? '' : '(' + right( e.question( q.base ) ) + ')' )
            : q.template === 'number' ? String( q.answer ) : named( q, e.judge( q, { show: true } ).right ) } ) );
          f.beginExam( 1, null, { kind: 'quick', timed: false } );
          f.seq = new f.seq.constructor( f.runner, 'exam', [ ...sorts.values() ].map( ( q ) => ( { id: q.item, q } ) ), {} );
          f.showCurrent();
          return out;
        } );
        t.ok( want.length >= 8, lang + ': the test holds one question of every sort (' + want.map( ( x ) => x.sort ).join( ', ' ) + ')' );
        await p.waitForTimeout( 600 );
        await p.tap( '#exam-finish' ); await p.waitForTimeout( 300 ); await p.tap( '#exam-finish' ); await p.waitForTimeout( 900 );
        const listed = await p.evaluate( () => [ ...document.querySelectorAll( '#review-panel .rv-misses li.skipped .rv-miss-a' ) ].map( ( x ) => x.innerText.trim() ) );
        const off = want.filter( ( x, i ) => ! listed[ i ]?.endsWith( x.answer ) ).map( ( x ) => x.id + ': "' + listed[ want.indexOf( x ) ] + '", not "' + x.answer + '"' );
        t.ok( listed.length === want.length && ! off.length, lang + ': the list of questions left unanswered gives each one\'s own answer (' + listed.length + ')', off.slice( 0, 4 ).join( ' | ' ) );
        await t.shot( 'answers-list-' + lang, p );
        // the same test from the dashboard's list of tests: one question at a time
        await p.tap( '#dash-back' ); await p.waitForTimeout( 700 );
        const again = await p.evaluate( async () => {
          const wait = ( ms ) => new Promise( ( ok ) => setTimeout( ok, ms ) ), out = [];
          for ( const b of document.querySelectorAll( '#review-panel .dash-nav-btn' ) ) { if ( document.querySelector( '#dash-history .dash-item' ) ) break; b.click(); await wait( 400 ); }
          // (the model stands still meanwhile: only the words are read, and each question would turn it to its place)
          window.skullApp.viewer.suspended = true;
          document.querySelector( '#dash-history .dash-item' )?.click(); await wait( 300 );
          for ( let i = 0; i < 40; i ++ ) {
            out.push( document.querySelector( '#answer-review .rv-answer' )?.innerText.trim() || '' );
            const next = document.getElementById( 'areview-next' );
            if ( ! next || next.disabled ) break;
            next.click(); await wait( 60 );
          }
          window.skullApp.viewer.suspended = false; window.skullApp.viewer.requestRender();
          return out;
        } );
        const off2 = want.filter( ( x, i ) => ! again[ i ]?.endsWith( x.answer ) ).map( ( x ) => x.id + ': "' + again[ want.indexOf( x ) ] + '", not "' + x.answer + '"' );
        t.ok( again.length === want.length && ! off2.length, lang + ': the same test opened again from the dashboard gives the same answers (' + again.length + ')', off2.slice( 0, 4 ).join( ' | ' ) );
        await t.shot( 'answers-again-' + lang, p );
      }
    },
  },
  {
    id: 'exam', title: 'Mock exam: part cards stay blocked, hand in, result shown',
    async run( t ) {
      const p = t.page;
      await L.dismissHints( p );
      await p.tap( '#btn-review' ); await p.waitForTimeout( 1500 );
      await p.locator( '.dash-nav-btn' ).nth( 2 ).tap(); await p.waitForTimeout( 600 );
      const untimed = p.locator( '.rv-seg-btn', { hasText: rx( 'Không tính giờ', 'Untimed|No timer' ) } );
      if ( await untimed.count() ) await untimed.first().tap();
      await p.tap( '#exam-start' ); await p.waitForTimeout( 2000 );
      t.ok( !! await L.visible( p, '#exam-finish' ), 'the exam starts (Hand in button showing)' );
      t.ok( ! await cardShown( p ), 'no part card at the start of the exam' );
      // tap the model like a curious student: the card must not open (it would give answers away)
      const pt = await L.bonePoint( p, await freeBox( p ) );
      if ( pt ) { await p.touchscreen.tap( pt.x, pt.y ); await p.waitForTimeout( 1500 ); }
      await L.dismissHints( p );
      const leaked = await cardShown( p );
      t.ok( ! leaked, 'tapping the model during the exam does not open a part card' );
      if ( leaked ) await t.shot( 'card-over-exam' );
      const covered = await p.evaluate( () => [ ...document.querySelectorAll( '#review-panel .rv-option, #review-panel .rv-btn' ) ].filter( ( b ) => b.offsetParent ).map( ( b ) => { const r = b.getBoundingClientRect(); const pr = b.closest( '#review-panel' ).getBoundingClientRect(); let clip = pr; for ( let x = b.parentElement; x && x.id !== 'review-panel'; x = x.parentElement ) if ( /auto|scroll|hidden/.test( getComputedStyle( x ).overflowY ) ) { clip = x.getBoundingClientRect(); break; } const cy = r.y + r.height / 2; if ( cy < clip.top || cy > clip.bottom ) return null; /* scrolled out of its panel, not covered */ const e = document.elementFromPoint( r.x + r.width / 2, r.y + r.height / 2 ); return e && ! b.contains( e ) && ! e.contains( b ) ? b.textContent.trim().slice( 0, 20 ) + ' under ' + e.tagName.toLowerCase() + ( e.id ? '#' + e.id : '' ) + ( e.className ? '.' + String( e.className ).split( ' ' )[ 0 ] : '' ) + ' "' + ( e.textContent || '' ).trim().slice( 0, 40 ) + '"' : null; } ).filter( Boolean ) );
      t.ok( ! covered.length, 'the exam\'s answer buttons are not covered by anything', covered.slice( 0, 3 ).join( ' | ' ) );
      if ( covered.length ) await t.shot( 'answers-covered' );
      for ( let i = 0; i < 12; i ++ ) { if ( ! await L.answerStep( p, await freeBox( p ) ) ) break; await p.waitForTimeout( 400 ); }
      await t.shot( 'exam-question' );
      const fin = await L.visible( p, '#exam-finish' );
      if ( fin ) { await fin.tap(); await p.waitForTimeout( 500 ); const again = await L.visible( p, '#exam-finish' ); if ( again ) await again.tap(); }
      await p.waitForTimeout( 2000 );
      const txt = await p.innerText( '#review-panel' ).catch( () => '' );
      t.ok( /\d+\s*\/\s*\d+|%/.test( txt ) && ! await L.visible( p, '#exam-finish' ), 'handing in shows the result' );
      await t.shot( 'exam-result' );
    },
  },
  {
    id: 'language', title: 'VI/EN switch: English view has no Vietnamese text, and back',
    async run( t ) {
      const p = t.page;
      await L.dismissHints( p );
      await L.setLanguage( p, 'en' ); await p.waitForTimeout( 500 );
      await L.dismissHints( p );
      t.ok( ( await p.getAttribute( 'html', 'lang' ) ) === 'en', 'page language becomes English' );
      const found = [];
      const scan = async ( where ) => { for ( const s of await L.vietnameseOnScreen( p ) ) found.push( where + ': ' + s ); };
      await scan( 'main view' );
      if ( await tapBone( t ) ) {
        for ( const { id, name } of await L.cardTabs( p ) ) { await L.openCardTab( p, id, 600 ); await scan( 'card ' + name ); }
        await t.shot( 'english-card' );
        await p.tap( '#card-close' ).catch( () => {} ); await p.waitForTimeout( 500 );
      }
      await p.tap( '#btn-review' ); await p.waitForTimeout( 1500 ); await scan( 'review dashboard' );
      await t.shot( 'english-review' );
      t.ok( ! found.length, 'no Vietnamese words in the English view', found.slice( 0, 15 ).join( ' | ' ) );
      await p.tap( '#review-panel .rv-x' ).catch( () => {} ); await p.waitForTimeout( 500 );
      await L.setLanguage( p, 'vi' );
      t.ok( ( await p.getAttribute( 'html', 'lang' ) ) === 'vi', 'switching back gives the Vietnamese view' );
      t.ok( /Ôn tập/.test( await p.textContent( '#btn-review' ).catch( () => '' ) || '' ), 'the Review button reads "Ôn tập" again' );
    },
  },
  {
    // the person: Vietnamese cards carry the official Latin name as its own labelled line (2026-12-17),
    // and English cards too (2026-12-18): "Tên Latin: …" / "Latin: …", Latin only on that line
    id: 'latin', title: 'Latin name: a labelled line on the Vietnamese and English cards',
    async run( t ) {
      const p = t.page;
      const line = () => p.evaluate( () => { const e = document.getElementById( 'card-latin' ); return e ? { shown: ! e.hidden && e.offsetParent !== null, text: e.textContent } : null; } );
      await L.dismissHints( p );
      if ( ! await tapBone( t ) ) return;
      await L.dismissHints( p );
      await p.waitForTimeout( 800 );
      const vi = await line();
      t.ok( !! vi && vi.shown && /^Tên Latin: \S/.test( vi.text ), 'the Vietnamese card shows "Tên Latin: …"', JSON.stringify( vi ) );
      await t.shot( 'vietnamese-card-latin' );
      await p.tap( '#card-close' ).catch( () => {} ); await p.waitForTimeout( 500 );
      await L.setLanguage( p, 'en' );
      await L.dismissHints( p );
      if ( await tapBone( t ) ) {
        await p.waitForTimeout( 800 );
        const en = await line();
        t.ok( !! en && en.shown && /^Latin: \S/.test( en.text ) && ! /Tên/.test( en.text ), 'the English card shows "Latin: …"', JSON.stringify( en ) );
        await t.shot( 'english-card-latin' );
        await p.tap( '#card-close' ).catch( () => {} ); await p.waitForTimeout( 500 );
      }
      await L.setLanguage( p, 'vi' );
    },
  },
  {
    // (2026-12-22) In the Light setting the "add to Home Screen" card could not be read: its fill is always dark
    // and its text took the Light setting's dark colour (1.03:1). No check opened the app in the Light setting.
    // Here every text of that card (each of its forms), of the messages and of the main screens is measured
    // against what is painted behind it (lib.mjs textContrast), in the Light and in the Dark setting.
    id: 'readable', title: 'Every text can be read in the Light and the Dark setting: hint card, messages, main screens', orientations: [ 'portrait' ],
    async run( t ) {
      // One page at a time: two open pages share the renderer, and every reading then takes five times as long.
      // The Dark setting is read on the page the run opened; that page is closed before the Light setting's opens.
      const dark = t.page;
      await dark.emulateMedia( { colorScheme: 'dark' } ); // (the look follows the device until one is chosen)
      await dark.waitForTimeout( 600 );
      for ( const look of [ 'dark', 'light' ] ) {
        const name = look === 'light' ? 'Light' : 'Dark';
        if ( look === 'light' ) {
          const sofar = dark.problems.length;
          await dark.context().close();
          dark.problems.length = sofar; // requests cut off by the closing are not errors of the page
          t.page = ( await t.open( SECTION + '&bg=light' ) ).page;
        }
        const p = t.page;
        t.ok( ( await p.getAttribute( 'html', 'data-theme' ) ) === look, name + ' setting: the page opens in it' );
        const bad = [];
        let texts = 0, screens = 0;
        // one screen: every text on it (inside: only the texts of that box, which must be there)
        const read = async ( screen, inside, least = 1 ) => {
          await L.atRest( p ); // a screen is read once nothing on it moves or changes colour any more
          let rows = await L.textContrast( p );
          if ( inside ) { rows = rows.filter( ( r ) => r.where.startsWith( inside ) ); if ( rows.length < least ) bad.push( screen + ': not on screen (' + rows.length + ' texts in ' + inside + ')' ); }
          texts += rows.length; screens ++;
          const weak = L.hardToRead( rows );
          if ( weak.length ) bad.push( screen + ': ' + L.readingList( weak ) );
        };
        const told = ( what ) => { t.ok( ! bad.length, name + ' setting: ' + what + ' (' + screens + ' screens, ' + texts + ' texts)', bad.join( ' || ' ) ); bad.length = 0; texts = 0; screens = 0; };
        const tap = async ( sel ) => { const e = await L.visible( p, sel ); if ( ! e ) throw new Error( 'not on screen: ' + sel ); await e.tap(); await p.waitForTimeout( 700 ); };
        const step = async ( screen, go ) => { try { await go(); await read( screen ); } catch ( e ) { bad.push( screen + ': could not be opened (' + String( e.message || e ).split( '\n' )[ 0 ].slice( 0, 120 ) + ')' ); } };

        // the Home Screen hint card: as it comes up on a first visit, then each form it has for a device
        await p.waitForSelector( '#install-hint', { timeout: 15000 } ).catch( () => {} );
        await read( 'the hint card as it comes up', '#install-hint', 4 );
        await t.shot( look + '-hint-card', p );
        for ( const form of [ 'ios-safari', 'ios-chrome', 'ios-other', 'android', 'chrome', 'chrome+install', 'edge', 'mac-safari', 'other' ] ) {
          await p.evaluate( async ( form ) => { const m = await import( './js/install_hint.js' ); m.showHint( { found: { kind: form.split( '+' )[ 0 ], ver: 0 }, prompt: form.includes( '+' ) ? { prompt() {} } : null } ); }, form );
          await read( 'the hint card (' + form + ')', '#install-hint', 2 );
        }
        told( 'the Home Screen hint card in each of its forms' );
        await L.dismissHints( p );

        // messages: the first hint, a message, one with a button, one with a close button, the new version message
        await p.evaluate( () => { const h = document.getElementById( 'hint' ); h.hidden = false; h.classList.remove( 'fade' ); } );
        await read( 'the first hint', '#hint' );
        await p.evaluate( () => { document.getElementById( 'hint' ).hidden = true; } );
        const say = ( text, label, cls ) => p.evaluate( async ( [ text, label, cls ] ) => { const u = await import( './js/ui.js' ); u.notice( text, 0, label ? { label, cls: cls || undefined, fn: () => {} } : null ); }, [ text, label || '', cls || '' ] );
        await say( 'Đã lưu tiến độ và ghi chú ra tệp.' ); await read( 'a message', '#notice' );
        await say( 'Không tải được dữ liệu của vùng này.', 'Thử lại' ); await read( 'a message with a button', '#notice', 2 );
        await say( 'Ghi chú này chưa lưu được.', '✕', 'notice-x' ); await read( 'a message with a close button', '#notice' );
        await p.evaluate( async () => { const u = await import( './js/ui.js' ); u.notice( '', 1 ); } );
        await L.newVersion( p );
        await read( 'the new version message', '#update-banner', 2 );
        await t.shot( look + '-new-version', p );
        await p.locator( '#update-banner .ub-x' ).tap().catch( () => {} );
        told( 'the first hint, messages and the new version message' );

        // the main screens
        await step( 'main view', async () => {} );
        await step( 'region picker', () => L.openRegions( p ) );
        await p.keyboard.press( 'Escape' ); await p.waitForTimeout( 300 );
        if ( ( await p.getAttribute( '#section-btn', 'aria-expanded' ) ) === 'true' ) await tap( '#section-btn' ).catch( () => {} );
        await step( 'Display menu', () => tap( '#btn-display' ) );
        await tap( '#btn-display' ).catch( () => {} );
        await step( 'language menu', () => tap( '#btn-lang' ) );
        await tap( '#btn-lang' ).catch( () => {} );
        await step( 'parts list', () => L.setList( p, true ) );
        await L.setList( p, false ).catch( () => p.keyboard.press( 'Escape' ) );
        await step( 'Study page', () => tap( '#rail-home' ) );
        await tap( '#rail-model' ).catch( () => {} );
        await step( 'part card', async () => { const pt = await L.bonePoint( p, await freeBox( p ) ); if ( ! pt ) throw new Error( 'no bone on screen' ); await p.touchscreen.tap( pt.x, pt.y ); await p.waitForTimeout( 1500 ); await L.dismissHints( p ); } );
        await t.shot( look + '-card', p );
        for ( const tab of [ 'landmarks', 'relations', 'notes' ] ) await step( 'part card: ' + tab, () => L.openCardTab( p, tab ) );
        await step( 'new page: kinds', () => tap( '#note-page-add' ) );
        await step( 'note page', async () => { await p.locator( '.note-bg-row', { hasText: rx( 'kẻ dòng', 'lined' ) } ).first().tap(); await p.waitForTimeout( 1500 ); } );
        await step( 'note page: add menu', async () => { await p.locator( '.np-tool[aria-label="Thêm"], .np-tool[aria-label="Add"]' ).first().tap(); await p.waitForTimeout( 600 ); } );
        await p.keyboard.press( 'Escape' ); await p.waitForTimeout( 300 );
        await step( 'note page: more menu', () => tap( '#np-more' ) );
        await p.keyboard.press( 'Escape' ); await p.waitForTimeout( 300 );
        if ( await L.visible( p, '.np-menu' ) ) await tap( '#np-more' ).catch( () => {} );
        await tap( '.np-back' ).catch( () => {} );
        await tap( '#card-close' ).catch( () => {} );
        await step( 'My notes', () => tap( '#my-notes-quick' ) );
        for ( const x of [ '.my-notes-close', '[aria-label="Đóng"]', '[aria-label="Close"]' ] ) { const e = await L.visible( p, x ); if ( e ) { await e.tap(); break; } }
        await p.waitForTimeout( 500 ); await L.dismissHints( p );
        await step( 'review: today', async () => { await tap( '#btn-review' ); await p.waitForTimeout( 800 ); } );
        for ( const [ i, tab ] of [ [ 1, 'practice' ], [ 2, 'mock exam' ], [ 3, 'progress' ] ] ) await step( 'review: ' + tab, async () => { await p.locator( '.dash-nav-btn' ).nth( i ).tap(); await p.waitForTimeout( 600 ); } );
        await step( 'review question', async () => { await p.locator( '.dash-nav-btn' ).nth( 0 ).tap(); await p.waitForTimeout( 500 ); await tap( '#review-start' ); await p.waitForTimeout( 1000 ); } );
        await step( 'review question answered', async () => { if ( ! await L.answerStep( p, await freeBox( p ) ) ) throw new Error( 'no answer to give' ); await p.waitForTimeout( 600 ); } );
        await t.shot( look + '-review', p );
        told( 'the main screens' );
        if ( p !== dark ) t.ok( ! p.problems.length, name + ' setting: no errors on the page', p.problems.slice( 0, 8 ).join( ' | ' ) );
      }
    },
  },
  {
    // (2026-12-18) The live app once stopped at "The 3D model did not load this time" over one HTTP 503 from
    // GitHub Pages on models/larynx_cartilages/manifest.json. A file the server cannot give for a moment is asked
    // for again (js/net.js); a layer of a view (a member region: cartilage, muscles...) that still cannot be had is
    // left out with a small note and a "Try again", and the rest of the app works. Simulated here with 503s.
    id: 'flaky', title: 'A server error on one file: asked again; a layer that stays missing is left out with a note', orientations: [ 'portrait' ],
    async run( t ) {
      // (2026-12-19: the larynx is taught with the head and neck, so its cartilages load with the skull's bones)
      const SPINE = '?section=mix-skull--bone';
      // fail: the address part to answer 503 for; times: how many times (Infinity = always)
      const fail503 = ( list ) => async ( page ) => {
        page.simulated = [];
        for ( const [ part, times ] of list ) {
          let n = 0;
          await page.route( ( u ) => u.pathname.includes( part ), ( route ) => {
            if ( n ++ < times ) { page.simulated.push( part ); return route.fulfill( { status: 503, body: 'Service Unavailable' } ); }
            return route.continue();
          } );
        }
      };
      const state = ( page ) => page.evaluate( () => {
        const app = window.skullApp, n = document.getElementById( 'notice' );
        // (only the larynx's own parts: the nose and the ears have cartilages too, and those files are not held back here)
        const larynx = [ ...( app?.viewer?.parts?.values() || [] ) ].filter( ( p ) => /^larynx\./.test( p.def?.id || '' ) );
        return { failed: !! window.__skull?.failed, failText: document.getElementById( 'fail' )?.innerText || '',
          members: ( app?.section?.members || [] ).map( ( m ) => m.id ), notice: n && ! n.hidden ? n.innerText : '',
          noticeButton: !! n?.querySelector( 'button' ), drawnLarynx: larynx.filter( ( p ) => p.mesh && ! p.missing ).length };
      } );
      // the page's own errors, without the 503s this check made itself (they are logged as warnings by the app)
      const realProblems = ( page ) => page.problems.filter( ( x ) => ! / 503 /.test( x ) && ! /status of 503/.test( x ) );

      // 1. a passing 503 (twice) on the cartilage list and once on a bone file of the spine: everything arrives
      {
        const { ctx, page } = await t.open( SPINE, fail503( [ [ 'larynx_cartilages/manifest.json', 2 ], [ 'models/manifest.json', 1 ] ] ) );
        const s = await state( page );
        t.ok( page.simulated.length === 3, 'passing 503s were sent (' + page.simulated.length + ' of 3)' );
        t.ok( ! s.failed, 'passing 503: the app starts (no "did not load" card)', s.failText.slice( 0, 160 ) );
        t.ok( !! await L.bonePoint( page ), 'passing 503: the model is drawn' );
        t.ok( s.members.includes( 'larynx_cartilages' ) && s.drawnLarynx > 0, 'passing 503: the larynx cartilages are there after the retry', JSON.stringify( s ) );
        t.ok( ! /did not load|chưa tải được/i.test( s.notice ), 'passing 503: no "left out" note', s.notice );
        t.ok( ! realProblems( page ).length, 'passing 503: no other errors', realProblems( page ).slice( 0, 4 ).join( ' | ' ) );
        await t.shot( 'passing-503', page );
        await ctx.close();
      }
      // 2. the cartilage list always 503: the spine opens without them, with the note and its button
      {
        const { ctx, page } = await t.open( SPINE, fail503( [ [ 'larynx_cartilages/manifest.json', Infinity ] ] ) );
        const s = await state( page );
        t.ok( ! s.failed, 'layer list always 503: the app still starts', s.failText.slice( 0, 160 ) );
        t.ok( !! await L.bonePoint( page ), 'layer list always 503: the spine is drawn' );
        t.ok( ! s.members.includes( 'larynx_cartilages' ) && s.members.includes( 'skull' ), 'layer list always 503: only the cartilage layer is left out', s.members.join( ', ' ) );
        t.ok( /Lớp sụn chưa tải được/.test( s.notice ) && s.noticeButton, 'layer list always 503: a Vietnamese note names the layer, with "Thử lại"', s.notice );
        await t.shot( 'layer-list-503-note', page );
        // the parts panel and a card still work
        const pt = await L.bonePoint( page );
        if ( pt ) { await page.touchscreen.tap( pt.x, pt.y ); await page.waitForTimeout( 1500 ); }
        t.ok( await page.evaluate( () => !! window.skullApp?.viewer?.selected ), 'layer list always 503: a tap still picks a bone' );
        t.ok( ! realProblems( page ).length, 'layer list always 503: no other errors', realProblems( page ).slice( 0, 4 ).join( ' | ' ) );
        await ctx.close();
      }
      // 3. the cartilage model file always 503 (its list came): the rest is drawn, the same note
      {
        const { ctx, page } = await t.open( SPINE, fail503( [ [ 'larynx_cartilages/cartilages_', Infinity ] ] ) );
        const s = await state( page );
        t.ok( ! s.failed && !! await L.bonePoint( page ), 'layer model always 503: the spine is drawn', s.failText.slice( 0, 160 ) );
        t.ok( s.drawnLarynx === 0 && /Lớp sụn chưa tải được/.test( s.notice ) && s.noticeButton, 'layer model always 503: the note names the layer, with "Thử lại"', JSON.stringify( s ) );
        t.ok( ! realProblems( page ).length, 'layer model always 503: no other errors', realProblems( page ).slice( 0, 4 ).join( ' | ' ) );
        await t.shot( 'layer-model-503-note', page );
        await ctx.close();
      }
      // 4. the leg's muscles always 503, in English: the bones, an English note
      {
        const { ctx, page } = await t.open( '?section=leg_muscles_view&lang=en', fail503( [ [ 'lower_limb_muscles/manifest.json', Infinity ] ] ) );
        const s = await state( page );
        t.ok( ! s.failed && !! await L.bonePoint( page ), 'muscle layer always 503: the leg bones are drawn', s.failText.slice( 0, 160 ) );
        t.ok( /The muscle layer did not load this time/.test( s.notice ) && s.noticeButton, 'muscle layer always 503: an English note names the layer, with "Try again"', s.notice );
        t.ok( ! realProblems( page ).length, 'muscle layer always 503: no other errors', realProblems( page ).slice( 0, 4 ).join( ' | ' ) );
        await t.shot( 'muscle-layer-503-note-en', page );
        await ctx.close();
      }
    },
  },
  {
    // 2026-12-22 (found by the notes' own tests on the skull): a page on a nerve did not open from My notes while the
    // nerves were off: the address named the nerves' own region, which the app does not open by itself
    id: 'layernotes', title: 'A note on a part of a layer that is off opens from My notes, with that layer switched on', orientations: [ 'portrait' ],
    query: '?section=skull',
    async run( t ) {
      const p = t.page, A = 'nerve.olfactory_r', B = 'nerve.optic_r', TEXT = 'thử ghi chú';
      await L.dismissHints( p );
      await p.waitForFunction( () => window.skullApp?.notes?.notes, null, { timeout: 120000 } );
      // a page on one nerve, a typed note on another, written as the app writes them
      const page = await p.evaluate( async ( { A, B, TEXT } ) => {
        const { packPoints } = await import( './js/notes_pack.js' ), notes = window.skullApp.notes.notes, id = 'page:' + notes.dev + '-' + Date.now() + '-ln1', name = { vi: 'x', en: 'x' };
        await notes.writeStroke( { id, part: A, sec: 'head_nerves', name, tags: [], bg: { kind: 'lined' }, sheet: { w: 810, h: 1146 } },
          { hlc: notes.stamp(), tool: 0, colour: 0, width: 1, smooth: 1, press: false, n: 2, pts: packPoints( [ { x: 120, y: 140, p: 0.5, t: 0 }, { x: 300, y: 180, p: 0.5, t: 16 } ] ) } );
        await notes.writeText( B, TEXT, null, [], { name, sec: 'head_nerves' } );
        return id;
      }, { A, B, TEXT } );
      const tapRow = async ( part ) => {
        await L.waitReady( p ); await L.dismissHints( p );
        await p.waitForFunction( () => window.skullApp?.notes?.notes, null, { timeout: 120000 } );
        await p.evaluate( () => document.getElementById( 'my-notes-quick' ).click() );
        await p.waitForFunction( ( part ) => document.querySelector( '#my-notes .my-notes-row[data-part="' + part + '"]' ), part, { timeout: 20000 } );
        await p.evaluate( ( part ) => document.querySelector( '#my-notes .my-notes-row[data-part="' + part + '"]' ).click(), part ).catch( () => {} ); // (the tap may load another view)
      };
      // (asked again and again from here: the page may be loading another view meanwhile)
      const until = async ( fn, arg ) => { for ( const end = Date.now() + 45000; Date.now() < end; await p.waitForTimeout( 300 ) ) if ( await p.evaluate( fn, arg ).catch( () => false ) ) return true; return false; };
      const now = () => p.evaluate( async () => { const a = window.skullApp, o = ( await import( './js/note_page.js' ) ).openPage(); return JSON.stringify( { section: a?.section?.id, page: o && o.page.id, selected: a?.viewer?.selected } ); } );
      await tapRow( A );
      let ok = await until( async ( [ id, A ] ) => !! window.skullApp?.viewer?.parts.has( A ) && ( await import( './js/note_page.js' ) ).openPage()?.page.id === id && !! document.getElementById( 'np-more' )?.getClientRects().length, [ page, A ] );
      t.ok( ok, 'with only the bones on, the page on a nerve opens from My notes', await now() );
      const parts = () => p.evaluate( ( A ) => { const v = window.skullApp.viewer; return { nerve: v.parts.has( A ), bone: v.parts.has( 'mandible' ), muscle: [ ...v.parts.keys() ].some( ( id ) => id.startsWith( 'muscle.' ) ) }; }, A );
      const a = await parts();
      t.ok( a.nerve && a.bone, 'the nerves are on, the bones too', JSON.stringify( a ) );
      await t.shot( 'layernotes-page' );
      await p.evaluate( async () => { await ( await import( './js/note_page.js' ) ).openPage()?.close(); } );
      ok = await until( ( A ) => window.skullApp.viewer.selected === A, A );
      t.ok( ok, 'the page closed, its nerve is the part chosen', await now() );
      // a typed note, from the skull with its muscles: the muscles stay
      await p.goto( new URL( '?section=mix-skull--bone-muscle&lang=vi', p.url() ).href );
      await tapRow( B );
      ok = await until( ( [ B, TEXT ] ) => window.skullApp?.viewer?.selected === B && [ ...document.querySelectorAll( '#card textarea' ) ].some( ( e ) => e.value === TEXT ), [ B, TEXT ] );
      t.ok( ok, 'a typed note on a nerve opens on its card', await now() );
      const b = await parts();
      t.ok( b.nerve && b.bone && b.muscle, 'the layers that were on stay on', JSON.stringify( b ) );
    },
  },
  {
    // 2026-12-18 (his report: "the 3D view does not switch models and layers for you when scrolling to new
    // regions or parts, it just completely disappears"; "a lot of bugs with 3D view in notes"): the notes' 3D
    // window follows the page: a page of a part whose layer is off turns that layer on, a page of another
    // region (the book turned into it) brings that region in at the page, with the 3D window still there;
    // a snapshot does not leave the pen switched to the text tool
    id: 'notes3d', title: 'Notes 3D window follows the page: layers, other regions, snapshot keeps the tool', orientations: [ 'portrait' ],
    query: '?section=leg_muscles_view',
    async run( t ) {
      const p = t.page;
      await L.dismissHints( p );
      await p.waitForFunction( () => window.skullApp?.notes, null, { timeout: 120000 } );
      const mini = () => p.evaluate( () => { const m = document.getElementById( 'np-mini' ); if ( ! m ) return false; const r = m.getBoundingClientRect(); return r.width > 60 && r.height > 60; } );
      const make = ( id ) => p.evaluate( async ( id ) => {
        const n = window.skullApp.notes, mp = window.skullApp.manifest.parts.find( ( x ) => x.id === id );
        if ( ! mp ) return null;
        const pg = await n.openPageOf( n.partInfo( mp ), { bg: 'lined' } );
        await new Promise( ( r ) => setTimeout( r, 1200 ) );
        const pid = pg && pg.page.id;
        await pg?.close(); await new Promise( ( r ) => setTimeout( r, 800 ) );
        return pid;
      }, id );
      const femur = await make( 'femur_r' ), muscle = await make( 'muscle.sartorius_r' );
      t.ok( !! femur && !! muscle, 'a bone page and a muscle page are made' );
      if ( ! femur || ! muscle ) return;
      // Bones off, then the femur's page with the 3D window on: Bones comes back on, the window shows the femur
      await p.evaluate( () => { localStorage.setItem( 'skull.notes.view3d', 'mini' ); window.skullApp.viewer.setLayerOff( 'bone', true ); } );
      await p.evaluate( async ( id ) => { const n = window.skullApp.notes, mp = window.skullApp.manifest.parts.find( ( x ) => x.id === 'femur_r' ); await n.openPageOf( n.partInfo( mp ), { pageId: id } ); }, femur );
      await p.waitForTimeout( 3000 );
      const st = await p.evaluate( () => ( { off: [ ...window.skullApp.viewer.layerOff ], chip: [ ...document.querySelectorAll( '#layer-bar button' ) ].map( ( b ) => b.getAttribute( 'aria-pressed' ) ) } ) );
      t.ok( ! st.off.includes( 'bone' ) && await mini(), 'a bone\'s page with Bones off turns Bones on and shows the bone in the 3D window', JSON.stringify( st ) );
      await t.shot( 'notes3d-bones-off-page' );
      // a snapshot from the 3D window: the picture lands chosen; once let go the pen is back
      await p.evaluate( () => document.getElementById( 'np-mini-snap' )?.click() );
      await p.waitForTimeout( 2500 );
      await p.evaluate( async () => { const np = ( await import( './js/note_page.js' ) ).openPage(); np.unchoosePic(); } );
      const tool = await p.evaluate( async () => ( await import( './js/note_page.js' ) ).openPage()?.ink.tool );
      t.ok( tool === 'pen', 'after a snapshot the pen is the tool again (not text)', tool );
      await p.evaluate( async () => { const np = ( await import( './js/note_page.js' ) ).openPage(); await np.close(); } );
      await p.waitForTimeout( 1500 );
      // from a bones-only region the book turns into the muscle's page: the 3D window comes back with that region
      await p.goto( p.url().replace( /\?.*$/, '' ) + '?section=lower_limb' );
      await p.waitForFunction( () => window.skullApp?.notes, null, { timeout: 120000 } );
      await L.dismissHints( p );
      await p.evaluate( async ( id ) => { const n = window.skullApp.notes, mp = window.skullApp.manifest.parts.find( ( x ) => x.id === 'femur_r' ); await n.openPageOf( n.partInfo( mp ), { pageId: id } ); }, femur );
      await p.waitForTimeout( 3000 );
      t.ok( await mini(), 'the 3D window shows on the bone page in the bones-only region' );
      await p.evaluate( async () => { const pg = ( await import( './js/note_page.js' ) ).openPage(); for ( let i = 0; i < 80 && ! pg.book?.leaf?.next?.ready; i ++ ) await new Promise( ( r ) => setTimeout( r, 100 ) ); await pg.book.turn( 'next' ); } ).catch( () => {} );
      let ok = false, last = null;
      for ( let i = 0; i < 40 && ! ok; i ++ ) {
        await p.waitForTimeout( 1000 );
        last = await p.evaluate( async () => { const np = ( await import( './js/note_page.js' ) ).openPage(); const m = document.getElementById( 'np-mini' ); return { sec: window.skullApp?.section?.id, part: np?.part?.id, mini: !! m && m.getBoundingClientRect().width > 60 }; } ).catch( () => null );
        ok = !! last && last.part === 'muscle.sartorius_r' && last.mini && last.sec !== 'lower_limb';
      }
      t.ok( ok, 'turning into a page of another region brings that region in at the page, with the 3D window showing the new part', JSON.stringify( last ) );
      await t.shot( 'notes3d-other-region' );
      t.ok( ! p.problems.length, 'no errors', p.problems.slice( 0, 5 ).join( ' | ' ) );
    },
  },
  {
    // (2026-12-22, live 9.26.2, tried by real taps) On a note page a menu, strip or panel lay under whatever stood
    // at its place: under the text row (its first line could not be read), under the small 3D window once the window
    // had been dragged there, with the scroll handle's line across it, and under the full screen 3D. With the 3D in
    // full screen the bar did not answer a tap at all (switched off since the first full 3D, before its tools drew
    // there): no tool could be changed, no menu opened, finger drawing could not be turned off, and Escape closed
    // the whole page. Undo left its stroke on the split 3D until the model was turned.
    // Here every menu is opened as a person opens it (a tap; the 3D menu by a hold) in each 3D mode: 3D off, the
    // small window (dragged under the menus), split, full screen. It must lie on top at every point. In full screen
    // the tools answer, what would add to the page that cannot be seen is dimmed, Undo and Redo show on the 3D at
    // once, Escape closes a menu, then the full screen, never the page. At the end every page and stroke is kept.
    id: 'notesbar', title: 'Note page bar in every 3D mode: menus open on top by a tap, the bar answers in full screen, nothing is lost',
    async run( t ) {
      const p = t.page;
      if ( ! await openNotePage( t, rx( 'kẻ dòng', 'lined' ) ) ) return;
      const vp = p.viewportSize();
      const state = () => p.evaluate( async () => {
        const np = ( await import( './js/note_page.js' ) ).openPage();
        if ( ! np ) return null;
        const c = document.querySelector( '#np-full .np-full-ink' ), s = np.full ? np.full.session : np.mini ? np.mini.session : null;
        let paint = 0;
        if ( c && c.width ) { const d = c.getContext( '2d' ).getImageData( 0, 0, c.width, c.height ).data; for ( let i = 3; i < d.length; i += 4 ) if ( d[ i ] > 40 ) paint ++; }
        return { shown: np.full ? np.full.kind : np.mini ? 'mini' : 'off', drawn: np.full || np.mini ? !! s && s.frames > 0 : true, tool: np.ink.tool, finger: !! np.ink.finger, popup: np.popup ? np.popup.el.id || 'open' : null,
          strokes: np.ink.recs.filter( ( r ) => ! r.erased ).length, paint, cam: s && s.cam && s.cam.p ? s.cam.p.map( ( x ) => x.toFixed( 3 ) ).join() : '' };
      } );
      const until = async ( fn, ms = 20000 ) => { const end = Date.now() + ms; let s = await state(); while ( ! ( s && fn( s ) ) && Date.now() < end ) { await p.waitForTimeout( 400 ); s = await state(); } return s; };
      // a tap as a finger gives it (it fails, after 4 s, on a button that takes no touch), and a hold
      const tap = async ( sel, wait = 500 ) => { try { await p.locator( sel ).first().tap( { timeout: 4000 } ); } catch ( e ) { return false; } await p.waitForTimeout( wait ); return true; };
      const hold = async ( sel ) => { const b = await p.locator( sel ).first().boundingBox().catch( () => null ); if ( ! b ) return false; await L.fingerPath( p, [ [ b.x + b.width / 2, b.y + b.height / 2 ] ], 16, 750 ); await p.waitForTimeout( 500 ); return true; };
      // an open menu goes with a touch beside it: on the part's name in the bar, which does nothing itself
      const shut = async () => {
        const b = await p.locator( '#np-pagehead .np-name' ).first().boundingBox().catch( () => null );
        if ( b ) await p.touchscreen.tap( b.x + 3, b.y + b.height / 2 );
        await p.waitForTimeout( 350 );
        if ( ( await state() )?.popup ) await p.evaluate( async () => ( await import( './js/note_page.js' ) ).openPage()?.closePopup() );
      };
      // [ what, how it is opened, its button, the menu ]
      const MENUS = [
        [ 'the pen\'s strip', 'tap', '.np-tool[data-tool="pen"]', '#np-strip' ],
        [ 'the Add menu', 'tap', '.np-tool[data-tool="add"]', '#np-add-menu' ],
        [ 'the 3D menu', 'hold', '#np-3d', '#np-view-menu' ],
        [ 'the page list', 'tap', '#np-place', '#np-pages' ],
        [ 'the contents', 'tap', '#np-toc', '#np-toc-panel' ],
        [ 'the new page menu', 'tap', '#np-new', '#np-new-menu' ],
        [ 'the Share panel', 'tap', '#np-share', '#np-share-panel' ],
        [ 'the "more" menu', 'tap', '#np-more', '#np-menu' ],
      ];
      const MORE = MENUS[ 7 ];
      // opens one as a person does; it must lie on top at every point
      const menu = async ( [ what, how, btn, sel ], where ) => {
        const did = how === 'hold' ? await hold( btn ) : await tap( btn );
        const el = did ? await p.waitForSelector( sel, { state: 'attached', timeout: 5000 } ).catch( () => null ) : null;
        t.ok( !! el, where + ': a ' + how + ' on its button opens ' + what );
        if ( ! el ) return false;
        await p.waitForTimeout( 450 ); // (it comes in with a short move: measured at rest)
        const m = await L.onTop( p, sel );
        t.ok( !! m && m.points > 0 && m.top === m.points, where + ': ' + what + ' lies on top at every point', m ? m.top + ' of ' + m.points + ' points on top; over it: ' + JSON.stringify( m.cover ) : 'it is gone' );
        return true;
      };
      const stored = async () => { const st = await L.notesStore( p ); return { strokes: st.blobs.filter( ( b ) => b.type === 'stroke' && ! b.deleted ).length, pages: st.pages.filter( ( x ) => ! x.deleted ).length }; };
      let drawn = 0;
      // a finger stroke on the split or full 3D: saved, and shown on the model. Undo takes it off the 3D at once
      // (the model is not touched in between), Redo puts it back
      const inkOn3d = async ( where, n ) => {
        const b = await p.locator( '#np-full .np-full-canvas' ).boundingBox().catch( () => null );
        if ( ! b ) { t.ok( false, where + ': the 3D picture is there to draw on' ); return; }
        const s0 = await state(), cx = b.x + b.width / 2, cy = b.y + b.height * 0.62;
        for ( let i = 0; i < n; i ++ ) { await L.fingerPath( p, L.line( cx - 60, cy - 8 + i * 26, cx + 60, cy + 8 + i * 26 ), 30, 100 ); drawn ++; await until( ( x ) => x.strokes === s0.strokes + i + 1, 9000 ); }
        await p.waitForTimeout( 1200 );
        const s1 = await state();
        t.ok( s1.strokes === s0.strokes + n && s1.paint > s0.paint, where + ': a finger stroke on the 3D is kept and shows on the model', JSON.stringify( { before: s0.strokes, after: s1.strokes, paint: [ s0.paint, s1.paint ] } ) );
        t.ok( ( await stored() ).strokes === drawn, where + ': it is saved (' + drawn + ' strokes in the store)', JSON.stringify( await stored() ) );
        const un = await tap( '.np-tool[data-tool="undo"]', 700 ), s2 = await state();
        t.ok( un && s2.strokes === s1.strokes - 1 && s2.paint < s1.paint, where + ': Undo takes the stroke off the 3D at once', JSON.stringify( { tapped: un, strokes: [ s1.strokes, s2.strokes ], paint: [ s1.paint, s2.paint ] } ) );
        const re = await tap( '.np-tool[data-tool="redo"]', 700 ), s3 = await state();
        t.ok( re && s3.strokes === s1.strokes && s3.paint > s2.paint, where + ': Redo puts it back', JSON.stringify( { tapped: re, strokes: [ s2.strokes, s3.strokes ], paint: [ s2.paint, s3.paint ] } ) );
      };

      // finger drawing on (the scroll handle shows then); two strokes on the page
      const finger = await L.visible( p, '#np-finger' );
      if ( finger && await finger.getAttribute( 'aria-pressed' ) !== 'true' ) { await finger.tap(); await p.waitForTimeout( 300 ); }
      await L.fingerPath( p, L.line( vp.width * 0.38, vp.height * 0.5, vp.width * 0.62, vp.height * 0.56 ) ); await L.fingerPath( p, L.line( vp.width * 0.38, vp.height * 0.56, vp.width * 0.62, vp.height * 0.5 ) );
      drawn += 2;
      await p.waitForTimeout( 1500 );
      const first = await stored();
      t.ok( first.strokes === 2 && first.pages === 1, 'two finger strokes on the page are saved', JSON.stringify( first ) );

      for ( const mode of [ 'off', 'mini', 'split', 'full' ] ) {
        const where = { off: '3D off', mini: 'small 3D window', split: 'split', full: 'full screen 3D' }[ mode ];
        if ( mode === 'off' ) t.ok( ( await state() )?.shown === 'off', 'a new page opens with the 3D off' );
        else {
          // the mode is chosen as a person chooses it: a hold on the 3D button, then its row
          const row = await hold( '#np-3d' ) && await tap( '#np-view-menu [data-mode="' + mode + '"]' );
          const s = await until( ( x ) => x.shown === mode && x.drawn, 40000 );
          t.ok( row && s?.shown === mode && s.drawn, where + ': a hold on the 3D button, then a tap on its row, brings it', JSON.stringify( s ) );
          if ( s?.shown !== mode ) { await shut(); continue; }
          await p.waitForTimeout( 800 );
        }
        if ( mode === 'mini' ) {
          // the small window is dragged by its handle to the top right, where the menus open
          const h = await p.locator( '#np-mini-move' ).boundingBox().catch( () => null ), w = await p.locator( '#np-mini' ).boundingBox().catch( () => null ), bar = await p.locator( '#np-bar' ).boundingBox();
          if ( h && w ) {
            const x0 = h.x + h.width / 2, y0 = h.y + h.height / 2;
            await L.fingerPath( p, L.line( x0, y0, x0 + ( vp.width - 10 ) - ( w.x + w.width ), y0 + ( bar.y + bar.height + 10 ) - w.y, 16 ), 30, 250 );
            await p.waitForTimeout( 500 );
          }
          const now = await p.locator( '#np-mini' ).boundingBox().catch( () => null );
          t.ok( !! now && now.y < bar.y + bar.height + 40 && now.x + now.width > vp.width - 40, 'the small 3D window is dragged by its handle to the top right, under the menus', JSON.stringify( now ) );
        }
        let bar = true;
        if ( mode === 'full' ) {
          // the bar takes a touch in full screen at all (on live 9.26.2 it was switched off there)
          bar = await tap( '.np-tool[data-tool="highlighter"]' ) && ( await state() )?.tool === 'highlighter';
          t.ok( bar, where + ': the bar answers a tap (the highlighter becomes the tool)', JSON.stringify( await state() ) );
          if ( bar ) {
            t.ok( await tap( '.np-tool[data-tool="eraser"]' ) && ( await state() )?.tool === 'eraser', where + ': the eraser answers' );
            const strip = await tap( '.np-tool[data-tool="eraser"]' ) && await p.waitForSelector( '#np-clear', { state: 'attached', timeout: 4000 } ).catch( () => null );
            t.ok( !! strip && await p.locator( '#np-clear' ).isDisabled(), where + ': the eraser\'s "Clear page" is dimmed (the page cannot be seen)' );
            await shut();
            // the text tool: its row shows whole, the 3D's own buttons step down under it, and a menu still lies on top
            t.ok( await tap( '.np-tool[data-tool="text"]' ) && ( await state() )?.tool === 'text', where + ': the text tool answers' );
            await p.waitForTimeout( 400 );
            const rowTop = await L.onTop( p, '#np-text-row' ), headTop = await L.onTop( p, '#np-full .np-full-head' );
            t.ok( !! rowTop && rowTop.top === rowTop.points && !! headTop && headTop.top === headTop.points, where + ': the text row shows whole and the 3D\'s own buttons stand clear under it', JSON.stringify( { row: rowTop, head: headTop } ) );
            await menu( MORE, where + ', text row showing' );
            await t.shot( 'notesbar-full-text-row-menu' );
            await shut();
            const add = p.locator( '.np-tool[data-tool="add"]' ).first(), ab = await add.boundingBox();
            await p.touchscreen.tap( ab.x + ab.width / 2, ab.y + ab.height / 2 ); await p.waitForTimeout( 500 );
            t.ok( await add.isDisabled() && ! ( await state() )?.popup, where + ': Add is dimmed and opens nothing (it would add to the page that cannot be seen)' );
          }
        }
        if ( ! bar ) continue;
        // the pen is the tool in use (a second tap on it opens its strip)
        if ( ( await state() )?.tool !== 'pen' ) t.ok( await tap( '.np-tool[data-tool="pen"]' ) && ( await state() )?.tool === 'pen', where + ': the pen answers' );
        for ( const m of MENUS ) {
          if ( mode === 'full' && m[ 1 ] === 'tap' && m[ 2 ].includes( 'add' ) ) continue;
          await menu( m, where );
          if ( m === MORE && mode === 'mini' ) await t.shot( 'notesbar-small-window-menu' );
          if ( m === MENUS[ 0 ] && mode === 'full' ) await t.shot( 'notesbar-full-strip' );
          await shut();
        }
        if ( mode === 'off' ) {
          // with the text tool on, its row hangs under the bar where the menus open
          t.ok( await tap( '.np-tool[data-tool="text"]' ) && await L.visible( p, '#np-text-row' ), 'the text tool shows its row under the bar' );
          await menu( MORE, where + ', text row showing' );
          await t.shot( 'notesbar-text-row-menu' );
          await shut();
          await tap( '.np-tool[data-tool="pen"]' );
        }
        if ( mode === 'split' ) await inkOn3d( where, 1 );
        if ( mode === 'full' ) {
          await inkOn3d( where, 2 );
          // finger drawing off: one finger turns the model and draws nothing; and on again
          const a = await state();
          const off = await tap( '#np-finger' ) && ! ( await state() ).finger;
          const cb = await p.locator( '#np-full .np-full-canvas' ).boundingBox();
          await L.fingerPath( p, L.line( cb.x + cb.width * 0.35, cb.y + cb.height * 0.6, cb.x + cb.width * 0.65, cb.y + cb.height * 0.7 ), 30, 200 );
          await p.waitForTimeout( 1500 );
          const b = await state();
          t.ok( off && b.cam !== a.cam && b.strokes === a.strokes, where + ': with finger drawing turned off by its button, one finger turns the model and draws nothing', JSON.stringify( { off, cam: [ a.cam, b.cam ], strokes: [ a.strokes, b.strokes ] } ) );
          t.ok( await tap( '#np-finger' ) && ( await state() ).finger, where + ': finger drawing goes on again' );
          // Escape: the open menu first, the full screen stays
          await tap( '#np-more' );
          const m0 = await state();
          await p.keyboard.press( 'Escape' ); await p.waitForTimeout( 600 );
          const m1 = await state();
          t.ok( !! m0?.popup && !! m1 && ! m1.popup && m1.shown === 'full', where + ': Escape closes the open menu first and the full screen stays', JSON.stringify( { before: m0, after: m1 } ) );
          // the 3D button turns the 3D off
          const offNow = await tap( '#np-3d' ) && ( await until( ( x ) => x.shown === 'off', 8000 ) )?.shown === 'off';
          t.ok( offNow, where + ': a tap on the 3D button turns the 3D off' );
          t.ok( ! await p.locator( '.np-tool[data-tool="add"]' ).first().isDisabled(), 'out of full screen Add answers again' );
          // and Escape in full screen with nothing open leaves the full screen, not the page
          const again = await hold( '#np-3d' ) && await tap( '#np-view-menu [data-mode="full"]' ) && ( await until( ( x ) => x.shown === 'full' && x.drawn, 40000 ) )?.shown === 'full';
          await p.waitForTimeout( 600 );
          await p.keyboard.press( 'Escape' ); await p.waitForTimeout( 1500 );
          const e = await state();
          t.ok( again && !! e && e.shown !== 'full', where + ': Escape with nothing open leaves the full screen and the page stays open', JSON.stringify( e ) );
        }
      }
      // leave and reload: every page and stroke is still there, and no page was made on the way
      const kept = await L.notesStore( p ), had = await stored();
      t.ok( had.strokes === drawn && had.pages === 1, 'every stroke drawn is in the store (' + drawn + ') on the one page', JSON.stringify( had ) );
      if ( await state() ) await tap( '.np-back', 800 );
      await p.reload(); await L.waitReady( p );
      const after = await L.notesStore( p );
      const lost = kept.blobs.filter( ( b ) => ! b.deleted && ! after.blobs.some( ( a ) => a.id === b.id && ! a.deleted ) );
      const lostPages = kept.pages.filter( ( x ) => ! x.deleted && ! after.pages.some( ( a ) => a.id === x.id && ! a.deleted ) );
      t.ok( ! lost.length && ! lostPages.length && after.pages.filter( ( x ) => ! x.deleted ).length === 1, 'after leaving and a reload every page, stroke and picture is still there', JSON.stringify( { lost, lostPages, pages: after.pages.length } ) );
    },
  },
  {
    id: 'regions', title: 'Every region opens with its model and no errors', orientations: [ 'portrait' ],
    async run( t ) {
      // (every region, every pair and all together, each with every choice of layers: the parts list has its headings)
      const repo = path.resolve( path.dirname( fileURLToPath( import.meta.url ) ), '..', '..' );
      const trees = spawnSync( process.execPath, [ path.join( repo, 'tests', 'parts_trees.mjs' ) ], { encoding: 'utf8' } );
      t.ok( trees.status === 0, 'data: no view\'s parts list falls back to plain groups (tests/parts_trees.mjs)', ( trees.stdout || trees.stderr || '' ).trim().split( '\n' ).slice( - 8 ).join( ' | ' ) );
      const colours = spawnSync( process.execPath, [ path.join( repo, 'tests', 'tissue_colours.mjs' ) ], { encoding: 'utf8' } );
      t.ok( colours.status === 0, 'data: cartilage, ligaments, joint capsules and bone have colours that are easy to tell apart (tests/tissue_colours.mjs)', ( colours.stdout || colours.stderr || '' ).trim().split( '\n' ).slice( - 8 ).join( ' | ' ) );
      const ids = await t.page.evaluate( () => ( window.__skull?.registry?.regions || [] ).filter( ( r ) => r.status === 'ready' ).map( ( r ) => r.id ) );
      t.ok( ids.length > 0, 'the region list is readable (' + ids.join( ', ' ) + ')' );
      for ( const id of ids ) {
        const { ctx, page } = await t.open( '?section=' + id );
        const pt = await L.bonePoint( page );
        t.ok( !! pt, id + ': model visible' );
        t.ok( ! page.problems.length, id + ': no errors', page.problems.slice( 0, 5 ).join( ' | ' ) );
        await t.shot( 'region-' + id, page );
        await ctx.close();
      }
    },
  },
  {
    // 2026-12-19 (person: "Why is pelvis listed above thorax"): regions are listed head to toe everywhere: skull,
    // spine, thorax, upper limb, pelvis, lower limb (the picker keeps the textbooks' Head / Trunk / Limbs headings,
    // head to toe inside each). A combined view's id keeps its old region order, so old links and notes still open.
    id: 'order', title: 'Regions listed head to toe everywhere; old combined-view links still open', orientations: [ 'portrait' ],
    async run( t ) {
      const RANK = [ 'skull', 'vertebral_column', 'thorax', 'upper_limb', 'pelvis', 'lower_limb' ];
      const GROUP_RANK = [ 'skull', 'vertebral_column', 'thorax', 'pelvis', 'upper_limb', 'lower_limb' ];
      const inOrder = ( ids, rank ) => { const r = ids.map( ( id ) => rank.indexOf( id ) ).filter( ( i ) => i >= 0 ); return r.length >= 2 && r.every( ( v, i ) => ! i || v > r[ i - 1 ] ); };
      const p = t.page;
      const reg = await p.evaluate( () => ( window.__skull?.registry?.regions || [] ).filter( ( r ) => r.status === 'ready' && ! r.members && ! r.mix ).map( ( r ) => r.id ) );
      t.ok( inOrder( reg, RANK ) && RANK.every( ( id ) => reg.includes( id ) ), 'the registry lists the regions head to toe', reg.join( ', ' ) );
      // the picker: headings in the textbooks' order, the regions head to toe inside them
      await L.dismissHints( p );
      await L.openRegions( p );
      const pick = await p.evaluate( () => ( { rows: [ ...document.querySelectorAll( '.picker-list .picker-row[data-region]' ) ].map( ( b ) => b.dataset.region ),
        heads: [ ...document.querySelectorAll( '.picker-list .picker-group' ) ].map( ( h ) => h.textContent.trim() ) } ) );
      t.ok( inOrder( pick.rows, GROUP_RANK ), 'the region picker lists them head to toe inside Head / Trunk / Limbs', pick.rows.join( ', ' ) + ' | ' + pick.heads.join( ', ' ) );
      t.ok( pick.heads.length >= 3, 'the picker keeps its group headings (' + pick.heads.join( ', ' ) + ')' );
      await t.shot( 'order-picker', p );
      await p.evaluate( () => document.querySelectorAll( '.picker-x' ).forEach( ( b ) => b.offsetParent && b.click() ) ); await p.waitForTimeout( 400 );
      // the practice scope (all regions) and the notes' region order
      await p.waitForFunction( () => window.skullApp?.review?.runner && ! document.getElementById( 'btn-review' )?.hidden, null, { timeout: 90000 } ).catch( () => {} );
      await p.tap( '#btn-review' ).catch( () => {} ); await p.waitForTimeout( 1200 );
      const all = p.locator( '[data-scope="all"]' );
      if ( await all.count() ) { await all.tap(); await p.waitForTimeout( 900 ); }
      const scope = await p.evaluate( () => [ ...document.querySelectorAll( '#scope-regions [data-region]' ) ].map( ( li ) => li.dataset.region ) );
      t.ok( inOrder( scope, RANK ), 'practice "All regions" lists them head to toe', scope.join( ', ' ) );
      const notes = await p.evaluate( async () => { const m = await import( new URL( 'js/notes_ui.js', location.href ).href ); return m.noteRegions().map( ( s ) => s.id ); } ).catch( ( e ) => [ 'error ' + e.message ] );
      t.ok( inOrder( notes, RANK ), 'notes list the regions head to toe', notes.join( ', ' ) );
      // a combined view's id is the same as before the reorder, and an old link opens it
      const ids = await p.evaluate( () => { const M = window.SkullMix, R = window.__skull.registry; return { tp: M.resolve( R, [ 'thorax', 'pelvis' ], [ 'bone' ] ), pu: M.resolve( R, [ 'upper_limb', 'pelvis' ], [ 'bone' ] ) }; } );
      t.ok( ids.tp === 'mix-pelvis-thorax--bone' && ids.pu === 'mix-pelvis-upper_limb--bone', 'combined views keep their old ids', JSON.stringify( ids ) );
      const { ctx, page } = await t.open( '?section=mix-pelvis-thorax--bone&lang=en' );
      const got = await page.evaluate( () => ( { section: window.__skull?.section, title: document.getElementById( 'section-btn' )?.textContent.trim(), said: document.getElementById( 'section-btn' )?.getAttribute( 'aria-label' ), tab: document.title } ) );
      t.ok( got.section === 'mix-pelvis-thorax--bone' && !! await L.bonePoint( page ), 'an old combined-view link opens with its model (' + got.title + ')', JSON.stringify( got ) );
      // (person, 2026-12-28: several regions are counted, not joined with "+"; which ones is read out, head to toe. Every
      // choice of regions and layers by the same rule: tests/region_names.mjs)
      t.ok( got.title === '2 regions' && got.tab === '2 regions' && got.said === '2 regions: thorax, pelvis', 'its name is their number, and a screen reader hears them head to toe', JSON.stringify( got ) );
      const names = spawnSync( process.execPath, [ path.join( path.dirname( fileURLToPath( import.meta.url ) ), '..', 'region_names.mjs' ) ], { encoding: 'utf8' } );
      t.ok( names.status === 0, 'every choice of regions and layers has its short name (tests/region_names.mjs)', ( names.stdout || names.stderr || '' ).split( '\n' ).filter( ( x ) => /FAIL/.test( x ) ).join( ' | ' ) );
      t.ok( ! page.problems.length, 'no errors', page.problems.slice( 0, 5 ).join( ' | ' ) );
      await ctx.close();
    },
  },
  {
    // 2026-12-19 (weekly sweep): in portrait the part card (a third of the screen) showed its tabs and no text; the
    // person picked "content first": the tab's text comes right under the tabs, the buttons and slider below it.
    id: 'cardtext', title: 'Upright part card: the text shows under the tabs, the buttons scroll into reach', orientations: [ 'portrait' ],
    async run( t ) {
      for ( const lang of [ 'vi', 'en' ] ) {
        const { ctx, page } = await t.open( '?section=lower_limb&lang=' + lang );
        await L.dismissHints( page );
        const pt = await L.bonePoint( page );
        if ( ! pt ) { t.ok( false, lang + ': model drawn' ); await ctx.close(); continue; }
        await page.touchscreen.tap( pt.x, pt.y ); await page.waitForTimeout( 2000 ); await L.dismissHints( page );
        const r = await page.evaluate( () => { const c = document.getElementById( 'card' ), b = document.getElementById( 'card-body' ), cr = c.getBoundingClientRect(), br = b.getBoundingClientRect();
          return { shown: Math.round( Math.min( cr.bottom, br.bottom ) - Math.max( cr.top, br.top ) ), card: Math.round( cr.height ) }; } );
        t.ok( r.shown >= 80, lang + ': the open card shows its text (' + r.shown + ' of ' + r.card + ' px)' );
        for ( const sel of [ '#btn-hide', '#btn-apart' ] ) {
          const b = page.locator( sel );
          if ( ! await b.count() ) continue;
          await b.scrollIntoViewIfNeeded().catch( () => {} );
          const ok = await b.evaluate( ( el ) => { const r = el.getBoundingClientRect(), c = document.getElementById( 'card' ).getBoundingClientRect(); return r.height > 0 && r.top >= c.top - 1 && r.bottom <= c.bottom + 1; } ).catch( () => false );
          t.ok( ok, lang + ': ' + sel + ' scrolls into reach inside the card' );
        }
        await t.shot( 'cardtext-' + lang, page );
        if ( lang === 'vi' ) {
          // (since 9.20.7 the whole sheet scrolls: a card opened from low in the one before stayed scrolled down, its
          // first lines out of sight) from the card's end: a section, a landmark low in the list and another part each
          // open with their first line in sight, under the rows that stay on top
          const at = () => page.evaluate( () => document.getElementById( 'card' ).scrollTop );
          const low = () => page.evaluate( () => { const c = document.getElementById( 'card' ); c.scrollTop = c.scrollHeight; return c.scrollTop; } );
          const inSight = ( sel ) => page.evaluate( ( sel ) => { const e = document.querySelector( sel ), r = e?.getBoundingClientRect(); return !! r?.height && e.contains( document.elementFromPoint( r.left + 12, r.top + Math.min( r.height, 24 ) / 2 ) ); }, sel );
          const from = [ await low() ];
          await L.openCardTab( page, 'relations' );
          const section = [ await inSight( '#card-sec-relations' ), await inSight( '#card-panel-relations > *' ) ];
          await low(); await L.openCardTab( page, 'landmarks' );
          const row = page.locator( '#card-panel-landmarks .landmark-row' ).last();
          await row.evaluate( ( e ) => e.scrollIntoView( { block: 'end' } ) );
          from.push( await at() );
          await row.tap(); await page.waitForTimeout( 800 );
          const place = [ await page.evaluate( () => !! window.skullApp.landmarks?.active ), await inSight( '.landmark-back' ), await inSight( '#card-panel-landmarks .landmark-title' ) ];
          await page.locator( '.landmark-back' ).tap(); await page.waitForTimeout( 500 );
          const list = await at();
          await row.tap(); await page.waitForTimeout( 500 );
          from.push( await low() );
          const other = await page.evaluate( () => { const v = window.skullApp.viewer, was = v.selected; v.select( [ ...v.parts.keys() ].find( ( id ) => id !== was && ! v.parts.get( id ).hidden && /_r$/.test( id ) ) ); return v.selected !== was; } );
          await page.waitForTimeout( 800 );
          const part = [ other, await inSight( '#card-name' ), await inSight( '#card-panel-overview > *' ) ];
          t.ok( from.every( ( y ) => y > 60 ) && [ ...section, ...place, ...part ].every( Boolean ) && Math.abs( list - from[ 1 ] ) <= 1,
            'a section, a landmark and another part opened from low in the card start with their first line in sight, and "‹ Mốc" goes back to the same place of the list', JSON.stringify( { from, section, place, list, part } ) );
          // a landmark opened from outside the list (the model, the search) goes back to the start of the list
          await page.evaluate( () => { const m = window.skullApp.landmarks, was = window.skullApp.viewer.selected; m.select( [ ...m.byId.values() ].find( ( e ) => e.card.depth === 'core' && e.part !== was && ( m.byPart.get( e.part ) || [] ).length > 3 ).id, { source: 'tree', ms: 0 } ); } );
          await page.waitForTimeout( 800 );
          await page.locator( '.landmark-back' ).tap(); await page.waitForTimeout( 500 );
          const start = [ await inSight( '#card-sec-landmarks' ), await inSight( '#card-panel-landmarks .landmark-row' ) ];
          t.ok( start.every( Boolean ), 'a landmark opened from outside the list goes back to the start of the list with "‹ Mốc"', JSON.stringify( start ) );
        }
        await ctx.close();
      }
    },
  },
  {
    // 2026-12-17 (thread "Add tooth numbering and occlusion cards"): each numbering or occlusion card opens from
    // the Teeth row, shows on the model what it says (person 2026-12-16: nothing card-only), on both sides, in one
    // language only, and closing it takes the marks away.
    id: 'teethtopics', title: 'Tooth numbering and occlusion cards show what they say on the model', orientations: [ 'portrait' ],
    async run( t ) {
      for ( const lang of [ 'vi', 'en' ] ) {
        const { ctx, page: p } = await t.open( '?section=skull&lang=' + lang );
        await L.dismissHints( p );
        const ready = await p.evaluate( async () => !! await window.skullApp.dentalReady );
        t.ok( ready, lang + ': the marks file loads' );
        if ( ! ready ) { await ctx.close(); continue; }
        const cards = await p.evaluate( async () => Object.keys( ( await window.skullApp.dentalReady ).data.cards ) );
        const teethRow = p.locator( '.tg[data-gid="teeth"] > .tr .names' ).first();
        for ( const id of cards ) {
          await L.setList( p, true );
          let link = p.locator( '.intro .lk[data-card="' + id + '"]' ).first();
          if ( ! await link.isVisible() ) { await teethRow.tap(); await p.waitForTimeout( 600 ); }
          link = p.locator( '.intro .lk[data-card="' + id + '"]' ).first();
          const has = await link.isVisible();
          t.ok( has, lang + ': the Teeth row links to ' + id );
          if ( ! has ) continue;
          await link.tap(); await p.waitForTimeout( 2500 );
          // the names come back once the flight ends and the covered test has run again (a slow
          // cloud frame rate can leave them hidden at 2.5 s: seen 2026-12-17 on main)
          await p.waitForFunction( async () => { const m = await window.skullApp.dentalReady; return ! window.skullApp.viewer.tween && m.labels.some( ( l ) => ! l.el.hidden ); }, null, { timeout: 8000, polling: 250 } ).catch( () => {} );
          const r = await p.evaluate( async () => {
            const m = await window.skullApp.dentalReady, v = window.skullApp.viewer;
            return { card: m.cardId, objects: m.objects.length, labels: m.labels.length, shown: m.labels.filter( ( l ) => ! l.el.hidden ).map( ( l ) => l.el.textContent ),
              tinted: ( v.tinted || [] ).length, focus: v._focus ? v._focus.size : 0,
              title: document.getElementById( 'card-name' ).textContent, text: document.getElementById( 'card-body' ).innerText,
              curves: m.data.curves.filter( ( c ) => c.card === m.cardId ).map( ( c ) => c.id ), dots: m.data.dots.filter( ( d ) => d.card === m.cardId ).map( ( d ) => d.part ) };
          } );
          t.ok( r.card === id && r.text.trim().length > 20, lang + ': ' + id + ' opens with its text (' + r.title + ')' );
          t.ok( r.objects + r.labels > 0 && ( r.tinted || r.focus ), lang + ': ' + id + ' shows on the model (' + r.objects + ' marks, ' + r.labels + ' names, ' + r.tinted + ' tinted, ' + r.focus + ' in focus)' );
          t.ok( r.shown.length > 0, lang + ': ' + id + ' has names or numbers on screen (' + r.shown.slice( 0, 6 ).join( ', ' ) + ')' );
          const twin = ( x ) => {
            const c = /^(.*)_(r|l|1|2)$/.exec( x );
            if ( c ) return r.curves.includes( c[ 1 ] + '_' + { r: 'l', l: 'r', 1: '2', 2: '1' }[ c[ 2 ] ] );
            const d = /^tooth_(\d)(\d)$/.exec( x );
            return !! d && r.dots.includes( 'tooth_' + { 1: 2, 2: 1, 3: 4, 4: 3 }[ d[ 1 ] ] + d[ 2 ] );
          };
          const sided = [ ...r.curves.filter( ( c ) => /_(r|l|1|2)$/.test( c ) ), ...r.dots ];
          t.ok( sided.every( twin ), lang + ': ' + id + ' is drawn on both sides (' + ( sided.join( ', ' ) || 'midline' ) + ')' );
          if ( lang === 'en' ) t.ok( ! /[ăâđêôơưạảấầẩẫậắằẳẵặẹẻẽếềểễệỉịọỏốồổỗộớờởỡợụủứừửữựỳỵỷỹ]/i.test( r.title + r.text + r.shown.join( ' ' ) ), 'en: ' + id + ' has no Vietnamese text' );
          if ( id === 'teeth_numbering' ) {
            await p.locator( '.dental-system button[data-system="universal"]' ).first().tap(); await p.waitForTimeout( 800 );
            const u = await p.evaluate( async () => ( await window.skullApp.dentalReady ).labels.find( ( l ) => l.part === 'tooth_11' )?.el.textContent );
            t.ok( u === '8', lang + ': Universal numbers on the model (11 shows ' + u + ')' );
            await p.locator( '.dental-system button[data-system="palmer"]' ).first().tap(); await p.waitForTimeout( 800 );
            const q = await p.evaluate( async () => ( await window.skullApp.dentalReady ).labels.find( ( l ) => l.part === 'tooth_16' )?.el.textContent );
            t.ok( q === '6┘', lang + ': Palmer numbers on the model (16 shows ' + q + ')' );
            if ( lang === 'vi' ) await t.shot( 'numbering-palmer-vi', p );
          }
          if ( lang === 'vi' && id === 'occlusion.curve_of_spee' ) await t.shot( 'spee-vi', p );
        }
        await p.tap( '#card-close' ); await p.waitForTimeout( 800 );
        const after = await p.evaluate( async () => { const m = await window.skullApp.dentalReady, v = window.skullApp.viewer; return { card: m.cardId, objects: m.objects.length, labels: m.labels.length, tinted: ( v.tinted || [] ).length, focus: !! v._focus }; } );
        t.ok( ! after.card && ! after.objects && ! after.labels && ! after.tinted && ! after.focus, lang + ': closing the card takes the marks away', JSON.stringify( after ) );
        await ctx.close();
      }
    },
  },
  {
    // the person (2026-12-16, again 2026-12-17): paired landmarks must show on both sides in every region.
    // Generic: every ready region, now and later. (1) data: a landmark on one of a pair of real parts
    // (*_r / *_l) is also on the other; on a midline part a landmark drawn only on one side, more than
    // 10 mm off the midline, has a twin on the other side. (2) display: where both sides are real parts,
    // selecting one paints its landmarks on the other side too; where the other side is a faint mirror,
    // the mirror is there.
    id: 'mirror', title: 'Paired landmarks show on both sides in every region', orientations: [ 'portrait' ],
    async run( t ) {
      const ids = await t.page.evaluate( () => ( window.__skull?.registry?.regions || [] ).filter( ( r ) => r.status === 'ready' ).map( ( r ) => r.id ) );
      t.ok( ids.length > 0, 'the region list is readable (' + ids.join( ', ' ) + ')' );
      for ( const id of ids ) {
        const { ctx, page } = await t.open( '?section=' + id );
        const r = await page.evaluate( async () => {
          const app = window.skullApp;
          await app.featuresReady;
          const f = app.landmarks, v = app.viewer;
          if ( ! f ) return { none: true };
          await f.regions.readFor( [ ...v.parts.keys() ] );   // (what is looked at from close by stands there in full detail, with that level's paint)
          const other = ( part ) => { const m = /_(r|l)$/.exec( part || '' ); return m ? part.slice( 0, -1 ) + ( m[ 1 ] === 'r' ? 'l' : 'r' ) : null; };
          const xsOf = ( e ) => {
            const rec = f.regions.byId.get( e.id ), mesh = v.parts.get( e.part )?.mesh, xs = [];
            if ( rec && mesh ) {
              const cut = f.regions._cut( rec, v.level, mesh.geometry ), pos = mesh.geometry.getAttribute( 'position' );
              // (as far as it is painted: on a light model the triangles are so large that an area may hold a single corner)
              if ( cut?.corners?.length && ! e.curve ) cut.corners.forEach( ( c, i ) => {
                const on = i % 3 === 2 ? i - 2 : i + 1, a = cut.g[ i ], b = cut.g[ on ], x = pos.getX( c );
                if ( a < 0 ) xs.push( x );
                if ( a < 0 !== b < 0 ) xs.push( x + ( pos.getX( cut.corners[ on ] ) - x ) * a / ( a - b ) );
                else if ( a >= 0 && ( a + b ) / 2 + ( cut.bow?.[ i ] || 0 ) < 0 ) xs.push( ( x + pos.getX( cut.corners[ on ] ) ) / 2 );   // (a curved edge that only bows over this side)
              } );
              else if ( cut?.ribbon ) for ( let i = 0; i < cut.ribbon.count; i ++ ) if ( cut.ribbon.G[ i ] < 0 ) xs.push( cut.ribbon.P[ i * 3 ] );
            }
            if ( ! xs.length && e.curve ) for ( const line of e.curve[ v.levelOf( e.part ) ] || e.curve.full || [] ) for ( const q of line ) xs.push( q[ 0 ] );
            if ( ! xs.length && e.p ) xs.push( e.p[ 0 ] );
            return xs;
          };
          const cards = new Map();
          for ( const e of f.byId.values() ) { if ( ! cards.has( e.part ) ) cards.set( e.part, new Set() ); cards.get( e.part ).add( e.card.id ); }
          const missing = [], oneSided = [];
          for ( const e of f.byId.values() ) {
            const o = other( e.part );
            const def = app.manifest.parts.find( ( x ) => x.id === e.part );
            if ( o && v.parts.has( o ) ) {
              // (a midline item two bones make together, the posterior nasal spine, lies on either one)
              if ( ! cards.get( o )?.has( e.card.id ) && Math.max( ...xsOf( e ).map( Math.abs ) ) > 0.006 ) missing.push( e.id + ' (none on ' + o + ')' );
            } else if ( ! o && def?.center && Math.abs( def.center[ 0 ] ) < 0.003 && ! def.fdi ) {
              const d = xsOf( e ).map( ( x ) => x - def.center[ 0 ] );
              if ( ! d.length ) continue;
              const far = Math.max( ...d.map( Math.abs ) );
              const oneSide = d.every( ( x ) => x > - 0.003 ) || d.every( ( x ) => x < 0.003 );
              if ( oneSide && far > 0.010 ) {
                const sign = Math.sign( d.reduce( ( a, b ) => a + b, 0 ) );
                const twin = [ ...f.byId.values() ].some( ( x ) => x !== e && x.part === e.part && x.card.id === e.card.id && xsOf( x ).some( ( q ) => Math.sign( q - def.center[ 0 ] ) === - sign ) );
                if ( ! twin ) oneSided.push( e.id + ' (' + Math.round( far * 1000 ) + ' mm, one side only)' );
              }
            }
          }
          // display: a pair of real parts with landmarks, no faint mirror: one selected, its landmarks on the other
          const pair = [ ...cards.keys() ].find( ( p ) => /_r$/.test( p ) && cards.has( other( p ) ) );
          let display = null;
          if ( pair && ! v.ghostModel ) {
            app.pickFromList( pair );
            await new Promise( ( ok ) => setTimeout( ok, 1500 ) );
            const painted = f.twins?.shown() || [];
            const want = [ ...f.byId.values() ].filter( ( e ) => e.part === pair && ( e.curve || f.regions.byId.get( e.id ) ) ).length;
            display = { pair, painted: painted.filter( ( x ) => f.byId.get( x )?.part === other( pair ) ).length, want: Math.min( want, f.regions.display?.ids?.length || want ) };
          } else if ( pair || [ ...cards.keys() ].some( ( p ) => /_r$/.test( p ) ) ) {
            display = { mirror: !! v.ghostModel, fixed: !! v.ghostFixed };
          }
          return { missing, oneSided, display, ghost: !! v.ghostModel };
        } );
        if ( r.none ) { await ctx.close(); continue; }
        t.ok( ! r.missing.length, id + ': every landmark of a paired part is on both sides (' + r.missing.length + ' missing)', r.missing.slice( 0, 8 ).join( ', ' ) );
        t.ok( ! r.oneSided.length, id + ': no paired landmark on a midline bone is drawn on one side only', r.oneSided.slice( 0, 8 ).join( ', ' ) );
        if ( r.display?.pair ) {
          t.ok( r.display.want > 0 && r.display.painted >= r.display.want, id + ': selecting ' + r.display.pair + ' paints its landmarks on the other side too (' + r.display.painted + ' of ' + r.display.want + ')' );
          await t.shot( 'mirror-' + id, page );
        } else if ( r.display ) {
          t.ok( r.display.mirror, id + ': the other side of a one-sided model is shown as its mirror' );
        }
        await ctx.close();
      }
    },
  },
  {
    // the person (2026-12-17): the Practice scope showed raw ids ("region_sacrum_coccyx"), mixed
    // capitals, a group filed as a region and left out whole regions. Every scope (All regions, This
    // region, Custom) in both languages: no text with an id in it; All regions lists every region of
    // the region picker (a combined view by its members); Custom lists every group of the open region.
    // And a "tap it" landmark question shows the places that can be tapped (more than the asked one).
    id: 'scope', title: 'Practice scope: real names only, every region and group listed, tap-it places shown', orientations: [ 'portrait' ],
    async run( t ) {
      const RAW = /[A-Za-z0-9]_[A-Za-z0-9]|\b[a-z]+\.[a-z_]*[a-z]\b|\b(region|bone|set):\S|\b(dash|part|exam|region|review)_[a-z]/;
      for ( const [ id, lang ] of [ [ 'trunk_view', 'vi' ], [ 'trunk_view', 'en' ], [ 'lower_limb', 'vi' ], [ 'upper_limb', 'en' ] ] ) {
        const { ctx, page: p } = await t.open( '?section=' + id + '&lang=' + lang );
        await p.waitForFunction( () => window.skullApp?.review?.runner && ! document.getElementById( 'btn-review' )?.hidden, null, { timeout: 90000 } ).catch( () => {} );
        await L.dismissHints( p );
        await p.tap( '#btn-review' ); await p.waitForTimeout( 1200 );
        const bad = new Set();
        const scan = async () => { for ( const line of ( await p.innerText( '#review-panel' ).catch( () => '' ) ).split( '\n' ) ) if ( RAW.test( line ) ) bad.add( line.trim().slice( 0, 60 ) ); };
        await scan();
        for ( const scope of [ 'all', 'section', 'custom' ] ) {
          const b = p.locator( `[data-scope="${ scope }"]` );
          t.ok( await b.count() === 1, id + ' ' + lang + ': the scope offers "' + scope + '"' );
          if ( ! await b.count() ) continue;
          await b.tap(); await p.waitForTimeout( 900 );
          if ( scope === 'custom' ) { await p.evaluate( () => document.querySelectorAll( '.rv-pick-more[aria-expanded="false"]' ).forEach( ( x ) => x.click() ) ); await p.waitForTimeout( 600 ); }
          await scan();
          if ( scope === 'all' ) {
            const r = await p.evaluate( () => {
              const regs = ( window.__skull?.registry?.regions || [] ).filter( ( x ) => x.status === 'ready' );
              const listed = new Set( [ ...document.querySelectorAll( '#scope-regions [data-region]' ) ].map( ( li ) => li.dataset.region ) );
              // (a member with status "member", the leg's muscles inside "Chi dưới + cơ", is no region of its own and has no questions yet)
              const own = new Set( regs.map( ( x ) => x.id ) );
              const missing = regs.filter( ( x ) => ! listed.has( x.id ) && ! ( x.members || [] ).length || ( x.members || [] ).some( ( m ) => own.has( m ) && ! listed.has( m ) ) ).map( ( x ) => x.id );
              return { missing, n: listed.size };
            } );
            t.ok( r.n > 0 && ! r.missing.length, id + ' ' + lang + ': All regions lists every region of the picker (' + r.n + ' listed)', r.missing.join( ', ' ) );
            // the person (2026-12-17): every region has practice questions (the skull had none)
            const none = await p.evaluate( () => [ ...document.querySelectorAll( '#scope-regions [data-region]' ) ].filter( ( li ) => li.querySelector( '.rv-region-none' ) ).map( ( li ) => li.dataset.region ) );
            t.ok( ! none.length, id + ' ' + lang + ': every region has practice questions', none.join( ', ' ) );
            await t.shot( 'scope-all-' + id + '-' + lang, p );
          }
          if ( scope === 'custom' ) {
            const r = await p.evaluate( () => {
              const tr = window.skullApp.review.treeData;
              const groups = ( tr?.nodes || tr?.regions || [] ).map( ( n ) => n.id );
              const shown = new Set( [ ...document.querySelectorAll( '#part-pick .rv-pick-group' ) ].map( ( g ) => g.dataset.region ) );
              return { missing: groups.filter( ( g ) => ! shown.has( g ) ), n: shown.size, boxes: document.querySelectorAll( '#part-pick input[type=checkbox]' ).length };
            } );
            t.ok( r.n > 0 && ! r.missing.length, id + ' ' + lang + ': Custom lists every group of the region with its parts (' + r.n + ' groups, ' + r.boxes + ' boxes)', r.missing.join( ', ' ) );
            await t.shot( 'scope-custom-' + id + '-' + lang, p );
          }
        }
        t.ok( ! bad.size, id + ' ' + lang + ': no raw ids or keys in the review panel', [ ...bad ].slice( 0, 8 ).join( ' | ' ) );
        if ( id === 'upper_limb' ) {
          const r = await p.evaluate( async () => {
            const f = window.skullApp.review, lm = window.skullApp.landmarks;
            const kinds = f.saved.kinds;
            f.saved.kinds = [ 'point_it' ];
            f.saved.scope = 'custom'; f.saved.focus = 'bone:humerus';
            // (one of its 24 "tap it" questions asks for the whole bone: a quiz that happens to open with that one is
            // drawn again, 2026-12-22; until then this check failed by chance about once in 24 runs)
            let v = null;
            for ( let i = 0; i < 9 && v?.mark?.type !== 'landmark'; i ++ ) { f.beginQuiz( 'quick' ); v = f.seq?.current(); }
            f.saved.kinds = kinds;
            await new Promise( ( ok ) => setTimeout( ok, 1500 ) );
            const d = lm.regions.display;
            return { kind: v?.kind, type: v?.mark?.type, ids: d.ids.length, names: d.names, part: d.part };
          } );
          t.ok( r.kind === 'point_it' && r.type === 'landmark' && r.ids > 1 && r.names === false, 'a "tap it" landmark question shows the places that can be tapped, without names (' + r.ids + ' on ' + r.part + ')' );
          await t.shot( 'tap-it-places', p );
        }
        await ctx.close();
      }
    },
  },
  {
    // (2026-12-22) The review asked "Which bone is highlighted?" about a cartilage of the larynx, the rib
    // cartilages, a muscle, a ligament and a nerve. A "name it" names the kind of thing it asks about: a bone
    // only for a bone, a tooth for a tooth, a cartilage, muscle, ligament, nerve or blood vessel for those, and "which part"
    // for a part with no kind (a joint capsule among the ligaments, a tendon among the muscles).
    // On the engine: every question's wording against what the model's own manifest says the part is (its
    // layer; a tooth by its material), with every member of a group counted. On the screen, in Vietnamese and
    // English: "study this part" (the daily review's questions), one question of each kind in a quiz, the list
    // of misses at its end and the answer review say the same words: the kind's own word, and no "bone" for a
    // part that is not one.
    id: 'askedas', title: 'Review wording: a question names the right kind of part, never "bone" for a non-bone', orientations: [ 'portrait' ],
    async run( t ) {
      // how the prompt of each kind reads: [ Vietnamese, English ]
      const SAYS = { bone: [ /^(Những )?xương /i, /\bbones?\b/i ], tooth: [ /^(Những )?răng /i, /\b(tooth|teeth)\b/i ], cartilage: [ /^(Những )?sụn /i, /\bcartilages?\b/i ],
        muscle: [ /^Cơ /, /\bmuscle\b/i ], ligament: [ /^Dây chằng /, /\bligament\b/i ], nerve: [ /^Dây thần kinh /, /\bnerve\b/i ], vessel: [ /^Mạch máu /, /\bblood vessel\b/i ], part: [ /^(Những )?phần /i, /\bparts?\b/i ] };
      const BONE = [ /xương/i, /\bbones?\b/i ];
      // the kinds each view must have questions of (a view that lost them cannot pass): the skull with the
      // larynx's cartilages and the teeth; the thorax with every soft layer, the cartilage of its joints and the rib
      // cartilages (these are asked as "which parts": their other choices are groups of ribs, so "which cartilages"
      // would give the answer away); the leg with its arteries and veins
      const VIEWS = [ [ 'mix-skull--bone', [ 'bone', 'tooth', 'cartilage' ] ], [ 'mix-thorax--bone-muscle-ligament-nerve', [ 'bone', 'muscle', 'ligament', 'nerve', 'cartilage', 'part' ] ],
        [ 'mix-lower_limb--bone-vessel', [ 'bone', 'vessel' ] ] ];
      const ready = ( p ) => p.waitForFunction( () => window.skullApp?.review?.runner && window.skullApp.review.engine?.q?.size && ! document.getElementById( 'btn-review' )?.hidden, null, { timeout: 90000 } ).catch( () => {} );
      for ( const [ id, need ] of VIEWS ) {
        const { ctx, page: p } = await t.open( '?section=' + id + '&lang=vi' );
        for ( const lang of [ 'vi', 'en' ] ) {
          const at = lang === 'vi' ? 0 : 1, tag = id + ' ' + lang + ': ';
          if ( lang === 'en' ) {
            await L.closeReview( p );
            await L.setLanguage( p, 'en' );
          }
          await ready( p );
          await L.dismissHints( p );
          const r = await p.evaluate( () => {
            const f = window.skullApp.review, e = f?.engine;
            if ( ! e ) return null;
            const KIND = { q_name_it_bone: 'bone', q_name_it_group: 'bone', q_name_it_tooth: 'tooth', q_name_it_teeth: 'tooth', q_name_it_cartilage: 'cartilage', q_name_it_cartilages: 'cartilage',
              q_name_it_muscle: 'muscle', q_name_it_ligament: 'ligament', q_name_it_nerve: 'nerve', q_name_it_vessel: 'vessel', q_name_it_part: 'part', q_name_it_parts: 'part' };
            const isA = new Map();
            for ( const part of window.skullApp.manifest.parts ) { const k = part.id.replace( /_[rl]$/, '' ); if ( ! isA.has( k ) ) isA.set( k, part.material === 'tooth' ? 'tooth' : part.class === 'joint_cartilage' ? 'cartilage' : part.layer || 'bone' ); }
            const partIs = ( part ) => ( isA.has( part ) ? isA.get( part ) : isA.get( String( part ).replace( /_[rl]$/, '' ) ) );
            const wrong = [], alone = [], unknown = [], used = {}, sample = {};
            for ( const q of e.q.values() ) {
              const v = e.view( q, {} );
              if ( ! v || ! /^q_name_it_/.test( v.prompt || '' ) ) continue;
              const kind = KIND[ v.prompt ];
              if ( ! kind ) { unknown.push( v.prompt ); continue; }
              used[ kind ] = ( used[ kind ] || 0 ) + 1;
              const group = ( e.cards.get( q.item ) || {} ).type === 'group';
              const parts = group ? ( e.groups[ q.item ]?.parts || [] ) : [ q.item ];
              // a part with no kind may be anything; a named kind must be what the model says the part is
              if ( kind !== 'part' && ! v.promptText && ( ! parts.length || parts.some( ( x ) => partIs( x ) !== kind ) ) ) wrong.push( q.id + ' asked as ' + kind );
              // and the wording never singles out the answer: with choices, another one is of the named kind too
              if ( kind !== 'part' && ! v.promptText && ( v.options || [] ).length > 1 && ! v.options.some( ( o ) => o.key !== q.item && e.kind( o.key ) === kind ) ) alone.push( q.id + ' the only ' + kind );
              // with one proposed answer (true or false), that answer is of the named kind
              if ( kind !== 'part' && ! v.promptText && v.kind === 'true_false' && e.kind( v.claim ) !== kind ) alone.push( q.id + ' ' + kind + ' or ' + v.claim );
              // one single part and one group of each kind to show on the screen (a "name it" with options to pick from)
              const key = group ? kind + ' group' : kind;
              if ( q.kind === 'name_it' && ! v.promptText && ! sample[ key ] && ( v.options || [] ).length > 1 ) sample[ key ] = q.item;
            }
            // the rib cartilages are no bones: their group is not asked as bones
            const ribs = [ ...e.q.values() ].filter( ( q ) => q.item === 'costal_cartilages' && q.kind === 'name_it' ).map( ( q ) => e.view( q, {} )?.prompt );
            return { wrong, alone, ribs, unknown: [ ...new Set( unknown ) ], used, sample, n: e.q.size, lang: document.documentElement.lang };
          } );
          t.ok( !! r && r.n > 0 && r.lang === lang, tag + 'the review has its questions' + ( r ? ' (' + r.n + ')' : '' ) );
          if ( ! r ) continue;
          t.ok( ! r.wrong.length, tag + 'no part is asked as a kind the model says it is not (a bone only for a bone)', r.wrong.slice( 0, 6 ).join( ' | ' ) );
          t.ok( ! r.alone.length, tag + 'the wording never gives the answer away (a named kind has another choice of that kind)', r.alone.slice( 0, 6 ).join( ' | ' ) );
          if ( id.includes( 'thorax' ) ) t.ok( r.ribs.length > 0 && r.ribs.every( ( k ) => k === 'q_name_it_parts' || k === 'q_name_it_cartilages' ), tag + 'the rib cartilages are not asked as bones', r.ribs.join( ' ' ) );
          t.ok( ! r.unknown.length, tag + 'every name-it prompt is one the check knows', r.unknown.join( ' ' ) );
          const missing = need.filter( ( k ) => ! r.used[ k ] );
          t.ok( ! missing.length, tag + 'questions of every kind of this view are asked (' + need.map( ( k ) => k + ' ' + ( r.used[ k ] || 0 ) ).join( ', ' ) + ')', missing.join( ', ' ) );
          await p.evaluate( () => document.getElementById( 'btn-review' ).click() ); await p.waitForTimeout( 900 );
          // "study this part" (the daily review's own questions), before any answer is stored: a cartilage of the larynx
          if ( lang === 'vi' && r.sample.cartilage ) {
            const study = await p.evaluate( async ( item ) => {
              const f = window.skullApp.review;
              if ( ! f.engine.partItems( 'bone:' + item ).length ) return null;
              f.beginStudy( 'bone:' + item );
              await new Promise( ( ok ) => setTimeout( ok, 900 ) );
              const v = f.seq?.current();
              const said = ( [ ...document.querySelectorAll( '#review-panel .rv-prompt' ) ].find( ( x ) => x.offsetParent )?.innerText || '' ).trim();
              return { said, kind: v?.kind, item: v?.item };
            }, r.sample.cartilage );
            t.ok( !! study && study.kind === 'name_it' && study.item === r.sample.cartilage && SAYS.cartilage[ at ].test( study.said ) && ! BONE[ at ].test( study.said ),
              tag + '"study this part" asks a cartilage as a cartilage ("' + ( study?.said || '' ) + '")', JSON.stringify( study ) );
            await t.shot( 'askedas-study-' + lang, p );
            await L.closeReview( p );
            await p.evaluate( () => document.getElementById( 'btn-review' ).click() ); await p.waitForTimeout( 900 );
          }
          for ( const [ k, item ] of Object.entries( r.sample ).filter( ( [ k ] ) => need.includes( k.replace( / group$/, '' ) ) ) ) {
            const kind = k.replace( / group$/, '' );
            const said = await p.evaluate( async ( item ) => {
              const until = async ( ok, ms = 5000 ) => { const end = performance.now() + ms; while ( ! ok() && performance.now() < end ) await new Promise( ( r ) => setTimeout( r, 60 ) ); return !! ok(); };
              const f = window.skullApp.review, panel = document.getElementById( 'review-panel' );
              const prompt = () => ( [ ...panel.querySelectorAll( '.rv-prompt' ) ].find( ( x ) => x.offsetParent )?.innerText || '' ).trim();
              const kinds = f.saved.kinds;
              f.saved.kinds = [ 'name_it' ];
              f.beginExam( 1, null, { only: new Set( [ item ] ), kind: 'quick', timed: false, label: '' } );
              f.saved.kinds = kinds;
              await until( () => panel.querySelector( '.rv-option' ) && prompt() );
              const out = { quiz: prompt(), miss: '', answers: '' };
              // a wrong pick, so that the question is listed at the end
              [ ...panel.querySelectorAll( '.rv-option' ) ].find( ( b ) => b.dataset.key !== item )?.click();
              await until( () => panel.querySelector( '.rv-next' ) );
              panel.querySelector( '.rv-next' )?.click();
              await until( () => panel.querySelector( '.rv-miss-q' ) );
              out.miss = ( panel.querySelector( '.rv-miss-q' )?.innerText || '' ).trim();
              document.getElementById( 'exam-review' )?.click();
              await until( () => ! panel.querySelector( '.rv-miss-q' ) && prompt() );
              out.answers = prompt();
              ( document.getElementById( 'areview-dash' ) || panel.querySelector( '.rv-dash-back' ) )?.click();
              await until( () => ! prompt() );
              return out;
            }, item );
            const ok = SAYS[ kind ][ at ].test( said.quiz ) && ( kind === 'bone' || ! BONE[ at ].test( said.quiz ) );
            t.ok( ok, tag + 'a quiz asks a ' + k + ' by that kind ("' + said.quiz + '")', item );
            t.ok( !! said.quiz && said.miss === said.quiz && said.answers === said.quiz, tag + 'the list of misses and the answer review repeat the same words (' + k + ')', JSON.stringify( said ) );
          }
        }
        await ctx.close();
      }
    },
  },
  {
    // (2026-12-22, found on live: a cruciate ligament was asked by name while the capsule of its joint hid it; one part
    // question in four showed less than a quarter of the part, flat ligaments were seen on edge, and the parts of a layer
    // switched off were asked without being drawn.) Every question that highlights a part shows enough of it.
    id: 'seenasked', title: 'Every question that highlights a part shows enough of it, whatever covers it', orientations: [ 'portrait' ],
    async run( t ) { await seenIn( t, false ); },
  },
  {
    // (the same for the landmarks: a tendon over the place, a place on the far side of its own bone, a pit of 3 mm on a
    // thigh bone seen whole)
    id: 'seenplace', title: 'Every question that highlights a landmark shows enough of it, from a side where it is in sight', orientations: [ 'portrait' ],
    async run( t ) { await seenIn( t, true ); },
  },
  {
    // (2026-12-22) The muscles, ligaments and nerves (476 parts) came up in tests only, never in the daily review nor
    // under "Study this part", 211 of the skull's items never entered the daily review, and practising the true ribs asked
    // about the group and none of its ribs. The data check lives a month through in every region (tools/review_reach/check.mjs).
    // On the screen, in both languages: the practice list and the progress list hold every part of every layer that is on,
    // under the name of its layer; a muscle ticked there is studied to the end with its own questions only, each answer is
    // kept, and a wrong bone for a muscle's end is told what it is wrong about, in words of the open language.
    id: 'reach', title: 'Every part of every layer comes up day by day and can be practised', orientations: [ 'portrait' ], query: '?section=mix-lower_limb--bone-muscle-ligament-nerve&lang=vi&level=low',
    async run( t ) {
      const repo = path.resolve( path.dirname( fileURLToPath( import.meta.url ) ), '..', '..' );
      const r = spawnSync( process.execPath, [ path.join( repo, 'tools', 'review_reach', 'check.mjs' ) ], { encoding: 'utf8' } );
      const lines = ( r.stdout + r.stderr ).trim().split( '\n' );
      t.ok( r.status === 0, 'data: in every view every item comes up day by day, at the day\'s pace (tools/review_reach/check.mjs)', lines.slice( 0, 8 ).join( ' | ' ) );
      const p = t.page;
      for ( const lang of [ 'vi', 'en' ] ) {
        const tag = lang + ': ';
        await L.dismissHints( p );
        if ( lang === 'en' ) {
          await L.closeReview( p );
          await L.setLanguage( p, 'en' );
        }
        await p.waitForFunction( () => window.skullApp?.review?.engine?.q?.size && window.skullApp.review.layerNames?.length && ! document.getElementById( 'btn-review' )?.hidden, null, { timeout: 90000 } ).catch( () => {} );
        await p.tap( '#btn-review' ); await p.waitForTimeout( 900 );
        await p.locator( '.dash-nav-btn' ).nth( 1 ).tap(); await p.waitForTimeout( 500 );
        await p.tap( '[data-scope="custom"]' ); await p.waitForTimeout( 700 );
        // every group of the list opened, one after another (each tap draws the list again)
        for ( let i = 0; i < 30 && await p.locator( '.rv-pick-more[aria-expanded="false"]' ).count(); i ++ ) { await p.evaluate( () => document.querySelector( '.rv-pick-more[aria-expanded="false"]' ).click() ); await p.waitForTimeout( 60 ); }
        const list = await p.evaluate( () => {
          const f = window.skullApp.review, e = f.engine;
          const layer = new Map();
          for ( const x of window.skullApp.manifest.parts ) layer.set( x.id.replace( /_[rl]$/, '' ), x.layer || 'bone' );
          const names = Object.fromEntries( [ ...new Set( layer.values() ) ].map( ( l ) => [ l, f.layerLabel( l ) ] ) );
          const wrong = [], rows = new Set(), shown = new Set(), seen = new Set();
          for ( const g of document.querySelectorAll( '#part-pick .rv-pick-items' ) ) {
            let head = null;
            const kinds = new Set(), heads = [];
            for ( const x of g.children ) {
              if ( x.matches( '.rv-layer' ) ) { head = x.innerText.trim(); heads.push( head ); shown.add( head ); continue; }
              const id = x.querySelector( 'input' ).dataset.focus.replace( /^bone:/, '' );
              rows.add( id );
              const l = layer.get( id ) || layer.get( ( e.members.get( id ) || [] )[ 0 ] );
              kinds.add( l ); seen.add( l );
              if ( head && l && names[ l ] !== head ) wrong.push( id + ' under ' + head );
              if ( ! x.innerText.trim() || /_/.test( x.innerText ) ) wrong.push( id + ' reads "' + x.innerText.trim() + '"' );
            }
            // two or more layers in a region: one heading for each; a region of one layer (the nerves) needs none
            if ( heads.length !== ( kinds.size > 1 ? kinds.size : 0 ) ) wrong.push( g.parentNode.dataset.region + ' holds ' + [ ...kinds ].join( ', ' ) + ' under ' + ( heads.join( ', ' ) || 'no heading' ) );
          }
          const soft = e.order.filter( ( k ) => e.items.get( k ).type === 'part' );
          return { wrong, names, shown: [ ...shown ], seen: [ ...seen ], rows: rows.size, soft: soft.length, lost: soft.filter( ( k ) => ! rows.has( k ) ), layers: [ ...new Set( soft.map( ( k ) => layer.get( k ) ) ) ] };
        } );
        t.ok( list.soft > 100 && ! list.lost.length, tag + 'the practice list holds every muscle, ligament and nerve of the view (' + list.soft + ' of ' + list.rows + ' rows)', list.lost.slice( 0, 8 ).join( ', ' ) );
        t.ok( ! list.wrong.length, tag + 'every part stands under the name of its own layer', list.wrong.slice( 0, 6 ).join( ' | ' ) );
        t.ok( [ 'bone', 'muscle', 'ligament', 'nerve' ].every( ( l ) => list.names[ l ] && list.seen.includes( l ) ) && list.shown.length > 1, tag + 'the list has rows of all four layers, under headings where a region mixes them (' + list.shown.join( ', ' ) + ')', JSON.stringify( list ).slice( 0, 400 ) );
        await t.shot( 'reach-list-' + lang, p );
        // the muscle with the most kinds of questions, one of them about the bone it comes from or goes to
        const pick = await p.evaluate( () => {
          const e = window.skullApp.review.engine, by = new Map();
          for ( const q of e.q.values() ) if ( q.template === 'origin' || q.template === 'insertion' ) by.set( q.item, new Set( e.questionsOf( q.item, 'all' ).map( ( x ) => x.kind + x.template ) ).size );
          return [ ...by ].sort( ( a, b ) => b[ 1 ] - a[ 1 ] || ( a[ 0 ] < b[ 0 ] ? -1 : 1 ) )[ 0 ]?.[ 0 ] || null;
        } );
        t.ok( !! pick, tag + 'a muscle has a question about the bone at one of its ends', String( pick ) );
        if ( ! pick ) continue;
        const box = p.locator( `#part-pick input[data-focus="bone:${ pick }"]` );
        await box.scrollIntoViewIfNeeded(); if ( ! await box.isChecked() ) await box.tap(); await p.waitForTimeout( 500 ); // (the pick is kept from one language to the other)
        t.ok( await p.locator( '#part-study' ).isEnabled(), tag + pick + ' ticked: "Study this part" is ready' );
        // every question about it is asked: the round is played with each of them in turn
        const round = await p.evaluate( async ( pick ) => {
          const f = window.skullApp.review, e = f.engine, panel = document.getElementById( 'review-panel' );
          const until = async ( ok, ms = 6000 ) => { const end = performance.now() + ms; while ( ! ok() && performance.now() < end ) await new Promise( ( ok ) => setTimeout( ok, 50 ) ); return !! ok(); };
          const own = new Set( e.partItems( 'bone:' + pick ) );
          const kept = () => [ ...own ].reduce( ( n, k ) => n + f.store.eventsOf()( k ).length, 0 );
          const out = { own: own.size, asked: 0, others: [], said: 0, before: kept(), after: 0, done: false, kinds: [] };
          document.getElementById( 'part-study' ).click();
          await until( () => panel.querySelector( '.rv-q' ) );
          for ( let i = 0; i < 40 && f.seq?.current() && panel.querySelector( '.rv-q' ); i ++ ) {
            const v = f.seq.current(), q = e.question( v.qid ), box = panel.querySelector( '.rv-q' );
            out.asked ++; out.kinds.push( v.kind );
            if ( ! own.has( v.item ) ) out.others.push( v.item );
            const right = ( key ) => e.judge( q, v.kind === 'true_false' ? { pick: key === 'true' } : { pick: key } ).ok;
            const opts = [ ...box.querySelectorAll( '.rv-option' ) ];
            if ( v.kind === 'choose_all' ) { for ( const b of opts ) if ( q.right.includes( b.dataset.key ) ) b.click(); box.querySelector( '.rv-check' ).click(); }
            else if ( opts.length ) opts.find( ( b ) => right( b.dataset.key ) )?.click();
            else ( box.querySelector( '.rv-dunno' ) || box.querySelector( '.rv-show' ) || box.querySelector( '.rv-check' ) )?.click();
            if ( await until( () => box.querySelector( '.rv-verdict' )?.textContent && box.querySelector( '.rv-next' )?.offsetParent ) ) out.said ++;
            await new Promise( ( ok ) => setTimeout( ok, 60 ) );
            box.querySelector( '.rv-next' )?.click();
            await until( () => panel.querySelector( '.rv-q' ) !== box );
          }
          out.done = !! panel.querySelector( '.rv-done' );
          out.after = kept();
          return out;
        }, pick );
        t.ok( round.asked >= round.own && ! round.others.length && round.own > 0, tag + 'studying ' + pick + ' asks about it and its places only (' + round.asked + ' questions, ' + [ ...new Set( round.kinds ) ].join( ', ' ) + ')', JSON.stringify( round ) );
        t.ok( round.said === round.asked && round.done, tag + 'every question is answered and the round comes to its end', JSON.stringify( round ) );
        t.ok( round.after - round.before === round.asked, tag + 'every answer is kept (' + ( round.after - round.before ) + ')', JSON.stringify( round ) );
        // a wrong bone for the muscle's end: what the other bones have to do with it stands under "Why not"
        const why = await p.evaluate( async ( pick ) => {
          const f = window.skullApp.review, e = f.engine, panel = document.getElementById( 'review-panel' );
          const until = async ( ok, ms = 6000 ) => { const end = performance.now() + ms; while ( ! ok() && performance.now() < end ) await new Promise( ( ok ) => setTimeout( ok, 50 ) ); return !! ok(); };
          const q = [ ...e.q.values() ].find( ( x ) => x.item === pick && x.kind === 'mcq' && ( x.template === 'origin' || x.template === 'insertion' ) );
          f.beginExam( 1, null, { only: new Set( [ pick ] ), kind: 'quick', timed: false, label: '' } );
          f.seq = new f.seq.constructor( f.runner, 'study', [ { id: pick, q } ], {} );
          f.showCurrent();
          await until( () => panel.querySelector( '.rv-option' ) );
          const prompt = panel.querySelector( '.rv-prompt' )?.innerText.trim() || '';
          const opts = [ ...panel.querySelectorAll( '.rv-option' ) ];
          opts.find( ( b ) => ! e.judge( q, { pick: b.dataset.key } ).ok )?.click();
          await until( () => panel.querySelector( '.rv-next' )?.offsetParent );
          return { id: q.id, prompt, options: opts.map( ( b ) => b.innerText.trim() ), why: [ ...panel.querySelectorAll( '.rv-fact, .rv-why li' ) ].map( ( x ) => x.innerText.trim() ), right: panel.querySelectorAll( '.rv-option.right' ).length, wrong: panel.querySelectorAll( '.rv-option.wrong' ).length };
        }, pick );
        const VI = /[À-ỹ]/;
        const words = [ why.prompt, ...why.options, ...why.why ];
        t.ok( why.right === 1 && why.wrong === 1 && why.why.length > 0, tag + 'a wrong bone shows the right one and says why ("' + why.prompt + '")', JSON.stringify( why ) );
        t.ok( lang === 'vi' ? VI.test( why.prompt ) && why.why.every( ( x ) => VI.test( x ) ) : words.every( ( x ) => ! VI.test( x ) ), tag + 'all of it in one language', words.join( ' | ' ) );
        await t.shot( 'reach-why-' + lang, p );
        // the progress list on the dashboard has the same headings
        await p.evaluate( () => document.querySelector( '#review-panel .rv-x' )?.click() ); await p.waitForTimeout( 400 );
        await p.tap( '#btn-review' ); await p.waitForTimeout( 900 );
        const tree = await p.evaluate( async () => {
          // (the dashboard draws itself again once the kept answers are written: what was opened before is shut again)
          const end = performance.now() + 12000;
          for ( ;; ) {
            const all = [ ...document.querySelectorAll( '#dash-tree .dash-region' ) ], shut = all.filter( ( d ) => ! d.dataset.filled );
            if ( ( all.length && ! shut.length ) || performance.now() > end ) break;
            for ( const d of shut ) d.open = true;
            await new Promise( ( ok ) => setTimeout( ok, 400 ) );
          }
          return { heads: [ ...new Set( [ ...document.querySelectorAll( '#dash-tree .rv-layer' ) ].map( ( x ) => x.textContent.trim() ) ) ], rows: document.querySelectorAll( '#dash-tree .dash-bone' ).length };
        } );
        t.ok( tree.heads.join() === list.shown.join() && tree.rows >= list.rows, tag + 'the progress list has the same parts under the same headings (' + tree.rows + ' rows, ' + tree.heads.join( ', ' ) + ')' );
        await t.shot( 'reach-progress-' + lang, p );
      }
    },
  },
  {
    // (2026-12-19, person: "Pelvis and thorax shared same muscles ... why aren't we following the textbooks") Every layer
    // region belongs to the one existing region the textbooks teach it with (content/textbook_regions.json), and each
    // region shows only those parts: the trunk muscles had been one set on the spine, the thorax and the pelvis alike.
    id: 'textbook', title: 'Each region shows only the layers the textbook teaches with it (no shared muscle sets)', orientations: [ 'portrait' ],
    async run( t ) {
      const repo = path.resolve( path.dirname( fileURLToPath( import.meta.url ) ), '..', '..' );
      const tool = path.join( repo, 'tools', 'regions', 'check.mjs' );
      const r = spawnSync( process.execPath, [ tool ], { encoding: 'utf8' } );
      const lines = ( r.stdout || '' ).trim().split( '\n' );
      t.ok( r.status === 0, 'data: registry, models and parts trees match the textbook list (tools/regions/check.mjs)', lines.slice( 0, 12 ).join( ' | ' ) );
      const book = JSON.parse( fs.readFileSync( path.join( repo, 'content', 'textbook_regions.json' ), 'utf8' ) ).members;
      const base = ( id ) => ( /_[rl]$/.test( id ) ? id.slice( 0, -2 ) : id );
      const shown = {};
      for ( const region of [ 'skull', 'vertebral_column', 'thorax', 'pelvis' ] ) {
        const want = new Set( Object.values( book ).filter( ( m ) => m.region === region && m.layer === 'muscle' ).flatMap( ( m ) => m.parts ) );
        const { ctx, page: p } = await t.open( '?section=mix-' + region + '--bone-muscle' );
        const got = await p.evaluate( () => [ ...window.skullApp.viewer.parts.values() ].filter( ( x ) => x.def.layer === 'muscle' && x.mesh && ! x.missing ).map( ( x ) => x.def.id ) );
        const set = new Set( got.map( base ) );
        const extra = [ ...set ].filter( ( x ) => ! want.has( x ) ), missing = [ ...want ].filter( ( x ) => ! set.has( x ) );
        t.ok( ! extra.length && ! missing.length && want.size > 0, region + ': its muscles are exactly the textbook ones (' + want.size + ')', JSON.stringify( { extra: extra.slice( 0, 8 ), missing: missing.slice( 0, 8 ) } ) );
        if ( region === 'thorax' || region === 'pelvis' ) await t.shot( 'textbook-' + region + '-muscles', p );
        shown[ region ] = set;
        await ctx.close();
      }
      // (2026-12-21) every part's group (its card's "Nhóm") in the whole-body view is its own region's name for its class:
      // the larynx cartilages' "bone" = "Sụn" had made the femur "Nhóm: Sụn"
      {
        const html = fs.readFileSync( path.join( repo, 'index.html' ), 'utf8' );
        const reg = JSON.parse( html.match( /var REG = (\{.*?\}); \/\/ registry/ )[ 1 ] );
        const own = {};
        for ( const r of reg.regions ) {
          if ( r.members || r.group === 'tissue' ) continue;
          const f = path.join( repo, r.manifest || ( r.id === 'skull' ? 'models/manifest.json' : `models/${ r.id }/manifest.json` ) );
          if ( ! fs.existsSync( f ) ) continue;
          const m = JSON.parse( fs.readFileSync( f, 'utf8' ) );
          for ( const x of m.parts ) if ( ! own[ x.id ] ) own[ x.id ] = m.classes?.[ x.class ]?.vi;
        }
        const { ctx, page: p } = await t.open( '?section=mix-skull-vertebral_column-pelvis-thorax-upper_limb-lower_limb--bone-muscle-ligament-nerve' );
        const got = await p.evaluate( () => window.skullApp.manifest.parts.map( ( x ) => [ x.id, window.skullApp.manifest.classes?.[ x.class ]?.vi ] ) );
        const wrong = got.filter( ( [ id, vi ] ) => own[ id ] && own[ id ] !== vi ).map( ( [ id, vi ] ) => id + ': ' + vi + ' (should be ' + own[ id ] + ')' );
        t.ok( got.length > 500 && ! wrong.length, 'whole body: every part\'s group is its own region\'s (' + got.length + ' parts)', wrong.slice( 0, 8 ).join( '; ' ) );
        await L.dismissHints( p );
        await p.evaluate( () => window.skullApp.pickFromList( 'femur_r' ) ); await p.waitForTimeout( 2000 );
        // (the redesign: place, kind and side are one line under the name, without the word "Nhóm")
        const card = await p.evaluate( () => ( document.querySelector( '#card-place' )?.innerText || '' ).replace( /\s+/g, ' ' ).trim() );
        t.ok( /(^| )Xương( |$)/.test( card ) && ! /Sụn/.test( card ), 'whole body: the femur card says that it is a bone (Xương)', card );
        await t.shot( 'textbook-whole-body-femur-group', p );
        await ctx.close();
      }
      const both = [ ...shown.thorax ].filter( ( x ) => shown.pelvis.has( x ) || shown.vertebral_column.has( x ) );
      t.ok( ! both.length, 'no muscle shown by the thorax and by the pelvis or the spine', both.slice( 0, 8 ).join( ', ' ) );
    },
  },
  {
    // the person (2026-12-17/18): "not all titles and headers and text follow proper capitalization" and
    // "newly added stuff have bad naming like show_all". Every name, title, button and text in sentence case
    // in both languages, and no code ids or keys anywhere on screen. Content rules: tools/caps/check.mjs
    // (run here too when the repository is at hand); screen rules: L.textProblems. Every layer is turned on
    // so the newest layers (muscles, ligaments, nerves, cartilages) are walked: the parts list, a card of
    // each kind with every tab, the Display menu, the region picker, the review dashboard and a question.
    id: 'names', title: 'Capitalization and real names: sentence case everywhere, no raw ids or keys', orientations: [ 'portrait' ],
    async run( t ) {
      const repo = path.resolve( path.dirname( fileURLToPath( import.meta.url ) ), '..', '..' );
      const tool = path.join( repo, 'tools', 'caps', 'check.mjs' );
      if ( fs.existsSync( tool ) ) {
        const r = spawnSync( process.execPath, [ tool ], { encoding: 'utf8' } );
        const lines = ( r.stdout || '' ).trim().split( '\n' );
        t.ok( r.status === 0, 'content: every name, label and sentence in sentence case (tools/caps/check.mjs)', lines.slice( 0, 12 ).join( ' | ' ) );
      }
      // the person (2026-12-28): "do a grammar fix for the vietnamese language. My friend used it and the grammar
      // and language sucks", "Same for the English". The wording rules of both languages: tools/wording/README.md
      const wording = path.join( repo, 'tools', 'wording', 'check.mjs' );
      if ( fs.existsSync( wording ) ) {
        const r = spawnSync( process.execPath, [ wording ], { encoding: 'utf8' } );
        const lines = ( r.stdout || '' ).trim().split( '\n' );
        t.ok( r.status === 0, 'content: every sentence follows the wording rules of its language, and no old wording is back (tools/wording/check.mjs)', lines.slice( 0, 8 ).join( ' | ' ) );
      }
      // "Any new material should go through the english and Vietnamese wording and grammar pass" (the person, 2026-12-28)
      const pass = path.join( repo, 'tools', 'wording', 'pass.mjs' );
      if ( fs.existsSync( pass ) ) {
        const r = spawnSync( process.execPath, [ pass ], { encoding: 'utf8' } );
        const lines = ( r.stdout || '' ).trim().split( '\n' );
        t.ok( r.status === 0, 'content: every sentence, question, name and button has been read in both languages (tools/wording/pass.mjs; the steps for a new text: tools/wording/README.md)', lines.slice( - 1 ).concat( lines.slice( 0, 9 ) ).join( ' | ' ) );
      }
      const pf = [ path.join( repo, 'tools', 'caps', 'proper_words.json' ) ].find( ( f ) => fs.existsSync( f ) );
      const proper = pf ? JSON.parse( fs.readFileSync( pf, 'utf8' ) ).words : [];
      for ( const [ sec, lang ] of [ [ 'mix-upper_limb--bone-muscle-ligament-nerve', 'vi' ], [ 'mix-upper_limb--bone-muscle-ligament-nerve', 'en' ], [ 'mix-skull--bone-muscle-ligament-nerve', 'vi' ], [ 'mix-skull--bone-muscle-ligament-nerve', 'en' ] ] ) {
        const { ctx, page: p } = await t.open( '?section=' + sec + '&lang=' + lang );
        await L.dismissHints( p );
        const found = { raw: new Set(), lower: new Set(), title: new Set(), key: new Set() };
        const scan = async ( where ) => { const r = await L.textProblems( p, proper ); for ( const k of Object.keys( found ) ) for ( const x of r[ k ] ) found[ k ].add( where + ': ' + x ); };
        await scan( 'main' );
        await p.evaluate( () => window.skullApp.setPartsOpen( true ) ); await p.waitForTimeout( 700 );
        for ( let k = 0; k < 3; k ++ ) { await p.evaluate( () => document.querySelectorAll( '#parts-tree [aria-expanded="false"]' ).forEach( ( b ) => b.click() ) ); await p.waitForTimeout( 300 ); }
        await scan( 'parts list' );
        if ( lang === 'vi' && /upper_limb--bone/.test( sec ) ) await t.shot( 'names-parts-list-' + lang, p );
        // one part of each kind: a bone, a muscle, a ligament, a nerve, a cartilage, a group
        const picks = await p.evaluate( () => { const seen = {}, out = []; for ( const r of document.querySelectorAll( '#parts-tree .tr-part' ) ) { const id = r.dataset.id, k = id.includes( '.' ) ? id.split( '.' )[ 0 ] : 'bone'; if ( ! seen[ k ] ) { seen[ k ] = 1; out.push( id ); } } return out.slice( 0, 6 ); } );
        await p.evaluate( () => window.skullApp.setPartsOpen( false ) );
        for ( const id of picks ) {
          await p.evaluate( ( x ) => window.skullApp.pickFromList( x ), id ); await p.waitForTimeout( 1200 );
          for ( const tab of await L.cardTabs( p ) ) { await L.openCardTab( p, tab.id, 450 ).catch( () => {} ); await scan( 'card ' + id + ', ' + tab.name ); }
        }
        await p.tap( '#card-close' ).catch( () => {} ); await p.waitForTimeout( 400 );
        await p.tap( '#btn-display' ).catch( () => {} ); await p.waitForTimeout( 500 ); await scan( 'display menu' ); await p.keyboard.press( 'Escape' ); await p.waitForTimeout( 300 );
        await L.openRegions( p ).catch( () => {} ); await scan( 'region picker' );
        await p.evaluate( () => document.querySelectorAll( '.picker-x' ).forEach( ( b ) => b.offsetParent && b.click() ) ); await p.waitForTimeout( 400 );
        if ( await p.locator( '#btn-review' ).isVisible().catch( () => false ) ) {
          await p.tap( '#btn-review' ); await p.waitForTimeout( 1200 ); await scan( 'review' );
          // a multiple choice question, answered: its option buttons and the answer lines
          const asked = await p.evaluate( async () => { const f = window.skullApp?.review; if ( ! f?.beginQuiz ) return false; const k = f.saved.kinds; f.saved.kinds = [ 'mcq', 'name_it' ]; f.saved.scope = 'section'; f.beginQuiz( 'quick' ); f.saved.kinds = k; await new Promise( ( r ) => setTimeout( r, 1500 ) ); return !! document.querySelector( '#review-panel .rv-option' ); } ).catch( () => false );
          if ( asked ) {
            await scan( 'question' );
            await p.evaluate( () => { const o = document.querySelectorAll( '#review-panel .rv-option' ); ( o[ 1 ] || o[ 0 ] )?.click(); } ); await p.waitForTimeout( 800 );
            await scan( 'answered question' );
            // a "why" line under the answer stands alone: it starts with a capital
            const why = await p.evaluate( () => [ ...document.querySelectorAll( '#review-panel .rv-fact, #review-panel .rv-answer' ) ].map( ( e ) => e.innerText.trim() ).filter( ( x ) => /^\p{Ll}/u.test( x ) ) );
            for ( const w of why ) found.lower.add( 'answer line: ' + w.slice( 0, 60 ) );
            if ( lang === 'vi' && /skull--bone/.test( sec ) ) await t.shot( 'names-question-' + lang, p );
          }
        }
        const tag = sec.replace( /^mix-|--.*$/g, '' ) + ' ' + lang;
        t.ok( ! found.raw.size, tag + ': no code ids or keys on screen', [ ...found.raw ].slice( 0, 10 ).join( ' | ' ) );
        t.ok( ! found.key.size, tag + ': every text key has its text', [ ...found.key ].slice( 0, 10 ).join( ' | ' ) );
        t.ok( ! found.lower.size, tag + ': every standalone name, title and button starts with a capital', [ ...found.lower ].slice( 0, 10 ).join( ' | ' ) );
        t.ok( ! found.title.size, tag + ': no Title Case or stray capitals in labels', [ ...found.title ].slice( 0, 10 ).join( ' | ' ) );
        await ctx.close();
      }
    },
  },
  {
    // The rows of the Relations tab (coordinator, 2026-12-22: "Add a check that no Relations row says 'not in 3D'
    // for a part the app has"). First the data of every pack (tools/relations/check.mjs), then one tap on each
    // kind of arrow: to a part of the model, to a place painted on it, to a whole of another view, to a part of a
    // layer that is off, to a part of a region that is not loaded.
    id: 'relations', title: 'Relations tab: every row opens the part it names, none says "not in 3D" for a part the app has', orientations: [ 'portrait' ],
    query: '?section=lower_limb&lang=vi&select=femur_r&tab=relations',
    async run( t ) {
      const repo = path.resolve( path.dirname( fileURLToPath( import.meta.url ) ), '..', '..' );
      const r = spawnSync( process.execPath, [ path.join( repo, 'tools', 'relations', 'check.mjs' ) ], { encoding: 'utf8' } );
      t.ok( r.status === 0, 'data: every row of every pack is listed, under its heading, once, and leads to what it names when the app has it (tools/relations/check.mjs)',
        ( r.stdout || r.stderr || '' ).trim().split( '\n' ).slice( 0, 10 ).join( ' | ' ) );
      const tab = '#card-panel-relations';
      // (an arrow or "Chưa có 3D" is drawn once the list of what the page has not loaded is read)
      const ready = ( p ) => p.waitForFunction( () => { const f = window.skullApp?.relations; return !! f && !! document.querySelector( '#card-panel-relations .rel-grp' ) && f.host.findUnloaded( 'femur', null ) !== undefined; }, null, { timeout: 60000 } );
      const open = async ( p, group ) => {
        const head = p.locator( `${ tab } .rel-grp[data-group="${ group }"] .rel-grp-head` );
        if ( await head.getAttribute( 'aria-expanded' ) !== 'true' ) { await head.tap(); await p.waitForTimeout( 400 ); }
        return p.evaluate( () => [ ...document.querySelectorAll( '#card-panel-relations .rel-row' ) ].map( ( row ) => ( { other: row.dataset.other, name: row.querySelector( '.rel-row-name' )?.textContent.trim() || '',
          go: !! row.querySelector( '.rel-go' ), no3d: !! row.querySelector( '.rel-no3d' ), ...row.querySelector( '.rel-go' )?.dataset } ) ) );
      };
      const go = ( p, other ) => p.locator( `${ tab } .rel-row[data-other="${ other }"] .rel-go` ).first().tap();
      const groups = ( p ) => p.evaluate( () => [ ...document.querySelectorAll( '#card-panel-relations .rel-grp' ) ].map( ( box ) => ( { id: box.dataset.group, name: box.querySelector( '.rel-grp-name' ).textContent.trim(), rows: ! box.classList.contains( 'empty' ) } ) ) );
      const state = ( p ) => p.evaluate( () => { const a = window.skullApp, v = a.viewer, back = document.getElementById( 'card-back' );
        return { section: a.section.id, selected: v.selected || null, tab: a.sectionCard?.active || null, open: a.relations.current || null, whole: a.sectionCard?.group || null, place: a.landmarks?.active || null,
          lit: v._tints ? [ ...v._tints.keys() ].sort() : [], back: !! back && ! back.hidden && back.getBoundingClientRect().height >= 40, off: [ ...v.layerOff ],
          title: document.querySelector( '#card' )?.innerText.trim().split( '\n' )[ 0 ] || '' }; } );
      const until = ( p, fn, arg ) => p.waitForFunction( fn, arg, { timeout: 30000 } ).catch( () => {} );
      // what of these the card shows: its middle is not scrolled out, nor under the card's top rows
      const inSight = ( p, list ) => p.evaluate( ( list ) => list.map( ( sel ) => { const e = document.querySelector( sel ), r = e?.getBoundingClientRect(), top = r?.height ? document.elementFromPoint( r.left + Math.min( 20, r.width / 2 ), r.top + r.height / 2 ) : null; return !! top && ( e === top || e.contains( top ) ); } ), list );
      const away = async ( p, other ) => {
        await Promise.all( [ p.waitForNavigation( { timeout: 60000 } ).catch( () => {} ), go( p, other ) ] );
        await L.waitReady( p );
        await until( p, () => !! window.skullApp?.relations );
      };

      const bones = async () => {
        // 1. the femur, only the leg's bones loaded: a row for every muscle, ligament and bone, each with its arrow
        const p = t.page;
        await L.dismissHints( p );
        await ready( p );
        await p.locator( '#rel-depth [data-depth="all"]' ).tap();
        const bare = [];
        let seen = 0;
        for ( const group of ( await groups( p ) ).filter( ( g ) => g.rows && g.id !== 'clinical' ) ) {
          for ( const row of await open( p, group.id ) ) { seen ++; if ( ! row.go || row.no3d ) bare.push( group.id + ' ' + row.other ); }
        }
        t.ok( seen > 25 && ! bare.length, 'femur, only bones loaded: every row leads to its part, also to muscles and ligaments that are not in the view', JSON.stringify( { seen, bare } ) );
        const empty = ( await groups( p ) ).filter( ( g ) => ! g.rows ).map( ( g ) => g.name );
        t.ok( ! empty.length, 'no heading says "coming later" in the leg, which has every layer', empty.join( ', ' ) );
        await t.shot( 'relations-femur' );
        // 2. to another bone of the model, and back
        await open( p, 'joints' );
        await go( p, 'joint.hip' );
        await until( p, () => window.skullApp.viewer.selected === 'hip_bone_r' );
        const hip = await state( p );
        t.ok( hip.selected === 'hip_bone_r' && hip.tab === 'relations' && hip.back, 'the hip joint\'s row goes to the hip bone, with a way back', JSON.stringify( hip ) );
        await p.locator( '#card-back' ).tap();
        await until( p, () => window.skullApp.viewer.selected === 'femur_r' );
        const femur = await state( p );
        t.ok( femur.selected === 'femur_r' && femur.tab === 'relations' && femur.open === 'joints' && ! femur.back, 'back: the femur, its Relations tab and its open group', JSON.stringify( femur ) );
        // 3. to a space painted on the bone, and back
        await open( p, 'spaces' );
        const scroll = () => p.evaluate( async () => ( await import( './js/ui.js' ) ).cardScroll() ), arrow = p.locator( `${ tab } .rel-row[data-other="space.popliteal_fossa"] .rel-go` ).first();
        await arrow.scrollIntoViewIfNeeded(); await p.waitForTimeout( 300 );
        const from = await scroll();
        await go( p, 'space.popliteal_fossa' );
        await until( p, () => !! window.skullApp.landmarks?.active );
        const fossa = await state( p );
        t.ok( String( fossa.place ).startsWith( 'space.popliteal_fossa' ) && fossa.tab === 'landmarks' && fossa.back, 'the popliteal fossa\'s row opens the fossa where it is painted', JSON.stringify( fossa ) );
        const top = await inSight( p, [ '#card-back', '#card .card-head h2', '#card-panel-landmarks .landmark-title' ] );
        t.ok( top.every( Boolean ), 'its card starts at the top: the way back, the bone and the fossa are in sight', JSON.stringify( top ) );
        await t.shot( 'relations-popliteal-fossa' );
        await p.locator( '#card-back' ).tap();
        await until( p, () => ! window.skullApp.landmarks?.active );
        const again = await state( p );
        // (its row in sight and the card scrolled as she left it, whatever stands above the row)
        const row = await inSight( p, [ `${ tab } .rel-row[data-other="space.popliteal_fossa"] .rel-go` ] ), to = await scroll();
        t.ok( again.selected === 'femur_r' && again.tab === 'relations' && again.open === 'spaces' && ! again.place && row.every( Boolean ) && to.every( ( y, i ) => Math.abs( y - from[ i ] ) <= 2 ), 'back from the fossa: the femur\'s Relations tab again, scrolled to where it was', JSON.stringify( { ...again, row, from, to } ) );
        // 4. to a whole of a layer that is not loaded: the iliopsoas is two muscles, both lit
        await open( p, 'muscles' );
        await away( p, 'muscle.iliopsoas' );
        await until( p, () => ( window.skullApp.viewer._tints?.size || 0 ) > 0 );
        const psoas = await state( p );
        t.ok( psoas.section === 'leg_muscles_view' && psoas.whole === 'm_iliopsoas' && ! psoas.selected && psoas.lit.join() === 'muscle.iliacus_r,muscle.psoas_major_r' && psoas.title === 'Cơ thắt lưng chậu',
          'the iliopsoas\' row opens the leg with its muscles: the card of the whole, both its muscles lit', JSON.stringify( psoas ) );
        await t.shot( 'relations-iliopsoas' );
        t.ok( ! p.problems.length, 'no errors on the way', p.problems.slice( 0, 6 ).join( ' | ' ) );
      };

      // 5. an artery, the muscles loaded but switched off: they are "supplied", not "attached", and the tap turns them on
      const artery = async () => {
        const { ctx, page: q } = await t.open( '?section=mix-lower_limb--bone-muscle-vessel&lang=vi&off=muscle&select=artery.superior_gluteal_r&tab=relations' );
        await L.dismissHints( q );
        await ready( q );
        const heads = await groups( q ), said = heads.find( ( g ) => g.id === 'muscles' );
        t.ok( said?.name === 'Cơ được cấp máu' && ! heads.some( ( g ) => g.id === 'attachments' ), 'an artery\'s muscles stand under "Cơ được cấp máu"; it has no "Chỗ bám"', JSON.stringify( heads ) );
        const rows = await open( q, 'muscles' ), was = await state( q );
        t.ok( rows.length > 1 && rows.every( ( row ) => row.go && ! row.no3d ) && was.off.includes( 'muscle' ), 'the muscles are off, and every one has its arrow', JSON.stringify( { rows, off: was.off } ) );
        await go( q, 'muscle.gluteus_maximus' );
        await until( q, () => window.skullApp.viewer.selected === 'muscle.gluteus_maximus_r' );
        const on = await state( q );
        t.ok( on.selected === 'muscle.gluteus_maximus_r' && ! on.off.includes( 'muscle' ) && on.back, 'a tap turns the muscles on and selects the gluteus maximus', JSON.stringify( on ) );
        await t.shot( 'relations-layer-on', q );
        // (its nerve is said by the nerves' pack, its origins on the sacrum and the coccyx by the pelvis's: listed all the
        // same, and at once: a muscle's own attachments are Core on its card, though they are extra rows on the bones')
        const lacks = [], core = await q.locator( '#rel-depth [data-depth="core"]' ).getAttribute( 'aria-pressed' );
        for ( const [ group, ids ] of [ [ 'nerves', [ 'nerve.inferior_gluteal' ] ], [ 'attachments', [ 'sacrum', 'coccyx', 'femur.gluteal_tuberosity' ] ] ] ) {
          const list = await open( q, group );
          for ( const id of ids ) if ( ! list.some( ( row ) => row.other === id && row.go && row.name ) ) lacks.push( group + ' ' + id );
        }
        t.ok( ! lacks.length && core === 'true', 'the gluteus maximus lists its nerve, though the nerves are not in the view, and its origins on bones of another region, all before "Đầy đủ" is asked for', JSON.stringify( { core, lacks } ) );
        t.ok( ! q.problems.length, 'no errors on the artery\'s page', q.problems.slice( 0, 6 ).join( ' | ' ) );
        await ctx.close();
      };
      // 6. a muscle of the neck: its origins are bones of other regions, listed as its attachments all the same
      const neck = async () => {
        const { ctx, page: q } = await t.open( '?section=mix-skull--bone-muscle&lang=vi&select=muscle.sternocleidomastoid_r&tab=relations' );
        await L.dismissHints( q );
        await ready( q );
        const rows = await open( q, 'attachments' );
        t.ok( [ 'manubrium', 'clavicle', 'temporal_bone.mastoid_process', 'occipital_bone.superior_nuchal_line' ].every( ( id ) => rows.some( ( row ) => row.other === id && row.go && row.name ) ) && ! rows.some( ( row ) => row.no3d ),
          'the sternocleidomastoid: both origins and both insertions stand under "Chỗ bám", each with its arrow', JSON.stringify( rows ) );
        await t.shot( 'relations-sternocleidomastoid', q );
        await away( q, 'manubrium' );
        await until( q, () => window.skullApp.viewer.selected === 'manubrium' );
        const chest = await state( q );
        t.ok( chest.section === 'thorax' && chest.selected === 'manubrium', 'the manubrium\'s row opens the rib cage with the manubrium selected', JSON.stringify( chest ) );
        await L.openCardTab( q, 'relations' );
        await ready( q );
        const muscles = ( await groups( q ) ).some( ( g ) => g.id === 'muscles' && g.rows ) ? await open( q, 'muscles' ) : [];
        t.ok( muscles.some( ( row ) => row.other === 'muscle.sternocleidomastoid' && row.go && row.name ), 'the manubrium, only the rib cage loaded, lists the sternocleidomastoid too', JSON.stringify( muscles ) );
        t.ok( ! q.problems.length, 'no errors on the muscle\'s page', q.problems.slice( 0, 6 ).join( ' | ' ) );
        await ctx.close();
      };
      // (each in a page of its own, side by side: one after the other they take three minutes)
      const broken = ( await Promise.allSettled( [ bones(), artery(), neck() ] ) ).find( ( r ) => r.status === 'rejected' );
      if ( broken ) throw broken.reason;
    },
  },
  {
    // The part search (person, 2026-12-22: "I want to be able to search for acl without having to type everything
    // out"). The matching and the short forms on the content files: tools/search/check.mjs. On the page: "acl"
    // typed while only the leg's bones are shown offers the ligament under "in other layers" with its name in the
    // page language alone; a tap opens the view with the ligaments, the ligament selected; there "pcl" and "dcct"
    // each show the one ligament; from another region it stands under "in other regions"; a short form that is
    // no first letters ("tmj") finds its joint. A short form that is also the first letters of a Vietnamese name
    // ("mcl": mấu chuyển lớn, mào củ lớn) finds both on the Vietnamese page, the ligament first (coordinator,
    // 2026-12-22): before the parts list when it is in a layer or region that is off, as the list's first row
    // when the view holds it; a tap on it there opens it too.
    id: 'search', title: 'Part search: short names (acl, dcct, tmj) find the part, also in layers and regions that are off', query: '?section=lower_limb&lang=vi',
    async run( t ) {
      const repo = path.resolve( path.dirname( fileURLToPath( import.meta.url ) ), '..', '..' );
      const tool = path.join( repo, 'tools', 'search', 'check.mjs' );
      const r = spawnSync( process.execPath, [ tool ], { encoding: 'utf8' } );
      t.ok( r.status === 0, 'data: short forms sourced, the texts find their parts, nothing found before is lost (tools/search/check.mjs)', ( r.stdout || r.stderr || '' ).trim().split( '\n' ).slice( 0, 10 ).join( ' | ' ) );
      const names = JSON.parse( fs.readFileSync( path.join( repo, 'content', 'index.json' ), 'utf8' ) ).entities;
      const cap = ( s ) => s.charAt( 0 ).toUpperCase() + s.slice( 1 );
      const ACL = 'lig.anterior_cruciate', PCL = 'lig.posterior_cruciate';
      const MCL = 'lig.tibial_collateral', TROCH = 'femur.greater_trochanter', CREST = 'humerus.crest_of_greater_tubercle';   // "mcl", mấu chuyển lớn, mào củ lớn
      const type = async ( p, text ) => {
        if ( ! await L.visible( p, '#parts-search' ) ) { await p.evaluate( () => window.skullApp.setPartsOpen( true ) ); await p.waitForTimeout( 700 ); }
        await p.fill( '#parts-search', text );
        await p.waitForTimeout( 600 );
      };
      // what the lists show: the tree's part rows (with where each stands on the screen) and landmark rows, the
      // hits outside the view under their headings (box: parts-first = before the tree, parts-other = under it)
      const shown = ( p ) => p.evaluate( () => {
        const seen = ( e ) => e.getClientRects().length > 0;
        const top = ( e ) => Math.round( e.getBoundingClientRect().top );
        const hits = [];
        let head = '';
        for ( const e of document.querySelectorAll( '#parts-drawer .other-head, #parts-drawer .other-hit' ) ) {
          if ( e.classList.contains( 'other-head' ) ) { head = e.textContent; continue; }
          hits.push( { id: e.dataset.id, head, layer: e.dataset.layer || '', name: e.querySelector( '.other-name' ).textContent, where: e.querySelector( '.other-where' ).textContent,
            h: Math.round( e.getBoundingClientRect().height ), box: e.parentNode.id, y: top( e ) } );
        }
        const rows = [ ...document.querySelectorAll( '#parts-tree .tr-part' ) ].filter( seen );
        return { rows: rows.map( ( e ) => e.querySelector( '.nm' ).textContent ), rowsY: rows.map( top ),
          marks: [ ...document.querySelectorAll( '#parts-tree .tr-landmark' ) ].filter( seen ).map( ( e ) => e.textContent.trim() ),
          hits, none: seen( document.getElementById( 'parts-none' ) ), scroll: document.getElementById( 'parts-tree' ).scrollTop };
      } );
      const hitOf = async ( p, id ) => {
        await p.waitForFunction( ( x ) => !! document.querySelector( '#parts-drawer .other-hit[data-id="' + x + '"]' ), id, { timeout: 20000 } ).catch( () => {} );
        return ( await shown( p ) ).hits.find( ( h ) => h.id === id );
      };
      // the boxes of the parts list, top to bottom
      const boxes = ( p ) => p.evaluate( () => [ ...document.querySelectorAll( '#parts-tree > .tg' ) ].map( ( e ) => e.dataset.gid ) );
      const marked = ( s ) => /[\u0300-\u036f]|[đĐ]/.test( s.normalize( 'NFD' ) );

      // 1. only the leg's bones are shown: the ligament is offered under "in other layers", in Vietnamese alone
      const p = t.page;
      await L.dismissHints( p );
      await type( p, 'acl' );
      const near = await hitOf( p, ACL ), s1 = await shown( p );
      t.ok( !! near && near.head === 'Ở lớp khác' && near.layer === 'ligament', 'leg bones, "acl": the anterior cruciate ligament is offered under "Ở lớp khác"', JSON.stringify( s1 ) );
      t.ok( !! near && near.name === cap( names[ ACL ].vi ) && near.where === 'Dây chằng' && ! s1.hits.some( ( h ) => h.name === cap( names[ h.id ]?.en || '' ) ),
        'its row: the Vietnamese name alone and the layer it is in', JSON.stringify( near ) );
      t.ok( s1.hits.every( ( h ) => h.h >= 44 ) && ! s1.none, 'hits are 44 px rows or taller; no "nothing found" beside them', JSON.stringify( s1.hits.map( ( h ) => h.h ) ) );
      await t.shot( 'search-acl-leg-bones' );
      // 1b. "mcl" is the tibial collateral ligament and the first letters of mấu chuyển lớn: both are found; the
      // ligament (in a layer that is off) stands before the parts list, the femur's landmark in it, and mào củ
      // lớn of the arm under it
      await type( p, 'mcl' );
      const lead = await hitOf( p, MCL ), m1 = await shown( p ), crest = m1.hits.find( ( h ) => h.id === CREST );
      t.ok( !! lead && lead.box === 'parts-first' && lead.head === 'Ở lớp khác' && lead.name === cap( names[ MCL ].vi ) && lead.y < m1.rowsY[ 0 ],
        'leg bones, "mcl": the tibial collateral ligament comes first, before the parts list', JSON.stringify( m1 ) );
      t.ok( m1.rows.length === 1 && m1.rows[ 0 ] === cap( names.femur.vi ) && m1.marks.includes( names[ TROCH ].vi ),
        '"mcl": the parts list still shows mấu chuyển lớn of the femur', JSON.stringify( { rows: m1.rows, marks: m1.marks } ) );
      t.ok( !! crest && crest.box === 'parts-other' && crest.head === 'Ở vùng khác' && crest.y > m1.rowsY[ 0 ] && ! m1.none,
        '"mcl": mào củ lớn of the arm is listed under the parts list', JSON.stringify( m1.hits ) );
      await t.shot( 'search-mcl-leg-bones' );
      // (a bone is hidden first: adding a layer keeps the model as it stands, person 2026-12-19)
      await p.evaluate( () => window.skullApp.viewer.hide( 'fibula_r' ) );
      await type( p, 'acl' );
      await hitOf( p, ACL );
      // 2. a tap opens the view with the ligaments, the ligament selected
      if ( near ) {
        await Promise.all( [ p.waitForNavigation( { timeout: 60000 } ).catch( () => {} ), p.locator( '#parts-other .other-hit[data-id="' + ACL + '"]' ).tap() ] );
        await L.waitReady( p );
        await p.waitForFunction( () => !! window.skullApp?.viewer?.selected, null, { timeout: 30000 } ).catch( () => {} );
        const st = await p.evaluate( () => ( { section: window.skullApp?.section?.id, selected: window.skullApp?.viewer?.selected || null, card: document.querySelector( '#card' )?.innerText.trim().split( '\n' )[ 0 ] || '',
          hidden: [ ...( window.skullApp?.viewer?.parts || [] ) ].filter( ( [ , q ] ) => q.hidden && ! q.aux ).map( ( [ k ] ) => k ) } ) );
        t.ok( st.section === 'mix-lower_limb--bone-ligament' && String( st.selected ).startsWith( ACL ) && st.card === cap( names[ ACL ].vi ),
          'a tap on it opens the leg with its ligaments, the ligament selected and its card open', JSON.stringify( st ) );
        t.ok( st.hidden.join() === 'fibula_r', 'the bone hidden before the tap (the fibula) is still hidden, and nothing else is', JSON.stringify( st.hidden ) );
        // 3. the ligaments are in the view: found in the parts list itself, one row each
        await type( p, 'acl' );
        const a = await shown( p );
        t.ok( a.rows.length === 1 && a.rows[ 0 ] === cap( names[ ACL ].vi ) && ! a.hits.some( ( h ) => h.id === ACL ), 'with the ligaments shown, "acl": its one row in the parts list, not offered again below', JSON.stringify( a ) );
        await t.shot( 'search-acl-leg-ligaments' );
        await type( p, 'pcl' );
        const b = await shown( p );
        t.ok( b.rows.length === 1 && b.rows[ 0 ] === cap( names[ PCL ].vi ), '"pcl": the posterior cruciate ligament alone (not every plantar c… ligament)', JSON.stringify( b.rows ) );
        await type( p, 'dcct' );
        const c = await shown( p );
        t.ok( c.rows.length === 1 && c.rows[ 0 ] === cap( names[ ACL ].vi ), '"dcct" (dây chằng chéo trước): the anterior cruciate ligament alone', JSON.stringify( c.rows ) );
        // "mcl" with the ligament in the view: its row first in the parts list, the femur with mấu chuyển lớn
        // after it; typed with the list scrolled down, what it finds still shows from its first row; the list
        // is back in its own order when the search is cleared
        await type( p, '' );
        const built = await boxes( p );
        const down = await p.evaluate( () => { const e = document.getElementById( 'parts-tree' ); e.scrollTop = e.scrollHeight; return e.scrollTop; } );
        await type( p, 'mcl' );
        const m = await shown( p ), led = await boxes( p );
        t.ok( m.rows.length === 2 && m.rows[ 0 ] === cap( names[ MCL ].vi ) && m.rows[ 1 ] === cap( names.femur.vi ) && m.rowsY[ 0 ] < m.rowsY[ 1 ] && m.marks.includes( names[ TROCH ].vi )
          && ! m.hits.some( ( h ) => h.box === 'parts-first' ),
          'with the ligaments shown, "mcl": the tibial collateral ligament is the first row, the femur with mấu chuyển lớn follows', JSON.stringify( m ) );
        t.ok( down > 0 && m.scroll === 0, 'typed with the parts list scrolled down: what is found shows from its first row', JSON.stringify( { down, scroll: m.scroll } ) );
        await t.shot( 'search-mcl-leg-ligaments' );
        await type( p, '' );
        const back = await boxes( p );
        t.ok( built.length > 1 && back.join() === built.join() && led.join() !== built.join(), 'the search cleared: the parts list is in its own order again', JSON.stringify( { built, led, back } ) );
        await type( p, 'zzqxw' );
        await p.waitForTimeout( 600 );
        const z = await shown( p );
        t.ok( ! z.rows.length && ! z.hits.length && z.none, 'a text that fits nothing: "nothing found"', JSON.stringify( z ) );
      }
      if ( t.orient !== 'portrait' ) return;
      // 4. from another region, in English: under "In other regions" with its region and layer; no Vietnamese
      {
        const { ctx, page: q } = await t.open( '?section=skull&lang=en' );
        await L.dismissHints( q );
        await type( q, 'acl' );
        const far = await hitOf( q, ACL ), s = await shown( q );
        t.ok( !! far && far.head === 'In other regions' && far.name === cap( names[ ACL ].en ) && far.where === 'Lower limb · ligaments', 'skull, English, "acl": under "In other regions" with its region and layer', JSON.stringify( s ) );
        t.ok( ! s.hits.some( ( h ) => marked( h.name + h.where + h.head ) ), 'English page: no Vietnamese in the hits', JSON.stringify( s.hits ) );
        await t.shot( 'search-acl-skull-en', q );
        // a short form that is no first letters: the joint in the parts list, its ligaments under "In other layers"
        await type( q, 'tmj' );
        await q.waitForFunction( () => document.querySelectorAll( '#parts-other .other-hit' ).length > 0, null, { timeout: 20000 } ).catch( () => {} );
        const j = await shown( q );
        t.ok( j.marks.some( ( m ) => /temporomandibular joint/i.test( m ) ), '"tmj": the temporomandibular joint in the parts list', JSON.stringify( j.marks ) );
        t.ok( j.hits.some( ( h ) => h.head === 'In other layers' && h.layer === 'ligament' ), '"tmj": its ligaments under "In other layers"', JSON.stringify( j.hits ) );
        await t.shot( 'search-tmj-skull-en', q );
        // the hits follow the page language
        await L.setLanguage( q, 'vi' );
        await q.waitForFunction( () => document.querySelector( '#parts-other .other-head' )?.textContent === 'Ở lớp khác', null, { timeout: 20000 } ).catch( () => {} );
        const v = await shown( q );
        t.ok( v.hits.length > 0 && v.hits.every( ( h ) => h.name === cap( names[ h.id ]?.vi || '' ) ), 'switched to Vietnamese: the hits are in Vietnamese', JSON.stringify( v.hits ) );
        // one list: the ligament first, then what shares the first letters
        await type( q, 'mcl' );
        await hitOf( q, MCL );
        const k = ( await shown( q ) ).hits.map( ( h ) => h.id );
        t.ok( k[ 0 ] === MCL && k.indexOf( TROCH ) > 0 && k.indexOf( CREST ) > 0, 'skull, Vietnamese, "mcl": the ligament first, then mào củ lớn and mấu chuyển lớn', JSON.stringify( k ) );
        t.ok( ! q.problems.length, 'no errors on the skull page', q.problems.slice( 0, 6 ).join( ' | ' ) );
        await ctx.close();
      }
      // 5. from the arm's bones: the ligament of another region stands before the parts list (which shows mào củ
      // lớn of the humerus), mấu chuyển lớn of the leg under it; a tap on the ligament there opens it
      {
        const { ctx, page: q } = await t.open( '?section=upper_limb&lang=vi' );
        await L.dismissHints( q );
        await type( q, 'mcl' );
        const first = await hitOf( q, MCL ), s = await shown( q ), troch = s.hits.find( ( h ) => h.id === TROCH );
        t.ok( !! first && first.box === 'parts-first' && first.head === 'Ở vùng khác' && first.where === 'Chi dưới · dây chằng' && first.y < s.rowsY[ 0 ]
          && s.rows.length === 1 && s.rows[ 0 ] === cap( names.humerus.vi ) && s.marks.includes( names[ CREST ].vi )
          && !! troch && troch.box === 'parts-other' && troch.y > s.rowsY[ 0 ],
          'arm bones, "mcl": the ligament of the leg first, the humerus with mào củ lớn in the parts list, mấu chuyển lớn under it', JSON.stringify( s ) );
        await t.shot( 'search-mcl-arm-bones', q );
        if ( first ) {
          await Promise.all( [ q.waitForNavigation( { timeout: 60000 } ).catch( () => {} ), q.locator( '#parts-first .other-hit[data-id="' + MCL + '"]' ).tap() ] );
          await L.waitReady( q );
          await q.waitForFunction( () => !! window.skullApp?.viewer?.selected, null, { timeout: 30000 } ).catch( () => {} );
          const st = await q.evaluate( () => ( { section: window.skullApp?.section?.id, selected: window.skullApp?.viewer?.selected || null, card: document.querySelector( '#card' )?.innerText.trim().split( '\n' )[ 0 ] || '' } ) );
          t.ok( st.section === 'mix-lower_limb--bone-ligament' && String( st.selected ).startsWith( MCL ) && st.card === cap( names[ MCL ].vi ),
            'a tap on it there opens the leg with its ligaments, the ligament selected and its card open', JSON.stringify( st ) );
        }
        t.ok( ! q.problems.length, 'no errors on the arm page', q.problems.slice( 0, 6 ).join( ' | ' ) );
        await ctx.close();
      }
    },
  },
  {
    // The spread (person, 2026-12-17: "the spread is broken ... none of them are moving as a group"):
    // in every region, for a sample of parts (the skull's upper and lower teeth and cheekbone among
    // them), the selected part stays put and is not covered from where the camera looks, nothing is
    // left inside anything else, what hangs together moves as one piece (a jaw with all its teeth,
    // the region in a few pieces, not torn into many), a tooth's jaw lets it go backwards along its
    // way out while what stands in front of the way out (the other jaw) moves forwards along it,
    // and the spread slider moves the others further while the selected part still stays put.
    id: 'spread', title: 'Spread: selected part stays put and in view, groups move together, slider', orientations: [ 'portrait' ],
    async run( t ) {
      // (a region marked spread_off has no spread at all: the inside of bone, whose layers sit one inside the other)
      const ids = await t.page.evaluate( () => ( window.__skull?.registry?.regions || [] ).filter( ( r ) => r.status === 'ready' && ! r.spread_off ).map( ( r ) => r.id ) );
      t.ok( ids.length > 0, 'the region list is readable (' + ids.join( ', ' ) + ')' );
      // (person, 2026-12-19: "spread is broken if multiple regions and layers are on": joined views with several
      // layers too, up to the whole body with every layer; there the sampled parts only, as one plan takes seconds)
      const MIXES = [ 'mix-pelvis-lower_limb--bone-muscle', 'mix-skull-vertebral_column-pelvis-thorax-upper_limb-lower_limb--bone-muscle-ligament-nerve' ];
      ids.push( ...MIXES );
      let shot = 0;
      for ( const id of ids ) {
        const { ctx, page } = await t.open( '?section=' + id );
        const r = await page.evaluate( async ( mixed ) => {
          const app = window.skullApp, v = app.viewer;
          if ( app.spreadReady ) await app.spreadReady;
          // (not the hidden bones a Play brings in, js/viewer.js p.aux: they are not parts of the view)
          const all = [ ...v.parts.keys() ].filter( ( k ) => v.parts.get( k ).mesh && ! v.parts.get( k ).missing && ! v.parts.get( k ).aux );
          const want = [ 'tooth_11', 'tooth_16', 'tooth_23', 'tooth_41', 'tooth_36', 'zygomatic_bone_l', 'frontal_bone', 'mandible', 'talus_r', 'femur_r', 'humerus_r', 'scapula_r' ].filter( ( k ) => all.includes( k ) );
          if ( mixed ) for ( const k of [ 'muscle.rectus_femoris_r', 'muscle.gluteus_maximus_r', 'muscle.biceps_brachii_r' ] ) if ( all.includes( k ) ) want.push( k );
          for ( const k of [ all[ 0 ], all[ Math.floor( all.length / 2 ) ], all[ all.length - 1 ] ] ) if ( k && ! want.includes( k ) && want.length < 8 ) want.push( k );
          const wait = ( ms ) => new Promise( ( ok ) => setTimeout( ok, ms ) );
          const out = [], mm = ( x ) => Math.round( x * 10000 ) / 10;
          const scale = ( k ) => v.setSpreadScale?.( k );
          scale( 1 );
          for ( const sel of want ) {
            v.setApart( false, 0 );
            app.pickFromList( sel );
            await wait( 300 );
            v.cancelApartSoon?.(); v.setApart( false, 0 ); v.setApart( true, 0 );
            for ( let i = 0; i < ( mixed ? 900 : 100 ) && ( ! v.apart.on || v._ap.id !== sel || v._ap.anim || v._planJob || ! v._ap.plan ); i ++ ) await wait( 100 );
            const W = v._world(), plan = v._ap.plan, to = new Map();
            for ( const [ k, o ] of v._ap.to ) to.set( k, o.toArray() );
            const selOff = to.get( sel ) ? Math.hypot( ...to.get( sel ) ) : 0;
            const eye = W.eye || [ 0, 0, 1 ];
            // (a selected base's own members, a jaw's teeth, leave it as one row that may stand in front of a little
            // more of it than other parts: spread.js RULES.seeRow times seeLeft; seen from the whole body's view the
            // lower teeth stand before 13% of the mandible, on 9.20.4 too)
            const own = new Set( W.groups.find( ( g ) => g.base === sel )?.members || [] ), hid = ( k ) => ! v.parts.get( k )?.mesh?.visible;
            const covered = W.covered( sel, eye, to, ( k ) => hid( k ) || own.has( k ) );
            const rowCover = own.size ? W.covered( sel, eye, to, ( k ) => hid( k ) || ! own.has( k ) ) : 0, rowMax = W.R.seeRow * W.R.seeLeft;
            // pieces: parts with the same offset
            const keyOf = ( k ) => ( to.get( k ) || [ 0, 0, 0 ] ).map( ( x ) => Math.round( x * 1e5 ) ).join();
            const pieces = new Set( all.filter( ( k ) => k !== sel ).map( keyOf ) ).size;
            // groups of the data (a jaw and its teeth) without the selected part move as one
            const torn = W.groups.filter( ( g ) => g.base !== sel && ! g.members.includes( sel ) ).filter( ( g ) => new Set( [ g.base, ...g.members ].filter( ( k ) => all.includes( k ) ).map( keyOf ) ).size > 1 ).map( ( g ) => g.base );
            // a part in a socket: its base goes back along the way out, what touches it in front goes along it
            let socket = null;
            const way = W.out.get( sel ), g = W.groupOf.get( sel );
            if ( way && g && g.base !== sel ) {
              const dot = ( a, b ) => a[ 0 ] * b[ 0 ] + a[ 1 ] * b[ 1 ] + a[ 2 ] * b[ 2 ];
              const base = to.get( g.base ) || [ 0, 0, 0 ];
              const ahead = W.near( sel ).filter( ( k ) => ! [ g.base, ...g.members ].includes( k ) ).map( ( k ) => W.groupOf.get( k )?.base || k ).filter( ( k, i, a ) => a.indexOf( k ) === i )
                .filter( ( k ) => { const f = W.facing( sel, [ k, ...( W.groups.find( ( x ) => x.base === k )?.members || [] ) ] ); return f && dot( f, way ) > 0.2; } );
              socket = { base: g.base, back: dot( base, way ) < - 0.004, off: mm( Math.hypot( ...base ) ), stuck: W.hits( g.base, base, sel, [ 0, 0, 0 ] ), ahead: ahead.map( ( k ) => [ k, mm( dot( to.get( k ) || [ 0, 0, 0 ], way ) ), !! W.soft?.has( k ), W.hits( k, to.get( k ) || [ 0, 0, 0 ], sel, [ 0, 0, 0 ] ) ] ) };
            }
            // the slider: twice as far, the selected part still where it was
            const hasSlider = !! v.setSpreadScale && !! document.getElementById( 'spread-range' );
            scale( 2 );
            await wait( 200 );
            const other = [ ...to.keys() ].find( ( k ) => k !== sel );
            const m = ( k ) => { const e = v.parts.get( k ).mesh.matrix.elements; return [ e[ 12 ], e[ 13 ], e[ 14 ] ]; };
            const slider = ! hasSlider ? { missing: true } : other ? { sel: mm( Math.hypot( ...m( sel ).map( ( x, i ) => x - ( to.get( sel ) || [ 0, 0, 0 ] )[ i ] ) ) ), twice: mm( Math.hypot( ...m( other ).map( ( x, i ) => x - v._spreadK( other ) * to.get( other )[ i ] ) ) ) } : null;
            scale( 1 );
            // (2026-12-18, person: the muscles' spread as plain as the bones': a soft layer spreads part by part,
            // so the few-pieces rule is for bones only; its parts go 3x the plan's distance, times the slider)
            const soft = [ 'muscle', 'ligament', 'nerve', 'vessel' ].includes( v.parts.get( sel )?.def.layer ) && v._spreadKinds?.size > 1;
            out.push( { sel, soft, layered: !! v._layered, moved: to.size, selOff: mm( selOff ), covered: Math.round( covered * 100 ), row: own.size ? [ Math.round( rowCover * 100 ), Math.round( rowMax * 100 ) ] : null, left: ( plan?.left || [] ).map( ( p ) => p.join( '+' ) ), pieces, torn, socket, slider } );
          }
          v.setApart( false, 0 );
          // every part, from the region's usual view and from the front: nothing left inside
          // anything else (the plans only, no drawing; 2026-12-17: the vomer was left in the
          // sphenoid with tooth 23 or 13 selected, seen from the skull's usual view)
          // (soft tissue, 2026-12-17: a view with muscles spreads one kind at a time, the bones or the muscles, and
          // the other kind is not drawn meanwhile; so each kind is its own world here)
          const clash = [];
          const kinds = mixed ? [] : v._spreadKinds && v._spreadKinds.size > 1 ? [ ...v._spreadKinds ] : [ null ];
          for ( const kind of kinds ) {
            const W = v._world( kind );
            const keep = W.eye, eyes = [ W.eyes[ 0 ] || [ 0, 0, 1 ], [ 0, 0, 1 ] ];
            for ( const e of eyes ) {
              W.look( e );
              for ( const k of all ) { if ( ! W.parts.has( k ) ) continue; const P = W.planned( k ); if ( P?.left?.length ) clash.push( k + ' [' + e.map( ( x ) => x.toFixed( 1 ) ).join() + ']: ' + P.left.map( ( x ) => x.join( '+' ) ).join( ', ' ) ); }
            }
            if ( keep ) W.look( keep );
          }
          return { list: out, parts: all.length, clash };
        }, MIXES.includes( id ) );
        t.ok( ! r.clash.length, id + ': no part left inside another, for any selected part, from the usual view and the front (' + r.clash.length + ')', r.clash.slice( 0, 6 ).join( '; ' ) );
        for ( const x of r.list ) {
          const tag = id + ' / ' + x.sel + ': ';
          t.ok( x.moved > 0, tag + 'the spread moves the other parts (' + x.moved + ')' );
          t.ok( x.selOff < 0.5, tag + 'the selected part stays put (' + x.selOff + ' mm)' );
          // (several layers as one world, 2026-12-23: what hides only a sliver of it stays where the opening put it,
          // all such slivers together up to a tenth of it, js/spread.js frontLeft; counted here in coarser cells)
          t.ok( x.covered <= ( x.layered ? 20 : 8 ), tag + 'the selected part is not covered from the camera (' + x.covered + '% covered)' );
          if ( x.row ) t.ok( x.row[ 0 ] <= x.row[ 1 ], tag + 'its own row (its teeth) stands before at most ' + x.row[ 1 ] + '% of it (' + x.row[ 0 ] + '%)' );
          t.ok( ! x.left.length, tag + 'no two parts are left inside each other', x.left.join( ', ' ) );
          t.ok( ! x.torn.length, tag + 'every group (a jaw with its teeth) moves as one', x.torn.join( ', ' ) );
          // (several layers: everything around the selected part opens up, each part on its own line, so there is no
          // count of pieces to keep; a tooth's jaw goes off it on the jaw's own line, and the tooth is not left in it)
          if ( ! x.soft && ! x.layered ) t.ok( x.pieces <= Math.max( 4, Math.ceil( r.parts / 6 ) ), tag + 'the rest moves in a few pieces, not torn apart (' + x.pieces + ' pieces)' );
          if ( x.socket ) {
            if ( x.layered ) t.ok( x.socket.off >= 4 && ! x.socket.stuck, tag + 'its ' + x.socket.base + ' lets it go: stands off it (' + x.socket.off + ' mm) and it is not left standing in it' );
            else t.ok( x.socket.back, tag + 'its ' + x.socket.base + ' lets it go: moves back off it along its way out' );
            // (several layers: a soft part there, a nerve under the tooth, opens on its own line like every part around
            // the selected one; it must not be left standing in the tooth)
            for ( const [ k, d, soft, stuck ] of x.socket.ahead ) {
              if ( x.layered && soft ) t.ok( ! stuck, tag + k + ' in front of its way out is not left standing in it' );
              else t.ok( d >= 4, tag + k + ' in front of its way out moves away along it (' + d + ' mm)' );
            }
          }
          if ( x.slider?.missing ) t.ok( false, tag + 'the spread slider is there' );
          else if ( x.slider ) t.ok( x.slider.sel < 0.5 && x.slider.twice < 0.5, tag + 'the slider at x2: the others twice as far, the selected part stays (' + x.slider.sel + ' / ' + x.slider.twice + ' mm off)' );
        }
        if ( shot < 3 ) {
          const sel = r.list.find( ( x ) => /tooth_1|talus|humerus/.test( x.sel ) )?.sel;
          if ( sel ) {
            await page.evaluate( async ( s ) => { const app = window.skullApp, v = app.viewer; app.pickFromList( s ); await new Promise( ( ok ) => setTimeout( ok, 300 ) ); v.view( 'front', 0 ); v.setApart( false, 0 ); v.setApart( true, 0 ); }, sel );
            await page.waitForTimeout( 2500 );
            await t.shot( 'spread-' + id + '-' + sel, page );
            shot ++;
          }
        }
        await ctx.close();
      }
    },
  },
  {
    // (person, 2026-12-22: "the spread is broken if there are multiple regions toggled on") In a view of several
    // regions what hangs together must go together: on 9.27.0 the forearm went and the hand stayed, half of the
    // ribcage flew off, the scapula left the humerus. The bones of some regions together spread as with everything on
    // (2026-12-23, the person, asked about views of one layer: "Open up there too"; check spreadone has each region alone
    // and the whole skeleton): the picked part's region opens up, another one goes only where it has to, an arm or a leg
    // in one piece. Then picks from the list and by the search, and the spread kept, with a part selected and with none,
    // while regions and layers are added and taken away.
    id: 'spreadmix', title: 'Spread with several regions on: what hangs together stays together, a pick from the list turns the view only to a hidden part, and it is kept when regions change', orientations: [ 'portrait' ],
    async run( t ) {
      // [ view, every nth part, in how many of 100 spreads bones may step aside ]
      for ( const [ id, nth, bent ] of [ [ 'mix-skull-upper_limb--bone', 4, 12 ], [ 'mix-vertebral_column-thorax-upper_limb--bone', 3, 12 ], [ 'leg_pelvis_view', 1, 12 ] ] ) {
        const { ctx, page } = await t.open( '?section=' + id + '&level=low' );
        oneLayerAsked( t, id, await spreadMeasured( page, nth ), bent );
        await ctx.close();
      }
      // a pick from the list: with several regions on the view keeps its angle where the part shows from it, and the part
      // comes into view (the camera used to turn to the way from the middle of the whole view to the part: the jaw from
      // behind and above, with the arm on). It turns to a part that others hide there (person, 2026-12-23: "turn it so
      // it's visible"; the whole body with every layer: pickturn). One region alone turns to the part as before
      for ( const [ id, sels ] of [ [ 'mix-skull-upper_limb--bone', { mandible: true, humerus_r: true, occipital_bone: false } ], [ 'mix-vertebral_column-thorax-upper_limb--bone', { sternum_body: true, rib_6_l: false } ], [ 'skull', { occipital_bone: false } ] ] ) {
        const { ctx, page } = await t.open( '?section=' + id );
        await L.dismissHints( page );
        for ( const [ sel, stays ] of Object.entries( sels ) ) {
          const r = await page.evaluate( async ( sel ) => {
            const app = window.skullApp, v = app.viewer, wait = ( ms ) => new Promise( ( ok ) => setTimeout( ok, ms ) );
            if ( app.spreadReady ) await app.spreadReady;
            const calm = async () => { let n = 0; for ( let i = 0; i < 300 && n < 4; i ++ ) { await wait( 200 ); n = ! v._planJob && ! v._turn && ! v._ap.anim && ! v.tween && ! v._offT && ! v._apartWait ? n + 1 : 0; } };
            await calm();
            // (each pick from the side the view opens with)
            if ( window.__from === undefined ) window.__from = v._direction(); else { v.flyTo( { ...window.__from, radius: v.fitDistance() * 0.95, target: v.homeTarget() }, 0 ); v.focusId = null; await calm(); }
            const a = v._eyeDir(); app.pickFromList( sel ); await wait( 1000 ); await calm();
            const e = v._eyeDir(), W = v._world( v._spreadKinds.size > 1 ? v._spreadKind( sel ) : null ), pts = v._partPoints( sel ), q = v.controls.target.clone(), n = v.insets;
            let out = 0, all = 0; v.camera.updateMatrixWorld();
            for ( let i = 0; i < pts.length; i += 30 ) { q.set( pts[ i ], pts[ i + 1 ], pts[ i + 2 ] ).applyMatrix4( v.root.matrixWorld ).project( v.camera ); const x = ( q.x + 1 ) / 2 * v.width, y = ( 1 - q.y ) / 2 * v.height; all ++; if ( x < n.left || x > v.width - n.right || y < n.top || y > v.height - n.bottom ) out ++; }
            return { turn: Math.round( Math.acos( Math.min( 1, a[ 0 ] * e[ 0 ] + a[ 1 ] * e[ 1 ] + a[ 2 ] * e[ 2 ] ) ) * 180 / Math.PI ), out: out / all, over: W.covered( sel, e, new Map( [ ...v._ap.to ].map( ( [ k, x ] ) => [ k, x.toArray() ] ) ) ), on: v.apart.on };
          }, sel );
          t.ok( stays ? r.turn <= 1 : r.turn >= 30, id + ': ' + sel + ' picked from the list ' + ( stays ? 'shows from there: the view keeps its angle' : 'is hidden from there: the view turns to it' ) + ' (' + r.turn + ' degrees)' );
          t.ok( r.on && r.out <= 0.02 && r.over <= 0.3, id + ': ' + sel + ' picked from the list is in the free part of the picture and seen', JSON.stringify( r ) );
        }
        await t.shot( 'spreadmix-list-' + id.replace( /--.*/, '' ), page );
        await ctx.close();
      }
      // found by the search in a layer that is off: the layer is added and the part shown, from the same angle where it
      // shows from there (the ligament below the kneecap), else from where it can be seen (the front cruciate one, inside
      // the knee: the view turns to it)
      for ( const [ words, want, stays ] of [ [ 'patellar ligament', 'lig.patellar', true ], [ 'acl', 'lig.anterior_cruciate', false ] ] ) {
        const { ctx, page } = await t.open( '?section=mix-pelvis-lower_limb--bone&lang=en' );
        await L.dismissHints( page );
        const dir = () => page.evaluate( async () => { const v = window.skullApp.viewer; let n = 0; for ( let i = 0; i < 200 && n < 3; i ++ ) { await new Promise( ( ok ) => setTimeout( ok, 200 ) ); n = ! v._planJob && ! v._turn && ! v._ap.anim && ! v.tween && ! v._offT ? n + 1 : 0; } return v._eyeDir(); } );
        await page.evaluate( () => { const v = window.skullApp.viewer, d = v._direction(); v.flyTo( { theta: d.theta + 0.9, phi: d.phi - 0.2, radius: 1.2, target: v.controls.target.clone() }, 0 ); } );
        const a = await dir();
        await page.evaluate( () => window.skullApp.setPartsOpen( true ) ); await page.waitForTimeout( 700 );
        await page.fill( '#parts-search', words );
        const hit = `#parts-drawer .other-hit[data-id="${ want }"]`;
        await page.waitForSelector( hit, { timeout: 20000 } );
        await Promise.all( [ page.waitForNavigation( { timeout: 60000 } ), page.tap( hit ) ] );
        await page.waitForFunction( () => window.skullApp?.viewer?.level && window.skullApp.viewer.selected, null, { timeout: 120000 } );
        const e = await dir(), turn = Math.round( Math.acos( Math.min( 1, a[ 0 ] * e[ 0 ] + a[ 1 ] * e[ 1 ] + a[ 2 ] * e[ 2 ] ) ) * 180 / Math.PI ), sel = await page.evaluate( () => window.skullApp.viewer.selected );
        t.ok( String( sel ).startsWith( want ) && ( stays ? turn <= 1 : turn >= 30 ), 'pelvis + leg, "' + words + '" found in a layer that is off: ' + ( stays ? 'shown from the angle the view had' : 'it cannot be seen from there, the view turns to it' ) + ' (' + turn + ' degrees)', sel );
        await ctx.close();
      }
      // a real pick, then regions and layers added and taken away while spread
      const { ctx, page: p } = await t.open( '?section=mix-thorax-upper_limb--bone' );
      await L.dismissHints( p );
      const still = async () => { await p.waitForFunction( () => window.skullApp?.viewer?.parts?.size > 0 && window.skullApp.viewer.level, null, { timeout: 240000 } );
        await p.evaluate( async () => { const v = window.skullApp.viewer, t0 = performance.now(); let n = 0; while ( n < 4 && performance.now() - t0 < 120000 ) { await new Promise( ( ok ) => setTimeout( ok, 300 ) ); n = ! v._planJob && ! v._turn && ! v._ap.anim && ! v.tween && ! v._offT && ! v._apartWait && ! v._solidsBusy ? n + 1 : 0; } } ); };
      const state = () => p.evaluate( () => { const v = window.skullApp.viewer, W = v._world( v._spreadKinds.size > 1 ? v._spreadKind( 'humerus_r' ) : null ), at = ( k ) => v._ap.to.get( k )?.toArray() || [ 0, 0, 0 ];
        const arm = [ 'radius_r', 'ulna_r', 'lunate_r', 'capitate_r', 'metacarpal_3_r', 'distal_phalanx_hand_5_r' ], d = ( a, b ) => 1000 * Math.hypot( ...at( a ).map( ( x, i ) => x - at( b )[ i ] ) );
        return { sec: window.skullApp.section.id, sel: v.selected, on: v.apart.on, humerus: Math.round( 1000 * Math.hypot( ...at( 'humerus_r' ) ) ), forearm: Math.round( 1000 * Math.hypot( ...at( 'ulna_r' ) ) ), handOff: Math.round( Math.max( ...arm.map( ( k ) => d( k, 'ulna_r' ) ) ) ), shoulder: Math.round( d( 'scapula_r', 'clavicle_r' ) ), parts: W.parts.size,
          layers: v._spreadKinds.size, far: Math.round( 1000 * Math.max( 0, ...[ ...v._ap.to.values() ].map( ( x ) => x.length() ) ) ), faded: [ ...v.parts.values() ].filter( ( q ) => q.mesh?.visible && q.faded ).length }; } );
      const good = ( x, sel, what ) => {
        t.ok( x.on && x.sel === sel, what + ': the spread stays, with ' + ( sel ? 'the same part' : 'no part' ) + ' selected (' + x.sec + ')', JSON.stringify( x ) );
        t.ok( x.on && x.humerus === 0 && x.forearm >= 10, what + ': the forearm stands off the humerus, which stays put (' + x.forearm + ' mm)', JSON.stringify( x ) );
        // (2026-12-23, the person, of a view with several layers: "I think b look better": everything around the
        // selected part opens up, every part on its own line; asked about one layer: "Open up there too". The hand
        // comes a little apart from the forearm, no part goes far, and no layer is drawn see-through.)
        t.ok( x.on && x.handOff >= 1 && x.handOff <= 30 && x.far <= 250 && x.faded === 0, what + ': the arm opens up around the humerus (' + x.layers + ( x.layers > 1 ? ' layers' : ' layer' ) + '): the hand a little apart from the forearm (' + x.handOff + ' mm), no part far off (' + x.far + ' mm at most), none see-through', JSON.stringify( x ) );
      };
      const change = async ( tap ) => { const id = await p.evaluate( () => window.skullApp.section.id ); await tap();
        await p.waitForFunction( ( id ) => window.skullApp?.section?.id && window.skullApp.section.id !== id && window.skullApp.viewer?.parts?.size > 0, id, { timeout: 90000 } ).catch( () => {} ); await still(); };
      const region = ( r ) => change( () => L.pickRegions( p, [ r ] ) );
      const layer = () => change( () => p.evaluate( () => [ ...document.querySelectorAll( '#layer-bar button' ) ].find( ( b ) => b.getAttribute( 'aria-pressed' ) !== 'true' && ! b.disabled )?.click() ) );
      await still();
      await p.evaluate( async () => { window.skullApp.pickFromList( 'humerus_r' ); await new Promise( ( ok ) => setTimeout( ok, 1500 ) ); } );
      await still();
      good( await state(), 'humerus_r', 'humerus picked' ); await t.shot( 'spreadmix-picked', p );
      await region( 'vertebral_column' );
      good( await state(), 'humerus_r', 'a region added' ); await t.shot( 'spreadmix-region-added', p );
      await p.evaluate( () => window.skullApp.viewer.select( null ) ); // (a tap beside the model)
      await still();
      good( await state(), null, 'nothing selected any more' );
      await region( 'thorax' );
      good( await state(), null, 'nothing selected, a region taken away' );
      await layer();
      good( await state(), null, 'nothing selected, a layer added' ); await t.shot( 'spreadmix-none-selected', p );
      await ctx.close();
    },
  },
  {
    // the person (2026-12-22): "And the spread is still broken for the thorax". A muscle, ligament or nerve of the chest
    // wall was selected and the others flew 20 to 40 cm off the ribs they lie on (up to 1.6 m); for a middle rib the
    // whole ribcage went.
    // (2026-12-23) The person, shown two ways on the same picks, "only what is in the way moves" and "everything around
    // the part opens up": "I think b look better". With several layers on the view is one world for the spread: every
    // part of the chest goes a little way off the selected one on its own line, 70 mm at most (js/spread.js, rule
    // frontOpen), and what still stands in front of it goes aside. So the parts no longer stay at their places. What
    // holds, for every kind of selected part from three sides: it stays put and is seen, the chest opens around it,
    // by about the opening's distance and no more, no part flies off, a group goes as one and no two parts are left
    // inside each other. Then real picks, as drawn.
    id: 'spreadtrunk', title: 'Spread in the thorax with every layer: the chest opens up around the selected part, which is seen; no part flies off', orientations: [ 'portrait' ],
    async run( t ) {
      const { ctx, page } = await t.open( '?section=mix-thorax--bone-muscle-ligament-nerve' );
      await L.dismissHints( page );
      // [ kind of the selected part, every nth one ]
      for ( const [ kind, nth ] of [ [ 'hard', 2 ], [ 'ligament', 1 ], [ 'nerve', 2 ], [ 'muscle', 4 ] ] ) {
        const r = await page.evaluate( async ( [ kind, nth ] ) => {
          const app = window.skullApp, v = app.viewer;
          if ( app.spreadReady ) await app.spreadReady;
          const W = v._world(), keep = W.eye, all = [ ...W.parts.keys() ], out = { n: 0, one: v._spreadWorlds.size === 1 && W.R.front > 0, open: Math.round( 1000 * W.R.frontOpen ), move: [], far: [], over: [], left: [], put: [], shut: [], torn: [] };
          for ( const k of W.missing() ) W.solid( k );
          for ( const e of [ W.eyes[ 0 ] || [ 0, 0, 1 ], [ 0, 0, 1 ], [ 0, 0, - 1 ] ] ) {
            W.look( e );
            for ( const sel of all.filter( ( k ) => v._spreadKind( k ) === kind ).filter( ( k, i ) => i % nth === 0 ) ) {
              const P = W.planned( sel ), d = [ ...P.to.values() ].map( ( x ) => 1000 * Math.hypot( ...x ) );
              out.n ++; out.move.push( [ d.reduce( ( s, x ) => s + x, 0 ) / all.length, sel ] ); out.far.push( [ Math.max( 0, ...d ), sel ] );
              if ( P.to.has( sel ) ) out.put.push( sel );
              if ( d.filter( ( x ) => x > 1 ).length < 0.8 * ( all.length - 1 ) ) out.shut.push( sel );
              const c = W.covered( sel, W.eye, P.to ); if ( c > 0.2 ) out.over.push( sel + ' ' + Math.round( 100 * c ) + '%' );
              if ( P.left.length ) out.left.push( sel );
              const key = ( k ) => ( P.to.get( k ) || [ 0, 0, 0 ] ).map( ( x ) => Math.round( x * 1e5 ) ).join();
              for ( const g of W.groups ) { const l = [ g.base, ...g.members ].filter( ( k ) => k !== sel && W.parts.has( k ) ); if ( g.base !== sel && new Set( l.map( key ) ).size > 1 ) out.torn.push( sel + ': ' + g.base ); }
              await new Promise( ( ok ) => setTimeout( ok, 0 ) );
            }
          }
          if ( keep ) W.look( keep );
          out.move.sort( ( a, b ) => a[ 0 ] - b[ 0 ] ); out.far.sort( ( a, b ) => a[ 0 ] - b[ 0 ] );
          return { ...out, move: undefined, far: undefined, mid: out.move[ out.n >> 1 ][ 0 ], most: out.move[ Math.floor( 0.9 * out.n ) ][ 0 ], farthest: out.far[ out.n - 1 ][ 0 ], worst: out.far.slice( - 4 ).map( ( x ) => x[ 1 ] + ' ' + Math.round( x[ 0 ] ) ) };
        }, [ kind, nth ] );
        const name = kind === 'hard' ? 'bones' : kind + 's';
        if ( kind === 'hard' ) t.ok( r.one && r.open > 0, 'the bones, muscles, ligaments and nerves of the chest are one world for the spread, with the opening on (' + r.open + ' mm)' );
        t.ok( ! r.put.length, `${ name }: the selected part stays put (${ r.n } spreads)`, r.put.join( ', ' ) );
        t.ok( ! r.shut.length, `${ name }: the chest opens up around it: at least four parts in five move`, r.shut.join( ', ' ) );
        t.ok( r.mid <= r.open && r.most <= r.open + 10, `${ name }: the parts go about as far as the opening and no more (${ r.mid.toFixed( 0 ) } mm on average, ${ r.most.toFixed( 0 ) } in one spread of ten; at most ${ r.open } and ${ r.open + 10 })` );
        t.ok( r.farthest <= 350, `${ name }: no part flies off (the farthest goes ${ r.farthest.toFixed( 0 ) } mm, at most 350)`, r.worst.join( ', ' ) );
        t.ok( r.over.length <= 0.05 * r.n, `${ name }: the selected part is seen (${ r.n - r.over.length } of ${ r.n } spreads)`, r.over.join( ', ' ) );
        t.ok( ! r.torn.length, `${ name }: what belongs together goes as one`, r.torn.slice( 0, 6 ).join( ', ' ) );
        t.ok( ! r.left.length, `${ name }: no two parts are left inside each other`, r.left.join( ', ' ) );
      }
      for ( const [ sel, most ] of [ [ 'nerve.intercostal_5_r', 200 ], [ 'lig.costotransverse_l', 200 ], [ 'rib_4_r', 200 ] ] ) {
        const r = await page.evaluate( async ( sel ) => {
          const v = window.skullApp.viewer, wait = ( ms ) => new Promise( ( ok ) => setTimeout( ok, ms ) );
          v.select( sel ); await wait( 600 );
          for ( let i = 0, n = 0; i < 300 && n < 4; i ++ ) { await wait( 150 ); n = ! v._planJob && ! v._turn && ! v._ap.anim && ! v.tween && ! v._offT && ! v._apartWait ? n + 1 : 0; }
          let far = 0, who = ''; for ( const [ id, p ] of v.parts ) { const o = v._apOff( id ); if ( ! p.mesh || ! o ) continue; const d = 1000 * o.length(); if ( d > far ) { far = d; who = id; } }
          const W = v._world(), to = new Map( [ ...v._ap.to ].map( ( [ k, x ] ) => [ k, x.toArray() ] ) );
          return { on: v.apart.on, moved: v._ap.to.size, far, who, put: ! v._apOff( sel ) || v._apOff( sel ).length() < 1e-6, covered: Math.round( 100 * W.covered( sel, v._ap.plan?.eye || W.eye, to ) ),
            // (the cartilage over the joint surfaces painted on a picked bone is thin on purpose: check cartfade)
            faded: [ ...v.parts.values() ].filter( ( q ) => q.mesh?.visible && q.faded && ! q.def.on ).length };
        }, sel );
        t.ok( r.on && r.moved > 0 && r.put && r.far <= most, `${ sel }: picked, it stays put and the chest opens around it, no part farther than ${ most } mm (${ r.moved } parts, ${ r.far.toFixed( 0 ) } mm)`, JSON.stringify( r ) );
        t.ok( r.covered <= 20 && r.faded === 0, `${ sel }: it is seen (${ r.covered }% of it covered, at most 20), and no layer is drawn see-through`, JSON.stringify( r ) );
        await t.shot( 'spreadtrunk-' + sel.replace( /\W/g, '-' ), page );
      }
      // the plan of a broad muscle takes a while (several are made, the calmest is taken): the page draws and takes
      // touches meanwhile. On 10.2.1 it stood still for one to two seconds. (Only the reckoning: no pictures drawn)
      const held = await page.evaluate( async ( sels ) => {
        const v = window.skullApp.viewer, wait = ( ms ) => new Promise( ( ok ) => setTimeout( ok, ms ) ), out = [], render = v.renderer.render;
        v.renderer.render = () => {};
        const seen = new PerformanceObserver( ( l ) => { for ( const e of l.getEntries() ) out[ out.length - 1 ].longest = Math.max( out[ out.length - 1 ].longest, Math.round( e.duration ) ); } );
        for ( const sel of sels ) {
          v.setApart( false, 0 ); await wait( 500 );
          out.push( { sel, longest: 0, ms: 0 } );
          if ( out.length === 1 ) seen.observe( { entryTypes: [ 'longtask' ] } );
          const t0 = performance.now(); window.skullApp.pickFromList( sel );
          for ( let i = 0; i < 800 && ! ( v._ap.id === sel && v._ap.plan && ! v._planJob && ! v._turn ); i ++ ) await wait( 25 );
          out[ out.length - 1 ].ms = Math.round( performance.now() - t0 ); await wait( 300 );
        }
        seen.disconnect(); v.renderer.render = render;
        return out;
      }, [ 'muscle.internal_intercostals_r', 'muscle.diaphragm', 'muscle.external_intercostals_l' ] );
      t.ok( held.every( ( x ) => x.longest <= 400 ), 'the page is never held for long while a broad muscle\'s spread is worked out (at most 400 ms)', JSON.stringify( held ) );
      await ctx.close();
    },
  },
  {
    // The person (2026-12-22, of the whole body with every layer on): "The spread is faster but its not spreading
    // correctly", "The spread was never correct", "Like all regions should spread correctly when everyhting is all
    // toggled on". One kind of part spread at a time then: a picked bone moved bones under a haze of see-through
    // muscles, a picked muscle sent its region's muscles flying one by one. Shown two ways on the same six picks
    // (2026-12-23), "only what is in the way moves" and "everything around the part opens up": "I think b look
    // better". And before (2026-12-22): "Some regions get affected even though its not blocking the part at all in
    // another region".
    // The whole body with every layer is one world for the spread. Parts of every region and layer, from the view's
    // own side and from the front: the selected part stays put and is seen; its own region opens up around it; a
    // part of another region goes only when it stands in front of the selected part, or with a bone that goes;
    // nothing that goes ends in the selected part; what belongs together goes as one; no part flies off and no two
    // are left inside each other. Then real picks, as drawn: an upper tooth (the jaw drops), a rib, a muscle, a nerve.
    // Where the opened bones would end in the bones of the next region (the thigh bone in the hip bone, the ribs in
    // the shoulder blade: 2,171 places over all 904 parts in 11.1.0) that region goes along, whole, and what hangs on
    // it too. No region goes along without such a reason, and no bones of two regions are left standing in each other:
    // where it would be only a little (the head of a rib in a vertebra that went down), one of the two gives way by itself
    // (after 11.7.0: until then 116 such places over all 934 parts, 735 seen from six sides; now 5 and 68).
    id: 'spreadall', title: 'Spread with every region and layer on: the picked part\'s region opens up around it, another region goes along only where its bones would end in the opened ones', orientations: [ 'portrait' ],
    query: '?section=mix-skull-vertebral_column-pelvis-thorax-upper_limb-lower_limb--bone-muscle-ligament-nerve-vessel',
    async run( t ) {
      const p = t.page;
      await L.dismissHints( p );
      // (with six that a thin part lay over until 11.9.4: the breastbone under its membrane, a disc under the ligament along
      // the spine, an artery beside its vein; and a small bone of the ear, inside the temporal bone)
      const thin = [ 'sternum_body', 'lig.intervertebral_disc_l2_l3', 'lig.stylohyoid_r', 'artery.anterior_circumflex_humeral_r', 'artery.lateral_plantar_r', 'incus_r' ];
      const r = await spreadMeasured( p, 13, thin ), veiled = r.over.filter( ( x ) => thin.includes( x.split( ' ' )[ 0 ] ) );
      t.ok( ! veiled.length, 'a thin part that lies on the selected one, or right beside it, makes room, too', veiled.join( ', ' ) );
      t.ok( r.worlds === 1 && r.front > 0 && r.open > 0 && r.homes === 6, 'the whole body with every layer (' + r.parts + ' parts: ' + r.kinds + ') is one world for the spread, six regions, the opening on (' + r.open + ' mm)', JSON.stringify( { worlds: r.worlds, front: r.front, homes: r.homes } ) );
      t.ok( r.n >= 120 && Object.keys( r.by ).length >= 4, r.n + ' spreads planned, of every kind of part (' + Object.entries( r.by ).map( ( [ k, n ] ) => k + ' ' + n ).join( ', ' ) + ')' );
      t.ok( ! r.put.length, 'the selected part stays put', r.put.slice( 0, 6 ).join( ', ' ) );
      t.ok( ! r.shut.length, 'its own region opens up around it: at least four of its parts in five move', r.shut.slice( 0, 6 ).join( ', ' ) );
      t.ok( ! r.moved.length, 'a part of another region goes only when it stands in front of the selected part, or with a bone that goes', r.moved.length + ': ' + r.moved.slice( 0, 6 ).join( ', ' ) );
      t.ok( r.along >= r.n / 4 && ! r.idle.length, 'a region goes along only when its bones would end in the opened ones, or with one it hangs on (some region does in ' + r.along + ' of ' + r.n + ' spreads)', r.idle.length + ': ' + r.idle.slice( 0, 6 ).join( ', ' ) );
      t.ok( ! r.split.length, 'and it goes whole, one way', r.split.length + ': ' + r.split.slice( 0, 6 ).join( ', ' ) );
      t.ok( r.ends <= 0.02 * r.n, 'no bones of two regions are left standing in each other (four fifths of a cubic centimetre or more in ' + r.ends + ' of ' + r.n + ' spreads, at most 2%)', r.joint.length + ': ' + r.joint.slice( 0, 6 ).join( ', ' ) );
      t.ok( ! r.gave.length, 'where only a little of two bones would be left in each other, one gives way by itself, 24 mm at most', r.gave.length + ': ' + r.gave.slice( 0, 6 ).join( ', ' ) );
      t.ok( r.calm >= r.n / 4, 'the other regions stay where they are when nothing of them is in the way (in ' + r.calm + ' of ' + r.n + ' spreads no part of another region moves at all)' );
      t.ok( ! r.deep.length && r.inside.length <= 0.02 * r.n, 'nothing that goes ends in the selected part (a fifth of a cubic centimetre or more in ' + r.inside.length + ' of ' + r.n + ' spreads, at most 2%; nowhere four fifths)', r.inside.slice( 0, 6 ).join( ', ' ) );
      t.ok( ! r.most.length && r.over.length <= 0.1 * r.n, 'the selected part is seen: at most a fifth of it covered (' + ( r.n - r.over.length ) + ' of ' + r.n + ' spreads, at least 90%), never more than three fifths', [ ...r.most, ...r.over ].slice( 0, 8 ).join( ', ' ) );
      t.ok( ! r.torn.length, 'what belongs together (a jaw with its teeth) goes as one', r.torn.slice( 0, 6 ).join( ', ' ) );
      t.ok( r.teeth > 0 && ! r.socket.length, 'a tooth comes out of its jaw along its root (' + r.teeth + ' teeth)', r.socket.slice( 0, 6 ).join( ', ' ) );
      t.ok( ! r.left.length, 'no two parts are left inside each other', r.left.slice( 0, 6 ).join( ', ' ) );
      t.ok( r.farthest <= 350, 'no part flies off (the farthest goes ' + r.farthest.toFixed( 0 ) + ' mm, at most 350)', r.worst.join( ', ' ) );
      // (found by picking every part from six sides, 2026-12-28: a hip bone that made way for a ligament at the tailbone stood in
      // the thigh bone that went with it; the sphenoid and the occipital bone were drawn out through the rest of the skull
      // for a ligament under it; for the deltoid ribs ended in ribs and vertebrae in vertebrae)
      const met = await p.evaluate( () => {
        const W = window.skullApp.viewer._world(), keep = W.eye, bones = [ ...W.parts.keys() ].filter( ( k ) => ! W.soft.has( k ) ), front = [ -0.6289, 0.2096, 0.7487 ], out = {};
        for ( const [ sel, eye ] of [ [ 'lig.sacrospinous_r', front ], [ 'lig.apical_dens', front ], [ 'muscle.deltoid_r', [ 1, 0, 0 ] ] ] ) {
          if ( ! W.parts.has( sel ) ) continue;
          W.look( eye );
          const to = W.planned( sel ).to, at = ( k ) => to.get( k ) || [ 0, 0, 0 ]; out[ sel ] = [];
          bones.forEach( ( a, i ) => { for ( const b of bones.slice( i + 1 ) ) { const n = W.inside( a, at( a ), b, at( b ) ); if ( n >= 100 ) out[ sel ].push( a + ' / ' + b + ' ' + n ); } } );
        }
        if ( keep ) W.look( keep );
        return out;
      } );
      t.ok( Object.keys( met ).length >= 2 && ! Object.values( met ).flat().length, 'a region goes as one with the bone of it that makes way, not through itself nor into the bone it hangs on (' + Object.keys( met ).join( ', ' ) + ')', JSON.stringify( met ) );
      // real picks, as drawn (the drawing itself left out: a frame of this view takes about a second in the cloud)
      const picks = await p.evaluate( async () => {
        const app = window.skullApp, v = app.viewer, wait = ( ms ) => new Promise( ( ok ) => setTimeout( ok, ms ) ), render = v.renderer.render, out = [];
        v.renderer.render = () => {};
        try {
          for ( const sel of [ 'tooth_11', 'rib_5_r', 'muscle.biceps_brachii_r', 'nerve.median_r' ].filter( ( k ) => v.parts.has( k ) ) ) {
            v.setApart( false, 0 ); await wait( 300 );
            const t0 = performance.now(); app.pickFromList( sel );
            for ( let i = 0; i < 2400 && ! ( v._ap.on && v._ap.id === sel && v._ap.plan && ! v._planJob && ! v._turn && ! v._ap.anim ); i ++ ) await wait( 25 );
            const ms = Math.round( performance.now() - t0 ); await wait( 300 );
            const W = v._world(), to = new Map( [ ...v._ap.to ].map( ( [ k, x ] ) => [ k, x.toArray() ] ) ), at = ( k ) => to.get( k ) || [ 0, 0, 0 ], home = W.homeOf( sel );
            const drawn = ( k ) => { const e = v.parts.get( k ).mesh.matrix.elements; return Math.hypot( e[ 12 ] - at( k )[ 0 ] * v._spreadK( k ), e[ 13 ] - at( k )[ 1 ] * v._spreadK( k ), e[ 14 ] - at( k )[ 2 ] * v._spreadK( k ) ); };
            const way = W.out.get( sel ), dot = ( a, b ) => a[ 0 ] * b[ 0 ] + a[ 1 ] * b[ 1 ] + a[ 2 ] * b[ 2 ];
            out.push( { sel, ms, on: v.apart.on, moved: to.size, put: ! to.has( sel ), own: [ ...to.keys() ].filter( ( k ) => W.homeOf( k ) === home ).length, others: [ ...to.keys() ].filter( ( k ) => W.homeOf( k ) !== home ).length,
              covered: Math.round( 100 * W.covered( sel, v._ap.plan.eye, to, ( k ) => ! v.parts.get( k )?.mesh?.visible ) ), faded: [ ...v.parts.values() ].filter( ( q ) => q.mesh?.visible && q.faded && ! q.def.on ).length, // (not the cartilage over a picked bone's painted joint surfaces: check cartfade)
              off: Math.round( 1e4 * Math.max( 0, ...[ ...to.keys() ].filter( ( k ) => v.parts.get( k )?.mesh ).map( drawn ) ) ) / 10, jaw: sel === 'tooth_11' && way ? Math.round( 1000 * dot( at( 'mandible' ), way ) ) : null } );
          }
        } finally { v.renderer.render = render; v.setApart( false, 0 ); }
        return out;
      } );
      t.ok( picks.length === 4, 'four parts to pick (' + picks.map( ( x ) => x.sel ).join( ', ' ) + ')' );
      for ( const x of picks ) {
        t.ok( x.on && x.put && x.own >= 20 && x.off < 0.5, x.sel + ': picked from the list, it stays put and ' + x.own + ' parts of its region open up around it, drawn where the plan puts them (' + x.ms + ' ms)', JSON.stringify( x ) );
        t.ok( x.covered <= 20 && x.faded === 0, x.sel + ': it is seen (' + x.covered + '% of it covered, at most 20) and no layer is drawn see-through', JSON.stringify( x ) );
        if ( x.jaw !== null ) t.ok( x.jaw >= 4, x.sel + ': the lower jaw drops away from it (' + x.jaw + ' mm along the tooth\'s way out)', JSON.stringify( x ) );
      }
      await p.evaluate( async () => { window.skullApp.pickFromList( 'rib_5_r' ); await new Promise( ( ok ) => setTimeout( ok, 600 ) ); const v = window.skullApp.viewer; for ( let i = 0, n = 0; i < 400 && n < 4; i ++ ) { await new Promise( ( ok ) => setTimeout( ok, 150 ) ); n = ! v._planJob && ! v._turn && ! v._ap.anim && ! v.tween && ! v._offT && ! v._apartWait ? n + 1 : 0; } } );
      await t.shot( 'spreadall-rib-5' );
    },
  },
  {
    // (2026-12-28) A part picked before the page is ready, by its address (a part of another region found by the search, a link) or by a
    // tap in the first seconds: its spread waits for the bounds trees and the solids. Where the solids are made beside the page (several
    // layers on since 11.5.1, one layer too now) nobody told it that they were there: the button said "Put back" and nothing went aside.
    id: 'spreadearly', title: 'A part picked before the page is ready: the others go aside as soon as it is', orientations: [ 'portrait' ],
    async run( t ) {
      const early = ( p ) => p.waitForFunction( () => window.skullApp?.viewer?.firstFrameAt, null, { timeout: 60000, polling: 20 } );
      await Promise.all( [ [ 'upper_limb', 'humerus_r', false ], [ 'mix-upper_limb--bone-muscle', 'humerus_r', false ], [ 'mix-pelvis-lower_limb--bone-muscle-ligament', 'muscle.rectus_femoris_r', true ] ].map( async ( [ section, id, tapped ] ) => {
        const { ctx, page: p } = await t.open( '?section=' + section + ( tapped ? '' : '&select=' + id ), null, 'portrait', early );
        const soon = await p.evaluate( ( [ id, tapped ] ) => { const v = window.skullApp.viewer, soon = ! v.treesReady; if ( tapped ) window.skullApp.pickFromList( id ); return soon; }, [ id, tapped ] );
        const r = await p.evaluate( async () => {
          const v = window.skullApp.viewer, t0 = performance.now(), there = () => v.treesReady && v.apart.on && v.apart.offsets.size > 0 && ! v.apartPending;
          while ( performance.now() - t0 < 30000 && ! there() ) await new Promise( ( ok ) => setTimeout( ok, 100 ) );
          return { there: there(), selected: v.selected, trees: v.treesReady, waits: v.apartPending, aside: v.apart.offsets.size };
        } );
        t.ok( r.there && r.selected === id, section + ': ' + id + ( tapped ? ' picked' : ' in the address' ) + ( soon ? ' before' : ' (once)' ) + ' the page was ready, and ' + r.aside + ' parts have gone aside for it', JSON.stringify( r ) );
        await ctx.close();
      } ) );
    },
  },
  {
    // The person (2026-12-23), asked "Open up around the picked part also when only one layer is on?": "Open up there too".
    // A view of one kind of part, a region's bones or a limb's muscles, has the same spread as the one with everything on
    // (check spreadall): what is around the picked part opens up, each part on its own line, what then still stands in front
    // of it goes on along that line or aside, and no bones end in each other. A row of vertebrae stays a row. The finger
    // around the bone picked in it goes in the pieces that still hang together: its tip away from it, not with the rest.
    // A view stored with a note before that has its parts where they stood then, so that what was written on its picture
    // stays on its part (apart.way, js/still.js); and a page whose picture is gone is drawn again with its parts spread.
    id: 'spreadone', title: 'Spread with one layer on: the same as with everything on; a note\'s older view keeps the places it was made with', orientations: [ 'portrait' ],
    async run( t ) {
      // [ view, every nth part, in how many of 100 spreads bones may step aside ] (bones of several regions, not all: spreadmix)
      const VIEWS = [ [ 'vertebral_column', 1, 0 ], [ 'thorax', 1, 12 ], [ 'pelvis', 1, 0 ], [ 'upper_limb', 1, 3 ], [ 'lower_limb', 1, 6 ], [ 'skull', 1, 16 ],
        [ 'mix-skull-vertebral_column-pelvis-thorax-upper_limb-lower_limb--bone', 3, 12 ], [ 'mix-lower_limb--muscle', 3, 0 ], [ 'mix-lower_limb--ligament', 3, 0 ], [ 'mix-lower_limb--vessel', 3, 0 ] ];
      for ( const [ id, nth, bent ] of VIEWS ) {
        const { ctx, page } = await t.open( '?section=' + id + '&level=low' );
        oneLayerAsked( t, id, await spreadMeasured( page, nth ), bent );
        // (from the sides the app turns to for a vertebra, and from the opening one; seen along the row it has to go aside)
        if ( id === 'vertebral_column' ) {
          const off = await page.evaluate( () => {
            const v = window.skullApp.viewer, W = v._world(), keep = W.eye, out = [];
            for ( const eye of [ [ 0, -0.296, 0.955 ], [ 0, 0.565, 0.825 ], [ 0, 0.565, -0.825 ], [ -0.629, 0.21, 0.748 ] ] ) for ( const sel of W.parts.keys() ) {
              W.look( eye );
              for ( const [ k, o ] of W.planned( sel ).to ) if ( Math.abs( o[ 0 ] ) > 0.003 ) out.push( sel + ' from ' + eye + ': ' + k + ' ' + Math.round( 1000 * o[ 0 ] ) + ' mm' );
            }
            if ( keep ) W.look( keep );
            return out;
          } );
          t.ok( ! off.length, id + ': the row stays a row, no vertebra leaves the middle line whichever is picked', off.length + ': ' + off.slice( 0, 4 ).join( ' | ' ) );
        }
        await ctx.close();
      }
      // a finger around the bone picked in it, and real picks as drawn
      const { ctx, page: p } = await t.open( '?section=upper_limb' );
      await L.dismissHints( p );
      await p.evaluate( () => {
        const app = window.skullApp, v = app.viewer, wait = ( ms ) => new Promise( ( ok ) => setTimeout( ok, ms ) );
        window.__calm = async () => { let n = 0; for ( let i = 0; i < 400 && n < 3; i ++ ) { await wait( 60 ); n = ! v._planJob && ! v._turn && ! v._ap.anim && ! v.tween && ! v._offT && ! v._apartWait && ! v._solidsBusy ? n + 1 : 0; } };
        window.__places = () => Object.fromEntries( [ ...v._ap.to ].map( ( [ k, x ] ) => [ k, x.toArray().map( ( q ) => Math.round( 1e4 * q ) / 10 ) ] ) );
      } );
      const f = await p.evaluate( async () => { const app = window.skullApp, v = app.viewer; if ( app.spreadReady ) await app.spreadReady; await window.__calm(); app.pickFromList( 'middle_phalanx_hand_3_r' ); await window.__calm();
        const to = window.__places(), [ tip, near, palm ] = [ 'distal_phalanx_hand_3_r', 'proximal_phalanx_hand_3_r', 'metacarpal_3_r' ].map( ( k ) => to[ k ] || [ 0, 0, 0 ] ), W = v._world();
        return { on: v.apart.on, tip, near, palm, apart: Math.round( 10 * Math.hypot( ...tip.map( ( x, i ) => x - near[ i ] ) ) ) / 10, cos: tip.reduce( ( a, x, i ) => a + x * near[ i ], 0 ), covered: Math.round( 100 * W.covered( ...v._coverArgs( v._eyeDir() ) ) ) }; } );
      t.ok( f.on && f.cos < 0 && f.apart >= 15 && String( f.near ) === String( f.palm ) && f.covered <= 5, 'the middle bone of a finger picked: the tip goes the other way than the rest of the finger, which goes as one (' + f.apart + ' mm apart)', JSON.stringify( f ) );
      await t.shot( 'spreadone-finger', p );
      await ctx.close();
      // a note's view from before (its spread has no way of its own written down): the parts stand as they did, until another
      // part is picked; and one stored now comes back as it is. Drawn in the very task that shows it, as a note page does
      // when its picture is gone.
      const { ctx: c2, page: q } = await t.open( '?section=vertebral_column&level=low' );
      await L.dismissHints( q );
      const w = await q.evaluate( async () => {
        const app = window.skullApp, v = app.viewer, { currentView, showView } = await import( './js/still.js' ), wait = ( ms ) => new Promise( ( ok ) => setTimeout( ok, ms ) );
        if ( app.spreadReady ) await app.spreadReady;
        const calm = async () => { let n = 0; for ( let i = 0; i < 400 && n < 3; i ++ ) { await wait( 60 ); n = ! v._planJob && ! v._turn && ! v._ap.anim && ! v.tween && ! v._offT && ! v._apartWait && ! v._solidsBusy ? n + 1 : 0; } };
        const at = () => { const o = {}; for ( const [ k, x ] of v._ap.to ) o[ k ] = x.toArray().map( ( y ) => Math.round( 1e4 * y ) / 10 ); return o; }, drawn = () => [ ...v.parts.values() ].filter( ( p ) => p.mesh && Math.hypot( ...[ 12, 13, 14 ].map( ( i ) => p.mesh.matrix.elements[ i ] ) ) > 0.001 ).length;
        const far = ( a, b ) => Math.max( 0, ...[ ...new Set( [ ...Object.keys( a ), ...Object.keys( b ) ] ) ].map( ( k ) => Math.hypot( ...( a[ k ] || [ 0, 0, 0 ] ).map( ( x, i ) => x - ( b[ k ] || [ 0, 0, 0 ] )[ i ] ) ) ) );
        await calm(); app.pickFromList( 'vertebra_t9' ); await calm();
        const now = currentView( app ), opened = at(), old = JSON.parse( JSON.stringify( now ) ); delete old.apart.way;
        const home = async () => { v.setApart( false, 0 ); v.select( null ); await calm(); };
        const out = { way: now.apart.way || 0, moved: Object.keys( opened ).length };
        // (each way of asking: the parts stand in the same task, and are still there once the page is calm)
        await home(); showView( app, old ); const o1 = at(); out.old = { n: Object.keys( o1 ).length, drawn: drawn(), front: v._world().R.front || 0, other: Math.round( far( o1, opened ) ) }; await calm(); out.old.stays = far( at(), o1 ); out.old.way = currentView( app ).apart.way || 0;
        // what the page itself made of such a view before: the planner of one region alone, no opening
        { const { SpreadWorld } = await import( new URL( 'js/spread.js', location.href ).href ), W = v._world(), A = new SpreadWorld( [ ...W.parts.values() ].map( ( x ) => ( { id: x.id, c: x.c, min: x.min, max: x.max } ) ), { ...v._spreadData, rules: { aside: 1, ...( v._spreadData?.rules || {} ) } }, ( k ) => W.solid( k ), [ 0, 1, 0 ] ); A.look( v._ap.plan.eye || W.eye ); const P = A.planned( 'vertebra_t9' ), b = {}; for ( const [ k, x ] of P.to ) b[ k ] = [ ...x ].map( ( y ) => Math.round( 1e4 * y ) / 10 ); out.old.then = Math.round( 10 * far( b, o1 ) ) / 10; }
        app.pickFromList( 'vertebra_t5' ); await calm(); out.next = { front: v._world().R.front || 0, way: currentView( app ).apart.way || 0, n: v._ap.to.size };
        await home(); showView( app, now ); const n1 = at(); out.now = { n: Object.keys( n1 ).length, drawn: drawn(), off: Math.round( 10 * far( n1, opened ) ) / 10 }; await calm(); out.now.stays = far( at(), n1 );
        return out;
      } );
      t.ok( w.way === 2 && w.moved >= 20, 'a view stored now says how its parts are spread (apart.way ' + w.way + ')', JSON.stringify( w ) );
      t.ok( w.old.n > 0 && w.old.front === 0 && w.old.other >= 5 && w.old.then <= 0.1 && w.old.stays <= 0.1 && ! w.old.way, 'a view from before has its parts where they stood then (' + w.old.n + ' parts, up to ' + w.old.other + ' mm from where they would go now), and is stored again as one', JSON.stringify( w.old ) );
      t.ok( w.old.drawn > 0 && w.now.drawn > 0, 'its parts stand apart in the very task that shows it: a page whose picture is gone is drawn right', JSON.stringify( [ w.old, w.now ] ) );
      t.ok( w.next.front > 0 && w.next.way === 2 && w.next.n >= 20, 'the next part picked opens up as everywhere', JSON.stringify( w.next ) );
      t.ok( w.now.off <= 0.1 && w.now.stays <= 0.1, 'a view stored now comes back as it is (' + w.now.off + ' mm off)', JSON.stringify( w.now ) );
      await c2.close();
    },
  },
  {
    // (2026-12-23) with every layer on, the pick after a slide by hand held the page for one to three seconds, and then laid the whole
    // body out around the place where the new part stood, a few centimetres away from what had been moved (SpreadWorld._frontFrom)
    id: 'spreadhand', title: 'A part slid by hand takes along what belongs to it and stays where it was put, and the next pick opens up around its own part at once', orientations: [ 'portrait' ],
    query: '?section=mix-skull-vertebral_column-pelvis-thorax-upper_limb-lower_limb--bone-muscle-ligament-nerve-vessel&level=low',
    async run( t ) {
      const p = t.page;
      await L.dismissHints( p );
      const r = await p.evaluate( async () => {
        const app = window.skullApp, v = app.viewer, wait = ( ms ) => new Promise( ( ok ) => setTimeout( ok, ms ) );
        if ( app.spreadReady ) await app.spreadReady;
        v.renderer.render = () => {}; // (only places and times are read: no pictures drawn)
        const calm = async () => { for ( let i = 0, n = 0; i < 400 && n < 3; i ++ ) { await wait( 60 ); n = ! v._planJob && ! v._turn && ! v._ap.anim && ! v.tween && ! v._offT && ! v._apartWait ? n + 1 : 0; } };
        // how long the page is held by one aim of the spread (a plan is worked out in turns, beside it)
        let held = 0; const aim = v._apartAim;
        v._apartAim = function ( ...a ) { const t0 = performance.now(); try { return aim.apply( this, a ); } finally { held = Math.max( held, performance.now() - t0 ); } };
        const at = ( k ) => ( v._ap.to.get( k ) || { toArray: () => [ 0, 0, 0 ] } ).toArray(), apart = ( a, b ) => 1000 * Math.hypot( a[ 0 ] - b[ 0 ], a[ 1 ] - b[ 1 ], a[ 2 ] - b[ 2 ] ), all = () => new Map( [ ...v.parts.keys() ].map( ( k ) => [ k, at( k ) ] ) );
        const same = ( a, b ) => [ ...a ].filter( ( [ k, x ] ) => apart( x, b.get( k ) ) > 0.01 ).map( ( [ k ] ) => k );
        const pick = async ( id ) => { v.select( id ); await calm(); };
        const out = [];
        for ( const [ A, ...next ] of [ [ 'humerus_r', 'muscle.biceps_brachii_r', 'scapula_r', 'rib_5_r' ], [ 'rib_5_r', 'humerus_r', 'scapula_r' ] ] ) {
          v.setApart( false, 0 ); v.select( null ); await calm();
          await pick( A );
          const o = { A, rail: v.rails.length ? Math.round( 1000 * v.rails[ 0 ].len ) : 0, picks: [] }; out.push( o );
          if ( ! o.rail ) continue;
          const plain = all(); // (as its pick laid it out)
          v.railTo( 0, Math.min( 0.02, v.rails[ 0 ].len ) ); await calm();
          const slid = at( A ), left = all();
          for ( const B of next ) {
            held = 0; await pick( B );
            const W = v._world(), P = W.planned( B ), b = at( B ), ms = Math.round( held );
            // (the others stand as the plan around B has them, seen from B; but for the few that made room)
            const other = [ ...v.parts.keys() ].filter( ( k ) => k !== A && W.parts.has( k ) && apart( at( k ), ( P.to.get( k ) || [ 0, 0, 0 ] ).map( ( x, i ) => x + b[ i ] ) ) > 0.01 );
            // (it stops short of its place only where it would stand in the part that was slid: 5 mm nearer it does)
            const off = apart( b, [ 0, 0, 0 ] ), idle = off > 0.01 && ! W.hits( B, b.map( ( x ) => x * Math.max( 0, 1 - 5 / off ) ), A, at( A ) );
            o.picks.push( { B, ms, moved: + apart( at( A ), slid ).toFixed( 3 ), in: W.hits( B, b, A, at( A ) ), off: Math.round( off ), idle, other: other.filter( ( k ) => ! /^(artery|vein)\./.test( k ) ).length, vessels: other.filter( ( k ) => /^(artery|vein)\./.test( k ) ).length } );
          }
          await pick( A );
          o.back = same( all(), left ).slice( 0, 5 ); o.out = v.railState.i >= 0 && v.railState.t > 0;
          v.railHome( 0 ); await calm();
          o.home = same( all(), plain ).slice( 0, 5 );
          v.setApart( false, 0 ); await calm();
          o.put = [ ...v._ap.to.keys() ].length;
        }
        return out;
      } );
      const J = ( x ) => JSON.stringify( x ), picks = r.flatMap( ( o ) => o.picks.map( ( x ) => ( { A: o.A, ...x } ) ) );
      t.ok( r.every( ( o ) => o.rail >= 6 ), 'the picked parts can be slid by hand (' + r.map( ( o ) => o.A + ' ' + o.rail + ' mm' ).join( ', ' ) + ')', J( r ) );
      t.ok( picks.length >= 5 && picks.every( ( x ) => x.moved === 0 ), 'a part slid by hand stays where it was put when other parts are picked after it (' + picks.length + ' picks)', J( picks ) );
      t.ok( picks.every( ( x ) => x.ms <= 150 ), 'such a pick does not hold the page (' + picks.map( ( x ) => x.ms ).join( ', ' ) + ' ms, at most 150)', J( picks ) );
      t.ok( picks.every( ( x ) => ! x.in && ! x.idle && x.off <= 40 ), 'the part picked then goes to its place, or as near as it is free of the one that was slid (' + picks.map( ( x ) => x.off ).join( ', ' ) + ' mm off)', J( picks ) );
      // (arteries and veins on their own: there are ever more of them with every region that gets its vessels)
      t.ok( picks.every( ( x ) => x.other <= 20 && x.vessels <= 20 ), 'and the others open up around it as after any pick, but for the few that make room (' + picks.map( ( x ) => x.other ).join( ', ' ) + ' parts, at most 20, and ' + picks.map( ( x ) => x.vessels ).join( ', ' ) + ' arteries and veins, at most 20)', J( picks ) );
      t.ok( r.every( ( o ) => ! o.back.length && o.out ), 'the slid part picked again: its spread is as it was left, the part out on its rail', J( r ) );
      t.ok( r.every( ( o ) => ! o.home.length ), 'and sent back it stands as if it had never been moved', J( r ) );
      t.ok( r.every( ( o ) => o.put === 0 ), '"Put back" brings every part home', J( r ) );
      // What belongs to a part goes along with it: a lower jaw's teeth, the ear bones in a temporal bone. (Up to 11.7.0 the
      // jaw could not be slid at all with several layers on, its own teeth stood in its way; a maxilla left its teeth
      // behind.) A tooth picked in a jaw that was slid stays there, and the jaw opens up around it.
      const { ctx, page: q } = await t.open( '?section=skull&level=low' );
      await L.dismissHints( q );
      for ( const [ what, page ] of [ [ 'every layer on', p ], [ 'only bones on', q ] ] ) {
        const g = await page.evaluate( async () => {
          const app = window.skullApp, v = app.viewer, wait = ( ms ) => new Promise( ( ok ) => setTimeout( ok, ms ) );
          if ( app.spreadReady ) await app.spreadReady;
          v.renderer.render = () => {};
          const calm = async () => { for ( let i = 0, n = 0; i < 400 && n < 3; i ++ ) { await wait( 60 ); n = ! v._planJob && ! v._turn && ! v._ap.anim && ! v.tween && ! v._offT && ! v._apartWait ? n + 1 : 0; } };
          const at = ( k ) => ( v._ap.to.get( k ) || { toArray: () => [ 0, 0, 0 ] } ).toArray(), off = ( a, b ) => 1000 * Math.hypot( a[ 0 ] - b[ 0 ], a[ 1 ] - b[ 1 ], a[ 2 ] - b[ 2 ] ), all = () => [ ...v.parts.keys() ].map( ( k ) => [ k, at( k ) ] );
          const drawn = ( k ) => { const e = v.parts.get( k ).mesh.matrix.elements; return [ e[ 12 ], e[ 13 ], e[ 14 ] ]; }, pick = async ( id ) => { v.select( id ); await calm(); }, out = [];
          for ( const [ A, B ] of [ [ 'mandible', 'maxilla_r' ], [ 'temporal_bone_r', 'mandible' ] ] ) {
            v.setApart( false, 0 ); v.select( null ); await calm();
            const own = v._world().groupOf.get( A ).members.filter( ( k ) => v.parts.has( k ) ), together = () => own.every( ( k ) => off( at( k ), at( A ) ) < 0.001 );
            await pick( A );
            const o = { A, own: own.length, rail: v.rails.length ? Math.round( 1000 * v.rails[ 0 ].len ) : 0 }; out.push( o );
            if ( ! o.rail ) continue;
            const plain = all();
            v.railTo( 0, Math.min( 0.02, v.rails[ 0 ].len ) ); await calm();
            const slid = at( A ); o.slid = Math.round( off( slid, [ 0, 0, 0 ] ) ); o.along = together();
            v.setSpreadScale( 2 ); await calm(); o.slider = own.every( ( k ) => off( drawn( k ), drawn( A ) ) < 0.01 ) && off( drawn( A ), slid ) < 0.01; v.setSpreadScale( 1 ); await calm();
            await pick( B ); o.kept = together() && off( at( A ), slid ) < 0.001;
            await pick( own[ 0 ] ); o.member = { id: own[ 0 ], stays: off( at( own[ 0 ] ), slid ) < 0.001, rail: v.rails.length, opens: Math.round( off( at( A ), slid ) ), covered: Math.round( 100 * v._world().covered( ...v._coverArgs( v._eyeDir() ) ) ) };
            await pick( A ); o.again = together() && off( at( A ), slid ) < 0.001 && v.railState.i === 0;
            v.railHome( 0 ); await calm(); o.home = all().filter( ( [ , x ], i ) => off( x, plain[ i ][ 1 ] ) > 0.01 ).length;
            v.setApart( false, 0 ); await calm();
          }
          return out;
        } );
        t.ok( g.every( ( o ) => o.own >= 3 && o.rail >= 6 && o.slid >= 6 && o.along && o.slider ), what + ': what belongs to a part goes along when it is slid by hand (' + g.map( ( o ) => o.A + ' ' + o.slid + ' mm with ' + o.own ).join( ', ' ) + ')', J( g ) );
        t.ok( g.every( ( o ) => o.kept && o.again && o.home === 0 ), what + ': it stays with it when another part is picked, and goes home with it', J( g ) );
        t.ok( g.every( ( o ) => o.member?.stays && o.member.rail > 0 && o.member.opens >= 1 && o.member.covered <= 20 ), what + ': a tooth or an ear bone picked in a part that was slid stays there, and that part opens up around it (' + g.map( ( o ) => o.member?.id + ' ' + o.member?.opens + ' mm' ).join( ', ' ) + ')', J( g ) );
      }
      await ctx.close();
    }
  },
  {
    // (2026-12-23) found by going through the spread the way a person does, step after step in random order: a layer turned on, or "Show
    // all", with a part picked and spread around, buried that part under what came until the model was turned (the plan was made for the
    // parts drawn before); and after one slide by hand no later pick's spread followed a turn any more
    id: 'spreadshow', title: 'With several layers, what is turned on goes aside for the picked part at once, and the spread follows a turn also after a slide by hand', orientations: [ 'portrait' ],
    query: '?section=mix-skull-vertebral_column-pelvis-thorax-upper_limb-lower_limb--bone-muscle-ligament-nerve-vessel&level=low',
    async run( t ) {
      const one = await t.open( '?section=mix-skull-vertebral_column-pelvis-thorax-upper_limb-lower_limb--bone&level=low' );
      await Promise.all( [ L.dismissHints( t.page ), L.dismissHints( one.page ) ] );
      const look = async ( bones ) => {
        const app = window.skullApp, v = app.viewer, wait = ( ms ) => new Promise( ( ok ) => setTimeout( ok, ms ) );
        if ( app.spreadReady ) await app.spreadReady;
        v.renderer.render = () => {}; // (only places are read: no pictures drawn)
        const calm = async () => { for ( let i = 0, n = 0; i < 400 && n < 4; i ++ ) { await wait( 60 ); n = v.treesReady && ! v._planJob && ! v._turn && ! v._ap.anim && ! v.tween && ! v._offT && ! v._apartWait && ! v._focusWait ? n + 1 : 0; } };
        const at = ( k ) => ( v._ap.to.get( k ) || { toArray: () => [ 0, 0, 0 ] } ).toArray(), pct = ( x ) => Math.round( 100 * x );
        // how much of the selected part the others hide from where the eye is now, and how much they may
        // (in squares that fit the part, 1.5 mm for the smallest, as the planner measures: at 3 mm a small ligament's few squares count
        // as covered by what only stands beside it)
        const state = () => { const W = v._world(), F = Object.create( W ), sel = v.selected; F.R = { ...W.R, seeCell: Math.min( W.R.seeCell, Math.max( 0.0015, W.parts.get( sel ).R / 14 ) ) }; F._views = new Map();
          return { sel, covered: pct( F.covered( ...v._coverArgs( v._eyeDir() ) ) ), most: pct( v._coverMost() ), home: ! v._ap.to.has( sel ) }; };
        const start = async () => { v.setApart( false, 0 ); v.select( null ); v.view( 'home', 0 ); await calm(); };
        const out = { layer: [], all: [], hand: [] };
        for ( const [ id, layer ] of bones ? [] : [ [ 'femur_r', 'muscle' ], [ 'lig.cricotracheal', 'muscle' ], [ 'muscle.brachialis_r', 'bone' ] ] ) {
          await start(); v.setLayerOff( layer, true ); await calm();
          app.pickFromList( id ); await calm();
          const before = state(); v.setLayerOff( layer, false ); await calm();
          out.layer.push( { id, layer, before, after: state() } );
        }
        for ( const id of bones ? [] : [ 'larynx.arytenoid_cartilage_r', 'vertebra_t6' ] ) {
          await start(); v.setPartsHidden( [ ...v.parts.keys() ].filter( ( k ) => k !== id && v.parts.get( k ).def.layer === 'muscle' ), true ); await calm();
          app.pickFromList( id ); await calm();
          const before = state(); v.showAll(); await calm();
          out.all.push( { id, before, after: state() } );
        }
        await start(); app.pickFromList( 'humerus_r' ); await calm();
        if ( v.rails.length ) v.railTo( 0, Math.min( 0.03, v.rails[ 0 ].len ) );
        await calm();
        const put = at( 'humerus_r' );
        for ( const [ id, dirs ] of bones ? [ [ 'larynx.cricoid_cartilage', [ 'back', 'front' ] ], [ 'manubrium', [ 'back' ] ] ] : [ [ 'rib_5_r', [ 'back', 'front' ] ], [ 'lig.interclavicular_r', [ 'back' ] ] ] ) {
          app.pickFromList( id ); await calm();
          for ( const d of dirs ) {
            v.view( d ); await calm(); await wait( 300 ); await calm();
            const now = v._eyeDir(); // (laid out for this view, or looked at from it and found free)
            out.hand.push( { id, view: d, ...state(), eye: [ v._ap.eye, v._ap.looked?.eye ].some( ( e ) => e && e[ 0 ] * now[ 0 ] + e[ 1 ] * now[ 1 ] + e[ 2 ] * now[ 2 ] > 0.99 ), moved: + ( 1000 * Math.hypot( ...at( 'humerus_r' ).map( ( x, i ) => x - put[ i ] ) ) ).toFixed( 3 ) } );
          }
        }
        out.put = Math.round( 1000 * Math.hypot( ...put ) );
        await start(); out.back = v._ap.to.size;
        return out;
      };
      const r = await t.page.evaluate( look, false ), s = await one.page.evaluate( look, true );
      await one.ctx.close();
      const J = ( x ) => JSON.stringify( x ), free = ( x ) => x.covered <= x.most + 5 && x.home;
      t.ok( r.layer.every( ( x ) => x.after.sel === x.id && free( x.after ) ), 'a layer turned on: its parts go aside for the picked one (' + r.layer.map( ( x ) => x.id + ' ' + x.after.covered + '% covered, at most ' + x.after.most ).join( ', ' ) + ')', J( r.layer ) );
      t.ok( r.all.every( ( x ) => x.after.sel === x.id && free( x.after ) ), '"Show all": so do the parts that come back (' + r.all.map( ( x ) => x.id + ' ' + x.after.covered + '%, at most ' + x.after.most ).join( ', ' ) + ')', J( r.all ) );
      for ( const [ what, q ] of [ [ '', r ], [ 'only bones on: ', s ] ] ) {
        t.ok( q.put >= 6 && q.hand.length === 3 && q.hand.every( ( x ) => x.sel === x.id && x.eye && free( x ) ), what + 'after a slide by hand (' + q.put + ' mm) a later pick\'s spread follows a turn (' + q.hand.map( ( x ) => x.id + ' from the ' + x.view + ' ' + x.covered + '%, at most ' + x.most ).join( ', ' ) + ')', J( q.hand ) );
        t.ok( q.hand.every( ( x ) => x.moved === 0 ), what + 'and what was slid stays where it was put', J( q.hand ) );
        t.ok( q.back === 0, what + '"Put back" brings every part home', J( q.back ) );
      }
    }
  },
  {
    // (2026-12-23) with the slider not at ×1 a part jumped when it was picked (from twice as far to its own distance, in one frame), and
    // what had been slid by hand stood elsewhere as soon as another part was picked or the card was closed
    id: 'spreadscale', title: 'With the spread slider at ×2 nothing jumps when a part is picked, let go or put back, and a part slid by hand stays where it was put', orientations: [ 'portrait' ],
    query: '?section=mix-skull-vertebral_column-pelvis-thorax-upper_limb-lower_limb--bone-muscle-ligament-nerve-vessel&level=low',
    async run( t ) {
      const run = ( p, picks ) => p.evaluate( async ( picks ) => {
        const app = window.skullApp, v = app.viewer, wait = ( ms ) => new Promise( ( ok ) => setTimeout( ok, ms ) );
        if ( app.spreadReady ) await app.spreadReady;
        v.renderer.render = () => {}; // (only places are read: no pictures drawn)
        const calm = async () => { for ( let i = 0, n = 0; i < 400 && n < 3; i ++ ) { await wait( 60 ); n = v.treesReady && ! v._planJob && ! v._turn && ! v._ap.anim && ! v.tween && ! v._offT && ! v._apartWait && ! v._focusWait ? n + 1 : 0; } };
        // where every part is drawn; and the part that went farthest between two such lists (mm)
        const drawn = () => new Map( [ ...v.parts ].filter( ( [ , q ] ) => q.mesh ).map( ( [ k, q ] ) => [ k, q.mesh.matrix.elements.slice( 12, 15 ) ] ) );
        const went = ( a, b ) => { let mm = 0, who = ''; for ( const [ k, x ] of a ) { const y = b.get( k ), d = 1000 * Math.hypot( x[ 0 ] - y[ 0 ], x[ 1 ] - y[ 1 ], x[ 2 ] - y[ 2 ] ); if ( d > mm ) { mm = d; who = k; } } return { mm: + mm.toFixed( 2 ), who }; };
        const only = ( k, m ) => new Map( [ [ k, m.get( k ) ] ] );
        await calm(); v.setSpreadScale( 2 );
        // the first step of every way, right after it set off (nothing has gone any way yet), and how far it goes
        const out = { steps: [], far: [] }, aim = v._apartAim;
        v._apartAim = function ( ...a ) { const was = drawn(), r = aim.apply( this, a ); if ( this._ap.anim ) { this._stepApart( this._ap.anim.t0 + 0.01 ); out.steps.push( { to: a[ 0 ], ...went( was, drawn() ) } ); } return r; };
        const pick = async ( id ) => { const was = drawn(); v.select( id ); await calm(); out.far.push( { id, sel: v.selected, ...went( was, drawn() ) } ); };
        const [ slid, ...next ] = picks;
        for ( const id of next ) await pick( id );
        await pick( slid );
        out.rail = v.rails.length ? Math.round( 1000 * v.rails[ 0 ].len ) : 0;
        if ( out.rail ) v.railTo( 0, Math.min( 0.02, v.rails[ 0 ].len ) );
        await calm();
        const put = drawn(); out.put = Math.round( 1000 * Math.hypot( ...put.get( slid ) ) ); out.stays = [];
        for ( const id of next.slice( 0, 2 ) ) { await pick( id ); out.stays.push( went( only( slid, put ), drawn() ).mm ); }
        const two = drawn(); v.setSpreadScale( 3 ); await calm(); out.slider = { slid: went( only( slid, put ), drawn() ).mm, others: went( two, drawn() ).mm }; v.setSpreadScale( 2 ); await calm();
        // (the card closed, and the parts drawn once more: nobody has asked for anything to move)
        const shut = drawn(); v.select( null ); v._apartShow( 1, v._ap.cur, v._ap.u ); await calm(); out.shut = went( shut, drawn() );
        v.setApart( false ); await calm(); out.home = went( drawn(), new Map( [ ...drawn().keys() ].map( ( k ) => [ k, [ 0, 0, 0 ] ] ) ) ); v.setSpreadScale( 1 );
        return out;
      }, picks );
      const small = await t.open( '?section=upper_limb&level=low' );
      await Promise.all( [ L.dismissHints( t.page ), L.dismissHints( small.page ) ] );
      const J = ( x ) => JSON.stringify( x ), all = [ [ 'every layer', await run( t.page, [ 'humerus_r', 'scapula_r', 'muscle.biceps_brachii_r', 'rib_5_r' ] ) ], [ 'bones only', await run( small.page, [ 'capitate_r', 'humerus_r', 'scaphoid_r', 'ulna_r' ] ) ] ];
      await small.ctx.close();
      for ( const [ what, r ] of all ) {
        const worst = r.steps.reduce( ( a, x ) => ( x.mm > a.mm ? x : a ), { mm: 0, who: '' } );
        t.ok( r.far.every( ( x ) => x.sel === x.id && x.mm > 5 ) && r.rail >= 6 && r.put >= 6, what + ': the parts are picked, the others go, and one is slid by hand (' + r.put + ' mm)', J( r ) );
        t.ok( r.steps.length > r.far.length && worst.mm < 0.1, what + ': every part sets off from where it stands (the first step of ' + r.steps.length + ' ways: ' + worst.mm + ' mm at most)', J( r.steps ) );
        t.ok( r.stays.every( ( x ) => x === 0 ) && r.slider.slid === 0 && r.slider.others > 5, what + ': what was slid by hand stays where it was put, at later picks and when the slider moves the others', J( [ r.stays, r.slider ] ) );
        t.ok( r.shut.mm === 0 && r.home.mm === 0, what + ': closing the card moves nothing, and "Put back" brings every part home', J( [ r.shut, r.home ] ) );
      }
    }
  },
  {
    // (2026-12-23) with several layers on, the plans and the solids they are made with are the work of a worker beside the page
    // (js/spread_worker.js): with every region on they took the page 0.1 to 1 s a pick, and seven seconds after it opened, in
    // turns between its frames. The parts must stand where the page's own plans put them, and where no worker is to be had the
    // page must go on by itself
    id: 'spreadbeside', title: 'With every layer on, the spread is worked out beside the page: the same places, and by the page itself where that cannot be', orientations: [ 'portrait' ],
    query: '?section=mix-skull-vertebral_column-pelvis-thorax-upper_limb-lower_limb--bone-muscle-ligament-nerve-vessel&level=low',
    async run( t ) {
      const walk = async ( p ) => {
        await L.dismissHints( p );
        return p.evaluate( async () => {
          const app = window.skullApp, v = app.viewer, wait = ( ms ) => new Promise( ( ok ) => setTimeout( ok, ms ) ), { plansState } = await import( './js/spread_plans.js' );
          if ( app.spreadReady ) await app.spreadReady;
          v.renderer.render = () => {}; // (only places and times are read: no pictures drawn)
          // the longest the page is held by one turn of the spread's work
          let held = [ 0, '' ];
          for ( const f of [ '_apartAim', '_planBeside', '_turnBeside', '_tapBeside', '_sendShapes', '_planMade' ] ) { const was = v[ f ]; v[ f ] = function ( ...a ) { const t0 = performance.now(); try { return was.apply( this, a ); } finally { const ms = performance.now() - t0; if ( ms > held[ 0 ] ) held = [ Math.round( ms ), f ]; } }; }
          for ( let i = 0; i < 1200 && ( v._solidsBusy || ! v.treesReady ); i ++ ) await wait( 25 );
          const hash = ( s ) => { let h = 5381; for ( let i = 0; i < s.length; i ++ ) h = ( h * 33 ^ s.charCodeAt( i ) ) >>> 0; return h.toString( 36 ); };
          // (the worker makes the solids ahead, too)
          for ( let i = 0; i < 400 && plansState() === 'worker'; i ++ ) await wait( 50 );
          const out = { state: plansState(), steps: [], loose: [] };
          // once the model is calm: where every part stands, its rails, what is spread
          const say = async ( name ) => {
            let n = 0;
            for ( let i = 0; i < 400 && n < 3; i ++ ) { await wait( 60 ); n = ! v._planJob && ! v._turn && ! v._ap.anim && ! v.tween && ! v._offT && ! v._apartWait && ! v._glide ? n + 1 : 0; }
            if ( n < 3 ) out.loose.push( name );
            const a = v._ap, to = [ ...a.to ].map( ( [ k, x ] ) => k + x.toArray().map( ( q ) => q.toFixed( 7 ) ).join() ).sort();
            out.steps.push( name + ': ' + [ v.selected, a.on, to.length, hash( to.join() ), v.rails.map( ( r ) => r.len.toFixed( 5 ) + r.dir.toArray().map( ( x ) => x.toFixed( 5 ) ) ), a.rail.i, a.rail.t ].join( ' ' ) );
          };
          const face = ( theta ) => v.flyTo( { theta, phi: 1.4, radius: v.fitDistance() * 0.95, target: v.homeTarget() }, 0 );
          face( - 0.5 ); await say( 'opened' );
          v.select( 'femur_r' ); await say( 'femur' );
          face( 2.4 ); await say( 'turned to the back' );
          v.select( 'muscle.vastus_medialis_r' ); await say( 'vastus medialis' );
          face( - 0.5 ); await say( 'turned to the front' );
          v.railTo( 0, 0.02 ); await say( 'slid by hand' );
          v.select( 'femur_r' ); await say( 'the femur after it' );
          face( 2.4 ); await say( 'turned after it' );
          face( - 0.5 ); await say( 'and back' );
          v.select( 'muscle.vastus_medialis_r' ); await say( 'the vastus again' );
          v.setApart( false, 0 ); await say( 'put back' );
          v.select( 'rib_5_r' ); await say( 'rib' );
          v.select( 'hip_bone_r' ); await wait( 20 ); v.setHidden( 'femur_r', true ); await say( 'hip bone, the femur hidden meanwhile' );
          v.setHidden( 'femur_r', false ); await say( 'shown again' );
          v.select( 'scapula_r' ); await wait( 5 ); face( 1.2 ); await say( 'scapula, turned meanwhile' );
          v.select( 'mandible' ); await wait( 5 ); v.select( 'sacrum' ); await wait( 5 ); v.select( 'humerus_r' ); await say( 'three picks at once' );
          // (a sheet of cartilage goes with its bone; picked, it is planned for as a part of its own)
          const sheet = [ ...( v.riders?.on.keys() || [] ) ].find( ( k ) => v.riders.on.get( k ).includes( 'femur_r' ) );
          if ( sheet ) { v.select( sheet ); await say( 'the cartilage ' + sheet ); v.select( 'femur_r' ); await say( 'the femur under it' ); }
          // (a bone that is off has its place in the plan while the cartilage on it is drawn, but it covers nothing: a turn asks
          // both. Until the walk through random steps of 2026-12-23 the worker laid the parts out anew where they were in sight)
          v.setLayerOff( 'bone', true ); v.setLayerOff( 'muscle', true );
          for ( const id of [ 'lig.trapezoid_r', 'nerve.maxillary_l' ] ) { face( - 0.5 ); await say( 'to the front' ); v.select( id ); await say( id + ', bones and muscles off' ); face( 2.4 ); await say( id + ' from the back' ); }
          return { ...out, end: plansState(), solids: v._world()._solid.size, parts: v._world().parts.size, held };
        } );
      };
      const a = await walk( t.page ), others = await Promise.all( [ 'main', 'broken' ].map( async ( how ) => { const o = await t.open( this.query + '&plans=' + how ), r = await walk( o.page ); await o.ctx.close(); return r; } ) );
      const [ m, x ] = others, unlike = ( r ) => a.steps.filter( ( s, i ) => s !== r.steps[ i ] ).map( ( s, i ) => s.slice( 0, 120 ) );
      t.ok( a.end.startsWith( 'worker' ), 'the plans are asked of a worker (' + a.parts + ' parts)', a.state + ', at the end ' + a.end );
      t.ok( a.solids === 0 && a.state === 'worker, ' + a.parts + ' solids made', 'which has made all the solids before the first pick; the page makes none', a.state + ', on the page ' + a.solids );
      t.ok( [ a, m, x ].every( ( r ) => ! r.loose.length ), 'every step comes to its end', JSON.stringify( [ a.loose, m.loose, x.loose ] ) );
      t.ok( a.steps.length >= 14 && m.end.startsWith( 'page' ) && ! unlike( m ).length, 'the parts stand where the page\'s own plans put them, after each of ' + a.steps.length + ' steps (picks, turns, a slide by hand, parts hidden and the view turned meanwhile, a sheet of cartilage, layers off)', m.end + ': ' + unlike( m ).slice( 0, 4 ).join( '; ' ) );
      t.ok( x.end.startsWith( 'page' ) && x.solids > 0 && ! unlike( x ).length, 'without a worker the page works them out by itself, the same (' + x.end.slice( 0, 60 ) + ')', unlike( x ).slice( 0, 4 ).join( '; ' ) );
      t.ok( a.held[ 0 ] <= 50, 'the page is never held by the spread (longest turn ' + a.held[ 0 ] + ' ms, at most 50)', a.held.join( ' ' ) );
    }
  },
  {
    // the person (2026-12-18): "Add all joints to everything". Generic: every ready region. Every joint of
    // content/joints.json whose bones are in the view: each of its movements turns the bones past the joint
    // (and only keeps them whole: the joint's own centre stays within the joint), the joint's bone on the
    // near side stays put, and stopping puts every part back exactly. A joint card shows its movements.
    id: 'joints', title: 'Every joint moves: each movement turns the right bones and everything goes back to rest', orientations: [ 'portrait' ],
    async run( t ) {
      const ids = await t.page.evaluate( () => ( window.__skull?.registry?.regions || [] ).filter( ( r ) => r.status === 'ready' ).map( ( r ) => r.id ) );
      let shot = 0, total = 0;
      for ( const id of ids ) {
        const { ctx, page } = await t.open( '?section=' + id );
        const r = await page.evaluate( async () => {
          const app = window.skullApp, v = app.viewer;
          const wait = ( ms ) => new Promise( ( ok ) => setTimeout( ok, ms ) );
          for ( let i = 0; i < 100 && ! app.joints; i ++ ) await wait( 100 );
          if ( ! app.joints ) return { none: true };
          app.joints.load();
          for ( let i = 0; i < 100 && ! app.joints.data; i ++ ) await wait( 100 );
          const d = app.joints.data;
          if ( ! d ) return { none: true };
          const rest = new Map( [ ...v.parts ].filter( ( [ , p ] ) => p.mesh ).map( ( [ k, p ] ) => [ k, p.mesh.matrix.toArray() ] ) );
          const bad = [], names = [];
          let played = 0, joints = 0;
          for ( const [ jid, j ] of Object.entries( d.joints ) ) {
            if ( ! ( j.motions || [] ).length || ! ( j.moving || [] ).some( ( b ) => v.parts.get( b )?.mesh ) ) continue;
            joints ++;
            for ( const mid of j.motions ) {
              const m = d.motions[ mid ];
              for ( const l of [ 'vi', 'en' ] ) if ( ! m.name?.[ l ] ) names.push( mid + ' has no ' + l + ' name' );
              if ( m.range?.agreed && new Set( m.range.agreed.sources ).size < 2 ) bad.push( mid + ': a range shown with one source' );
              // (held at its far end: a movement played back to the rest position is at its far end at the start)
              app.joints.hold( [ mid ], Math.abs( m.to ) >= Math.abs( m.from ) ? 1 : 0 );
              played ++;
              const turn = Math.max( Math.abs( m.to ), Math.abs( m.from ) );
              for ( const b of m.moving || j.moving ) { // (a movement of its own bones: the clavicle rolling on the spot)
                const p = v.parts.get( b );
                if ( ! p?.mesh ) continue;
                const e = p.mesh.matrix.elements, same = rest.get( b ).every( ( x, i ) => Math.abs( x - e[ i ] ) < 1e-9 );
                // (a costal cartilage bends between its rib and the sternum instead of turning: js/muscle_motion.js)
                if ( same && turn > 0.01 && ! p.mesh.geometry.userData.bent ) bad.push( mid + ': ' + b + ' did not move' );
                if ( e.some( ( x ) => ! Number.isFinite( x ) ) ) bad.push( mid + ': ' + b + ' has a broken position' );
              }
              // (what goes along with it by itself: the kneecap as the knee bends)
              const along = new Set( ( m.with || [] ).flatMap( ( x ) => d.motions[ x ]?.kind === 'follow' ? d.motions[ x ].moving || [] : [] ) );
              for ( const b of j.bones ) if ( ! j.moving.includes( b ) && v.parts.get( b )?.mesh ) {
                const e = v.parts.get( b ).mesh.matrix.elements, still = rest.get( b ).every( ( x, i ) => Math.abs( x - e[ i ] ) < 1e-9 );
                if ( ! still && ! along.has( b ) ) bad.push( mid + ': ' + b + ' (the near side) moved' );
                if ( still && along.has( b ) ) bad.push( mid + ': ' + b + ' did not go along' );
              }
            }
          }
          app.joints.stop();
          for ( const [ k, p ] of v.parts ) if ( p.mesh && ! rest.get( k ).every( ( x, i ) => Math.abs( x - p.mesh.matrix.elements[ i ] ) < 1e-12 ) ) bad.push( k + ' not back at rest after stop' );
          return { joints, played, bad, names };
        } );
        if ( r.none ) { t.ok( false, id + ': the joints file loads' ); await ctx.close(); continue; }
        total += r.joints;
        t.ok( ! r.bad.length, id + ': ' + r.joints + ' joints, ' + r.played + ' movements played and put back', r.bad.slice( 0, 8 ).join( '; ' ) );
        t.ok( ! r.names.length, id + ': every movement has a Vietnamese and an English name', r.names.slice( 0, 5 ).join( '; ' ) );
        // a joint's card lists its movements; a button plays one
        const card = await page.evaluate( async () => {
          const app = window.skullApp, v = app.viewer, d = app.joints.data;
          const wait = ( ms ) => new Promise( ( ok ) => setTimeout( ok, ms ) );
          await app.featuresReady;
          const f = app.landmarks;
          if ( ! f ) return null;
          for ( const e of f.byId.values() ) {
            const cid = e.card?.id || e.id;
            const j = Object.values( d.joints ).find( ( x ) => ( x.card === cid || x.cards?.includes( cid ) ) && x.bones.includes( e.part ) && ( x.motions || [] ).length && x.moving.some( ( b ) => v.parts.get( b )?.mesh ) );
            if ( ! j || ! v.parts.get( e.part )?.mesh ) continue;
            app.pickFromList( e.part ); await wait( 600 );
            if ( ! f.select( e.id ) ) continue; // (a card under "All" while the list shows Core)
            await wait( 1500 );
            const box = document.getElementById( 'joint-moves' );
            const buttons = box ? [ ...box.querySelectorAll( '.joint-move' ) ] : [];
            const moving = v.parts.get( j.moving.find( ( b ) => v.parts.get( b )?.mesh ) );
            const before = moving.mesh.matrix.toArray();
            // (it starts within a frame or two; a busy machine without a GPU needs up to a second for one)
            const still = () => before.every( ( x, i ) => Math.abs( x - moving.mesh.matrix.elements[ i ] ) < 1e-9 );
            buttons[ 0 ]?.click(); await wait( 900 );
            for ( let i = 0; i < 50 && still(); i ++ ) await wait( 100 );
            const moved = ! still();
            // (2026-12-23) one that starts away from rest (the bent knee is straightened) goes there first, not in one jump
            const starts = Object.values( d.joints ).filter( ( x ) => ( x.card === cid || x.cards?.includes( cid ) ) && x.bones.includes( e.part ) ).flatMap( ( x ) => x.motions || [] ).filter( ( m ) => d.motions[ m ].from ).map( ( m ) => d.motions[ m ].kind );
            const away = buttons.slice( 1 ).find( ( b ) => starts.includes( b.dataset.kind ) ), leads = [];
            if ( away ) {
              const { MuscleMotion } = await import( performance.getEntriesByType( 'resource' ).map( ( x ) => x.name ).find( ( n ) => n.includes( 'muscle_motion.js' ) ) ), set = MuscleMotion.prototype.set;
              MuscleMotion.prototype.set = function () { leads.push( this.lead ); return set.apply( this, arguments ); };
              away.click();
              for ( let i = 0; i < 100 && leads.length < 2; i ++ ) await wait( 50 );
              MuscleMotion.prototype.set = set;
            }
            const text = box?.innerText || '';
            v.select( null ); await wait( 300 );
            // (at rest and not spread: the part's own place, whatever the spread had done before the movement)
            const back = [ 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1 ].every( ( x, i ) => Math.abs( x - moving.mesh.matrix.elements[ i ] ) < 1e-12 );
            return { id: e.id, buttons: buttons.length, moved, away: away?.dataset.kind, lead: leads[ 0 ], back, text, now: [ ...moving.mesh.matrix.elements ].map( ( x ) => + x.toFixed( 4 ) ).join( ' ' ), sel: v.selected };
          }
          return null;
        } );
        if ( card ) {
          t.ok( card.buttons > 0, id + ': the card of ' + card.id + ' lists its movements (' + card.buttons + ')' );
          t.ok( card.moved, id + ': a movement button moves the model' );
          if ( card.away ) t.ok( card.lead < 0.5, id + ': ' + card.away + ' starts away from rest and goes there first', card.id + ': ' + card.lead );
          t.ok( card.back, id + ': closing the selection puts the model back at rest', card.id + ' ' + card.now + ' sel ' + card.sel );
          t.ok( ! /[A-Za-z]{4,} of the|joint_/.test( card.text ), id + ': the movements block is in the page language', card.text.slice( 0, 120 ) );
        }
        if ( shot < 2 && r.joints ) { shot ++; await t.shot( 'joints-' + id, page ); }
        await ctx.close();
      }
      t.ok( total >= 60, 'joints with movements across the regions (' + total + ')' );
    },
  },
  {
    // (2026-12-22) A joint's movement takes its muscles from the view's motion files: those that make it shorten and turn red,
    // their opposites are stretched (js/joint_motion.js). A view of several regions has a file for each, and the skull's own
    // muscles come in two (the head's and the neck's). The list was asked for as one address, which there is not, so in
    // those views a joint moved its bones and no muscle took part. Looked at with one, two and three files.
    id: 'jointmuscles', title: 'A joint\'s movement has its muscles, also in a view with several motion files', orientations: [ 'portrait' ],
    async run( t ) {
      const ARM = 'mix-thorax-upper_limb--bone-muscle', VIEWS = [ 'mix-lower_limb--bone-muscle', 'mix-skull--bone-muscle', 'mix-thorax-pelvis--bone-muscle', 'mix-skull-vertebral_column--bone-muscle', ARM ];
      let most = 0, shot = false;
      for ( const id of VIEWS ) {
        const { ctx, page } = await t.open( '?section=' + id );
        const r = await page.evaluate( async () => {
          const app = window.skullApp, v = app.viewer;
          const wait = ( ms ) => new Promise( ( ok ) => setTimeout( ok, ms ) );
          for ( let i = 0; i < 100 && ! app.joints; i ++ ) await wait( 100 );
          if ( ! app.joints ) return { none: true };
          app.joints.load();
          for ( let i = 0; i < 100 && ! app.joints.data; i ++ ) await wait( 100 );
          const d = app.joints.data;
          if ( ! d ) return { none: true };
          // (the muscles come in a moment after the joints)
          for ( let i = 0; i < 100 && ! d.muscles; i ++ ) await wait( 100 );
          // what the view's own files say (a later file's entry for a muscle goes over an earlier one's, as in js/motion_ui.js)
          const urls = [].concat( app.section?.motionsUrl || [] );
          const files = await Promise.all( urls.map( ( u ) => fetch( u, { cache: 'no-cache' } ).then( ( x ) => ( x.ok ? x.json() : null ) ).catch( () => null ) ) );
          const want = new Map(), bad = [], played = [], same = ( a, b ) => JSON.stringify( a ) === JSON.stringify( b );
          files.forEach( ( f, i ) => { if ( ! f ) bad.push( urls[ i ] + ' does not load' ); else for ( const [ k, list ] of Object.entries( f.muscles || {} ) ) if ( v.parts.has( k ) ) want.set( k, list ); } );
          for ( const [ k, list ] of want ) if ( ! same( d.muscles?.[ k ], list ) ) bad.push( k + ( d.muscles?.[ k ] ? ' has another list of movements' : ' is not known to the joints' ) );
          // (2026-12-23) and all else the files say of a muscle: who helps, which bones carry it, which muscles it pulls on
          const own = await fetch( 'content/joints.json' ).then( ( x ) => x.json() ), rest = {};
          for ( const f of files ) for ( const [ k, x ] of Object.entries( f || {} ) ) if ( ! ( k in own ) && x && typeof x === 'object' && ! Array.isArray( x ) ) rest[ k ] = { ...rest[ k ], ...x };
          for ( const [ k, x ] of Object.entries( rest ) ) for ( const id of Object.keys( x ) ) if ( ! same( d[ k ]?.[ id ], x[ id ] ) ) { bad.push( '"' + k + '" of ' + id + ' is not known to the joints' ); break; }
          // one movement for each file: a muscle of it that makes a movement of a joint of this view turns red with it
          for ( let i = 0; i < files.length; i ++ ) {
            let found = null;
            for ( const [ k, list ] of Object.entries( files[ i ]?.muscles || {} ) ) {
              if ( ! v.parts.get( k )?.mesh || ! same( want.get( k ), list ) ) continue;
              const mid = list.find( ( m ) => d.motions[ m ] && ( d.motions[ m ].moving || d.joints[ d.motions[ m ].joint ]?.moving || [] ).some( ( b ) => v.parts.get( b )?.mesh ) );
              if ( mid ) { found = [ k, mid ]; break; }
            }
            if ( ! found ) { played.push( { file: urls[ i ], none: true } ); continue; }
            app.joints.hold( [ found[ 1 ] ], 1 );
            await wait( 300 );
            played.push( { file: urls[ i ], muscle: found[ 0 ], motion: found[ 1 ], red: ( v.tinted || [] ).includes( found[ 0 ] ) } );
          }
          const last = played.filter( ( x ) => ! x.none ).pop();
          return { files: urls.length, known: want.size, bad, played, last };
        } );
        if ( r.none ) { t.ok( false, id + ': the joints file loads' ); await ctx.close(); continue; }
        most = Math.max( most, r.files );
        t.ok( r.known > 0 && ! r.bad.length, id + ': the joints know the ' + r.known + ' muscles of its ' + ( r.files > 1 ? r.files + ' motion files' : 'motion file' ), r.bad.slice( 0, 6 ).join( '; ' ) );
        const went = r.played.filter( ( x ) => ! x.none ), plain = went.filter( ( x ) => ! x.red );
        t.ok( went.length > 0 && ! plain.length, id + ': a muscle turns red with a joint\'s movement that it makes, one of each file (' + went.map( ( x ) => x.muscle.replace( 'muscle.', '' ) + ' with ' + x.motion ).join( ', ' ) + ')',
          plain.map( ( x ) => x.muscle + ' stays as it is with ' + x.motion ).join( '; ' ) );
        if ( ! shot && r.files > 1 && r.last ) { shot = true; await t.shot( 'jointmuscles-' + id, page ); }
        // (2026-12-23) the shoulder's button raises the arm: the muscles that raise it turn red, and those of the arm go with it. Their
        // helpers were left out, so none turned red, and the ribs held on to the biceps, which hung up to 13 cm off the arm.
        if ( id === ARM ) {
          const a = await page.evaluate( async () => {
            const app = window.skullApp, v = app.viewer, off = {};
            app.joints.hold( [ 'glenohumeral_abduction' ], 1 );
            await new Promise( ( ok ) => setTimeout( ok, 400 ) );
            const B = v.parts.get( 'humerus_r' ).mesh.matrix, V = v.camera.position.constructor, P = new V(), Q = new V();
            for ( const k of [ 'muscle.biceps_brachii_r', 'muscle.triceps_brachii_r', 'muscle.brachialis_r' ] ) {
              const m = v.parts.get( k ).mesh, now = m.geometry.getAttribute( 'position' ).array, rest = m.geometry.userData.bent && m.geometry.userData.restPos || now, top = v.parts.get( 'humerus_r' ).def.bbox.max[ 1 ];
              off[ k ] = 0;
              for ( let i = 0; i < now.length; i += 3 ) if ( rest[ i + 1 ] < top - 0.2 ) off[ k ] = Math.max( off[ k ], P.fromArray( rest, i ).applyMatrix4( B ).distanceTo( Q.fromArray( now, i ).applyMatrix4( m.matrix ) ) );
            }
            return { red: [ 'muscle.deltoid_r', 'muscle.supraspinatus_r' ].filter( ( k ) => ( v.tinted || [] ).includes( k ) ), off, turned: B.elements[ 0 ] };
          } );
          t.ok( a.turned < 0.9 && a.red.length === 2, id + ': the deltoid and the supraspinatus turn red as the shoulder raises the arm', 'red: ' + ( a.red.join( ', ' ) || 'neither' ) );
          const far = Object.entries( a.off ).filter( ( [ , x ] ) => x > 0.015 );
          t.ok( ! far.length, id + ': from the middle of the arm down its own muscles go up with it', far.map( ( [ k, x ] ) => k + ' is ' + Math.round( x * 1000 ) + ' mm off the arm' ).join( '; ' ) );
          await t.shot( 'jointmuscles-arm', page );
        }
        const after = await page.evaluate( async () => { const v = window.skullApp.viewer; window.skullApp.joints.stop(); await new Promise( ( ok ) => setTimeout( ok, 300 ) ); return ( v.tinted || [] ).length; } );
        t.ok( after === 0, id + ': no muscle keeps the colour when the movement is over', after + ' still coloured' );
        t.ok( ! page.problems.length, id + ': no errors, nothing asked for that does not exist', page.problems.slice( 0, 5 ).join( ' | ' ) );
        await ctx.close();
      }
      t.ok( most >= 2, 'a view with several motion files was among them (' + most + ')' );
    },
  },
  {
    // (2026-12-23) The buttons on a joint's card, pressed one after the other: every shown muscle, tendon sheet and cartilage goes with
    // its bones. In 11.4.0 the biceps' sheet and the palmaris longus stayed where they were while the elbow bent, up to 48 cm off, and
    // since 11.3.0 the nose and the ears stood in the air when the head moved, with the face drawn out into strings: the checks
    // of the muscles' Plays do not press these buttons, and no check looked at a cartilage. tests/ipad/joints_fn.mjs says what is
    // measured. The arm and the leg whole, a part of the trunk's and the neck's buttons (all: tests/joint_buttons.mjs).
    id: 'jointbuttons', title: 'At every button on a joint\'s card the shown muscles, tendon sheets and cartilages go with their bones', orientations: [ 'portrait' ],
    async run( t ) {
      const HEAD = 'mix-skull-vertebral_column--bone-muscle';
      const VIEWS = [ [ 'mix-upper_limb--bone-muscle', 1, 'elbow_flexion' ], [ 'mix-pelvis-lower_limb--bone-muscle', 1, 'knee_flexion' ], [ 'mix-vertebral_column-thorax-pelvis--bone-muscle', 6 ], [ HEAD, 6, 'atlanto_axial_rotation_right' ] ];
      for ( const [ sec, n, see ] of VIEWS ) {
        const { ctx, page } = await t.open( '?section=' + sec + '&level=medium' );
        await L.dismissHints( page );
        await page.waitForFunction( () => window.skullApp?.viewer?.level && window.skullApp.joints && [ ...window.skullApp.viewer.parts.keys() ].some( ( k ) => k.startsWith( 'muscle.' ) ), null, { timeout: 240000 } ).catch( () => {} );
        await page.waitForTimeout( 2500 );
        if ( see ) {
          await page.evaluate( async ( id ) => { const J = window.skullApp.joints; J.load(); for ( let i = 0; i < 200 && ! J.data?.muscles; i ++ ) await new Promise( ( ok ) => setTimeout( ok, 50 ) ); J.hold( [ id ], 1 ); }, see );
          await page.waitForTimeout( 1500 ); await t.shot( 'jointbuttons-' + see, page );
        }
        await page.evaluate( () => { window.skullApp.viewer.renderer.render = () => {}; } );   // (places are measured here, not pictures)
        const r = await page.evaluate( jointButtons, { limits: LIMITS, part: [ 1, n ] } );
        if ( r.none ) { t.ok( false, sec + ': the joints and their buttons are there' ); await ctx.close(); continue; }
        t.ok( r.buttons >= ( n > 1 ? 20 : 50 ) && r.held > 40, sec + ': ' + r.buttons + ' of ' + r.of + ' buttons pressed, ' + r.parts + ' muscles and cartilages looked at, ' + r.held + ' of them with an end on a bone' );
        const say = ( l ) => l.filter( ( x ) => ! KNOWN[ x[ 1 ] ] ).sort( ( a, b ) => b[ 2 ] - a[ 2 ] ).slice( 0, 6 ).map( ( [ m, id, mm, bone ] ) => id + ' ' + mm + ' mm (' + bone + ') with ' + m ).join( '; ' );
        const known = [ ...new Set( [ ...r.ends, ...r.away ].map( ( x ) => x[ 1 ] ).filter( ( id ) => KNOWN[ id ] ) ) ];
        t.ok( ! say( r.ends ), sec + ': every end stays on its bone', say( r.ends ) );
        t.ok( ! say( r.away ), sec + ': nothing stays behind or goes astray' + ( known.length ? ' (known: ' + known.join( ', ' ) + ')' : '' ), say( r.away ) );
        if ( sec === HEAD ) {
          // the same lists move the bones in the muscles' own Plays: there the nose and the ears go with the skull too
          for ( const id of [ 'muscle.sternocleidomastoid_r', 'muscle.splenius_capitis_l' ] ) {
            const off = await page.evaluate( async ( id ) => {
              const app = window.skullApp, v = app.viewer, wait = ( ms ) => new Promise( ( ok ) => setTimeout( ok, ms ) );
              app.pickFromList( id );
              let g = null; for ( let i = 0; i < 100 && ! ( g = document.getElementById( 'motion-range' ) ); i ++ ) await wait( 50 );
              if ( ! g ) return null;
              g.value = '1'; g.dispatchEvent( new Event( 'input' ) ); await wait( 800 );
              const M = v.parts.get( 'maxilla_r' ).mesh.matrix.elements, turned = Math.max( ...M.map( ( x, i ) => Math.abs( x - ( i % 5 ? 0 : 1 ) ) ) );
              const parts = [ ...v.parts ].filter( ( [ k, q ] ) => /^(nose|ear)\./.test( k ) && q.mesh );
              return { turned, n: parts.length, behind: parts.filter( ( [ , q ] ) => q.mesh.matrix.elements.some( ( x, i ) => Math.abs( x - M[ i ] ) > 1e-5 ) ).map( ( [ k ] ) => k ) };
            }, id );
            t.ok( !! off && off.turned > 0.1 && off.n >= 7 && ! off.behind.length, sec + ': in the Play of ' + id + ' the nose and the ears go with the head (' + off?.n + ' parts)', off ? off.behind.join( ', ' ) : 'no Play' );
          }
        }
        t.ok( ! page.problems.length, sec + ': no errors, nothing asked for that does not exist', page.problems.slice( 0, 5 ).join( ' | ' ) );
        await ctx.close();
      }
    },
  },
  {
    // "See inside" (2026-12-21/22): every cut view opens from the card of each part that names it, its Close button
    // can be tapped also while the parts panel is open (9.26.0: it sat under the panel), and Close goes back to the
    // part.
    id: 'inside', title: 'See inside: every cut view opens from its part, Close stays in reach and goes back', orientations: [ 'portrait' ],
    async run( t ) {
      const cuts = await t.page.evaluate( () => ( window.__skull?.registry?.regions || [] ).filter( ( r ) => Array.isArray( r.cut_of ) ).map( ( r ) => ( { id: r.id, home: r.cut_home, parts: r.cut_of, label: r.label } ) ) );
      t.ok( cuts.length >= 7, 'the registry has the cut views (' + cuts.map( ( c ) => c.id ).join( ', ' ) + ')' );
      const reach = ( page ) => page.evaluate( () => {
        const b = document.getElementById( 'cut-back' ), r = b.getBoundingClientRect();
        const hit = document.elementFromPoint( r.left + r.width / 2, r.top + r.height / 2 );
        return { ok: !! hit && b.contains( hit ), drawer: ! document.getElementById( 'parts-drawer' ).hidden, at: Math.round( r.left ) + ',' + Math.round( r.top ) };
      } );
      for ( const c of cuts ) {
        if ( process.env.INSIDE_TRACE ) console.log( Date.now() % 1000000, c.id );
        const part = c.parts[ 0 ];
        const { ctx, page } = await t.open( '?section=' + c.home + '&select=' + part );
        await L.dismissHints( page );
        const shown = await L.visible( page, '#btn-inside' );
        t.ok( shown, c.id + ': the card of ' + part + ' has the See inside button' );
        if ( shown ) {
          // the parts panel open before the view opens (as when the part was found by the search)
          await L.setList( page, true );
          await page.evaluate( () => document.getElementById( 'btn-inside' ).click() );
          await page.waitForFunction( ( id ) => new URL( location.href ).searchParams.get( 'section' ) === id, c.id, { timeout: 30000 } ).catch( () => {} );
          await L.waitReady( page );
          const title = await page.evaluate( () => document.querySelector( '#section-btn .section-name' )?.textContent.trim() );
          t.ok( title === c.label.vi, c.id + ': the view is named in the page language', title );
          await L.setList( page, true );
          const open = await reach( page );
          t.ok( open.drawer && open.ok, c.id + ': Close can be tapped while the parts panel is open', JSON.stringify( open ) );
          if ( c === cuts[ 0 ] ) await t.shot( 'inside-panel-open', page );
          await L.setList( page, false );
          const shut = await reach( page );
          t.ok( ! shut.drawer && shut.ok, c.id + ': Close can be tapped with the panel closed', JSON.stringify( shut ) );
          t.ok( !! await L.bonePoint( page ), c.id + ': the cut model is drawn' );
          await page.tap( '#cut-back' );
          await page.waitForFunction( ( id ) => new URL( location.href ).searchParams.get( 'section' ) === id, c.home, { timeout: 30000 } ).catch( () => {} );
          await L.waitReady( page );
          const back = await page.evaluate( () => ( { sec: new URL( location.href ).searchParams.get( 'section' ), sel: window.skullApp?.viewer?.selected } ) );
          t.ok( back.sec === c.home && back.sel === part, c.id + ': Close goes back to ' + part + ' in ' + c.home, JSON.stringify( back ) );
        }
        t.ok( ! page.problems.length, c.id + ': no errors', page.problems.slice( 0, 5 ).join( ' | ' ) );
        await ctx.close();
      }
    },
  },
  {
    // Narrow windows (found 2026-12-22 on 9.27.0): an iPad app in Split View or Slide Over, and a phone. The view row is a
    // second row there and lay over the layer buttons and over Close of "See inside": neither could be tapped.
    id: 'narrow', title: 'Narrow windows (Split View, phone): the layer buttons and Close of See inside can be tapped', query: '?section=mix-thorax--bone-muscle', orientations: [ 'portrait' ],
    async run( t ) {
      const p = t.page;
      // half and two thirds of the iPads' screens, Slide Over (320, 375), phones
      const SIZES = [ [ 678, 980 ], [ 639, 1322 ], [ 584, 776 ], [ 490, 1136 ], [ 430, 932 ], [ 375, 812 ], [ 320, 568 ] ];
      const size = async ( page, w, h ) => { await page.setViewportSize( { width: w, height: h } ); await page.waitForTimeout( 400 ); };
      // what a finger at the middle of each button reaches, and whether its text stands in one line inside the window
      const reach = ( page, sel ) => page.evaluate( ( sel ) => [ ...document.querySelectorAll( sel ) ].filter( ( b ) => b.getClientRects().length ).map( ( b ) => {
        const r = b.getBoundingClientRect(), hit = document.elementFromPoint( r.left + r.width / 2, r.top + r.height / 2 );
        const inside = r.left >= 0 && r.right <= innerWidth && r.top >= 0 && r.bottom <= innerHeight;
        return { name: b.textContent.trim() || b.id, ok: !! hit && b.contains( hit ) && inside && r.height <= 48, at: [ r.left, r.top, r.right, r.bottom ].map( Math.round ).join( ',' ), under: hit && ! b.contains( hit ) ? ( hit.id || hit.className || hit.tagName ) : '' };
      } ), sel );
      const bad = ( list ) => list.filter( ( b ) => ! b.ok ).map( ( b ) => b.name + ' at ' + b.at + ( b.under ? ' under ' + b.under : '' ) ).join( ' | ' );
      // under 600 px the layers stand behind one button at the top
      const layers = async ( open ) => { if ( await L.visible( p, '#btn-layers' ) && !! await L.visible( p, '#layer-pop' ) !== open ) { await p.tap( '#btn-layers', { timeout: 5000 } ).catch( () => {} ); await p.waitForTimeout( 450 ); } };
      await L.dismissHints( p );
      for ( const lang of [ 'vi', 'en' ] ) {
        if ( lang === 'en' ) { await size( p, 810, 1080 ); await L.setLanguage( p, 'en' ); }
        for ( const [ w, h ] of SIZES ) {
          await size( p, w, h );
          const views = await reach( p, '#views button' );
          await layers( true );
          const chips = await reach( p, '#layer-bar button' );
          await layers( false );
          t.ok( chips.length >= 4 && chips.every( ( b ) => b.ok ), lang + ' ' + w + ' x ' + h + ': every layer button can be tapped (' + chips.length + ')', bad( chips ) );
          t.ok( views.length >= 7 && views.every( ( b ) => b.ok ), lang + ' ' + w + ' x ' + h + ': every view button can be tapped', bad( views ) );
          if ( w === 584 || w === 375 ) await t.shot( lang + '-' + w );
        }
      }
      // and real taps: the muscles go off and come back
      for ( const [ w, h ] of [ [ 584, 776 ], [ 375, 812 ] ] ) {
        await size( p, w, h );
        const sel = '#layer-bar .layer-bar-chip[data-layer="muscle"]', pressed = () => p.locator( sel ).getAttribute( 'aria-pressed' );
        await layers( true );
        const before = await pressed();
        await p.tap( sel, { timeout: 5000 } ).catch( () => {} ); await p.waitForTimeout( 500 );
        const once = await pressed();
        await p.tap( sel, { timeout: 5000 } ).catch( () => {} ); await p.waitForTimeout( 500 );
        t.ok( once !== before && await pressed() === before, w + ' x ' + h + ': a tap on the muscles\' button switches them, a second one switches them back', before + ', then ' + once );
      }
      // See inside: Close in reach at every size, and it goes back to the model
      const { ctx, page } = await t.open( '?section=cut_tibia' );
      await L.dismissHints( page );
      for ( const [ w, h ] of SIZES ) { await size( page, w, h ); const c = await reach( page, '#cut-back' ); t.ok( c.length === 1 && c[ 0 ].ok, 'See inside, ' + w + ' x ' + h + ': Close can be tapped', bad( c ) ); }
      await size( page, 375, 812 ); await t.shot( 'inside-375', page );
      await page.tap( '#cut-back', { timeout: 5000 } ).catch( () => {} );
      await page.waitForFunction( () => window.skullApp?.section?.id && window.skullApp.section.id !== 'cut_tibia', null, { timeout: 30000 } ).catch( () => {} );
      const sec = await page.evaluate( () => window.skullApp?.section?.id );
      t.ok( sec && sec !== 'cut_tibia', 'See inside, 375 x 812: a tap on Close goes back to the model', String( sec ) );
      t.ok( ! page.problems.length, 'See inside: no errors', page.problems.slice( 0, 5 ).join( ' | ' ) );
      await ctx.close();
    },
  },
  {
    // (person 2026-12-22 on 10.3.0: "If a region is off the parts list should reflect that") What is turned off is not
    // in the parts list: a layer switched off leaves it with its rows, headings and counts, as a region taken away in
    // the picker does; it comes back as it was; the search still finds its parts, under "Ở lớp khác", and a tap there
    // turns the layer on where it is.
    id: 'listlayers', title: 'The parts list holds only what is on: layers switched off and regions taken away leave it',
    async run( t ) {
      const { ctx, page: p } = await t.open( '?section=mix-lower_limb--bone-muscle&lang=vi' );
      await L.dismissHints( p );
      const list = async ( q = p ) => { await q.evaluate( () => window.skullApp.setPartsOpen( true ) ); await q.waitForTimeout( 700 ); };
      // the list as it is seen: part rows, headings with their counts, the count of the whole list, the line for "every layer is off"
      const read = ( q = p ) => q.evaluate( () => {
        const root = document.getElementById( 'parts-tree' ), v = window.skullApp.viewer, there = ( e ) => ! e.closest( '[hidden]' ), seen = ( e ) => e.getClientRects().length > 0;
        const layer = ( id ) => { const d = v.parts.get( id )?.def; return d?.layer && d.layer !== 'cartilage' ? d.layer : 'bone'; };
        const rows = [ ...root.querySelectorAll( '.tr-part' ) ].filter( ( e ) => ! e.hidden && [ ...root.querySelectorAll( '.tg' ) ].every( ( g ) => ! g.contains( e ) || ! g.hidden ) );
        const by = {}; for ( const e of rows ) by[ layer( e.dataset.id ) ] = ( by[ layer( e.dataset.id ) ] || 0 ) + 1;
        const drawn = {}; for ( const [ id, x ] of v.parts ) if ( ! x.aux && x.mesh?.visible ) drawn[ layer( id ) ] = ( drawn[ layer( id ) ] || 0 ) + 1;
        const line = document.getElementById( 'parts-off' );
        return { by, drawn, ids: rows.map( ( e ) => e.dataset.id ), shown: rows.filter( seen ).map( ( e ) => e.dataset.id ),
          heads: [ ...root.querySelectorAll( '.tr-group' ) ].filter( seen ).map( ( e ) => e.querySelector( '.nm' ).textContent + ' ' + ( e.querySelector( '.cnt' )?.textContent || '' ) ),
          count: document.getElementById( 'parts-count' ).textContent, line: !! line && there( line ) && seen( line ) ? line.textContent : '',
          hits: [ ...document.querySelectorAll( '#parts-drawer .other-hit' ) ].filter( seen ).map( ( e ) => e.dataset.id ), where: [ ...document.querySelectorAll( '#parts-drawer .other-hit' ) ].filter( seen ).map( ( e ) => e.querySelector( '.other-where' ).textContent ), head: document.querySelector( '#parts-drawer .other-head' )?.textContent || '', selected: v.selected, off: [ ...v.layerOff ] };
      } );
      // a real tap on the layer's button, wherever the page has it
      const layer = async ( id, q = p ) => {
        const at = await q.evaluate( ( id ) => { for ( const e of document.querySelectorAll( '.layer-chip[data-layer="' + id + '"], .layer-bar-chip[data-layer="' + id + '"]' ) ) { const r = e.getBoundingClientRect(), x = r.left + r.width / 2, y = r.top + r.height / 2; if ( r.width && e.contains( document.elementFromPoint( x, y ) ) ) return [ x, y ]; } return null; }, id );
        if ( at ) await q.touchscreen.tap( ...at );
        await q.waitForTimeout( 700 );
        return !! at;
      };
      // (what the search can open beyond the page is read at the first search: waited for, however busy the machine is)
      const type = async ( text, q = p ) => { await q.fill( '#parts-search', text );
        if ( text ) await q.waitForFunction( () => !! window.skullApp.regions().others.index.entries, null, { timeout: 60000 } ).catch( () => {} );
        await q.waitForTimeout( 900 ); };
      await list();
      await p.evaluate( () => { for ( const e of [ ...document.querySelectorAll( '#parts-tree > .tg > .tr-group' ) ].slice( 1, 4 ) ) e.querySelector( '.nm' ).click(); } );
      await p.waitForTimeout( 400 );
      // 1. bones and muscles, then each off in turn
      const both = await read(), B = both.by.bone, M = both.by.muscle;
      t.ok( B > 20 && M > 40 && both.count === String( B + M ) && ! both.line, 'leg, bones and muscles on: both in the list', JSON.stringify( { by: both.by, count: both.count } ) );
      await p.evaluate( () => { window.__same = true; } );
      t.ok( await layer( 'muscle' ), 'the muscles\' button can be tapped beside the open list' );
      const bones = await read();
      await t.shot( 'muscles-off', p );
      t.ok( ! bones.by.muscle && bones.by.bone === B && ! bones.drawn.muscle, 'muscles off: no muscle in the list, every bone still', JSON.stringify( bones.by ) );
      t.ok( bones.count === String( B ) && ! bones.heads.some( ( h ) => /^(Cơ|Các cơ|Xương) /.test( h + ' ' ) && ! /^Xương [a-zà-ỹ]/.test( h ) ), 'muscles off: the count is the bones\', no heading of muscles and none over the one layer left', JSON.stringify( { count: bones.count, heads: bones.heads } ) );
      await type( 'co may' );
      const find = await read();
      t.ok( find.head === 'Ở lớp khác' && find.hits.some( ( h ) => h.startsWith( 'muscle.sartorius' ) ) && ! find.ids.some( ( id ) => id.startsWith( 'muscle.' ) ), 'muscles off, "co may": the sartorius under "Ở lớp khác", not as a row of the list', JSON.stringify( find.hits ) + ' ' + find.head );
      await t.shot( 'search-muscles-off', p );
      await type( '' );
      await layer( 'bone' );
      const none = await read();
      t.ok( ! none.ids.length && ! none.heads.length && none.count === '0' && none.line === 'Không có phần nào đang hiện. Hãy bật một lớp để xem các phần.', 'both off: an empty list that says why', JSON.stringify( none ) );
      await t.shot( 'both-off', p );
      await layer( 'muscle' );
      const muscles = await read();
      t.ok( ! muscles.by.bone && muscles.by.muscle === M && muscles.count === String( M ) && ! muscles.line, 'bones off: only the muscles', JSON.stringify( { by: muscles.by, count: muscles.count } ) );
      // 2. a landmark of a bone that is off: found, and a tap brings the bones back on the same page
      await type( 'mau chuyen lon' );
      const mark = await read();
      t.ok( mark.hits.includes( 'femur.greater_trochanter' ) && ! mark.shown.length, 'bones off, "mau chuyen lon": the femur\'s landmark under "Ở lớp khác"', JSON.stringify( mark.hits ) );
      await p.locator( '#parts-drawer .other-hit[data-id="femur.greater_trochanter"]' ).tap().catch( () => {} );
      await p.waitForFunction( () => window.skullApp.viewer.selected, null, { timeout: 15000 } ).catch( () => {} );
      await p.waitForTimeout( 1500 );
      const got = await read();
      t.ok( String( got.selected ).startsWith( 'femur' ) && ! got.off.length && await p.evaluate( () => !! window.__same ), 'a tap on it turns the bones on where they are and opens it (the page is not loaded again)', JSON.stringify( { selected: got.selected, off: got.off } ) );
      // (2026-12-23) a joint, which lies on several bones, opens in place too: no other page, nothing taken away
      const clean = () => p.evaluate( () => { window.skullApp.viewer.select( null ); window.skullApp.viewer.showAll(); } );
      await clean(); await list(); await type( '' ); await layer( 'bone' );
      await type( 'khop goi' );
      const joint = await read();
      await p.locator( '#parts-drawer .other-hit[data-id="joint.knee"]' ).tap( { timeout: 8000 } ).catch( () => {} );
      await p.waitForFunction( () => window.skullApp.viewer.selected, null, { timeout: 15000 } ).catch( () => {} );
      await p.waitForTimeout( 1500 );
      const knee = await p.evaluate( () => ( { same: !! window.__same, selected: window.skullApp.viewer.selected, off: [ ...window.skullApp.viewer.layerOff ], parts: window.skullApp.manifest?.parts?.length, open: window.skullApp.landmarks?.active } ) );
      t.ok( joint.hits[ 0 ] === 'joint.knee' && knee.same && /^(femur|tibia|patella)/.test( knee.selected ) && ! knee.off.length && /^joint\.knee/.test( knee.open || '' ), 'bones off, "khop goi": a tap on the knee joint turns the bones on and opens the joint, on the same page', JSON.stringify( { hits: joint.hits, ...knee } ) );
      // a region's eye hides all of it, what is off included: it stays hidden when its other layer comes back
      await clean(); await list(); await type( '' ); await layer( 'muscle' );
      const eye = ( name ) => p.evaluate( ( name ) => { const g = [ ...document.querySelectorAll( '#parts-tree > .tg' ) ].find( ( e ) => e.querySelector( '.nm' ).textContent === name ); g?.querySelector( '.tr-group .eye' ).click(); return !! g; }, name );
      const thigh = () => p.evaluate( () => { const v = window.skullApp.viewer, g = [ ...document.querySelectorAll( '#parts-tree > .tg' ) ].find( ( e ) => e.querySelector( '.nm' ).textContent === 'Đùi' ), ids = [ ...g.querySelectorAll( '.tr-part' ) ].map( ( e ) => e.dataset.id );
        return { n: ids.length, hidden: ids.filter( ( id ) => v.parts.get( id ).hidden ).length, cnt: g.querySelector( '.tr-group .cnt' ).textContent }; } );
      await eye( 'Đùi' ); await p.waitForTimeout( 400 ); await layer( 'muscle' );
      const gone = await thigh();
      t.ok( gone.n > 10 && gone.hidden === gone.n && gone.cnt === '0/' + gone.n, 'the thigh hidden by its eye while the muscles are off: its muscles come back hidden too', JSON.stringify( gone ) );
      // 3. everything on again: the list as it was, what was open included
      await clean();
      await list(); await type( '' );
      const again = await read();
      t.ok( again.ids.join() === both.ids.join() && again.count === both.count && both.heads.every( ( h ) => again.heads.includes( h ) ) && both.shown.every( ( id ) => again.shown.includes( id ) ), 'all on again: the same list, with what was open still open', JSON.stringify( { count: again.count, heads: again.heads, was: both.heads } ) );
      // a list that was scrolled stays where it was, also in a browser that does not hold it by itself (Safari)
      const held = await p.evaluate( async () => {
        const box = document.getElementById( 'parts-tree' ), wait = ( ms ) => new Promise( ( r ) => setTimeout( r, ms ) ), top = ( e ) => Math.round( e.getBoundingClientRect().top - box.getBoundingClientRect().top );
        const row = ( id ) => box.querySelector( '.tr-part[data-id="' + id + '"]' );
        box.style.overflowAnchor = 'none';
        for ( const e of box.querySelectorAll( ':scope > .tg > .tr-group' ) ) if ( ! e.classList.contains( 'open' ) ) e.querySelector( '.nm' ).click();
        for ( const e of box.querySelectorAll( '.tg .tg .tr-group' ) ) if ( ! e.classList.contains( 'open' ) && e.getClientRects().length ) e.querySelector( '.nm' ).click();
        await wait( 300 );
        const bone = 'tibia_r'; box.scrollTop += top( row( bone ) ) - 2; await wait( 200 );
        const out = [ top( row( bone ) ) ], v = window.skullApp.viewer, at = box.scrollTop;
        for ( const off of [ true, false ] ) { v.setLayerOff( 'muscle', off ); await wait( 500 ); out.push( top( row( bone ) ) ); }
        // (a window that holds only muscles: the list stays in their region, and at the same row when they come back)
        const muscle = 'muscle.biceps_femoris_r', bones = [ 'femur_r', 'patella_r' ]; box.scrollTop += top( row( muscle ) ) - 2; await wait( 200 );
        const was = top( row( muscle ) ); v.setLayerOff( 'muscle', true ); await wait( 500 );
        const gone = bones.map( ( id ) => top( row( id ) ) ).some( ( y ) => y > - 120 && y < box.clientHeight ); v.setLayerOff( 'muscle', false ); await wait( 500 );
        const only = { was, gone, back: top( row( muscle ) ) };
        box.style.overflowAnchor = '';
        return { out, at, only };
      } );
      t.ok( held.only.gone && Math.abs( held.only.back - held.only.was ) <= 2, 'a list scrolled to the muscles alone stays beside them, and stands at the same row when they come back', JSON.stringify( held.only ) );
      t.ok( held.at > 100 && held.out.every( ( y ) => Math.abs( y - held.out[ 0 ] ) <= 2 ), 'the scrolled list keeps its place when a layer goes and comes back', JSON.stringify( held ) );
      t.ok( ! p.problems.length, 'no errors', p.problems.slice( 0, 6 ).join( ' | ' ) );
      await ctx.close();
      if ( t.orient !== 'portrait' ) return;
      // 4. opened with a layer off (as the picker leaves it), in English; the teeth go with the bones
      {
        const { ctx, page: q } = await t.open( '?section=mix-skull--bone-muscle&lang=en&off=bone' );
        await L.dismissHints( q ); await list( q );
        const a = await read( q );
        t.ok( ! a.by.bone && ! a.ids.some( ( id ) => id.startsWith( 'tooth_' ) ) && a.by.muscle > 0 && a.count === String( a.by.muscle ), 'skull opened with the bones off: no bones or teeth in the list', JSON.stringify( { by: a.by, count: a.count } ) );
        await type( 'mandible', q );
        const b = await read( q );
        t.ok( b.head === 'In other layers' && b.hits.includes( 'mandible' ), '"mandible" there: under "In other layers"', JSON.stringify( b.hits ) );
        await t.shot( 'skull-bones-off-en', q );
        // (2026-12-23) one side by its name, and a tooth by its number: found as in the list itself
        await type( 'right parietal', q );
        const side = await read( q );
        await type( 'molar 36', q );
        const tooth = await read( q );
        t.ok( side.hits[ 0 ] === 'parietal_bone_r' && ! side.hits.includes( 'parietal_bone_l' ) && tooth.hits.join() === 'tooth_36', '"right parietal" and "molar 36" find that side and that tooth', JSON.stringify( { side: side.hits, tooth: tooth.hits } ) );
        await ctx.close();
      }
      // the teeth have a switch of their own on the skull
      {
        const { ctx, page: q } = await t.open( '?section=skull&lang=vi' );
        await L.dismissHints( q ); await list( q );
        await q.evaluate( () => { window.__same = true; window.skullApp.viewer.setLayerOff( 'tooth', true ); } );
        await type( 'rang nanh', q );
        const a = await read( q );
        await t.shot( 'teeth-off', q );
        await q.locator( '#parts-drawer .other-hit[data-id="tooth_13"]' ).tap( { timeout: 8000 } ).catch( () => {} );
        await q.waitForFunction( () => window.skullApp.viewer.selected, null, { timeout: 15000 } ).catch( () => {} );
        const b = await read( q );
        await q.evaluate( () => { window.skullApp.viewer.select( null ); window.skullApp.viewer.setLayerOff( 'tooth', true ); } );
        await list( q ); await type( '6', q );
        const six = await read( q );
        await type( 'got rang', q );
        const heel = await read( q );
        t.ok( six.hits.join() === 'tooth_16,tooth_26,tooth_36,tooth_46', 'teeth off, "6": the four first molars', JSON.stringify( six.hits ) );
        t.ok( heel.hits.length === 6 && new Set( heel.where ).size === 6 && heel.where.every( ( w ) => /^Răng /.test( w ) ), 'teeth off, "got rang": the same place on six kinds of teeth, each with its tooth', JSON.stringify( heel.where ) );
        t.ok( [ 13, 23, 33, 43 ].every( ( n ) => a.hits.includes( 'tooth_' + n ) ) && ! a.ids.length && b.selected === 'tooth_13' && ! b.off.length && await q.evaluate( () => !! window.__same ), 'teeth off, "rang nanh": the four canines, and a tap brings the teeth back', JSON.stringify( { hits: a.hits, selected: b.selected, off: b.off } ) );
        await ctx.close();
      }
      // a bone that two regions share is found in this one; a group's name finds its parts, all of them
      {
        const { ctx, page: q } = await t.open( '?section=mix-vertebral_column-pelvis--bone-muscle&lang=vi' );
        await L.dismissHints( q ); await list( q );
        const off = ( l, on ) => q.evaluate( ( [ l, on ] ) => window.skullApp.viewer.setLayerOff( l, ! on ), [ l, on ] );
        await off( 'bone', false );
        await type( 'xuong chau', q );
        const hip = await q.evaluate( () => [ ...document.querySelectorAll( '#parts-drawer .other-hit' ) ].map( ( e ) => e.dataset.id + '|' + e.querySelector( '.other-where' ).textContent ) );
        await type( 'dot song', q );
        const verts = await read( q );
        await type( 'mom gai dot song nguc', q );
        const spines = await read( q );
        t.ok( spines.hits.length === 12 && new Set( spines.where ).size === 12 && spines.where[ 8 ] === 'T9 Đốt sống ngực IX', '"mom gai dot song nguc": all twelve, each with its vertebra', JSON.stringify( spines.where ) );
        await type( 'eo chau tren', q );
        const inlet = await read( q );
        t.ok( inlet.hits[ 0 ] === 'pelvis.pelvic_inlet' && inlet.where[ 0 ] === 'Khung chậu · xương', 'the pelvic inlet, which begins on the sacrum, is in the pelvis', JSON.stringify( inlet.where ) );
        await off( 'bone', true ); await off( 'muscle', false );
        await type( 'co dung song', q );
        const erector = await read( q );
        t.ok( hip.filter( ( h ) => /^hip_bone_[rl]\|/.test( h ) ).join() === 'hip_bone_r|Khung chậu · xương,hip_bone_l|Khung chậu · xương' && ! hip.some( ( h ) => h.startsWith( 'hip_bone|' ) ), 'pelvis with its bones off, "xuong chau": both hip bones, in the pelvis', hip.join( ' ; ' ) );
        t.ok( verts.hits.filter( ( h ) => /^vertebra_/.test( h ) && ! h.includes( '.' ) ).length >= 22, '"dot song" finds every vertebra that is off', verts.hits.length + ' hits' );
        t.ok( erector.head === 'Ở lớp khác' && [ 'iliocostalis', 'longissimus', 'spinalis' ].every( ( m ) => erector.hits.includes( 'muscle.' + m + '_r' ) ), 'the muscles off, "co dung song": the three muscles of that group', JSON.stringify( erector.hits ) );
        await t.shot( 'group-name-muscles-off', q );
        await ctx.close();
      }
      // 5. a region taken away in the picker leaves the list too
      {
        const { ctx, page: q } = await t.open( '?section=mix-vertebral_column-thorax--bone-muscle&lang=vi' );
        await L.dismissHints( q ); await list( q );
        const a = await read( q );
        await q.tap( '#section-btn' ); await q.waitForTimeout( 800 );
        await q.tap( '.picker-list .picker-row[data-region="vertebral_column"]' ); await q.waitForTimeout( 400 );
        await Promise.all( [ q.waitForNavigation( { timeout: 60000 } ).catch( () => {} ), q.tap( '.picker-go' ) ] );
        await L.waitReady( q ); await list( q );
        const b = await read( q );
        t.ok( a.ids.includes( 'vertebra_t6' ) && ! b.ids.some( ( id ) => /^(vertebra_|atlas|axis|sacrum|coccyx)/.test( id ) ) && b.ids.includes( 'rib_6_r' ) && b.count === String( b.ids.length ), 'the spine taken away: no vertebra in the list, the thorax still', JSON.stringify( { was: a.count, count: b.count, heads: b.heads } ) );
        await t.shot( 'spine-away', q );
        await ctx.close();
      }
    },
  },
  {
    // (2026-12-23) a layer or a region that is not loaded yet: its files come while the model stays in use, then the page
    // changes under the old picture (js/next_view.js, index.html cover.leave)
    id: 'seamless', title: 'Turning on a layer leaves the model in use while it loads, and the view goes on from the same picture', orientations: [ 'portrait' ],
    async run( t ) {
      const slow = { ms: 0, fail: false, asked: [] };
      const setup = ( page ) => page.context().route( /\/models\/[^?]*(muscles|ligaments)[^?]*\.glb/, async ( route ) => {
        slow.asked.push( route.request().url().split( '/' ).pop() );
        if ( slow.fail ) { await route.abort( 'failed' ).catch( () => {} ); return; }
        if ( slow.ms ) await new Promise( ( r ) => setTimeout( r, slow.ms ) );
        await route.continue().catch( () => {} );
      } );
      const { page: p } = await t.open( '?section=lower_limb&lang=vi&level=medium', setup );
      const pages = []; // every page's own start, and whether it was covered or held the old picture
      const watch = () => {
        addEventListener( 'pagereveal', ( e ) => { window.__held = !! e.viewTransition; } );
        // (where the parts stand and whether the picked bone wears its landmarks; the same at the moment the old picture goes)
        window.__stands = () => { const a = window.skullApp, v = a.viewer; return { at: Object.fromEntries( [ ...v.parts ].filter( ( [ , x ] ) => x.mesh && ! x.aux ).map( ( [ k, x ] ) => [ k, x.mesh.matrix.elements.slice( 12, 15 ) ] ) ),
          marks: !! a.landmarks?.regions.overlay, spread: !! v.apart.on, ms: Math.round( performance.now() - v.firstFrameAt ) }; };
        const iv = setInterval( () => { const s = window.__skull; if ( ! s?.cover || ! window.skullApp?.viewer?.firstFrameAt || ( s.coverAtBoot && s.cover.element() ) ) return; clearInterval( iv ); window.__went = window.__stands(); }, 4 );
      };
      await p.addInitScript( watch ); await p.evaluate( watch );
      const calm = () => p.waitForFunction( () => { const v = window.skullApp?.viewer, still = v?.firstFrameAt && v.level && ! v.moving && ! v.tween && ! v._planJob && ! v._ap.anim && ! v.apartPending; window.__still = still ? ( window.__still || 0 ) + 1 : 0; return window.__still >= 3; }, null, { timeout: 120000, polling: 200 } );
      const chip = ( id ) => p.evaluate( ( id ) => { const c = document.querySelector( `.layer-bar-chip[data-layer="${ id }"]` ); return c && { on: c.getAttribute( 'aria-pressed' ) === 'true', coming: c.classList.contains( 'coming' ), share: c.style.getPropertyValue( '--come' ), w: Math.round( c.getBoundingClientRect().width * 10 ) / 10 }; }, id );
      const press = ( id ) => p.tap( `.layer-bar-chip[data-layer="${ id }"]` );
      const state = () => p.evaluate( () => { const v = window.skullApp.viewer; return { sec: window.skullApp.section.id, born: Math.round( performance.timeOrigin ), sel: v.selected, cam: v.camera.position.toArray(), at: v.controls.target.toArray(), parts: v.parts.size,
        covered: ! document.getElementById( 'loading' ).hidden || !! window.__skull.cover.element(), held: window.__held === true,
        left: [ ...document.querySelectorAll( '#view-still, #hold-css, #hold-line' ) ].map( ( e ) => e.id ).join(), open: [ ...( window.skullApp.tree?.ui?.userOpen || [] ) ].sort().join() }; } );
      const far = ( a, b ) => Math.hypot( ...a.map( ( x, i ) => x - b[ i ] ) ) * 1000;
      await calm(); await L.dismissHints( p );
      const pt = await L.bonePoint( p ); await p.touchscreen.tap( pt.x, pt.y ); await p.waitForTimeout( 800 );
      await L.slowDrag( p, [ 300, 420 ], [ 420, 440 ] ); await calm(); await p.waitForTimeout( 2500 ); await calm();
      const a = await state(), w0 = ( await chip( 'muscle' ) ).w;
      // 1. on its way: nothing covers the model, the button fills and keeps its size, the model turns and a tap picks
      slow.ms = 6000;
      await press( 'muscle' ); await p.waitForTimeout( 900 );
      const c1 = await chip( 'muscle' ), b = await state();
      t.ok( c1.coming && b.born === a.born && ! b.covered, 'while the muscles load the model stays there, nothing covers it, and their button shows that they are on the way', JSON.stringify( [ c1, b.born === a.born, b.covered ] ) );
      t.ok( Math.abs( c1.w - w0 ) < 0.6, 'the button keeps its size', c1.w + ' / ' + w0 );
      await t.shot( 'seamless-on-its-way', p );
      await L.slowDrag( p, [ 420, 420 ], [ 330, 430 ] ); await p.waitForTimeout( 300 );
      const c = await state(); t.ok( c.born === a.born && far( c.cam, b.cam ) > 5, 'the model turns meanwhile', far( c.cam, b.cam ).toFixed( 1 ) + ' mm' );
      // 2. pressed again: not wanted any more
      await press( 'muscle' ); await p.waitForTimeout( 400 );
      const c2 = await chip( 'muscle' ); t.ok( ! c2.coming && ! c2.on, 'pressed again the muscles are no longer awaited', JSON.stringify( c2 ) );
      slow.ms = 0; await p.waitForTimeout( 2500 );
      t.ok( ( await state() ).born === a.born, 'and the page does not change' );
      // 3. a file that cannot be had: a word, and the model is still there
      slow.fail = true; await press( 'muscle' );
      await p.waitForFunction( () => { const n = document.getElementById( 'notice' ); return n && ! n.hidden && n.innerText.trim(); }, null, { timeout: 60000 } ).catch( () => {} );
      const n = await p.evaluate( () => { const e = document.getElementById( 'notice' ); return { text: e.hidden ? '' : e.innerText.replace( /\s+/g, ' ' ).trim(), button: !! e.querySelector( 'button' ) }; } ), c3 = await chip( 'muscle' ), d = await state();
      t.ok( n.text && n.button && ! c3.coming && d.born === a.born && ! d.covered, 'a file that does not come: the app says so and offers to try again, the model stays in use', JSON.stringify( [ n, c3 ] ) );
      await t.shot( 'seamless-no-file', p );
      // 4. two layers, one after the other: one change of the page, the same picture, both there
      slow.fail = false; slow.ms = 1500; await calm();
      const before = await state(), stood = await p.evaluate( () => window.__stands() );
      await press( 'muscle' ); await p.waitForTimeout( 500 ); await press( 'ligament' ); await p.waitForTimeout( 300 );
      const both = [ await chip( 'muscle' ), await chip( 'ligament' ) ]; t.ok( both.every( ( x ) => x.coming ), 'a second layer pressed meanwhile is on its way too', JSON.stringify( both ) );
      await p.waitForFunction( ( born ) => Math.round( performance.timeOrigin ) !== born && window.skullApp?.viewer?.firstFrameAt, before.born, { timeout: 120000, polling: 100 } );
      const early = await p.evaluate( () => ( { held: window.__held === true, cover: !! document.querySelector( '#section-cover, .section-cover' ) } ) );
      await calm(); await p.waitForTimeout( 600 );
      const after = await state(), on = [ await chip( 'muscle' ), await chip( 'ligament' ) ];
      t.ok( on.every( ( x ) => x.on && ! x.coming ) && /muscle/.test( after.sec ) && /ligament/.test( after.sec ), 'both layers are there', after.sec );
      t.ok( early.held && ! early.cover, 'the old picture stood there until the new page had drawn its own', JSON.stringify( early ) );
      t.ok( after.sel === before.sel && far( after.cam, before.cam ) < 1 && far( after.at, before.at ) < 1, 'the same part picked, the camera where it was', `${ before.sel } / ${ after.sel }, ${ far( after.cam, before.cam ).toFixed( 2 ) } mm, ${ far( after.at, before.at ).toFixed( 2 ) } mm` );
      // (person, 2026-12-22: "dynamic loading thats seamless": the spread went together and apart again, the colours of the
      // bone's landmarks went and came back)
      const went = await p.evaluate( () => window.__went ), end = await p.evaluate( () => window.__stands() );
      const third = Object.keys( stood.at ).filter( ( k ) => went.at[ k ] && far( went.at[ k ], stood.at[ k ] ) > 1 && far( went.at[ k ], end.at[ k ] ) > 1 );
      t.ok( stood.spread && went.spread && ! third.length, 'when the old picture goes the spread parts stand where they stood', `${ third.length } of ${ Object.keys( stood.at ).length } elsewhere: ${ third.slice( 0, 5 ).join() }` );
      t.ok( stood.marks && end.marks && ( went.marks || went.ms > 2400 ), 'and the bone wears its landmarks again', JSON.stringify( [ stood.marks, went.marks, end.marks, went.ms ] ) );
      t.ok( after.open === before.open, 'the list has the same groups open', after.open + ' / ' + before.open );
      t.ok( ! after.covered && ! after.left, 'nothing of the change is left over', JSON.stringify( [ after.covered, after.left ] ) );
      await t.shot( 'seamless-both-layers', p );
    },
  },
  {
    // (person, 2026-12-28: "The only this view should only show that part all others are hidden", then "Actually keep the ghosting but allow
    // toggle") "Only this" with every layer on: nothing but the part. A switch over the views brings the other layers back, faded.
    id: 'onlythis', title: '"Only this" shows the part and nothing else; its switch brings the other layers back faded', orientations: [ 'portrait', 'landscape' ],
    query: '?section=mix-lower_limb--bone-muscle-nerve',
    async run( t ) {
      const p = t.page, does = ( f, a ) => p.evaluate( f, a ), M = 'muscle.rectus_femoris_r', calm = () => zoomCalm( p );
      const now = () => does( () => { const v = window.skullApp.viewer, on = [ ...v.parts ].filter( ( [ , q ] ) => q.mesh?.visible ), s = document.getElementById( 'rest-pale' ), b = s.getClientRects()[ 0 ];
        return { drawn: on.length, solid: on.filter( ( [ , q ] ) => ! q.away ).map( ( [ id ] ) => id ).join(), pale: on.filter( ( [ , q ] ) => q.away ).length, own: on.filter( ( [ id, q ] ) => q.away && q.def.layer === 'muscle' ).length, shown: v.shownCount(),
          sw: b ? s.getAttribute( 'aria-checked' ) : null, says: s.innerText.trim(), top: !! b && s.contains( document.elementFromPoint( b.x + 20, b.y + b.height / 2 ) ), all: [ ...v.parts.values() ].filter( ( q ) => q.mesh && ! q.aux ).length }; } );
      const only = async () => { await does( ( id ) => window.skullApp.pickFromList( id ), M ); await calm(); await p.tap( '#btn-isolate' ); await calm(); return now(); };
      const press = async ( sel ) => { await p.tap( sel ); await p.waitForTimeout( 400 ); await calm(); return now(); };
      const alone = ( s, what ) => t.ok( s.drawn === 1 && s.solid === M && s.shown === 1, what, JSON.stringify( s ) );
      const faded = ( s, what ) => t.ok( s.solid === M && s.pale > 20 && ! s.own && s.shown === 1 && s.sw === 'true', what, JSON.stringify( s ) );
      await L.dismissHints( p ); await calm();
      t.ok( ( await now() ).sw === null, 'the switch is not there before "Only this" is on' );
      const a = await only();
      alone( a, '"Only this": the muscle and nothing else, no bone, no nerve, no other muscle' );
      t.ok( a.sw === 'false' && a.top, 'its switch stands over the views, off at first', JSON.stringify( a ) );
      await t.shot( 'onlythis', p );
      await does( () => document.getElementById( 'motion-play' ).click() ); await p.waitForTimeout( 1200 );
      alone( await now(), 'a Play brings no bone back' );
      await does( () => window.__motion.stop() ); await p.waitForTimeout( 900 ); await calm();
      faded( await press( '#rest-pale' ), 'the switch on: the bones and nerves stand faded round it, the other muscles stay hidden' );
      await t.shot( 'onlythis-faded', p );
      await p.tap( '#card-close' ).catch( () => {} ); await p.waitForTimeout( 500 );
      const shut = await now(); t.ok( shut.sw === 'true' && shut.top, 'the card closed: the switch is still in reach', JSON.stringify( shut ) );
      const words = [ shut.says ]; await L.setLanguage( p, await does( () => window.skullApp.state.lang ) === 'vi' ? 'en' : 'vi' ); words.push( ( await now() ).says );
      t.ok( words.sort().join() === [ 'Hiện mờ các lớp khác', 'Show other layers faded' ].sort().join(), 'its words in both languages', words.join( ' / ' ) );
      await does( () => window.skullApp.viewer.showAll() ); await p.waitForTimeout( 400 );
      const all = await now(); t.ok( all.drawn === all.all && ! all.pale && all.sw === null, '"Show all": everything back, the switch gone', JSON.stringify( all ) );
      await p.reload(); await L.waitReady( p ); await L.dismissHints( p ); await calm();
      faded( await only(), 'the page opened again: the switch is as it was left' );
      alone( await press( '#rest-pale' ), 'the switch off: the muscle and nothing else' );
      await does( () => window.skullApp.pickFromList( 'femur_r' ) ); await calm();
      const two = await now(); t.ok( two.drawn === 2 && two.shown === 2, 'a second part taken from the list stands beside it, nothing else', JSON.stringify( two ) );
      // how it looked, as a picture on a note page keeps it (js/still.js): there again when that picture is opened or drawn anew
      const view = await does( async () => { window.__view = ( await import( './js/still.js' ) ).currentView( window.skullApp ); window.skullApp.viewer.showAll(); return window.__view.only; } );
      await does( async () => { ( await import( './js/still.js' ) ).showView( window.skullApp, JSON.parse( JSON.stringify( window.__view ) ) ); } ); await calm();
      const back = await now(); t.ok( view?.ids.length === 2 && ! view.pale && back.drawn === 2 && back.shown === 2 && back.sw === 'false', 'a stored view of it comes back as it was', JSON.stringify( [ view, back ] ) );
      await does( () => { const v = window.skullApp.viewer; v.showAll(); v.isolate( 'muscle.rectus_femoris_r' ); v.setLayerOff( 'muscle', true ); } ); await p.waitForTimeout( 400 );
      const off = await now(); t.ok( off.drawn > 20 && ! off.pale && off.sw === null, 'the layer of the only part turned off: the layers still on are back, not an empty stage', JSON.stringify( off ) );
    },
  },
  {
    // (person, 2026-12-28: "The viewport reset should reset all views and toggles right now it doesnt reset only this")
    id: 'resetall', title: 'Reset puts back everything about the view, from every state', orientations: [ 'portrait' ],
    query: '?section=mix-lower_limb--bone-muscle-nerve',
    async run( t ) {
      const p = t.page, does = ( f, a ) => p.evaluate( f, a ), M = 'muscle.rectus_femoris_r', calm = () => zoomCalm( p );
      const pick = async ( id ) => { await does( ( id ) => window.skullApp.pickFromList( id ), id ); await calm(); }, tap = async ( sel ) => { await p.tap( sel ); await p.waitForTimeout( 300 ); await calm(); };
      const play = async () => { await does( () => document.getElementById( 'motion-play' ).click() ); await p.waitForTimeout( 1300 ); };
      const now = () => does( () => { const a = window.skullApp, v = a.viewer, q = [ ...v.parts.values() ].filter( ( x ) => x.mesh ), c = v.camera, home = [ 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1 ];
        return { selected: v.selected, card: ! document.getElementById( 'card' ).hidden, drawn: q.filter( ( x ) => x.mesh.visible ).length, pale: q.filter( ( x ) => x.away ).length, hidden: q.filter( ( x ) => x.hidden ).length, keeping: v.keeping, faded: v.restPale,
          'the switch': !! document.getElementById( 'rest-pale' ).getClientRects().length, spread: v.apart.on, 'spread distance': v.spreadScale, 'its slider': document.getElementById( 'spread-range' ).value,
          moved: q.some( ( x ) => x.mesh.matrix.elements.some( ( e, i ) => Math.abs( e - home[ i ] ) > 1e-5 ) ), play: !! v._motionParts?.size, tints: v._tints?.size || 0, landmark: a.landmarks.active, 'landmarks on the model': a.state.landmarks,
          layers: [ ...v.layerOff ].join(), theme: v.theme, camera: [ ...c.position.toArray(), ...v.controls.target.toArray() ] }; } );
      await L.dismissHints( p ); await calm();
      const home = await now();
      const reset = async ( after ) => {
        await tap( '#views button.reset' );
        const s = await now(), off = Object.keys( home ).filter( ( k ) => k === 'camera' ? s.camera.some( ( x, i ) => Math.abs( x - home.camera[ i ] ) > 0.02 ) : s[ k ] !== home[ k ] );
        t.ok( ! off.length, 'Reset after ' + after + ': all as at the opening', off.map( ( k ) => k + ': ' + s[ k ] + ' (was ' + home[ k ] + ')' ).join( '; ' ) );
      };
      const state = async ( what, f ) => { const s = await now(); t.ok( f( s ), 'before it: ' + what, JSON.stringify( s ) ); };
      await pick( M ); await tap( '#btn-isolate' ); await state( 'one part', ( s ) => s.drawn === 1 && s.keeping ); await reset( '"Only this"' );
      await pick( M ); await tap( '#btn-isolate' ); await tap( '#rest-pale' ); await pick( 'femur_r' ); await does( () => window.skullApp.viewer.setApart( true, 0 ) ); await calm();
      await state( 'two parts spread, the other layers faded', ( s ) => s.pale > 20 && s.spread && s.faded ); await reset( '"Only this" with the other layers faded, a second part and the spread' );
      await pick( M ); await tap( '#btn-hide' ); await state( 'a part hidden', ( s ) => s.hidden === 1 ); await reset( '"Hide"' );
      await pick( M ); await play(); await state( 'a Play under way', ( s ) => s.play || s.tints > 0 ); await reset( 'a running Play' );
      await does( () => { const r = document.getElementById( 'spread-range' ); r.value = '2'; r.dispatchEvent( new Event( 'input', { bubbles: true } ) ); } ); await pick( 'femur_r' );
      await does( () => window.skullApp.viewer.nudge( 1.2, 0.3 ) ); await calm(); await state( 'spread at twice the distance, turned', ( s ) => s.spread && s[ 'spread distance' ] === 2 ); await reset( 'the spread at twice the distance and a turned view' );
      await pick( 'femur_r' ); await does( () => { const l = window.skullApp.landmarks; l.select( 'femur.head', { source: 'tree' } ); l.setGlobal( false ); } ); await calm(); await state( 'a landmark open, the colours off', ( s ) => s.landmark && ! s[ 'landmarks on the model' ] ); await reset( 'a landmark and "Show on model" off' );
      // what she turned on or off as layers and settings is no view: it stays
      await does( () => window.skullApp.viewer.setLayerOff( 'nerve', true ) ); await p.waitForTimeout( 400 );
      Object.assign( home, { layers: 'nerve', drawn: ( await now() ).drawn } );
      await pick( M ); await tap( '#btn-isolate' ); await tap( '#rest-pale' ); await play(); await reset( 'all of it at once with a layer off, which stays off' );
      await t.shot( 'resetall', p );
    },
  },
  {
    // (readers of 11.10.0, 2026-12-28) "Only this" beside what else draws or changes the model: its region taken out in the picker (the stage was
    // empty), a "tap it" question (the bone stood nearly alone, a line that was asked for was not drawn), a picture for a page (an empty
    // picture of any other part), and Reset in the middle of a question
    id: 'onlythiselse', title: '"Only this" beside the picker, the review and the notes', orientations: [ 'portrait' ],
    query: '?section=mix-lower_limb--bone-muscle',
    async run( t ) {
      const p = t.page, does = ( f, a ) => p.evaluate( f, a ), M = 'muscle.rectus_femoris_r';
      const now = ( q = p ) => q.evaluate( () => { const v = window.skullApp.viewer, on = [ ...v.parts.values() ].filter( ( x ) => x.mesh?.visible );
        return { drawn: on.length, bones: on.filter( ( x ) => x.def.layer !== 'muscle' && ! x.away ).length, hidden: [ ...v.parts.values() ].filter( ( x ) => x.hidden && ! x.aux ).length, keeping: v.keeping, pale: v.restPale, shown: v.shownCount(), selected: v.selected }; } );
      const only = async ( id ) => { await does( ( id ) => { window.skullApp.viewer.showAll(); window.skullApp.pickFromList( id ); }, id ); await zoomCalm( p ); await p.tap( '#btn-isolate' ); await zoomCalm( p ); };
      await L.dismissHints( p ); await zoomCalm( p );
      // a picture of another part for a page, with the muscle alone on the stage: as with everything shown, and nothing changes on the stage
      const picture = () => does( async () => { const { partPicture } = await import( './js/note_page.js' ), r = partPicture( window.skullApp, 'femur_r' ); if ( ! r ) return null;
        const im = await createImageBitmap( new Blob( [ r.jpeg ], { type: 'image/jpeg' } ) ), x = new OffscreenCanvas( im.width, im.height ).getContext( '2d' ); x.drawImage( im, 0, 0 );
        const d = x.getImageData( 0, 0, im.width, im.height ).data; let n = 0; for ( let i = 0; i < d.length; i += 4 ) if ( Math.abs( d[ i ] - d[ 0 ] ) + Math.abs( d[ i + 1 ] - d[ 1 ] ) + Math.abs( d[ i + 2 ] - d[ 2 ] ) > 60 ) n ++;
        return n / ( im.width * im.height ); } );
      await only( 'femur_r' ); const full = await picture(); await only( M ); const a = await now(), alone = await picture(), b = await now();
      // (the window that shows a landmark of a page: the bone is not on the stage, painting it sets every part's visibility again)
      const win = () => does( async () => { const { openViewEdit, partMeta } = await import( './js/pic_view.js' ), app = window.skullApp, v = app.viewer, lm = [ ...app.landmarks.regions.byId.values() ].find( ( r ) => r.part === 'femur_r' ).id;
        const c = document.body.appendChild( document.createElement( 'canvas' ) ), m = { ...partMeta( app, [ 'femur_r' ] ), lm: { id: lm, colour: '#d1343a' } }, s = openViewEdit( app, m, c, 1, { w: 300, h: 300 }, 300 );
        await new Promise( ( ok ) => setTimeout( ok, 1000 ) ); app.landmarks.regions.setDisplay( { part: null, ids: [], selected: null, lang: 'vi' } ); const pic = s.still( 300, 1 );
        const out = { seen: [ ...v.parts ].filter( ( [ , x ] ) => x.mesh?.visible ).map( ( [ id ] ) => id ).join(), pale: v.parts.get( 'femur_r' ).away, w: pic?.width }; s.close(); c.remove(); return out; } );
      const w1 = await win(), c1 = await now(); await does( () => window.skullApp.viewer.setRestPale( true ) ); const d = await now(), solid = await picture(), w2 = await win(), e = await now(); await does( () => window.skullApp.viewer.setRestPale( false ) );
      t.ok( full > 0.2 && Math.abs( alone / full - 1 ) < 0.03 && Math.abs( solid / full - 1 ) < 0.03, 'a picture of the thigh bone for a page is the same with only the muscle on the stage, the other layers faded or not', JSON.stringify( [ full, alone, solid ] ) );
      t.ok( [ w1, w2 ].every( ( w ) => w.seen === 'femur_r' && ! w.pale && w.w === 300 ), 'the 3D window beside a page shows that bone and nothing else', JSON.stringify( [ w1, w2 ] ) );
      t.ok( d.pale && d.drawn > 10 && JSON.stringify( [ a, a, d ] ) === JSON.stringify( [ b, c1, e ] ), 'and the stage stays as it was', JSON.stringify( [ a, b, c1, d, e ] ) );
      // a page's picture of its own view, looked at and closed: "Only this" does not stay on behind it
      const back = await does( async () => { const { currentView, showView } = await import( './js/still.js' ), app = window.skullApp, v = app.viewer; v.setRestPale( true ); const view = JSON.parse( JSON.stringify( currentView( app ) ) ); v.showAll(); v.setRestPale( app.state.restPale );
        const home = JSON.parse( JSON.stringify( currentView( app ) ) ); showView( app, view ); const inside = [ v.keeping, v.restPale ]; showView( app, home ); return [ inside, v.keeping, v.restPale, app.state.restPale, v.hasRest ]; } );
      t.ok( back[ 0 ].every( Boolean ) && ! back[ 1 ] && back[ 2 ] === back[ 3 ] && ! back[ 4 ], 'a page\'s view with "Only this" and the faded layers, opened and closed: neither stays on', JSON.stringify( back ) );
      // a "tap it" question
      const ask = async ( type ) => { const r = await does( async ( type ) => { const f = window.skullApp.review, kinds = f.saved.kinds; if ( ! f.open ) f.openPanel( true ); f.saved.kinds = [ 'point_it' ]; f.saved.scope = 'all'; const e = f.engine, item = [ ...e.q.values() ].find( ( q ) => q.kind === 'point_it' && ( e.items.get( q.item )?.type === 'landmark' ? type === 'landmark' : type === 'part' ) && String( e.view( q, {} )?.mark?.part || q.item ).startsWith( 'tibia' ) )?.item; f.beginQuiz( 'quick', [ item ] ); const v = f.seq?.current(); f.saved.kinds = kinds;
          await new Promise( ( ok ) => setTimeout( ok, 1500 ) ); const d = window.skullApp.landmarks.regions.display; return { item, kind: v?.kind, lines: d.lines, uniform: window.skullApp.landmarks.regions.material.uniforms.uLines.value, ids: d.ids.length }; }, type ); return { ...r, ...await now() }; };
      await p.waitForFunction( () => window.skullApp?.review?.runner && window.skullApp.review.engine?.q?.size, null, { timeout: 90000 } );
      await does( () => window.skullApp.viewer.showAll() ); const free = await ask( 'part' ); await L.closeReview( p ); await p.waitForTimeout( 800 ); await does( () => window.skullApp.review.close?.() ); await zoomCalm( p );
      await only( M ); const before = await now(), q = await ask( 'part' );
      t.ok( free.kind === 'point_it' && q.kind === 'point_it' && q.bones > 10 && q.bones === free.bones, '"Tap the tibia" shows the same bones as without "Only this" (' + q.bones + ')', JSON.stringify( [ free, q ] ) );
      await t.shot( 'onlythis-tap-it', p );
      await does( () => window.skullApp.review.close() ); await p.waitForTimeout( 800 ); await zoomCalm( p ); const after = await now();
      t.ok( after.drawn === 1 && after.keeping && after.selected === before.selected, 'the review closed: "Only this" as before', JSON.stringify( [ before, after ] ) );
      const place = await ask( 'landmark' ); t.ok( place.ids > 1 && place.lines && place.uniform === 1, 'a place to tap: those that are lines are drawn at any distance', JSON.stringify( place ) );
      const says = await does( () => { const n = document.getElementById( 'notice' ), was = n.textContent; document.querySelector( '#views button.reset' ).click(); return [ document.querySelector( '#review-panel .rv-prompt' )?.textContent, n.textContent !== was ]; } ); await zoomCalm( p );
      const mid = await does( () => [ document.querySelector( '#review-panel .rv-prompt' )?.textContent, document.body.classList.contains( 'rv-focus' ), !! window.skullApp.landmarks.relationPaint ] );
      t.ok( mid[ 0 ] === says[ 0 ] && mid[ 1 ] && mid[ 2 ] && ! says[ 1 ], 'Reset in the middle of a question leaves the question and its places, and says nothing', JSON.stringify( [ says, mid ] ) );
      await does( () => window.skullApp.review.close() ); await p.waitForTimeout( 800 ); await zoomCalm( p ); const rest = await now();
      t.ok( ! rest.hidden && ! rest.keeping, 'and what it brought back stays when the review closes', JSON.stringify( rest ) );
      // an eye shut by hand while the other layers stand faded: that part goes, it does not turn pale
      await does( ( id ) => { const v = window.skullApp.viewer; v.isolate( id ); v.setRestPale( true ); window.skullApp.pickFromList( 'femur_r' ); }, M ); await zoomCalm( p ); await p.tap( '#btn-hide' ); await p.waitForTimeout( 500 );
      const gone = await does( () => { const x = window.skullApp.viewer.parts.get( 'femur_r' ); return [ x.hidden, x.mesh.visible, [ ...window.skullApp.viewer.parts.values() ].filter( ( y ) => y.away ).length ]; } );
      t.ok( gone[ 0 ] && ! gone[ 1 ] && gone[ 2 ] > 10, 'a bone hidden with "Hide" while the other layers stand faded is gone, not pale', JSON.stringify( gone ) );
      // Reset on the review's first page: the home view, also in the room the closed panel leaves, and no part picked again
      await does( () => document.querySelector( '#views button.reset' ).click() ); await zoomCalm( p ); const cam = () => does( () => { const v = window.skullApp.viewer; return [ ...v.camera.position.toArray(), ...v.controls.target.toArray() ]; } ), home = await cam();
      await does( () => { window.skullApp.pickFromList( 'femur_r' ); window.skullApp.viewer.view( 'back', 0 ); } ); await zoomCalm( p ); await p.tap( '#btn-review' ); await p.waitForTimeout( 1200 ); await does( () => { window.skullApp.review.tappedPart = 'tibia_r'; document.querySelector( '#views button.reset' ).click(); } ); await zoomCalm( p );
      await does( () => window.skullApp.review.close() ); await p.waitForTimeout( 800 ); await zoomCalm( p ); const then = await cam(), at = await now();
      t.ok( ! at.selected && then.every( ( x, i ) => Math.abs( x - home[ i ] ) < 0.02 ), 'Reset beside the review\'s first page: all as at the opening once it closes', JSON.stringify( [ at.selected, home, then ] ) );
      // the region of the only part taken out in the picker
      const { ctx, page: r } = await t.open( '?section=mix-lower_limb-upper_limb--bone' ); await L.dismissHints( r ); await zoomCalm( r );
      await r.evaluate( () => { window.skullApp.pickFromList( 'femur_r' ); } ); await zoomCalm( r ); await r.tap( '#btn-isolate' ); await zoomCalm( r );
      const one = await now( r ); await L.pickRegions( r, [ 'lower_limb' ] );
      await r.waitForFunction( () => window.skullApp?.section?.id && ! window.skullApp.section.id.includes( 'lower_limb' ) && window.skullApp.viewer?.parts?.size > 0, null, { timeout: 90000 } ); await r.waitForTimeout( 3000 ); await zoomCalm( r );
      const left = await now( r ); t.ok( one.drawn === 1 && left.drawn > 10 && ! left.hidden && ! left.keeping, 'the region of the only part taken out: the other one stands there, not an empty stage', JSON.stringify( [ one, left ] ) );
      await t.shot( 'onlythis-region-out', r ); await ctx.close();
    },
  },
  {
    // (person, 2026-12-28: "The landmark lines should disappear when far away or zoomed out")
    id: 'farlines', title: 'The lines on the model go when it is far away and come back close by', orientations: [ 'portrait' ],
    async run( t ) {
      for ( const [ q, part, line ] of [ [ 'skull', 'frontal_bone', true ], [ 'mix-lower_limb--bone', 'femur_r', false ] ] ) {
        const { ctx, page: p } = await t.open( '?section=' + q ), does = ( f, a ) => p.evaluate( f, a );
        await L.dismissHints( p ); await zoomCalm( p );
        const [ GONE, WHOLE ] = await does( async () => { const m = await import( './js/far.js' ); return [ m.GONE, m.WHOLE ]; } );
        // (px: how many pixels of the screen a metre of the body takes there)
        const stand = async ( px ) => { await does( ( px ) => { const v = window.skullApp.viewer, g = v.controls.target; v._updateMaxDistance(); const w = v.camera.position.clone().sub( g ), far = v.height / 2 / Math.tan( v.camera.fov * Math.PI / 360 ) / px; v.camera.position.copy( g ).add( w.setLength( px ? Math.min( far, v.controls.maxDistance ) : v.controls.maxDistance ) ); v.controls.update(); v.requestRender(); }, px ); await zoomCalm( p );
          await does( async () => { const v = window.skullApp.viewer; for ( let i = 0; i < 300 && ! v.innerLines.settled; i ++ ) { v.requestRender(); await new Promise( ( r ) => setTimeout( r, 100 ) ); } } ); };
        // the picture as it is and with every line of the kind taken for far off: how many dots change
        const differs = ( what ) => does( ( what ) => {
          const app = window.skullApp, v = app.viewer, I = v.innerLines, gl = v.renderer.getContext(), W = gl.drawingBufferWidth, H = gl.drawingBufferHeight, mats = what === 'folds' ? [ I.material, I.namedMaterial ] : [ app.landmarks.regions.material ];
          const take = () => { v.renderNow(); const a = new Uint8Array( W * H * 4 ); gl.readPixels( 0, 0, W, H, gl.RGBA, gl.UNSIGNED_BYTE, a ); return a; };
          const a = take(), was = mats.map( ( m ) => m.uniforms.uViewport );
          const drawn = I.mesh.visible, low = { value: was[ 0 ].value.clone() }; low.value.y = 1e-3;
          if ( what === 'folds' ) { I.mesh.material = I.namedMesh.material = new I.material.constructor( { vertexShader: 'void main() { gl_Position = vec4( 2.0, 2.0, 2.0, 1.0 ); }', fragmentShader: 'void main() { gl_FragColor = vec4( 0.0 ); }' } ); } else mats[ 0 ].uniforms.uViewport = low;
          const b = take();
          I.mesh.material = I.material; I.namedMesh.material = I.namedMaterial; mats.forEach( ( m, i ) => { m.uniforms.uViewport = was[ i ]; } ); v.renderNow();
          let n = 0; for ( let i = 0; i < a.length; i += 4 ) if ( Math.abs( a[ i ] - b[ i ] ) + Math.abs( a[ i + 1 ] - b[ i + 1 ] ) + Math.abs( a[ i + 2 ] - b[ i + 2 ] ) > 24 ) n ++;
          return { n, drawn };
        }, what );
        await stand( WHOLE + 700 ); const near = await differs( 'folds' );
        t.ok( near.drawn && near.n > 60, q + ': close by, the ink lines of ridges and folds are there (' + near.n + ' dots)', JSON.stringify( near ) );
        await stand( 0 ); const far = await differs( 'folds' ), px = await does( () => { const v = window.skullApp.viewer; return v.height / 2 / Math.tan( v.camera.fov * Math.PI / 360 ) / v.camera.position.distanceTo( v.controls.target ); } );
        t.ok( px <= GONE && ! far.drawn && ! far.n, q + ': zoomed out as far as it goes, none is left, and none is worked out (' + Math.round( px ) + ' pixels to a metre)', JSON.stringify( far ) );
        await t.shot( 'farlines-' + part, p );
        await does( ( id ) => window.skullApp.pickFromList( id ), part ); await zoomCalm( p ); await does( () => window.skullApp.viewer.setApart( false, 0 ) ); await L.openCardTab( p, 'landmarks' ); await zoomCalm( p );
        await stand( WHOLE + 700 ); const edges = await differs( 'borders' );
        await stand( 0 ); const none = await differs( 'borders' );
        t.ok( edges.n > 60 && ! none.n, part + ': the borders of its coloured landmarks are there close by (' + edges.n + ' dots) and gone zoomed out', JSON.stringify( { edges, none } ) );
        // a figure for a page of the notes is no view from far off: it has them however small it is; a picture of the view as it stands has what the view has
        const figure = ( size ) => does( async ( size ) => {
          const { takeStill } = await import( './js/still.js' ), app = window.skullApp, m = app.landmarks.regions.material, own = m.uniforms.uNearer;
          const take = () => takeStill( app, size, ( c ) => { const x = document.createElement( 'canvas' ).getContext( '2d', { willReadFrequently: true } ); x.canvas.width = c.width; x.canvas.height = c.height; x.drawImage( c, 0, 0 ); return x.getImageData( 0, 0, c.width, c.height ).data; }, null );
          const a = take(); m.uniforms.uNearer = { value: 1e-6 }; const b = take(); m.uniforms.uNearer = own;
          let n = 0; for ( let i = 0; i < a.length; i += 4 ) if ( Math.abs( a[ i ] - b[ i ] ) + Math.abs( a[ i + 1 ] - b[ i + 1 ] ) + Math.abs( a[ i + 2 ] - b[ i + 2 ] ) > 24 ) n ++;
          return { n, after: own.value };
        }, size ), fig = await figure( { w: 500, h: 500 } ), seen = await figure( null );
        t.ok( fig.n > 20 && ! seen.n && fig.after === 1 && seen.after === 1, part + ': a figure for the notes keeps its lines (' + fig.n + ' dots), a picture of the view as it stands has none', JSON.stringify( { fig, seen } ) );
        const names = await does( () => document.querySelectorAll( '#landmark-labels > *' ).length ); t.ok( names > 0, part + ': the names stay in both', String( names ) );
        const area = await does( () => { const l = window.skullApp.landmarks, id = l.regions.overlay.shown[ 0 ].id; l.select( id, { source: 'tree' } ); return id; } ); await zoomCalm( p ); await stand( 0 );
        const kept = await does( () => { const r = window.skullApp.landmarks.regions; return { sel: r.material.uniforms.uSel.value, shown: !! r.overlay }; } );
        t.ok( kept.sel >= 0 && kept.shown, area + ' picked: it stays marked zoomed out', JSON.stringify( kept ) );
        // a landmark that is a line itself (js/curves.js): solid close by, gone zoomed out, there again when it is the one picked
        if ( line ) {
          const curves = await does( () => [ ...window.skullApp.landmarks.curves.byId.values() ].map( ( r ) => [ r.id, r.part ] )[ 0 ] );
          if ( curves ) {
            const see = () => does( ( id ) => { const v = window.skullApp.viewer, c = window.skullApp.landmarks.curves; v.renderNow(); const i = c.shown.get( id ); return i ? [ i.group.visible, i.mat.opacity ] : null; }, curves[ 0 ] );
            await does( ( id ) => { const v = window.skullApp.viewer; v.showAll(); window.skullApp.landmarks.clearSelection(); window.skullApp.pickFromList( id ); }, curves[ 1 ] ); await zoomCalm( p ); await does( () => window.skullApp.viewer.setApart( false, 0 ) ); await zoomCalm( p );
            await stand( WHOLE + 1500 ); const c1 = await see(); await stand( 0 ); const c0 = await see();
            await does( ( id ) => window.skullApp.landmarks.select( id, { source: 'tree' } ), curves[ 0 ] ); await zoomCalm( p ); await stand( 0 ); const c2 = await see();
            t.ok( c1?.[ 0 ] && c1[ 1 ] === 1 && c0 && ! c0[ 0 ] && c2?.[ 0 ] && c2[ 1 ] === 1, curves[ 0 ] + ', a line itself: there close by, gone zoomed out, kept when it is the one picked', JSON.stringify( [ c1, c0, c2 ] ) );
          }
        }
        await ctx.close();
      }
      // a line on both hip bones: the one on the other side goes and comes with it, and stays while its landmark is picked
      const { ctx, page: p } = await t.open( '?section=pelvis' ), does = ( f, a ) => p.evaluate( f, a );
      await L.dismissHints( p ); await zoomCalm( p );
      const stand = ( px ) => does( ( px ) => { const v = window.skullApp.viewer, g = v.controls.target; v._updateMaxDistance(); const w = v.camera.position.clone().sub( g ), far = v.height / 2 / Math.tan( v.camera.fov * Math.PI / 360 ) / ( px || 1e-3 );
        v.camera.position.copy( g ).add( w.setLength( px ? far : v.controls.maxDistance ) ); v.controls.update(); v.renderNow(); }, px );
      const both = () => does( () => { const v = window.skullApp.viewer, out = { own: [], other: [] }; v.renderNow();
        v.scene.traverse( ( o ) => { const kind = o.userData?.landmarkCurve ? 'own' : o.isGroup && o.userData?.landmarkTwin ? 'other' : null; if ( kind ) out[ kind ].push( [ String( o.userData.landmarkCurve || o.userData.landmarkTwin ).split( '@' )[ 0 ], o.visible ] ); } ); return out; } );
      const pair = await does( () => { const m = window.skullApp.landmarks, r = [ ...m.curves.byId.values() ].find( ( r ) => /^hip_bone_r$/.test( r.part ) ); return r ? [ r.id, r.part ] : null; } );
      t.ok( !! pair, 'the hip bone has a landmark that is a line' );
      if ( pair ) {
        await does( ( id ) => window.skullApp.pickFromList( id ), pair[ 1 ] ); await zoomCalm( p ); await does( () => window.skullApp.viewer.setApart( false, 0 ) ); await L.openCardTab( p, 'landmarks' ); await zoomCalm( p );
        await stand( 3000 ); const close = await both(); await stand( 0 ); const away = await both(), on = ( l ) => l.map( ( x ) => x[ 1 ] );
        t.ok( close.own.length && close.other.length && on( close.own ).every( Boolean ) && on( close.other ).every( Boolean ) && ! on( away.own ).some( Boolean ) && ! on( away.other ).some( Boolean ), 'the lines of the hip bone and of the one on the other side: there close by, gone zoomed out', JSON.stringify( { close, away } ) );
        await does( ( id ) => window.skullApp.landmarks.select( id, { source: 'tree' } ), pair[ 0 ] ); await zoomCalm( p ); await stand( 0 ); const kept = await both(), card = pair[ 0 ].split( '@' )[ 0 ], right = ( l ) => l.some( ( x ) => x[ 0 ] === card ) && l.every( ( x ) => x[ 1 ] === ( x[ 0 ] === card ) );
        t.ok( right( kept.own ) && right( kept.other ), pair[ 0 ] + ' picked: its line stays on both sides, the others are gone', JSON.stringify( kept ) );
      }
      await ctx.close();
    },
  },
  {
    // (person 2026-12-19, again 2026-12-22 on 9.24.0: "when loading new regions the view resets and the selected part
    // get unselected please fix"; "whatever model state is (hide, only this, put back/spread, show all) should be
    // remembered when add more regions removing regions adding layers") Adding or removing a region in the picker, or
    // adding a layer on the layer bar, opens another page: the camera, the selected part and its card, the hidden
    // parts, "only this" and spread must be as they were.
    id: 'keepview', title: 'Adding or removing regions and layers keeps the view, the selection and what is hidden', orientations: [ 'portrait' ],
    async run( t ) {
      const { ctx, page: p } = await t.open( '?section=mix-upper_limb--bone-muscle' );
      await L.dismissHints( p );
      const ready = async () => { await p.waitForFunction( () => window.skullApp?.viewer?.parts?.size > 0 && window.skullApp.viewer.level && ! window.skullApp.viewer.tween, null, { timeout: 240000 } ); await p.waitForTimeout( 5000 );
        // (2026-12-22: on the live site the card's text came late once, and the picture was measured during the 180 ms
        // slide that makes room for the card) the slide and any move of the camera have ended, twice in a row
        await p.waitForFunction( () => { const v = window.skullApp.viewer, still = ! v._offT && ! v.tween; window.__still = still ? ( window.__still || 0 ) + 1 : 0; return window.__still >= 3; }, null, { timeout: 20000, polling: 300 } ).catch( () => {} ); };
      const state = () => p.evaluate( () => { const v = window.skullApp.viewer, c = v.camera, q = v.parts.get( 'humerus_r' ), W = v.width, H = v.height;
        let scr = null; if ( q?.mesh ) { const bb = q.def.bbox, V = c.position.clone().set( ( bb.min[ 0 ] + bb.max[ 0 ] ) / 2, ( bb.min[ 1 ] + bb.max[ 1 ] ) / 2, ( bb.min[ 2 ] + bb.max[ 2 ] ) / 2 ).project( c ); scr = [ Math.round( ( V.x + 1 ) * W / 2 ), Math.round( ( 1 - V.y ) * H / 2 ) ]; }
        return { sec: window.skullApp.section.id, sel: v.selected, card: ! document.getElementById( 'card' ).hidden, hidden: [ ...v.parts ].filter( ( [ , x ] ) => x.hidden && ! x.aux ).map( ( [ k ] ) => k ).sort().join(),
          shown: v.shownCount(), apart: v.apart.on, scr, far: c.position.distanceTo( v.controls.target ), parts: v.parts.size }; } );
      const same = ( a, b, what, opt = {} ) => {
        t.ok( b.sel === a.sel, what + ': the selected part stays selected', b.sel + ' (was ' + a.sel + ')' );
        t.ok( b.card === a.card, what + ': its card stays open' );
        if ( ! opt.only ) t.ok( b.hidden === a.hidden, what + ': the hidden parts stay hidden', b.hidden + ' (was ' + a.hidden + ')' );
        else t.ok( a.shown === 1 && b.shown === 1, what + ': "only this" still shows only this bone, nothing of what was added', a.shown + ', ' + b.shown + ' parts shown' );
        t.ok( b.apart === a.apart, what + ': spread stays ' + ( a.apart ? 'on' : 'off' ) );
        if ( ! a.apart ) t.ok( Math.abs( b.far / a.far - 1 ) < 0.02, what + ': the zoom stays', b.far.toFixed( 3 ) + ' m (was ' + a.far.toFixed( 3 ) + ' m)' );
        if ( ! a.apart ) t.ok( !! b.scr && Math.hypot( b.scr[ 0 ] - a.scr[ 0 ], b.scr[ 1 ] - a.scr[ 1 ] ) < 6, what + ': the view does not move (the part stays at the same place on screen)', JSON.stringify( b.scr ) + ' (was ' + JSON.stringify( a.scr ) + ')' );
      };
      const pickRegion = async ( region, has ) => {
        await L.pickRegions( p, [ region ] );
        await p.waitForFunction( ( [ r, has ] ) => window.skullApp?.section?.id && /^mix-/.test( window.skullApp.section.id ) === true && window.skullApp.section.id.includes( r ) === has && window.skullApp.viewer?.parts?.size > 0, [ region, has ], { timeout: 90000 } ).catch( () => {} );
        await ready();
      };
      await ready();
      // 1. a bone picked, put back, another bone hidden, the view turned by hand
      await p.evaluate( async () => { const app = window.skullApp, v = app.viewer; app.pickFromList( 'humerus_r' );
        // (the pick spreads by itself a moment later: waited for, then put back)
        const t0 = performance.now(), wait = ( ms ) => new Promise( ( r ) => setTimeout( r, ms ) );
        while ( ! ( v.selected === 'humerus_r' && v._ap.on && ! v._planJob && ! v._turn && ! v._ap.anim && ! v.tween ) && performance.now() - t0 < 120000 ) await wait( 200 );
        await wait( 800 );
        v.setApart( false, 0 ); await wait( 300 ); v.parts.get( 'radius_r' ).hidden = true; v.applyVisibility(); v.emit( 'visibility' );
        const c = v.camera, g = v.controls.target; c.position.set( g.x + 0.5, g.y + 0.25, g.z - 0.45 ); c.lookAt( g ); v.controls.update(); v.requestRender( true ); } );
      await p.waitForTimeout( 1500 );
      const a0 = await state(); await t.shot( 'keepview-before', p );
      await pickRegion( 'thorax', true );
      const a1 = await state(); t.ok( a1.parts > a0.parts, 'a region is added (' + a1.sec + ')' ); same( a0, a1, 'region added' ); await t.shot( 'keepview-region-added', p );
      // 2. a layer added on the layer bar
      await p.evaluate( () => [ ...document.querySelectorAll( '#layer-bar button' ) ].find( ( b ) => b.getAttribute( 'aria-pressed' ) !== 'true' && ! b.disabled )?.click() );
      await p.waitForFunction( ( n ) => window.skullApp?.viewer?.parts?.size > n, a1.parts, { timeout: 90000 } ).catch( () => {} ); await ready();
      const a2 = await state(); t.ok( a2.parts > a1.parts, 'a layer is added (' + a2.sec + ')' ); same( a0, a2, 'layer added' ); await t.shot( 'keepview-layer-added', p );
      // 3. the region taken away again
      await pickRegion( 'thorax', false );
      const a3 = await state(); t.ok( a3.parts < a2.parts, 'the region is removed (' + a3.sec + ')' ); same( a0, a3, 'region removed' );
      // 4. "only this" and spread on, then a region added
      await p.evaluate( async () => { const v = window.skullApp.viewer; v.isolate( 'humerus_r' ); await new Promise( ( r ) => setTimeout( r, 800 ) ); v.setApart( true, 0 ); } );
      await p.waitForTimeout( 2500 );
      const b0 = await state();
      await pickRegion( 'thorax', true );
      const b1 = await state(); same( b0, b1, 'only this + spread, region added', { only: true } ); await t.shot( 'keepview-only-spread', p );
      await ctx.close();
    },
  },
  {
    // (person 2026-12-19: "the animation should apply to all layers not just muscles and bones"; 2026-12-22 on 9.24.0:
    // "all layers should animate when they are turned on. The ligaments on fingers are static when playing animation")
    // With every layer on, a muscle's Play carries the parts of every other layer that lie on the moving bones
    // (ligaments, nerves, and any later layer: the rule is whatever is not a bone, cartilage, tooth or muscle).
    id: 'layersmove', title: 'Every layer that is on moves with the bones during a muscle\'s Play', orientations: [ 'portrait' ],
    async run( t ) {
      const VIEWS = [
        [ 'mix-upper_limb--bone-muscle-ligament-nerve', [ 'muscle.flexor_digitorum_profundus_r', 'muscle.extensor_digitorum_r', 'muscle.deltoid_r', 'muscle.biceps_brachii_r' ] ],
        [ 'mix-lower_limb--bone-muscle-ligament-nerve', [ 'muscle.flexor_digitorum_longus_r', 'muscle.rectus_femoris_r', 'muscle.gastrocnemius_r', 'muscle.iliopsoas_r' ] ],
        [ 'mix-skull-vertebral_column-thorax--bone-muscle-ligament-nerve', [ 'muscle.sternocleidomastoid_r', 'muscle.masseter_r' ] ],
        // (two regions that both tell of the shoulder's joints: 2026-12-23, the rhomboids' Play moved no bone there)
        [ 'mix-vertebral_column-thorax-upper_limb--bone-muscle-ligament-nerve', [ 'muscle.rhomboid_major_r', 'muscle.deltoid_r' ] ],
      ];
      let points = 0;
      for ( const [ sec, ids ] of VIEWS ) {
        const { ctx, page } = await t.open( '?section=' + sec );
        await L.dismissHints( page );
        await page.waitForFunction( () => window.skullApp?.viewer?.level && [ ...window.skullApp.viewer.parts.keys() ].some( ( k ) => k.startsWith( 'muscle.' ) ), null, { timeout: 240000 } ).catch( () => {} );
        await page.waitForTimeout( 2500 );
        let shot = false;
        for ( const id of ids ) {
          if ( ! await page.evaluate( ( id ) => window.skullApp.viewer.parts.has( id ), id ) ) continue;
          const r = await page.evaluate( carriedCheck, id );
          if ( r.norow ) continue;
          points += r.points;
          t.ok( r.moved_bones > 0 && ! r.lost, sec + ': the Play of ' + id + ' moves bones (' + r.moved_bones + '), and no muscle gets lost on the way', r.lost || '' );
          t.ok( r.left === 0, sec + ': ' + id + ' carries every other layer on the bones it moves (' + r.points + ' points of ' + ( r.layers.join( ', ' ) || 'no layer' ) + ')', r.e.join( '; ' ) );
          if ( ! shot && r.points ) { shot = true; await page.evaluate( () => { const g = document.getElementById( 'motion-range' ); g.value = '1'; g.dispatchEvent( new Event( 'input' ) ); } ); await page.waitForTimeout( 1500 ); await t.shot( 'layersmove-' + sec.split( '--' )[ 0 ], page ); }
        }
        await ctx.close();
      }
      t.ok( points > 500, 'points of other layers on moving bones were looked at (' + points + ')' );
      // (2026-12-22, on 10.0.0: with the bones layer left out in the picker the biceps took the whole leg along, and the
      // ligaments, nerves and vessels stood still) the same Play moves the same parts just as far without the bones layer
      const moved = {};
      for ( const sec of [ 'mix-upper_limb-lower_limb--bone-muscle-ligament-nerve-vessel', 'mix-upper_limb-lower_limb--muscle-ligament-nerve-vessel' ] ) {
        const { ctx, page } = await t.open( '?section=' + sec + '&level=medium' );
        await L.dismissHints( page );
        await page.waitForFunction( () => window.skullApp?.viewer?.level && [ ...window.skullApp.viewer.parts.keys() ].some( ( k ) => k.startsWith( 'muscle.' ) ), null, { timeout: 240000 } ).catch( () => {} );
        await page.waitForTimeout( 2500 );
        for ( const id of [ 'muscle.biceps_brachii_r', 'muscle.semitendinosus_r' ] ) ( moved[ id ] ||= [] ).push( await page.evaluate( movedCheck, id ) );
        await page.evaluate( () => { const g = document.getElementById( 'motion-range' ); if ( g ) { g.value = '1'; g.dispatchEvent( new Event( 'input' ) ); } } ); await page.waitForTimeout( 1500 ); await t.shot( 'layersmove-' + ( sec.includes( '--bone' ) ? 'bones' : 'nobones' ), page );
        await ctx.close();
      }
      for ( const [ id, [ a, b ] ] of Object.entries( moved ) ) {
        const other = Object.keys( a?.out || {} ).filter( ( k ) => ! ( Math.abs( a.out[ k ] - ( b?.out[ k ] ?? NaN ) ) <= 1 ) );
        t.ok( !! a && !! b && ! other.length, id + ': without the bones layer every part moves as it does with it', other.slice( 0, 8 ).map( ( k ) => k + ' ' + b?.out[ k ] + ' mm, not ' + a.out[ k ] ).join( '; ' ) );
        const leg = id.includes( 'brachii' ), still = Object.entries( b?.region || {} ).filter( ( [ m ] ) => m.startsWith( leg ? 'lower_limb' : 'upper_limb' ) ).flatMap( ( [ , l ] ) => l ).filter( ( k ) => b.out[ k ] > 1 );
        t.ok( !! b && ! still.length && [ 'muscle', 'ligament', 'nerve' ].every( ( l ) => b.layers[ l ] ), id + ': the other limb stays still, and ligaments and nerves go along', still.slice( 0, 8 ).join( ', ' ) + ' ' + JSON.stringify( b?.layers ) );
      }
    },
  },
  {
    // (person 2026-12-19: "if outlines are turned off, all outlines should be turned off even when a part is selected"; and
    // 2026-12-22: "no outlines should not apply to the blue highlight") With the Outlines switch off nothing has a black line, the
    // selected part included, and the blue highlight is drawn as it was: on a part of every layer with two regions on and during
    // a Play. Switched on again, the black lines are back.
    id: 'outlinesoff', title: 'Outlines off: the black lines go, the blue highlight stays', orientations: [ 'portrait' ],
    async run( t ) {
      const { ready, quick, still, both, pick } = blueEdge( t );
      await Promise.all( [ async () => {
        const { ctx, page: p } = await t.open( '?section=skull' );
        await ready( p ); await L.dismissHints( p ); await quick( p );
        await pick( p, 'mandible' ); await both( p, 'skull, mandible', { shot: 'outlinesoff-skull', again: true } );
        await ctx.close();
      }, async () => {
        const { ctx, page: p } = await t.open( '?section=mix-pelvis-lower_limb--bone-muscle-ligament-nerve-vessel' );
        await ready( p ); await L.dismissHints( p ); await quick( p );
        for ( const id of [ 'tibia_r', 'muscle.gastrocnemius_r', 'lig.patellar_r', 'nerve.sciatic_r', 'artery.femoral_r' ] ) { await pick( p, id ); await both( p, 'pelvis and leg, ' + id, id.startsWith( 'muscle' ) ? { shot: 'outlinesoff-muscle', again: true } : {} ); }
        // during a Play
        await pick( p, 'muscle.gastrocnemius_r' );
        const plays = await p.evaluate( () => { const g = document.getElementById( 'motion-range' ); if ( ! g ) return false; g.value = String( ( + g.min + + g.max ) / 2 || 0.5 ); g.dispatchEvent( new Event( 'input' ) ); return true; } );
        t.ok( plays, 'the muscle has a Play' ); await still( p );
        await both( p, 'pelvis and leg, a Play half way', { shot: 'outlinesoff-play' } );
        await ctx.close();
      } ].map( ( f ) => f() ) );
    },
  },
  {
    // (the same for the part that a review question marks, and in a cut view, which has no black lines of its own)
    id: 'outlinesreview', title: 'Outlines off: the part a question marks and a cut view keep the blue highlight', orientations: [ 'portrait' ],
    async run( t ) {
      const { look, ready, quick, still, drawn, both } = blueEdge( t );
      await Promise.all( [ async () => {
        const { ctx, page: p } = await t.open( '?section=mix-lower_limb--bone-muscle-ligament-nerve' );
        await ready( p ); await L.dismissHints( p ); await quick( p );
        // the part a question marks, opened in the review as she meets it, one of each layer
        await p.waitForFunction( () => window.skullApp?.review?.runner && window.skullApp.review.engine?.q?.size && window.skullApp.viewer.treesReady, null, { timeout: 90000 } );
        await p.evaluate( () => document.getElementById( 'btn-review' ).click() ); await p.waitForTimeout( 1500 );
        for ( const layer of [ 'bone', 'muscle', 'ligament', 'nerve' ] ) {
          const item = await p.evaluate( ( layer ) => {
            const f = window.skullApp.review, e = f.engine, v = window.skullApp.viewer;
            const q = [ ...e.q.values() ].find( ( q ) => { const w = q.kind === 'name_it' && e.view( q, {} ); return w?.mark && w.mark.type !== 'landmark' && w.mark.parts.every( ( x ) => { const m = v.parts.get( f.modelPart( x ) ); return m && ( m.def.layer || 'bone' ) === layer; } ); } );
            if ( ! q ) return null;
            const kinds = f.saved.kinds; f.saved.kinds = [ 'name_it' ];
            f.beginExam( 1, null, { only: new Set( [ q.item ] ), kind: 'quick', timed: false, label: '' } ); f.saved.kinds = kinds;
            return q.item;
          }, layer );
          await p.waitForTimeout( 600 ); await still( p ); await both( p, 'review, the ' + layer + ' question about "' + item + '"', layer === 'muscle' ? { shot: 'outlinesoff-review' } : {} );
        }
        await ctx.close();
      }, async () => {
        // a cut view draws no black lines of its own: the blue edge is there with the switch on and off
        const { ctx, page: p } = await t.open( '?section=bone_tissue' );
        await ready( p ); await L.dismissHints( p ); await quick( p );
        await p.evaluate( () => window.skullApp.pickFromList( 'bc_compact_bone' ) ); await still( p );
        const cut = await look( p ), cutOn = await drawn( p );
        t.ok( cut.line && cut.xray, 'a cut view (no ink of its own) has the blue line on the selected part', JSON.stringify( cut ) );
        await p.evaluate( () => window.skullApp.setOutlines( false ) ); await p.waitForTimeout( 400 );
        const cutOff = await drawn( p ); await p.evaluate( () => window.skullApp.setOutlines( true ) );
        t.ok( cutOff.edge > 200 && cutOff.edge === cutOn.edge && cutOff.black === 0, 'a cut view keeps it with outlines off', JSON.stringify( { cutOn, cutOff } ) );
        // a note's picture turned in 3D (js/pic_view.js) borrows the view and puts it back: the cut view draws no ink in it
        // (its still had none) and has its blue line again afterwards
        const borrowed = await p.evaluate( async () => { const app = window.skullApp, v = app.viewer, wait = ( ms ) => new Promise( ( r ) => setTimeout( r, ms ) );
          const map = JSON.parse( document.querySelector( 'script[type=importmap]' ).textContent ).imports, mod = await import( new URL( map[ './js/pic_view.js' ] || './js/pic_view.js', location.href ).href );
          const meta = mod.partMeta( app, v.selected ); delete meta.solo; delete meta.keep; meta.kind = 'view';
          const c = document.createElement( 'canvas' ); c.width = c.height = 200; document.body.append( c );
          const s = mod.openViewEdit( app, meta, c, 1, 200 ); await wait( 500 );
          const hulls = [ ...v.parts.values() ].filter( ( x ) => x.hullMesh?.visible ).length; s?.close(); c.remove(); await wait( 300 );
          return { opened: !! s, hulls }; } );
        const after = await look( p );
        t.ok( borrowed.opened && borrowed.hulls === 0, 'a picture of the cut view turned in 3D has no ink either', JSON.stringify( borrowed ) );
        t.ok( after.line && after.rim && after.xray, 'after that picture is closed the cut view still has its blue line', JSON.stringify( after ) );
        await ctx.close();
      } ].map( ( f ) => f() ) );
    },
  },
  {
    // (joint-surface cartilage, 2026-12-22) A sheet of cartilage lies on the very places a bone's joint landmarks are painted
    // on. While a bone's landmarks are coloured its sheets go see-through, on both sides where both are painted, and a tap
    // goes through them to the landmark; as soon as nothing is painted they are solid again.
    id: 'cartfade', title: 'Cartilage steps back while the landmarks of its bone are coloured, and comes back', orientations: [ 'portrait' ],
    async run( t ) {
      const look = ( p ) => p.evaluate( () => { const v = window.skullApp.viewer, c = [ ...v.parts.values() ].filter( ( q ) => q.def.class === 'joint_cartilage' ), d = window.skullApp.landmarks.regions.display;
        return { sel: v.selected, painted: d?.part || null, place: d?.selected || null, bare: [ ...( v._bare || [] ) ], faded: c.filter( ( q ) => q.faded ).map( ( q ) => q.def.id ), shown: c.filter( ( q ) => q.mesh?.visible ).length, all: c.length }; } );
      const open = async ( section, bone ) => {
        const { ctx, page: p } = await t.open( '?section=' + section );
        await p.waitForFunction( () => window.skullApp?.viewer?.parts?.size > 0 && window.skullApp.viewer.level && window.skullApp.landmarks, null, { timeout: 240000 } ); await L.dismissHints( p );
        const first = await look( p ); t.ok( first.all > 0 && first.shown === first.all && ! first.faded.length, section + ': at first every sheet of cartilage is solid', JSON.stringify( first ) );
        await p.evaluate( ( id ) => window.skullApp.pickFromList( id ), bone ); await p.waitForTimeout( 1500 ); await L.openCardTab( p, 'landmarks', 1500 );
        const on = await look( p ); t.ok( on.painted === bone && on.bare.length > 0 && on.bare.every( ( id ) => on.faded.includes( id ) ), section + ': the landmarks of ' + bone + ' are coloured and its cartilage is see-through', JSON.stringify( on ) );
        return { ctx, p };
      };
      // (a landmark that a neighbouring bone covers leaves its bone alone in the view: all of them back first)
      const back = async ( p, name ) => { await p.evaluate( () => { const v = window.skullApp.viewer; v.showAll(); v.select( null ); } ); await p.waitForTimeout( 1200 ); const s = await look( p ); t.ok( ! s.bare.length && ! s.faded.length, name + ': nothing chosen, every sheet is solid again', JSON.stringify( s ) ); };
      const leg = await open( 'mix-lower_limb--bone-ligament', 'femur_r' ), place = 'femur.patellar_surface', p = leg.p;
      // (the kneecap lies in front of the place: the other bones are hidden first. "Only this" would hide the cartilage too)
      await p.evaluate( () => { const v = window.skullApp.viewer; v.setPartsHidden( [ ...v.parts ].filter( ( [ id, q ] ) => id !== 'femur_r' && ( q.def.layer || 'bone' ) === 'bone' && ! q.aux ).map( ( [ id ] ) => id ), true ); v.focusPart( 'femur_r' ); } ); await p.waitForTimeout( 2200 );
      const at = await p.evaluate( ( id ) => { const a = window.skullApp, v = a.viewer, q = a.landmarks.pins.worldPoint( id ).project( v.camera ), r = v.canvas.getBoundingClientRect(); return { x: r.left + ( q.x + 1 ) / 2 * r.width, y: r.top + ( 1 - q.y ) / 2 * r.height }; }, place );
      await p.touchscreen.tap( at.x, at.y ); await p.waitForTimeout( 1500 );
      const hit = await look( p ); t.ok( hit.sel === 'femur_r' && hit.place === place, 'a tap on the patellar surface goes through its cartilage', JSON.stringify( hit ) );
      await t.shot( 'cartfade-femur', p );
      await p.evaluate( () => window.skullApp.landmarks.setGlobal( false ) ); await p.waitForTimeout( 900 );
      const off = await look( p ); t.ok( ! off.bare.length, 'landmark colours switched off: its cartilage is no longer held back', JSON.stringify( off ) );
      await p.evaluate( () => window.skullApp.landmarks.setGlobal( true ) ); await p.waitForTimeout( 900 );
      await back( p, 'leg' ); await leg.ctx.close();
      const pelvis = await open( 'mix-pelvis--bone-ligament', 'hip_bone_r' );
      await pelvis.p.evaluate( () => window.skullApp.landmarks.select( 'joint.pubic_symphysis@hip_bone_r' ) ); await pelvis.p.waitForTimeout( 2200 );
      const both = await look( pelvis.p ); t.ok( [ 'r', 'l' ].every( ( s ) => both.bare.includes( 'cart.symphysial_surface_' + s ) ), 'the pubic symphysis, painted on both hip bones: the cartilage of both is see-through', JSON.stringify( both ) );
      await t.shot( 'cartfade-symphysis', pelvis.p );
      await back( pelvis.p, 'pelvis' ); await pelvis.ctx.close();
    },
  },
  {
    // (joint-surface cartilage, 2026-12-23) With everything around the picked part opening up (11.1.0) the bones of a joint go
    // apart, and a sheet of cartilage that lies on several of them (all finger joints are one part) was moved as one piece: its
    // pieces hung in the air up to 5 cm beside their bones. Each run of its points, and each of its ink lines, goes with its own
    // bone (js/riders.js). Measured against the same mesh put back: points and lines have to have gone as far as the bone.
    id: 'cartspread', title: 'Spread: cartilage goes with the bone it lies on, piece by piece, and can be picked there; picked, it stays', orientations: [ 'portrait' ],
    async run( t ) {
      const inPage = () => {
        const v = window.skullApp.viewer, wait = ( ms ) => new Promise( ( r ) => setTimeout( r, ms ) );
        const sheets = [ ...v.parts ].filter( ( [ , p ] ) => p.def.on ).map( ( [ id, p ] ) => [ id, p, typeof p.def.on === 'string' ? null : p.def.on ] );
        const way = ( id ) => { const p = v.parts.get( id ); return p?.mesh ? p.mesh.matrix.elements.slice( 12, 15 ) : [ 0, 0, 0 ]; }, len = ( a ) => Math.hypot( ...a );
        const points = ( p ) => p.mesh.geometry.getAttribute( 'position' ).array;
        const T = window.__cart = {
          wait, sheets, way, len,
          async still( most = 20000 ) { const t0 = performance.now(); while ( performance.now() - t0 < most && ( v._planJob || v._ap.anim || v._apartWait || v.tween ) ) await wait( 30 ); await wait( 60 ); },
          // the ink lines of a sheet on screen: [ the list, from, how many ]
          lines( id ) { const g = v.innerLines.mesh.geometry, S = g.getAttribute( 'aPart' )?.array, s = v.innerLines.slot.get( id ); if ( ! S ) return null; const i = S.indexOf( s ); return i < 0 ? null : [ g, i, S.lastIndexOf( s ) + 1 - i ]; },
          async inked( most = 60000 ) { const t0 = performance.now(); while ( performance.now() - t0 < most && ! ( v.innerLines.settled && sheets.every( ( [ id ] ) => T.lines( id ) ) ) ) { v.requestRender(); await wait( 120 ); } return sheets.every( ( [ id ] ) => T.lines( id ) ); }, // (not requestRender( true ): that counts as moving, and lines are laid only at rest)
          // where everything is now, and for the sheets how far each bone they lie on went
          take() { return new Map( sheets.map( ( [ id, p, on ] ) => { const L = T.lines( id ), P = points( p ), cut = ( k ) => L && L[ 0 ].getAttribute( k ).array.slice( L[ 1 ] * 3, ( L[ 1 ] + L[ 2 ] ) * 3 );
            return [ id, { own: way( id ), P: P.slice(), g: L && L[ 0 ], a: cut( 'aA' ), b: cut( 'aB' ), runs: ( on ? Object.values( on ).find( ( r ) => r.reduce( ( n, x ) => n + x[ 1 ], 0 ) * 3 === P.length ) : [ [ p.def.on, P.length / 3 ] ] ).map( ( [ b, k ] ) => [ b, k, way( b ) ] ),
              inks: ( p.def.on_lines || [ [ typeof p.def.on === 'string' ? p.def.on : '', L ? L[ 2 ] : 0 ] ] ).map( ( [ b, k ] ) => [ b, k, way( b ) ] ) } ]; } ) ); },
          // the farthest any point or line end stands from where its own bone took it (mm); centre: the part spread around, which stays
          off( now, home, centre ) {
            const out = { mm: 0, at: '', went: 0, lines: 0, runs: 0 };
            for ( const [ id, N ] of now ) {
              const H = home.get( id );
              const see = ( list, A, B, what ) => { let i = 0; for ( const [ b, k, w0 ] of list ) { const w = id === centre ? [ 0, 0, 0 ] : w0; if ( len( w ) > 1e-6 ) out.went = Math.max( out.went, 1000 * len( w ) ); out[ what ] ++; for ( const e = i + k * 3; i < e; i += 3 ) { const d = 1000 * Math.hypot( A[ i ] + N.own[ 0 ] - B[ i ] - w[ 0 ], A[ i + 1 ] + N.own[ 1 ] - B[ i + 1 ] - w[ 1 ], A[ i + 2 ] + N.own[ 2 ] - B[ i + 2 ] - w[ 2 ] ); if ( d > out.mm || Number.isNaN( d ) ) { out.mm = d; out.at = id + ' on ' + b + ' (' + what + ')'; } } } };
              see( N.runs, N.P, H.P, 'runs' );
              if ( N.g && N.g === H.g ) { see( N.inks, N.a, H.a, 'lines' ); see( N.inks, N.b, H.b, 'lines' ); }
            }
            return { ...out, mm: + out.mm.toFixed( 4 ), went: Math.round( out.went ) };
          },
          home() { return sheets.every( ( [ id, p ] ) => ! len( way( id ) ) && ! p.mesh.geometry.userData.bent && p.mesh.frustumCulled ); },
          // the ends of the lines that lie off their sheet's surface at home (mm, the farthest)
          onSurface() { let far = 0, n = 0; const q = v.controls.target.clone(), hit = { point: q.clone(), distance: 0, faceIndex: - 1 }; for ( const [ id, p ] of sheets ) { const L = T.lines( id ), tree = p.mesh.geometry.boundsTree; if ( ! L || ! tree ) continue; const A = L[ 0 ].getAttribute( 'aA' ).array; for ( let i = L[ 1 ]; i < L[ 1 ] + L[ 2 ]; i += 5 ) { q.fromArray( A, i * 3 ); const h = tree.closestPointToPoint( q, hit ); n ++; far = Math.max( far, h ? 1000 * h.distance : 99 ); } } return { far: + far.toFixed( 2 ), n }; },
        };
        return sheets.length;
      };
      await Promise.all( [
        // [ view, picks: a bone, a ligament or another bone, a sheet on one bone, a sheet on several ]
        [ 'mix-upper_limb--bone-ligament', [ 'capitate_r', 'lig.palmar_radiocarpal_r', 'cart.head_of_humerus_r', 'cart.interphalangeal_hand_r' ] ],
        [ 'mix-thorax--bone-ligament', [ 'rib_5_l', 'rib_9_r', 'cart.clavicular_notch_r', 'cart.heads_of_ribs_l' ] ],
      ].map( async ( [ section, picks ] ) => {
        const { ctx, page: p } = await t.open( '?section=' + section + '&level=low' ); await L.dismissHints( p );
        const n = await p.evaluate( inPage ), inked = await p.evaluate( () => window.__cart.inked() );
        t.ok( n > 0 && inked, section + ': its ' + n + ' sheets of cartilage and their ink are on screen' );
        const known = await p.evaluate( ( ids ) => ids.filter( ( id ) => ! window.skullApp.viewer.parts.has( id ) ), picks ); t.ok( ! known.length, section + ': the parts to pick are there', known.join( ', ' ) );
        // the mesh as it is before anything was spread: what "Put back" has to give again, to the bit
        await p.evaluate( () => { window.__cart.first = window.__cart.take(); } );
        for ( const id of picks ) {
          const r = await p.evaluate( async ( id ) => {
            const v = window.skullApp.viewer, C = window.__cart; v.setApart( false, 0 ); v.select( id ); await C.still(); if ( ! v.apart.on ) v.setApart( true, 0 ); await C.still();
            const now = C.take(), wide = ( v.setSpreadScale( 2 ), C.take() ), on = v.apart.on && v.apart.id === id; v.setSpreadScale( 1 );
            v.setApart( false, 0 ); const home = C.take(), bones = [ ...now.values() ].flatMap( ( x ) => x.runs ).filter( ( x ) => C.len( x[ 2 ] ) > 0.002 ).length;
            return { on, one: C.off( now, home, id ), two: C.off( wide, home, id ), back: C.home(), bones, inWorld: [ ...v._world().parts.keys() ].filter( ( k ) => v.parts.get( k ).def.on ).length };
          }, id );
          t.ok( r.on && r.bones > 3 && r.one.mm < 0.01 && r.one.lines > 0, section + ', around ' + id + ': every piece of cartilage and its ink went as far as its own bone', JSON.stringify( r ) );
          t.ok( r.two.mm < 0.01 && r.two.went > r.one.went, section + ', around ' + id + ': also with the slider at twice as far', JSON.stringify( r.two ) );
          t.ok( r.back && r.inWorld === 0, section + ', around ' + id + ': put back they lie at home; the planner knows only the bones', JSON.stringify( { back: r.back, inWorld: r.inWorld } ) );
        }
        const same = await p.evaluate( () => { const C = window.__cart, a = C.take(); let bad = 0; for ( const [ id, N ] of a ) { const H = C.first.get( id ); for ( const [ x, y ] of [ [ N.P, H.P ], [ N.a, H.a ], [ N.b, H.b ] ] ) if ( N.g === H.g ) for ( let i = 0; i < x.length; i ++ ) if ( x[ i ] !== y[ i ] ) bad ++; } return bad; } );
        t.ok( same === 0, section + ': after all of it every point and every line is exactly where it was at first', String( same ) );
        // on the way: at each step of the glide every piece is with its bone (the steps are set here, a slow machine may draw none)
        const glide = await p.evaluate( async ( [ id, other ] ) => {
          const v = window.skullApp.viewer, C = window.__cart, home = C.take(), seen = [];
          const go = async ( to ) => { v.select( to ); await C.still(); if ( ! v.apart.on ) v.setApart( true, 0 ); await C.still(); };
          const steps = ( from, u0, centre ) => { for ( const e of [ 0.2, 0.5, 0.9 ] ) { v._apartShow( e, from, u0 ); const o = C.off( C.take(), home, centre ); if ( o.went > 1 ) seen.push( o.mm ); } v._apartShow( 1, from, u0 ); };
          for ( const k of [ 1, 2 ] ) { // (also with the slider at twice as far)
            v.setApart( false, 0 ); v.setSpreadScale( k ); await go( id ); steps( new Map(), 0, id );
            // (from one part's spread to another's: every piece leaves from where it stood)
            const from = new Map( [ ...v._ap.cur ].map( ( [ k, x ] ) => [ k, x.clone() ] ) ); await go( other ); steps( from, 1, other );
          }
          v.setApart( false, 0 ); v.setSpreadScale( 1 ); return { steps: seen.length, worst: Math.max( 0, ...seen ), back: C.home() };
        }, [ picks[ 0 ], picks[ 1 ] ] );
        t.ok( glide.steps === 12 && glide.worst < 0.01 && glide.back, section + ': on the way there and from one part to the next too', JSON.stringify( glide ) );
        // a tap on a piece that went (the chest's lie behind the ribs, out of a finger's reach from the front)
        if ( section.includes( 'upper_limb' ) ) {
        await p.evaluate( async ( id ) => { const v = window.skullApp.viewer; v.select( id ); await window.__cart.still(); if ( ! v.apart.on ) v.setApart( true, 0 ); await window.__cart.still(); }, picks[ 0 ] );
        const spot = await p.evaluate( () => {
          const v = window.skullApp.viewer, C = window.__cart, r = v.canvas.getBoundingClientRect(), q = v.controls.target.clone(); let tried = 0;
          for ( const [ id, part, on ] of C.sheets ) { if ( ! on ) continue; const A = part.mesh.geometry.getAttribute( 'position' ).array, runs = C.take().get( id ).runs; let i = 0;
            for ( const [ b, k, w ] of runs ) { for ( const e = i + k * 3; i < e; i += 3 ) { if ( i % 21 || C.len( w ) < 0.005 ) continue; q.fromArray( A, i ).applyMatrix4( part.mesh.matrixWorld ).project( v.camera ); const x = r.left + ( q.x + 1 ) / 2 * r.width, y = r.top + ( 1 - q.y ) / 2 * r.height; if ( x < r.left + 60 || x > r.right - 60 || y < r.top + 90 || y > r.bottom - 90 || document.elementFromPoint( x, y ) !== v.canvas ) continue; tried ++; if ( v.pick( x, y ) === id && v.pick( x + 1, y + 1 ) === id && v.pick( x - 1, y - 1 ) === id ) return { id, b, x, y, went: Math.round( 1000 * C.len( w ) ), tried }; } } }
          return { tried };
        } );
        t.ok( !! spot.id, section + ': a piece of cartilage that went with its bone can be hit where it stands', JSON.stringify( spot ) );
        await t.shot( 'cartspread-arm', p );
        if ( spot.id ) {
          await p.touchscreen.tap( spot.x, spot.y ); await p.waitForTimeout( 500 );
          const got = await p.evaluate( async ( id ) => { const v = window.skullApp.viewer, C = window.__cart; await C.still(); const now = C.take(), sel = v.selected, on = v.apart.on, at = v.apart.id, bones = now.get( id ).runs.filter( ( x ) => C.len( x[ 2 ] ) > 0.002 ).length; v.setApart( false, 0 ); const home = C.take(); return { sel, on, at, bones, off: C.off( now, home, id ) }; }, spot.id );
          t.ok( got.sel === spot.id && got.on && got.at === spot.id && got.bones > 0 && got.off.mm < 0.01, section + ': tapped there it is picked, lies at home, and its bones went away from it', JSON.stringify( got ) );
        }
        }
        // another level of detail comes on screen while the view is spread: the same on its mesh, with its own ink
        const level = await p.evaluate( async ( id ) => {
          const a = window.skullApp, v = a.viewer, C = window.__cart; v.setApart( false, 0 ); v.select( id ); await C.still(); if ( ! v.apart.on ) v.setApart( true, 0 ); await C.still();
          await a.setLevel( 'medium' ); for ( let i = 0; i < 300 && ( v.level !== 'medium' || ! v.treesReady ); i ++ ) await C.wait( 100 ); const inked = await C.inked();
          const now = C.take(); v.setApart( false, 0 ); const home = C.take(), skin = C.onSurface();
          await a.setLevel( 'low' ); for ( let i = 0; i < 300 && v.level !== 'low'; i ++ ) await C.wait( 50 ); const low = C.take(); let old = 0; for ( const [ s, N ] of low ) { const H = C.first.get( s ); for ( let i = 0; i < N.P.length; i ++ ) if ( N.P[ i ] !== H.P[ i ] ) old ++; }
          return { was: 'medium', inked, skin, old, ...C.off( now, home, id ), back: C.home() };
        }, picks[ 0 ] );
        t.ok( level.inked && level.mm < 0.01 && level.lines > 0 && level.runs > 0, section + ': another level of detail loaded meanwhile stands the same', JSON.stringify( level ) );
        t.ok( level.skin.n > 0 && level.skin.far < 1 && level.old === 0 && level.back, section + ': its ink lies on the cartilage once put back, and the level left behind was put right', JSON.stringify( level ) );
        await ctx.close();
      } ) );
    },
  },
  {
    // (person, 2026-12-22: "if all regions are on i cant zoom out far enough") With the skull on, a view of several regions had
    // the skull's zoom limit and the skull's distance for the view buttons: the whole body opened with head and feet cut off.
    // Two fingers bring the whole model into the free part of the screen, from the start, with a part picked at either end of
    // the body (the view then turns round that part) and with everything spread as far as the slider goes.
    id: 'zoomout', title: 'Zoomed out as far as it goes, the whole model is in the picture', orientations: [ 'portrait', 'landscape' ],
    async run( t ) {
      const BODY = 'mix-skull-vertebral_column-pelvis-thorax-upper_limb-lower_limb--bone';
      const calm = zoomCalm, state = zoomState;
      // [ view, the parts picked, how far a pick may stand back ]
      for ( const [ sec, picks, near ] of [ [ BODY, [ 'mandible', 'distal_phalanx_1_r' ], 2.5 ], [ 'mix-skull-upper_limb--bone', [ 'distal_phalanx_hand_2_r' ], 2.5 ], [ 'lower_limb', [ 'talus_r' ], 1 ] ] ) {
        const { ctx, page: p } = await t.open( '?section=' + sec ), what = sec.replace( BODY, 'the whole body' );
        await L.dismissHints( p ); await calm( p );
        // (only the camera is read: the pictures are drawn for the shots alone)
        const draw = ( on ) => p.evaluate( ( on ) => { const v = window.skullApp.viewer; if ( on ) { delete v.renderer.render; if ( window.__draw ) v.renderer.render = window.__draw; v.requestRender(); } else { window.__draw = Object.hasOwn( v.renderer, 'render' ) ? v.renderer.render : null; v.renderer.render = () => {}; } }, on );
        await draw( false );
        let s = await state( p );
        t.ok( s.out === 0, what + ' opens with the whole model in the picture', JSON.stringify( s ) );
        await p.tap( '#views button[data-view="front"]' ); await calm( p ); s = await state( p );
        t.ok( s.out === 0, what + ': the button for the front shows the whole model', JSON.stringify( s ) );
        await L.pinchOut( p ); await calm( p );
        const far = await state( p );
        t.ok( far.out === 0 && far.away > 1.2 * s.away, what + ': two fingers zoom out further than that (' + s.away + ' to ' + far.away + ' m)', JSON.stringify( far ) );
        for ( const id of picks ) {
          await p.evaluate( async ( id ) => { const app = window.skullApp; if ( app.spreadReady ) await app.spreadReady; app.viewer.setSpreadScale( 1 ); app.pickFromList( id ); await new Promise( ( r ) => setTimeout( r, 1000 ) ); }, id ); await calm( p );
          s = await state( p );
          t.ok( s.sel === id && s.away <= near, what + ': ' + id + ' picked is looked at from no further than ' + near + ' m', JSON.stringify( s ) );
          if ( id === picks[ 0 ] ) { await p.evaluate( () => window.skullApp.viewer.setSpreadScale( 3 ) ); await calm( p ); }
          await L.pinchOut( p, 5 ); await calm( p ); s = await state( p );
          t.ok( s.out === 0 && s.tall > 60 && s.spread, what + ': with ' + id + ' picked' + ( id === picks[ 0 ] ? ' and the parts spread as far as they go' : '' ) + ' two fingers bring the whole model into the picture', JSON.stringify( s ) );
          await draw( true ); await p.waitForTimeout( 1500 );
          await t.shot( 'zoomout-' + sec.replace( /--.*/, '' ).slice( 0, 20 ) + '-' + id, p );
          await draw( false );
          if ( near < 2 ) continue; // (a region alone: the button shows the region, as ever)
          await p.tap( '#views button[data-view="front"]' ); await calm( p ); s = await state( p, id );
          t.ok( s.out === 0 && s.away <= near, what + ': the button for the front with ' + id + ' picked looks at it from no further than ' + near + ' m', JSON.stringify( s ) );
        }
        t.ok( ! p.problems.length, what + ': no errors on the page', p.problems.slice( 0, 5 ).join( ' | ' ) );
        await ctx.close();
      }
    },
  },
  {
    // (2026-12-22, with the check above) The farthest look goes with the point looked at, so a view that is put back must not be
    // held to the limit of the view before it; and a note page, which covers the model, must not leave a limit or a framing
    // worked out for a canvas without a size.
    id: 'zoomkeep', title: 'A view from far away comes back from as far away', orientations: [ 'portrait' ],
    async run( t ) {
      const TOE = 'distal_phalanx_1_r', calm = zoomCalm, state = zoomState;
      const { ctx, page: p } = await t.open( '?section=mix-lower_limb--bone' );
      const near = ( a, b ) => Math.abs( a / b - 1 ) < 0.01;
      const pick = async ( id ) => { await p.evaluate( async ( id ) => { const app = window.skullApp; if ( app.spreadReady ) await app.spreadReady; app.pickFromList( id ); await new Promise( ( r ) => setTimeout( r, 1000 ) ); }, id ); await calm( p ); };
      await L.dismissHints( p ); await calm( p );
      await pick( TOE ); await L.pinchOut( p, 5 ); await calm( p );
      const a = await state( p );
      t.ok( a.out === 0, 'a toe picked, zoomed out: the whole leg is in the picture', JSON.stringify( a ) );
      await p.evaluate( async () => { window.__view = ( await import( './js/still.js' ) ).currentView( window.skullApp ); } );
      await p.tap( '#card-close' ); await calm( p );
      const b = await state( p );
      t.ok( ! b.sel && near( b.away, a.away ) && b.limit < a.limit + 0.01, 'the card closed: the camera is not pulled in', JSON.stringify( [ a, b ] ) );
      await p.tap( '#views button.reset' ); await calm( p );
      const c = await state( p );
      t.ok( c.out === 0 && c.away < 0.8 * a.away, 'Reset: the whole leg, from nearer', JSON.stringify( c ) );
      await p.evaluate( async () => { ( await import( './js/still.js' ) ).showView( window.skullApp, window.__view ); } ); await calm( p );
      const d = await state( p );
      t.ok( d.sel === TOE && near( d.away, a.away ) && d.at.every( ( x, i ) => Math.abs( x - a.at[ i ] ) < 0.01 ), 'the view stored on a note page comes back from as far away', JSON.stringify( [ a, d ] ) );
      // a part shown alone, a note page over the model, the iPad turned behind it
      await pick( 'femur_r' ); await p.tap( '#btn-isolate' ); await calm( p );
      const e = await state( p, 'femur_r' );
      await L.openCardTab( p, 'notes' ); await p.tap( '#note-page-add' ); await p.waitForTimeout( 700 ); await calm( p );
      const m = await state( p ); // (the card stands at its full height now: far away is right for the strip that is left)
      await p.locator( '.note-bg-row', { hasText: rx( 'kẻ dòng', 'lined' ) } ).first().tap(); await p.waitForTimeout( 1500 );
      t.ok( await p.evaluate( () => document.getElementById( 'view' ).hidden ), 'a note page covers the model' );
      await p.setViewportSize( { width: 1080, height: 810 } ); await p.waitForTimeout( 1200 );
      const f = await state( p );
      t.ok( f.limit < m.limit + 0.01 && near( f.away, m.away ), 'the iPad turned behind the note page: the camera and its farthest look stay as they were', JSON.stringify( [ m, f ] ) );
      await p.tap( '.np-back' ); await p.waitForTimeout( 800 ); await calm( p );
      const g = await state( p, 'femur_r' );
      t.ok( e.out === 0 && g.out === 0 && g.tall > 0.5 * 810, 'the page closed: the femur shown alone fills the turned picture', JSON.stringify( [ e, g ] ) );
      await t.shot( 'zoomkeep-femur-turned', p );
      await p.setViewportSize( { width: 810, height: 1080 } ); await p.waitForTimeout( 800 ); await calm( p );
      // zoomed out with the card open, the card closed, then a layer added: the page loads again
      await p.evaluate( () => { const v = window.skullApp.viewer; v.showAll?.(); } ); await calm( p );
      await pick( TOE ); await L.pinchOut( p, 5 ); await calm( p ); await p.tap( '#card-close' ); await calm( p );
      const h = await state( p ), parts = await p.evaluate( () => window.skullApp.viewer.parts.size );
      await p.evaluate( () => [ ...document.querySelectorAll( '#layer-bar button' ) ].find( ( b ) => b.getAttribute( 'aria-pressed' ) !== 'true' && ! b.disabled )?.click() );
      await p.waitForFunction( ( n ) => window.skullApp?.viewer?.parts?.size > n && window.skullApp.viewer.level, parts, { timeout: 90000 } ).catch( () => {} ); await p.waitForTimeout( 3000 ); await calm( p );
      const k = await state( p );
      t.ok( k.of !== h.of && near( k.away, h.away ), 'a layer added: the zoom stays', JSON.stringify( [ h, k ] ) );
      t.ok( ! p.problems.length, 'no errors on the page', p.problems.slice( 0, 5 ).join( ' | ' ) );
      await ctx.close();
    },
  },
  {
    // (person 2026-12-22: "The show on model button somwthimes does not move the camera to the labdmark") A landmark is
    // opened, the model turned away and its button tapped: the landmark is in the free part of the picture then, large
    // enough to make out and not hidden by other parts. Each view has the kinds that failed: an item over several bones
    // beside other regions (the camera showed the hips for the neck's curve), after another landmark's bone was shown
    // alone and with a spread on; a small place of a rib (a dot on the whole rib cage); a place at the end of a long bone
    // (under the layer buttons); a landmark opened from the list while another one's button was pressed.
    id: 'showmark', title: '"Show on model" brings the camera to the landmark',
    async run( t ) {
      const CURVES = [ 'cervical', 'thoracic', 'lumbar', 'sacral' ].map( ( x ) => 'column.' + x + '_curvature' );
      const ALL = 'mix-skull-vertebral_column-pelvis-thorax-upper_limb-lower_limb--bone';
      // [ view, landmarks, the least CSS px2 of them (0: joint surfaces that face each other), parts picked before each ]
      const VIEWS = [
        [ 'vertebral_column', CURVES, 40 ],
        [ ALL, CURVES, 40 ],
        [ ALL, [ 'joint.atlanto_occipital', 'joint.elbow', 'joint.tarsometatarsal_4_5', 'space.lesser_sciatic_foramen' ], 0, [ 'mandible', 'femur_r' ] ],
        [ 'thorax', [ 'rib_7_r.tubercle', 'rib_7_r.crest_of_head', 'rib_6_l.tubercle' ], 300 ],
        [ 'lower_limb', [ 'fibula.head', 'femur.fovea', 'femur.greater_trochanter' ], 300 ],
        [ 'skull', [ 'tooth.apex@tooth_12', 'mandible.angle' ], 300, [ 'tooth_12' ] ],
        [ 'mix-lower_limb--bone-muscle', [ 'joint.knee' ], 0 ],
      ];
      const one = async ( [ sec, cards, least, before ] ) => {
        const { ctx, page } = await t.open( '?section=' + sec );
        await L.dismissHints( page );
        await page.waitForFunction( () => window.skullApp?.landmarks?.regions && window.skullApp.viewer.level && window.skullApp.viewer.treesReady, null, { timeout: 90000 } );
        await page.evaluate( () => { const app = window.skullApp; app.viewer.renderer.render = () => {}; app.landmarks.setDepth( 'all' ); } );   // (only the camera is read)
        const open = ( card ) => page.evaluate( ( card ) => { const lm = window.skullApp.landmarks, e = lm.byId.get( card ) || lm.byCard.get( card )?.[ 0 ]; return !! e && lm.select( e.id, { source: 'tree' } ); }, card );
        const press = async () => { const b = page.locator( '.landmark-show' ); await b.scrollIntoViewIfNeeded(); await b.tap(); await page.evaluate( markRest ); return page.evaluate( markNow ); };
        const turn = () => page.evaluate( () => window.skullApp.viewer.nudge( 2.2, - 0.2 ) );
        const right = ( m ) => !! m && m.in >= 0.95 && m.px >= least && ( m.seen === null || ! least || m.seen >= 0.5 );
        const name = ( card ) => sec.replace( ALL, 'all regions' ) + ', ' + card;
        // parts hidden, and parts drawn see-through
        const gone = () => page.evaluate( () => { const p = [ ...window.skullApp.viewer.parts.values() ]; return { hidden: p.filter( ( x ) => x.hidden ).length, through: p.filter( ( x ) => x.away ).length }; } );
        for ( const card of cards ) {
          for ( const part of before || [] ) { await page.evaluate( ( id ) => window.skullApp.pickFromList( id ), part ); await page.evaluate( markRest ); }
          const there = await open( card );
          await page.evaluate( markRest );
          const first = await page.evaluate( markNow );
          await turn(); await page.evaluate( markRest );
          const m = await press();
          t.ok( there && right( first ) && right( m ), name( card ) + ': in the picture when it is opened and after "Show on model"', JSON.stringify( [ first, m ] ) );
          if ( before || cards !== CURVES ) continue;
          // what covers a curve is see-through, never hidden, and comes back with the second tap and when the card closes
          const during = await gone(); await press(); const again = await gone(); await press(); await page.evaluate( () => window.skullApp.landmarks.clearSelection() );
          const after = await gone();
          t.ok( during.hidden === 0 && ( sec !== ALL ? during.through === 0 : during.through > 100 || ! /thoracic|lumbar/.test( card ) ) && [ again, after ].every( ( x ) => x.hidden + x.through === 0 ),
            name( card ) + ': nothing is hidden, and what was see-through comes back', JSON.stringify( [ during, again, after ] ) );
        }
        // The bone of a landmark stood apart for the part picked before and slides back to its place once the camera is on its
        // way: the view is the same as without that pick (it stopped up to 6 cm beside the landmark)
        const moved = { thorax: [ 'rib_7_r', 'rib_8_r.tubercle' ], lower_limb: [ 'femur_r', 'tibia.tibial_tuberosity' ] }[ sec ];
        if ( moved ) {
          const from = async ( part ) => {
            await page.evaluate( () => { const v = window.skullApp.viewer; v.select( null ); v.setApart( false, 0 ); v.showAll(); v.reset( 0 ); } );
            if ( part ) await page.evaluate( ( id ) => window.skullApp.pickFromList( id ), part );
            await page.evaluate( markRest );
            const off = await page.evaluate( ( id ) => { const lm = window.skullApp.landmarks; return Math.hypot( ...window.skullApp.viewer.parts.get( lm.byId.get( id ).part ).mesh.matrix.elements.slice( 12, 15 ) ) * 1000; }, moved[ 1 ] );
            await open( moved[ 1 ] ); await page.evaluate( markRest );
            return { off, at: await page.evaluate( () => window.skullApp.viewer.camera.position.toArray() ) };
          };
          const a = await from( null ), b = await from( moved[ 0 ] ), far = Math.hypot( ...a.at.map( ( x, i ) => x - b.at[ i ] ) ) * 1000;
          t.ok( a.off === 0 && b.off > 5 && far < 1, name( moved[ 1 ] ) + ': opened after ' + moved[ 0 ] + ' was picked, the camera stands where it does without that', JSON.stringify( { bone: + b.off.toFixed( 1 ), camera: + far.toFixed( 1 ) } ) + ' mm' );
        }
        if ( sec === 'thorax' ) {
          // the last one's button is pressed: another landmark's own is not, so its first tap brings the camera
          await open( cards[ 0 ] ); await page.evaluate( markRest );
          const fresh = await page.evaluate( markNow );
          await turn(); await page.evaluate( markRest );
          const m = await press();
          t.ok( ! fresh.pressed && m.pressed && right( m ), 'a landmark opened while another is shown alone: the first tap on its button moves the camera', JSON.stringify( [ fresh, m ] ) );
          // the iPad is turned: the landmark stays in the free part of the picture
          const size = page.viewportSize();
          await page.setViewportSize( { width: size.height, height: size.width } ); await page.waitForTimeout( 500 ); await page.evaluate( markRest );
          const round = await page.evaluate( markNow );
          t.ok( round.in >= 0.95 && round.px >= least / 2, 'the iPad turned: the landmark is still in the picture', JSON.stringify( round ) );
        }
        if ( /-muscle$/.test( sec ) ) {
          // the muscles turned on while the knee is open: see-through over it, as with the muscles on from the start
          const layer = ( off ) => page.evaluate( ( off ) => window.skullApp.viewer.setLayerOff( 'muscle', off ), off ), before = await gone();
          await page.evaluate( () => window.skullApp.landmarks.clearSelection() ); await layer( true );
          await open( cards[ 0 ] ); await page.evaluate( markRest ); const off = await gone(); await layer( false ); const on = await gone();
          t.ok( before.through > 40 && off.through === 0 && on.through === before.through && on.hidden === 0, 'the muscles turned on over an open knee joint are see-through', JSON.stringify( [ before, off, on ] ) );
        }
        if ( sec === 'skull' ) {
          const at = () => page.evaluate( () => { const v = window.skullApp.viewer; return [ ...v.camera.position.toArray(), ...v.controls.target.toArray() ].map( ( x ) => x * 1000 ); } );
          // the jaws are back around a tooth that was shown alone (the second tap), and no spread stands: its root, in the
          // bone, is not left covered
          await page.evaluate( ( id ) => window.skullApp.pickFromList( id ), before[ 0 ] ); await page.evaluate( markRest );
          await open( cards[ 0 ] ); await page.evaluate( markRest ); await press(); await press();
          await open( 'tooth.root@tooth_12' ); await page.evaluate( markRest );
          const m = await page.evaluate( markNow );
          t.ok( right( m ), 'the root of a tooth, opened after the jaws came back around it, is not covered', JSON.stringify( m ) );
          // the review with a question that shows nothing on the model, and back: as it was
          const was = await at();
          await page.waitForFunction( () => window.skullApp.review?.runner && window.skullApp.review.engine?.q?.size, null, { timeout: 90000 } );
          const bare = await page.evaluate( () => { const f = window.skullApp.review, go = () => { f.beginExam( 5, null, { kind: 'quick', timed: false, label: '' } ); return f.currentView(); };
            document.getElementById( 'btn-review' ).click(); f.mark = () => {}; let i = 0; while ( go()?.onModel && i < 600 ) i ++; delete f.mark; f.showCurrent(); return i < 600; } );
          await page.waitForTimeout( 500 ); await L.closeReview( page );
          await page.waitForTimeout( 500 ); await page.evaluate( markRest );
          const back = await page.evaluate( markNow ), now = await at(), far = Math.max( ...now.map( ( x, i ) => Math.abs( x - was[ i ] ) ) );
          t.ok( bare && right( back ) && back.id === m.id && far < 0.5, 'after a review the landmark is shown as it was', JSON.stringify( [ bare, back, + far.toFixed( 2 ) ] ) );
          // the iPad is turned while a note page covers the model: the landmark is in the picture once it is closed
          await open( cards[ 1 ] ); await page.evaluate( markRest );
          await L.openCardTab( page, 'notes' );
          await page.locator( '#note-page-add' ).tap(); await page.waitForTimeout( 500 );
          await page.locator( '.note-bg-row', { hasText: /kẻ dòng|lined/i } ).first().tap();
          const paper = await page.waitForSelector( '#note-page', { timeout: 15000 } ).then( () => true, () => false ), size = page.viewportSize();
          await page.waitForTimeout( 1000 );
          await page.setViewportSize( { width: size.height, height: size.width } ); await page.waitForTimeout( 700 );
          await page.locator( '.np-back' ).tap(); await page.waitForTimeout( 1000 ); await page.evaluate( markRest );
          const round = await page.evaluate( markNow );
          t.ok( paper && right( round ), 'the iPad turned with a note page open: the landmark is in the picture when it is closed', JSON.stringify( round ) );
        }
        if ( sec === ALL && before ) {
          // a landmark that its neighbours cover has its bone shown alone; an item over several bones opened next has them all
          const alone = await page.evaluate( async () => {
            const { viewer: v, landmarks: lm } = window.skullApp;
            for ( const e of lm.byId.values() ) if ( e.card.whole !== true && /^(femur|humerus|sphenoid)/.test( e.part ) ) { v.showAll(); if ( lm.pins.covered( e.id, lm.pins.focusPose( e.id, { asked: true } ) ) && lm.select( e.id, { source: 'tree', ms: 0 } ) && v.shownCount() === 1 ) return e.id; }
            return null; } );
          await page.evaluate( markRest );
          // (its button: the first tap leaves the bone alone, the second brings the others back, the third hides them again)
          const taps = []; for ( let i = 0; i < 3; i ++ ) { await press(); taps.push( ( await gone() ).hidden > 100 ); }
          t.ok( String( taps ) === 'true,false,true', 'a landmark whose bone is shown alone (' + alone + '): the second tap on its button brings the other bones back', String( taps ) );
          await open( 'joint.elbow' ); await page.evaluate( markRest );
          const m = await page.evaluate( markNow );
          t.ok( !! alone && right( m ) && m.shown > 100, 'after a landmark whose bone was shown alone (' + alone + '): all bones are back and the elbow is in the picture', JSON.stringify( m ) );
        }
        await ctx.close();
      };
      for ( let i = 0; i < VIEWS.length; i += 2 ) await Promise.all( VIEWS.slice( i, i + 2 ).map( one ) );
    },
  },
  {
    // (2026-12-28, found by a hand that does anything at any moment) A page of notes takes the model's canvas its size. A finger
    // that still turned the model then moved the camera endlessly far: the model was gone, also after the page was closed, until the
    // app was loaded again, and the app went on drawing nothing. Two fingers on one spot did the same to a pinch.
    id: 'stillheld', title: 'A finger still on the model as a note page opens: the model is there afterwards', orientations: [ 'portrait' ],
    async run( t ) {
      const { page: p } = await t.open( '?section=skull&level=low' );
      await L.dismissHints( p );
      await p.evaluate( () => { const a = window.skullApp; a.pickFromList( [ ...a.viewer.parts.keys() ][ 0 ] ); } );
      await p.waitForTimeout( 1200 ); await L.openCardTab( p, 'notes' ); await L.atRest( p );
      const look = () => p.evaluate( () => { const v = window.skullApp.viewer, e = v.camera.position, a = v.controls.target; return { eye: e.toArray(), whole: [ ...e.toArray(), ...a.toArray(), ...v.camera.quaternion.toArray() ].every( Number.isFinite ), away: e.distanceTo( a ), high: v.canvas.clientHeight }; } );
      const spot = await p.evaluate( () => { const v = window.skullApp.viewer, r = v.canvas.getBoundingClientRect(), i = v.insets; return { x: r.left + ( i.left + v.width - i.right ) / 2, y: r.top + ( i.top + v.height - i.bottom ) / 2 }; } );
      const touch = await L.finger( p ), at = ( ...l ) => l.map( ( [ x, y ], i ) => ( { x: spot.x + x, y: spot.y + y, id: i + 1, radiusX: 6, radiusY: 6, force: 1 } ) );
      const before = await look();
      await touch( 'touchStart', at( [ 0, 0 ] ) );
      for ( let i = 1; i <= 6; i ++ ) { await touch( 'touchMove', at( [ 9 * i, 0 ] ) ); await p.waitForTimeout( 20 ); }
      const turned = await look();
      // (the other hand's tap on "a new page" and on its kind; the finger stays where it is and goes on)
      await p.evaluate( () => document.querySelector( '#note-page-add' ).click() ); await p.waitForTimeout( 400 );
      await p.evaluate( () => document.querySelector( '.note-bg-row' ).click() );
      await p.waitForFunction( () => ! window.skullApp.viewer.canvas.clientHeight, null, { timeout: 15000 } ).catch( () => {} );
      const covered = await look();
      for ( let i = 1; i <= 6; i ++ ) { await touch( 'touchMove', at( [ 54 + 9 * i, 5 * i ] ) ); await p.waitForTimeout( 20 ); }
      await touch( 'touchEnd', [] ); await p.waitForTimeout( 300 );
      const moved = await look();
      t.ok( before.whole && turned.eye[ 0 ] !== before.eye[ 0 ] && covered.high === 0, 'a finger turns the model, and a note page opens over it while the finger is still down', JSON.stringify( [ before, turned, covered ] ) );
      t.ok( moved.whole && Math.abs( moved.away / before.away - 1 ) < 0.01, 'what the finger does over the open page leaves the camera whole', JSON.stringify( moved ) );
      await p.evaluate( async () => ( await import( './js/note_page.js' ) ).openPage()?.close() );
      await p.waitForFunction( () => window.skullApp.viewer.canvas.clientHeight > 0, null, { timeout: 15000 } ).catch( () => {} );
      await L.atRest( p );
      const seen = () => p.evaluate( async () => {
        const v = window.skullApp.viewer; v.renderNow();
        const im = new Image(); im.src = v.canvas.toDataURL(); await im.decode();
        const c = document.createElement( 'canvas' ); c.width = 200; c.height = 260; const x = c.getContext( '2d' ); x.drawImage( im, 0, 0, 200, 260 );
        const d = x.getImageData( 0, 0, 200, 260 ).data; let n = 0; for ( let i = 3; i < d.length; i += 4 ) if ( d[ i ] > 200 ) n ++; return n;
      } );
      const there = await look(), dots = await seen();
      t.ok( there.whole && dots > 1000, 'the page closed: the model is there', JSON.stringify( [ there, dots ] ) );
      // two fingers that end on one spot, and part again
      await touch( 'touchStart', at( [ - 60, 0 ], [ 60, 0 ] ) );
      for ( const d of [ 40, 20, 0, 0, 20, 40, 60 ] ) { await touch( 'touchMove', at( [ - d, 0 ], [ d, 0 ] ) ); await p.waitForTimeout( 25 ); }
      await touch( 'touchEnd', [] ); await p.waitForTimeout( 300 ); await L.atRest( p );
      const pinched = await look();
      t.ok( pinched.whole, 'two fingers that meet on one spot: the camera is whole', JSON.stringify( pinched ) );
      const f0 = await p.evaluate( () => window.skullApp.viewer.frameCount ); await p.waitForTimeout( 2000 );
      const f1 = await p.evaluate( () => window.skullApp.viewer.frameCount );
      t.ok( f1 === f0, 'left alone, nothing is drawn (' + ( f1 - f0 ) + ' frames in 2 s)' );
      await t.shot( 'still-held', p );
    },
  },
  {
    // (person 2026-12-18: "some buttons make the view switch angles too much like show all") The view is turned by hand,
    // then the card's buttons are tapped: they may move nearer or further, but look from the same side.
    id: 'keepangle', title: "The card's buttons keep the angle of view", orientations: [ 'portrait' ],
    async run( t ) {
      for ( const [ sec, id ] of [ [ 'skull', 'mandible' ], [ 'leg_muscles_view', 'muscle.soleus_r' ] ] ) {
        const { ctx, page: p } = await t.open( '?section=' + sec );
        await p.waitForFunction( () => window.skullApp?.viewer?.parts?.size > 0 && window.skullApp.viewer.level, null, { timeout: 240000 } ); await L.dismissHints( p );
        const rows = await p.evaluate( async ( id ) => {
          const app = window.skullApp, v = app.viewer, wait = ( ms ) => new Promise( ( r ) => setTimeout( r, ms ) );
          v.renderer.render = () => {};   // (only the camera is read: no pictures drawn)
          const settle = async () => { await wait( 700 ); for ( let w = 0, n = 0; w < 60 && n < 3; w ++ ) { await wait( 120 ); n = ! v.tween && ! v._ap?.anim && ! v._offT && ! v._planJob && ! v._turn ? n + 1 : 0; } };
          const side = () => v.camera.position.clone().sub( v.controls.target ).normalize();
          app.pickFromList( id ); await settle();
          const c = v.controls.target, r = v.camera.position.distanceTo( c );
          v.camera.position.set( c.x + r * 0.62, c.y + r * 0.35, c.z - r * 0.7 ); v.camera.lookAt( c ); v.controls.update(); v.framed = false; await settle();
          const out = [];
          for ( const b of [ 'btn-isolate', 'btn-showall', 'btn-apart', 'btn-apart', 'btn-hide', 'btn-showall' ] ) {
            const a = side(), e = document.getElementById( b );
            if ( e.disabled || e.hidden ) { out.push( [ b, null ] ); continue; }
            e.click(); await settle();
            out.push( [ b, + ( Math.acos( Math.min( 1, a.dot( side() ) ) ) * 180 / Math.PI ).toFixed( 1 ), v.shownCount() ] );
          }
          return out; }, id );
        t.ok( rows.length === 6 && rows.every( ( [ , deg ] ) => deg !== null && deg < 3 ), sec + ' (' + id + '): "Only this", "Show all", "Hide" and the spread keep the angle', JSON.stringify( rows ) );
        await ctx.close();
      }
      // several regions on: a pick keeps the angle, and so does the review that opens beside it, also when the part is framed
      // again for the room its question leaves (2026-12-28: the part's best side was looked for anew, and the model turned)
      const { ctx, page: p } = await t.open( '?section=mix-pelvis-lower_limb--bone-muscle-nerve' );
      await p.waitForFunction( () => window.skullApp?.viewer?.level && window.skullApp.review?.runner, null, { timeout: 240000 } ); await L.dismissHints( p );
      const turned = await p.evaluate( async () => {
        const app = window.skullApp, v = app.viewer, wait = ( ms ) => new Promise( ( r ) => setTimeout( r, ms ) );
        v.renderer.render = () => {};
        const settle = async () => { await wait( 700 ); for ( let w = 0, n = 0; w < 60 && n < 3; w ++ ) { await wait( 120 ); n = ! v.tween && ! v._ap?.anim && ! v._offT && ! v._planJob && ! v._turn && ! v._focusWait ? n + 1 : 0; } };
        const side = () => v.camera.position.clone().sub( v.controls.target ).normalize(), out = [];
        await settle();
        const c = v.controls.target, r = v.camera.position.distanceTo( c );
        v.camera.position.set( c.x + r * 0.75, c.y + r * 0.3, c.z + r * 0.58 ); v.camera.lookAt( c ); v.controls.update(); v.framed = false; v.focusId = null; await settle();
        let a = side();
        for ( const [ what, act ] of [ [ 'pick', () => app.pickFromList( 'femur_r' ) ], [ 'review', () => app.review.openPanel() ], [ 'framed again', () => v.focusPart( 'femur_r', 0 ) ], [ 'closed', () => app.review.close() ] ] ) { act(); await settle(); const b = side(); out.push( [ what, + ( Math.acos( Math.min( 1, a.dot( b ) ) ) * 180 / Math.PI ).toFixed( 1 ), v.selected ] ); a = b; }
        return out;
      } );
      t.ok( turned.length === 4 && turned.every( ( [ , deg, id ] ) => deg < 3 && id === 'femur_r' ), 'leg and pelvis (femur_r): a pick, the review opened beside it, the part framed again there and the review closed keep the angle', JSON.stringify( turned ) );
      await ctx.close();
    },
  },
  {
    // (2026-12-22) Picked from the list, the kneecap, the patellar ligament and the tibialis anterior were looked at from
    // behind, through the leg; 71 of 158 parts of the leg showed less than a third of what shows from their best side
    // (js/side.js). In a view of both halves of the body the usual side stays wherever it shows the part well enough, and
    // in every view for a part that lies deep (the Play of the supinator opened from another side than it was made for).
    id: 'pickside', title: 'A part picked from the list is looked at from a side it can be seen from', orientations: [ 'portrait' ],
    async run( t ) {
      const VIEWS = [
        // (stays: what cannot be seen from any side, under the thigh's muscles and inside the knee, keeps the side it has had)
        // (again: a part the camera stands on is framed again from the same side when the window is turned, whatever has been
        // switched off since: without that the femur turned by 118 degrees)
        { sec: 'mix-lower_limb--bone-muscle-ligament', picks: { patella_r: 'front', 'lig.patellar_r': 'front', 'muscle.tibialis_anterior_r': 'front', tibia_r: 'front', 'muscle.gluteus_maximus_r': 'back', metatarsal_1_r: '' }, stays: [ 'muscle.vastus_intermedius_r', 'muscle.popliteus_r', 'lig.anterior_cruciate_r' ], again: 'femur_r' },
        { sec: 'mix-lower_limb--bone-muscle-ligament', left: true, picks: { patella_r: 'front', 'muscle.tibialis_anterior_r': 'front' } },
        // (2026-12-23) two sides that show as much of a part: from the front. New ligaments moved the dots of the knee's capsule a
        // little, and the femur was looked at from behind. And a side from which nothing shows is no side to keep: the right
        // transversus thoracis was looked at from the front, through the breastbone, the left one from behind
        { sec: 'mix-lower_limb--bone-ligament', level: 'medium', picks: { femur_r: 'front' } },
        { sec: 'mix-thorax--bone-muscle-ligament', level: 'medium', picks: { 'muscle.transversus_thoracis_r': 'back', 'muscle.transversus_thoracis_l': 'back' } },
        { sec: 'mix-upper_limb--bone-muscle-ligament', picks: { 'muscle.biceps_brachii_r': 'front', 'muscle.palmaris_longus_r': 'front', 'muscle.triceps_brachii_r': 'back', humerus_r: '' }, stays: [ 'muscle.supinator_r', 'lig.annular_radius_r' ] },
        // (stays: what lies deep, inside the voice box and under the jaw muscles, keeps the side it lies on)
        { sec: 'mix-skull--bone-muscle-ligament-nerve', picks: { 'muscle.masseter_r': '', 'nerve.facial_r': '', 'muscle.temporalis_l': '' }, stays: [ 'lig.vocal_r', 'larynx.arytenoid_cartilage_r', 'muscle.lateral_pterygoid_r' ] },
        // (the ear bones lie inside the temporal bones: looked at from their own side, from close by)
        { sec: 'skull', picks: {}, stays: [ 'temporal_bone_r', 'mandible', 'occipital_bone', 'zygomatic_bone_l', 'parietal_bone_r', 'malleus_r', 'incus_l', 'stapes_r' ] },
      ];
      await Promise.all( VIEWS.map( async ( { sec, level = 'low', left = false, picks, stays = [], again = null } ) => {
        const { ctx, page: p } = await t.open( '?section=' + sec + '&level=' + level );
        await p.waitForFunction( ( ids ) => window.skullApp?.viewer?.level && ids.every( ( id ) => window.skullApp.viewer.parts.has( id ) ), [ ...Object.keys( picks ), ...stays ], { timeout: 240000 } ); await L.dismissHints( p );
        const r = await p.evaluate( async ( [ ids, stays, left ] ) => {
          const app = window.skullApp, v = app.viewer, wait = ( ms ) => new Promise( ( ok ) => setTimeout( ok, ms ) ), { look } = await import( new URL( 'js/play_view.js', location.href ).href );
          v.renderer.render = () => {};   // (only the camera is read: no pictures drawn)
          const settle = async () => { await wait( 500 ); for ( let w = 0, n = 0; w < 60 && n < 3; w ++ ) { await wait( 120 ); n = ! v.tween && ! v._ap?.anim && ! v._offT && ! v._planJob && ! v._turn ? n + 1 : 0; } };
          const drawn = ( id, part ) => part.mesh?.visible && ! part.aux, V = v.center.constructor;
          const sides = []; for ( const y of [ - 0.3, 0.1, 0.6 ] ) for ( let k = 0; k < 12; k ++ ) sides.push( new V( Math.sin( k * Math.PI / 6 ), y, Math.cos( k * Math.PI / 6 ) ) );
          // what shows of a part from a side, as a share of what shows from its best one; open: whether it can be seen from outside at all
          // (look: n cells of its picture show the part, free of them with nothing in front; the picture is as large from every side)
          const share = ( id, eye, cells ) => { const best = Math.max( ...sides.map( ( d ) => look( v, [ id ], d, drawn, cells ).free ) ), l = look( v, [ id ], eye, drawn, cells ); return { of: l.free / best, open: best > 0.3 * l.n }; };
          if ( left ) v.setGhostSide( 'right' );
          const out = { picks: [], poor: [], n: 0, turned: [] };
          for ( const id of ids ) { app.pickFromList( id ); await settle(); const e = v._eyeDir(); out.picks.push( [ id, + share( id, new V( ...e ), 32 ).of.toFixed( 2 ), + e[ 2 ].toFixed( 2 ) ] ); }
          // the usual side: from the middle of the view to the part
          for ( const id of stays ) { const e = new V( ...v.parts.get( id ).def.center ).sub( v.center ).applyQuaternion( v.frameQ ), q = v.poseOf( [ id ] ); out.turned.push( [ id, Math.round( Math.abs( Math.atan2( Math.sin( q.theta - Math.atan2( e.x, e.z ) ), Math.cos( q.theta - Math.atan2( e.x, e.z ) ) ) ) * 180 / Math.PI ) ] ); }
          // and every third part of the view, without the flight
          let i = 0;
          if ( ids.length > 3 ) for ( const [ id, part ] of v.parts ) {
            if ( i ++ % 3 || ! drawn( id, part ) ) continue;
            const q = v.poseOf( [ id ] ), s = share( id, new V().setFromSphericalCoords( 1, q.phi, q.theta ).applyQuaternion( v.frameQi ), 24 );
            if ( s.open ) { out.n ++; if ( s.of < 1 / 3 ) out.poor.push( id ); }
          }
          return out; }, [ Object.keys( picks ), stays, left ] );
        const name = sec + ( left ? ' (left side)' : '' );
        for ( const [ id, seen, front ] of r.picks ) {
          t.ok( seen >= 0.5, name + ': ' + id + ' picked from the list is looked at from a side it shows on (' + Math.round( 100 * seen ) + '% of what shows from its best side, at least half)' );
          if ( picks[ id ] ) t.ok( picks[ id ] === 'front' ? front > 0.3 : front < - 0.3, name + ': ' + id + ' is looked at from ' + ( picks[ id ] === 'front' ? 'the front' : 'behind' ), String( front ) );
        }
        for ( const [ id, turned ] of r.turned ) t.ok( turned <= 1, name + ': ' + id + ' keeps its usual side (' + turned + ' degrees from it)' );
        if ( r.n ) t.ok( r.poor.length <= 0.08 * r.n, name + ': of ' + r.n + ' parts that can be seen from outside, ' + r.poor.length + ' would be looked at from a side that shows less than a third of what their best one does (at most 8%)', r.poor.slice( 0, 8 ).join( ', ' ) );
        if ( again ) {
          const eye = () => p.evaluate( async () => { const v = window.skullApp.viewer; for ( let w = 0, n = 0; w < 80 && n < 3; w ++ ) { await new Promise( ( ok ) => setTimeout( ok, 120 ) ); n = ! v.tween && ! v._ap?.anim && ! v._offT && ! v._planJob && ! v._turn ? n + 1 : 0; } return v._eyeDir(); } );
          await p.evaluate( ( id ) => window.skullApp.pickFromList( id ), again ); await p.waitForTimeout( 500 );
          const a = await eye();
          await p.evaluate( () => document.querySelector( '#layer-bar .layer-bar-chip[data-layer="muscle"]' ).click() ); await p.waitForTimeout( 800 );
          await p.setViewportSize( { width: 1080, height: 810 } ); await p.waitForTimeout( 800 );
          const b = await eye(), deg = Math.acos( Math.min( 1, ( a[ 0 ] * b[ 0 ] + a[ 1 ] * b[ 1 ] + a[ 2 ] * b[ 2 ] ) / Math.hypot( ...a ) / Math.hypot( ...b ) ) ) * 180 / Math.PI;
          t.ok( deg < 1, name + ': ' + again + ' stays seen from its side when the muscles are switched off and the window is turned (' + deg.toFixed( 1 ) + ' degrees)' );
        }
        await ctx.close();
      } ) );
    },
  },
  {
    // (person, 2026-12-23, of picks from the list with several regions on: "turn it so it's visible") A muscle of the back
    // picked while the chest was in front stayed behind the chest, and half the body moved aside for it. The view turns to a
    // part that is hidden from where one looks, to the side where it shows; one that nowhere shows is looked at from where
    // the fewest parts lie over it; and the angle stays for all others. The outline of the part comes first, then the view
    // goes, then the parts, for the side it goes to. Whatever she does right after the pick calls the turn off.
    id: 'pickturn', title: 'With every region and layer on, a pick from the list turns the view only to a part that is hidden from it', orientations: [ 'portrait' ],
    query: '?section=mix-skull-vertebral_column-pelvis-thorax-upper_limb-lower_limb--bone-muscle-ligament-nerve-vessel&level=low',
    async run( t ) {
      const p = t.page;
      await L.dismissHints( p );
      const r = await p.evaluate( async () => {
        const app = window.skullApp, v = app.viewer, wait = ( ms ) => new Promise( ( ok ) => setTimeout( ok, ms ) ), { look } = await import( new URL( 'js/play_view.js', location.href ).href );
        if ( app.spreadReady ) await app.spreadReady;
        v.renderer.render = () => {}; // (only the camera and the places are read: no pictures drawn)
        const calm = async () => { let n = 0; for ( let i = 0; i < 600 && n < 3; i ++ ) { await wait( 100 ); n = ! v._planJob && ! v._turn && ! v._ap.anim && ! v.tween && ! v._offT && ! v._apartWait && ! v._focusWait && ! v._drawnQ?.length ? n + 1 : 0; } };
        const V = v.center.constructor, drawn = ( id, part ) => part.mesh?.visible && ! part.aux, deg = ( a, b ) => Math.round( Math.acos( Math.min( 1, a[ 0 ] * b[ 0 ] + a[ 1 ] * b[ 1 ] + a[ 2 ] * b[ 2 ] ) ) * 180 / Math.PI );
        const at = () => [ ...v.camera.position.toArray(), ...v.controls.target.toArray() ].map( ( x ) => x.toFixed( 4 ) ).join();
        const from = async ( theta ) => { v.setApart( false, 0 ); v.select( null ); await wait( 50 ); await calm(); v.flyTo( { theta, phi: 1.4, radius: v.fitDistance() * 0.95, target: v.homeTarget() }, 0 ); v.focusId = null; await wait( 50 ); await calm(); return v._eyeDir(); };
        const sides = []; for ( const y of [ - 0.3, 0.1, 0.6 ] ) for ( let k = 0; k < 12; k ++ ) sides.push( new V( Math.sin( k * Math.PI / 6 ), y, Math.cos( k * Math.PI / 6 ) ) );
        // what shows of a part at rest from a side, as a share of what shows from its best one; null: it can be seen from nowhere
        const share = ( id, eye, cells = 32 ) => { const best = Math.max( ...sides.map( ( d ) => look( v, [ id ], d, drawn, cells ).free ) ), l = look( v, [ id ], eye, drawn, cells ); return best > 0.3 * l.n ? + ( l.free / best ).toFixed( 2 ) : null; };
        const out = { regions: v.keepAngle, picks: [], off: {}, poor: [], turned: 0, n: 0 };
        for ( const [ theta, id, want ] of [
          [ - 0.3, 'muscle.rhomboid_major_r', 'back' ], [ - 0.3, 'muscle.gluteus_maximus_r', 'back' ], [ - 0.3, 'muscle.trapezius_l', 'back' ], [ - 0.3, 'muscle.biceps_brachii_r', '' ], [ - 0.3, 'patella_r', '' ],
          [ Math.PI, 'sternum_body', 'front' ], [ Math.PI, 'patella_r', 'front' ], [ Math.PI, 'muscle.gluteus_maximus_r', '' ], [ Math.PI, 'muscle.rhomboid_major_r', '' ] ] ) {
          const a = await from( theta ), log = [], p0 = at(), off = v.on( 'frame', () => log.push( { wait: v._focusWait === id, sel: v.selected === id, fly: !! v.tween, on: v._ap.id === id, at: at() !== p0 } ) );
          app.pickFromList( id ); const asked = at() === p0 && ! v.tween; await wait( 60 ); await calm(); off?.();
          const e = v._eyeDir(), plan = v._ap.plan;
          out.picks.push( { id, want, theta: + theta.toFixed( 1 ), turn: deg( a, e ), z: + e[ 2 ].toFixed( 2 ), shows: share( id, new V( ...e ) ), on: v._ap.on && v._ap.id === id, aimed: plan?.eye ? deg( plan.eye, e ) : null,
            // (the first frame after the pick has the outline, the flight and the spread come after it)
            first: asked && !! log[ 0 ]?.sel && ! log[ 0 ].fly && ! log[ 0 ].on, then: log.findIndex( ( x ) => x.fly ), spread: log.findIndex( ( x ) => x.on ), focus: v.focusId === id, roll: + v.rollNow().toFixed( 3 ) } );
          // framed again (a panel opens): the same angle
          if ( id === 'muscle.gluteus_maximus_r' && want ) { v.focusPart( id, 350 ); await calm(); out.off.again = deg( e, v._eyeDir() ); }
        }
        // right after the pick: a hand on the model, another pick, nothing picked any more, a button
        const back = 'muscle.rhomboid_major_r', fore = 'muscle.biceps_brachii_r';
        let a = await from( - 0.3 ); app.pickFromList( back ); v.controls.dispatchEvent( { type: 'start' } ); v.controls.dispatchEvent( { type: 'end' } ); await calm(); out.off.hand = [ deg( a, v._eyeDir() ), v.focusId, v._ap.id === back ];
        a = await from( - 0.3 ); app.pickFromList( back ); app.pickFromList( fore ); await calm(); out.off.second = [ deg( a, v._eyeDir() ), v.focusId, v._ap.id === fore ];
        a = await from( - 0.3 ); app.pickFromList( back ); v.select( null ); const p1 = at(); await calm(); out.off.none = [ at() === p1, v.focusId ];
        a = await from( - 0.3 ); app.pickFromList( back ); v.view( 'left' ); await calm(); out.off.button = [ + v._eyeDir()[ 0 ].toFixed( 2 ), v.focusId ];
        // parts of every region and layer, without the flight: none that can be seen from outside is looked at from a side that hides it
        await from( - 0.3 ); const now = v._direction(); let i = 0;
        for ( const [ id, part ] of v.parts ) {
          if ( i ++ % 23 || ! drawn( id, part ) ) continue;
          const q = v.poseOf( [ id ], null, { usual: now } ), l = look( v, [ id ], new V().setFromSphericalCoords( 1, q.phi, q.theta ).applyQuaternion( v.frameQi ), drawn, 48 ), best = Math.max( ...sides.map( ( d ) => look( v, [ id ], d, drawn, 48 ).free ) );
          if ( best < 12 || best < 0.3 * l.n ) continue;
          out.n ++; if ( q.theta !== now.theta ) out.turned ++; if ( l.free < best / 3 && l.free < 0.6 * l.n ) out.poor.push( id + ' ' + l.free + ' of ' + l.n + ', best ' + best ); await wait( 0 );
        }
        return out; } );
      for ( const x of r.picks ) {
        const name = x.id + ' seen from ' + ( x.theta > 1 ? 'behind' : 'in front' );
        t.ok( x.want ? x.turn >= 60 && ( x.want === 'back' ? x.z < - 0.3 : x.z > 0.3 ) : x.turn <= 1, name + ( x.want ? ': hidden there, the view turns to the ' + x.want : ': the view keeps its angle' ) + ' (' + x.turn + ' degrees)', JSON.stringify( x ) );
        if ( x.want ) t.ok( x.shows === null || x.shows >= 0.5, name + ': the side it is looked at from shows it' + ( x.shows === null ? ' (it lies under others from every side)' : ' (' + Math.round( 100 * x.shows ) + '% of what shows from its best side, at least half)' ) );
        t.ok( x.on && x.aimed !== null && x.aimed <= 3 && x.focus && x.roll === 0, name + ': the parts make way for the side the view goes to', JSON.stringify( x ) );
        t.ok( x.first && x.then > 0 && x.spread > 0, name + ': its outline is drawn first, then the view goes and the parts set off', JSON.stringify( x ) );
      }
      t.ok( r.off.again <= 1, 'framed again when a panel opens: from the same angle (' + r.off.again + ' degrees)' );
      t.ok( r.off.hand[ 0 ] <= 1 && r.off.hand[ 1 ] === null && r.off.hand[ 2 ], 'a hand on the model right after the pick: the view stays with her, the parts still spread', JSON.stringify( r.off.hand ) );
      t.ok( r.off.second[ 0 ] <= 1 && r.off.second[ 1 ] === 'muscle.biceps_brachii_r' && r.off.second[ 2 ], 'another part picked right after it: only that one counts', JSON.stringify( r.off.second ) );
      t.ok( r.off.none[ 0 ] && r.off.none[ 1 ] === null, 'let go right after the pick: the view stays', JSON.stringify( r.off.none ) );
      t.ok( r.off.button[ 0 ] > 0.9 && r.off.button[ 1 ] === null, 'a view button right after the pick: that view', JSON.stringify( r.off.button ) );
      t.ok( r.n >= 12 && r.poor.length <= 0.1 * r.n, 'of ' + r.n + ' parts of every region and layer that can be seen from outside, ' + r.poor.length + ' would be looked at from a side where others hide them (less than a third of what their best side shows, and less than three fifths of their picture; at most 10%; the view turns for ' + r.turned + ')', r.poor.join( ', ' ) );
      await p.evaluate( () => { delete window.skullApp.viewer.renderer.render; } );
    },
  },
  {
    // (person, 2026-12-23: "when swtiching angles the spread takes a bit to update", "allow a small delay so its not
    // constantly updating", "Like 1 sec") The parts set off once, a second after the last finger lifted or a view was asked
    // for, with the plan worked out by then. No second movement, no jump, nothing while a finger is on the model, and nothing
    // at all once the spread was put back or a Play began.
    id: 'spreadturn', title: 'After a turn the parts in the way go aside once, a second later', orientations: [ 'portrait' ],
    query: '?section=mix-skull-vertebral_column-pelvis-thorax-upper_limb-lower_limb--bone-muscle-ligament-nerve-vessel&level=low',
    async run( t ) {
      const p = t.page, id = 'muscle.vastus_medialis_r';
      await L.dismissHints( p );
      await p.evaluate( async ( id ) => {
        const app = window.skullApp, v = app.viewer, wait = ( ms ) => new Promise( ( ok ) => setTimeout( ok, ms ) ), now = () => performance.now();
        if ( app.spreadReady ) await app.spreadReady;
        v.renderer.render = () => {}; // (only places and times are read: no pictures drawn)
        const angle = ( a, b ) => Math.acos( Math.min( 1, a[ 0 ] * b[ 0 ] + a[ 1 ] * b[ 1 ] + a[ 2 ] * b[ 2 ] ) ) * 180 / Math.PI;
        const calm = async ( least = 3 ) => { let n = 0; for ( let i = 0; i < 300 && n < least; i ++ ) { await wait( 100 ); n = ! v._planJob && ! v._turn && ! v._ap.anim && ! v.tween && ! v._offT && ! v._apartWait && ! v._restTimer && ! v._glide ? n + 1 : 0; } };
        // where every part is drawn (mm from its home), and how far it went to get there
        const places = () => new Map( [ ...v.parts ].filter( ( [ , q ] ) => q.mesh ).map( ( [ k, q ] ) => [ k, [ 12, 13, 14 ].map( ( i ) => 1000 * q.mesh.matrix.elements[ i ] ) ] ) );
        const far = ( a, b ) => Math.hypot( a[ 0 ] - b[ 0 ], a[ 1 ] - b[ 1 ], a[ 2 ] - b[ 2 ] );
        let log = [], way = new Map(), at = null, stops = [];
        v.controls.addEventListener( 'start', () => log.push( { k: 'down', t: now() } ) );
        v.controls.addEventListener( 'end', () => log.push( { k: 'up', t: now() } ) );
        const aim = v._apartAim, show = v._apartShow;
        v._apartAim = function ( to, ...a ) { const was = this._ap.anim; if ( at ) stops.push( at ); aim.call( this, to, ...a ); if ( this._ap.anim !== was && ! this._planJob ) log.push( { k: to ? 'go' : 'home', t: now(), eye: this._eyeDir(), over: over() } ); };
        v._apartShow = function ( ...a ) { show.apply( this, a ); const n = places(); if ( at ) for ( const [ k, x ] of n ) way.set( k, ( way.get( k ) || 0 ) + far( x, at.get( k ) || x ) ); at = n; };
        // the share of the picked part the others cover from where the view is, as they stand (js/spread.js)
        const over = () => { const a = v._ap; return a.on && a.id ? + v._world().covered( a.id, v._eyeDir(), new Map( [ ...a.cur ].map( ( [ k, x ] ) => [ k, x.toArray() ] ) ) ).toFixed( 3 ) : null; };
        const T = window.__turn = { calm, over,
          mark: () => log.push( { k: 'up', t: now() } ),   // (a button counts as the end of a turn)
          // the muscle picked as seen from in front, the others spread around it; now: the page does not wait for them
          async begin( now = false ) {
            v.setApart( false, 0 ); v.select( null ); await calm( 2 );
            v.flyTo( { theta: - 0.5, phi: 1.4, radius: v.fitDistance() * 0.95, target: v.homeTarget() }, 0 ); await calm( 2 );
            const zero = () => { log = []; way = new Map(); at = places(); stops = []; };
            if ( now ) { v._world()._plans.clear(); v._world()._shelf.clear(); zero(); v.select( id ); return true; }
            v.select( id ); await wait( 100 ); await calm(); zero(); return v._ap.on && v._ap.id === id;
          },
          async read( still = true ) {
            if ( still ) await calm();
            const ups = log.filter( ( x ) => x.k === 'up' ), last = ups[ ups.length - 1 ], a = v._ap, end = places();
            // each part's way against the straight lines from stop to stop
            let more = 0; const line = [ ...stops, end ]; for ( const [ k, w ] of way ) { let sum = 0; for ( let i = 1; i < line.length; i ++ ) sum += far( line[ i ].get( k ), line[ i - 1 ].get( k ) ); more = Math.max( more, w - sum ); }
            const W = a.id ? v._world() : null; let same = null;
            if ( W && a.plan ) { W._plans.clear(); W._shelf.clear(); const q = W.planned( a.id ); same = q.to.size === a.to.size && [ ...q.to ].every( ( [ k, x ] ) => a.to.has( k ) && far( x, a.to.get( k ).toArray() ) < 1e-9 ); }
            return { gos: log.filter( ( x ) => x.k === 'go' ).map( ( x ) => Math.round( x.t - last.t ) ), from: log.filter( ( x ) => x.k === 'go' ).map( ( x ) => x.over ), standing: log.filter( ( x ) => x.k === 'go' ).map( ( x ) => + angle( x.eye, v._eyeDir() ).toFixed( 2 ) ),
              ups: ups.map( ( x ) => Math.round( x.t - last.t ) ), more: + more.toFixed( 2 ), over: over(), allowed: a.plan ? + ( v._world().R.seeAgain + ( a.plan.over || 0 ) ).toFixed( 3 ) : null, on: a.on, same, off: [ ...end.values() ].filter( ( x ) => Math.hypot( ...x ) > 0.001 ).length };
          },
        };
        await T.calm();
        // (the page makes the shapes that the plans are worked out from at rest, in the first seconds after it opened. Turned
        // before that, the plan makes the ones it needs itself, and the parts set off later than after a second, by as much as
        // the computer is slow: 2026-12-23, 1.9 s here, when vastus medialis reached behind the femur, which goes aside too)
        for ( let i = 0; i < 600 && ! v._prepDone; i ++ ) await wait( 50 );
      }, id );
      const box = await p.evaluate( () => { const v = window.skullApp.viewer, r = v.canvas.getBoundingClientRect(), n = v.insets; return { x: ( r.left + n.left + r.right - n.right ) / 2, y: r.top + n.top + ( r.height - n.top - n.bottom ) * 0.35 }; } );
      const swipe = ( dx, hold = 0 ) => L.fingerPath( p, L.line( box.x - dx / 2, box.y, box.x + dx / 2, box.y, 14 ), 16, hold );
      const begin = () => p.evaluate( () => window.__turn.begin() ), read = ( still ) => p.evaluate( ( still ) => window.__turn.read( still ), still );
      const second = ( ms ) => ms >= 950 && ms <= 1600, J = JSON.stringify;
      // turned slowly, the finger stops and lifts
      t.ok( await begin(), 'the parts spread around the picked muscle' );
      await swipe( 190, 200 ); let r = await read();
      t.ok( r.gos.length === 1 && second( r.gos[ 0 ] ), 'a turn: the parts set off once, about a second after the finger lifts (' + r.gos.join( ', ' ) + ' ms)', J( r ) );
      t.ok( r.from[ 0 ] > r.allowed && r.over <= r.allowed && r.same, 'and the muscle is free from there (' + Math.round( 100 * r.from[ 0 ] ) + '% of it was covered, ' + Math.round( 100 * r.over ) + '% still is), by the plan for that view', J( r ) );
      t.ok( r.more < 0.5, 'every part goes straight to its new place (' + r.more + ' mm further than that)', J( r ) );
      const n0 = await p.evaluate( () => window.skullApp.viewer.frameCount ); await p.waitForTimeout( 1500 );
      t.ok( await p.evaluate( ( n ) => window.skullApp.viewer.frameCount === n, n0 ), 'then the page is quiet: nothing is drawn at rest' );
      // a flick: the view glides on
      await begin(); await swipe( 130 ); r = await read();
      t.ok( r.gos.length === 1 && second( r.gos[ 0 ] ) && r.standing[ 0 ] <= 0.5 && r.over <= r.allowed, 'a flick: once, when the view stands still to the eye (' + r.gos.join( ', ' ) + ' ms after the lift, ' + r.standing[ 0 ] + ' degrees left)', J( r ) );
      // several turns one after the other
      await begin(); for ( let i = 0; i < 3; i ++ ) { await swipe( 65, 80 ); await p.waitForTimeout( 250 ); } r = await read();
      t.ok( r.ups.length === 3 && r.gos.length === 1 && second( r.gos[ 0 ] ), 'three turns one after the other: once, after the last (' + r.gos.join( ', ' ) + ' ms)', J( r ) );
      // a finger is put on the model again within the second, and stays
      await begin(); await swipe( 190, 200 ); await p.waitForTimeout( 350 ); await L.fingerPath( p, [ [ box.x, box.y ], [ box.x, box.y ] ], 16, 1700 ); r = await read();
      t.ok( r.ups.length === 2 && r.gos.length === 1 && second( r.gos[ 0 ] ), 'nothing sets off while a finger is on the model: the second begins again when it lifts (' + r.gos.join( ', ' ) + ' ms)', J( r ) );
      // a view button; then one that is taken back within the second
      await begin(); await p.evaluate( () => { window.__turn.mark(); window.skullApp.viewer.view( 'back' ); } ); r = await read();
      t.ok( r.gos.length === 1 && second( r.gos[ 0 ] ) && r.over <= r.allowed, 'a view button: once, about a second after the tap (' + r.gos.join( ', ' ) + ' ms)', J( r ) );
      await begin(); await p.evaluate( async () => { const v = window.skullApp.viewer, d = { ...v._direction(), radius: v.camera.position.distanceTo( v.controls.target ) }; window.__turn.mark(); v.view( 'back' ); await new Promise( ( ok ) => setTimeout( ok, 550 ) ); window.__turn.mark(); v.flyTo( { ...d, target: v.controls.target.clone() }, 300 ); } ); await p.waitForTimeout( 1500 ); r = await read();
      t.ok( r.gos.length === 0 && r.on, 'turned there and back within the second: nothing moves', J( r ) );
      // a second turn while the parts are on their way
      await begin(); await swipe( 190, 200 ); await p.waitForFunction( () => window.skullApp.viewer._ap.anim, null, { polling: 5, timeout: 20000 } ).catch( () => {} ); await swipe( 170 ); r = await read();
      t.ok( r.gos.length === 2 && second( r.gos[ 1 ] ) && r.over <= r.allowed, 'a second turn while the parts are on their way: they go on once more, after it (' + r.gos.join( ', ' ) + ' ms)', J( r ) );
      t.ok( r.more < 0.5, 'and no part jumps or runs back and forth: each goes straight to the first place and from there to the second (' + r.more + ' mm further than that)', J( r ) );
      // turned while the pick itself is still being worked out
      await begin(); await p.evaluate( () => window.__turn.begin( true ) ); await swipe( 190, 0 ); r = await read();
      t.ok( r.gos.length === 2 && r.gos[ 0 ] < 900 && second( r.gos[ 1 ] ) && r.over <= r.allowed, 'turned right after a pick: the parts spread at once, and go on once more a second after the turn (' + r.gos.join( ', ' ) + ' ms)', J( r ) );
      // "Put back", and a Play, right after a turn
      await begin(); await swipe( 190, 200 ); await p.waitForTimeout( 300 ); await p.evaluate( () => window.skullApp.viewer.setApart( false ) ); await p.waitForTimeout( 2200 ); r = await read();
      t.ok( ! r.gos.length && ! r.on && ! r.off, 'put back within the second: every part goes home and stays there', J( r ) );
      await begin(); await swipe( 190, 200 ); await p.waitForTimeout( 250 );
      const play = await p.evaluate( async () => {
        const v = window.skullApp.viewer, b = document.getElementById( 'motion-play' ), wait = ( ms ) => new Promise( ( ok ) => setTimeout( ok, ms ) );
        if ( ! b ) return null;
        b.click(); let moved = 0, spread = 0, n = 0;
        for ( let i = 0; i < 60; i ++ ) { await wait( 50 ); if ( i < 12 ) continue; n ++; if ( v._motionParts?.size ) moved ++; if ( v._ap.on || v._ap.cur.size || v._ap.anim || v._turn ) spread ++; }
        document.getElementById( 'motion-play' )?.click(); return { n, moved, spread };
      } );
      r = await read();
      t.ok( play && play.moved > play.n / 2 && ! play.spread && ! r.gos.length, 'Play right after a turn: the parts stay where the movement has them, nothing spreads into it', J( { play, r } ) );
      await p.evaluate( () => { delete window.skullApp.viewer.renderer.render; } );
    },
  },
  {
    // (person 2026-12-18: "when playing animation on a part the view should rotate to the side where that part is", and the
    // same day: "some buttons make the view switch angles too much") Play turns the view only when the muscle is hidden from
    // where one looks (js/play_view.js); else the angle stays, and the view goes back only as far as the movement needs.
    id: 'playview', title: 'Play turns the view only to a muscle that is hidden from it', orientations: [ 'portrait' ],
    async run( t ) {
      // [ view, muscle, looked at from (degrees round the body: 0 in front, 180 behind), does it turn ]
      const VIEWS = [
        [ 'mix-lower_limb--bone-muscle', [ [ 'muscle.gastrocnemius_r', 180, false ], [ 'muscle.gastrocnemius_r', 0, true ] ] ],
        // (the pectoralis minor lies under the major: seen through it from in front, no turn)
        [ 'mix-upper_limb--bone-muscle', [ [ 'muscle.biceps_brachii_r', 0, false ], [ 'muscle.biceps_brachii_r', 180, true ], [ 'muscle.pectoralis_minor_r', 0, false ], [ 'muscle.pectoralis_minor_r', 180, true ] ] ],
        [ 'mix-vertebral_column--bone-muscle', [ [ 'muscle.latissimus_dorsi_r', 180, false ] ] ],
      ];
      for ( const [ sec, cases ] of VIEWS ) {
        const { ctx, page } = await t.open( '?section=' + sec );
        await L.dismissHints( page );
        await page.waitForFunction( () => window.skullApp?.viewer?.level && [ ...window.skullApp.viewer.parts.keys() ].some( ( k ) => k.startsWith( 'muscle.' ) ), null, { timeout: 240000 } ).catch( () => {} );
        await page.waitForTimeout( 2500 );
        for ( const [ id, from, turns ] of cases ) {
          const r = await page.evaluate( async ( [ id, from ] ) => {
            const v = window.skullApp.viewer, wait = ( ms ) => new Promise( ( r ) => setTimeout( r, ms ) ), rad = Math.PI / 180;
            const angle = ( a, b ) => Math.acos( Math.min( 1, a[ 0 ] * b[ 0 ] + a[ 1 ] * b[ 1 ] + a[ 2 ] * b[ 2 ] ) ) / rad;
            const look = async ( theta, phi ) => { v.flyTo( { theta, phi, radius: 1.4, target: v.partCenter( id ) }, 0 ); await wait( 200 ); };
            // (viewer._eyeDir: where the eye will stand when the flight that runs has ended)
            const play = async () => { const a = v._eyeDir(), b = document.getElementById( 'motion-play' ); if ( ! b ) return null; b.click(); await wait( 100 ); const d = angle( a, v._eyeDir() ); document.getElementById( 'motion-play' ).click(); await wait( 100 ); return d; };
            const rest = async () => { const g = document.getElementById( 'motion-range' ); g.value = '0'; g.dispatchEvent( new Event( 'input' ) ); await wait( 100 ); };
            if ( v.selected !== id ) { window.skullApp.pickFromList( id ); await wait( 1500 ); }
            if ( v.apartPending ) v.cancelApartSoon(); if ( v.apart?.on ) v.setApart( false, 0 );
            await rest(); await look( from * rad, 85 * rad );
            const first = await play(); await rest();
            // turned a little by hand, then Play again: it stays there
            const d = v._direction(); await look( d.theta + 20 * rad, d.phi );
            const again = await play(); await rest();
            return { first, again };
          }, [ id, from ] );
          if ( r.first === null ) { t.ok( false, sec + ': ' + id + ' has a Play' ); continue; }
          t.ok( turns ? r.first > 20 : r.first < 1, id + ' seen from ' + ( from ? 'behind' : 'in front' ) + ': Play ' + ( turns ? 'turns the view to it' : 'keeps the angle' ), 'turned by ' + r.first.toFixed( 1 ) + ' degrees' );
          t.ok( r.again < 1, id + ': turned a little by hand, the next Play keeps that angle', 'turned by ' + r.again.toFixed( 1 ) + ' degrees' );
        }
        // a group's card plays the movement its muscles share; no movement in common, no Play (tools/motions/groups.py)
        const GROUPS = { 'mix-lower_limb--bone-muscle': [ 'm_thigh_ant', 'tibia_r' ], 'mix-upper_limb--bone-muscle': [ 'm_arm_ant', 'ulna_r' ], 'mix-vertebral_column--bone-muscle': [ 'm_back_intermediate', null ] };
        const [ group, bone ] = GROUPS[ sec ], g = await page.evaluate( async ( [ group, bone ] ) => {
          const v = window.skullApp.viewer, wait = ( ms ) => new Promise( ( r ) => setTimeout( r, ms ) );
          window.skullApp.openGroupCard( group ); await wait( 900 );
          const range = document.getElementById( 'motion-range' ); if ( ! range || ! bone ) return { play: !! range, moved: 0 };
          const at = async ( t ) => { range.value = t; range.dispatchEvent( new Event( 'input' ) ); await wait( 300 ); return v.parts.get( bone ).mesh.matrix.toArray(); };
          const a = await at( '0' ), b = await at( '1' ); await at( '0' );
          return { play: true, moved: Math.max( ...a.map( ( x, i ) => Math.abs( x - b[ i ] ) ) ) };
        }, [ group, bone ] );
        t.ok( bone ? g.play && g.moved > 0.3 : ! g.play, group + ( bone ? ': the group\'s card plays their movement' : ': muscles without a movement in common have no Play' ), JSON.stringify( g ) );
        if ( sec.startsWith( 'mix-upper_limb' ) ) {
          // (coordinator, 2026-12-22) what hides a deep muscle goes see-through while its Play runs and comes
          // back after. Nothing is hidden by it, what the person hid and the layers stay as they are; the landmark colours step back
          // and return, their switch stays on
          const r = await page.evaluate( async () => {
            const v = window.skullApp.viewer, lm = window.skullApp.landmarks, wait = ( ms ) => new Promise( ( r ) => setTimeout( r, ms ) );
            const list = ( f ) => [ ...v.parts ].filter( ( [ , p ] ) => p.mesh && f( p ) ).map( ( [ id ] ) => id );
            const own = () => JSON.stringify( [ list( ( p ) => p.hidden ), [ ...v.layerOff ], !! v.keeping, window.skullApp.state.landmarks ] );
            const now = () => ( { own: own(), faded: list( ( p ) => p.faded ), shown: list( ( p ) => p.mesh.visible ).length, quiet: !! lm.regions.quiet } );
            window.skullApp.pickFromList( 'muscle.pectoralis_minor_r' ); await wait( 1500 );
            if ( v.apartPending ) v.cancelApartSoon(); if ( v.apart?.on ) v.setApart( false, 0 );
            v.hide( 'muscle.palmaris_longus_r' ); lm.setGlobal( true );
            v.flyTo( { theta: 0, phi: 85 * Math.PI / 180, radius: 1.4, target: v.partCenter( 'muscle.pectoralis_minor_r' ) }, 0 ); await wait( 500 );
            const before = now(); document.getElementById( 'motion-play' ).click(); await wait( 900 );
            const during = now(); document.getElementById( 'motion-play' ).click(); await wait( 100 );
            v.select( null ); await wait( 900 );
            const after = now(); lm.setGlobal( false ); v.setHidden( [] );
            return { before, during, after };
          } );
          const { before, during, after } = r;
          t.ok( ! before.faded.length && during.faded.length > 0 && during.shown === before.shown && ! during.faded.includes( 'muscle.pectoralis_minor_r' ), 'what lies in front of the pectoralis minor goes see-through, nothing is hidden', before.shown + ' -> ' + during.shown + ' shown, see-through: ' + during.faded.join( ' ' ) );
          t.ok( ! after.faded.length && after.shown === before.shown, 'after the Play it is all back', after.faded.join( ' ' ) + ' ' + after.shown + ' of ' + before.shown );
          t.ok( during.own === before.own && after.own === before.own, 'what the person hid, the layers and the landmark switch stay as they are', [ before, during, after ].map( ( x ) => x.own ).join( ' | ' ).slice( 0, 300 ) );
          t.ok( ! before.quiet && during.quiet && ! after.quiet, 'the landmark colours step back during the Play and return', [ before, during, after ].map( ( x ) => x.quiet ).join( ' ' ) );
        }
        if ( cases[ 0 ][ 0 ] === 'muscle.latissimus_dorsi_r' ) {
          // the back straightens from bending forwards: both arms go with it and hang, the left one as the right one's mirror
          // image (it used to stay behind, and held the left trapezius up in the air)
          const arms = await page.evaluate( async () => {
            const v = window.skullApp.viewer, wait = ( ms ) => new Promise( ( r ) => setTimeout( r, ms ) );
            window.skullApp.pickFromList( 'muscle.iliocostalis_r' ); await wait( 1500 );
            const g = document.getElementById( 'motion-range' ); g.value = '0'; g.dispatchEvent( new Event( 'input' ) ); await wait( 800 );
            const at = ( id ) => { const q = v.parts.get( id ), c = v.camera.position.clone().fromArray( q.def.center ), rest = c.clone(); return { p: c.applyMatrix4( q.mesh.matrix ).toArray(), way: c.distanceTo( rest ) }; };
            const r = at( 'humerus_r' ), l = at( 'humerus_l' );
            g.value = '1'; g.dispatchEvent( new Event( 'input' ) ); await wait( 300 );
            return { way: r.way, off: Math.hypot( r.p[ 0 ] + l.p[ 0 ], r.p[ 1 ] - l.p[ 1 ], r.p[ 2 ] - l.p[ 2 ] ) };
          } );
          t.ok( arms.way > 0.1 && arms.off < 0.002, 'both arms go with the bending back, one the mirror image of the other', JSON.stringify( arms ) );
          await page.evaluate( async () => { window.skullApp.pickFromList( 'muscle.latissimus_dorsi_r' ); await new Promise( ( r ) => setTimeout( r, 1500 ) ); document.getElementById( 'motion-play' ).click(); await new Promise( ( r ) => setTimeout( r, 1200 ) ); document.getElementById( 'motion-play' ).click(); } );
          // the Play starts with the arm overhead: the whole arm is in the picture, down to the fingers, clear of the bars
          const hand = await page.evaluate( async () => {
            const v = window.skullApp.viewer, wait = ( ms ) => new Promise( ( r ) => setTimeout( r, ms ) ), g = document.getElementById( 'motion-range' );
            for ( let w = 0; w < 50 && ( v.tween || v._offT ); w ++ ) await wait( 200 );
            g.value = '0'; g.dispatchEvent( new Event( 'input' ) ); await wait( 800 );
            const q = v.parts.get( 'distal_phalanx_hand_3_r' ), p = v.camera.position.clone().fromArray( q.def.center ).applyMatrix4( q.mesh.matrix ).applyMatrix4( v.root.matrixWorld ).project( v.camera );
            const bar = document.getElementById( 'layer-bar' ).getBoundingClientRect().bottom, card = document.getElementById( 'card' ).getBoundingClientRect().top, y = ( 1 - p.y ) / 2 * v.height;
            return { shown: q.mesh.visible, x: Math.round( ( p.x + 1 ) / 2 * v.width ), y: Math.round( y ), bar: Math.round( bar ), card: Math.round( card ), w: v.width };
          } );
          t.ok( hand.shown && hand.x > 0 && hand.x < hand.w && hand.y > hand.bar - 10 && hand.y < hand.card, 'the raised arm is in the picture down to the fingers', JSON.stringify( hand ) );
        }
        await t.shot( 'playview-' + sec.split( '--' )[ 0 ], page );
        await ctx.close();
      }
    },
  },
  {
    // (person 2026-12-22: "Some of the tendons disappear when the animation play loke the achilles heel", "Some animations ghost
    // adjacent muscles", "Even the muscles that are affected") Every Play there is, from the view it opens in (js/play_view.js).
    id: 'playsolid', title: 'While a muscle plays, tendons, neighbours and the muscles that take part stay as they are', orientations: [ 'portrait' ],
    async run( t ) {
      // [ view, how many Plays it has at least, tendons of a muscle that are parts of their own, [ muscle, tendons that have to be
      // seen all along, from which side (none: from the view the Play opens in) ] ]
      const calcaneal = [ 'muscle.calcaneal_tendon_r' ], tract = [ 'muscle.iliotibial_tract_r' ], galea = [ 'muscle.epicranial_aponeurosis_r' ], alba = [ 'muscle.linea_alba' ];
      const VIEWS = [
        [ 'mix-lower_limb--bone-muscle', 60, { 'muscle.gastrocnemius_r': calcaneal, 'muscle.soleus_r': calcaneal, 'muscle.tensor_fasciae_latae_r': tract, 'muscle.gluteus_maximus_r': tract },
          [ [ 'muscle.soleus_r', calcaneal ], [ 'muscle.gastrocnemius_r', [ ...calcaneal, 'muscle.gastrocnemius_r' ] ], [ 'muscle.vastus_intermedius_r', tract ], [ 'muscle.extensor_hallucis_longus_r', [ 'muscle.extensor_digitorum_longus_r' ] ] ] ],
        [ 'mix-upper_limb--bone-muscle', 55, {}, [ [ 'muscle.supinator_r', [ 'muscle.extensor_carpi_radialis_longus_r', 'muscle.extensor_digitorum_r' ] ] ] ],
        [ 'mix-skull-vertebral_column--bone-muscle', 80, { 'muscle.frontalis_r': galea, 'muscle.occipitalis_r': galea }, [ [ 'muscle.frontalis_r', galea ] ] ],
        // (the sheath of the rectus abdominis is not drawn any more: the linea alba beside the muscle, and under the flat muscles that end in it.
        // It lies in the groove between the two straight muscles: open from the front, half behind the nearer one from the side)
        [ 'mix-thorax-pelvis--bone-muscle', 30, { 'muscle.rectus_abdominis_r': alba }, [ [ 'muscle.rectus_abdominis_r', alba, 'front' ], [ 'muscle.external_oblique_r', alba ] ] ],
      ];
      for ( const [ sec, least, tendonsOf, cases ] of VIEWS ) {
        const { ctx, page } = await t.open( '?section=' + sec );
        await L.dismissHints( page );
        await page.waitForFunction( () => window.skullApp?.viewer?.level && [ ...window.skullApp.viewer.parts.keys() ].some( ( k ) => k.startsWith( 'muscle.' ) ), null, { timeout: 240000 } ).catch( () => {} );
        await page.waitForTimeout( 2500 );
        const all = await page.evaluate( everyPlay, tendonsOf );
        t.ok( all.plays >= least, sec + ': ' + all.plays + ' Plays, ' + all.through.length + ' make something see-through', all.through.join( '; ' ) );
        t.ok( ! all.bad.length, sec + ': only what hides a deep muscle goes see-through, never what takes part, a tendon or its bones', all.bad.slice( 0, 12 ).join( '; ' ) );
        t.ok( ! all.pale.length, sec + ': no tendon in the picture is lost to it', all.pale.slice( 0, 12 ).join( '; ' ) );
        t.ok( ! all.gone.length, sec + ': "Show only affected muscles" leaves all that take part, with their tendons', all.gone.slice( 0, 12 ).join( '; ' ) );
        for ( const [ id, tendons, from ] of cases ) {
          const r = await page.evaluate( tendonsSeen, { id, tendons, from } );
          for ( const k of tendons ) {
            const x = r?.tendons[ k ];
            // (it may turn or slip behind something as the muscle works, the linea alba as the trunk bends: less than half stays then)
            t.ok( x && x.rest > 20 && Math.min( ...x.play ) > 0.3 * x.rest, id + ' plays: the tendon of ' + k + ' stays in sight', JSON.stringify( x ) );
          }
          await t.shot( 'playsolid-' + id.replace( 'muscle.', '' ), page );
        }
        await ctx.close();
      }
    },
  },
  {
    // (person 2026-12-22: "remove the sheath for the rectus abdominus"; it lay over the muscle whenever a flat belly muscle was
    // picked and had a button of its own) The rectus abdominis lies open in every state of the page: nothing picked, each flat
    // muscle picked and playing, its own Play, the Play of the group. Only the pyramidalis, which lies in front of its lowest
    // part in the body too, may stand before it, and the flat muscles' edges where they end on its border. The model, the list of parts and the bar hold nothing of the sheath, in both
    // languages, and no question asks for it; its card and names stay, for the notes made on it (notes_gate.mjs).
    id: 'nosheath', title: 'Nothing lies over the rectus abdominis, and the sheath has no button', orientations: [ 'portrait' ],
    async run( t ) {
      const FLAT = [ 'external_oblique', 'internal_oblique', 'transversus_abdominis' ].flatMap( ( m ) => [ 'muscle.' + m + '_r', 'muscle.' + m + '_l' ] ), MAY = /^muscle\.pyramidalis_[rl]$/;
      for ( const lang of [ 'vi', 'en' ] ) {
        const { ctx, page } = await t.open( '?section=mix-thorax-pelvis--bone-muscle&lang=' + lang );
        await L.dismissHints( page );
        await page.waitForFunction( () => window.skullApp?.viewer?.level && window.skullApp.viewer.parts.has( 'muscle.rectus_abdominis_r' ), null, { timeout: 240000 } ).catch( () => {} );
        await page.waitForTimeout( 2500 );
        const r = await page.evaluate( rectusOpen, { picks: lang === 'vi' ? [ 'muscle.rectus_abdominis_r', ...FLAT ] : [ 'muscle.external_oblique_r' ], group: 'm_abdominal_anterolateral' } );
        t.ok( ! r.parts.length && ! r.rows && ! r.cover, lang + ': the model, the list of parts and the bar hold nothing of the sheath', JSON.stringify( [ r.parts, r.rows, r.cover ] ) );
        t.ok( r.buttons.length >= 2 && ! r.buttons.some( ( b ) => /bao cơ|sheath/i.test( b ) ), lang + ': no button of the sheath in the bar (' + r.buttons.join( ', ' ) + ')' );
        t.ok( r.states.length >= ( lang === 'vi' ? 16 : 4 ), lang + ': ' + r.states.length + ' states looked at', r.states.map( ( s ) => s.name ).join( '; ' ) );
        for ( const s of r.states ) {
          // (a flat muscle ends at the edge of the rectus with a lap of a millimetre or two: under 2 % of the muscle each; the
          // sheath hid all of it)
          const over = s.over.filter( ( [ k, share ] ) => ! MAY.test( k ) && share > 4 );
          t.ok( s.cells > 200 && ! s.sheath.length && ! over.length && s.open > 90, lang + ', ' + s.name + ': the rectus abdominis lies open (' + s.open + ' % of it with nothing in front)', JSON.stringify( s ) );
        }
        if ( lang === 'vi' ) {
          const q = await page.evaluate( async () => { const d = await ( await fetch( 'content/thorax_muscles/questions.json' ) ).json(); const all = d.questions || d; return { n: all.length, sheath: all.filter( ( x ) => /rectus_sheath/.test( JSON.stringify( x ) ) ).map( ( x ) => x.id ) }; } );
          t.ok( q.n > 50 && ! q.sheath.length, 'none of the ' + q.n + ' questions of the chest and belly muscles asks for the sheath', q.sheath.slice( 0, 6 ).join( ', ' ) );
          const card = await page.evaluate( async () => { const d = await ( await fetch( 'content/index.json' ) ).json(), e = d.entities[ 'muscle.rectus_sheath' ]; return e ? { vi: e.vi, en: e.en, in3d: e.in3d } : null; } );
          t.ok( card && card.vi && card.en && card.in3d === false, 'the sheath keeps its names for the notes made on it, as a thing that is not drawn', JSON.stringify( card ) );
          await page.evaluate( () => window.skullApp.pickFromList( 'muscle.external_oblique_r' ) ); await page.waitForTimeout( 2500 );
          await t.shot( 'nosheath-oblique-picked', page );
        }
        t.ok( ! page.problems.length, lang + ': no errors on the page', page.problems.slice( 0, 4 ).join( ' | ' ) );
        await ctx.close();
      }
    },
  },
  {
    // (2026-12-22, found on live 9.26.1: from the skull with the jaw picked to the lower limb alone, the old camera
    // was carried over and the stage was empty until Reset) After every kind of change in the picker the model is in
    // view: a wholly different region opens exactly as it does when opened by itself; a region taken away from under
    // the camera opens the start view; a region added keeps the view (the check keepview has the details of that).
    id: 'inview', title: 'After any change in the picker the model is in view', orientations: [ 'portrait' ],
    async run( t ) {
      const ready = async ( p ) => { await p.waitForFunction( () => window.skullApp?.viewer?.parts?.size > 0 && window.skullApp.viewer.level && ! window.skullApp.viewer.tween, null, { timeout: 240000 } ); await p.waitForTimeout( 4000 );
        await p.waitForFunction( () => { const v = window.skullApp.viewer, still = ! v._offT && ! v.tween; window.__still = still ? ( window.__still || 0 ) + 1 : 0; return window.__still >= 3; }, null, { timeout: 20000, polling: 300 } ).catch( () => {} ); };
      const state = ( p ) => p.evaluate( () => { const v = window.skullApp.viewer, c = v.camera; c.updateMatrixWorld(); const V = c.position.clone();
        const shown = [ ...v.parts.values() ].filter( ( q ) => q.mesh && ! q.hidden && ! q.aux && q.def.center );
        const seen = shown.filter( ( q ) => { V.fromArray( q.def.center ).project( c ); return Math.abs( V.x ) < 1 && Math.abs( V.y ) < 1 && V.z > - 1 && V.z < 1; } ).length;
        return { sec: window.skullApp.section.id, shown: shown.length, seen, sel: v.selected, cam: c.position.toArray().concat( v.controls.target.toArray() ) }; } );
      const change = async ( p, taps ) => {
        const before = await p.evaluate( () => window.skullApp.section.id );
        await L.pickRegions( p, taps );
        await p.waitForFunction( ( b ) => window.skullApp?.section?.id && window.skullApp.section.id !== b && window.skullApp.viewer?.parts?.size > 0, before, { timeout: 90000 } ).catch( () => {} );
        await ready( p );
      };
      const fresh = async ( sec ) => { const { ctx, page } = await t.open( '?section=' + sec ); await ready( page ); const s = await state( page ); await ctx.close(); return s; };
      const near = ( a, b ) => a.cam.every( ( x, i ) => Math.abs( x - b.cam[ i ] ) < 0.01 );
      // [ start, part picked there, the regions tapped in the picker, what must hold ]
      const CASES = [
        [ 'skull', 'mandible', [ 'skull', 'lower_limb' ], 'own' ],
        [ 'mix-upper_limb--bone-muscle', 'humerus_r', [ 'upper_limb', 'skull' ], 'own' ],
        [ 'mix-upper_limb-lower_limb--bone', 'humerus_r', [ 'upper_limb' ], 'seen' ],
        [ 'mix-upper_limb-lower_limb--bone', 'femur_r', [ 'upper_limb' ], 'kept' ],
        [ 'upper_limb', 'humerus_r', [ 'thorax' ], 'kept' ],
      ];
      for ( const [ sec, pick, taps, want ] of CASES ) {
        const { ctx, page: p } = await t.open( '?section=' + sec );
        await ready( p ); await L.dismissHints( p );
        await p.evaluate( async ( id ) => { const app = window.skullApp, v = app.viewer; app.pickFromList( id ); await new Promise( ( r ) => setTimeout( r, 3500 ) ); if ( v.apart?.on ) v.setApart( false, 0 ); }, pick );
        await p.waitForTimeout( 1500 );
        await change( p, taps );
        const s = await state( p ), what = sec + ' (' + pick + ' picked), ' + taps.join( ' + ' ) + ' tapped';
        t.ok( s.sec !== sec, what + ': another view opens (' + s.sec + ')' );
        t.ok( s.seen > 0, what + ': the model is in view', s.seen + ' of ' + s.shown + ' parts in the picture' );
        if ( want === 'own' ) { const f = await fresh( s.sec ); t.ok( near( s, f ) && s.seen === f.seen, what + ': a wholly different region opens with its own start view', s.seen + ' of ' + s.shown + ' in view; opened by itself ' + f.seen + ' of ' + f.shown ); }
        if ( want === 'kept' ) t.ok( s.sel === pick, what + ': the selected part stays selected', String( s.sel ) );
        await t.shot( 'inview-' + sec.replace( /[^a-z_]+/g, '-' ) + '-' + pick, p );
        await ctx.close();
      }
    },
  },
  ...LAYOUT_CHECKS,
];
