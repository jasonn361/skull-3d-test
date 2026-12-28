// The cut views' model files packed in place (EXT_meshopt_compression, read by js/viewer.js loaderFor): about a fifth
// of the plain size, so that a view for every bone, tooth and muscle fits on the site and opens fast. Same form as the
// big regions' .mo.glb twins (tools/ethmoid_model/make_mo.mjs: every buffer view packed into buffer 0, a fallback
// buffer 1 without data, positions and normals unpacked as float32), but
//   - without a plain twin: the plain file is replaced,
//   - coarser: positions to 4 thousandths of a mm, normals (NRM_BITS) to a tenth of a degree,
//   - corners and triangles in the order that packs best (nothing refers to a cut view's triangles by number).
// Every file is unpacked again and compared before it is written.
// Run: node tools/bone_tissue/pack.mjs file.glb [...]    (build_models.py does; needs meshoptimizer, 1.3.0 used:
//      from the repo, or GT_MODULES, default /tmp/gt/: npm i --prefix /tmp/gt meshoptimizer)
import { createRequire } from 'node:module';
import path from 'node:path';
import fs from 'node:fs';
let mo;
try { mo = await import( 'meshoptimizer' ); }
catch { mo = await import( createRequire( path.join( process.env.GT_MODULES || '/tmp/gt/', 'x.js' ) ).resolve( 'meshoptimizer' ) ); }
const { MeshoptEncoder, MeshoptDecoder } = mo;
await MeshoptEncoder.ready; await MeshoptDecoder.ready;
const NRM_BITS = 10;
const EXT = 'EXT_meshopt_compression';
const COMPS = { SCALAR: 1, VEC3: 3, VEC4: 4 }, ARRAY = { 5126: Float32Array, 5125: Uint32Array, 5123: Uint16Array, 5121: Uint8Array };
const pad4 = ( n ) => ( n + 3 ) & ~3;

function pack( file ) {
  const b = fs.readFileSync( file ), n = b.readUInt32LE( 12 ), j = JSON.parse( b.subarray( 20, 20 + n ).toString() ), bin = b.subarray( 28 + n );
  if ( j.extensionsUsed?.includes( EXT ) ) return null;
  const read = ( i ) => {
    const a = j.accessors[ i ], v = j.bufferViews[ a.bufferView ], A = ARRAY[ a.componentType ], o = bin.byteOffset + ( v.byteOffset || 0 );
    return new A( bin.buffer.slice( o, o + a.count * COMPS[ a.type ] * A.BYTES_PER_ELEMENT ) );
  };
  const accessors = [], bufferViews = [], chunks = [];
  let packed = 0, plain = 0, worstMm = 0, worstDeg = 0;
  const add = ( data, count, stride, mode, filter, accessor, target ) => {
    const enc = MeshoptEncoder.encodeGltfBuffer( data, count, stride, mode );
    const back = new Uint8Array( count * stride );
    MeshoptDecoder.decodeGltfBuffer( back, count, stride, enc, mode, filter );
    bufferViews.push( { buffer: 1, byteOffset: plain, byteLength: count * stride, target, ...( mode === 'ATTRIBUTES' ? { byteStride: stride } : {} ),
      extensions: { [ EXT ]: { buffer: 0, byteOffset: packed, byteLength: enc.length, byteStride: stride, count, mode, ...( filter ? { filter } : {} ) } } } );
    accessors.push( { bufferView: bufferViews.length - 1, count, ...accessor } );
    chunks.push( [ packed, enc ] ); packed = pad4( packed + enc.length ); plain = pad4( plain + count * stride );
    return [ accessors.length - 1, back.buffer ];
  };
  for ( const mesh of j.meshes ) for ( const p of mesh.primitives ) {
    let idx = Uint32Array.from( read( p.indices ) );
    const [ remap, count ] = MeshoptEncoder.reorderMesh( idx, true, true );
    const done = new Map(), attributes = {};
    for ( const [ name, i ] of Object.entries( p.attributes ) ) {
      if ( ! done.has( i ) ) {
        const a = j.accessors[ i ], c = COMPS[ a.type ], src = read( i ), data = new src.constructor( count * c );
        for ( let v = 0; v < remap.length; v ++ ) if ( remap[ v ] !== 0xffffffff ) for ( let k = 0; k < c; k ++ ) data[ remap[ v ] * c + k ] = src[ v * c + k ];
        const accessor = { componentType: a.componentType, type: a.type, ...( a.normalized ? { normalized: true } : {} ) };
        if ( a.componentType !== 5126 ) { done.set( i, add( new Uint8Array( data.buffer ), count, c * data.BYTES_PER_ELEMENT, 'ATTRIBUTES', undefined, accessor, 34962 )[ 0 ] ); }
        else {
          const place = name === 'POSITION';
          // (a position is rounded to steps of 2^-17 m, whatever the part's extent)
          const bits = place ? Math.ceil( Math.log2( data.reduce( ( m, v ) => Math.max( m, Math.abs( v ) ), 0 ) ) ) + 18 : NRM_BITS;
          const filtered = MeshoptEncoder.encodeFilterExp( data, count, c * 4, bits, place ? 'SharedComponent' : 'SharedVector' );
          const [ at, buffer ] = add( filtered, count, c * 4, 'ATTRIBUTES', 'EXPONENTIAL', accessor, 34962 );
          const out = new Float32Array( buffer );
          if ( place ) {
            const lo = [ Infinity, Infinity, Infinity ], hi = [ - Infinity, - Infinity, - Infinity ];
            for ( let v = 0; v < out.length; v ++ ) { lo[ v % 3 ] = Math.min( lo[ v % 3 ], out[ v ] ); hi[ v % 3 ] = Math.max( hi[ v % 3 ], out[ v ] ); worstMm = Math.max( worstMm, Math.abs( out[ v ] - data[ v ] ) * 1000 ); }
            Object.assign( accessors[ at ], { min: lo, max: hi } );
          } else for ( let v = 0; v < out.length; v += 3 ) worstDeg = Math.max( worstDeg, Math.hypot( out[ v ] - data[ v ], out[ v + 1 ] - data[ v + 1 ], out[ v + 2 ] - data[ v + 2 ] ) * 180 / Math.PI );
          done.set( i, at );
        }
      }
      attributes[ name ] = done.get( i );
    }
    const small = count < 65536;
    const [ at, buffer ] = add( new Uint8Array( ( small ? Uint16Array.from( idx ) : idx ).buffer ), idx.length, small ? 2 : 4, 'TRIANGLES', undefined, { componentType: small ? 5123 : 5125, type: 'SCALAR' }, 34963 );
    const back = small ? new Uint16Array( buffer ) : new Uint32Array( buffer );
    for ( let t = 0; t < idx.length; t += 3 ) {                     // each triangle the same, begun at any of its corners
      const [ a, q, c ] = [ idx[ t ], idx[ t + 1 ], idx[ t + 2 ] ], [ x, y, z ] = [ back[ t ], back[ t + 1 ], back[ t + 2 ] ];
      if ( ! ( ( x === a && y === q && z === c ) || ( x === q && y === c && z === a ) || ( x === c && y === a && z === q ) ) ) throw new Error( file + ': a triangle changed' );
    }
    p.attributes = attributes; p.indices = at;
  }
  if ( worstMm > 0.004 || worstDeg > 0.3 ) throw new Error( `${ file }: ${ worstMm } mm, ${ worstDeg } degrees off` );
  const body = Buffer.alloc( packed );
  for ( const [ at, enc ] of chunks ) body.set( enc, at );
  const out = { ...j, accessors, bufferViews, buffers: [ { byteLength: packed }, { byteLength: plain, extensions: { [ EXT ]: { fallback: true } } } ], extensionsUsed: [ EXT ], extensionsRequired: [ EXT ] };
  let js = Buffer.from( JSON.stringify( out ) );
  js = Buffer.concat( [ js, Buffer.alloc( pad4( js.length ) - js.length, 0x20 ) ] );
  const head = Buffer.alloc( 20 ), bh = Buffer.alloc( 8 );
  [ 0x46546C67, 2, 28 + js.length + packed, js.length, 0x4E4F534A ].forEach( ( v, i ) => head.writeUInt32LE( v, i * 4 ) );
  bh.writeUInt32LE( packed, 0 ); bh.writeUInt32LE( 0x004E4942, 4 );
  const all = Buffer.concat( [ head, js, bh, body ] );
  fs.writeFileSync( file, all );
  return { file, bytes: all.length, plain: b.length, worstMm: + worstMm.toFixed( 5 ), worstDeg: + worstDeg.toFixed( 3 ) };
}

for ( const file of process.argv.slice( 2 ) ) console.log( JSON.stringify( pack( file ) || { file, bytes: fs.statSync( file ).size, packed: 'already' } ) );
