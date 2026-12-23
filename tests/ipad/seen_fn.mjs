// The page side of the iPad checks "seenasked" and "seenplace": how much of the thing a question asks about is marked on
// the screen, for every "which part is highlighted?" question of the view that is open. Small pictures are compared: what
// changes when the mark is taken off (or given another colour) is what she sees of it. Nothing on the screen changes.
//   places: false, the parts and the groups; true, the landmarks
//   layer:  only the parts of this layer, asked while the layer is switched off
//   now:    only the question she is at, as the app shows it
// Gives [ { item, px, share, under } ]: px, CSS px2 of the iPad's screen marked and in sight (the outline round a part
// too); share, how much of the part's own shape on the screen is marked (null for a landmark: all of its paint counts);
// under, how much of it lies under the review panel or a bar.
export const seenAsked = async ( { places = false, layer = null, now = false } ) => {
  const THREE = await import( 'three' );
  const app = window.skullApp, f = app.review, e = f.engine, v = app.viewer, lm = app.landmarks;
  for ( let i = 0; i < 200 && ! v.treesReady; i ++ ) await new Promise( ( r ) => setTimeout( r, 100 ) );
  if ( places ) for ( const level of [ 'full', 'medium', 'light' ] ) await lm.regions.loadLevel( level ).catch( () => {} );
  const c = v.canvas.getBoundingClientRect();
  // where something lies over the model: a finger there would reach that instead (a round of questions, the panel, the
  // bars), looked up once for each 2 x 2 px, the page stands still meanwhile
  const over = new Map();
  const under = ( x, y, S ) => {
    const X = Math.floor( ( x + .5 ) * S / 2 ), Y = Math.floor( ( y + .5 ) * S / 2 ), k = X + ',' + Y;
    if ( ! over.has( k ) ) { const e = document.elementFromPoint( c.left + ( X + .5 ) * 2, c.top + ( Y + .5 ) * 2 ); over.set( k, e !== v.canvas && e?.id !== 'view' ); }
    return over.get( k );
  };
  // a picture of the screen in which one point stands for S x S px. The small one does for nearly all; a part with fewer than
  // FEW points of its own in it (a nerve as thin as a hair) is measured again in one of the screen's own size
  const SMALL = places ? 2 : 4, FEW = 8, pictures = new Map();
  const picture = ( S ) => {
    if ( ! pictures.has( S ) ) {
      const W = Math.round( c.width / S ), H = Math.round( c.height / S );
      pictures.set( S, { S, W, H, target: new THREE.WebGLRenderTarget( W, H, { stencilBuffer: true, depthBuffer: true } ) } );
    }
    return pictures.get( S );
  };
  const frame = ( { W, H, target } ) => {
    const r = v.renderer, was = r.getRenderTarget(), colour = r.getClearColor( new THREE.Color() ), alpha = r.getClearAlpha(), b = new Uint8Array( W * H * 4 );
    r.setClearColor( 0x000000, 0 ); r.setRenderTarget( target ); r.clear( true, true, true );
    v.camera.updateMatrixWorld(); r.render( v.scene, v.camera );
    r.readRenderTargetPixels( target, 0, 0, W, H, b );
    r.setRenderTarget( was ); r.setClearColor( colour, alpha );
    return b;
  };
  // the small picture is linear light: compared as the eye sees it
  const eye = Float32Array.from( { length: 256 }, ( _, i ) => { const x = i / 255; return 255 * ( x <= 0.0031308 ? 12.92 * x : 1.055 * x ** ( 1 / 2.4 ) - 0.055 ); } );
  const differ = ( a, b, i ) => Math.max( Math.abs( eye[ a[ i ] ] - eye[ b[ i ] ] ), Math.abs( eye[ a[ i + 1 ] ] - eye[ b[ i + 1 ] ] ), Math.abs( eye[ a[ i + 2 ] ] - eye[ b[ i + 2 ] ] ) ) > 14;
  const measure = ( view, at = picture( SMALL ) ) => {
    const { S, W, H } = at, marked = frame( at );
    let plain, shape = null, markAgain = null;
    if ( places ) {
      const paint = lm.relationPaint, was = paint?.colours;
      if ( ! was ) return { item: view.item, px: 0, share: null, under: 0 };
      paint.colours = new Map( [ ...was.keys() ].map( ( id ) => [ id, '#1f5aff' ] ) ); lm.sync();
      plain = frame( at );
      paint.colours = was; lm.sync();
    } else {
      const own = new Set( view.mark.parts.map( ( p ) => v.parts.get( f.modelPart( p ) )?.mesh ).filter( Boolean ) ), hid = [];
      v.scene.traverse( ( o ) => { if ( ( o.isMesh || o.isLine || o.isPoints || o.isSprite ) && o.visible !== own.has( o ) ) { hid.push( [ o, o.visible ] ); o.visible = own.has( o ); } } );
      shape = frame( at );
      for ( const [ o, was ] of hid ) o.visible = was;
      const tints = v._tints, through = v._through;
      v.setTints( null );
      plain = frame( at );
      markAgain = () => tints && v.setTints( new Map( [ ...tints ].map( ( [ id, tone ] ) => [ id, '#' + tone.base.getHexString() ] ) ), { through } );
      if ( now ) markAgain();
    }
    // all: the points of the part's own shape (a landmark: of its paint); own: those marked; seen: every point marked, the
    // outline round the part too (a thin nerve is little else)
    let all = 0, own = 0, seen = 0, hidden = 0;
    for ( let k = 0, i = 0; k < W * H; k ++, i += 4 ) {
      const on = differ( marked, plain, i ), inside = shape ? shape[ i + 3 ] >= 128 : on;
      if ( ! on && ! inside ) continue;
      const off = under( k % W, H - 1 - Math.floor( k / W ), S );
      if ( inside ) { all ++; if ( off ) hidden ++; else if ( on ) own ++; }
      if ( on && ! off ) seen ++;
    }
    if ( shape && S > 1 && all < FEW ) { markAgain(); return measure( view, picture( 1 ) ); }
    return { item: view.item, px: seen * S * S, share: shape ? ( all ? own / all : 0 ) : null, under: all ? hidden / all : 0 };
  };
  const dispose = () => { for ( const { target } of pictures.values() ) target.dispose(); };
  if ( now ) { const view = f.currentView(); const out = view?.mark ? [ measure( view ) ] : []; dispose(); return out; }
  const fly = v.flyTo, rows = [], done = new Set(), layerOf = ( id ) => v.parts.get( id )?.def.layer || 'bone';
  v.flyTo = ( to, ms, ...rest ) => fly.call( v, to, 0, ...rest );
  v.suspended = true;
  if ( layer ) v.setLayerOff( layer, true );
  try {
    const asked = [ ...e.q.values() ].filter( ( q ) => q.kind === 'name_it' && ! done.has( q.item ) && done.add( q.item ) ).map( ( q ) => e.view( q, {} ) )
      .filter( ( view ) => view?.mark && ( view.mark.type === 'landmark' ) === places && ( ! layer || view.mark.parts.some( ( p ) => layerOf( f.modelPart( p ) ) === layer ) ) );
    for ( const view of asked ) {
      f.model.endQuestion();
      f.mark( view );
      if ( places ) { f.flyToken = ( f.flyToken || 0 ) + 1; f.paint( view, { fly: true } ); }   // (the turn to the place, at once)
      rows.push( measure( view ) );
    }
  } finally {
    f.unmark(); f.model.endQuestion();
    if ( layer ) v.setLayerOff( layer, false );
    v.flyTo = fly; v.suspended = false; dispose();
  }
  return rows;
};

// Every other question about a whole part ("which bone does the sartorius insert on?", "how many roots has this
// tooth?"): how much of the part it names stands on the screen where no bar and no panel lies over it, asked one after
// another, so that each finds the view where the part before it was looked at. Gives [ { item, share } ], one a part.
//   after: every part, shown as the answers after a test and the dashboard's lists show it
export const seenNamed = async ( { after = false } = {} ) => {
  const THREE = await import( 'three' );
  const app = window.skullApp, f = app.review, e = f.engine, v = app.viewer, c = v.canvas.getBoundingClientRect(), p = new THREE.Vector3();
  const clear = ( x, y ) => { const e = document.elementFromPoint( x, y ); return e === v.canvas || e?.id === 'view'; };
  const fly = v.flyTo, rows = [], done = new Set();
  v.flyTo = ( to, ms, ...rest ) => fly.call( v, to, 0, ...rest );
  v.suspended = true;
  try {
    for ( const q of e.q.values() ) {
      const view = e.view( q, {} );
      if ( ! view?.mark || view.mark.type === 'landmark' || ( view.onModel && ! after ) || done.has( q.item ) ) continue;
      done.add( q.item );
      if ( after ) f.showItem( q.item ); else { f.unmark( true ); f.mark( view ); }
      v.camera.updateMatrixWorld();
      let all = 0, seen = 0;
      for ( const id of view.mark.parts.map( ( x ) => f.modelPart( x ) ).filter( Boolean ) ) {
        const mesh = v.parts.get( id ).mesh, at = mesh.geometry.getAttribute( 'position' );
        mesh.updateWorldMatrix( true, false );
        for ( let i = 0, step = Math.max( 1, Math.floor( at.count / 500 ) ); i < at.count; i += step ) {
          p.fromBufferAttribute( at, i ).applyMatrix4( mesh.matrixWorld ).project( v.camera );
          all ++; if ( mesh.visible && p.z < 1 && clear( c.left + ( p.x + 1 ) / 2 * c.width, c.top + ( 1 - p.y ) / 2 * c.height ) ) seen ++;
        }
      }
      rows.push( { item: q.item, share: all ? seen / all : 0 } );
    }
  } finally { f.unmark(); v.flyTo = fly; v.suspended = false; }
  return rows;
};

// Every landmark of these layers' parts opened from its card's list, as a tap on its row does it: how much of its paint
// stands in sight (px2 of the screen, by rays to its points) with everything of its own layer before it (the layers over
// that one go apart, which takes a while), and how much without. What is see-through beside the pick hides nothing.
//   lot, of: only every of-th landmark, from the lot-th on
//   rest: every rest-th of those once more when everything has come to rest, with all layers before it
// Gives [ { id, seen, alone, parts, rest } ]; parts, how many parts are left on the screen; rest: seen and measured so.
export const seenOpened = async ( { layers, lot = 0, of = 1, rest = 8 } ) => {
  const app = window.skullApp, v = app.viewer, lm = app.landmarks, wait = ( ms ) => new Promise( ( r ) => setTimeout( r, ms ) );
  for ( let i = 0; i < 600 && ! ( v.treesReady && lm.byId.size ); i ++ ) await wait( 100 );
  app.state.depth = 'all'; lm.sync();
  const ids = [ ...lm.byId ].filter( ( [ , entry ] ) => layers.includes( v.parts.get( entry.part )?.def.layer ) ).map( ( [ id ] ) => id ).filter( ( id, i ) => i % of === lot );
  const measure = ( id, all = false ) => {
    const part = lm.byId.get( id ).part, own = v.parts.get( part ).mesh, eye = v.camera.position.clone(), kind = v._spreadKind( part );
    const drawn = [ ...v.parts ].filter( ( [ other, q ] ) => q.mesh?.visible && ! q.away && ( all || v._spreadKind( other ) === kind ) ).map( ( [ , q ] ) => q.mesh );
    const px = ( meshes ) => Math.round( lm.pins._shows( id, eye, meshes, own ) || 0 );
    return { id, seen: px( drawn.filter( ( m ) => m !== own ) ), alone: px( [] ), parts: drawn.length, rest: all };
  };
  // (at rest: nothing moves or is being worked out for almost a second)
  const calm = async () => { for ( let k = 0, still = 0; k < 240 && still < 18; k ++ ) { await wait( 50 ); still = v.moving || v._planJob ? 0 : still + 1; } };
  const open = ( id ) => { v.showAll(); lm.select( id, { source: 'list', ms: 0 } ); }, rows = [];
  v.suspended = true;
  try { for ( const id of ids ) { open( id ); await wait( 0 ); rows.push( measure( id ) ); } } finally { v.suspended = false; }
  // (one that is covered as it opens is looked at again at rest too: the parts over it may have moved away)
  for ( const [ i, row ] of rows.entries() ) {
    if ( i % rest && row.seen >= row.alone / 2 ) continue;
    open( row.id ); await calm();
    rows[ i ] = measure( row.id, true );
  }
  v.showAll();
  return rows;
};
