// Is the parts list of every view a proper one? The app joins the parts trees of a view's regions and layers (js/joined.js)
// and reads the result strictly (js/tree.js checkTree): one heading with two layers of a kind, or one part missing, and the
// whole list falls back to plain groups by class, without a word. Skull + muscles did so for days (the neck's muscles came
// in two layers under one "Neck", 2026-12-22). Every single region and every choice of regions are read here with
// every choice of layers, by the app's own code, no browser:
//   node tests/parts_trees.mjs [site folder]
// (2026-12-28) A list may differ by language ("langs" on a heading or a part, js/joined.js treeIn): a view with such a list is read
// once in each. A heading of one language has its name in both all the same: a note on it is listed on the other's page too.
import fs from 'node:fs'; import path from 'node:path'; import vm from 'node:vm'; import { fileURLToPath, pathToFileURL } from 'node:url';

const site = path.resolve( process.argv[ 2 ] || path.join( path.dirname( fileURLToPath( import.meta.url ) ), '..' ) ), app = ( f ) => import( pathToFileURL( path.join( site, 'js', f ) ) );
const read = ( f ) => fs.readFileSync( path.join( site, f ), 'utf8' ), REG = JSON.parse( read( 'index.html' ).match( /var REG = (\{.*?\}); \/\/ registry/ )[ 1 ] );
const page = { window: {} }; vm.createContext( page ); vm.runInContext( read( 'js/mix.js' ), page );
const Mix = page.window.SkullMix, { listIn, hasLangs } = await app( 'joined.js' ), { checkTree } = await app( 'tree.js' );

const files = new Map(), json = ( f ) => { if ( ! files.has( f ) ) files.set( f, JSON.parse( read( f ) ) ); return files.get( f ); };
const region = ( id ) => REG.regions.find( ( r ) => r.id === id );
const bases = REG.regions.filter( ( r ) => r.status === 'ready' && ! r.members ).map( ( r ) => r.id );
const layers = [ ...new Set( REG.regions.flatMap( ( r ) => r.layers || [] ) ) ].filter( ( l ) => l !== 'tooth' && l !== 'cartilage' );
const wrong = new Map(); let n = 0;
const look = ( name, ids, joined = true, own = null ) => { // own: the view's own list files, where it has them
  n ++;
  const trees = [ own || ids.map( ( id ) => region( id ).tree || `content/${ id }/tree.json` ) ].flat().map( ( f ) => structuredClone( json( f ) ) ), langs = trees.some( hasLangs ) ? [ 'vi', 'en' ] : [ 'vi' ], parts = new Map( ids.flatMap( ( id ) => json( region( id ).manifest || `models/${ id }/manifest.json` ).parts ).map( ( p ) => [ p.id, p ] ) );
  for ( const lang of langs ) if ( ! checkTree( listIn( trees, lang ), { parts: [ ...parts.values() ] }, joined ) ) wrong.set( name + ( langs.length > 1 ? ', ' + lang : '' ), ids );
};
for ( const id of bases ) look( id + ' alone', [ id, ...( region( id ).with || [] ) ], !! region( id ).with );
const picks = bases.filter( ( id ) => ! Mix.alone( REG, id ) ); // (the regions that can be shown together)
for ( const set of Array.from( { length: ( 1 << picks.length ) - 1 }, ( _, m ) => picks.filter( ( _, i ) => ( m + 1 ) >> i & 1 ) ) ) for ( let m = 1; m < 1 << layers.length; m ++ ) {
  // (2026-12-22: the view as the page makes it, its files in its order: read in another order, the arm's and the head's muscles
  // with their ligaments passed here while the app fell back)
  const on = layers.filter( ( _, i ) => m >> i & 1 ), id = Mix.resolve( REG, set, on ), view = id && ( region( id ) || Mix.synth( REG, id ) );
  if ( view?.members?.length ) look( set.join( ' + ' ) + ': ' + on.join( ', ' ), view.members, true, view.tree );
}
const bare = ( n ) => ( n.langs && n.children && ! ( n.label?.vi && n.label?.en ) ? [ n.id ] : [] ).concat( ( n.children || n.nodes || [] ).flatMap( bare ) );
for ( const [ f, d ] of files ) if ( d.nodes ) for ( const id of bare( d ) ) wrong.set( f + ': the heading ' + id + ' of one language needs its name in both', [] );
for ( const [ name, ids ] of [ ...wrong ].slice( 0, 12 ) ) console.log( 'NO TREE', name, '(' + ids.join( ' ' ) + ')' );
console.log( `${ n } views, ${ wrong.size } whose parts list falls back to plain groups` );
console.log( wrong.size ? 'PARTS TREES: FAIL' : 'PARTS TREES: PASS' );
process.exit( wrong.size ? 1 : 0 );
