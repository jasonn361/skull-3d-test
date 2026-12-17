// The view "Chi dưới + cơ" (leg + muscles, 2026-12-17): its ghost, the faint left leg (bones only), the WHOLE lower
// limb ghost incl. the hip bone (this view has only the right hip bone), mirrored. Adapted from tools/leg_pelvis_view.
// The pelvis view already draws both hip bones for real, so the ghost is the lower limb's own ghost
// (models/lower_limb/lower_limb_ghost.glb, the right leg's low-level bones in one mesh) without its hip
// bone (the connected piece that matches the hip bone's box), mirrored onto the left (x -> -x, each
// triangle's corners swapped so it still faces out). Stored where it stands: the view's ghost is fixed.
// Run: GT_NODE_MODULES=/tmp/gt node tools/muscles/build_ghost.mjs  (a folder with @gltf-transform/core installed)
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import fs from 'node:fs';

const ROOT = path.resolve( path.dirname( fileURLToPath( import.meta.url ) ), '../..' );
const req = createRequire( process.env.GT_NODE_MODULES ? path.join( process.env.GT_NODE_MODULES, 'x.js' ) : path.join( ROOT, 'tools/pelvis/package.json' ) );
const { NodeIO, VertexLayout, Document } = req( '@gltf-transform/core' );
const io = new NodeIO().setVertexLayout( VertexLayout.SEPARATE );
const src = await io.read( path.join( ROOT, 'models/lower_limb/lower_limb_ghost.glb' ) );
const prim = src.getRoot().listMeshes()[ 0 ].listPrimitives()[ 0 ];
const pos = prim.getAttribute( 'POSITION' ).getArray();
const index = prim.getIndices().getArray();
const man = JSON.parse( fs.readFileSync( path.join( ROOT, 'models/lower_limb/manifest.json' ), 'utf8' ) );
const hip = man.parts.find( ( p ) => p.id === 'hip_bone_r' ).bbox;

// connected pieces (union-find over the triangles' corners)
const n = pos.length / 3, up = new Int32Array( n ).map( ( _, i ) => i );
const root = ( i ) => { while ( up[ i ] !== i ) { up[ i ] = up[ up[ i ] ]; i = up[ i ]; } return i; };
for ( let t = 0; t < index.length; t += 3 ) for ( const k of [ 1, 2 ] ) { const a = root( index[ t ] ), b = root( index[ t + k ] ); if ( a !== b ) up[ a ] = b; }
const box = new Map();
for ( let i = 0; i < n; i++ ) {
  const r = root( i ), b = box.get( r ) || box.set( r, { min: [ Infinity, Infinity, Infinity ], max: [ -Infinity, -Infinity, -Infinity ] } ).get( r );
  for ( let k = 0; k < 3; k++ ) { b.min[ k ] = Math.min( b.min[ k ], pos[ i * 3 + k ] ); b.max[ k ] = Math.max( b.max[ k ], pos[ i * 3 + k ] ); }
}
const near = ( a, b ) => a.every( ( v, k ) => Math.abs( v - b[ k ] ) < 0.003 );
const drop = new Set( [ ...box ].filter( ( [ , b ] ) => near( b.min, hip.min ) && near( b.max, hip.max ) ).map( ( [ r ] ) => r ) );
drop.clear(); // this view keeps the hip bone

// keep the rest, renumbered, mirrored
const keep = new Int32Array( n ).fill( -1 );
const outPos = [];
for ( let i = 0; i < n; i++ ) if ( ! drop.has( root( i ) ) ) { keep[ i ] = outPos.length / 3; outPos.push( - pos[ i * 3 ], pos[ i * 3 + 1 ], pos[ i * 3 + 2 ] ); }
const outIdx = [];
for ( let t = 0; t < index.length; t += 3 ) {
  if ( keep[ index[ t ] ] < 0 ) continue;
  outIdx.push( keep[ index[ t ] ], keep[ index[ t + 2 ] ], keep[ index[ t + 1 ] ] );
}
const doc = new Document();
doc.getRoot().getAsset().copyright = src.getRoot().getAsset().copyright || 'From Z-Anatomy (CC BY-SA 4.0) and BodyParts3D, (c) DBCLS (CC BY-SA 2.1 Japan). Modified. CC BY-SA 4.0.';
const buffer = doc.createBuffer();
const p = doc.createPrimitive()
  .setAttribute( 'POSITION', doc.createAccessor().setType( 'VEC3' ).setArray( new Float32Array( outPos ) ).setBuffer( buffer ) )
  .setIndices( doc.createAccessor().setType( 'SCALAR' ).setArray( outPos.length / 3 > 65535 ? new Uint32Array( outIdx ) : new Uint16Array( outIdx ) ).setBuffer( buffer ) );
const scene = doc.createScene( 'leg_muscles_view_ghost' );
scene.addChild( doc.createNode( 'leg_muscles_view_ghost' ).setMesh( doc.createMesh( 'leg_muscles_view_ghost' ).addPrimitive( p ) ) );
doc.getRoot().setDefaultScene( scene );
fs.mkdirSync( path.join( ROOT, 'models/leg_muscles_view' ), { recursive: true } );
const out = path.join( ROOT, 'models/leg_muscles_view/leg_muscles_view_ghost.glb' );
await io.write( out, doc );
console.log( JSON.stringify( { triangles: outIdx.length / 3, bytes: fs.statSync( out ).size } ) );
