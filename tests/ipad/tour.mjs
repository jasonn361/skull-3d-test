#!/usr/bin/env node
// The audit tour (not a release gate): walks a student's study session through every main
// screen, in Vietnamese and in English, portrait and landscape, and saves a picture of each
// state with the two languages side by side (tour.html). It also measures what a picky reviewer
// looks for and lists it in findings.md:
//   - wrap: a button or label that takes more lines in VI than in EN (or any label cut off "…")
//   - cut: text cut off by its box (truncated titles, placeholders)
//   - contrast: text whose colour is too close to its background (ratio under 3:1)
//   - mixed: Vietnamese letters in the English view
//   - small: tap targets under 32 px
// The pictures are for a person or Claude to look through against the audit checklist.
//
//   node tests/ipad/tour.mjs [--site DIR | --url URL] [--out DIR] [--orient portrait|landscape] [--look light|dark] [--gpu]
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import * as L from './lib.mjs';

const HERE = path.dirname( fileURLToPath( import.meta.url ) );
const args = process.argv.slice( 2 );
const opt = ( n, d ) => { const i = args.indexOf( '--' + n ); return i < 0 ? d : args[ i + 1 ]; };
const site = path.resolve( opt( 'site', path.join( HERE, '..', '..' ) ) );
const out = path.resolve( opt( 'out', path.join( HERE, 'results', 'tour-' + new Date().toISOString().replace( /[:.]/g, '-' ).slice( 0, 19 ) ) ) );
const orients = opt( 'orient' ) ? [ opt( 'orient' ) ] : [ 'portrait', 'landscape' ];
const look = opt( 'look' ) ? '&bg=' + opt( 'look' ) : '';
// tap the copy of an element that is on screen (a page can hold hidden twins of a button)
const tap = async ( p, sel ) => { const e = await L.visible( p, sel ); if ( ! e ) throw new Error( 'not on screen: ' + sel ); await e.tap(); };
const rx = ( vi, en ) => new RegExp( vi + '|' + en, 'i' );

// Each step brings the app to a state; the tour photographs and measures it after each step.
// A step that cannot be done is noted (that is itself a finding) and the tour goes on.
const STEPS = [
  [ 'main', 'Main view', async () => {} ],
  [ 'home', 'Study page', async ( p ) => { await tap( p, '#rail-home' ); }, async ( p ) => { await tap( p, '#rail-model' ); } ],
  [ 'regions', 'Region picker', async ( p ) => { await L.openRegions( p ); }, async ( p ) => { await p.keyboard.press( 'Escape' ); await p.waitForTimeout( 300 ); await L.setList( p, false ); } ],
  [ 'display', 'Display menu', async ( p ) => { await tap( p, '#btn-display' ); }, async ( p ) => { await tap( p, '#btn-display' ); } ],
  [ 'language', 'Language menu', async ( p ) => { await tap( p, '#btn-lang' ); }, async ( p ) => { await tap( p, '#btn-lang' ); } ],
  [ 'parts', 'Parts list', async ( p ) => { await L.setList( p, true ); }, async ( p ) => { await L.setList( p, false ).catch( () => p.keyboard.press( 'Escape' ) ); } ],
  [ 'card', 'Part card: overview', async ( p, t ) => { await t.tapBone(); } ],
  [ 'card-landmarks', 'Part card: landmarks', async ( p ) => { await L.openCardTab( p, 'landmarks' ); } ],
  [ 'card-relations', 'Part card: relations', async ( p ) => { await L.openCardTab( p, 'relations' ); } ],
  [ 'card-notes', 'Part card: notes', async ( p ) => { await L.openCardTab( p, 'notes' ); } ],
  [ 'page-kinds', 'New page: kinds', async ( p ) => { await tap( p, '#note-page-add' ); } ],
  [ 'note-page', 'Lined note page and toolbar', async ( p ) => { await p.locator( '.note-bg-row', { hasText: rx( 'kẻ dòng', 'lined' ) } ).first().tap(); } ],
  [ 'note-add', 'Note page: + menu', async ( p ) => { await p.locator( '.np-tool[aria-label="Thêm"], .np-tool[aria-label="Add"]' ).first().tap(); }, async ( p ) => { await p.keyboard.press( 'Escape' ); } ],
  [ 'note-more', 'Note page: ⋯ menu', async ( p ) => { await tap( p, '#np-more' ); }, async ( p ) => { await p.keyboard.press( 'Escape' ); await p.waitForTimeout( 300 ); if ( await L.visible( p, '.np-menu' ) ) await tap( p, '#np-more' ); } ],
  [ 'label-chooser', 'Fill-in page: chooser', async ( p ) => { await tap( p, '.np-back' ); await p.waitForTimeout( 600 ); await L.openCardTab( p, 'notes' ).catch( () => {} ); await tap( p, '#note-page-add' ); await p.waitForTimeout( 400 ); await p.locator( '.note-bg-row', { hasText: rx( 'Điền chú thích', 'Fill in|Label' ) } ).first().tap(); } ],
  [ 'label-page', 'Fill-in page', async ( p ) => { await tap( p, '.lg-go' ); await p.waitForSelector( '.np-label-fig', { timeout: 90000 } ); await p.waitForTimeout( 1500 ); } ],
  [ 'label-answers', 'Fill-in page: answers shown', async ( p ) => { await tap( p, '#np-answers' ); } ],
  [ 'my-notes', 'My notes', async ( p ) => { await tap( p, '.np-back' ); await p.waitForTimeout( 600 ); await tap( p, '#card-close' ).catch( () => {} ); await tap( p, '#my-notes-quick' ); } ],
  [ 'dash-today', 'Review: today', async ( p ) => { for ( const x of [ '.my-notes-close', '[aria-label="Đóng"]', '[aria-label="Close"]' ] ) { const e = await L.visible( p, x ); if ( e ) { await e.tap(); break; } } await p.waitForTimeout( 500 ); await L.dismissHints( p ); await tap( p, '#btn-review' ); } ],
  [ 'dash-practice', 'Review: practice', async ( p ) => { await p.locator( '.dash-nav-btn' ).nth( 1 ).tap(); } ],
  [ 'dash-exam', 'Review: mock exam setup', async ( p ) => { await p.locator( '.dash-nav-btn' ).nth( 2 ).tap(); } ],
  [ 'dash-progress', 'Review: progress', async ( p ) => { await p.locator( '.dash-nav-btn' ).nth( 3 ).tap(); } ],
  [ 'question', 'Review question', async ( p ) => { await p.locator( '.dash-nav-btn' ).nth( 0 ).tap(); await p.waitForTimeout( 400 ); await tap( p, '#review-start' ); } ],
  [ 'answered', 'Review question answered', async ( p, t ) => { await L.answerStep( p, await t.free() ); } ],
  [ 'exam', 'Mock exam question', async ( p ) => { await tap( p, '#review-exit' ); await p.waitForTimeout( 600 ); await p.locator( '.dash-nav-btn' ).nth( 2 ).tap(); await tap( p, '#exam-start' ); } ],
  [ 'exam-result', 'Mock exam result', async ( p, t ) => { for ( let i = 0; i < 6; i ++ ) { if ( ! await L.answerStep( p, await t.free() ) ) break; await p.waitForTimeout( 300 ); } await tap( p, '#exam-finish' ); await p.waitForTimeout( 400 ); const f = await L.visible( p, '#exam-finish' ); if ( f ) await f.tap(); } ],
];

// what a picky reviewer checks on one screen, measured in the page
function measure() {
  const shown = ( e ) => { const r = e.getBoundingClientRect(); if ( r.width < 2 || r.height < 2 || r.bottom < 0 || r.top > innerHeight || r.right < 0 || r.left > innerWidth ) return false; const s = getComputedStyle( e ); return s.visibility !== 'hidden' && s.display !== 'none' && + s.opacity > 0.05; };
  const keyOf = ( e ) => { const parts = []; for ( let x = e; x && x !== document.body && parts.length < 6; x = x.parentElement ) { if ( x.id ) { parts.unshift( '#' + x.id ); break; } const i = x.parentElement ? [ ...x.parentElement.children ].indexOf( x ) : 0; parts.unshift( x.tagName.toLowerCase() + ':' + i ); } return parts.join( '>' ); };
  // (a mixed colour reads "color(srgb 0.96 0.95 0.92 / 0.9)": its parts count to 1, not to 255)
  const rgb = ( s ) => { const mix = /^color\(srgb /.test( s ), m = s.replace( /^color\(srgb /, '' ).match( /[\d.]+/g ); return m ? m.map( ( v, i ) => + v * ( mix && i < 3 ? 255 : 1 ) ) : null; };
  const lum = ( c ) => { const f = ( v ) => { v /= 255; return v <= 0.03928 ? v / 12.92 : ( ( v + 0.055 ) / 1.055 ) ** 2.4; }; return 0.2126 * f( c[ 0 ] ) + 0.7152 * f( c[ 1 ] ) + 0.0722 * f( c[ 2 ] ); };
  const bgOf = ( e ) => { for ( let x = e; x; x = x.parentElement ) { const c = rgb( getComputedStyle( x ).backgroundColor ); if ( c && ( c.length < 4 || c[ 3 ] > 0.6 ) ) return c; if ( getComputedStyle( x ).backgroundImage !== 'none' ) return null; } return null; };
  const items = {}, cut = [], contrast = [], small = [];
  for ( const e of document.querySelectorAll( 'button, a, label, [role=tab], [role=button], h1, h2, h3, p, span, li, input, textarea' ) ) {
    if ( ! shown( e ) || e.type === 'range' ) continue; // (a slider shows no words: its value was read as text)
    const text = ( e.innerText || e.value || e.placeholder || '' ).trim();
    const s = getComputedStyle( e );
    if ( /vertical|sideways/.test( s.writingMode ) || e.closest( '[style*=vertical], #parts-tab' ) ) continue; // upright tab text: lines run the other way
    const lh = parseFloat( s.lineHeight ) || parseFloat( s.fontSize ) * 1.25;
    const own = [ ...e.childNodes ].some( ( n ) => n.nodeType === 3 && n.textContent.trim() );
    if ( text && ( own || /BUTTON|INPUT|TEXTAREA/.test( e.tagName ) ) ) {
      const k = keyOf( e );
      const lines = Math.max( 1, Math.round( ( e.getBoundingClientRect().height - parseFloat( s.paddingTop ) - parseFloat( s.paddingBottom ) ) / lh ) );
      items[ k ] = { text: text.slice( 0, 60 ), lines: /BUTTON|A|LABEL/.test( e.tagName ) || e.getAttribute( 'role' ) ? lines : 0 };
      if ( ( e.scrollWidth > e.clientWidth + 2 && /hidden|clip/.test( s.overflowX + s.overflow ) ) || ( e.tagName === 'INPUT' && e.placeholder && e.scrollWidth > e.clientWidth + 2 ) ) cut.push( text.slice( 0, 60 ) );
      const fg = rgb( s.color ), bg = bgOf( e );
      if ( fg && bg ) { const a = lum( fg ), b = lum( bg ), ratio = ( Math.max( a, b ) + 0.05 ) / ( Math.min( a, b ) + 0.05 ); if ( ratio < 3 ) contrast.push( text.slice( 0, 40 ) + ' (' + ratio.toFixed( 1 ) + ':1)' ); }
    }
    if ( /BUTTON/.test( e.tagName ) || e.getAttribute( 'role' ) === 'button' ) { const r = e.getBoundingClientRect(); if ( Math.min( r.width, r.height ) < 32 ) small.push( ( text || e.getAttribute( 'aria-label' ) || keyOf( e ) ).slice( 0, 40 ) + ' (' + Math.round( r.width ) + 'x' + Math.round( r.height ) + ')' ); }
  }
  // placeholders that do not fit (the field's own box less its border and padding: this browser's clientWidth of a
  // field is already without its padding)
  for ( const e of document.querySelectorAll( 'input[placeholder]' ) ) if ( shown( e ) && ! e.value ) { const c = document.createElement( 'canvas' ).getContext( '2d' ); const s = getComputedStyle( e ); c.font = s.font; const room = e.getBoundingClientRect().width - parseFloat( s.paddingLeft ) - parseFloat( s.paddingRight ) - parseFloat( s.borderLeftWidth ) - parseFloat( s.borderRightWidth ); if ( c.measureText( e.placeholder ).width > room + 1 ) cut.push( 'placeholder "' + e.placeholder + '"' ); }
  return { items, cut: [ ...new Set( cut ) ], contrast: [ ...new Set( contrast ) ], small: [ ...new Set( small ) ] };
}

async function tourOne( browser, base, orient, lang ) {
  const { ctx, page: p } = await L.openApp( browser, base, '?section=lower_limb' + look, orient );
  await L.dismissHints( p );
  if ( lang === 'en' ) { await L.setLanguage( p, 'en' ); await L.dismissHints( p ); }
  const free = async () => { const vp = p.viewportSize(); const st = await p.evaluate( () => { const c = getComputedStyle( document.documentElement ), v = ( n ) => parseFloat( c.getPropertyValue( n ) ) || 0; return { l: v( '--stage-l' ), t: v( '--bar-b' ) }; } ); let b = { x: st.l + 8, y: st.t + 8, width: vp.width - st.l - 8, height: vp.height - st.t - 8 }; for ( const s of [ '#card', '#review-panel' ] ) { const el = await L.visible( p, s ); const r = el && await el.boundingBox(); if ( ! r ) continue; if ( r.y > vp.height * 0.3 ) b.height = Math.min( b.height, r.y - b.y - 4 ); else if ( r.x > vp.width * 0.3 ) b.width = Math.min( b.width, r.x - b.x - 4 ); } return b; };
  const t = { free, tapBone: async () => { const pt = await L.bonePoint( p, await free() ); if ( ! pt ) throw new Error( 'no bone on screen' ); await p.touchscreen.tap( pt.x, pt.y ); } };
  const states = [];
  for ( const [ id, title, go, undo ] of STEPS ) {
    let error = null;
    try { await go( p, t ); await p.waitForTimeout( 1200 ); await L.dismissHints( p ); } catch ( e ) { error = String( e.message || e ).split( '\n' )[ 0 ].slice( 0, 200 ); }
    const file = orient + '-' + id + '-' + lang + '.png';
    await p.screenshot( { path: path.join( out, file ) } ).catch( () => {} );
    const m = await p.evaluate( measure ).catch( () => ( { items: {}, cut: [], contrast: [], small: [] } ) );
    m.mixed = lang === 'en' ? await L.vietnameseOnScreen( p ) : [];
    states.push( { id, title, file, error, ...m } );
    if ( undo ) { try { await undo( p ); await p.waitForTimeout( 500 ); } catch ( e ) { /* the next step copes */ } }
  }
  const problems = p.problems.slice();
  await ctx.close();
  return { states, problems };
}

async function main() {
  fs.mkdirSync( out, { recursive: true } );
  let server = null, base = opt( 'url' );
  if ( ! base ) { server = await L.serve( site ); base = server.url; }
  if ( ! base.endsWith( '/' ) ) base += '/';
  const { chromium } = L.loadPlaywright();
  const browser = await chromium.launch( { args: L.launchArgs( args.includes( '--gpu' ) ) } );
  const md = [ '# Audit tour findings', '', 'Site: ' + base + '  ', 'When: ' + new Date().toISOString(), '', 'Measured automatically; look through the pictures in tour.html for the rest of the checklist.', '' ];
  const html = [ '<!doctype html><meta charset="utf-8"><title>Audit tour</title><style>body{font:14px system-ui;background:#111;color:#eee;margin:20px}h2{margin:30px 0 6px;font-size:16px}.row{display:flex;gap:10px;align-items:flex-start}.row img{max-height:520px;max-width:49%;border:1px solid #444}.f{color:#ffb74d;font-size:13px}</style><h1>Audit tour: VI left, EN right</h1>' ];
  for ( const orient of orients ) {
    const [ vi, en ] = await Promise.all( [ tourOne( browser, base, orient, 'vi' ), tourOne( browser, base, orient, 'en' ) ] );
    md.push( '## ' + orient );
    for ( const pr of new Set( [ ...vi.problems, ...en.problems ] ) ) md.push( '- **error**: ' + pr );
    for ( let i = 0; i < vi.states.length; i ++ ) {
      const a = vi.states[ i ], b = en.states[ i ], f = [];
      if ( a.error ) f.push( 'VI: could not get here: ' + a.error );
      if ( b.error ) f.push( 'EN: could not get here: ' + b.error );
      for ( const k in a.items ) { const x = a.items[ k ], y = b.items[ k ]; if ( y && x.lines > 1 && x.lines > y.lines ) f.push( 'wrap: VI "' + x.text + '" takes ' + x.lines + ' lines, EN "' + y.text + '" ' + y.lines ); }
      for ( const c of a.cut ) f.push( 'cut off (VI): ' + c );
      for ( const c of b.cut ) f.push( 'cut off (EN): ' + c );
      for ( const c of new Set( [ ...a.contrast, ...b.contrast ] ) ) f.push( 'low contrast: ' + c );
      for ( const c of new Set( [ ...a.small ] ) ) f.push( 'small tap target: ' + c );
      for ( const c of b.mixed ) f.push( 'Vietnamese in the English view: ' + c );
      md.push( '### ' + a.title + ( f.length ? '' : ' — nothing measured' ) );
      for ( const x of f ) md.push( '- ' + x );
      html.push( '<h2>' + orient + ' · ' + a.title + '</h2><div class="row"><img src="' + a.file + '"><img src="' + b.file + '"></div>' + f.map( ( x ) => '<div class="f">' + x.replace( /&/g, '&amp;' ).replace( /</g, '&lt;' ) + '</div>' ).join( '' ) );
      console.log( orient + ' ' + a.id + ': ' + f.length + ' finding(s)' );
    }
  }
  await browser.close();
  if ( server ) await server.close();
  fs.writeFileSync( path.join( out, 'findings.md' ), md.join( '\n' ) );
  fs.writeFileSync( path.join( out, 'tour.html' ), html.join( '\n' ) );
  console.log( 'Tour pictures: ' + path.join( out, 'tour.html' ) + '\nFindings: ' + path.join( out, 'findings.md' ) );
}
main().catch( ( e ) => { console.error( e ); process.exit( 2 ); } );
