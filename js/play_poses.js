// A movement worked out ahead (2026-12-23, the steady 60 frames a second goal).
//
// The engine (js/muscle_motion.js) finds where each point of each part goes that a Play bends: 20,000 points for the biceps,
// 156,000 when the trunk bends. Done in every frame that is more than a frame has time for, and the first one, when all is
// found out about these parts, took longest of all. So while the card of the muscle is open and nothing moves (js/play_ahead.js):
//  - what each point goes by is found (the bones round it, the room it has), a little at a time;
//  - then the whole movement is worked out at a few places (poses), evenly from rest to the full action; for a Play that starts
//    away from rest (the arm overhead), some more on the way to that start.
// A frame between two of them is put together from the four poses round it, by the cubic through them. What turns whole
// (every bone) is not touched by this: it stands where the engine says in every frame.
// As soon as the movement stands still its place is worked out too, again a little at a time, and shown.
//
// The poses go to the graphics chip once (js/together.js pose), which then puts every picture together itself: a frame of the
// Play is a handful of turns and four numbers (POSE), however many points bend (js/muscle_motion.js _light). Without that the page
// does the same sum for every point (put, line).
//
// Not ready yet when Play is tapped: the engine does the frames itself, as before, with all that is known so far.
import { POSE } from './cel-material.js';

// How many poses: between two of them no point of a muscle, nerve or ligament is further than 0.2 mm from where the engine takes it,
// of a strap over tendons 0.8 mm. What is lifted off the end of the femur as it slides round it (the quadriceps and its tendon)
// starts and stops doing so within a moment: 4 mm there with FEW, 1.5 mm with MANY
const FEW = 9, MANY = 17;
const LEAD_DEG = 12;    // on the way to a start away from rest: a pose after so many degrees at most, three to nine steps

// How many points are done at a time: as many as take about a millisecond (one that slides over the muscles under it is looked at
// for longer than a hundred others)
class Some {
  constructor() { this.n = 8; this.t = 0; }
  begin() { this.t = performance.now(); return this.n; }
  end() { const ms = performance.now() - this.t; if ( ms > 1.5 ) this.n = Math.max( 4, this.n >> 1 ); else if ( ms < 0.6 && this.n < 512 ) this.n *= 2; }
}

export class PlayPoses {

  constructor( motion ) {
    this.m = motion;
    this.places = [];         // { t, lead } of each pose: on the way to the start (lead 0 .. 1, t 0), then the movement itself (t 0 .. 1)
    this.start = 0;           // which of them is the start
    this.parts = new Map();   // part id -> { g, s: its shape at rest, P: [ its points at each pose ], N: [ its normals, in whole numbers ], B: [ the box round them ], still: no pose bends it }
    this.runs = new Map();    // the ends of a run of lines at rest [ a, b ] -> { named, slot, start, n, P: [ a's at each pose, b's at each pose ] }
    this.lineOf = null;       // the lines' geometries those were found in (js/inner-lines.js may have others later)
    this.plans = [];          // the engine's plan at each pose
    this.wholes = [];         // [ part id, pose, matrix ]: where a part that its bones carry point by point only turns
    this.groups = null;       // what turns whole (js/muscle_motion.js _groupsOf)
    this.ready = false;
    this.held = null;         // the place the movement stands at { t, lead, parts, runs }, exactly
    this.now = null;          // what the frame is made from: { k: its first pose, w: the four shares } or a place it stood at (one with parts: held, or the one before it)
    this.ms = 0;              // what all this took
    this.job = this._all();
  }

  get n() { return this.places.length; }

  // the next few milliseconds of the work; true: there is none left
  go( ms ) {
    const t0 = performance.now();
    while ( this.job ) {
      if ( this.job.next().done ) this.job = null;
      if ( performance.now() - t0 >= ms ) break;
    }
    this.ms += performance.now() - t0;
    return ! this.job;
  }

  // the parts whose points change (js/together.js keeps those in a row of their own)
  bending() { return [ ...this.parts ].filter( ( [ , K ] ) => ! K.still ).map( ( [ id ] ) => id ); }

  // ---- the work -----------------------------------------------------------

  * _all() {
    const m = this.m, whole = [], REST = { t: 0, lead: 1 };   // (whole: a part that turns whole at some places and bends at others)
    while ( m._stepsLeft() ) yield;
    const first = yield* this._steps( m.plan, m._planned( 0 ), REST );
    // (a movement with ready-made shapes, js/muscle_drape.js, runs from one of them to the next in a curve of its own each time: the poses
    // stand at those shapes and between them. 3 mm off at the shoulder where they stood elsewhere)
    const D = m.drape, fit = ( want, own, each ) => ( own ? Math.max( each, Math.round( want / own ) ) * own : want );
    const steps = fit( ( [ ...first.values() ].some( ( e ) => e.above || e.rides ) ? MANY : FEW ) - 1, D && ( D.back ? D.toStart : D.toEnd ), 2 );
    this.start = m.starts ? fit( Math.min( 9, Math.max( 3, Math.ceil( m.starts / LEAD_DEG ) ) ), D?.toStart, 1 ) : 0;
    for ( let k = 0; k < this.start; k ++ ) this.places.push( { t: 0, lead: k / this.start } );
    for ( let k = 0; k <= steps; k ++ ) this.places.push( { t: k / steps, lead: 1 } );
    this._linesFrom();
    for ( let k = 0; k < this.n; k ++ ) {
      const plan = this.plans[ k ] = yield* this._pose( this.places[ k ],
        ( id, g, s, P, N, M ) => {
          let K = this.parts.get( id );
          if ( ! K ) this.parts.set( id, K = { g, s, P: new Array( this.n ).fill( s.pos ), N: new Array( this.n ).fill( null ), B: null, still: true, inPlace: 0, turned: 0, box: new Float64Array( 6 ) } );
          if ( P ) { K.P[ k ] = P; K.N[ k ] = N && packed( N ); K.still = false; K[ M ? 'inPlace' : 'turned' ] ++; }
        },
        ( id, M ) => whole.push( [ id, k, M ] ) );
      yield* this._linesAt( plan, this.places[ k ], ( ends, j, out, of ) => this._run( ends, of ).P[ j ][ k ] = out );
    }
    // Where a part that bends elsewhere only turns: what bends in its own place while it turns whole (a muscle that swells on its
    // bone) does so there too; what its bones carry point by point has that turn in its points, for there it has no turn of its own
    const turnsToo = new Set();
    let odd = false;   // (one that does now this, now that: a frame of these poses needs the engine's own plan)
    for ( const K of this.parts.values() ) if ( K.inPlace && K.turned ) odd = true;
    for ( const [ id, k, M ] of whole ) {
      const K = this.parts.get( id );
      if ( ! K || K.still || K.inPlace ) continue;
      const [ P, N ] = wholeOf( K, M );
      K.P[ k ] = P; K.N[ k ] = N && packed( N );
      turnsToo.add( id ); this.wholes.push( [ id, k, M ] );
      yield;
    }
    this._linesWhole();
    for ( const K of this.parts.values() ) {
      if ( K.still ) continue;
      const rest = K.s.nrm && packed( K.s.nrm );
      K.N = K.N.map( ( N ) => N || rest );
      K.B = K.P.map( boxOf );
      yield;
    }
    this.groups = odd ? null : m._groupsOf( this.plans, this.places, new Set( this.bending() ), turnsToo );
    this.ready = true;
  }

  // the movement stands still at t: this very place
  hold( t, lead = 1 ) {
    if ( ! this.ready || this.holds( t, lead ) ) return false;
    const H = { t, lead, parts: new Map(), runs: new Map() }, turns = [], self = this;
    this.job = ( function* () {
      const plan = yield* self._pose( H, ( id, g, s, P, N ) => H.parts.set( id, { P, N, B: P && boxOf( P ) } ), ( id, M ) => {
        const K = self.parts.get( id );
        if ( ! K || K.still || K.inPlace ) return;
        const [ P, N ] = wholeOf( K, M );
        H.parts.set( id, { P, N, B: boxOf( P ) } ); turns.push( [ self._slot( id ), M ] );
      } );
      yield* self._linesAt( plan, H, ( ends, j, out ) => { if ( ! H.runs.has( ends ) ) H.runs.set( ends, [] ); H.runs.get( ends )[ j ] = out; } );
      for ( const [ slot, M ] of turns ) for ( const R of self.runs.values() ) if ( R.slot === slot ) H.runs.set( R.ends, R.ends.map( ( a ) => turned( M.elements, a, 1 ) ) );
      self.held = H;
    } )();
    return true;
  }
  holds( t, lead ) { return this.held?.t === t && this.held.lead === lead; }

  // The pose at a place, a little at a time. part( id, g, s, P, N, M ): a part that something may bend, and where its points are (P none:
  // nothing bends it here; M: it turns whole besides); whole( id, M ): one that only turns. The plan it is made from comes back
  * _pose( place, partIs, wholeIs ) {
    const m = this.m, at = new Map();   // (at: where the points are in this pose, of the parts done so far; a strap is kept clear of the muscles under it)
    const plan = yield* this._steps( m.plan, m._planned( place.t ), place, at );
    this._with( m.plan, () => m._readyFor( plan ), place, at );
    yield;
    // (the veins and nerves that run under the skin come after the muscles, on which they stay)
    const late = m._afloat( plan );
    for ( const [ id, e ] of plan ) if ( ! late.has( id ) ) yield* this._part( id, e, plan, place, at, partIs, wholeIs );
    if ( late.size ) {
      // (a muscle as this pose has it, one of the movement that stands as at rest here too: js/muscle_motion.js _shapeNow)
      const shape = ( id ) => { const e = plan.get( id ), g = e && ! e.M && m.v.parts.get( id )?.mesh?.geometry, s = g && m._rest( id, g ); return s?.nrm ? { g, rest: s.pos, pos: at.get( id ) || s.pos } : null; };
      yield* m._onTop( plan, late, shape );
    }
    for ( const id of late.keys() ) yield* this._part( id, plan.get( id ), plan, place, at, partIs, wholeIs );
    return plan;
  }

  // one part of it
  * _part( id, e, plan, place, at, partIs, wholeIs ) {
    const m = this.m, part = m.v.parts.get( id );
    if ( ! part?.mesh ) return;
    if ( ! m._bends( e ) ) { if ( e.M ) wholeIs( id, e.M ); return; }
    const g = part.mesh.geometry, s = m._rest( id, g ), n = s.pos.length / 3, some = new Some();
    for ( let known = false; ! known; ) { known = this._with( plan, () => m._goBy( part, e, g, s, some.begin() ), place, at ); some.end(); if ( ! known ) yield; }
    yield* this._steps( plan, m._ahead( part, e ), place, at );
    const P = new Float32Array( n * 3 ), N = s.nrm && new Float32Array( n * 3 ), once = !! e.own || !! e.drape || m._follows( e );
    let bends = true;
    for ( let i = 0; bends && i < n; ) {
      const to = Math.min( n, i + some.begin() );
      bends = this._with( plan, () => m._bent( id, part, e, g, s, P, N, i, to ), place, at );
      i = to; some.end();
      yield;
      if ( once ) break;   // (these are done in one go)
    }
    if ( bends ) at.set( id, P );
    partIs( id, g, s, bends ? P : null, bends ? N : null, e.M );
  }

  // the lines drawn on the parts that bend in this plan: line( ends, j, out, { named, slot, run } ), j 0 where each line begins, 1 where it ends
  * _linesAt( plan, place, lineIs ) {
    const m = this.m, v = m.v, L = v.innerLines;
    for ( const [ at, g ] of ( this.lineOf || [] ).entries() ) {
      if ( ! g?.getAttribute( 'aPart' ) ) continue;
      const rest = m._lineRest( g );
      for ( const [ id, e ] of plan ) {
        const part = v.parts.get( id ), slot = L.slot.get( id );
        if ( ! part?.mesh || ! m._bends( e ) ) continue;
        const runs = rest.runs.get( slot ) || [], listed = m._listed( e, runs );
        for ( const run of runs ) {
          const ends = m._endsOf( rest, g, slot, run );
          for ( const j of [ 0, 1 ] ) {
            const out = new Float32Array( ends[ j ].length ), once = !! e.own || m._follows( e ), some = new Some();
            if ( listed ) { m._listedEnds( listed, plan, ends[ j ], out, 0 ); lineIs( ends, j, out, { named: at === 1, slot, run } ); yield; continue; }
            for ( let known = false; ! known; ) { known = this._with( plan, () => m._endsGoBy( part, e, ends[ j ], some.begin() ), place ); some.end(); if ( ! known ) yield; }
            for ( let i = 0; i < run[ 1 ]; ) {
              const M = e.M, to = i + some.begin();
              e.M = null;   // (a turn of the whole part is done in the frame itself)
              try { this._with( plan, () => m._bentEnds( id, part, e, ends[ j ], out, 0, i, to ), place ); } finally { e.M = M; }
              i = to; some.end();
              yield;
              if ( once ) break;
            }
            lineIs( ends, j, out, { named: at === 1, slot, run } );
          }
        }
      }
    }
  }
  _slot( id ) { return this.m.v.innerLines?.slot.get( id ); }
  // (the lines on a part where it only turns)
  _linesWhole() {
    for ( const [ id, k, M ] of this.wholes ) for ( const R of this.runs.values() ) if ( R.slot === this._slot( id ) ) R.ends.forEach( ( a, j ) => { R.P[ j ][ k ] = turned( M.elements, a, 1 ); } );
  }
  _linesFrom() { const L = this.m.v.innerLines; this.lineOf = L ? [ L.mesh.geometry, L.namedMesh.geometry ] : []; this.runs = new Map(); }
  _run( ends, { named, slot, run } ) {
    let R = this.runs.get( ends );
    if ( ! R ) this.runs.set( ends, R = { ends, named, slot, start: run[ 0 ], n: run[ 1 ], P: ends.map( ( a ) => new Array( this.n ).fill( a ) ) } );
    return R;
  }
  // are they the lines on screen? (js/inner-lines.js finds them while nothing moves, and lays some again once the search trees are there)
  get lined() { const L = this.m.v.innerLines; return this.ready && ( ! L || this.lineOf[ 0 ] === L.mesh.geometry && this.lineOf[ 1 ] === L.namedMesh.geometry ); }
  relines() {
    if ( ! this.ready || this.lined ) return;
    const self = this;
    this._linesFrom();
    this.held = null;
    const of = this.lineOf;
    this.lineOf = [];   // (not until they are all there)
    this.job = ( function* () {
      self.lineOf = of;
      const runs = self.runs = new Map();
      for ( let k = 0; k < self.n; k ++ ) yield* self._linesAt( self.plans[ k ], self.places[ k ], ( ends, j, out, at ) => self._run( ends, at ).P[ j ][ k ] = out );
      self._linesWhole();
      self.runs = runs;
    } )();
  }

  // The engine's own places are used while it works for this (its plan, the point it is at, its ready-made shapes): put back at every
  // pause, for a Play may be running already
  _with( plan, f, { t, lead }, at = null ) {
    const m = this.m, was = [ m.plan, m._vx, m.lead, m.ahead ], u = m.drape?.u;
    m.plan = plan; m.lead = lead; m.ahead = at || new Map();
    m.drape?.pose( lead < 1 ? lead - 1 : t );
    try { return f(); } finally { [ m.plan, m._vx, m.lead, m.ahead ] = was; if ( u !== null && m.plan.size ) m.drape?.pose( u ); }
  }
  // work of the engine's that comes in steps, one at a time; what it gives back
  * _steps( plan, steps, place, at ) {
    for ( ;; ) {
      const r = this._with( plan, () => steps.next(), place, at );
      if ( r.done ) return r.value;
      yield;
    }
  }

  // ---- a frame ------------------------------------------------------------

  // the frame at t is asked for (lead: on the way to the start); false: this is not ready
  at( t, lead = 1 ) {
    if ( ! this.ready || lead < 1 && ! this.start ) return false;
    if ( this.holds( t, lead ) ) { this.now = this.held; return true; }
    // (the four poses round it, all on its own side of the start: there the movement turns back)
    const s = this.start, first = lead < 1 ? 0 : s, last = lead < 1 ? s : this.n - 1, x = lead < 1 ? lead * s : s + Math.min( 1, Math.max( 0, t ) ) * ( last - s );
    const k = Math.min( Math.max( Math.floor( x ) - 1, first ), last - 3 ), f = x - k, w = [ 1, 1, 1, 1 ];
    for ( let j = 0; j < 4; j ++ ) for ( let q = 0; q < 4; q ++ ) if ( q !== j ) w[ j ] *= ( f - q ) / ( j - q );
    this.now = { k, w };
    return true;
  }

  // the shares for the graphics chip (js/cel-material.js posed)
  toChip() { if ( this.now.parts ) POSE.value.set( 1, 0, 0, 0 ); else POSE.value.fromArray( this.now.w ); }

  // The box round a part's points in that frame, or a little more: [ min x, y, z, max x, y, z ]. undefined: it is not known here.
  // (No point is outside the same sum of the four boxes, a share below nothing taken from their other side)
  box( id ) {
    const K = this.parts.get( id ), now = this.now;
    if ( ! K || K.still ) return undefined;
    if ( now.parts ) return now.parts.get( id )?.B || ( K.rest ||= boxOf( K.s.pos ) );
    const { k, w } = now, b = K.box;
    for ( let i = 0; i < 3; i ++ ) {
      let lo = 0, hi = 0;
      for ( let j = 0; j < 4; j ++ ) { const B = K.B[ k + j ], x = w[ j ]; lo += x * B[ x > 0 ? i : i + 3 ]; hi += x * B[ x > 0 ? i + 3 : i ]; }
      b[ i ] = lo; b[ i + 3 ] = hi;
    }
    return b;
  }

  // a part's points and normals in that frame. False: nothing bends it; undefined: it is not known here
  put( id, g, pos, nrm ) {
    const K = this.parts.get( id );
    if ( K?.g !== g ) return undefined;
    if ( this.now.parts ) { const H = this.now.parts.get( id ); if ( ! H?.P ) return false; pos.set( H.P ); if ( nrm && H.N ) nrm.set( H.N ); return true; }
    if ( K.still ) return false;
    if ( K.inPlace && K.turned ) return undefined;
    mix( K.P, this.now, pos, 0 );
    if ( nrm && K.N[ 0 ] ) {
      const { k, w: [ a, b, c, d ] } = this.now, [ A, B, C, D ] = K.N.slice( k, k + 4 );
      for ( let i = 0, o = 0; o < nrm.length; i += 4, o += 3 ) for ( let j = 0; j < 3; j ++ ) nrm[ o + j ] = ( A[ i + j ] * a + B[ i + j ] * b + C[ i + j ] * c + D[ i + j ] * d ) / 32767;
    }
    return true;
  }

  // the ends of a run of lines (j 0: where each line begins, 1: where it ends) into out from `to` on; false: not known here
  line( ends, j, out, to ) {
    if ( this.now.parts ) { const H = this.now.runs.get( ends ); if ( H ) out.set( H[ j ], to ); return !! H; }
    const R = this.runs.get( ends );
    if ( R ) mix( R.P[ j ], this.now, out, to );
    return !! R;
  }
}

function mix( poses, { k, w: [ a, b, c, d ] }, out, to ) {
  const A = poses[ k ], B = poses[ k + 1 ], C = poses[ k + 2 ], D = poses[ k + 3 ];
  for ( let i = 0, o = to, n = A.length; i < n; i ++, o ++ ) out[ o ] = A[ i ] * a + B[ i ] * b + C[ i ] * c + D[ i ] * d;
}

// a part's points and normals where M takes it whole
const wholeOf = ( K, M ) => [ turned( M.elements, K.s.pos, 1 ), K.s.nrm && turned( M.elements, K.s.nrm, 0 ) ];
function turned( m, src, way ) {
  const out = new Float32Array( src.length );
  for ( let i = 0; i < src.length; i += 3 ) for ( let k = 0; k < 3; k ++ ) out[ i + k ] = m[ k ] * src[ i ] + m[ 4 + k ] * src[ i + 1 ] + m[ 8 + k ] * src[ i + 2 ] + m[ 12 + k ] * way;
  return out;
}

// normals as the graphics chip takes them: whole numbers, four to a point (the last one stays 0)
function packed( N ) {
  const out = new Int16Array( N.length / 3 * 4 );
  for ( let i = 0, o = 0; i < N.length; i += 3, o += 4 ) for ( let k = 0; k < 3; k ++ ) out[ o + k ] = Math.round( Math.max( - 1, Math.min( 1, N[ i + k ] ) ) * 32767 );
  return out;
}

function boxOf( a ) {
  let x0 = Infinity, y0 = Infinity, z0 = Infinity, x1 = - Infinity, y1 = - Infinity, z1 = - Infinity;
  for ( let i = 0; i < a.length; i += 3 ) {
    const x = a[ i ], y = a[ i + 1 ], z = a[ i + 2 ];
    if ( x < x0 ) x0 = x; if ( x > x1 ) x1 = x;
    if ( y < y0 ) y0 = y; if ( y > y1 ) y1 = y;
    if ( z < z0 ) z0 = z; if ( z > z1 ) z1 = z;
  }
  return new Float64Array( [ x0, y0, z0, x1, y1, z1 ] );
}
