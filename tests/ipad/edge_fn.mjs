// The blue highlight and the Outlines switch (checks outlinesoff and outlinesreview): the switch is for the black lines
// only, the blue highlight keeps its blue edge whatever it says (person, 2026-12-22: "no outlines should not apply to
// the blue highlight"). Measured on the picture: the points that change when only that edge is taken away.
export const blueEdge = ( t ) => {
  const look = ( p ) => p.evaluate( () => { const v = window.skullApp.viewer, q = v.parts.get( v.selected ); return { sel: v.selected, line: v.selLine.visible, rim: v.selRim.visible, xray: v.xray.visible, hull: !! q?.hullMesh.visible, hulls: [ ...v.parts.values() ].filter( ( x ) => x.hullMesh?.visible ).length }; } );
  const ready = ( p ) => p.waitForFunction( () => window.skullApp?.viewer?.parts?.size > 0 && window.skullApp.viewer.level, null, { timeout: 240000 } );
  // (nothing slides or flies: the pictures compared are of a view at rest, and which parts turn see-through, and so lose
  // their black line, is only settled then)
  const quick = ( p ) => p.evaluate( () => { const v = window.skullApp.viewer, fly = v.flyTo; v.spreadOnSelect = false; v.flyTo = ( to, ms, ...rest ) => fly.call( v, to, 0, ...rest ); } );
  const still = ( p ) => p.evaluate( async () => { const v = window.skullApp.viewer, wait = ( ms ) => new Promise( ( r ) => setTimeout( r, ms ) );
    await wait( 300 ); for ( let w = 0, n = 0; w < 200 && n < 4; w ++ ) { await wait( 100 ); n = ! v.tween && ! v._ap?.anim && ! v._offT && ! v._planJob && ! v._turn && ! v.apartPending && ! v._pulse ? n + 1 : 0; } } );
  // what is on the screen: black, how many parts have a black line, and whether the lines on screen are drawn; edge, the
  // points of the picture that the edge of the highlight covers (what changes when only that edge is taken away)
  const drawn = ( p ) => p.evaluate( () => {
    const v = window.skullApp.viewer, r = v.renderer, g = r.getContext(), ratio = r.getPixelRatio();
    r.setPixelRatio( 1 );   // (a point of the picture to a CSS pixel: a quarter of the work without a graphics card)
    const w = g.drawingBufferWidth, h = g.drawingBufferHeight;
    const shot = () => { v.renderNow(); const a = new Uint8Array( w * h * 4 ); g.readPixels( 0, 0, w, h, g.RGBA, g.UNSIGNED_BYTE, a ); return new Uint32Array( a.buffer ); };
    const a = shot(), black = [ ...v.parts.values() ].filter( ( x ) => x.hullMesh?.visible ).length, ink = v.ink.mesh.visible || v.innerLines.mesh.visible;
    const lines = v._marks.flatMap( ( s ) => [ s.rim, s.line, ...s.glow ] ), was = lines.map( ( m ) => m.visible );
    for ( const m of lines ) m.visible = false;
    const b = shot(); lines.forEach( ( m, i ) => { m.visible = was[ i ]; } ); r.setPixelRatio( ratio ); v.requestRender();
    let edge = 0; for ( let i = 0; i < a.length; i ++ ) if ( a[ i ] !== b[ i ] ) edge ++;
    return { black, ink, edge, marked: v._marks.filter( ( s ) => s.xray.visible ).length };
  } );
  const flip = async ( p ) => { await p.evaluate( () => document.getElementById( 'btn-outlines' ).click() ); await p.waitForTimeout( 200 ); };
  // the same moment with the switch on and off (and on again, once a page)
  const both = async ( p, what, { shot = null, again = false } = {} ) => {
    const on = await drawn( p ); await flip( p );
    const off = await drawn( p ); if ( shot ) await t.shot( shot, p );
    await flip( p );
    t.ok( on.black > 0 && on.ink && on.edge > 200, what + ': with outlines on, black lines and the blue edge', JSON.stringify( on ) );
    t.ok( off.black === 0 && ! off.ink, what + ': with outlines off no part has a black line', JSON.stringify( off ) );
    t.ok( off.marked === on.marked && off.edge > 200 && Math.abs( off.edge / on.edge - 1 ) < 0.02, what + ': and its blue edge is as it was (' + off.edge + ' points, ' + on.edge + ' before)', JSON.stringify( { on, off } ) );
    const back = again && await drawn( p );
    if ( back ) t.ok( back.black === on.black && back.ink && back.edge === on.edge, what + ': switched on again, the black lines are back', JSON.stringify( { on, back } ) );
  };
  const pick = async ( p, id ) => { await p.evaluate( ( id ) => window.skullApp.pickFromList( id ), id ); await still( p ); const l = await look( p ); t.ok( l.sel === id && l.line && l.rim && l.xray && l.hull, id + ' is picked and highlighted', JSON.stringify( l ) ); };
  return { look, ready, quick, still, drawn, flip, both, pick };
};
