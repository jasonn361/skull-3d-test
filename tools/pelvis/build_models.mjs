// Pelvis view models (brief: Pelvis view, 2026-12-17). Builds models/pelvis/pelvis_{low,medium,full}.glb from the
// home regions' plain models, nothing re-made: the right hip bone from the lower limb, the sacrum and the coccyx
// from the vertebral column, and the LEFT hip bone as an exact mirror of the right (x -> -x; normals and shape
// normals mirrored; each triangle's corners swapped so it still faces out). Vertex and triangle order are kept,
// so a landmark region of the right hip bone (triangle numbers + per-vertex values) is the same on the left.
// Run: node tools/pelvis/build_models.mjs   (needs @gltf-transform/core, extensions, meshoptimizer)
import { NodeIO, VertexLayout } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { MeshoptDecoder } from 'meshoptimizer';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import fs from 'node:fs';

const ROOT = path.resolve( path.dirname( fileURLToPath( import.meta.url ) ), '../..' );
await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions( ALL_EXTENSIONS ).registerDependencies( { 'meshopt.decoder': MeshoptDecoder } )
  .setVertexLayout( VertexLayout.SEPARATE );   // one buffer view per attribute, as the homes' files (the page reads position arrays directly)
const LEVELS = [ 'low', 'medium', 'full' ];
const TAKE = [ [ 'lower_limb', [ 'hip_bone_r' ] ], [ 'vertebral_column', [ 'sacrum', 'coccyx' ] ] ];
const ORDER = [ 'hip_bone_r', 'hip_bone_l', 'sacrum', 'coccyx' ];
fs.mkdirSync( path.join( ROOT, 'models/pelvis' ), { recursive: true } );
const report = {};

for ( const level of LEVELS ) {
  // read each home model, keep the wanted parts' arrays
  const parts = new Map();
  for ( const [ region, ids ] of TAKE ) {
    const doc = await io.read( path.join( ROOT, `models/${ region }/${ region }_${ level }.glb` ) );
    for ( const node of doc.getRoot().listNodes() ) {
      if ( ! ids.includes( node.getName() ) ) continue;
      const prim = node.getMesh().listPrimitives()[ 0 ];
      const attrs = {};
      for ( const s of prim.listSemantics() ) {
        const a = prim.getAttribute( s );
        attrs[ s ] = { array: a.getArray().slice(), type: a.getType(), normalized: a.getNormalized() };
      }
      parts.set( node.getName(), { attrs, index: prim.getIndices().getArray().slice() } );
    }
  }
  // the left hip bone: the right one mirrored
  const r = parts.get( 'hip_bone_r' );
  const l = { attrs: {}, index: r.index.slice() };
  for ( const [ s, a ] of Object.entries( r.attrs ) ) {
    const array = a.array.slice();
    if ( s === 'POSITION' || s === 'NORMAL' || s === '_SNORMAL' ) for ( let i = 0; i < array.length; i += 3 ) array[ i ] = - array[ i ];
    l.attrs[ s ] = { ...a, array };
  }
  for ( let i = 0; i < l.index.length; i += 3 ) { const t = l.index[ i + 1 ]; l.index[ i + 1 ] = l.index[ i + 2 ]; l.index[ i + 2 ] = t; }
  parts.set( 'hip_bone_l', l );

  // write a new file in the homes' own form: one scene, one node per part (extras.part_id), material "bone"
  const { Document } = await import( '@gltf-transform/core' );
  const doc = new Document();
  doc.getRoot().getAsset().copyright = 'From Z-Anatomy (CC BY-SA 4.0) and BodyParts3D, (c) DBCLS (CC BY-SA 2.1 Japan). Modified. CC BY-SA 4.0.';
  const buffer = doc.createBuffer();
  const material = doc.createMaterial( 'bone' );
  const scene = doc.createScene( 'pelvis' );
  report[ level ] = {};
  for ( const id of ORDER ) {
    const p = parts.get( id );
    const prim = doc.createPrimitive().setMaterial( material );
    for ( const s of [ 'POSITION', 'NORMAL', 'COLOR_0', '_SNORMAL', '_AUX' ] ) {
      const a = p.attrs[ s ];
      if ( ! a ) continue;
      prim.setAttribute( s, doc.createAccessor().setType( a.type ).setArray( a.array ).setNormalized( a.normalized ).setBuffer( buffer ) );
    }
    prim.setIndices( doc.createAccessor().setType( 'SCALAR' ).setArray( p.index ).setBuffer( buffer ) );
    const mesh = doc.createMesh( id ).addPrimitive( prim );
    scene.addChild( doc.createNode( id ).setMesh( mesh ).setExtras( { part_id: id } ) );
    const pos = p.attrs.POSITION.array;
    const min = [ Infinity, Infinity, Infinity ], max = [ - Infinity, - Infinity, - Infinity ];
    for ( let i = 0; i < pos.length; i += 3 ) for ( let k = 0; k < 3; k++ ) { min[ k ] = Math.min( min[ k ], pos[ i + k ] ); max[ k ] = Math.max( max[ k ], pos[ i + k ] ); }
    report[ level ][ id ] = { triangles: p.index.length / 3, vertices: pos.length / 3, bbox: { min, max } };
  }
  doc.getRoot().setDefaultScene( scene );
  const out = path.join( ROOT, `models/pelvis/pelvis_${ level }.glb` );
  await io.write( out, doc );
  report[ level ].bytes = fs.statSync( out ).size;
}
fs.writeFileSync( path.join( ROOT, 'tools/pelvis/models_report.json' ), JSON.stringify( report, null, 1 ) );
console.log( JSON.stringify( Object.fromEntries( LEVELS.map( ( l ) => [ l, report[ l ].bytes ] ) ) ) );
