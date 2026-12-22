// Is the parts list of every view a proper one? The app joins the parts trees of a view's regions and layers (js/joined.js)
// and reads the result strictly (js/tree.js checkTree): one heading with two layers of a kind, or one part missing, and the
// whole list falls back to plain groups by class, without a word. Skull + muscles did so for days (the neck's muscles came
// in two layers under one "Neck", 2026-12-22). Every single region, every pair and all of them together are read here with
// every choice of layers, by the app's own code, no browser:
//   node tests/parts_trees.mjs [site folder]
import fs from 'node:fs'; import path from 'node:path'; import vm from 'node:vm'; import { fileURLToPath, pathToFileURL } from 'node:url';

const site = path.resolve( process.argv[ 2 ] || path.join( path.dirname( fileURLToPath( import.meta.url ) ), '..' ) ), app = ( f ) => import( pathToFileURL( path.join( site, 'js', f ) ) );
const read = ( f ) => fs.readFileSync( path.join( site, f ), 'utf8' ), REG = JSON.parse( read( 'index.html' ).match( /var REG = (\{.*?\}); \/\/ registry/ )[ 1 ] );
const page = { window: {} }; vm.createContext( page ); vm.runInContext( read( 'js/mix.js' ), page );
const Mix = page.window.SkullMix, { joinJson } = await app( 'joined.js' ), { checkTree } = await app( 'tree.js' );

const files = new Map(), json = ( f ) => { if ( ! files.has( f ) ) files.set( f, JSON.parse( read( f ) ) ); return files.get( f ); };
const region = ( id ) => REG.regions.find( ( r ) => r.id === id );
const bases = REG.regions.filter( ( r ) => r.status === 'ready' && ! r.members ).map( ( r ) => r.id );
const layers = [ ...new Set( REG.regions.flatMap( ( r ) => r.layers || [] ) ) ].filter( ( l ) => l !== 'tooth' && l !== 'cartilage' );
const wrong = new Map(); let n = 0;
const look = ( name, ids, joined = true ) => {
  n ++;
  const trees = ids.map( ( id ) => structuredClone( json( `content/${ id }/tree.json` ) ) ), parts = new Map( ids.flatMap( ( id ) => json( region( id ).manifest || `models/${ id }/manifest.json` ).parts ).map( ( p ) => [ p.id, p ] ) );
  if ( ! checkTree( joinJson( trees ), { parts: [ ...parts.values() ] }, joined ) ) wrong.set( name, ids );
};
for ( const id of bases ) look( id + ' alone', [ id, ...( region( id ).with || [] ) ], !! region( id ).with );
for ( const set of [ ...bases.map( ( r ) => [ r ] ), ...bases.flatMap( ( r, i ) => bases.slice( i + 1 ).map( ( q ) => [ r, q ] ) ), bases ] ) for ( let m = 1; m < 1 << layers.length; m ++ ) {
  const on = layers.filter( ( _, i ) => m >> i & 1 ), ids = Mix.membersOf( REG, set, on );
  if ( ids.length ) look( set.join( ' + ' ) + ': ' + on.join( ', ' ), ids );
}
for ( const [ name, ids ] of [ ...wrong ].slice( 0, 12 ) ) console.log( 'NO TREE', name, '(' + ids.join( ' ' ) + ')' );
console.log( `${ n } views, ${ wrong.size } whose parts list falls back to plain groups` );
console.log( wrong.size ? 'PARTS TREES: FAIL' : 'PARTS TREES: PASS' );
process.exit( wrong.size ? 1 : 0 );
