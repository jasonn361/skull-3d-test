// By hand on the older build, then looked at on the new one: the cards of two landmarks that became one (joined_fn.mjs).
// node tests/ipad/joined_gate.mjs ROOT   (ROOT holds old/ = a build that still has both cards, new/ = the build about to
// publish; last line JOINED GATE: PASS|FAIL). Later the iPad check "onecard" does the same with records written as the older
// build left them, so it needs no older build.
import * as L from './lib.mjs';
import { PAIR, look, make, ready } from './joined_fn.mjs';
const [ root, only = '' ] = process.argv.slice( 2 ), { chromium } = L.loadPlaywright(), srv = await L.serve( root ), browser = await chromium.launch( { args: L.launchArgs( false ) } ), faults = [];
const ok = ( c, what, more = '' ) => { if ( ! c ) faults.push( what ); console.log( '  ' + ( c ? 'ok   ' : 'FAIL ' ) + what + ( c ? '' : ' -- ' + more ) ); return !! c; };
const OLD = [ [ 21, true ], [ 12, false ], [ 3, true ] ], NOW = [ [ 20, true ], [ 12, true ], [ 1, false ] ], view = '?section=' + PAIR.sec + '&lang=vi';
for ( const [ who, both ] of [ [ 'a person who had the old card only', false ], [ 'a person who had both cards', true ] ] ) {
  if ( only && ! who.includes( only ) ) continue;
  console.log( who );
  const { ctx, page } = await L.openApp( browser, srv.url + 'old/', view, 'portrait' ); await ready( page );
  if ( ! ok( await page.evaluate( ( ids ) => ids.every( ( id ) => window.skullApp.landmarks.byId.has( id ) ), [ PAIR.old, PAIR.now ] ), 'the older build has both cards' ) ) break;
  // (the older days first, as they were lived: a clock never runs back)
  const made = await make( ok, page, PAIR.old, OLD, 'older build, the card that goes' );
  if ( both ) made.push( ...await make( ok, page, PAIR.now, NOW, 'older build, the card that stays' ) );
  await page.goto( srv.url + 'new/' + view ); await ready( page );
  // (the days: 21, 12, 3 and today; with the other card's 20, 12, 1 and today two more)
  await look( ok, page, made, { days: both ? 6 : 4, tests: both ? 2 : 1 } );
  ok( ! page.problems.length, 'no errors on the page', page.problems.slice( 0, 5 ).join( ' | ' ) );
  await ctx.close();
}
console.log( 'JOINED GATE:', faults.length ? 'FAIL ' + faults.join( ', ' ) : 'PASS' );
await browser.close(); await srv.close();
process.exit( faults.length ? 1 : 0 );
