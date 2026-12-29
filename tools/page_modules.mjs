// The page's own modules and files in Node, without a browser: for the release checks that go through every view of the
// region picker (tools/right_answers, tools/review_reach). Nothing is drawn; what the modules touch of a page when they
// load is stood in for here.
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';
import { registerHooks } from 'node:module';
import { fileURLToPath, pathToFileURL } from 'node:url';

// folder: the site (default: this repository). Call it once in a process.
export async function loadPage( folder ) {
  const ROOT = path.resolve( folder || path.join( path.dirname( fileURLToPath( import.meta.url ) ), '..' ) );
  const fileUrl = ( f ) => pathToFileURL( path.join( ROOT, f ) ).href;
  const page = fs.readFileSync( path.join( ROOT, 'index.html' ), 'utf8' );

  // what the modules expect of a page: its registry, its import map, and the few things they touch when they load
  const registry = JSON.parse( /var REG = (\{.*?\}); \/\/ registry/s.exec( page )[ 1 ] );
  const imports = JSON.parse( /<script type="importmap"[^>]*>([\s\S]*?)<\/script>/.exec( page )[ 1 ] ).imports;
  registerHooks( { resolve( spec, context, next ) {
    const k = Object.keys( imports ).filter( ( x ) => spec === x || ( x.endsWith( '/' ) && spec.startsWith( x ) ) ).sort( ( a, b ) => b.length - a.length )[ 0 ];
    return next( k ? fileUrl( imports[ k ] + spec.slice( k.length ) ) : spec, context );
  } } );
  globalThis.window = globalThis;
  globalThis.__skull = { registry, errors: [] };
  globalThis.document = { documentElement: { lang: '', classList: { add() {}, remove() {} } } };
  globalThis.location = { search: '' };
  vm.runInThisContext( fs.readFileSync( path.join( ROOT, 'js/mix.js' ), 'utf8' ) );
  const load = ( m ) => import( fileUrl( 'js/' + m + '.js' ) );
  const [ { sectionFromRegion }, { joinJson, listIn }, { SectionContent, loaded, parseAltNames }, { makeReview }, { initText, setLang } ] = await Promise.all( [ 'sections', 'joined', 'content', 'progress', 'i18n' ].map( load ) );

  const cache = new Map();
  const readOne = ( f ) => { if ( ! cache.has( f ) ) cache.set( f, JSON.parse( fs.readFileSync( path.join( ROOT, f ), 'utf8' ) ) ); return cache.get( f ); };
  const read = ( url ) => ( Array.isArray( url ) ? joinJson( url.map( readOne ) ) : readOne( url ) );

  loaded.altNames = parseAltNames( readOne( 'content/alt_names.json' ) );

  // every view of the picker: each region with each choice of its layers, then all regions with all layers
  const Mix = globalThis.SkullMix, region = ( id ) => registry.regions.find( ( r ) => r.id === id );
  const choices = ( list ) => list.reduce( ( out, x ) => out.concat( out.map( ( y ) => [ ...y, x ] ) ), [ [] ] ).slice( 1 );
  const bases = registry.regions.filter( ( r ) => Mix.isBase( r ) ).map( ( r ) => r.id );
  const mixed = bases.filter( ( id ) => ! Mix.alone( region( id ) ) );
  const everything = Mix.resolve( registry, mixed, Mix.LAYERS );
  const views = [ ...new Set( [ ...bases.flatMap( ( id ) => ( Mix.alone( region( id ) ) ? [ id ] : choices( Mix.layersOf( registry, id ) ).map( ( layers ) => Mix.resolve( registry, [ id ], layers ) ) ) ), everything ] ) ];
  // each region once, with all its layers
  const full = bases.map( ( id ) => ( Mix.alone( region( id ) ) ? id : Mix.resolve( registry, [ id ], Mix.layersOf( registry, id ) ) ) );

  // one view's files, read as the page reads them
  function open( id ) {
    Mix.ensure( registry, id );
    const section = sectionFromRegion( region( id ) );
    return { id, section, manifest: read( section.manifestUrl ), lists: [ section.treeUrl ].flat().map( readOne ), questions: read( section.questionsUrl ),
      content: new SectionContent( read( section.cardsUrl ), read( section.factsUrl ), read( section.tipsUrl ), null ) };
  }
  // its question engine and runner in a language ('vi', 'en'); opts: { store, now, zone, mode, landmarks }
  function review( v, lang, opts = {} ) {
    setLang( lang );
    initText( v.manifest.ui_text, v.section.modelStrings );
    return makeReview( { tree: listIn( v.lists, lang ), content: v.content, questions: v.questions, manifest: v.manifest, section: v.section, store: {}, ...opts } );
  }
  return { ROOT, registry, Mix, read, views, full, everything, open, review, load };
}
