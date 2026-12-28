#!/usr/bin/env node
// iPad release tests: taps through the app like a student on an iPad (portrait 810x1080 and
// landscape 1080x810, touch only) and fails if anything is broken.
//
//   node tests/ipad/run.mjs [--site DIR | --url URL] [--out DIR] [--only a,b] [--skip a,tag] [--orient portrait|landscape] [--browser webkit] [--gpu]
//
// --site  the folder that is published (default: this repository's root). It is served locally.
// --url   test an already-served site instead (for example the live app).
// --browser webkit: in Safari's engine, the one of every iPad (tests/ipad/README.md, "In Safari's engine").
// --skip  check ids or tags to leave out (tag "momentum": the flick-glide check).
// Exit code 0 = every check passed; 1 = something failed (block the release); 2 = the tests could not run.
// The last line of output is "IPAD TESTS: PASS" or "IPAD TESTS: FAIL"; the report (report.md,
// report.json, index.html with pictures) is written to --out.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import * as L from './lib.mjs';
import { CHECKS } from './checks.mjs';

const HERE = path.dirname( fileURLToPath( import.meta.url ) );
const args = process.argv.slice( 2 );
const opt = ( name, dflt ) => { const i = args.indexOf( '--' + name ); return i < 0 ? dflt : args[ i + 1 ]; };
const flag = ( name ) => args.includes( '--' + name );
const list = ( s ) => ( s ? s.split( ',' ).map( ( x ) => x.trim() ).filter( Boolean ) : [] );

const site = path.resolve( opt( 'site', path.join( HERE, '..', '..' ) ) );
const stamp = new Date().toISOString().replace( /[:.]/g, '-' ).slice( 0, 19 );
const out = path.resolve( opt( 'out', path.join( HERE, 'results', stamp ) ) );
const only = list( opt( 'only' ) ), skip = list( opt( 'skip' ) );
const orients = opt( 'orient' ) ? [ opt( 'orient' ) ] : [ 'portrait', 'landscape' ];

async function main() {
  fs.mkdirSync( out, { recursive: true } );
  let server = null, base = opt( 'url' );
  if ( ! base ) {
    if ( ! fs.existsSync( path.join( site, 'index.html' ) ) ) { console.error( 'No index.html in ' + site ); process.exit( 2 ); }
    server = await L.serve( site ); base = server.url;
  }
  if ( ! base.endsWith( '/' ) ) base += '/';
  const browser = await L.launch( opt( 'browser' ), flag( 'gpu' ) );
  console.log( 'Testing ' + base + ( server ? ' (serving ' + site + ')' : '' ) + '\nPictures and report: ' + out );
  const results = [];
  let n = 0;
  for ( const check of CHECKS ) {
    if ( only.length && ! only.includes( check.id ) ) continue;
    if ( skip.includes( check.id ) ) continue;
    for ( const orient of check.orientations ? check.orientations.filter( ( o ) => orients.includes( o ) ) : orients ) {
      const r = { id: check.id, title: check.title, orient, items: [], shots: [], ms: 0 };
      const t0 = Date.now();
      const contexts = [], pages = [];
      const t = {
        orient,
        ok( pass, label, detail, tag ) {
          if ( tag && skip.includes( tag ) ) return;
          r.items.push( { pass: !! pass, label, detail: pass ? undefined : ( detail || undefined ) } );
        },
        async shot( name, page ) {
          const file = String( ++ n ).padStart( 2, '0' ) + '-' + check.id + '-' + orient + '-' + name + '.png';
          await ( page || t.page ).screenshot( { path: path.join( out, file ) } ).catch( () => {} );
          r.shots.push( file );
        },
        async open( query, setup, size = orient, wait = L.waitReady ) { const o = await L.openApp( browser, base, query, size, setup, wait ); contexts.push( o.ctx ); pages.push( o.page ); return o; },
      };
      try {
        const { page } = await t.open( check.query || '?section=' + opt( 'section', 'lower_limb' ), check.setup );
        t.page = page;
        await check.run( t );
        t.ok( ! page.problems.length, 'no errors on the page', page.problems.slice( 0, 8 ).join( ' | ' ) );
        const wrong = ( await Promise.all( pages.map( ( p ) => p.isClosed() ? [] : L.classesRight( p ).catch( () => [] ) ) ) ).flat();
        t.ok( ! wrong.length, 'every class that stands for something shown or hidden says what is so', wrong.join( ', ' ) );
      } catch ( e ) {
        r.items.push( { pass: false, label: 'the check ran to its end', detail: String( e && e.message || e ).split( '\n' )[ 0 ].slice( 0, 400 ) } );
        if ( t.page ) await t.shot( 'stopped-here' );
      }
      for ( const c of contexts ) await c.close().catch( () => {} );
      r.ms = Date.now() - t0;
      r.pass = r.items.every( ( i ) => i.pass );
      results.push( r );
      console.log( ( r.pass ? 'PASS ' : 'FAIL ' ) + check.id + ' [' + orient + '] ' + ( r.ms / 1000 ).toFixed( 0 ) + 's' );
      for ( const i of r.items ) if ( ! i.pass ) console.log( '   x ' + i.label + ( i.detail ? ' -- ' + i.detail : '' ) );
    }
  }
  await browser.close();
  if ( server ) await server.close();
  const pass = results.length > 0 && results.every( ( r ) => r.pass );
  writeReport( results, pass, base );
  console.log( 'IPAD TESTS: ' + ( pass ? 'PASS' : 'FAIL' ) + ' (' + results.filter( ( r ) => r.pass ).length + '/' + results.length + ' checks passed)' );
  process.exit( pass ? 0 : 1 );
}

function esc( s ) { return String( s ).replace( /[&<>"]/g, ( c ) => ( { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' } )[ c ] ); }
function writeReport( results, pass, base ) {
  fs.writeFileSync( path.join( out, 'report.json' ), JSON.stringify( { pass, base, when: new Date().toISOString(), results }, null, 1 ) );
  const md = [ '# iPad tests: ' + ( pass ? 'PASS' : 'FAIL' ), '', 'Site: ' + base + '  ', 'When: ' + new Date().toISOString(), '' ];
  for ( const r of results ) {
    md.push( '## ' + ( r.pass ? '✅' : '❌' ) + ' ' + r.title + ' (' + r.orient + ')', '' );
    for ( const i of r.items ) md.push( '- ' + ( i.pass ? '✓' : '✗' ) + ' ' + i.label + ( i.detail ? ' — `' + i.detail.replace( /`/g, "'" ) + '`' : '' ) );
    if ( r.shots.length ) md.push( '', 'Pictures: ' + r.shots.join( ', ' ) );
    md.push( '' );
  }
  fs.writeFileSync( path.join( out, 'report.md' ), md.join( '\n' ) );
  const html = [ '<!doctype html><meta charset="utf-8"><title>iPad tests</title><style>body{font:14px system-ui;background:#111;color:#eee;margin:20px}h2{font-size:16px;margin-top:28px}.f{color:#ff8a80}.p{color:#9ccc65}img{height:300px;margin:4px;border:1px solid #444}li{margin:2px 0}</style>',
    '<h1>iPad tests: <span class="' + ( pass ? 'p">PASS' : 'f">FAIL' ) + '</span></h1><p>' + esc( base ) + '</p>' ];
  for ( const r of results ) {
    html.push( '<h2 class="' + ( r.pass ? 'p' : 'f' ) + '">' + ( r.pass ? '✓ ' : '✗ ' ) + esc( r.title ) + ' (' + r.orient + ')</h2><ul>' );
    for ( const i of r.items ) html.push( '<li class="' + ( i.pass ? 'p' : 'f' ) + '">' + ( i.pass ? '✓ ' : '✗ ' ) + esc( i.label ) + ( i.detail ? '<br><small>' + esc( i.detail ) + '</small>' : '' ) + '</li>' );
    html.push( '</ul>' + r.shots.map( ( s ) => '<a href="' + s + '"><img src="' + s + '"></a>' ).join( '' ) );
  }
  fs.writeFileSync( path.join( out, 'index.html' ), html.join( '\n' ) );
}

main().catch( ( e ) => { console.error( e ); console.log( 'IPAD TESTS: FAIL (could not run: ' + ( e && e.message ) + ')' ); process.exit( 2 ); } );
