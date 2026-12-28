// node say.mjs FILE FROM COUNT: the results as notices of the run, which can be read through GitHub's API (ten a step, 4000 letters each)
// node say.mjs PICTURE.jpg FROM COUNT: a picture, as text
import fs from 'node:fs';
const [ , , file, from, count ] = process.argv, SIZE = 3600;
const text = ! fs.existsSync( file ) ? '' : /\.jpg$/.test( file ) ? fs.readFileSync( file ).toString( 'base64' ) : fs.readFileSync( file, 'utf8' );
const pieces = [];
for ( let i = 0; i < text.length; i += SIZE ) pieces.push( text.slice( i, i + SIZE ) );
const esc = ( s ) => s.replace( /%/g, '%25' ).replace( /\r/g, '%0D' ).replace( /\n/g, '%0A' );
pieces.slice( + from, + from + + count ).forEach( ( p, i ) => console.log( `::notice title=${ file.split( '/' ).at( - 1 ) } ${ + from + i + 1 }/${ pieces.length }::${ esc( p ) }` ) );
