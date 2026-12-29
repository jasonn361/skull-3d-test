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

// One JSON file, or the join of a list of them (null when any of them cannot be read: a part of a
// region is never shown as if it were the whole). init: fetch options.
export async function readJson( url, init = { cache: 'no-cache' } ) {
  if ( ! url ) return null;
  const one = async ( u ) => {
    const r = await fetchRetry( u, init );
    if ( ! r.ok ) throw new Error( u + ': HTTP ' + r.status );
    return r.json();
  };
  if ( ! Array.isArray( url ) ) return one( url );
  return joinSoon( await Promise.all( url.map( one ) ) );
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
  addTwins( section, m, list.slice( 0, n ) );
  // (2026-12-22) the left arm's bones, for the Plays of the trunk's left muscles: hidden like the ones above. Where the arm is in
  // the view itself, it has them already (addTwins), and they are the bones that those muscles need also while the opposite arm is off
  const known = new Set( [ ...( m.parts || [] ), ...( m.auxParts || [] ) ].map( ( p ) => p.id ) ), left = [];
  for ( let i = n; i < list.length; i ++ ) if ( oneSided( list[ i ] ) ) for ( const p of list[ i ].parts )
    if ( isBone( p ) && ! known.has( leftOf( p.id ) ) ) left.push( twinOf( p ) );
  if ( left.length ) {
    m.auxParts = [ ...( m.auxParts || [] ), ...left ];
    m.members.push( { id: LEFT_BONES, parts: left.map( ( p ) => p.id ), aux: true } );
  }
  for ( const id of section.auxMirror || [] ) for ( const p of m.parts ) if ( p.mirror_of && isBone( p ) && m.members[ all.findIndex( ( s ) => s.id === id ) ]?.parts.includes( p.id ) ) p.play_as = LEFT_BONES;
  if ( section.ghostModel ) m.ghost = { ...section.ghostModel };
  else delete m.ghost;
  return m;
}

// ---- the opposite arm and leg (person, 2026-12-28: "can we have the opposing limbs show now since the optimization is in
// place?"; before, one real limb and a faint mirror image). Arm and leg are modelled on the right side only. Their left ones
// are parts like any other: the same record under the left id (mirror_of names the right part), with the mirrored middle and
// bounds, in the same region and layer. No file is loaded for them: js/viewer.js mirrors the right part's shape
// (mirrorGeometry). They stand after all the other parts, in the order of their originals. One switch shows or hides them all
// (viewer.setBothSides). What is stored about a part (notes, progress, answers) is the right one's: homeId() below.

export const LEFT_BONES = 'left_twins';
// (these parts are modelled on the left as well, in another region: there they have notes of their own, so here too)
const OWN_LEFT = new Set( [ 'hip_bone_l' ] );
export const homeId = ( def, id = def?.id ) => ( def?.mirror_of && ! OWN_LEFT.has( id ) ? def.mirror_of : id );
const isRight = ( id ) => /_r$/.test( id ), leftOf = ( id ) => id.replace( /_r$/, '_l' );
const isBone = ( p ) => p.class === 'bone' || p.layer === 'bone';
// a region's list with right parts and no left ones: an arm or a leg, or one of their layers
const oneSided = ( x ) => { const ids = ( x?.parts || [] ).map( ( p ) => p.id ); return ids.some( isRight ) && ! ids.some( ( id ) => /_l$/.test( id ) ); };
// (the bones a sheet of cartilage lies on: names inside lists)
const toLeft = ( v ) => ( typeof v === 'string' ? leftOf( v ) : Array.isArray( v ) ? v.map( toLeft ) : v && typeof v === 'object' ? Object.fromEntries( Object.entries( v ).map( ( [ k, x ] ) => [ k, toLeft( x ) ] ) ) : v );
const mirrored = ( b ) => ( { min: [ - b.max[ 0 ], b.min[ 1 ], b.min[ 2 ] ], max: [ - b.min[ 0 ], b.max[ 1 ], b.max[ 2 ] ] } );
function twinOf( p ) {
  const out = { ...p, id: leftOf( p.id ), mirror_of: p.id, side: 'L', center: [ - p.center[ 0 ], p.center[ 1 ], p.center[ 2 ] ], bbox: mirrored( p.bbox ) };
  for ( const k of [ 'on', 'on_lines' ] ) if ( p[ k ] ) out[ k ] = toLeft( p[ k ] );
  return out;
}

// m: a finished models list; lists: those of its regions, in its order (one region opened alone: the list itself)
export function addTwins( section, m, lists = [ m ] ) {
  if ( section.cutOf || ! m?.parts ) return m;
  const had = new Set( m.parts.map( ( p ) => p.id ) ), more = [], sum = {};
  let bbox = m.bbox;
  lists.forEach( ( x, i ) => {
    if ( ! oneSided( x ) ) return;
    const ids = [];
    for ( const p of x.parts ) {
      const id = leftOf( p.id );
      if ( id === p.id || had.has( id ) ) continue;
      had.add( id );
      // (the leg's muscles bring the whole pelvis for their Plays, hidden: its own left hip bone is the leg's then)
      const own = m.auxParts?.find( ( q ) => q.id === id );
      if ( own ) m.auxParts = m.auxParts.filter( ( q ) => q !== own );
      const def = own ? { ...own, mirror_of: p.id, own: true, play_as: m.members?.find( ( q ) => q.aux && q.parts.includes( id ) )?.id } : twinOf( p );
      more.push( def ); ids.push( id );
      for ( const [ k, t ] of Object.entries( def.triangles || {} ) ) sum[ k ] = ( sum[ k ] || 0 ) + t;
      bbox = box( [ bbox, def.bbox ] );
    }
    if ( ids.length && m.members?.[ i ] ) m.members[ i ] = { ...m.members[ i ], parts: [ ...m.members[ i ].parts, ...ids ] };
  } );
  if ( ! more.length ) return m;
  m.parts = [ ...m.parts, ...more ];
  m.bboxBoth = bbox; // (bbox: without them, as the files have it)
  // (a level's "triangles" stay those of its files)
  for ( const [ k, level ] of Object.entries( m.levels || {} ) ) m.levels[ k ] = { ...level, twins: sum[ k ] || 0 };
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
