// The lighter corner lists of js/lighter.js, made beside the page: one part after the other, in the order they are sent.
//
//   page -> here   { type: 'part', n, steps, point, index, position, normal, snormal, aux, color }   (steps: how far each list may be off,
//                    metres; point: where the part's points begin in the row; the rest: copies of the part's own)
//   here -> page   { type: 'ready' }
//                  { type: 'lists', n, lists: [ Uint32Array | null, ... ] }   (one for each step; null: hardly lighter than the one before)
//                  { type: 'error', message }
import { MeshoptSimplifier as M } from '../vendor/meshoptimizer/meshopt_simplifier.js';

const F = 11;            // numbers a point carries beside its place: normal, shape normal, the four shadows, the mark of a tendon
const FEEL = 0.002;      // a change of 1 in one of them counts as so many metres of distance
const MARK = 0.01;       // (a tendon's mark: more)
const WORTH = 0.85;      // a list with more than this share of the one before it is not worth having

const weights = new Float32Array( F ).fill( FEEL );
weights[ F - 1 ] = MARK;

function listsOf( { steps, point, index, position, normal, snormal, aux, color } ) {
  const n = position.length / 3, more = new Float32Array( n * F );
  for ( let i = 0, a = 0, b = 0, to = 0; i < n; i ++, a += 3, b += 4, to += F ) {
    more[ to ] = normal[ a ]; more[ to + 1 ] = normal[ a + 1 ]; more[ to + 2 ] = normal[ a + 2 ];
    more[ to + 3 ] = snormal[ a ]; more[ to + 4 ] = snormal[ a + 1 ]; more[ to + 5 ] = snormal[ a + 2 ];
    more[ to + 6 ] = aux[ b ]; more[ to + 7 ] = aux[ b + 1 ]; more[ to + 8 ] = aux[ b + 2 ]; more[ to + 9 ] = aux[ b + 3 ];
    more[ to + 10 ] = color[ b + 3 ] / 65535;
  }
  // the border of a pale tendon runs through triangles, where the mark passes a half (js/cel-material.js, vTendon): the
  // points of those stay, or a narrow band would break up
  let held = null;
  for ( let i = 0; i < index.length; i += 3 ) {
    const x = index[ i ], y = index[ i + 1 ], z = index[ i + 2 ], p = color[ x * 4 + 3 ] < 32768, q = color[ y * 4 + 3 ] < 32768, r = color[ z * 4 + 3 ] < 32768;
    if ( p !== q || q !== r ) { held ||= new Uint8Array( n ); held[ x ] = held[ y ] = held[ z ] = 1; }
  }
  const size = M.getScale( position, 3 ), w = Array.from( weights, ( x ) => x / size );
  let from = index, was = 0, worth = index.length;
  return steps.map( ( off ) => {
    // (each from the one before it: its own way off is added to that one's)
    const [ list ] = M.simplifyWithAttributes( from, position, 3, more, F, w, held, 0, off - was, [ 'ErrorAbsolute' ] );
    if ( list.length > worth * WORTH ) return null;
    from = list; was = off; worth = list.length;
    const out = new Uint32Array( list.length );
    for ( let i = 0; i < out.length; i ++ ) out[ i ] = list[ i ] + point;
    return out;
  } );
}

self.onmessage = async ( { data } ) => {
  if ( data?.type !== 'part' ) return;
  try {
    await M.ready;
    const lists = listsOf( data );
    self.postMessage( { type: 'lists', n: data.n, lists }, lists.filter( Boolean ).map( ( l ) => l.buffer ) );
  } catch ( e ) { self.postMessage( { type: 'error', message: String( e?.message || e ) } ); }
};
M.ready.then( () => self.postMessage( { type: 'ready' } ), ( e ) => self.postMessage( { type: 'error', message: String( e?.message || e ) } ) );
