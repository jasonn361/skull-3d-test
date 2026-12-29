// The iPad check "anchor" (person, 2026-12-28: "everytime i make changes to the viewport like hiding specific parts regions
// layers, the viewport anchorpoint should readjust and update"): the model turns round the middle of what is seen of it, and
// the picture does not move when that changes (js/anchor.js). Everything is measured from outside: where the camera stands,
// and where what is shown lies on the screen before and after a finger's turn.
import * as L from './lib.mjs';

const BODY = '?section=mix-skull-vertebral_column-pelvis-thorax-upper_limb-lower_limb--bone', ARM = '?section=mix-upper_limb--bone-muscle-nerve';
const HAND = 'scaph|lunate|triquetr|pisi|trapez|capitate|hamate|metacarp|hand', WHOLE_ARM = HAND + '|ulna|radius|humerus|scapula|clavicle';

// mid: where the middle of the box round all that is shown lies on the screen. inside: how much of it is in the free area.
// cam: the camera. reach: how far away the lines take the model to be
const look = ( p ) => p.evaluate( () => {
  const v = window.skullApp.viewer, V = v.center.constructor, q = new V(), low = [ 1e9, 1e9, 1e9 ], high = [ - 1e9, - 1e9, - 1e9 ], I = v.insets, W = v.width, H = v.height;
  v.camera.updateMatrixWorld();
  let n = 0, inside = 0;
  for ( const x of v.parts.values() ) {
    if ( ! x.mesh?.visible || x.away || x.aux ) continue;
    x.mesh.updateMatrixWorld();
    const a = x.mesh.geometry.getAttribute( 'position' ), every = Math.max( 1, Math.floor( a.count / 200 ) ), b = x.mesh.geometry.boundingBox;
    for ( let i = 0; i < 8; i ++ ) q.set( i & 1 ? b.max.x : b.min.x, i & 2 ? b.max.y : b.min.y, i & 4 ? b.max.z : b.min.z ).applyMatrix4( x.mesh.matrixWorld ).toArray().forEach( ( c, k ) => { low[ k ] = Math.min( low[ k ], c ); high[ k ] = Math.max( high[ k ], c ); } );
    for ( let i = 0; i < a.count; i += every ) { q.fromBufferAttribute( a, i ).applyMatrix4( x.mesh.matrixWorld ).project( v.camera ); const X = ( q.x + 1 ) / 2 * W, Y = ( 1 - q.y ) / 2 * H; n ++; if ( q.z < 1 && X > I.left && X < W - I.right && Y > I.top && Y < H - I.bottom ) inside ++; }
  }
  q.set( ...low.map( ( x, k ) => ( x + high[ k ] ) / 2 ) ).project( v.camera );
  return { mid: [ ( q.x + 1 ) / 2 * W, ( 1 - q.y ) / 2 * H ].map( ( x ) => + x.toFixed( 1 ) ), free: [ ( I.left + W - I.right ) / 2, ( I.top + H - I.bottom ) / 2 ], inside: + ( inside / Math.max( 1, n ) ).toFixed( 3 ), shown: v.shownCount(), sel: v.selected,
    cam: v.camera.position.toArray(), quat: v.camera.quaternion.toArray(), away: v.camera.position.distanceTo( v.controls.target ), reach: v.anchor ? v.anchor.reach() : v.camera.position.distanceTo( v.controls.target ) };
} );
const calm = ( p ) => p.evaluate( async () => { const v = window.skullApp.viewer; for ( let i = 0, n = 0; i < 150 && n < 4; i ++ ) { await new Promise( ( r ) => setTimeout( r, 100 ) ); n = ! v.moving && ! v._planJob && ! v._turn && ! v._ap.anim && ! v.tween && ! v._offT && ! v._apartWait && ! v._glide ? n + 1 : 0; } } );
const place = ( p ) => p.evaluate( () => { const v = window.skullApp.viewer, i = v.insets, r = v.canvas.getBoundingClientRect(); return [ r.left + ( i.left + v.width - i.right ) / 2, r.top + ( i.top + v.height - i.bottom ) / 2 ]; } );
const px = ( a, b ) => Math.hypot( a.mid[ 0 ] - b.mid[ 0 ], a.mid[ 1 ] - b.mid[ 1 ] ), mm = ( a, b ) => 1000 * Math.hypot( ...a.cam.map( ( x, i ) => x - b.cam[ i ] ) );
const turned = ( a, b ) => 2 * Math.acos( Math.min( 1, Math.abs( a.quat.reduce( ( s, x, i ) => s + x * b.quat[ i ], 0 ) ) ) ) * 180 / Math.PI;
const say = ( s ) => JSON.stringify( { mid: s.mid, inside: s.inside, shown: s.shown, away: + s.away.toFixed( 3 ), sel: s.sel } );
const points = ( list ) => list.map( ( [ x, y ], i ) => ( { x, y, id: i + 1, radiusX: 6, radiusY: 6, force: 1 } ) );
async function fingers( p, from, to ) {
  const touch = await L.finger( p ), at = ( k ) => points( from.map( ( a, i ) => a.map( ( x, j ) => x + ( to[ i ][ j ] - x ) * k ) ) );
  await touch( 'touchStart', at( 0 ) );
  for ( let k = 1; k <= 10; k ++ ) { await touch( 'touchMove', at( k / 10 ) ); await p.waitForTimeout( 25 ); }
  await p.waitForTimeout( 150 ); await touch( 'touchEnd', [] ); await p.waitForTimeout( 60 ); await calm( p );
}
const pinch = async ( p, a, b ) => { const [ x, y ] = await place( p ); await fingers( p, [ [ x - a, y ], [ x + a, y ] ], [ [ x - b, y ], [ x + b, y ] ] ); return look( p ); };
// (up: one finger above the other)
const move = async ( p, dx, dy, up = 0 ) => { const [ x, y ] = await place( p ), a = up ? 0 : 50, b = up ? 50 : 0; await fingers( p, [ [ x - a, y - b ], [ x + a, y + b ] ], [ [ x - a + dx, y - b + dy ], [ x + a + dx, y + b + dy ] ] ); return look( p ); };
// (a busy machine handles the touches late: waited for until the camera has turned)
const drag = async ( p, dx, dy ) => {
  const [ x, y ] = await place( p ), was = await look( p );
  await L.slowDrag( p, [ x - dx / 2, y - dy / 2 ], [ x + dx / 2, y + dy / 2 ] );
  for ( let i = 0; i < 20 && turned( was, await look( p ) ) < 2; i ++ ) await p.waitForTimeout( 250 );
  await calm( p ); await p.waitForTimeout( 200 ); await calm( p );
  return look( p );
};
const pick = async ( p, id ) => { await p.evaluate( ( id ) => window.skullApp.pickFromList( id ), id ); await p.waitForTimeout( 900 ); await calm( p ); };
const act = async ( p, f, a ) => { await p.evaluate( f, a ); await p.waitForTimeout( 350 ); await calm( p ); return look( p ); };

// where a part's middle stands from the middle of the picture, px
const beside = async ( p, id ) => { const c = await place( p ), q = await p.evaluate( ( id ) => { const v = window.skullApp.viewer, q = v.toClient( v.partCenter( id ) ); return [ q.x, q.y ]; }, id ); return [ q[ 0 ] - c[ 0 ], q[ 1 ] - c[ 1 ] ]; };
const hides = ( p, rx, hidden, but = false ) => act( p, ( [ s, hidden, but ] ) => { const v = window.skullApp.viewer, r = new RegExp( s ); v.setPartsHidden( [ ...v.parts.keys() ].filter( ( id ) => r.test( id ) !== but ), hidden, true ); }, [ rx, hidden, but ] );

export async function anchorCheck( t ) {
  // two turns, sideways and up: the middle of what is shown keeps its place on the screen. A finger that is only laid on the
  // model moves nothing, nor do the lines get another width by it
  const round = async ( p, what, most = 3 ) => {
    const a = await look( p ), [ x, y ] = await place( p ), touch = await L.finger( p );
    await touch( 'touchStart', points( [ [ x, y ] ] ) ); await p.waitForTimeout( 350 );
    const held = await look( p ); await touch( 'touchEnd', [] ); await p.waitForTimeout( 450 ); await calm( p );
    t.ok( mm( a, held ) < 0.01 && px( a, held ) < 0.1 && Math.abs( held.reach / a.reach - 1 ) < 1e-6, what + ': a finger laid on the model moves nothing', JSON.stringify( [ mm( a, held ), px( a, held ), a.reach, held.reach ] ) );
    const b = await look( p ), c = await drag( p, 150, 0 ), d = await drag( p, 0, 90 );
    t.ok( turned( b, c ) > 10 && turned( c, d ) > 10 && px( b, c ) <= most && px( c, d ) <= most, what + ': turned sideways and up, its middle keeps its place on the screen (' + px( b, c ).toFixed( 1 ) + ' and ' + px( c, d ).toFixed( 1 ) + ' px)', [ b, c, d ].map( say ).join( ' ' ) + ' ' + turned( b, c ).toFixed( 0 ) + ' and ' + turned( c, d ).toFixed( 0 ) + ' degrees' );
    return d;
  };
  // two pinches nearer: what stands in the middle of the picture (nearly: a part's middle) stays there
  const comes = async ( p, id, what ) => {
    const a = await beside( p, id ), was = await look( p );
    await pinch( p, 50, 110 ); const b = await pinch( p, 50, 110 ), c = await beside( p, id ), by = was.away / b.away;
    t.ok( by > 2.5 && Math.hypot( ...c ) < 1.6 * by * Math.hypot( ...a ) + 15, what + ': two pinches nearer, what was in the middle is still there', JSON.stringify( [ a, c, by ] ) );
    return b;
  };
  const still = ( a, b, what ) => t.ok( mm( a, b ) < 0.01 && turned( a, b ) < 0.01, what + ': the picture stays as it is', JSON.stringify( [ mm( a, b ), turned( a, b ) ] ) );
  const open = async ( q ) => { const { ctx, page: p } = await t.open( q ); await L.dismissHints( p ); await calm( p ); return { ctx, p }; };
  const done = async ( ctx, p, what ) => { t.ok( ! p.problems.length, what + ': no errors on the page', p.problems.slice( 0, 5 ).join( ' | ' ) ); await ctx.close(); };

  // (two pages at a time)
  const parts = [ async () => {
    // parts hidden with the eyes of the list: one arm of the whole body is left
    const { ctx, p } = await open( BODY ), home = await look( p );
    const arm = await act( p, ( s ) => { const v = window.skullApp.viewer, r = new RegExp( s ); v.setPartsHidden( [ ...v.parts.keys() ].filter( ( id ) => ! r.test( id ) ), true, true ); }, WHOLE_ARM );
    still( home, arm, 'all but an arm hidden' );
    const d = await round( p, 'only the arm left' );
    await t.shot( 'anchor-arm', p );
    // nearer: towards it, until it is in the middle; so near that only a piece of it is seen, the turn goes round that piece
    const e = await pinch( p, 60, 130 ), off = ( s ) => Math.hypot( s.mid[ 0 ] - s.free[ 0 ], s.mid[ 1 ] - s.free[ 1 ] );
    t.ok( e.away < 0.65 * d.away && off( e ) <= off( d ) + 1, 'two fingers come nearer to it: it goes to the middle of the picture, not out of it', [ d, e ].map( say ).join( ' ' ) );
    await pinch( p, 50, 150 ); await pinch( p, 50, 120 );
    const f = await look( p ), g = await drag( p, 150, 0 );
    t.ok( f.inside < 0.6 && f.inside > 0 && g.inside > 0.3 * f.inside, 'close to a piece of it, turned: that is still in the picture', [ f, g ].map( say ).join( ' ' ) );
    // the keys do the same as a finger
    await act( p, () => document.querySelector( '#views button[data-view="front"]' ).click() );
    const h = await look( p );
    t.ok( off( h ) < 12, 'the button for the front puts it in the middle', say( h ) );
    await move( p, 90, 40 ); const i = await look( p );
    await p.evaluate( () => { for ( let k = 0; k < 4; k ++ ) window.skullApp.viewer.nudge( 0.2, 0 ); } ); await calm( p ); const j = await look( p );
    t.ok( px( i, j ) <= 3 && turned( i, j ) > 8, 'moved sideways, then turned with the keys: it keeps its place', [ i, j ].map( say ).join( ' ' ) + ' ' + turned( i, j ).toFixed( 0 ) );
    const r = await act( p, () => document.querySelector( '#views button.reset' ).click() );
    t.ok( mm( home, r ) < 5 && r.shown === home.shown, 'Reset: as at the opening', [ home, r ].map( say ).join( ' ' ) );
    await round( p, 'the whole body after Reset' );
    // sideways with two fingers, again and again: it goes along with them every time (the second time it stood still)
    const steps = [ await look( p ) ];
    for ( const [ dx, dy, up ] of [ [ 100, 0 ], [ 100, 0 ], [ 0, 90, 1 ], [ - 100, 0 ], [ 0, - 90, 1 ] ] ) { steps.push( await move( p, dx, dy, up ) ); }
    const went = steps.slice( 1 ).map( ( x, i ) => [ x.mid[ 0 ] - steps[ i ].mid[ 0 ], x.mid[ 1 ] - steps[ i ].mid[ 1 ] ] ), far = [ 100, 100, 90, - 100, - 90 ];
    t.ok( went.every( ( w, i ) => { const [ along, off ] = i === 2 || i === 4 ? [ w[ 1 ], w[ 0 ] ] : w; return along / far[ i ] > 0.6 && along / far[ i ] < 1.2 && Math.abs( off ) < 12; } ), 'five sideways moves with two fingers: the model goes along with each', JSON.stringify( went ) );
    await done( ctx, p, 'the whole body' );
  }, async () => {
    // a bone of the hand picked, looked at closely, the card closed, the bone hidden, all that is in the picture hidden
    const { ctx, p } = await open( BODY );
    await p.evaluate( () => { window.skullApp.viewer.spreadOnSelect = false; } );
    await pick( p, 'capitate_r' ); await pinch( p, 60, 170 );
    const a = await look( p ), b = await act( p, () => document.getElementById( 'btn-hide' ).click() );
    t.ok( ! b.sel && b.shown === a.shown - 1, 'the picked bone hidden with its card\'s button', say( b ) );
    still( a, b, 'the picked bone hidden' );
    await act( p, () => window.skullApp.viewer.showAll() );
    await pick( p, 'capitate_r' ); await act( p, () => document.getElementById( 'card-close' ).click() );
    await comes( p, 'capitate_r', 'the card closed close to the hand' );
    await drag( p, 150, 0 ); const c = await beside( p, 'capitate_r' );
    t.ok( Math.hypot( ...c ) < 90, 'and turned: the hand is still in the middle', JSON.stringify( c ) );
    await t.shot( 'anchor-hand', p );
    // out again: the whole body stands in the middle
    for ( let i = 0; i < 4; i ++ ) await pinch( p, 170, 50 );
    const out = await look( p );
    t.ok( out.inside === 1 && Math.hypot( out.mid[ 0 ] - out.free[ 0 ], out.mid[ 1 ] - out.free[ 1 ] ) < 25, 'turned close up, then far out: the whole body is in the middle again', say( out ) );
    await pick( p, 'capitate_r' ); await act( p, () => document.getElementById( 'card-close' ).click() ); await pinch( p, 50, 180 );
    const near = await look( p );
    const e = await act( p, () => {
      const v = window.skullApp.viewer, q = v.center.clone(), here = [ ...v.parts ].filter( ( [ , x ] ) => { if ( ! x.mesh?.visible ) return false; const a = x.mesh.geometry.getAttribute( 'position' ); for ( let i = 0; i < a.count; i ++ ) { q.fromBufferAttribute( a, i ).applyMatrix4( x.mesh.matrixWorld ).project( v.camera ); if ( q.z < 1 && Math.abs( q.x ) < 1 && Math.abs( q.y ) < 1 ) return true; } return false; } ).map( ( [ id ] ) => id );
      v.setPartsHidden( window.__here = here, true, true );
    } );
    t.ok( e.shown > 50 && e.inside > 0.9, 'all that was in the picture hidden: the view goes to what is left, not to an empty picture', say( e ) );
    still( near, await act( p, () => window.skullApp.viewer.setPartsHidden( window.__here, false, true ) ), 'and shown again: back to where she was' );
    // Reset while the view still glides after a card was closed
    await hides( p, HAND, true, true ); await pick( p, 'scaphoid_r' );
    await p.evaluate( async () => { document.getElementById( 'card-close' ).click(); await new Promise( ( r ) => setTimeout( r, 300 ) ); document.querySelector( '#views button.reset' ).click(); } ); await p.waitForTimeout( 800 ); await calm( p );
    const again = await look( p );
    t.ok( again.shown === a.shown && Math.hypot( again.mid[ 0 ] - again.free[ 0 ], again.mid[ 1 ] - again.free[ 1 ] ) < 25, 'the card closed and Reset at once: the whole body in the middle', say( again ) );
    await done( ctx, p, 'the hand' );
  }, async () => {
    // layers switched off and on, "Only this", Show all, the spread
    const { ctx, p } = await open( ARM ), layer = ( l, off ) => act( p, ( [ l, off ] ) => window.skullApp.viewer.setLayerOff( l, off ), [ l, off ] );
    await move( p, 60, 50 );
    let a = await look( p ), b = await layer( 'muscle', true ); still( a, b, 'the muscles switched off' );
    a = b; b = await layer( 'bone', true ); still( a, b, 'the bones switched off' );
    await round( p, 'the nerves alone' );
    a = await look( p ); await layer( 'bone', false ); b = await layer( 'muscle', false ); still( a, b, 'bones and muscles back' );
    await round( p, 'all three layers' );
    await pick( p, 'scaphoid_r' ); await act( p, () => document.getElementById( 'btn-isolate' ).click() );
    const o = await look( p );
    t.ok( o.shown === 1, '"Only this": one bone', say( o ) );
    await drag( p, 150, 0 ); a = await look( p );
    t.ok( px( o, a ) < 14, '"Only this": the bone turns on its place', [ o, a ].map( say ).join( ' ' ) );
    b = await act( p, () => { const v = window.skullApp.viewer; v.setRestPale( true ); } ); still( a, b, 'the other layers back faded' );
    await act( p, () => { const v = window.skullApp.viewer; v.setRestPale( false ); v.showAll(); } ); a = await look( p );
    const at = () => p.evaluate( () => { const v = window.skullApp.viewer, q = v.toClient( v.partCenter( 'scaphoid_r' ) ); return [ q.x, q.y ]; } );
    const s0 = await at(); await drag( p, 150, 0 ); const s1 = await at();
    t.ok( Math.hypot( s0[ 0 ] - s1[ 0 ], s0[ 1 ] - s1[ 1 ] ) < 14, '"Show all" with the bone picked: the turn still goes round it', JSON.stringify( [ s0, s1 ] ) );
    await act( p, () => { const v = window.skullApp.viewer; if ( ! v.apart.on ) v.setApart( true, 0 ); } );
    const s2 = await at(); await drag( p, - 150, 0 ); const s3 = await at();
    t.ok( Math.hypot( s2[ 0 ] - s3[ 0 ], s2[ 1 ] - s3[ 1 ] ) < 14, 'spread: the turn goes round the picked bone', JSON.stringify( [ s2, s3 ] ) );
    await done( ctx, p, 'the arm' );
  }, async () => {
    // a region taken out in the picker: the view is carried over, the next turn goes round what is there now
    const { ctx, p } = await open( '?section=mix-upper_limb-lower_limb--bone' );
    await p.evaluate( () => { window.__before = 1; } );
    await L.pickRegions( p, [ 'upper_limb' ] );
    await p.waitForFunction( () => ! window.__before && window.skullApp?.viewer?.parts?.size > 0, null, { timeout: 90000 } ).catch( () => {} ); await L.waitReady( p ); await L.setList( p, false ); await p.waitForTimeout( 800 ); await calm( p );
    const a = await look( p );
    t.ok( a.inside > 0.1, 'the arm taken out in the picker: the leg is in the picture', say( a ) );
    if ( a.inside < 0.98 ) await pinch( p, 150, 60 );
    await round( p, 'the leg alone' );
    await t.shot( 'anchor-leg', p );
    // the end of a long bone: picked, its lower end moved to the middle, two pinches
    await act( p, () => { const v = window.skullApp.viewer; v.spreadOnSelect = false; document.querySelector( '#views button.reset' ).click(); } );
    await pick( p, 'femur_r' );
    for ( let i = 0; i < 3; i ++ ) { const [ x, y ] = await beside( p, 'patella_r' ); if ( Math.hypot( x, y ) > 10 ) await move( p, Math.max( - 200, Math.min( 200, - x ) ), Math.max( - 200, Math.min( 200, - y ) ) ); }
    await comes( p, 'patella_r', 'the femur picked, its lower end moved to the middle' );
    // a part a question asks about is not picked: the view goes round it all the same, also after a pinch
    await act( p, () => { const v = window.skullApp.viewer, M = window.skullApp.review.model; v.select( null ); M.save(); for ( const _ of M.tintSteps( [ 'patella_r' ] ) ); } ); await p.waitForTimeout( 500 ); await calm( p );
    await pinch( p, 60, 110 ); const q0 = await beside( p, 'patella_r' ); await drag( p, 120, 0 ); await drag( p, 0, 90 ); const q1 = await beside( p, 'patella_r' );
    t.ok( Math.hypot( q0[ 0 ] - q1[ 0 ], q0[ 1 ] - q1[ 1 ] ) < 8, 'a question about the kneecap: nearer and turned, it stays in its place', JSON.stringify( [ q0, q1 ] ) );
    await done( ctx, p, 'the leg' );
  } ];
  await Promise.all( [ 0, 1 ].map( async () => { while ( parts.length ) await parts.shift()(); } ) );
}
