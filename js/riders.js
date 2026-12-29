// Parts that lie on bones and say so (the model list's "on": the sheets of joint cartilage, tools/cartilage), while the
// view is spread apart: each goes where its bone goes, as it does in a Play (js/muscle_motion.js). The planner
// (js/spread.js) knows nothing of them, but for one that is picked: it opens the bones up as if they were bare, and the
// sheet is the bone's own skin. A sheet on one bone takes that bone's offset whole. One on several bones (the cartilage
// of the finger joints lies on fourteen) has its points in runs, one after the other, each on one bone: every run goes
// with its own bone, in the mesh itself, and so do its ink lines ("on_lines"). A sheet that is picked stays, and its
// bones go away from it like everything else; one she slid by hand stays where she put it.
import * as THREE from 'three';

const ZERO = new THREE.Vector3(), SAME = 1e-9;

export class Riders {
  constructor( viewer ) {
    this.v = viewer;
    this.on = new Map(); // sheet -> the bones of this view it lies on (a view without them: a part like any other)
    for ( const [ id, p ] of viewer.parts ) {
      const hid = ( q ) => q.aux && ! viewer.twins.has( q.def.id ) || q.auxIn, on = hid( p ) ? null : p.def.on; // (hidden models of a region around; the opposite arm and leg may be off just now)
      if ( ! on ) continue;
      const bones = typeof on === 'string' ? [ on ] : [ ...new Set( Object.values( on ).flat().map( ( r ) => r[ 0 ] ) ) ];
      const here = bones.filter( ( b ) => viewer.parts.has( b ) && ! hid( viewer.parts.get( b ) ) );
      if ( here.length ) this.on.set( id, here );
    }
    this.off = new Map();  // sheet -> how far each of its bones stands from home, as drawn (Vector3, or null: at home)
    this.bent = new Map(); // sheet -> { g, pos, rest, runs, at }: the mesh whose runs stand apart, and where each stands
    this.trees = new Set(); // the meshes whose search tree is no longer true to their points
    this.ink = null;       // { g, runs, rest }: the ink lines on screen, which of them are the sheets', and how those lay
  }

  // the sheets on this bone
  of( bone ) {
    if ( ! this._of ) { this._of = new Map(); for ( const [ id, bones ] of this.on ) for ( const b of bones ) ( this._of.get( b ) || this._of.set( b, [] ).get( b ) ).push( id ); }
    return this._of.get( bone ) || [];
  }

  // it goes with its bones now: not the part the spread is around, nor one that was slid by hand
  goes( id ) { const a = this.v._ap; return this.on.has( id ) && id !== a.id && ! a.handAt.has( id ); }

  // Every sheet put where its bones stand, e of the way (done: all of it) from the offsets `from` to the targets: the
  // viewer's own step for the parts (_apartShow), right after it. next: the offsets on screen, by part; a sheet's share
  // of each bone's stands there under "sheet|bone", so a sheet picked or let go glides like the parts do.
  show( from, e, done, next ) {
    if ( ! this.on.size ) return;
    const v = this.v, a = v._ap;
    for ( const [ id, bones ] of this.on ) {
      const p = v.parts.get( id ), goes = this.goes( id );
      const off = bones.map( ( b ) => {
        const key = id + '|' + b, f = from.get( key ), to = goes ? a.to.get( b ) : null, t = to && to.clone().multiplyScalar( v._spreadK( b ) );
        if ( ! t && ( done || ! f ) ) return null;
        const o = done ? t : ( f || ZERO ).clone().lerp( t || ZERO, e );
        next.set( key, o );
        return o.clone();
      } );
      this.off.set( id, off );
      if ( p.mesh ) this._place( id, p, off );
    }
    this.lines();
    if ( done ) this.refit();
  }

  _place( id, p, off ) {
    const own = this.v._ap.cur.get( id ), whole = off.every( ( o ) => ( o || ZERO ).distanceTo( off[ 0 ] || ZERO ) < SAME );
    // (whole: all its bones stand alike, so the sheet goes in one piece, on its own matrix as any part)
    const at = _p.copy( own || ZERO ).add( whole && off[ 0 ] || ZERO );
    if ( at.distanceTo( _q.setFromMatrixPosition( p.mesh.matrix ) ) > 0 ) {
      p.mesh.matrix.makeTranslation( at.x, at.y, at.z );
      p.hullMesh.matrix.copy( p.mesh.matrix );
      p.mesh.matrixWorldNeedsUpdate = p.hullMesh.matrixWorldNeedsUpdate = true;
    }
    if ( whole ) this._straighten( id ); else this._bend( id, p, off );
  }

  // the runs of a mesh: [ which of its bones (-1: none of this view), from, to ] in the list of its points; null: the
  // model list has none for a mesh of so many points, and the sheet stays whole, at home
  _runs( id, p, n ) {
    const bones = this.on.get( id ), on = p.def.on, runs = typeof on === 'object' && Object.values( on ).find( ( rr ) => rr.reduce( ( s, r ) => s + r[ 1 ], 0 ) === n );
    if ( ! runs ) return null;
    let at = 0;
    return runs.map( ( [ b, k ] ) => { const from = at; at += k; return [ bones.indexOf( b ), from, at ]; } );
  }

  _bend( id, p, off ) {
    const g = p.mesh.geometry;
    if ( this.bent.get( id )?.g !== g ) {
      this._straighten( id );
      const pos = g.getAttribute( 'position' ), runs = pos && ! p.missing && this._runs( id, p, pos.count );
      if ( ! runs ) return;
      this.bent.set( id, { g, pos, runs, rest: pos.array.slice(), at: runs.map( () => new THREE.Vector3() ) } );
      p.mesh.frustumCulled = p.hullMesh.frustumCulled = false; // (the sphere round the mesh is the one at home)
    }
    const B = this.bent.get( id ), P = B.pos.array, R = B.rest;
    let moved = false;
    B.runs.forEach( ( [ n, from, to ], r ) => {
      const o = off[ n ] || ZERO;
      if ( o.equals( B.at[ r ] ) ) return;
      B.at[ r ].copy( o ); moved = true;
      for ( let i = from * 3; i < to * 3; i += 3 ) { P[ i ] = R[ i ] + o.x; P[ i + 1 ] = R[ i + 1 ] + o.y; P[ i + 2 ] = R[ i + 2 ] + o.z; }
    } );
    // (the resting points, for whoever measures on the part: js/follow.js)
    g.userData.restPos = R; g.userData.bent = true;
    if ( moved ) { B.pos.needsUpdate = true; this.trees.add( g ); }
  }

  // the mesh as it was made
  _straighten( id ) {
    const B = this.bent.get( id );
    if ( ! B ) return;
    this.bent.delete( id );
    B.pos.array.set( B.rest ); B.pos.needsUpdate = true;
    B.g.userData.bent = false;
    this.trees.add( B.g );
    const p = this.v.parts.get( id );
    if ( p.mesh ) p.mesh.frustumCulled = p.hullMesh.frustumCulled = true;
  }

  // another level of detail is on screen: the meshes that left it are put right, the new ones stand as those stood
  // (gone: the meshes that were freed)
  relevel( gone ) {
    for ( const id of [ ...this.bent.keys() ] ) this._straighten( id );
    for ( const g of gone || [] ) this.trees.delete( g );
    for ( const [ id, off ] of this.off ) { const p = this.v.parts.get( id ); if ( p.mesh ) this._place( id, p, off ); }
    this.lines();
    this.refit();
  }

  // The search trees (a tap, the lines laid on a surface) made true again to where the points stand. After an animation,
  // not on every step of it; and once the trees are there (they are made of the points as they stood when asked for).
  refit() {
    for ( const g of this.trees ) if ( g.boundsTree ) { g.boundsTree.refit(); this.trees.delete( g ); }
  }
  // (a tree that was in the making while its points moved)
  treesCame() { for ( const B of this.bent.values() ) this.trees.add( B.g ); this.refit(); }

  // The ink lines of the bent sheets go with them. The lines of a view are one list, a part's lines one after the other
  // in it (js/inner-lines.js merge), a sheet's in the order of "on_lines": so many on this bone, so many on the next.
  // Called for every step, and when other lines come on screen (another level's, or the same laid anew).
  lines() {
    const L = this.v.innerLines, g = L?.mesh.geometry, A = g?.getAttribute( 'aA' ), B = g?.getAttribute( 'aB' ), S = g?.getAttribute( 'aPart' );
    if ( this.ink && this.ink.g !== g ) { for ( const id of [ ...this.ink.rest.keys() ] ) this._linesBack( id ); this.ink = null; }
    if ( ! A || ! B || ! S ) return;
    if ( ! this.ink ) {
      if ( ! this.bent.size ) return;
      const runs = new Map(), s = S.array;
      for ( let i = 0; i < s.length; ) { let k = i; while ( k < s.length && s[ k ] === s[ i ] ) k ++; if ( ! runs.has( s[ i ] ) ) runs.set( s[ i ], [ i, k - i ] ); i = k; }
      this.ink = { g, A, B, runs, rest: new Map() };
    }
    for ( const id of [ ...this.ink.rest.keys() ] ) if ( ! this.bent.has( id ) ) this._linesBack( id );
    for ( const id of this.bent.keys() ) {
      const run = this.ink.runs.get( L.slot.get( id ) ), list = this.v.parts.get( id ).def.on_lines, bones = this.on.get( id ), off = this.off.get( id );
      if ( ! run || ! list || list.reduce( ( n, r ) => n + r[ 1 ], 0 ) !== run[ 1 ] ) continue;
      const [ start, n ] = run, cut = ( X ) => X.array.slice( start * 3, ( start + n ) * 3 );
      if ( ! this.ink.rest.has( id ) ) this.ink.rest.set( id, [ start, cut( A ), cut( B ) ] );
      const [ , a0, b0 ] = this.ink.rest.get( id );
      let i = 0;
      for ( const [ b, k ] of list ) {
        const o = off[ bones.indexOf( b ) ] || ZERO, to = i + k * 3;
        for ( ; i < to; i += 3 ) for ( const [ X, x0 ] of [ [ A, a0 ], [ B, b0 ] ] ) {
          const at = start * 3 + i;
          X.array[ at ] = x0[ i ] + o.x; X.array[ at + 1 ] = x0[ i + 1 ] + o.y; X.array[ at + 2 ] = x0[ i + 2 ] + o.z;
        }
      }
      this._sent( start, n );
    }
  }
  _linesBack( id ) {
    const { A, B, rest } = this.ink, [ start, a0, b0 ] = rest.get( id );
    rest.delete( id );
    A.array.set( a0, start * 3 ); B.array.set( b0, start * 3 );
    this._sent( start, a0.length / 3 );
  }
  _sent( start, n ) { for ( const X of [ this.ink.A, this.ink.B ] ) { X.addUpdateRange( start * 3, n * 3 ); X.needsUpdate = true; } }
}

const _p = new THREE.Vector3(), _q = new THREE.Vector3();
