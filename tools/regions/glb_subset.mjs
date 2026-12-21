// Keep only some parts of a region's GLB (the textbook region split, 2026-12-19): the nodes whose part id is
// listed, every other node, its mesh and the data only it used are dropped. Same vertex layout as the
// other builders (SEPARATE: three.js shows garbage otherwise).
//   node tools/regions/glb_subset.mjs IN.glb OUT.glb ids.json      (needs @gltf-transform/core: GT_NODE_MODULES)
import { createRequire } from 'node:module';
import path from 'node:path';
import fs from 'node:fs';

const [ inp, out, idsFile ] = process.argv.slice( 2 );
const req = createRequire( path.join( process.env.GT_NODE_MODULES || '/tmp/gt/node_modules', 'x.js' ) );
const { NodeIO, VertexLayout } = req( '@gltf-transform/core' );
const io = new NodeIO().setVertexLayout( VertexLayout.SEPARATE );
const keep = new Set( JSON.parse( fs.readFileSync( idsFile, 'utf8' ) ) );
const doc = await io.read( inp );
const root = doc.getRoot();
const found = new Set();
for ( const node of root.listNodes() ) {
  const id = node.getExtras()?.part_id || node.getName();
  if ( ! node.getMesh() ) continue;
  if ( keep.has( id ) ) { found.add( id ); continue; }
  const mesh = node.getMesh();
  node.dispose();
  if ( ! mesh.listParents().some( ( p ) => p.propertyType === 'Node' ) ) {
    for ( const prim of mesh.listPrimitives() ) {
      const used = [ prim.getIndices(), ...prim.listAttributes() ].filter( Boolean );
      prim.dispose();
      for ( const a of used ) if ( ! a.listParents().some( ( p ) => p.propertyType === 'Primitive' ) ) a.dispose();
    }
    mesh.dispose();
  }
}
for ( const m of root.listMaterials() ) if ( ! m.listParents().some( ( p ) => p.propertyType === 'Primitive' ) ) m.dispose();
const missing = [ ...keep ].filter( ( id ) => ! found.has( id ) );
if ( missing.length ) { console.error( 'not in ' + inp + ': ' + missing.join( ', ' ) ); process.exit( 1 ); }
await io.write( out, doc );
const vertices = root.listMeshes().reduce( ( n, m ) => n + m.listPrimitives().reduce( ( k, pr ) => k + pr.getAttribute( 'POSITION' ).getCount(), 0 ), 0 );
console.log( JSON.stringify( { out, parts: found.size, vertices, bytes: fs.statSync( out ).size } ) );
