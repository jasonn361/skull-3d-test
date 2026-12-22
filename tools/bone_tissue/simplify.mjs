// A surface drawn with fewer triangles. No corner is moved, only left out, so that each one keeps the direction it had on the
// fine surface (called by tooth_cut.py: lean()). Border edges stay as they are.
// stdin: the numbers of corners and triangles (uint32 x 2), how far the surface may go astray (float32), the corners
// (float32 x 3 each), the triangles (uint32 x 3 each). stdout: the triangles that are left (uint32 x 3 each).
import { createRequire } from 'node:module';
import path from 'node:path';
import fs from 'node:fs';
let mo;
try { mo = await import( 'meshoptimizer' ); }
catch { mo = await import( createRequire( path.join( process.env.GT_MODULES || '/tmp/gt/', 'x.js' ) ).resolve( 'meshoptimizer' ) ); }
const { MeshoptSimplifier } = mo;
await MeshoptSimplifier.ready;
const b = fs.readFileSync( 0 ), take = ( A, at, n ) => new A( b.buffer.slice( b.byteOffset + at, b.byteOffset + at + n * 4 ) );
const [ corners, triangles ] = take( Uint32Array, 0, 2 ), [ astray ] = take( Float32Array, 8, 1 );
const P = take( Float32Array, 12, corners * 3 ), I = take( Uint32Array, 12 + corners * 12, triangles * 3 );
const [ out ] = MeshoptSimplifier.simplify( I, P, 3, 0, astray, [ 'LockBorder', 'ErrorAbsolute' ] );
process.stdout.write( new Uint8Array( out.buffer, out.byteOffset, out.byteLength ) );
