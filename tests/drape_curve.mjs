#!/usr/bin/env node
// Worked-out muscle shapes (js/muscle_drape.js) keep up with the bones between their written steps, close to both ends of a Play
// too. A made-up muscle lies along a bone that turns evenly, 20 degrees a step: wherever the Play stands, its far end, 30 cm from
// the joint, has to be where the bone's end is. (2026-12-23: the shapes left the first step and came to the last one at half their
// speed; the biceps trailed up to 8 mm behind the arm there and the aponeurosis at its end buckled.)
// Run: node tests/drape_curve.mjs   The last line is "DRAPE CURVE: PASS" or "DRAPE CURVE: FAIL".
import { MuscleDrape } from '../js/muscle_drape.js';

const STEP = 20 * Math.PI / 180, LONG = 0.3, N = 7;
const b64 = ( a ) => Buffer.from( Int16Array.from( a, Math.round ).buffer ).toString( 'base64' );
const at = Array.from( { length: N }, ( _, i ) => [ LONG * i / ( N - 1 ), 0.01 * ( i % 2 ), 0 ] );
const turned = ( [ x, y, z ], a ) => [ x * Math.cos( a ) - y * Math.sin( a ), x * Math.sin( a ) + y * Math.cos( a ), z ];
// steps: [ from rest to the start, from the start to the end ]; every step the same 20 degrees on
const file = ( steps, back ) => ( { steps, back, parts: { 'muscle.x_r': { n: N, p: b64( at.flat().map( ( v ) => v * 10000 ) ), f: b64( Array.from( { length: steps[ 0 ] + steps[ 1 ] }, ( _, k ) => {
  const a = ( k + 1 ) * STEP, c = Math.cos( a ), s = Math.sin( a );
  return at.map( ( p ) => [ ...[ c, - s, 0, s, c, 0, 0, 0, 1 ].map( ( v ) => v * 8192 ), ...turned( p, a ).map( ( v ) => v * 10000 ) ] ).flat();
} ).flat() ) } } } );
const point = () => ( { set( x, y, z ) { this.v = [ x, y, z ]; return this; } } );

let failed = 0;
// a Play from an end position to another, one that goes back to rest, one from rest, and with one step alone (a straight line, which
// cuts the bend by 5 mm in its middle at most)
for ( const [ steps, back, limit ] of [ [ [ 5, 6 ], false, 0.001 ], [ [ 7, 0 ], true, 0.001 ], [ [ 0, 4 ], false, 0.001 ], [ [ 2, 2 ], false, 0.001 ], [ [ 1, 1 ], false, 0.005 ] ] ) {
  for ( const left of [ false, true ] ) {
    const d = new MuscleDrape( file( steps, back ), left ), [ A, B ] = steps, s = left ? - 1 : 1;
    let worst = 0, where = 0;
    for ( let i = A ? - 100 : 0; i <= 100; i ++ ) {
      const u = i / 100, turns = u <= 0 ? ( u + 1 ) * A : back ? ( 1 - u ) * A : A + u * B, P = point();
      d.pose( u ).point( left ? 'muscle.x_l' : 'muscle.x_r', null, { x: s * LONG, y: 0, z: 0 }, P );
      const [ x, y, z ] = turned( [ LONG, 0, 0 ], turns * STEP ), off = Math.hypot( P.v[ 0 ] - s * x, P.v[ 1 ] - y, P.v[ 2 ] - z );
      if ( off > worst ) { worst = off; where = u; }
    }
    const name = `${ A } steps to the start, ${ B } to the end${ back ? ', back the same way' : '' }${ left ? ', left' : '' }`;
    console.log( `${ worst > limit ? 'FAIL' : 'ok  ' } ${ name }: at most ${ ( worst * 1000 ).toFixed( 1 ) } mm off, at ${ where }` );
    if ( worst > limit ) failed ++;
  }
}
console.log( failed ? `DRAPE CURVE: FAIL (${ failed })` : 'DRAPE CURVE: PASS' );
process.exit( failed ? 1 : 0 );
