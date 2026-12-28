import { fetchRetry } from './net.js';
import { rests } from './turns.js';

// Brief 64: a region made of other regions (content/registry.json "members"; the trunk view = the spine
// and the ribcage). It stores nothing of its own but a small ghost file: its models, parts tree, cards,
// facts, tips, questions, landmarks, landmark areas and spread are its members' files, read here and
// joined in the page. A file address of such a region is a list of its members' addresses.
//
// The join of two JSON values: objects key by key (a key in both is joined again), lists one after the
// other (an entry equal to one already there, or with the same "id", is not added twice: the shared views,
// palettes and the shared hip bone), and for
// anything else the first member's value.

function joinTwo( a, b ) {
  if ( Array.isArray( a ) && Array.isArray( b ) ) {
    // (the leg + pelvis view, 2026-12-17: two members share the right hip bone; an entry with an "id" that an
    // earlier member already has is that member's thing shown twice: the first member's one is kept)
    const key = ( x ) => ( x && typeof x === 'object' && typeof x.id === 'string' ? 'id:' + x.id : JSON.stringify( x ) );
    // (the region and layer picker, 2026-12-17: two members' tree headings with the same name are one heading,
    // its layers one under the other: the leg's "Đùi" bones and the thigh muscles under one "Đùi")
    const head = ( x ) => ( x && x.kind === 'region' && x.label && Array.isArray( x.children ) ? 'region:' + JSON.stringify( x.label ) : null );
    // (joint-surface cartilage, 2026-12-22: a second member of one layer lists its parts inside the first
    // member's groups, the cartilage of the knee's joint surfaces in the ligaments' "Khớp gối". A tree node that
    // carries "join": true is joined into the node of the same layer, or the group with the same id, that an
    // earlier member has under the same heading: its children come first (the textbook names a joint's surfaces
    // before what holds it together), the earlier member's own order is kept. Where there is no such node it
    // is added: after the marked node it follows in its own list where that one was joined, else at the end. A tree
    // without the mark is joined as before.)
    const spot = ( x ) => ( x && Array.isArray( x.children ) ? ( x.kind === 'layer' && typeof x.layer === 'string' ? 'layer:' + x.layer
      : x.kind === 'group' && typeof x.id === 'string' ? 'group:' + x.id : null ) : null );
    const marked = ( x ) => ( x && x.join === true ? spot( x ) : null );
    const seen = new Set( a.map( key ) );
    const out = a.slice();
    let last = - 1;                 // where the marked node before this one is
    for ( const x of b ) {
      // (a marked node that came before the one it belongs to: the ribs' joints under "Thoracic cage" from the spine's
      // cartilage, then from the ribcage's ligaments. The second takes the first one's place, with its entries first)
      const s = marked( x ) ? null : spot( x ), held = s ? out.findIndex( ( y ) => marked( y ) === s ) : - 1;
      if ( held >= 0 ) { out[ held ] = { ...x, children: joinTwo( out[ held ].children, x.children ) }; continue; }
      // (2026-12-22) the same layer of one heading in two members is one layer, its groups one after the other: the
      // outer ear's cartilage and the middle ear's bones under one "Tai" (two layers of one kind are no valid tree)
      const same = x && x.kind === 'layer' && x.join !== true ? out.findIndex( ( y ) => y && y.kind === 'layer' && y.layer === x.layer ) : - 1;
      if ( same >= 0 ) { out[ same ] = { ...out[ same ], children: joinTwo( out[ same ].children, x.children ) }; continue; }
      const h = head( x ), at = h ? out.findIndex( ( y ) => head( y ) === h ) : - 1;
      if ( at >= 0 ) { out[ at ] = { ...out[ at ], children: joinTwo( out[ at ].children, x.children ) }; continue; }
      const m = marked( x ), mt = m ? out.findIndex( ( y ) => spot( y ) === m ) : - 1;
      if ( mt >= 0 ) {
        const mine = x.children.filter( ( c ) => ! marked( c ) ), theirs = out[ mt ].children;
        // (its own entries first, then the earlier member's; its marked groups are joined into theirs, or follow)
        const first = mine.filter( ( c ) => ! theirs.some( ( y ) => key( y ) === key( c ) ) );
        out[ mt ] = { ...out[ mt ], children: joinTwo( [ ...first, ...theirs ], x.children.filter( marked ) ) };
        last = mt;
        continue;
      }
      const k = key( x ); if ( seen.has( k ) ) continue;
      seen.add( k );
      if ( m && last >= 0 ) out.splice( ++ last, 0, x ); else out.push( x );
    }
    return out;
  }
  if ( a && b && typeof a === 'object' && typeof b === 'object' && ! Array.isArray( a ) && ! Array.isArray( b ) ) {
    const out = { ...a };
    for ( const k of Object.keys( b ) ) out[ k ] = k in a ? joinTwo( a[ k ], b[ k ] ) : b[ k ];
    return out;
  }
  return a;
}

export function joinJson( list ) {
  const xs = list.filter( ( x ) => x != null );
  return xs.length ? xs.reduce( joinTwo ) : null;
}

// the same with a pause whenever it has taken 7 ms (the landmark areas of the whole body: 45 ms in one go). Not one after
// every member: while a page opens each pause waits for the model's first pictures, and the parts list waits for this
export async function joinSoon( list ) {
  const rest = rests( 7 );
  let out = null;
  for ( const x of list ) {
    if ( x == null ) continue;
    if ( out === null ) { out = x; continue; }
    await rest();
    out = joinTwo( out, x );
  }
  return out;
}

export const isJoined = ( url ) => Array.isArray( url );

// The files of one address or of a list of them, each as it stands (it fails when any of them cannot be read: a part of a
// region is never shown as if it were the whole). init: fetch options.
export async function readFiles( url, init = { cache: 'no-cache' } ) {
  return Promise.all( allUrls( url ).map( async ( u ) => {
    const r = await fetchRetry( u, init );
    if ( ! r.ok ) throw new Error( u + ': HTTP ' + r.status );
    return r.json();
  } ) );
}

// One JSON file, or the join of a list of them
export async function readJson( url, init ) {
  if ( ! url ) return null;
  const files = await readFiles( url, init );
  return isJoined( url ) ? joinSoon( files ) : files[ 0 ];
}

// (2026-12-28) A parts list may differ by language where the textbooks divide the body differently: the duodenum stands
// with the pancreas in the Vietnamese book, with the small intestine in the English ones. A heading of a list's file
// (content/<pack>/tree.json), or a part written as { "part": id }, may carry "langs": [ "vi" ] or [ "en" ]: it stands in the
// list of that language alone. No "langs": in both. A part, or a heading with one id (its notes and its open or closed state
// hang on the id, so both lists share them), may stand twice in a file where the two places have no language in common.
//
// treeIn: the list of one language. The other language's rows are out, and so is a heading that is left with none. It comes
// before several files are joined (the join goes by id) and before anything reads the list.
export const hasLangs = ( n ) => !! n && typeof n === 'object' && ( !! n.langs || ( n.children || n.nodes || [] ).some( hasLangs ) );

export function treeIn( tree, lang ) {
  if ( ! hasLangs( tree ) ) return tree;
  const one = ( n ) => {
    if ( ! n || typeof n !== 'object' ) return n;
    if ( n.langs && ! n.langs.includes( lang ) ) return null;
    if ( ! Array.isArray( n.children ) ) return n;
    const children = n.children.map( one ).filter( ( c ) => c !== null );
    return children.length ? { ...n, children } : null;
  };
  return { ...tree, nodes: tree.nodes.map( one ).filter( ( n ) => n !== null ) };
}

// The list of a view in one language, from its files (readFiles)
export const listIn = ( files, lang ) => joinJson( files.map( ( f ) => treeIn( f, lang ) ) );

// The headings of a file that the list of this language does not have, from the top down
export function otherHeadings( tree, lang ) {
  if ( ! hasLangs( tree ) ) return [];
  const all = ( l ) => {
    const out = [], walk = ( n ) => { if ( Array.isArray( n?.children ) ) { if ( n.kind !== 'layer' ) out.push( n ); n.children.forEach( walk ); } };
    treeIn( tree, l ).nodes.forEach( walk );
    return out;
  };
  const here = new Set( all( lang ).map( ( n ) => n.id ) );
  return all( lang === 'vi' ? 'en' : 'vi' ).filter( ( n ) => ! here.has( n.id ) );
}

// the file beside each address of a list (a landmark file's areas)
export const besideAll = ( url, name ) => ( Array.isArray( url ) ? url.map( ( u ) => u.replace( /[^/]+$/, name ) ) : url.replace( /[^/]+$/, name ) );

// The members' descriptions for "Spread apart" (js/spread.js) as one. members: [ { id, layerOf } ] (the
// sections of the list, in its order). Lists (groups, ways out, units, views) join as above. What a region says
// of itself alone, how far things go around its parts (rules), its mirror plane and the side where its mirror
// image is drawn, stays with it: homes: [ { members: [ id, ... ], rules, side, midline } ], a layer (the arm's
// muscles) with the region it belongs to when that is in the view.
export function joinSpread( list, members ) {
  const out = joinJson( list );
  if ( ! out ) return null;
  const ids = members.map( ( m ) => m.id ), homes = new Map();
  members.forEach( ( m, i ) => {
    const of = m.layerOf || [], id = of.find( ( x ) => ids.includes( x ) ) || of[ 0 ] || m.id, d = list[ i ] || {};
    const h = homes.get( id ) || { members: [], rules: {}, side: null, midline: null };
    h.members.push( m.id );
    h.rules = { ...d.rules, ...h.rules };
    h.side = h.side || d.side || null;
    h.midline = h.midline || ( d.midline && d.midline.axis ? d.midline : null );
    homes.set( id, h );
  } );
  delete out.side;
  out.homes = [ ...homes.values() ];
  return out;
}

export async function readSpread( section ) {
  const url = section.spreadUrl;
  if ( ! Array.isArray( url ) ) return readJson( url );
  return joinSpread( await Promise.all( url.map( ( u ) => readJson( u ) ) ), section.members );
}

// every address in a value that may be a list (the prefetch)
export const allUrls = ( url ) => ( Array.isArray( url ) ? url : url ? [ url ] : [] );

// The joined models file list (manifest.json) of a region with members: its members' parts one after
// the other, each level a list of its members' files (the viewer loads them all and takes every part),
// the bounds of them all, and the region's own ghost (the neighbours of the whole, not of each member).
export function joinManifests( section, list ) {
  if ( section.playBones ) return withPlayParts( section, list );
  // (a copy: with one member the join is that member's own object, whose levels are read below)
  const m = { ...joinJson( list ) };
  m.section = section.id;
  m.levels = {};
  for ( const name of Object.keys( list[ 0 ].levels || {} ) ) {
    const ls = list.map( ( x ) => x.levels?.[ name ] );
    if ( ls.some( ( l ) => ! l ) ) continue;
    const sum = ( key ) => ls.reduce( ( s, l ) => s + ( l[ key ] || 0 ), 0 );
    // (a part two members share is drawn once: its triangles count once)
    const twice = list.slice( 1 ).flatMap( ( x, i ) => ( x.parts || [] ).filter( ( p ) => list.slice( 0, i + 1 ).some( ( y ) => ( y.parts || [] ).some( ( q ) => q.id === p.id ) ) ) );
    const extra = twice.reduce( ( s, p ) => s + ( p.triangles?.[ name ] || 0 ), 0 );
    m.levels[ name ] = { file: ls[ 0 ].file, files: ls.map( ( l ) => l.file ), triangles: sum( 'triangles' ) - extra, vertices: sum( 'vertices' ), bytes: sum( 'bytes' ), bbox: box( ls.map( ( l ) => l.bbox ) ) };
  }
  // (the hidden models a Play needs, js/sections.js auxMembers, come after the members: not in the bounds)
  const all = [ ...section.members, ...( section.auxMembers || [] ) ], n = section.members.length;
  m.bbox = box( list.slice( 0, n ).map( ( x ) => x.bbox ) );
  m.members = list.map( ( x, i ) => ( { id: all[ i ].id, parts: ( x.parts || [] ).map( ( p ) => p.id ), ...( i >= n ? { aux: true } : {} ) } ) );
  // (their parts are not the view's parts: kept apart, so no list, count, note or check of the view sees them)
  if ( n < list.length ) {
    const base = new Set( list.slice( 0, n ).flatMap( ( x ) => ( x.parts || [] ).map( ( p ) => p.id ) ) );
    m.auxParts = ( m.parts || [] ).filter( ( p ) => ! base.has( p.id ) );
    m.parts = ( m.parts || [] ).filter( ( p ) => base.has( p.id ) );
  }
  // (2026-12-22) the left arm's bones, for the Plays of the back's left muscles: only the right arm is modelled, so each
  // is the mirror image of the right one (its geometry: js/viewer.js mirrorGeometry), hidden like the ones above
  const known = new Set( [ ...( m.parts || [] ), ...( m.auxParts || [] ) ].map( ( p ) => p.id ) ), left = [];
  for ( const id of section.auxMirror || [] ) for ( const p of list[ all.findIndex( ( s ) => s.id === id ) ]?.parts || [] ) {
    const twin = p.id.replace( /_r$/, '_l' );
    if ( twin === p.id || known.has( twin ) || ( p.class !== 'bone' && p.layer !== 'bone' ) ) continue;
    left.push( { ...p, id: twin, mirror_of: p.id, side: 'L', center: [ - p.center[ 0 ], p.center[ 1 ], p.center[ 2 ] ],
      bbox: { min: [ - p.bbox.max[ 0 ], p.bbox.min[ 1 ], p.bbox.min[ 2 ] ], max: [ - p.bbox.min[ 0 ], p.bbox.max[ 1 ], p.bbox.max[ 2 ] ] } } );
  }
  if ( left.length ) {
    m.auxParts = [ ...( m.auxParts || [] ), ...left ];
    m.members.push( { id: 'left_twins', parts: left.map( ( p ) => p.id ), aux: true } );
  }
  if ( section.ghostModel ) m.ghost = { ...section.ghostModel };
  else delete m.ghost;
  return m;
}

// (2026-12-22) a view of muscles without the bones layer (js/sections.js playBones): its list is made from its own members
// alone, so the view is what it is without those bones; the bones' files come along with each level, and their parts stand
// apart, for the Play's reckoning only (js/muscle_motion.js): playParts: [ { def, aux: a bone of a region around } ], the same
// bones as with the bones layer on
function withPlayParts( section, list ) {
  const n = section.members.length, m = joinManifests( { ...section, playBones: null, auxMembers: null, auxMirror: null }, list.slice( 0, n ) );
  const aux = section.auxMembers || [], own = aux.filter( ( s ) => section.playBones.includes( s.id ) );   // (they come first)
  if ( ! own.length ) return m;   // (none of them could be had: a Play then moves what is in the view)
  const bones = joinManifests( { id: section.id, members: own, auxMembers: aux.slice( own.length ), auxMirror: section.auxMirror }, list.slice( n ) );
  const mine = new Set( m.parts.map( ( p ) => p.id ) );
  m.playMembers = bones.members;   // (whose files come after the members' own)
  m.playParts = [ ...bones.parts.map( ( def ) => ( { def, aux: false } ) ), ...( bones.auxParts || [] ).map( ( def ) => ( { def, aux: true } ) ) ].filter( ( p ) => ! mine.has( p.def.id ) );
  for ( const [ name, level ] of Object.entries( m.levels ) ) {
    const more = bones.levels[ name ];
    if ( more ) m.levels[ name ] = { ...level, files: [ ...level.files, ...more.files ], bytes: level.bytes + more.bytes };
  }
  return m;
}

function box( bs ) {
  const ok = bs.filter( ( b ) => b?.min && b?.max );
  if ( ! ok.length ) return undefined;
  return { min: [ 0, 1, 2 ].map( ( i ) => Math.min( ...ok.map( ( b ) => b.min[ i ] ) ) ), max: [ 0, 1, 2 ].map( ( i ) => Math.max( ...ok.map( ( b ) => b.max[ i ] ) ) ) };
}
