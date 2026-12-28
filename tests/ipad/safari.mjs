#!/usr/bin/env node
// The iPad checks in Safari's engine (WebKit), several at a time.
//
//   node tests/ipad/safari.mjs [--site DIR | --url URL] [--out DIR] [--lanes 3] [--all]
//
// Without --all: the checks of a release (GATE), about 10 minutes on 4 cores with nothing else running.
// --all: every check that can say something there (the weekly sweep), about an hour.
// A check that fails is run once more, alone: this engine is slow under load here, and a finger's tap that takes
// too long is no tap. It counts as failed when it fails alone too; what passed only then is named.
// Exit code 0 = passed, 1 = something failed, 2 = could not run. The last line is "SAFARI TESTS: PASS" or "... FAIL".
import fs from 'node:fs';
import path from 'node:path';
import { spawn, spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { CHECKS } from './checks.mjs';

const args = process.argv.slice( 2 ), HERE = path.dirname( fileURLToPath( import.meta.url ) );
// What hangs on the engine: layout and text, menus, touches, the notes and their storage, the lists.
const GATE = [ 'fit', 'notesbar', 'search', 'soon', 'notes', 'round', 'review', 'relations', 'exam', 'fillin', 'narrow', 'view3d', 'language',
  'rail', 'cardtext', 'spreadearly', 'besidelist', 'mynotes', 'card', 'menus', 'looks', 'boot' ];
// These want the machine to themselves: they time the page. (A release runs the first only.)
const ALONE = args.includes( '--all' ) ? [ 'holds', 'perf', 'tapfirst', 'selftime' ] : [ 'holds' ];
// These fail here for the test machine's sake, not the app's.
const NOT_HERE = {
  together: 'compares pictures dot by dot; this machine\'s drawing for WebKit rounds a colour by 1 or 2 of 255 differently',
  lighter: 'the same', perfbig: 'the same, and its budgets in ms are for Chrome\'s drawing',
  spreadall: 'its own measuring (spread_fn.mjs, ahead) goes wrong in one run of three once WebKit has compiled it; the app\'s plans are ' +
    'the same there every time, and the same as in Chrome (2026-12-28: 290 plans, five times over)',
};

const opt = ( name, dflt ) => { const i = args.indexOf( '--' + name ); return i < 0 ? dflt : args[ i + 1 ]; };
const from = opt( 'url' ) ? [ '--url', opt( 'url' ) ] : [ '--site', path.resolve( opt( 'site', path.join( HERE, '..', '..' ) ) ) ];
const out = path.resolve( opt( 'out', path.join( HERE, 'results', 'safari-' + new Date().toISOString().replace( /[:.]/g, '-' ).slice( 0, 19 ) ) ) );
const known = new Set( CHECKS.map( ( c ) => c.id ) );
const ids = ( args.includes( '--all' ) ? [ ...known ].filter( ( id ) => ! NOT_HERE[ id ] && ! ALONE.includes( id ) ) : GATE );
const gone = [ ...GATE, ...ALONE, ...Object.keys( NOT_HERE ) ].filter( ( id ) => ! known.has( id ) );
if ( gone.length ) { console.error( 'No such check any more: ' + gone.join( ', ' ) + ' (lists in tests/ipad/safari.mjs)' ); process.exit( 2 ); }

const got = spawnSync( 'bash', [ path.join( HERE, 'webkit.sh' ) ], { stdio: [ 'ignore', 'ignore', 'inherit' ] } );
if ( got.status !== 0 ) { console.log( 'SAFARI TESTS: FAIL (Safari\'s engine could not be set up)' ); process.exit( 2 ); }

fs.mkdirSync( out, { recursive: true } );
const run = ( id, dir = id ) => new Promise( ( done ) => {
  const t0 = Date.now(), p = spawn( process.execPath, [ path.join( HERE, 'run.mjs' ), ...from, '--only', id, '--out', path.join( out, dir ), '--browser', 'webkit' ] );
  let text = '';
  p.stdout.on( 'data', ( d ) => { text += d; } ); p.stderr.on( 'data', ( d ) => { text += d; } );
  const late = setTimeout( () => p.kill( 'SIGKILL' ), 20 * 60000 );
  p.on( 'close', ( code ) => {
    clearTimeout( late ); fs.writeFileSync( path.join( out, dir + '.log' ), text );
    console.log( ( code === 0 ? 'PASS ' : 'FAIL ' ) + dir + ' ' + Math.round( ( Date.now() - t0 ) / 1000 ) + ' s' );
    done( { id, pass: code === 0, why: text.split( '\n' ).filter( ( l ) => l.startsWith( '   x ' ) ) } );
  } );
} );
const left = [ ...ids ], first = [];
await Promise.all( Array.from( { length: Math.max( 1, + opt( 'lanes', 3 ) ) }, async () => { while ( left.length ) first.push( await run( left.shift() ) ); } ) );
const again = [], bad = [];
for ( const r of first.filter( ( x ) => ! x.pass ) ) { const s = await run( r.id, r.id + '-alone' ); ( s.pass ? again : bad ).push( s.pass ? r : s ); }
for ( const id of ALONE ) { const r = await run( id ); if ( ! r.pass ) bad.push( r ); }
for ( const r of again ) console.log( 'Passed only alone: ' + r.id + '\n' + r.why.join( '\n' ) );
for ( const r of bad ) console.log( 'FAILED ' + r.id + '\n' + r.why.join( '\n' ) );
const all = first.length + ALONE.length;
console.log( 'Logs and pictures: ' + out + '\nSAFARI TESTS: ' + ( bad.length ? 'FAIL' : 'PASS' ) + ' (' + ( all - bad.length ) + '/' + all + ' checks passed)' );
process.exit( bad.length ? 1 : 0 );
