// The region and layer picker (person, 2026-12-17): the student ticks one or more regions and, apart from
// them, the layers to show (bones, muscles, later ligaments, nerves, vessels, organs). There is no fixed
// entry for every combination: a choice is
// - a registry entry when one is exactly that choice (a region on its own, the trunk view, the leg + pelvis
//   view, the leg with its muscles: their tuned trees, ghosts and checks are kept), else
// - a "mix" region made here from its members, as js/joined.js joins any region made of other regions.
//   Its id names the choice ("mix-pelvis-lower_limb--bone-muscle"), so an address or a saved section
//   opens it again; the index.html boot adds it to the registry before anything reads it.
// A layer's parts come from member regions (registry status "member") with "layer_of": the regions they
// belong to (the leg's muscles: lower_limb). Bones and teeth are one layer here ("bone").
// Notes stay safe: a part's notes are filed under its home region (js/sections.js homeOf), never under
// the view, so the same part in any choice shows the same notes.
// A classic script (no modules): the boot script in index.html runs it before the app.
( function ( W ) {
  'use strict';
  // cartilage (the larynx: member region larynx_cartilages) comes with the bones; it has no switch of its own
  var HARD = { bone: 1, tooth: 1, cartilage: 1 };
  // the layers in the picker's order (content/layers.json ids). Teeth are not a layer (person, 2026-12-18): they
  // come with the bones, as the skull's own group "Răng"; an old choice or address naming "tooth" reads as "bone"
  var LAYERS = [ 'bone', 'muscle', 'ligament', 'nerve', 'vessel', 'organ' ];

  function regions( reg ) { return ( reg && reg.regions ) || []; }
  function byId( reg, id ) { var rs = regions( reg ); for ( var i = 0; i < rs.length; i ++ ) if ( rs[ i ].id === id ) return rs[ i ]; return null; }
  function isBase( r ) { return !! r && r.status === 'ready' && ! ( r.members && r.members.length ) && ! r.mix; }
  // a region shown only on its own (the inside of bone: its layers are tissues, not body parts)
  function alone( r ) { return !! r && ( r.group === 'tissue' || !! r.cut_of ); }
  // The order of the regions in a mix id and its members: the registry's "mix_order" (the order the
  // regions had when mix ids were first made, 2026-12-19), then any later region in the registry's order.
  // The registry's own order is the one shown, head to toe; a mix id must not change with it, or old
  // links, the last place opened and notes made in a mix would no longer find their view.
  function order( reg, ids ) {
    var out = [], rs = regions( reg ), fixed = ( reg && reg.mix_order ) || [], i;
    for ( i = 0; i < fixed.length; i ++ ) if ( ids.indexOf( fixed[ i ] ) >= 0 && out.indexOf( fixed[ i ] ) < 0 && byId( reg, fixed[ i ] ) ) out.push( fixed[ i ] );
    for ( i = 0; i < rs.length; i ++ ) if ( ids.indexOf( rs[ i ].id ) >= 0 && out.indexOf( rs[ i ].id ) < 0 ) out.push( rs[ i ].id );
    return out;
  }
  // the same regions in the order they are shown (head to toe: the registry's order)
  function shown( reg, ids ) {
    var out = [], rs = regions( reg ), i;
    for ( i = 0; i < rs.length; i ++ ) if ( ids.indexOf( rs[ i ].id ) >= 0 && out.indexOf( rs[ i ].id ) < 0 ) out.push( rs[ i ].id );
    return out;
  }
  function layersOrder( ls ) {
    var out = [], i;
    for ( i = 0; i < LAYERS.length; i ++ ) if ( ls.indexOf( LAYERS[ i ] ) >= 0 ) out.push( LAYERS[ i ] );
    return out;
  }
  // the member regions that hold layer for the region id
  function layerRegions( reg, id, layer ) {
    var out = [], rs = regions( reg ), i, r;
    for ( i = 0; i < rs.length; i ++ ) {
      r = rs[ i ];
      if ( r.status !== 'member' || ! r.layer_of || r.layer_of.indexOf( id ) < 0 ) continue;
      if ( ( r.layers || [] ).indexOf( layer ) >= 0 ) out.push( r.id );
    }
    return out;
  }
  // the layers a region has (bone always; a soft layer when a member region holds it)
  function layersOf( reg, id ) {
    var out = [ 'bone' ], i, r = byId( reg, id );
    for ( i = 1; i < LAYERS.length; i ++ ) if ( layerRegions( reg, id, LAYERS[ i ] ).length ) out.push( LAYERS[ i ] ); // (after "bone")
    return out;
  }
  // the regions to join for a choice: the bones of the regions ticked (when bones are on) and the member
  // regions of each other layer that is on
  function membersOf( reg, ids, layers ) {
    var out = [], i, j, k, m;
    ids = order( reg, ids );
    // (bones and teeth are in the same models: either one brings them; the other is turned off in the page)
    for ( i = 0; i < ids.length; i ++ ) {
      if ( layers.indexOf( 'bone' ) < 0 ) continue;
      out.push( ids[ i ] );
      // (and the bones a region keeps in a model of their own: the ear bones, member region ear_bones of the skull)
      // in the registry's order, which is the parts list's: the outer ear's cartilage before the middle ear's bones
      m = shown( reg, layerRegions( reg, ids[ i ], 'bone' ).concat( layerRegions( reg, ids[ i ], 'cartilage' ) ) );
      for ( k = 0; k < m.length; k ++ ) if ( out.indexOf( m[ k ] ) < 0 ) out.push( m[ k ] );
    }
    for ( j = 0; j < layers.length; j ++ ) {
      if ( HARD[ layers[ j ] ] ) continue;
      for ( i = 0; i < ids.length; i ++ ) {
        m = layerRegions( reg, ids[ i ], layers[ j ] );
        for ( k = 0; k < m.length; k ++ ) if ( out.indexOf( m[ k ] ) < 0 ) out.push( m[ k ] );
      }
    }
    // (a layer that moves the bones of another region, registry "bones_with", brings them as hidden models:
    // js/sections.js joinedSection; the choice itself, its id and name, stay as picked)
    return out;
  }
  function sameSet( a, b ) {
    if ( a.length !== b.length ) return false;
    for ( var i = 0; i < a.length; i ++ ) if ( b.indexOf( a[ i ] ) < 0 ) return false;
    return true;
  }
  function mixId( ids, layers ) { return 'mix-' + ids.join( '-' ) + '--' + layers.join( '-' ); }
  // a mix id back to its choice, or null
  function parse( id ) {
    if ( typeof id !== 'string' || id.indexOf( 'mix-' ) !== 0 ) return null;
    var body = id.slice( 4 ), at = body.indexOf( '--' );
    if ( at < 1 ) return null;
    var ids = body.slice( 0, at ).split( '-' ).filter( Boolean ), layers = body.slice( at + 2 ).split( '-' ).filter( Boolean );
    return ids.length && layers.length ? { regions: ids, layers: layers } : null;
  }

  // The section for a choice: a registry entry's id, or a mix id (null: nothing to show)
  function resolve( reg, ids, layers ) {
    ids = order( reg, ( ids || [] ).filter( function ( id ) { return isBase( byId( reg, id ) ); } ) );
    if ( ! ids.length ) return null;
    // a region shown alone wins over the rest
    for ( var a = 0; a < ids.length; a ++ ) if ( alone( byId( reg, ids[ a ] ) ) ) return ids[ a ];
    // only the layers that some region ticked has (a coming layer changes nothing yet)
    var have = {}, i, j, ls;
    layers = ( layers || [] ).map( function ( l ) { return l === 'tooth' ? 'bone' : l; } );
    for ( i = 0; i < ids.length; i ++ ) { ls = layersOf( reg, ids[ i ] ); for ( j = 0; j < ls.length; j ++ ) have[ ls[ j ] ] = 1; }
    layers = layersOrder( ( layers || [] ).filter( function ( l ) { return have[ l ]; } ) );
    if ( ! layers.length ) layers = [ 'bone' ];
    var members = membersOf( reg, ids, layers );
    if ( ! members.length ) return null;
    // a region on its own with its bones
    if ( members.length === 1 && isBase( byId( reg, members[ 0 ] ) ) ) return members[ 0 ];
    // a ready entry made of exactly these regions
    var rs = regions( reg );
    for ( i = 0; i < rs.length; i ++ ) if ( rs[ i ].status === 'ready' && ! rs[ i ].mix && rs[ i ].members && sameSet( rs[ i ].members, members ) ) return rs[ i ].id;
    // (one name per set of models: the teeth come with the bones, so they are not in the name)
    var named = layers.filter( function ( l ) { return l !== 'tooth'; } );
    if ( named.indexOf( 'bone' ) < 0 && layers.indexOf( 'tooth' ) >= 0 ) named.unshift( 'bone' );
    return mixId( ids, named );
  }

  // The choice a section stands for: { regions, layers }
  function selectionOf( reg, id ) {
    var p = parse( id );
    if ( p ) return { regions: p.regions, layers: layersOrder( p.layers.map( function ( l ) { return l === 'tooth' ? 'bone' : l; } ) ) };
    var r = byId( reg, id );
    if ( ! r ) return { regions: [], layers: [ 'bone' ] };
    if ( ! r.members ) return { regions: [ id ], layers: layersOf( reg, id ).filter( function ( l ) { return HARD[ l ]; } ) };
    var ids = [], layers = [], i, j, m;
    for ( i = 0; i < r.members.length; i ++ ) {
      m = byId( reg, r.members[ i ] );
      if ( isBase( m ) ) { ids.push( m.id ); for ( j = 0; j < ( m.layers || [ 'bone' ] ).length; j ++ ) if ( HARD[ m.layers[ j ] ] && layers.indexOf( m.layers[ j ] ) < 0 ) layers.push( m.layers[ j ] ); }
      else if ( m ) {
        for ( j = 0; j < ( m.layer_of || [] ).length; j ++ ) if ( ids.indexOf( m.layer_of[ j ] ) < 0 && isBase( byId( reg, m.layer_of[ j ] ) ) ) ids.push( m.layer_of[ j ] );
        for ( j = 0; j < ( m.layers || [] ).length; j ++ ) if ( layers.indexOf( m.layers[ j ] ) < 0 ) layers.push( m.layers[ j ] );
      }
    }
    return { regions: order( reg, ids ), layers: layersOrder( layers ) };
  }

  // The name of a choice (person, 2026-12-28: "find a different naming convention", the regions and layers joined with
  // "+" were far too long): one region or layer keeps its name, several are counted, all of them are "Whole body" and
  // "all layers": "Upper limb · muscles", "3 regions · 4 layers", "Whole body · all layers". The bones alone are not named.
  // Which ones they are stands in the picker (its ticks), in listOf() for a screen reader, and on the layers' buttons.
  function lowerFirst( s ) { return s ? s.charAt( 0 ).toLowerCase() + s.slice( 1 ) : s; }
  function both( make ) { return { vi: make( 'vi' ), en: make( 'en' ) }; }
  // the regions of a choice: what stands on the button over the parts list, whose layers are buttons right under it
  function titleOf( reg, ids ) {
    var on = shown( reg, ids ), every = regions( reg ).filter( function ( r ) { return isBase( r ) && ! alone( r ); } );
    if ( on.length === 1 ) return both( function ( l ) { return byId( reg, on[ 0 ] ).label[ l ]; } );
    if ( on.length === every.length ) return { vi: 'Toàn thân', en: 'Whole body' };
    return { vi: on.length + ' vùng', en: on.length + ' regions' };
  }
  // the layers of a choice (null: the bones alone, unless they are asked for too)
  function layersTitle( reg, ids, layers, bones ) {
    var on = layersOrder( layers ), have = [];
    ids.forEach( function ( id ) { layersOf( reg, id ).forEach( function ( l ) { if ( have.indexOf( l ) < 0 ) have.push( l ); } ); } );
    if ( on.length < 2 ) return on[ 0 ] && ( on[ 0 ] !== 'bone' || bones ) ? both( function ( l ) { return lowerFirst( LAYER_NAMES[ on[ 0 ] ][ l ] ); } ) : null;
    if ( on.length === have.length ) return { vi: 'mọi lớp', en: 'all layers' };
    return { vi: on.length + ' lớp', en: on.length + ' layers' };
  }
  // both in one line; bones: the bones alone are named as well (the line at the foot of the picker)
  function nameOf( reg, ids, layers, bones ) {
    var where = titleOf( reg, ids ), what = layersTitle( reg, ids, layers, bones );
    return both( function ( l ) { return where[ l ] + ( what ? ' · ' + what[ l ] : '' ); } );
  }
  // every region of a choice by name, head to toe: "xương đầu mặt, cột sống, lồng ngực"
  function listOf( reg, ids ) {
    return both( function ( l ) { return shown( reg, ids ).map( function ( id ) { return lowerFirst( byId( reg, id ).label[ l ] ); } ).join( ', ' ); } );
  }

  // The registry entry of a mix id (null when the id names no choice that can be shown). Everything is taken
  // from its members and from the entries already made for part of it: the trees that show a shared bone once
  // (the leg + pelvis view's), the ghost of the same bones, the muscles' actions.
  var LAYER_NAMES = { bone: { vi: 'Xương', en: 'Bones' }, muscle: { vi: 'Cơ', en: 'Muscles' }, ligament: { vi: 'Dây chằng', en: 'Ligaments' }, nerve: { vi: 'Thần kinh', en: 'Nerves' }, vessel: { vi: 'Mạch máu', en: 'Vessels' }, organ: { vi: 'Tạng và tuyến', en: 'Organs and glands' } };
  function synth( reg, id ) {
    var p = parse( id );
    if ( ! p ) return null;
    if ( resolve( reg, p.regions, p.layers ) !== id ) return null; // not the one name of a choice
    var ids = order( reg, p.regions ), layers = p.layers, members = membersOf( reg, ids, layers );
    var first = byId( reg, ids[ 0 ] ), rs = regions( reg ), i, j, r, m;
    var region = { id: id, mix: true, status: 'ready', label: nameOf( reg, ids, layers ), title: titleOf( reg, ids ), group: first.group,
      members: members, layers: layers, features: [ 'landmarks', 'review' ], cases: [ 'landmarks', 'relations', 'review' ] };
    // the view and the review: the first region's, the review's skips of them all
    if ( first.view ) { region.view = {}; for ( var k in first.view ) if ( k !== 'framingCases' ) region.view[ k ] = first.view[ k ]; }
    var kinds = [], skips = [];
    for ( i = 0; i < ids.length; i ++ ) {
      r = byId( reg, ids[ i ] );
      if ( ! r || ! r.review ) continue;
      for ( j = 0; j < ( r.review.skip_kinds || [] ).length; j ++ ) if ( kinds.indexOf( r.review.skip_kinds[ j ] ) < 0 ) kinds.push( r.review.skip_kinds[ j ] );
      for ( j = 0; j < ( r.review.skip_ids || [] ).length; j ++ ) if ( skips.indexOf( r.review.skip_ids[ j ] ) < 0 ) skips.push( r.review.skip_ids[ j ] );
    }
    region.review = { skip_kinds: kinds, skip_ids: skips };
    // the trees: an entry's own tree stands for its members (largest first); the rest come from the members. In the
    // parts list a layer's regions stand head to toe, as everywhere (person, 2026-12-19). (2026-12-22: the entries' own
    // trees stood before all the others: with the leg + pelvis view's before the spine's, whose sacrum they share, the
    // whole body's list was refused and had no headings, js/tree.js)
    var left = members.slice(), trees = [], made = rs.filter( function ( e ) { return e.status === 'ready' && ! e.mix && e.tree && e.members; } )
      .sort( function ( a, b ) { return b.members.length - a.members.length; } );
    var toe = shown( reg, ids ), put = function ( file, member ) {
      var m = byId( reg, member ), l = ( m && m.layers && m.layers[ 0 ] ) || 'bone';
      var home = isBase( m ) ? [ member ] : ( m && m.layer_of ) || [], at = toe.length, k;
      for ( k = toe.length - 1; k >= 0; k -- ) if ( home.indexOf( toe[ k ] ) >= 0 ) at = k;
      trees.push( { file: file, at: [ HARD[ l ] ? 0 : LAYERS.indexOf( l ), at, members.indexOf( member ) ] } );
    };
    for ( i = 0; i < made.length; i ++ ) {
      if ( ! made[ i ].members.every( function ( x ) { return left.indexOf( x ) >= 0; } ) ) continue;
      put( made[ i ].tree, made[ i ].members[ 0 ] );
      left = left.filter( function ( x ) { return made[ i ].members.indexOf( x ) < 0; } );
    }
    for ( i = 0; i < left.length; i ++ ) { m = byId( reg, left[ i ] ); put( ( m && m.tree ) || 'content/' + left[ i ] + '/tree.json', left[ i ] ); }
    trees.sort( function ( a, b ) { return a.at[ 0 ] - b.at[ 0 ] || a.at[ 1 ] - b.at[ 1 ] || a.at[ 2 ] - b.at[ 2 ]; } );
    region.tree = trees.length === 1 ? trees[ 0 ].file : trees.map( function ( x ) { return x.file; } );
    // the ghost: the one made for the same bones (a view's), else the region's own mirror
    var bones = members.filter( function ( x ) { return isBase( byId( reg, x ) ); } );
    for ( i = 0; i < rs.length; i ++ ) {
      r = rs[ i ];
      if ( r.mix || ! r.ghost_model || ! r.members ) continue;
      if ( sameSet( r.members.filter( function ( x ) { return isBase( byId( reg, x ) ); } ), bones ) ) { region.ghost_model = r.ghost_model; break; }
    }
    if ( ! region.ghost_model && bones.length === 1 && byId( reg, bones[ 0 ] ).ghost === true ) region.ghost_model = { file: 'models/' + bones[ 0 ] + '/' + bones[ 0 ] + '_ghost.glb' };
    // the muscles' actions (played on a muscle's card)
    // (2026-12-18: every member's file; js/motion_ui.js merges them)
    var mot = [];
    for ( i = 0; i < members.length; i ++ ) { m = byId( reg, members[ i ] ); if ( m && m.motions && mot.indexOf( m.motions ) < 0 ) mot.push( m.motions ); }
    if ( mot.length ) region.motions = mot.length === 1 ? mot[ 0 ] : mot;
    // (2026-12-22) muscles without the bones layer: what that layer would have brought (the bones, the voice box's cartilages),
    // for their Plays (js/sections.js)
    if ( mot.length && ! bones.length ) region.play_bones = membersOf( reg, ids, [ 'bone' ] );
    return region;
  }

  // the one name of the choice an id stands for (2026-12-19): a layer can move to the region the textbook
  // teaches it with (the larynx and the neck muscles from the spine to the skull), so an old address or a
  // saved section naming the old choice opens what that choice is now; any other id is returned as it is
  function canon( reg, id ) {
    if ( typeof id !== 'string' || ! id || byId( reg, id ) ) return id;
    var p = parse( id );
    if ( ! p || synth( reg, id ) ) return id;
    return resolve( reg, p.regions, p.layers ) || id;
  }

  // add the mix region of id to the registry (once); true when the registry has it
  function ensure( reg, id ) {
    if ( ! id || byId( reg, id ) ) return !! byId( reg, id );
    var r = synth( reg, id );
    if ( ! r ) return false;
    reg.regions.push( r );
    return true;
  }

  W.SkullMix = { LAYERS: LAYERS, canon: canon, resolve: resolve, selectionOf: selectionOf, layersOf: layersOf, membersOf: membersOf, synth: synth, ensure: ensure, parse: parse, isBase: isBase, alone: alone, shown: shown, nameOf: nameOf, listOf: listOf };
} )( typeof window !== 'undefined' ? window : globalThis );
