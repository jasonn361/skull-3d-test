// A "label the diagram" page of several parts (owner's ask, 2026-12-15: "allow multiple parts like
// what if i want to label the diagram for the entire foot", and "group labels can include landmarks
// (core, all) or no landmarks and just part name").
//
// The chooser (openLabelChooser) opens from the "Điền chú thích" row of a part's "+ Trang" menu. It
// offers, narrowest first: this part, each group and region of the parts tree above it, the region's
// whole-structure sets (COMBOS: the whole foot is the ankle and the foot), the whole section, and
// "Chọn nhiều phần…" (a list of the tree with boxes). Then what the lines ask: the parts' names only,
// the core landmarks or all landmarks (with landmarks, the names come first).
//
// The page (planGroup / paintGroup) draws the chosen parts together, alone, off screen, from angles
// chosen so every name or landmark shows, as the one-part label page does (note_page.js figPlan,
// figLayout); its format is bg.label v: 3 = v 2 plus group { key, names, parts, depth }, names (pin id
// -> { vi, en } for the name pins) and figs[].parts (the parts drawn in that figure). A name pin's id
// is 'p:<part id>' (a part, or a left and right pair of one name) or 'g:<group id>' (a numbered row,
// such as the metatarsals, inside a larger choice). A landmark too small to show in the whole group
// gets a figure of its own part alone (the inset then shows where that part is).
import * as THREE from 'three';
import { t, fill, nameOf, getLang } from './i18n.js';
import { shared } from './cel-material.js';
import { takeStill, canTakeStill } from './still.js';
import { labelKit, labelColour, el, button } from './note_page.js';

const DEG = Math.PI / 180;
// the region's sets of several tree regions that make one structure students label as one
const COMBOS = {
  lower_limb: [ { id: 'foot_whole', regions: [ 'ankle', 'foot' ], names: { vi: 'Cả bàn chân (gồm cổ chân)', en: 'Whole foot (with the tarsals)' } } ],
  upper_limb: [ { id: 'hand_whole', regions: [ 'wrist', 'hand' ], names: { vi: 'Cả bàn tay (gồm cổ tay)', en: 'Whole hand (with the carpals)' } } ],
  skull: [ { id: 'skull_bones', regions: [ 'neurocranium', 'facial_skeleton' ], names: { vi: 'Các xương sọ (không có răng)', en: 'Skull bones (no teeth)' } } ],
};
const NAMES_FIG_MAX = 12;   // name pins in one figure
const NAMES_CLEAR = 0.3;   // a view names a part clearly when it shows at least this share of the part's best view
const NAMES_AREA = 120;     // sheet units squared: a part that shows less than this is not named from here
const NAME_SAMPLES = 70;    // pieces of a part looked at per view
const GROUP_NOMINAL = 520;  // sheet units: a group figure's long side while planning (they are drawn large)

// ---- the parts tree: what can be chosen ----
const kidsOf = ( n ) => ( n.children || [] );
function partsOf( n, out = [] ) {
  if ( n.kind === 'part' ) out.push( n.id );
  else for ( const c of kidsOf( n ) ) partsOf( c, out );
  return out;
}
// the nodes from the top down to the part (regions and groups only)
function pathTo( nodes, id ) {
  for ( const n of nodes ) {
    if ( n.kind === 'part' ) { if ( n.id === id ) return []; continue; }
    const below = pathTo( kidsOf( n ), id );
    if ( below ) return n.kind === 'layer' ? below : [ n, ...below ];
  }
  return null;
}
// a numbered row: a group of parts only, each with a number (teeth) or a numeral among its search words
const numbered = ( c ) => c.kind === 'part' && ( !! c.num || ( c.find || [] ).some( ( w ) => /^(\d+|[IVX]+)$/.test( w ) ) );
const isSeries = ( n ) => n.kind === 'group' && kidsOf( n ).length >= 3 && kidsOf( n ).every( numbered );
function allNodes( nodes, out = [], parent = null ) {
  for ( const n of nodes ) { if ( n.kind !== 'part' ) { if ( parent && parent.kind === 'group' ) parents.set( n, parent ); out.push( n ); allNodes( kidsOf( n ), out, n ); } }
  return out;
}
const parents = new WeakMap(); // a group -> the group it is in (allNodes fills it)
const usable = ( app, id ) => { const p = app.viewer.parts.get( id ); return !! ( p && p.mesh && ! p.missing ); };
const partName = ( app, id ) => {
  const m = ( app.manifest.parts || [] ).find( ( p ) => p.id === id );
  return m ? { vi: m.vi || m.en || id, en: m.en || m.vi || id } : { vi: id, en: id };
};
async function treeData( app ) {
  try { const d = await app.treeReady; return d && Array.isArray( d.nodes ) && ! d.fallback ? d : null; } catch ( e ) { return null; }
}
// [ { key, names, parts } ], narrowest first; parts no larger than the one before are left out
export async function labelTargets( app, partId ) {
  const out = [ { key: 'part:' + partId, kind: 'part', names: partName( app, partId ), parts: [ partId ] } ];
  const data = await treeData( app );
  if ( ! data ) return out;
  const path = pathTo( data.nodes, partId ) || [];
  const add = ( x ) => { x.parts = x.parts.filter( ( id ) => usable( app, id ) ); if ( x.parts.length > out[ out.length - 1 ].parts.length ) out.push( x ); };
  const regionById = new Map( data.nodes.map( ( n ) => [ n.id, n ] ) );
  for ( const n of path.slice().reverse() ) {
    add( { key: n.kind + ':' + n.id, kind: n.kind, names: n.names, parts: partsOf( n ) } );
    if ( n.kind === 'region' ) for ( const c of COMBOS[ app.section.id ] || [] ) {
      if ( ! c.regions.includes( n.id ) ) continue;
      add( { key: 'combo:' + c.id, kind: 'combo', names: c.names, parts: c.regions.flatMap( ( r ) => regionById.get( r ) ? partsOf( regionById.get( r ) ) : [] ) } );
    }
  }
  add( { key: 'section', kind: 'section', names: app.section.label || { vi: 'Cả vùng', en: 'The whole region' }, parts: data.nodes.flatMap( ( n ) => partsOf( n ) ) } );
  return out;
}
// the name of a choice made in the list: the largest whole groups it is made of (up to three), else "Chosen parts"
function nameOfPick( data, app, ids ) {
  const want = new Set( ids ), used = new Set(), names = [];
  const nodes = allNodes( data.nodes ).filter( ( n ) => n.kind !== 'layer' ).map( ( n ) => [ n, partsOf( n ).filter( ( id ) => usable( app, id ) ) ] )
    .filter( ( [ , p ] ) => p.length ).sort( ( a, b ) => b[ 1 ].length - a[ 1 ].length );
  for ( const [ n, p ] of nodes ) if ( p.every( ( id ) => want.has( id ) && ! used.has( id ) ) ) { p.forEach( ( id ) => used.add( id ) ); names.push( n.names ); }
  for ( const id of ids ) if ( ! used.has( id ) ) { used.add( id ); names.push( partName( app, id ) ); }
  if ( names.length <= 3 ) return { vi: names.map( ( x ) => x.vi ).join( ' + ' ), en: names.map( ( x ) => x.en ).join( ' + ' ) };
  return { vi: 'Các phần đã chọn', en: 'Chosen parts' };
}

// ---- the chooser (in the Notes tab, in place of the "+ Trang" menu's rows) ----
// o: { start( group ), back() }. group: { key, names, parts, depth: 'names' | 'core' | 'all' }
export async function openLabelChooser( app, part, menu, o ) {
  const targets = await labelTargets( app, part.id );
  if ( ! menu.isConnected ) return;
  const lm = app.landmarks, depthNow = lm && lm.depth === 'all' ? 'all' : 'core';
  const marksOf = ( ids ) => ids.reduce( ( n, id ) => n + ( lm && typeof lm.cardRows === 'function' ? ( () => { try { return lm.cardRows( { id } ).length; } catch ( e ) { return 0; } } )() : 0 ), 0 );
  let pick = 0, custom = null, depth = depthNow, touched = false;
  menu.replaceChildren();
  menu.classList.add( 'lg-menu' );
  const head = el( 'div', 'lg-head' );
  const back = button( 'lg-back' ); back.textContent = '‹ ' + t( 'lg_back' ); back.addEventListener( 'click', () => o.back() );
  head.append( back, el( 'p', 'note-bg-title', t( 'lg_title' ) ) );
  const list = el( 'div', 'lg-list' ); list.setAttribute( 'role', 'radiogroup' ); list.setAttribute( 'aria-label', t( 'lg_what' ) );
  const what = el( 'p', 'lg-q', t( 'lg_what' ) );
  const seg = el( 'div', 'lg-seg' ); seg.setAttribute( 'role', 'radiogroup' ); seg.setAttribute( 'aria-label', t( 'lg_how' ) );
  const go = button( 'lg-go' ), note = el( 'p', 'lg-note' );
  const chosen = () => custom && pick === - 1 ? custom : targets[ pick ];
  const rows = [];
  const sync = () => {
    const c = chosen(), many = c.parts.length > 1, marks = marksOf( c.parts );
    if ( ! many && depth === 'names' ) depth = depthNow;
    if ( many && ! touched ) depth = 'names'; // several parts: their names first, unless she chose
    if ( ! marks && depth !== 'names' ) depth = many ? 'names' : depth;
    rows.forEach( ( r ) => { const on = r.i === pick; r.b.setAttribute( 'aria-checked', String( on ) ); r.b.classList.toggle( 'on', on ); } );
    for ( const b of seg.children ) {
      const d = b.dataset.depth, off = ( d === 'names' && ! many ) || ( d !== 'names' && ! marks );
      b.disabled = off; b.setAttribute( 'aria-checked', String( d === depth ) ); b.classList.toggle( 'on', d === depth );
    }
    go.disabled = ! many && ! marks;
    go.textContent = t( 'lg_go' );
    note.textContent = many ? fill( t( depth === 'names' ? 'lg_note_names' : 'lg_note_marks' ), { n: c.parts.length } ) : ( marks ? '' : t( 'bg_label_off' ) );
  };
  const row = ( i, names, n, extra ) => {
    const b = button( 'lg-row' ); b.setAttribute( 'role', 'radio' );
    const words = el( 'span', 'lg-row-words' );
    words.append( el( 'span', 'lg-row-name', nameOf( names ) ), el( 'span', 'lg-row-n', fill( t( n === 1 ? 'lg_one' : 'lg_count' ), { n } ) ) );
    b.append( el( 'span', 'lg-radio' ), words );
    if ( extra ) b.append( extra );
    b.addEventListener( 'click', () => { pick = i; sync(); } );
    rows.push( { i, b } );
    return b;
  };
  targets.forEach( ( x, i ) => list.append( row( i, i === 0 ? x.names : x.names, x.parts.length ) ) );
  // several parts of her own choosing: the tree with boxes
  const many = button( 'lg-row lg-many' );
  many.append( el( 'span', 'lg-plus', '+' ), el( 'span', 'lg-row-words', t( 'lg_many' ) ) );
  many.addEventListener( 'click', () => openPicker( app, chosen().parts, ( ids, names ) => {
    custom = { key: 'pick:' + ids.slice().sort().join( ',' ), kind: 'pick', names, parts: ids };
    const old = rows.find( ( r ) => r.i === - 1 );
    const b = row( - 1, names, ids.length );
    if ( old ) { old.b.replaceWith( b ); rows.splice( rows.indexOf( old ), 1 ); } else many.before( b );
    pick = - 1; sync(); b.focus( { preventScroll: true } );
  }, menu ) );
  list.append( many );
  for ( const [ d, key ] of [ [ 'names', 'lg_names' ], [ 'core', 'lg_core' ], [ 'all', 'lg_all_marks' ] ] ) {
    const b = button( 'lg-seg-btn' ); b.dataset.depth = d; b.setAttribute( 'role', 'radio' ); b.textContent = t( key );
    b.addEventListener( 'click', () => { depth = d; touched = true; sync(); } );
    seg.append( b );
  }
  go.addEventListener( 'click', () => {
    const c = chosen();
    // one part with landmarks: the one-part page as before (her depth setting picks core or all)
    o.start( c.parts.length > 1 || depth !== depthNow ? { key: c.key, names: c.names, parts: c.parts.slice(), depth } : null );
  } );
  // what the lines ask and the button stay in sight at the foot while the list scrolls
  // (one short row, so a half-height card still shows the list above it; the note goes under the list)
  const foot = el( 'div', 'lg-foot' );
  foot.append( seg, go );
  menu.append( head, what, list, note, foot );
  sync();
  menu.scrollIntoView?.( { block: 'nearest' } );
  ( rows[ 0 ] && rows[ 0 ].b || go ).focus( { preventScroll: true } );
}
// the list of the tree with boxes (a region or group box ticks all its parts); done( ids, names )
async function openPicker( app, start, done, menu ) {
  const data = await treeData( app );
  if ( ! data ) return;
  const want = new Set( start );
  const box = el( 'div', 'lg-picker' ); box.setAttribute( 'role', 'group' ); box.setAttribute( 'aria-label', t( 'lg_many' ) );
  const top = el( 'div', 'lg-picker-top' ), count = el( 'span', 'lg-picker-n' ), ok = button( 'lg-go' ), cancel = button( 'lg-back' );
  ok.textContent = t( 'lg_done' ); cancel.textContent = t( 'lg_cancel' );
  top.append( cancel, count, ok );
  const scroll = el( 'div', 'lg-picker-list' );
  const checks = [];
  const draw = ( n, depth ) => {
    if ( n.kind === 'layer' ) { for ( const c of kidsOf( n ) ) draw( c, depth ); return; }
    const ids = partsOf( n ).filter( ( id ) => usable( app, id ) );
    if ( ! ids.length ) return;
    // a region or group of one part: that part's row alone (no heading over a single row)
    if ( n.kind !== 'part' && ids.length === 1 ) { draw( { kind: 'part', id: ids[ 0 ] }, depth ); return; }
    const lab = el( 'label', 'lg-check lg-d' + Math.min( depth, 3 ) + ( n.kind === 'part' ? '' : ' lg-node' ) );
    const cb = document.createElement( 'input' ); cb.type = 'checkbox';
    lab.append( cb, el( 'span', null, n.kind === 'part' ? nameOf( partName( app, n.id ) ) : nameOf( n.names ) ) );
    if ( n.kind !== 'part' ) lab.append( el( 'span', 'lg-row-n', String( ids.length ) ) );
    cb.addEventListener( 'change', () => { for ( const id of ids ) if ( cb.checked ) want.add( id ); else want.delete( id ); sync(); } );
    checks.push( { cb, ids } );
    scroll.append( lab );
    if ( n.kind !== 'part' ) for ( const c of kidsOf( n ) ) draw( c, depth + 1 );
  };
  for ( const n of data.nodes ) draw( n, 0 );
  const sync = () => {
    for ( const { cb, ids } of checks ) { const k = ids.filter( ( id ) => want.has( id ) ).length; cb.checked = k === ids.length; cb.indeterminate = k > 0 && k < ids.length; }
    count.textContent = fill( t( 'lg_picked' ), { n: want.size } );
    ok.disabled = want.size < 2;
  };
  const close = () => { box.remove(); for ( const x of menu.children ) x.hidden = false; };
  cancel.addEventListener( 'click', close );
  ok.addEventListener( 'click', () => {
    const order = data.nodes.flatMap( ( n ) => partsOf( n ) ), ids = order.filter( ( id ) => want.has( id ) );
    close();
    done( ids, nameOfPick( data, app, ids ) );
  } );
  for ( const x of menu.children ) x.hidden = true;
  box.append( top, scroll );
  menu.append( box );
  sync();
  ok.focus( { preventScroll: true } );
}

// ---- planning a group's pages ----
// one view of several parts: like note_page.js figView, round all of them
function groupView( app, meshes, angle, nominal ) {
  const v = app.viewer, frame = v.section.frame;
  let sph = null;
  for ( const m of meshes ) {
    const g = m.geometry; if ( ! g.boundingSphere ) g.computeBoundingSphere();
    m.updateWorldMatrix( true, false );
    const b = g.boundingSphere.clone().applyMatrix4( m.matrixWorld );
    if ( sph ) sph.union( b ); else sph = b;
  }
  if ( ! sph ) return null;
  const r = Math.max( sph.radius, 1e-4 );
  const dir = new THREE.Vector3().setFromSpherical( new THREE.Spherical( 1, angle.phi, angle.theta ) ).applyQuaternion( v.frameQi );
  const fov = v.camera.fov || 40, dist = r / Math.sin( fov / 2 * DEG ) * 1.02;
  const cam = new THREE.PerspectiveCamera( fov, 1, Math.max( 1e-4, dist - r * 1.6 ), dist + r * 1.6 );
  cam.up.copy( frame );
  cam.position.copy( sph.center ).addScaledVector( dir, dist );
  cam.lookAt( sph.center );
  cam.updateProjectionMatrix(); cam.updateMatrixWorld( true );
  const proj = ( p ) => { const c = p.clone().project( cam ); return Number.isFinite( c.z ) && Math.abs( c.z ) <= 1 ? { u: ( c.x + 1 ) / 2, v: ( 1 - c.y ) / 2 } : null; };
  let u0 = Infinity, v0 = Infinity, u1 = - Infinity, v1 = - Infinity;
  const P = new THREE.Vector3();
  for ( const m of meshes ) {
    const pos = m.geometry.getAttribute( 'position' ), step = Math.max( 1, Math.floor( pos.count / 1500 ) );
    for ( let i = 0; i < pos.count; i += step ) {
      const q = proj( P.fromBufferAttribute( pos, i ).applyMatrix4( m.matrixWorld ) );
      if ( ! q ) continue;
      u0 = Math.min( u0, q.u ); u1 = Math.max( u1, q.u ); v0 = Math.min( v0, q.v ); v1 = Math.max( v1, q.v );
    }
  }
  if ( ! ( u1 > u0 && v1 > v0 ) ) return null;
  const mu = ( u1 - u0 ) * 0.04, mv = ( v1 - v0 ) * 0.04;
  u0 = Math.max( 0, u0 - mu ); u1 = Math.min( 1, u1 + mu ); v0 = Math.max( 0, v0 - mv ); v1 = Math.min( 1, v1 + mv );
  const F = labelKit.FIG_VIEW, cw = ( u1 - u0 ) * F, ch = ( v1 - v0 ) * F;
  const c = { proj, eye: cam.position.clone(), meshes, mesh: meshes[ 0 ], w: F, h: F, k: nominal / Math.max( cw, ch ), crop: { u0, v0, u1, v1 } };
  return { angle, cam, c, cw, ch };
}
// what shows of a name item's parts from a view: [ { u, v, area } ] (pieces facing the eye, in the
// picture, not behind another part of the figure)
function nameSamples( app, item, c ) {
  const lm = app.landmarks, out = [];
  const blocked = ( p ) => { try { return !! lm.pins._blocked( c.eye, p, c.meshes ); } catch ( e ) { return false; } };
  const A = new THREE.Vector3(), B = new THREE.Vector3(), C = new THREE.Vector3(), N = new THREE.Vector3(), V = new THREE.Vector3();
  for ( const id of item.parts ) {
    const mesh = app.viewer.parts.get( id )?.mesh;
    if ( ! mesh ) continue;
    const g = mesh.geometry, pos = g.getAttribute( 'position' ), index = g.index;
    const tris = Math.floor( ( index ? index.count : pos.count ) / 3 ), per = Math.ceil( NAME_SAMPLES / item.parts.length ), step = Math.max( 1, Math.floor( tris / per ) );
    mesh.updateWorldMatrix( true, false );
    for ( let t0 = 0; t0 < tris; t0 += step ) {
      const ia = index ? index.getX( t0 * 3 ) : t0 * 3, ib = index ? index.getX( t0 * 3 + 1 ) : t0 * 3 + 1, ic = index ? index.getX( t0 * 3 + 2 ) : t0 * 3 + 2;
      A.fromBufferAttribute( pos, ia ).applyMatrix4( mesh.matrixWorld ); B.fromBufferAttribute( pos, ib ).applyMatrix4( mesh.matrixWorld ); C.fromBufferAttribute( pos, ic ).applyMatrix4( mesh.matrixWorld );
      N.copy( B ).sub( A ).cross( V.copy( C ).sub( A ) );
      if ( N.lengthSq() < 1e-20 ) continue;
      N.normalize();
      const P = A.clone().add( B ).add( C ).divideScalar( 3 ), d = c.eye.clone().sub( P ).normalize();
      // the side facing out: whichever faces the eye, if the model's winding is unsure; a closed bone hides its back by the cover test
      if ( Math.abs( N.dot( d ) ) < 0.25 ) continue;
      if ( N.dot( d ) < 0 ) N.negate();
      const q = c.proj( P );
      if ( ! q || q.u < c.crop.u0 || q.u > c.crop.u1 || q.v < c.crop.v0 || q.v > c.crop.v1 ) continue;
      if ( blocked( P.clone().addScaledVector( N, 0.0015 ) ) ) continue;
      // the piece stands for the triangles skipped round it: its share of the part's projected area
      const qa = c.proj( A ), qb = c.proj( B ), qc = c.proj( C );
      const area = qa && qb && qc ? Math.abs( ( qb.u - qa.u ) * c.w * ( qc.v - qa.v ) * c.h - ( qc.u - qa.u ) * c.w * ( qb.v - qa.v ) * c.h ) / 2 : 0;
      out.push( { u: q.u, v: q.v, area: area * step } );
    }
  }
  return out;
}
// where a name pin's line ends: on what shows, nearest the middle of what shows
function namePoint( c, samples ) {
  let W = 0, mu = 0, mv = 0;
  for ( const x of samples ) { const a = x.area + 1e-9; W += a; mu += x.u * a; mv += x.v * a; }
  mu /= W; mv /= W;
  const d = ( x ) => Math.hypot( ( x.u - mu ) * c.w, ( x.v - mv ) * c.h );
  return samples.reduce( ( m, x ) => d( x ) < d( m ) ? x : m );
}
// the name items of a choice: a numbered row inside a larger choice is one item; a left and right
// pair of one name is one item
function nameItems( app, data, group ) {
  const inGroup = new Set( group.parts ), items = [], done = new Set();
  if ( data ) {
    for ( const n of allNodes( data.nodes ) ) {
      if ( ! isSeries( n ) ) continue;
      const ids = partsOf( n ).filter( ( id ) => inGroup.has( id ) );
      if ( ids.length !== partsOf( n ).length || ids.length >= inGroup.size || ids.some( ( id ) => done.has( id ) ) ) continue;
      ids.forEach( ( id ) => done.add( id ) );
      // a row named only by its place (Đốt xa) says which bones in brackets, when its group is not all of the choice
      const up = parents.get( n ), wide = up && partsOf( up ).some( ( id ) => inGroup.has( id ) ) && inGroup.size > partsOf( up ).length;
      const names = wide ? { vi: n.names.vi + ' (' + up.names.vi.toLowerCase() + ')', en: n.names.en + ' (' + up.names.en.toLowerCase() + ')' } : n.names;
      items.push( { id: 'g:' + n.id, names, parts: ids } );
    }
  }
  // the model names the sides (Xương đỉnh trái, Parietal bone, left): a pair in the choice is one
  // name without its side, its line ending on whichever side shows more
  // (the thorax writes the side in brackets: Xương sườn I (phải), First rib (right))
  const bare = ( nm ) => ( { vi: nm.vi.replace( /\s*\((trái|phải)\)$|\s+(trái|phải)$/i, '' ), en: nm.en.replace( /\s*\((left|right)\)$|,\s*(left|right)$/i, '' ) } );
  const byName = new Map();
  for ( const id of group.parts ) {
    if ( done.has( id ) ) continue;
    const nm = partName( app, id ), key = bare( nm ).en.toLowerCase();
    if ( byName.has( key ) ) { const it = byName.get( key ); it.parts.push( id ); it.names = bare( nm ); continue; }
    const it = { id: 'p:' + id, names: nm, parts: [ id ] };
    byName.set( key, it ); items.push( it );
  }
  // in the tree's order
  const at = new Map( group.parts.map( ( id, i ) => [ id, i ] ) );
  return items.sort( ( a, b ) => at.get( a.parts[ 0 ] ) - at.get( b.parts[ 0 ] ) );
}
// a textbook's views win unless another names clearly more parts: front, back, the sides and from
// above (a foot's dorsal view) count 2.5, from below 1 (the skull's base), tilted views nothing
const viewBonus = ( a ) => a.bonus > 1 || a.phi < 0.1 ? 2.5 : a.phi > Math.PI - 0.1 ? 1 : 0;
// the figures of the names: greedy, the view that shows the most items clearly first
function planNames( app, items, views ) {
  const sc = new Map(), pts = new Map(), best = new Map();
  for ( const it of items ) {
    const row = views.map( ( view, vi ) => {
      const s = nameSamples( app, it, view.c ), a = s.reduce( ( t2, x ) => t2 + x.area, 0 );
      if ( ! s.length || a * view.c.k * view.c.k < NAMES_AREA ) return 0;
      pts.set( it.id + '|' + vi, namePoint( view.c, s ) );
      // the area as drawn at the views' common scale (every view frames the same sphere): a bone seen
      // on its broad side beats the same bone end on, whatever the crop
      return a;
    } );
    sc.set( it.id, row ); best.set( it.id, Math.max( 0, ...row ) );
  }
  const shown = items.filter( ( it ) => best.get( it.id ) > 0 );
  const q = ( it, vi ) => sc.get( it.id )[ vi ] / best.get( it.id );   // how well view vi shows it (1: its best)
  // Every set of one, two or three views is tried (about a thousand sets, each a few sums): the set that
  // names the most parts clearly (each in the view of the set that shows it best), then the one with
  // fewer figures, then the one that shows them best and uses a textbook's views (viewBonus).
  const n = views.length, sets = [];
  for ( let a = 0; a < n; a ++ ) { sets.push( [ a ] ); for ( let b = a + 1; b < n; b ++ ) { sets.push( [ a, b ] ); for ( let c = b + 1; c < n; c ++ ) sets.push( [ a, b, c ] ); } }
  let bestSet = null, bestValue = - Infinity, bestAt = null;
  for ( const set of sets ) {
    const at = new Map(), load = new Map( set.map( ( vi ) => [ vi, 0 ] ) );
    let covered = 0, quality = 0;
    // the parts that fit in fewest of the set's views are placed first, each where it shows best with room
    const order = shown.map( ( it ) => [ it, set.filter( ( vi ) => q( it, vi ) >= NAMES_CLEAR ).sort( ( x, y ) => q( it, y ) - q( it, x ) ) ] ).sort( ( x, y ) => x[ 1 ].length - y[ 1 ].length );
    for ( const [ it, ok ] of order ) {
      const vi = ok.find( ( v ) => load.get( v ) < NAMES_FIG_MAX );
      if ( vi === undefined ) continue;
      at.set( it.id, vi ); load.set( vi, load.get( vi ) + 1 ); covered ++; quality += q( it, vi );
    }
    const used = set.filter( ( vi ) => load.get( vi ) > 0 );
    if ( ! used.length ) continue;
    const value = covered * 10 - used.length * 4 + quality + used.reduce( ( t2, vi ) => t2 + viewBonus( views[ vi ].angle ), 0 );
    if ( value > bestValue ) { bestValue = value; bestSet = used; bestAt = at; }
  }
  const figs = ( bestSet || [] ).map( ( vi ) => ( { vi, view: views[ vi ], pins: [] } ) );
  const missing = items.filter( ( it ) => ! bestAt || ! bestAt.has( it.id ) ).map( ( it ) => it.id );
  for ( const it of items ) {
    if ( ! bestAt || ! bestAt.has( it.id ) ) continue;
    const vi = bestAt.get( it.id ), p = pts.get( it.id + '|' + vi );
    figs.find( ( f ) => f.vi === vi ).pins.push( { id: it.id, u: p.u, v: p.v } );
  }
  // what three views cannot name clearly: any view that shows it, one more figure at a time
  let left = items.filter( ( it ) => missing.includes( it.id ) && best.get( it.id ) > 0 );
  for ( let guard = 0; left.length && guard < 6; guard ++ ) {
    let pick = - 1, list = null;
    views.forEach( ( view, vi ) => { const l = left.filter( ( it ) => sc.get( it.id )[ vi ] > 0 ); if ( l.length > ( list ? list.length : 0 ) ) { pick = vi; list = l; } } );
    if ( pick < 0 ) break;
    const take = list.slice( 0, NAMES_FIG_MAX );
    figs.push( { vi: pick, view: views[ pick ], pins: take.map( ( it ) => { const p = pts.get( it.id + '|' + pick ); return { id: it.id, u: p.u, v: p.v }; } ) } );
    left = left.filter( ( it ) => ! take.includes( it ) );
  }
  const placed = new Set( figs.flatMap( ( f ) => f.pins.map( ( x ) => x.id ) ) );
  return { figs: figs.filter( ( f ) => f.pins.length ), missing: items.filter( ( it ) => ! placed.has( it.id ) ).map( ( it ) => it.id ) };
}
// pages of figures from a plan: as few as the limits allow, none nearly empty (note_page.js figSheets)
function toPages( tier, figs, perPage ) {
  if ( ! figs.length ) return [];
  const total = figs.reduce( ( t2, f ) => t2 + f.pins.length, 0 );
  let count = Math.max( Math.ceil( total / perPage ), Math.ceil( figs.length / labelKit.SHEET_FIGS ) ), pages;
  for ( ; ; count ++ ) {
    pages = Array.from( { length: count }, () => ( { tier, figs: [], n: 0 } ) );
    let fits = true;
    for ( const f of figs.slice().sort( ( a, b ) => b.pins.length - a.pins.length ) ) {
      const to = pages.filter( ( pg ) => pg.figs.length < labelKit.SHEET_FIGS && pg.n + f.pins.length <= perPage ).sort( ( a, b ) => a.n - b.n || a.figs.length - b.figs.length )[ 0 ];
      if ( ! to ) { fits = false; break; }
      to.figs.push( f ); to.n += f.pins.length;
    }
    if ( fits ) break;
  }
  return pages.filter( ( pg ) => pg.figs.length );
}
const planCache = new Map(); // group key + depth + level -> its pages (the next page is planned once)
async function groupSheets( app, group ) {
  const key = group.key + '|' + group.depth + '|' + app.viewer.level + '|' + group.parts.join();
  if ( planCache.has( key ) ) return planCache.get( key );
  const v = app.viewer, lm = app.landmarks, data = await treeData( app );
  const parts = group.parts.filter( ( id ) => usable( app, id ) );
  const meshes = parts.map( ( id ) => v.parts.get( id ).mesh );
  if ( ! meshes.length || ! canTakeStill( app ) ) return [];
  const sheets = [];
  const t0 = performance.now();
  return withRest( app, parts, () => {
    // names: the whole choice, drawn large (one figure a page when it can)
    if ( parts.length > 1 ) {
      const views = labelKit.FIG_ANGLES.map( ( a ) => groupView( app, meshes, a, GROUP_NOMINAL ) ).filter( Boolean );
      const items = nameItems( app, data, { parts } );
      const plan = planNames( app, items, views );
      if ( plan.missing.length ) console.info( '[lg] names not shown by any angle: ' + plan.missing.join( ', ' ) );
      for ( const f of plan.figs ) f.parts = parts;
      sheets.push( ...toPages( 'names', plan.figs, labelKit.SHEET_PINS ) );
      group._items = Object.fromEntries( items.map( ( it ) => [ it.id, it ] ) );
    }
    if ( group.depth !== 'names' && lm && typeof lm.cardRows === 'function' ) {
      const rows = parts.flatMap( ( id ) => { try { return lm.cardRows( { id } ); } catch ( e ) { return []; } } );
      const core = rows.filter( ( e ) => e.card && e.card.depth === 'core' ), more = rows.filter( ( e ) => ! core.includes( e ) );
      const tiers = group.depth === 'all' ? [ [ 'core', core ], [ 'more', more ] ] : [ [ 'core', core ] ];
      const partOf = ( id ) => lm.regions?.byId?.get( id )?.part || lm.curves?.byId?.get( id )?.part || null;
      const meshOf = ( id ) => { const p = partOf( id ); return p ? v.parts.get( p )?.mesh || null : null; };
      const views = labelKit.FIG_ANGLES.map( ( a ) => groupView( app, meshes, a, 330 ) ).filter( Boolean );
      for ( const vw of views ) vw.c.meshOf = meshOf;
      for ( const [ tier, list ] of tiers ) {
        if ( ! list.length ) continue;
        // first the landmarks the whole choice shows well enough, then each part's others on the part alone
        const plan = parts.length > 1 ? labelKit.figPlan( app, null, list, views ) : { figs: [], missing: list.map( ( e ) => e.id ) };
        for ( const f of plan.figs ) f.parts = parts;
        const left = new Set( plan.missing ), figs = plan.figs.slice();
        for ( const id of parts ) {
          const mine = list.filter( ( e ) => left.has( e.id ) && partOf( e.id ) === id );
          if ( ! mine.length ) continue;
          const mesh = v.parts.get( id ).mesh;
          const own = labelKit.FIG_ANGLES.map( ( a ) => labelKit.figView( app, mesh, a ) ).filter( Boolean );
          const p2 = labelKit.figPlan( app, mesh, mine, own );
          for ( const f of p2.figs ) { f.parts = [ id ]; f.alone = true; }
          figs.push( ...p2.figs );
        }
        sheets.push( ...toPages( tier, figs, labelKit.SHEET_PINS ) );
      }
    }
    console.info( '[lg] ' + group.key + ' ' + group.depth + ': ' + sheets.length + ' page(s), ' + sheets.map( ( s ) => s.tier + ' ' + s.figs.map( ( f ) => f.pins.length ).join( '+' ) ).join( ', ' ) + ' (' + Math.round( performance.now() - t0 ) + ' ms)' );
    sheets._items = group._items || {};
    planCache.set( key, sheets );
    if ( planCache.size > 6 ) planCache.delete( planCache.keys().next().value );
    return sheets;
  } );
}
// the page index of a group's label: bg.label v 3, or null
export async function planGroup( app, group, sheet, index = 0 ) {
  if ( ! group || ! Array.isArray( group.parts ) || ! group.parts.length ) return null;
  const sheets = await groupSheets( app, group );
  if ( ! sheets.length ) return null;
  const i = Math.max( 0, Math.min( sheets.length - 1, index | 0 ) ), sp = sheets[ i ];
  const out = labelKit.figLayout( app, { id: group.key }, sp, i, sheets.length, sheet );
  out.v = 3;
  out.group = { key: group.key, names: group.names, parts: group.parts.slice(), depth: group.depth };
  sp.figs.forEach( ( f, fi ) => { out.figs[ fi ].parts = f.parts.slice(); if ( f.alone ) out.figs[ fi ].alone = true; } );
  // a figure of one part alone among a group's: its caption says which part
  if ( group.parts.length > 1 ) out.figs.forEach( ( f ) => { if ( f.alone ) f.part = partName( app, f.parts[ 0 ] ); } );
  const items = sheets._items || {};
  out.names = {}; out.pinParts = {};
  for ( const q of out.pins ) if ( items[ q.id ] ) { out.names[ q.id ] = items[ q.id ].names; out.pinParts[ q.id ] = items[ q.id ].parts.slice(); }
  return out;
}

// ---- drawing ----
// the parts at home (not spread apart) while fn runs: the plan and the pictures are of the parts as they sit together
export function withRest( app, ids, fn ) {
  const v = app.viewer, was = [];
  const apart = shared.uApart ? shared.uApart.value : null;
  try {
    for ( const id of ids ) {
      const p = v.parts.get( id );
      if ( ! p || ! p.mesh ) continue;
      was.push( [ p, p.mesh.matrix.clone() ] );
      p.mesh.matrix.identity(); p.mesh.matrixWorldNeedsUpdate = true;
      if ( p.hullMesh ) { p.hullMesh.matrix.identity(); p.hullMesh.matrixWorldNeedsUpdate = true; }
      p.mesh.updateMatrixWorld( true );
    }
    if ( shared.uApart ) shared.uApart.value = 0;
    return fn();
  } finally {
    for ( const [ p, m ] of was ) {
      p.mesh.matrix.copy( m ); p.mesh.matrixWorldNeedsUpdate = true;
      if ( p.hullMesh ) { p.hullMesh.matrix.copy( m ); p.hullMesh.matrixWorldNeedsUpdate = true; }
      p.mesh.updateMatrixWorld( true );
    }
    if ( shared.uApart && apart !== null ) shared.uApart.value = apart;
    v.requestRender();
  }
}
// these parts alone, from a figure's camera, with tints (part id -> colour) while fn runs
function withParts( app, ids, cam, tints, fn ) {
  const v = app.viewer, c = v.camera, keep = new Set( ids );
  const was = { p: c.position.clone(), q: c.quaternion.clone(), up: c.up.clone(), fov: c.fov, near: c.near, far: c.far, viewName: v._viewName, ghost: v.ghostOn, iso: shared.uIso.value, tints: v._tints, tinted: v.tinted, vis: [] };
  try {
    for ( const [ id, p ] of v.parts ) {
      if ( ! p.mesh ) continue;
      was.vis.push( [ p, p.mesh.visible, p.hullMesh ? p.hullMesh.visible : null ] );
      p.mesh.visible = keep.has( id ) && ! p.missing;
      if ( p.hullMesh && ( ! keep.has( id ) || ! v.outlines ) ) p.hullMesh.visible = false;
    }
    // the tints first: they redraw the selection's blue outline and x-ray, which a figure leaves out
    v.setTints( tints && tints.map && tints.map.size ? tints.map : null );
    for ( const m of [ v.xray, v.selRim, v.selLine ] ) if ( m ) { was.vis.push( [ null, m, m.visible ] ); m.visible = false; }
    v._viewName = null; v.ghostOn = false; shared.uIso.value = tints && tints.uIso !== undefined ? tints.uIso : 1;
    c.position.fromArray( cam.p ); c.quaternion.fromArray( cam.q );
    c.fov = cam.fov; c.near = cam.near; c.far = cam.far;
    c.updateProjectionMatrix(); c.updateMatrixWorld( true );
    return fn();
  } finally {
    for ( const [ p, m, h ] of was.vis ) { if ( ! p ) { m.visible = h; continue; } p.mesh.visible = m; if ( p.hullMesh && h !== null ) p.hullMesh.visible = h; }
    v._tints = was.tints; v.tinted = was.tinted; v.applyColours();
    v._viewName = was.viewName; v.ghostOn = was.ghost; shared.uIso.value = was.iso;
    c.position.copy( was.p ); c.quaternion.copy( was.q ); c.up.copy( was.up );
    c.fov = was.fov; c.near = was.near; c.far = was.far;
    c.updateProjectionMatrix(); c.updateMatrixWorld( true );
    v.requestRender();
  }
}
// the figure drawn now, as pixels w x h (device px) of its picture box
function grab( app, fig, k ) {
  const p = fig.pic, W = Math.max( 1, Math.round( p.w * k ) ), H = Math.max( 1, Math.round( p.h * k ) );
  const c = document.createElement( 'canvas' ); c.width = W; c.height = H;
  const x = c.getContext( '2d', { willReadFrequently: true } );
  const ok = takeStill( app, { w: labelKit.FIG_VIEW, h: labelKit.FIG_VIEW }, ( view ) => { x.drawImage( view, 0, 0, view.width, view.height, 0, 0, W, H ); return true; }, { crop: fig.crop, w: p.w, h: p.h, ratio: k } );
  return ok ? { c, x, W, H } : null;
}
// the patches of landmarks on several parts in one picture: the regions draw one part's patches at a
// time, so the figure is drawn once bare and once per part with its patches; the pixels each part's
// patches changed are put into the bare picture (what hides a patch hides it in its own drawing too)
function figWithPatches( app, fig, mine, k ) {
  const regions = app.landmarks && app.landmarks.regions;
  const byPart = new Map();
  for ( const [ q, i ] of mine ) {
    const part = regions?.byId?.get( q.id )?.part || app.landmarks?.curves?.byId?.get( q.id )?.part;
    if ( ! part ) continue;
    if ( ! byPart.has( part ) ) byPart.set( part, [] );
    byPart.get( part ).push( [ q, i ] );
  }
  const show = ( part, list ) => { try { regions.setDisplay( { part, ids: list.map( ( [ q ] ) => q.id ), selected: null, lang: getLang(), names: false, colours: new Map( list.map( ( [ q, i ] ) => [ q.id, labelColour( i ) ] ) ) } ); } catch ( e ) { /* without */ } };
  const none = () => { try { regions.setDisplay( { part: null, ids: [], selected: null, lang: getLang(), names: false, colours: new Map() } ); } catch ( e ) { /* */ } };
  if ( byPart.size <= 1 || ! regions ) {
    const [ [ part, list ] = [ null, [] ] ] = [ ...byPart ];
    if ( part ) show( part, list ); else none();
    return grab( app, fig, k );
  }
  none();
  const base = grab( app, fig, k );
  if ( ! base ) return null;
  const B = base.x.getImageData( 0, 0, base.W, base.H );
  for ( const [ part, list ] of byPart ) {
    show( part, list );
    const one = grab( app, fig, k );
    if ( ! one ) continue;
    const D = one.x.getImageData( 0, 0, one.W, one.H ).data, b = B.data;
    for ( let i = 0; i < b.length; i += 4 ) {
      if ( Math.abs( D[ i ] - b[ i ] ) + Math.abs( D[ i + 1 ] - b[ i + 1 ] ) + Math.abs( D[ i + 2 ] - b[ i + 2 ] ) + Math.abs( D[ i + 3 ] - b[ i + 3 ] ) > 24 ) {
        b[ i ] = D[ i ]; b[ i + 1 ] = D[ i + 1 ]; b[ i + 2 ] = D[ i + 2 ]; b[ i + 3 ] = D[ i + 3 ];
      }
    }
    one.c.width = 1; one.c.height = 1;
  }
  base.x.putImageData( B, 0, 0 );
  return base;
}
// the bearings inset: the whole model, the figure's parts in blue; from the side with an arrow for a
// view from above, below or tilted (note_page.js withWhole, for several parts)
function paintInset( app, x, k, fig, spot ) {
  const v = app.viewer;
  let sph = null;
  for ( const p of v.parts.values() ) {
    if ( ! p.mesh || p.missing ) continue;
    const g = p.mesh.geometry; if ( ! g.boundingSphere ) g.computeBoundingSphere();
    p.mesh.updateWorldMatrix( true, false );
    const b = g.boundingSphere.clone().applyMatrix4( p.mesh.matrixWorld );
    if ( sph ) sph.union( b ); else sph = b;
  }
  if ( ! sph ) return;
  const r = Math.max( sph.radius, 1e-4 ), fov = fig.cam.fov || 40, dist = r / Math.sin( fov / 2 * DEG ) * 1.02;
  const level = Math.abs( fig.angle.phi - Math.PI / 2 ) < 10 * DEG;
  const eyeDir = new THREE.Vector3().setFromSpherical( new THREE.Spherical( 1, fig.angle.phi, fig.angle.theta ) ).applyQuaternion( v.frameQi );
  const side = Math.abs( fig.angle.phi - Math.PI / 2 ) > 80 * DEG ? 0 : fig.angle.theta + Math.PI / 2;
  const dir = level ? eyeDir : new THREE.Vector3().setFromSpherical( new THREE.Spherical( 1, Math.PI / 2, side ) ).applyQuaternion( v.frameQi );
  const look = new THREE.PerspectiveCamera( fov, 1, Math.max( 1e-4, dist - r * 1.6 ), dist + r * 1.6 );
  look.up.copy( v.section.frame );
  look.position.copy( sph.center ).addScaledVector( dir, dist );
  look.lookAt( sph.center );
  look.updateProjectionMatrix(); look.updateMatrixWorld( true );
  let u0 = 1, v0 = 1, u1 = 0, v1 = 0;
  const P = new THREE.Vector3();
  for ( const p of v.parts.values() ) {
    if ( ! p.mesh || p.missing ) continue;
    const bb = p.mesh.geometry.boundingBox || ( p.mesh.geometry.computeBoundingBox(), p.mesh.geometry.boundingBox );
    for ( const a of [ bb.min.x, bb.max.x ] ) for ( const b of [ bb.min.y, bb.max.y ] ) for ( const c of [ bb.min.z, bb.max.z ] ) {
      P.set( a, b, c ).applyMatrix4( p.mesh.matrixWorld ).project( look );
      const u = ( P.x + 1 ) / 2, w = ( 1 - P.y ) / 2;
      u0 = Math.min( u0, u ); u1 = Math.max( u1, u ); v0 = Math.min( v0, w ); v1 = Math.max( v1, w );
    }
  }
  let arrow = null;
  if ( ! level ) {
    let ps = null;
    for ( const id of fig.parts ) {
      const m = v.parts.get( id )?.mesh; if ( ! m ) continue;
      const g = m.geometry; if ( ! g.boundingSphere ) g.computeBoundingSphere();
      const b = g.boundingSphere.clone().applyMatrix4( m.matrixWorld );
      if ( ps ) ps.union( b ); else ps = b;
    }
    if ( ps ) {
      const from = ps.center.clone().addScaledVector( eyeDir, ps.radius + r * 0.35 ).project( look ), to = ps.center.clone().addScaledVector( eyeDir, ps.radius * 0.9 ).project( look );
      arrow = [ ( from.x + 1 ) / 2, ( 1 - from.y ) / 2, ( to.x + 1 ) / 2, ( 1 - to.y ) / 2 ];
      u0 = Math.min( u0, arrow[ 0 ] ); u1 = Math.max( u1, arrow[ 0 ] ); v0 = Math.min( v0, arrow[ 1 ] ); v1 = Math.max( v1, arrow[ 1 ] );
    }
  }
  const crop = [ Math.max( 0, u0 - 0.03 ), Math.max( 0, v0 - 0.03 ), Math.min( 1, u1 + 0.03 ), Math.min( 1, v1 + 0.03 ) ];
  if ( ! ( crop[ 2 ] > crop[ 0 ] && crop[ 3 ] > crop[ 1 ] ) ) return;
  const cam = { p: look.position.toArray(), q: look.quaternion.toArray(), fov: look.fov, near: look.near, far: look.far };
  const all = [ ...v.parts.keys() ].filter( ( id ) => ! v.parts.get( id ).missing );
  // every part at home: a spread model (teeth out of their sockets) is not the bearings she needs
  withRest( app, all, () => withParts( app, all, cam, { map: new Map( fig.parts.map( ( id ) => [ id, labelKit.INSET_TINT ] ) ), uIso: 0 }, () => {
    const a = ( crop[ 2 ] - crop[ 0 ] ) / ( crop[ 3 ] - crop[ 1 ] ), w = Math.round( a >= 1 ? spot.s : Math.max( 28, spot.s * a ) ), h = Math.round( a >= 1 ? Math.max( 28, spot.s / a ) : spot.s );
    const ix = spot.x + ( spot.right ? spot.s - w : 0 ), iy = spot.y + ( spot.bottom ? spot.s - h : 0 );
    x.save();
    x.beginPath();
    if ( x.roundRect ) x.roundRect( ix - 3, iy - 3, w + 6, h + 6, 7 ); else x.rect( ix - 3, iy - 3, w + 6, h + 6 );
    x.fillStyle = 'rgba(255,255,255,0.94)'; x.fill();
    x.lineWidth = 1; x.strokeStyle = '#b9c2cf'; x.stroke();
    x.clip();
    takeStill( app, { w: labelKit.FIG_VIEW, h: labelKit.FIG_VIEW }, ( view ) => { x.drawImage( view, 0, 0, view.width, view.height, ix, iy, w, h ); return true; }, { crop, w, h, ratio: k } );
    if ( arrow ) {
      const at = ( u, vv ) => [ ix + ( u - crop[ 0 ] ) / ( crop[ 2 ] - crop[ 0 ] ) * w, iy + ( vv - crop[ 1 ] ) / ( crop[ 3 ] - crop[ 1 ] ) * h ];
      const [ ax, ay ] = at( arrow[ 0 ], arrow[ 1 ] ), [ bx, by ] = at( arrow[ 2 ], arrow[ 3 ] ), an = Math.atan2( by - ay, bx - ax ), hl = 7;
      x.lineCap = 'round'; x.lineJoin = 'round';
      for ( const [ lw, col ] of [ [ 5, '#ffffff' ], [ 2.4, '#d1343a' ] ] ) {
        x.beginPath(); x.moveTo( ax, ay ); x.lineTo( bx, by );
        x.moveTo( bx - hl * Math.cos( an - 0.5 ), by - hl * Math.sin( an - 0.5 ) ); x.lineTo( bx, by ); x.lineTo( bx - hl * Math.cos( an + 0.5 ), by - hl * Math.sin( an + 0.5 ) );
        x.lineWidth = lw; x.strokeStyle = col; x.stroke();
      }
      x.beginPath(); x.arc( ax, ay, 4.5, 0, Math.PI * 2 ); x.fillStyle = '#d1343a'; x.fill(); x.lineWidth = 1.5; x.strokeStyle = '#fff'; x.stroke();
    }
    x.restore();
  } ) );
}
// the picture of a group's page: { url, w, h } or null
export function paintGroup( app, label, sheet ) {
  if ( ! label || label.v !== 3 || ! canTakeStill( app ) ) return null;
  const k = Math.min( Math.max( 1.6, app.viewer.highRatio || 1 ), labelKit.LABEL_LONG / Math.max( sheet.w, sheet.h ) );
  const regions = app.landmarks && app.landmarks.regions;
  const was = regions && typeof regions.setDisplay === 'function' ? regions.display : null;
  const own = label.names || {};
  const c = document.createElement( 'canvas' );
  let url = null;
  try {
    c.width = Math.round( sheet.w * k ); c.height = Math.round( sheet.h * k );
    const x = c.getContext( '2d', { willReadFrequently: true } );
    x.setTransform( k, 0, 0, k, 0, 0 );
    x.fillStyle = '#fbfaf6'; x.fillRect( 0, 0, sheet.w, sheet.h );
    const allParts = [ ...new Set( label.figs.flatMap( ( f ) => f.parts || [] ) ) ];
    const ok = withRest( app, allParts, () => {
      for ( let fi = 0; fi < label.figs.length; fi ++ ) {
        const fig = label.figs[ fi ], p = fig.pic;
        const mine = label.pins.map( ( q, i ) => [ q, i ] ).filter( ( [ q ] ) => ( q.f | 0 ) === fi );
        // a names figure: each named part in its label's colour, so line, tag and bone match
        const tints = new Map();
        for ( const [ q, i ] of mine ) if ( own[ q.id ] ) for ( const id of partsOfPin( q.id, label ) ) tints.set( id, labelColour( i ) );
        const g = x.createLinearGradient( 0, p.y, 0, p.y + p.h );
        g.addColorStop( 0, '#eef1f6' ); g.addColorStop( 1, '#dde3ec' );
        x.fillStyle = g;
        x.beginPath();
        if ( x.roundRect ) x.roundRect( p.x, p.y, p.w, p.h, 12 ); else x.rect( p.x, p.y, p.w, p.h );
        x.fill();
        const marks = mine.filter( ( [ q ] ) => ! own[ q.id ] );
        if ( regions && was && ! marks.length ) { try { regions.setDisplay( { part: null, ids: [], selected: null, lang: getLang(), names: false, colours: new Map() } ); } catch ( e ) { /* */ } }
        const pic = withParts( app, fig.parts || label.group.parts, fig.cam, { map: tints }, () => marks.length ? figWithPatches( app, fig, marks, k ) : grab( app, fig, k ) );
        if ( ! pic ) return false;
        x.save(); x.clip();
        x.drawImage( pic.c, 0, 0, pic.W, pic.H, p.x, p.y, p.w, p.h );
        x.restore();
        pic.c.width = 1; pic.c.height = 1;
        if ( regions && was ) { try { regions.setDisplay( { part: null, ids: [], selected: null, lang: getLang(), names: false, colours: new Map() } ); } catch ( e ) { /* */ } }
        const spot = fig.angle && labelKit.insetSpot( x, k, fig, mine.map( ( [ q ] ) => q ) );
        if ( spot ) paintInset( app, x, k, fig, spot );
      }
      return true;
    } );
    if ( ! ok ) return null;
    labelKit.paintLabelMarks( x, label );
    url = c.toDataURL( 'image/jpeg', 0.85 );
  } finally {
    c.width = 1; c.height = 1;
    if ( was ) { try { regions.setDisplay( was ); } catch ( e ) { /* the next sync puts it right */ } }
  }
  return url && url.indexOf( 'data:image/jpeg' ) === 0 ? { url, w: sheet.w, h: sheet.h } : null;
}

// ---- a name pin ----
export const isGroupPin = ( id ) => typeof id === 'string' && /^[pg]:/.test( id );
const partsOfPin = ( id, label ) => ( label && label.pinParts && label.pinParts[ id ] ) || ( id.startsWith( 'p:' ) ? [ id.slice( 2 ) ] : [] );
// "show on the 3D model" for a name pin: its part selected (a pair or a row: its first part), framed
export function goToGroupPin( app, id, label ) {
  const first = partsOfPin( id, label )[ 0 ];
  if ( first && app.pickFromList ) app.pickFromList( first );
}
