#!/usr/bin/env node
// Release check: the answer the app writes out for a question (the list of misses after a test, the answer review) is
// that question's own right answer, in the page's language, never a raw id.
// (2026-12-22: "The acromion joins …" left unanswered was listed with the answer "acromion" instead of "clavicle", a
// tooth's number question with "tooth_11", 212 of 12,373 questions; and the pelvis view, which has no card of the femur,
// showed "femur" for "xương đùi" and marked the typed "xương đùi" wrong.)
//
// No browser: it loads the page's own modules and files and goes through every view of the picker (each region with each
// choice of its layers, then all regions with all layers), in both languages, and every question the app can ask there.
// What is right is asked of the app's judge (the option it marks right, the typed name it takes); its words are those on
// the option's button. The written answer must be exactly these, the same with and without an answer given.
// usage: node tools/right_answers/check.mjs [site folder]     -> "RIGHT ANSWERS: PASS|FAIL", exit code 0 | 1
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';
import { registerHooks } from 'node:module';
import { fileURLToPath, pathToFileURL } from 'node:url';

const ROOT = path.resolve( process.argv[ 2 ] || path.join( path.dirname( fileURLToPath( import.meta.url ) ), '..', '..' ) );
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
const [ { sectionFromRegion }, { joinJson }, { SectionContent }, { makeReview }, { answerLine, askedLine }, { initText, setLang, t } ] =
  await Promise.all( [ 'sections', 'joined', 'content', 'progress', 'exam', 'i18n' ].map( ( m ) => import( fileUrl( 'js/' + m + '.js' ) ) ) );

const cache = new Map();
const readOne = ( f ) => { if ( ! cache.has( f ) ) cache.set( f, JSON.parse( fs.readFileSync( path.join( ROOT, f ), 'utf8' ) ) ); return cache.get( f ); };
const read = ( url ) => ( Array.isArray( url ) ? joinJson( url.map( readOne ) ) : readOne( url ) );

// every view of the picker
const Mix = globalThis.SkullMix, region = ( id ) => registry.regions.find( ( r ) => r.id === id );
const choices = ( list ) => list.reduce( ( out, x ) => out.concat( out.map( ( y ) => [ ...y, x ] ) ), [ [] ] ).slice( 1 );
const bases = registry.regions.filter( ( r ) => Mix.isBase( r ) ).map( ( r ) => r.id );
const views = new Set( bases.flatMap( ( id ) => ( Mix.alone( region( id ) ) ? [ id ] : choices( Mix.layersOf( registry, id ) ).map( ( layers ) => Mix.resolve( registry, [ id ], layers ) ) ) ) );
views.add( Mix.resolve( registry, bases.filter( ( id ) => ! Mix.alone( region( id ) ) ), Mix.LAYERS ) );

const faults = new Map(); // question id -> the first thing wrong with it
let looked = 0;
const ids = new Set();
for ( const id of views ) {
  Mix.ensure( registry, id );
  const section = sectionFromRegion( region( id ) ), manifest = read( section.manifestUrl );
  const content = new SectionContent( read( section.cardsUrl ), read( section.factsUrl ), read( section.tipsUrl ), null );
  for ( const lang of [ 'vi', 'en' ] ) {
    setLang( lang );
    initText( manifest.ui_text, section.modelStrings );
    const { engine } = makeReview( { tree: read( section.treeUrl ), content, questions: read( section.questionsUrl ), manifest, section, store: {} } );
    for ( const q of engine.q.values() ) {
      looked ++;
      ids.add( q.id );
      const say = ( what ) => { if ( ! faults.has( q.id ) ) faults.set( q.id, id + ' ' + lang + ', ' + q.id + ': ' + what ); };
      const view = engine.view( q ), listed = answerLine( engine, view, null );
      // the option buttons' words, and the ones the judge marks right
      const named = ( v ) => new Map( v.options.map( ( o ) => [ o.key, o.names?.[ lang ] || '' ] ) );
      const right = ( x ) => { const n = named( engine.view( x ) ); return [ ...n ].filter( ( [ key ] ) => engine.judge( x, { pick: key } ).ok ).map( ( [ , name ] ) => name ); };
      if ( view.options ) for ( const [ key, name ] of named( view ) ) if ( ! name ) say( 'the option ' + key + ' has no name' );
      let want = [], verdict = null;
      if ( q.kind === 'mcq' || ( q.kind === 'name_it' && view.options ) ) {
        want = right( q );
        verdict = engine.judge( q, { pick: view.options[ 0 ].key } );
        if ( want.length !== 1 ) say( want.length + ' options are marked right' );
      } else if ( q.kind === 'true_false' ) {
        verdict = engine.judge( q, { pick: true } );
        want = [ verdict.ok ? t( 'q_true' ) : t( 'q_false' ) + ' (' + right( engine.question( q.base ) ) + ')' ];
      } else if ( q.kind === 'choose_all' ) {
        verdict = engine.judge( q, { picks: q.right } );
        if ( ! verdict.ok ) say( 'choosing its right options is not marked right' );
        want = q.right.map( ( key ) => named( view ).get( key ) );
      } else if ( q.kind === 'point_it' ) {
        verdict = engine.judge( q, { tap: { part: view.mark.parts[ 0 ], landmark: q.item, dist: 0, area: q.item } } );
        if ( ! verdict.ok ) say( 'a tap on its own place is not marked right' );
        want = [ view.names?.[ lang ] || '' ];
      } else { // typed: every name listed is taken when she types it
        verdict = engine.judge( q, { show: true } );
        if ( ! verdict.valid ) verdict = engine.judge( q, { typed: listed } );
        want = q.template === 'number' && q.kind === 'fill' ? verdict.right : verdict.right.map( ( key ) => engine.answerName( q.id, key )?.[ lang ] || '' );
        for ( const name of want ) if ( ! engine.judge( q, { typed: name } ).ok ) say( 'typing "' + name + '" is not marked right' );
      }
      if ( ! want.length || want.some( ( name ) => ! name ) ) say( 'its right answer has no name' );
      if ( listed !== want.join( ', ' ) ) say( 'the list says "' + listed + '", the right answer is "' + want.join( ', ' ) + '"' );
      if ( answerLine( engine, view, verdict ) !== listed ) say( 'the list says "' + listed + '" without an answer and "' + answerLine( engine, view, verdict ) + '" with one' );
      const asked = askedLine( engine, view );
      if ( ! asked || /\{\w+\}|undefined|\bq_[a-z]/.test( asked ) || ( /[._]/.test( q.item ) && asked.includes( q.item ) ) ) say( 'its question is listed as "' + asked + '"' );
    }
  }
}
for ( const line of [ ...faults.values() ].slice( 0, 40 ) ) console.log( line );
if ( faults.size > 40 ) console.log( '... and ' + ( faults.size - 40 ) + ' more' );
console.log( views.size + ' views, ' + ids.size + ' questions, looked at ' + looked + ' times' );
console.log( 'RIGHT ANSWERS: ' + ( faults.size || ! ids.size ? 'FAIL (' + faults.size + ' questions)' : 'PASS' ) );
process.exit( faults.size || ! ids.size ? 1 : 0 );
