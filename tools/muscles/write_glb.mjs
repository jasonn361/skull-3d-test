// Step 4: write models/<REGION>_<layers>/<layers>_{low,medium,full}.glb (config.py; leg muscles: models/lower_limb_muscles/muscles_*.glb) and manifest.json from the baked arrays.
// Same form as the bone files (see tools/pelvis/build_models.mjs): one scene, one node per part (name = part id,
// extras.part_id), no node transforms, one buffer view per attribute (VertexLayout.SEPARATE), no compression.
// Run: node tools/muscles/write_glb.mjs [WORKDIR]
// Needs @gltf-transform/core: found from this repo, or from GT_MODULES (default /tmp/gt/).
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import fs from 'node:fs';
import { execFileSync } from 'node:child_process';

let gt;
try { gt = createRequire( import.meta.url )( '@gltf-transform/core' ); }
catch { gt = createRequire( path.join( process.env.GT_MODULES || '/tmp/gt/', 'x.js' ) )( '@gltf-transform/core' ); }
const { NodeIO, VertexLayout, Document } = gt;

const ROOT = path.resolve( path.dirname( fileURLToPath( import.meta.url ) ), '../..' );
// (2026-12-18) LAYER=ligament writes the leg's ligaments and joint capsules with the same steps
// (any layer and region: LAYER=, REGION=, read from config.py)
const CFG = JSON.parse( execFileSync( 'python3', [ path.join( path.dirname( fileURLToPath( import.meta.url ) ), 'config.py' ) ], { encoding: 'utf8' } ) );
const WORK = process.argv[ 2 ] || CFG.work;
const STEM = CFG.stem, MAT = CFG.mat;
const COLOURS = { muscle: [ 0.72, 0.3, 0.27, 1 ], ligament: [ 0.86, 0.84, 0.74, 1 ], nerve: [ 0.95, 0.85, 0.3, 1 ], vessel: [ 0.7, 0.15, 0.15, 1 ], organ: [ 0.75, 0.5, 0.45, 1 ], cartilage: [ 0.89, 0.7, 0.51, 1 ] };
const LEVELS = [ 'low', 'medium', 'full' ];
const r6 = ( x ) => Math.round( x * 1e6 ) / 1e6;
const io = new NodeIO().setVertexLayout( VertexLayout.SEPARATE );
const baked = Object.fromEntries( LEVELS.map( ( level ) => [ level, { parts: JSON.parse( fs.readFileSync( path.join( WORK, `bake_${ level }.json` ) ) ).parts,
  bin: fs.readFileSync( path.join( WORK, `bake_${ level }.bin` ) ) } ] ) );
const SEVERAL = Object.keys( CFG.members ).length > 1;

// One member region's model at each level and its build report. (Parts that were built together may go into several
// member regions, config.py MEMBERS; as a rule there is one, with all of them.)
async function writeMember( DIR, ids ) {
  const OUT = path.join( ROOT, 'models', DIR );
  fs.mkdirSync( OUT, { recursive: true } );
  const manifest = { version: 1, units: 'm', up: 'Y',
    orientation: { anterior: '+Z', superior: '+Y', right: '-X' },
    source: CFG.source,
    vertex_data: { POSITION: 'vec3 f32', NORMAL: 'vec3 f32 smooth', COLOR_0: 'vec4 u16 normalized, grey AO of the part alone (reach 40 mm), 0.2..1',
      _SNORMAL: 'vec3 f32, normals averaged over 10 mm on the same part',
      _AUX: `vec4 f32: x fine AO vs all parts ${ SEVERAL ? 'built with it' : 'of the file' } + bones (reach 10 mm), y 1, z 1, w fine AO of the part alone` },
    levels: {}, parts: [] };
  const partInfo = new Map();

  for ( const level of LEVELS ) {
    const { parts, bin } = baked[ level ];
    const take = ( [ off, len ], Type ) => new Type( bin.buffer.slice( bin.byteOffset + off, bin.byteOffset + off + len ) );
    const doc = new Document();
    doc.getRoot().getAsset().copyright = 'From Z-Anatomy (CC BY-SA 4.0) and BodyParts3D, (c) DBCLS (CC BY-SA 2.1 Japan). Modified. CC BY-SA 4.0.';
    const buffer = doc.createBuffer();
    const material = doc.createMaterial( MAT ).setBaseColorFactor( COLOURS[ MAT ] ).setRoughnessFactor( 0.8 ).setMetallicFactor( 0 ).setDoubleSided( true );
    const scene = doc.createScene( DIR );
    const lmin = [ Infinity, Infinity, Infinity ], lmax = [ - Infinity, - Infinity, - Infinity ];
    let tris = 0, verts = 0;
    for ( const p of parts.filter( ( x ) => ids.includes( x.id ) ) ) {
      const pos = take( p.POSITION, Float32Array );
      const idx32 = take( p.indices, Uint32Array );
      const index = p.vertices <= 65535 ? Uint16Array.from( idx32 ) : idx32;
      const prim = doc.createPrimitive().setMaterial( material );
      prim.setAttribute( 'POSITION', doc.createAccessor().setType( 'VEC3' ).setArray( pos ).setBuffer( buffer ) );
      prim.setAttribute( 'NORMAL', doc.createAccessor().setType( 'VEC3' ).setArray( take( p.NORMAL, Float32Array ) ).setBuffer( buffer ) );
      prim.setAttribute( 'COLOR_0', doc.createAccessor().setType( 'VEC4' ).setArray( take( p.COLOR_0, Uint16Array ) ).setNormalized( true ).setBuffer( buffer ) );
      prim.setAttribute( '_SNORMAL', doc.createAccessor().setType( 'VEC3' ).setArray( take( p._SNORMAL, Float32Array ) ).setBuffer( buffer ) );
      prim.setAttribute( '_AUX', doc.createAccessor().setType( 'VEC4' ).setArray( take( p._AUX, Float32Array ) ).setBuffer( buffer ) );
      prim.setIndices( doc.createAccessor().setType( 'SCALAR' ).setArray( index ).setBuffer( buffer ) );
      scene.addChild( doc.createNode( p.id ).setMesh( doc.createMesh( p.id ).addPrimitive( prim ) ).setExtras( { part_id: p.id } ) );
      const min = [ Infinity, Infinity, Infinity ], max = [ - Infinity, - Infinity, - Infinity ];
      for ( let i = 0; i < pos.length; i += 3 ) for ( let k = 0; k < 3; k ++ ) { min[ k ] = Math.min( min[ k ], pos[ i + k ] ); max[ k ] = Math.max( max[ k ], pos[ i + k ] ); }
      for ( let k = 0; k < 3; k ++ ) { lmin[ k ] = Math.min( lmin[ k ], min[ k ] ); lmax[ k ] = Math.max( lmax[ k ], max[ k ] ); }
      tris += p.triangles; verts += p.vertices;
      if ( ! partInfo.has( p.id ) ) partInfo.set( p.id, { id: p.id, source_objects: p.source_objects, triangles: {}, vertices: {} } );
      const info = partInfo.get( p.id );
      info.triangles[ level ] = p.triangles; info.vertices[ level ] = p.vertices;
      if ( level === 'full' ) {              // bbox and centre from the full level
        info.bbox = { min: min.map( r6 ), max: max.map( r6 ) };
        info.center = min.map( ( m, k ) => r6( ( m + max[ k ] ) / 2 ) );
      }
    }
    doc.getRoot().setDefaultScene( scene );
    const file = path.join( OUT, `${ STEM }_${ level }.glb` );
    await io.write( file, doc );
    manifest.levels[ level ] = { file: `models/${ DIR }/${ STEM }_${ level }.glb`, triangles: tris, vertices: verts,
      bytes: fs.statSync( file ).size, bbox: { min: lmin.map( r6 ), max: lmax.map( r6 ) } };
  }
  manifest.parts = [ ...partInfo.values() ];
  fs.writeFileSync( path.join( OUT, 'build_report.json' ), JSON.stringify( manifest, null, 1 ) + '\n' );
  console.log( JSON.stringify( manifest.levels ) );
}
for ( const [ dir, ids ] of Object.entries( CFG.members ) ) await writeMember( dir, ids );
