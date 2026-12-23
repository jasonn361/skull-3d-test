// The bones' shapes for the spread, made ahead (content/upper_limb_spread.json, `solids`): js/spread.js buildSolid over the
// packed medium level (what the page has first), stored as runs. Only parts whose shape is not the stored one any more are written.
//   node tools/wrist/solids.mjs [--check]     --check: say which would change, write nothing
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
import { buildSolid } from '../../js/spread.js';
const ROOT = path.resolve( path.dirname( fileURLToPath( import.meta.url ) ), '../..' );
const FILE = path.join( ROOT, 'content/upper_limb_spread.json' );
const S = JSON.parse( fs.readFileSync( FILE, 'utf8' ) );
const need = ( m ) => { try { return createRequire( import.meta.url ).resolve( m ); } catch { return createRequire( path.join( process.env.GT_MODULES || '/tmp/gt/', 'x.js' ) ).resolve( m ); } };
const { MeshoptDecoder } = await import( need( 'meshoptimizer' ) );
await MeshoptDecoder.ready;
const b = fs.readFileSync( path.join( ROOT, 'models/upper_limb/upper_limb_medium.mo.glb' ) );
const n = b.readUInt32LE( 12 ), J = JSON.parse( b.subarray( 20, 20 + n ).toString() ), bin = b.subarray( 28 + n );
function view( i, T, k ) {
  const a = J.accessors[ i ], e = J.bufferViews[ a.bufferView ].extensions.EXT_meshopt_compression, out = new Uint8Array( e.count * e.byteStride );
  MeshoptDecoder.decodeGltfBuffer( out, e.count, e.byteStride, bin.subarray( e.byteOffset || 0, ( e.byteOffset || 0 ) + e.byteLength ), e.mode, e.filter || 'NONE' );
  return new T( out.buffer, a.byteOffset || 0, a.count * k );
}
const INDEX = { 5123: Uint16Array, 5125: Uint32Array };
const changed = [];
for ( const node of J.nodes ) {
  if ( node.mesh === undefined || ! S.solids.parts[ node.name ] ) continue;
  const p = J.meshes[ node.mesh ].primitives[ 0 ], pos = view( p.attributes.POSITION, Float32Array, 3 ), idx = view( p.indices, INDEX[ J.accessors[ p.indices ].componentType ], 1 );
  const s = buildSolid( pos, idx, S.solids.h ), runs = [];
  for ( let i = 0; i < s.solid.length; ) { let k = i; while ( k < s.solid.length && s.solid[ k ] === s.solid[ i ] ) k ++; runs.push( ( 3 * ( k - i ) + s.solid[ i ] ).toString( 36 ) ); i = k; }
  const d = { lo: s.lo, n: s.n, min: s.min, max: s.max, runs: runs.join( ' ' ) };
  if ( JSON.stringify( d ) !== JSON.stringify( S.solids.parts[ node.name ] ) ) { changed.push( node.name ); S.solids.parts[ node.name ] = d; }
}
console.log( `solids: ${ changed.length } of ${ Object.keys( S.solids.parts ).length } ${ process.argv.includes( '--check' ) ? 'differ' : 'made again' }${ changed.length ? ' (' + changed.join( ' ' ) + ')' : '' }` );
if ( changed.length && ! process.argv.includes( '--check' ) ) fs.writeFileSync( FILE, JSON.stringify( S ) );
