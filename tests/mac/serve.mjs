// node serve.mjs PORT OUT name=folder ...: the app in several versions side by side, with bench.js put into the page that is asked for with ?bench=
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { execFile } from 'node:child_process';
const [ port, out, ...rest ] = process.argv.slice( 2 ), here = import.meta.dirname, at = Object.fromEntries( rest.map( ( x ) => x.split( '=' ) ) );
const TYPE = { html: 'text/html; charset=utf-8', js: 'text/javascript; charset=utf-8', mjs: 'text/javascript; charset=utf-8', css: 'text/css; charset=utf-8', json: 'application/json', webmanifest: 'application/manifest+json', svg: 'image/svg+xml', png: 'image/png', jpg: 'image/jpeg', webp: 'image/webp', wasm: 'application/wasm', woff2: 'font/woff2' };
const run = ( ...a ) => new Promise( ( ok ) => execFile( a[ 0 ], a.slice( 1 ), { maxBuffer: 1e8, timeout: 30000 }, ( e, o ) => ok( o || '' ) ) );
// what the browser's processes hold, in MB (footprint: what the system counts against them; rss where there is no such tool)
async function memory() {
  const rows = ( await run( 'ps', '-axo', 'pid=,rss=,command=' ) ).split( '\n' ).map( ( x ) => x.trim().match( /^(\d+)\s+(\d+)\s+(.*)$/ ) ).filter( ( m ) => m && /WebKit\.(WebContent|GPU)|WebContent|GPUProcess/.test( m[ 3 ] ) && + m[ 2 ] > 60000 );
  const all = [];
  for ( const [ , pid, rss, cmd ] of rows ) { const f = ( await run( 'sudo', '-n', 'footprint', '-p', pid ) ).match( /Footprint:\s*([\d.]+)\s*(KB|MB|GB)/i ); all.push( { what: /GPU/.test( cmd ) ? 'gpu' : 'page', rss: Math.round( rss / 1024 ), foot: f ? Math.round( f[ 1 ] * { KB: 1 / 1024, MB: 1, GB: 1024 }[ f[ 2 ].toUpperCase() ] ) : null } ); }
  return all;
}
http.createServer( async ( q, s ) => {
  const u = new URL( q.url, 'http://x' ), send = ( code, type, body ) => { s.writeHead( code, { 'Content-Type': type, 'Cache-Control': 'no-store', 'Cross-Origin-Opener-Policy': 'same-origin', 'Cross-Origin-Embedder-Policy': 'require-corp', 'Cross-Origin-Resource-Policy': 'same-origin' } ); s.end( body ); };
  if ( u.pathname === '/__say' ) {
    let b = ''; for await ( const x of q ) b += x;
    try { const d = JSON.parse( b ); if ( d.what === 'mem' ) d.data = await memory(); fs.appendFileSync( out, JSON.stringify( d ) + '\n' ); } catch ( e ) { fs.appendFileSync( out, JSON.stringify( { what: 'server', data: String( e ) } ) + '\n' ); }
    return send( 200, 'text/plain', 'ok' );
  }
  // a picture of the app's own canvas (base64), kept beside the results
  if ( u.pathname === '/__pic' ) { let b = ''; for await ( const x of q ) b += x; fs.writeFileSync( path.join( path.dirname( out ), u.searchParams.get( 'name' ).replace( /[^a-z-]/g, '' ) + '.jpg' ), Buffer.from( b, 'base64' ) ); return send( 200, 'text/plain', 'ok' ); }
  if ( u.pathname === '/__bench.js' || u.pathname === '/__head.js' ) return send( 200, TYPE.js, fs.readFileSync( path.join( here, u.pathname.slice( 3 ) ) ) );
  // a page as large as an iPad's, for a browser whose window is not. (Something ticks in the corner: Safari slows the timers of a page in whose window nothing has moved for a while)
  if ( u.pathname === '/__wrap' ) return send( 200, TYPE.html, `<!doctype html><title>timing</title><style>i { position: fixed; right: 0; bottom: 0; width: 2px; height: 2px; background: #333; animation: t 1s steps( 2 ) infinite; } @keyframes t { to { transform: translateX( -2px ); } }</style><body style="margin:0;background:#222"><i></i><iframe style="border:0;width:${ + u.searchParams.get( 'w' ) }px;height:${ + u.searchParams.get( 'h' ) }px" src="${ u.searchParams.get( 'u' ).replace( /&/g, '&amp;' ).replace( /"/g, '&quot;' ) }"></iframe>` );
  const [ , name, ...left ] = decodeURIComponent( u.pathname ).split( '/' ), root = at[ name ] && path.resolve( at[ name ] );
  if ( ! root ) return send( 404, 'text/plain', 'no such version' );
  const f = path.join( root, left.join( '/' ) || 'index.html' );
  if ( ! f.startsWith( root + path.sep ) || ! fs.existsSync( f ) || fs.statSync( f ).isDirectory() ) return send( 404, 'text/plain', 'not there' );
  let body = fs.readFileSync( f );
  if ( u.searchParams.has( 'bench' ) && f.endsWith( '.html' ) ) body = String( body ).replace( /<head[^>]*>/i, ( m ) => m + '<script src="/__head.js"></script>' ).replace( /<\/body>/i, () => '<script type="module" src="/__bench.js"></script></body>' );
  send( 200, TYPE[ path.extname( f ).slice( 1 ).toLowerCase() ] || 'application/octet-stream', body );
} ).listen( + port, '127.0.0.1', () => console.log( 'serving', Object.keys( at ).join( ', ' ), 'on', port ) );
