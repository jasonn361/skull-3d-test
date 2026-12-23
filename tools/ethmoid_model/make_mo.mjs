// Detailed ethmoid, step 3: the packed twins models/skull_{low,medium,full}.mo.glb (EXT_meshopt_compression) made
// from the plain files, in the same form as the skull's existing twins: every buffer view packed into buffer 0 with
// a fallback buffer 1 (no data, uncompressed size); float VEC3/VEC4 attributes in ATTRIBUTES mode with the EXPONENTIAL
// filter at 18 bits (the existing twins' precision: relative error <= 7.6e-6), COLOR_0 in ATTRIBUTES mode with no
// filter, indices in INDICES mode (triangle order kept exactly, so landmark regions index the same triangles).
// Run: node tools/ethmoid_model/make_mo.mjs [models/ear_bones/ossicles] [low,medium,full] [Separate]   (the files' stem; none: models/skull; needs meshoptimizer: from the repo, or GT_MODULES, default /tmp/gt/)
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import fs from 'node:fs';
let mo;
try { mo = await import( 'meshoptimizer' ); }
catch { mo = await import( createRequire( path.join( process.env.GT_MODULES || '/tmp/gt/', 'x.js' ) ).resolve( 'meshoptimizer' ) ); }
const { MeshoptEncoder, MeshoptDecoder } = mo;
await MeshoptEncoder.ready; await MeshoptDecoder.ready;
const ROOT = path.resolve( path.dirname( fileURLToPath( import.meta.url ) ), '../..' );
const BITS = 18;
const STEM = process.argv[ 2 ] || 'models/skull';
const MODE = process.argv[ 4 ] || 'SharedVector';   // (the arm's twins hold one exponent a number: Separate)

function readGlb( p ) {
  const b = fs.readFileSync( p ); const n = b.readUInt32LE( 12 );
  const j = JSON.parse( b.subarray( 20, 20 + n ).toString() ); const bl = b.readUInt32LE( 20 + n );
  return { j, bin: b.subarray( 28 + n, 28 + n + bl ) };
}
function pad4( n ) { return ( n + 3 ) & ~3; }

for ( const level of ( process.argv[ 3 ] || 'low,medium,full' ).split( ',' ) ) {
  const { j, bin } = readGlb( path.join( ROOT, `${ STEM }_${ level }.glb` ) );
  const viewAcc = new Map();
  for ( const a of j.accessors ) viewAcc.set( a.bufferView, a );
  const chunks = []; let off = 0; let worst = 0;
  const views = j.bufferViews.map( ( bv, i ) => {
    const a = viewAcc.get( i );
    const raw = new Uint8Array( bin.buffer, bin.byteOffset + ( bv.byteOffset || 0 ), bv.byteLength );
    const comps = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4 }[ a.type ];
    const csize = { 5126: 4, 5125: 4, 5123: 2, 5121: 1 }[ a.componentType ];
    // (two meshes may share one view, the right and the left ear's triangles: all of it is packed)
    const count = bv.byteLength / ( comps * csize );
    let enc, ext;
    if ( bv.target === 34963 ) {
      const stride = csize;
      enc = MeshoptEncoder.encodeGltfBuffer( raw.slice(), count, stride, 'INDICES' );
      ext = { byteStride: stride, count: count, mode: 'INDICES' };
    } else if ( a.componentType === 5126 && comps >= 3 ) {
      const stride = comps * 4;
      const f = new Float32Array( raw.slice().buffer );
      const filtered = MeshoptEncoder.encodeFilterExp( f, count, stride, BITS, MODE );
      enc = MeshoptEncoder.encodeGltfBuffer( filtered, count, stride, 'ATTRIBUTES' );
      ext = { byteStride: stride, count: count, mode: 'ATTRIBUTES', filter: 'EXPONENTIAL' };
      // check: decode and compare
      const back = new Uint8Array( count * stride );
      MeshoptDecoder.decodeGltfBuffer( back, count, stride, enc, 'ATTRIBUTES', 'EXPONENTIAL' );
      const g = new Float32Array( back.buffer );
      for ( let k = 0; k < f.length; k ++ ) worst = Math.max( worst, Math.abs( g[ k ] - f[ k ] ) / Math.max( Math.abs( f[ k - k % comps ] ), Math.abs( f[ k - k % comps + 1 ] ), Math.abs( f[ k - k % comps + 2 ] ), 1e-3 ) );
    } else {
      const stride = comps * csize;
      enc = MeshoptEncoder.encodeGltfBuffer( raw.slice(), count, stride, 'ATTRIBUTES' );
      ext = { byteStride: stride, count: count, mode: 'ATTRIBUTES' };
    }
    const o = off; chunks.push( enc ); off = pad4( off + enc.length );
    const out = { buffer: 1, byteOffset: bv.byteOffset || 0, byteLength: bv.byteLength, target: bv.target };
    if ( bv.target !== 34963 ) out.byteStride = ext.byteStride;
    out.extensions = { EXT_meshopt_compression: { buffer: 0, byteOffset: o, byteLength: enc.length, ...ext } };
    return out;
  } );
  const packed = Buffer.alloc( off );
  { let o = 0; for ( const c of chunks ) { packed.set( c, o ); o = pad4( o + c.length ); } }
  const j2 = { ...j, bufferViews: views,
    buffers: [ { byteLength: packed.length }, { byteLength: bin.length, extensions: { EXT_meshopt_compression: { fallback: true } } } ],
    extensionsUsed: [ 'EXT_meshopt_compression' ], extensionsRequired: [ 'EXT_meshopt_compression' ] };
  let js = Buffer.from( JSON.stringify( j2 ) ); if ( js.length % 4 ) js = Buffer.concat( [ js, Buffer.alloc( 4 - js.length % 4, 0x20 ) ] );
  const total = 12 + 8 + js.length + 8 + packed.length;
  const head = Buffer.alloc( 12 ); head.writeUInt32LE( 0x46546C67, 0 ); head.writeUInt32LE( 2, 4 ); head.writeUInt32LE( total, 8 );
  const jh = Buffer.alloc( 8 ); jh.writeUInt32LE( js.length, 0 ); jh.writeUInt32LE( 0x4E4F534A, 4 );
  const bh = Buffer.alloc( 8 ); bh.writeUInt32LE( packed.length, 0 ); bh.writeUInt32LE( 0x004E4942, 4 );
  fs.writeFileSync( path.join( ROOT, `${ STEM }_${ level }.mo.glb` ), Buffer.concat( [ head, jh, js, bh, packed ] ) );
  console.log( level, 'packed', packed.length, 'of', bin.length, 'worst relative error', worst.toExponential( 2 ) );
}
