// The opposite arm and leg (js/joined.js addTwins, js/viewer.js setBothSides): shown like the real one in every layer, with one switch
// (person, 2026-12-28: "can we have the opposing limbs show now since the optimization is in place? And allow the option to hide oppsing
// limbs in settings", "Even in animations allow singular universal option to show or hide opposing limb")
import * as L from './lib.mjs';

const j = ( x ) => JSON.stringify( x );
const ready = async ( p ) => { await p.waitForFunction( () => window.skullApp?.viewer?.level && window.skullApp.landmarks, null, { timeout: 120000 } ); await L.dismissHints( p ); };
const calm = ( p ) => p.waitForFunction( () => { const v = window.skullApp.viewer; return ! v.tween && ! v._ap?.anim && ! v._planJob && ! v._sidesJob; }, null, { timeout: 30000 } ).catch( () => {} ).then( () => p.waitForTimeout( 300 ) );
// what stands on the stage: left and right limb parts, how far each left one is from being its right one mirrored (mm), files read
const stage = ( p ) => p.evaluate( () => {
  const v = window.skullApp.viewer, out = { both: v.bothSides, state: window.skullApp.state.bothSides, right: 0, left: 0, hiddenLeft: 0, shapes: 0, off: 0, selected: v.selected, keeping: v.keeping, shown: v.shownCount() };
  for ( const a of v.twins.values() ) {
    const b = v.parts.get( a.def.mirror_of );
    if ( b.mesh?.visible ) out.right ++;
    if ( a.mesh ) out.shapes ++;
    if ( a.mesh?.visible ) {
      out.left ++;
      for ( const g of [ a.mesh.geometry, b.mesh.geometry ] ) if ( ! g.boundingBox ) g.computeBoundingBox();
      const s = a.mesh.geometry.boundingBox, t = b.mesh.geometry.boundingBox;
      out.off = Math.max( out.off, 1000 * Math.abs( s.min.x + t.max.x ), 1000 * Math.abs( s.max.x + t.min.x ), 1000 * Math.abs( s.min.y - t.min.y ), 1000 * Math.abs( s.max.z - t.max.z ) );
    } else if ( a.hidden ) out.hiddenLeft ++;
  }
  const rows = document.getElementById( 'btn-sides' );
  return { ...out, twins: v.twins.size, row: ! document.getElementById( 'sides-row' ).hidden, pressed: rows.getAttribute( 'aria-pressed' ), name: rows.textContent.trim() };
} );
const sides = ( p ) => p.waitForFunction( () => ! window.skullApp.viewer._sidesJob, null, { timeout: 30000 } ).catch( () => {} ).then( () => p.waitForTimeout( 400 ) );
const flip = async ( p ) => { if ( ! await L.visible( p, '#display-menu' ) ) { await p.tap( '#btn-display' ); await p.waitForTimeout( 600 ); } await p.tap( '#btn-sides' ); await p.waitForTimeout( 700 ); await calm( p ); };
const close = async ( p ) => { if ( await L.visible( p, '#display-menu' ) ) await p.tap( '#btn-display' ); await p.waitForTimeout( 400 ); };

export const SIDES_CHECKS = [
  {
    id: 'bothlimbs', title: 'The opposite arm and leg are shown like the real one in every layer, with one switch for everything', orientations: [ 'portrait' ],
    query: '?section=mix-upper_limb--bone-muscle-ligament-nerve-vessel',
    async run( t ) {
      const p = t.page; await ready( p ); await calm( p );
      const files = () => p.evaluate( () => performance.getEntriesByType( 'resource' ).map( ( r ) => r.name.replace( /[?#].*/, '' ) ).filter( ( n ) => /\.(glb|bin|mpk)$/.test( n ) ) );
      const a = await stage( p ), read = await files();
      t.ok( a.both && a.row && a.pressed === 'true', 'the arm opens with both arms and the switch in the Display menu is on', j( a ) );
      t.ok( a.twins > 100 && a.left === a.right && a.left === a.twins, 'every part of every layer stands on both sides (' + a.left + ' left, ' + a.right + ' right)', j( a ) );
      t.ok( a.off < 0.01, 'each left part is the right one mirrored', a.off + ' mm' );
      const twice = read.filter( ( n, i ) => read.indexOf( n ) !== i );
      t.ok( ! twice.length, 'no model file is read twice for the second arm', twice.join( ', ' ) );
      t.ok( /^(Show opposite limbs|Hiện chi đối bên)$/.test( a.name ), 'the switch says what it does', a.name );
      await t.shot( 'bothlimbs-on', p );
      // off: gone in every layer, also in one turned on later; on: back at once, from no file
      await flip( p ); const b = await stage( p );
      t.ok( ! b.both && ! b.left && b.right === a.right && ! b.shapes && b.pressed === 'false', 'switched off, no part of the left arm is left, and none of its shapes in memory', j( b ) );
      await p.evaluate( () => { const v = window.skullApp.viewer; v.setLayerOff( 'nerve', true ); v.setLayerOff( 'nerve', false ); } ); await p.waitForTimeout( 1200 );
      t.ok( ! ( await stage( p ) ).left, 'a layer turned off and on again brings no left arm back' );
      await flip( p ); const c = await stage( p ), again = ( await files() ).length;
      t.ok( c.left === a.left && c.right === a.right && c.off < 0.01, 'switched on again, all of it is back', j( c ) );
      t.ok( again === read.length, 'and nothing was read for it', again + ' files, ' + read.length + ' before' );
      await close( p );
      // like the real one: picked by its own name and side, shown alone, hidden, put back by Reset; the switch is no view and stays
      await p.evaluate( () => window.skullApp.pickFromList( 'muscle.biceps_brachii_l' ) ); await calm( p );
      const card = await p.evaluate( () => ( { selected: window.skullApp.viewer.selected, side: document.getElementById( 'card' ).innerText.slice( 0, 400 ) } ) );
      t.ok( card.selected === 'muscle.biceps_brachii_l' && /\b(Left|left)\b|[Tt]rái/.test( card.side ), 'the left biceps is picked as the left one', j( card ) );
      await p.tap( '#btn-isolate' ); await p.waitForTimeout( 500 ); await calm( p ); const only = await stage( p );
      t.ok( only.shown === 1 && only.left === 1 && ! only.right, '"Only this" on a left muscle shows that one alone', j( only ) );
      await p.tap( '#views button.reset' ); await p.waitForTimeout( 500 ); await calm( p ); const back = await stage( p );
      t.ok( back.left === a.left && back.right === a.right && back.both, 'Reset brings both arms back', j( back ) );
      // switched off while a left part is picked: nothing that is gone stays picked
      await p.evaluate( () => window.skullApp.pickFromList( 'humerus_l' ) ); await calm( p ); await p.evaluate( () => document.getElementById( 'btn-sides' ).click() ); await p.waitForTimeout( 700 ); await calm( p );
      const gone = await stage( p ); t.ok( gone.selected !== 'humerus_l' && ! gone.left && gone.right === a.right, 'switched off with a left bone picked: it does not stay picked', j( gone ) );
      // the same switch in another region, after the page was closed and opened
      const leg = p, url = new URL( p.url() ); url.search = '?section=mix-lower_limb--bone-muscle'; await leg.goto( url.href ); await ready( leg ); await calm( leg );
      const l = await stage( leg ); t.ok( ! l.both && ! l.left && l.right === l.twins && l.twins > 80, 'the leg opens without the other leg too: one switch for every region, remembered', j( l ) );
      await leg.evaluate( () => document.getElementById( 'btn-sides' ).click() ); await leg.waitForTimeout( 700 ); await calm( leg );
      const l2 = await stage( leg ); t.ok( l2.left === l2.right && l2.left === l2.twins && l2.off < 0.01, 'and turned on there, the whole other leg stands there', j( l2 ) );
      await t.shot( 'bothlimbs-leg', leg );
    },
  },
  {
    id: 'bothplay', title: 'The one switch of the opposite limbs also holds while something moves', orientations: [ 'portrait' ],
    query: '?section=mix-lower_limb--bone-muscle&level=medium',
    async run( t ) {
      const p = t.page; await ready( p ); await calm( p );
      const now = () => p.evaluate( () => { const v = window.skullApp.viewer, V = v.center.constructor, spot = ( id ) => { const x = v.parts.get( id ); if ( ! x?.mesh?.visible ) return null; x.mesh.updateMatrixWorld?.( true ); return new V( ...x.def.center ).applyMatrix4( x.mesh.matrixWorld ).toArray().map( ( n ) => + ( n * 1000 ).toFixed( 1 ) ); };
        return { play: !! v._motionParts?.size, right: spot( 'tibia_r' ), left: spot( 'tibia_l' ), shown: [ ...v.twins.keys() ].filter( ( id ) => v.parts.get( id ).mesh?.visible ).length }; } );
      const rest = await now(), far = ( a, b ) => a && b ? Math.hypot( ...a.map( ( x, i ) => x - b[ i ] ) ) : null;
      await p.evaluate( () => window.skullApp.pickFromList( 'muscle.biceps_femoris_r' ) ); await calm( p ); await p.evaluate( () => document.getElementById( 'motion-play' ).click() );
      const plays = () => p.waitForFunction( () => window.skullApp.viewer._motionParts?.size, null, { timeout: 20000 } ).catch( () => {} ).then( () => p.waitForTimeout( 500 ) );
      await plays(); const a = await now(); t.ok( a.play && a.shown > 80 && a.left, 'the other leg stands there while the right one moves', j( a ) );
      t.ok( far( a.left, rest.left ) < 0.2, 'and it keeps still: only the leg that was asked for moves', j( [ rest.left, a.left ] ) );
      await p.evaluate( () => document.getElementById( 'btn-sides' ).click() ); await sides( p ); const b = await now();
      t.ok( ! b.shown && b.right && b.play, 'switched off in the middle of a Play: the other leg goes, the Play goes on', j( b ) );
      await p.evaluate( () => document.getElementById( 'btn-sides' ).click() ); await sides( p ); const c = await now();
      t.ok( c.shown === a.shown && far( c.left, rest.left ) < 0.2, 'and on again: it is back, at rest', j( c ) );
      // the left muscle's own Play moves the left leg, as the right one's does the right
      await p.tap( '#views button.reset' ); await p.waitForTimeout( 600 ); await calm( p );
      const most = async ( id, bone, still ) => { await p.evaluate( ( id ) => window.skullApp.pickFromList( id ), id ); await calm( p ); await p.evaluate( () => document.getElementById( 'motion-play' )?.click() ); await plays();
        let far1 = 0, other = 0; for ( let i = 0; i < 12; i ++ ) { await p.waitForTimeout( 300 ); const s = await now(); far1 = Math.max( far1, far( s[ bone ], rest[ bone ] ) || 0 ); other = Math.max( other, far( s[ still ], rest[ still ] ) || 0 ); }
        await p.tap( '#views button.reset' ); await p.waitForTimeout( 600 ); await calm( p ); return { far: far1, other }; };
      const r = await most( 'muscle.biceps_femoris_r', 'right', 'left' ), l = await most( 'muscle.biceps_femoris_l', 'left', 'right' );
      t.ok( r.far > 40 && l.far > 40 && r.other < 0.2 && l.other < 0.2, 'the left hamstring bends the left knee as the right one bends the right, and only that one', j( { r, l } ) );
      await t.shot( 'bothplay', p );
    },
  },
];
