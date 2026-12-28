// The names of a choice of regions and layers (js/mix.js nameOf, titleOf, listOf; person, 2026-12-28): one keeps its name,
// several are counted, all are "Whole body" and "all layers". Every choice of regions with every choice of layers is
// named here, in both languages: no "+", and never longer than the longest name of one region with its layer.
//     node tests/region_names.mjs        no browser; exit 0 pass / 1 fail; last line "REGION NAMES: PASS|FAIL"
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve( path.dirname( fileURLToPath( import.meta.url ) ), '..' );
const box = {};
vm.runInNewContext( fs.readFileSync( path.join( ROOT, 'js', 'mix.js' ), 'utf8' ), box );
const M = box.SkullMix;
const reg = JSON.parse( fs.readFileSync( path.join( ROOT, 'index.html' ), 'utf8' ).match( /var REG = (\{.*?\}); \/\/ registry/ )[ 1 ] );
let failed = 0;
const ok = ( good, name, detail = '' ) => { if ( ! good ) failed ++; console.log( ( good ? '  ok   ' : '  FAIL ' ) + name + ( good || ! detail ? '' : ': ' + detail ) ); };

const base = reg.regions.filter( ( r ) => M.isBase( r ) && ! M.alone( r ) ).map( ( r ) => r.id );
const labelOf = ( id ) => reg.regions.find( ( r ) => r.id === id ).label;
const subsets = ( list ) => list.reduce( ( all, x ) => [ ...all, ...all.map( ( s ) => [ ...s, x ] ) ], [ [] ] ).filter( ( s ) => s.length );
const layersOf = ( ids ) => M.LAYERS.filter( ( l ) => ids.some( ( id ) => M.layersOf( reg, id ).includes( l ) ) );

const wrong = { plus: [], count: [], one: [], all: [], long: [], same: [], list: [] };
let n = 0;
for ( const ids of subsets( base ) ) {
  const have = layersOf( ids );
  const list = M.listOf( reg, ids );
  if ( ids.some( ( id ) => ! list.en.toLowerCase().includes( labelOf( id ).en.toLowerCase() ) || ! list.vi.toLowerCase().includes( labelOf( id ).vi.toLowerCase() ) ) ) wrong.list.push( ids.join() );
  for ( const layers of subsets( have ) ) {
    n ++;
    const made = M.resolve( reg, ids, layers ), name = M.nameOf( reg, ids, layers ), entry = made && ( reg.regions.find( ( r ) => r.id === made ) || M.synth( reg, made ) );
    const key = ids.join( '+' ) + ' / ' + layers.join( '+' );
    for ( const l of [ 'vi', 'en' ] ) {
      const [ where, what = '' ] = name[ l ].split( ' · ' );
      if ( / \+ /.test( name[ l ] ) ) wrong.plus.push( key );
      if ( name[ l ].length > 32 ) wrong.long.push( key + ' = ' + name[ l ] );
      // the view that opens says the same (the ready ones have it written down: tools/regions/check.mjs)
      if ( entry?.label?.[ l ] !== name[ l ] ) wrong.same.push( key + ' = ' + entry?.label?.[ l ] + ', not ' + name[ l ] );
      if ( ids.length === 1 ? where !== labelOf( ids[ 0 ] )[ l ] : ids.length === base.length ? where !== { vi: 'Toàn thân', en: 'Whole body' }[ l ] : ! where.startsWith( ids.length + ' ' ) ) wrong.count.push( key + ' = ' + where );
      if ( layers.length === 1 && ( layers[ 0 ] === 'bone' ) !== ( what === '' ) ) wrong.one.push( key + ' = ' + what );
      if ( layers.length > 1 && ( layers.length === have.length ? what !== { vi: 'mọi lớp', en: 'all layers' }[ l ] : ! what.startsWith( layers.length + ' ' ) ) ) wrong.all.push( key + ' = ' + what );
    }
  }
}
const tell = ( list ) => list.length + ', ' + list.slice( 0, 4 ).join( ' | ' );
ok( base.length >= 6 && n > 500, `${ base.length } regions, ${ n } choices of regions and layers named` );
ok( ! wrong.plus.length, 'no name joins regions or layers with "+"', tell( wrong.plus ) );
ok( ! wrong.count.length, 'one region keeps its name, several are counted, all are the whole body', tell( wrong.count ) );
ok( ! wrong.one.length, 'one layer is named, the bones alone are not', tell( wrong.one ) );
ok( ! wrong.all.length, 'several layers are counted, all of them are "all layers"', tell( wrong.all ) );
ok( ! wrong.long.length, 'no name is longer than 32 letters', tell( wrong.long ) );
ok( ! wrong.same.length, 'the view a choice opens has that name', tell( wrong.same ) );
ok( ! wrong.list.length, 'the list for a screen reader names every region', tell( wrong.list ) );
const all = { regions: base, layers: layersOf( base ) };
for ( const [ ids, layers ] of [ [ [ 'upper_limb' ], [ 'bone' ] ], [ [ 'upper_limb' ], [ 'muscle' ] ], [ [ 'upper_limb' ], [ 'bone', 'muscle' ] ], [ [ 'upper_limb', 'thorax', 'skull' ], [ 'bone', 'muscle', 'nerve' ] ], [ all.regions, all.layers ] ] ) {
  const s = M.nameOf( reg, ids, layers );
  console.log( '       ' + s.vi + '  |  ' + s.en );
}
console.log( 'REGION NAMES: ' + ( failed ? 'FAIL' : 'PASS' ) );
process.exit( failed ? 1 : 0 );
