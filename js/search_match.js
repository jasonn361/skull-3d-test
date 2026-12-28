// The part search's matching, kept apart from its look (person, 2026-12-22: "I want to be able to search for acl
// without having to type everything out"). Nothing of the page is read here: no document, no viewer, no other
// module. A list hands over the names a thing is known by and the text typed, and learns how well they fit.
// The Parts tree (js/tree.js), the list of parts in other regions and layers (js/find_index.js) and any later
// design ask the same questions here; tools/search/check.mjs asks them of the content files alone.
//
// A typed word fits a thing surely when it is
//   - one of its names, a word of a name, the start of a word, or letters inside a word (as before), or
//   - the first letters of all the words of a name, three letters or more: "acl" anterior cruciate ligament,
//     "dcct" dây chằng chéo trước, "asis" anterior superior iliac spine, "xhd" xương hàm dưới, or
//   - a short form of content/search_abbr.json whose long form is in a name: "tmj", "scm", "mcp" (letters that
//     are not the words' first letters; each one stands there with its sources). A word that is such a short
//     form is not read as the first letters of English or Latin names as well ("pcl" is the posterior
//     cruciate ligament, not every plantar c… ligament). On the Vietnamese page the first letters of a
//     Vietnamese name still count ("mcl" is also mấu chuyển lớn, whose row shows those letters); on the
//     English page they do not (the row would show "greater trochanter", and nothing to tell why).
// and by a guess when it is the start of a short form, the start of a name's first letters ("dc" + "cheo truoc",
// "tk" + "giua") or, from three letters, a run inside them ("udc" in cơ ức đòn chũm). A list shows guesses only
// when nothing in it fits the text surely, so a search that found something before finds at least the same now.
// Every word typed must fit, in any order. Tone marks, case and punctuation never matter.

// Tone marks and case left out: NFD, the combining marks removed, and the d with stroke (which has no
// decomposition) mapped to d by hand.
export function fold( s ) { return unmarked( String( s || '' ).normalize( 'NFD' ) ); }
const unmarked = ( nfd ) => nfd.replace( /[\u0300-\u036f]/g, '' ).replace( /[đĐ]/g, 'd' ).toLowerCase();

// folded, and every run of other signs (spaces, hyphens, dashes, brackets, dots) one space
export function plain( s ) { return spaced( fold( s ) ); }
const spaced = ( folded ) => folded.replace( /[^a-z0-9]+/g, ' ' ).trim();

// the words typed: plain, one entry per word (none: no search)
export function wordsOf( text ) {
  const p = plain( text );
  return p ? p.split( ' ' ) : [];
}

// How well a typed word fits, best first; 0 is no fit. From INSIDE up the fit is sure, below it a guess.
export const FIT = { NAME: 9, SHORT: 8, INITIALS: 7, WORD: 6, START: 5, INSIDE: 4, SHORT_START: 3, INITIALS_START: 2, INITIALS_RUN: 1, NONE: 0 };

// small words that a short form leaves out: "ligament of the head of the femur" is also "lhf"
const SMALL = new Set( [ 'of', 'the', 'and', 'to', 'in', 'on', 'for', 'with', 'a', 'an', 'cua', 'va' ] );

// the first letters of a run of words: all of them, and without the small words when that differs
function initials( words, into ) {
  if ( words.length < 2 ) return;
  into.add( words.map( ( w ) => w[ 0 ] ).join( '' ) );
  const lean = words.filter( ( w ) => ! SMALL.has( w ) );
  if ( lean.length >= 2 && lean.length < words.length ) into.add( lean.map( ( w ) => w[ 0 ] ).join( '' ) );
}

// What a thing is known by, made ready for fit(): names = its names in any language (anything but a text is
// skipped, a name given twice counts once); more = further names that are found by whole words, the start of
// a word and first letters only, not by letters inside a word (the Latin names: "basis" is in too many of them
// for "asis" to mean them). A part in brackets is read both ways: "facet (zygapophyseal) joint" is the facet
// joint ("fj") and has the word zygapophyseal.
const BRACKETS = /[([][^)\]]*[)\]]?/g;
// a name written with Vietnamese marks (a tone or vowel mark, or the d with stroke): its first letters are
// Vietnamese ones, which no English short form stands for
const MARKED = /[\u0300-\u036f]|[đĐ]/;
// a hyphen inside a word: many books leave it out ("sacroiliac" for sacro-iliac)
const HYPHEN = /([a-z])[-\u2010\u2011](?=[a-z])/g;
// a name read: text = plain; closed = the same with its hyphens left out ('' without any); out = the same without
// what stands in brackets ('' without brackets); inits = its first letters; marked. Each name is read once: the two sides of a bone, their landmarks and the other lists share them
const READ = new Map();
function read( raw ) {
  let r = READ.get( raw );
  if ( r ) return r;
  const nfd = raw.normalize( 'NFD' ), f = unmarked( nfd ), text = spaced( f ), own = new Set();
  const closed = f.search( HYPHEN ) < 0 ? '' : spaced( f.replace( HYPHEN, '$1' ) );
  let out = '';
  if ( ! /[([]/.test( f ) ) initials( text.split( ' ' ), own );
  else {
    out = spaced( f.replace( BRACKETS, ' ' ) );
    if ( out ) initials( out.split( ' ' ), own );
    for ( const m of f.match( BRACKETS ) || [] ) { const inner = spaced( m ); if ( inner ) initials( inner.split( ' ' ), own ); }
  }
  READ.set( raw, r = { text, closed, out, inits: [ ...own ], marked: MARKED.test( nfd ) } );
  return r;
}
export function record( names, more = [] ) {
  const texts = [], mid = [], inits = new Set(), kept = new Set();
  const take = ( list, inside ) => {
    for ( const raw of list || [] ) {
      if ( typeof raw !== 'string' ) continue;
      const { text, closed, out, inits: own, marked } = read( raw );
      if ( ! text || texts.includes( text ) ) continue;
      for ( const t of [ text, closed ] ) if ( t && ! texts.includes( t ) ) { texts.push( t ); if ( inside ) mid.push( t ); }
      if ( out && ! texts.includes( out ) ) texts.push( out );
      for ( const i of own ) { inits.add( i ); if ( marked ) kept.add( i ); }
    }
  };
  take( names, true );
  take( more, false );
  // hay: the names between bars with a space at each end, so a typed word is looked for in all of them at
  // once, and the start and the end of a word are told from its middle; mid: the names whose inner letters
  // count; inits: the first letters of every name; kept: those of the Vietnamese names alone
  return { texts, hay: texts.length ? ' ' + texts.join( ' | ' ) + ' ' : '', mid: mid.join( ' | ' ), inits: [ ...inits ], kept: [ ...kept ] };
}

// The short forms (content/search_abbr.json) made ready: short form -> its long forms, all plain. A short form
// of two words ("CN VII") counts for each of its words.
export function shortForms( data ) {
  const table = new Map();
  for ( const row of ( data && Array.isArray( data.short ) ? data.short : [] ) ) {
    const longs = ( Array.isArray( row?.for ) ? row.for : [] ).map( plain ).filter( Boolean );
    if ( typeof row?.a !== 'string' || ! longs.length ) continue;
    for ( const a of wordsOf( row.a ) ) {
      if ( ! table.has( a ) ) table.set( a, [] );
      for ( const l of longs ) if ( ! table.get( a ).includes( l ) ) table.get( a ).push( l );
    }
  }
  return table;
}

// How well one typed word (plain) fits a record: a FIT value. short: the table of shortForms(), or null.
// inits: the first letters the word may stand for (all of the record's; fewer for a word that is a short form).
// sure: no guesses, so what does not fit is told from three looks at its names (most things, at every letter typed).
export function fit( word, rec, short = null, inits = rec?.inits, sure = false ) {
  if ( ! word || ! rec || ! rec.hay ) return FIT.NONE;
  const hay = rec.hay;
  if ( rec.texts.includes( word ) ) return FIT.NAME;
  // a short form: the word is one, and a long form of it is (in) a name
  const longIn = ( longs ) => longs.some( ( l ) => hay.includes( ' ' + l + ' ' ) );
  if ( short?.has( word ) && longIn( short.get( word ) ) ) return FIT.SHORT;
  // the first letters of every word of a name (two letters say too little: they wait with the guesses)
  if ( word.length >= 3 && inits.includes( word ) ) return FIT.INITIALS;
  if ( hay.includes( ' ' + word + ' ' ) ) return FIT.WORD;
  if ( hay.includes( ' ' + word ) ) return FIT.START;
  if ( rec.mid.includes( word ) ) return FIT.INSIDE;
  if ( sure || word.length < 2 ) return FIT.NONE;
  if ( short && word.length >= 3 ) {
    for ( const [ a, longs ] of short ) if ( a.length > word.length && a.startsWith( word ) && longIn( longs ) ) return FIT.SHORT_START;
  }
  let best = FIT.NONE;
  for ( const i of inits ) {
    if ( i.startsWith( word ) ) return FIT.INITIALS_START;
    if ( word.length >= 3 && i.includes( word ) ) best = FIT.INITIALS_RUN;
  }
  return best;
}

// The text typed, read once for every list: its words, and which of them are short forms of the table (the
// same in every list, so a short form means the same thing wherever it is typed; tools/search/check.mjs sees
// that each short form of the file does find something). vi: the page shows Vietnamese names.
export function plan( text, short = null, vi = true ) {
  const words = Array.isArray( text ) ? text : wordsOf( text );
  return { words, short, vi: !! vi, taken: words.map( ( w ) => !! short?.has( w ) ) };
}

// A typed short form that is also the first letters of a Vietnamese name finds both on the Vietnamese page
// ("mcl": the tibial collateral ligament by the short form, mấu chuyển lớn by its first letters), and what the
// short form itself stands for leads (coordinator, 2026-12-22: "keep both results with the ligament first").
// The plan without the first-letters reading: a thing that fits it surely leads, the rest follows. null when
// the text has no such word: then nothing follows.
export const leadPlan = ( p ) => ( p?.vi && p.taken.some( Boolean ) ? { ...p, vi: false } : null );

// how well word i of a plan fits a record (a FIT value); sure: a guess counts as no fit
const NO_LETTERS = [];
export function fitOf( p, i, rec, sure = false ) {
  // a word that is a short form: first letters of the Vietnamese names alone, and those on the Vietnamese page only
  return fit( p.words[ i ], rec, p.short, ! p.taken[ i ] ? rec?.inits : p.vi ? rec?.kept : NO_LETTERS, sure );
}

// How well all the words of a plan fit a record: 0 when any word does not fit, else a number to sort by (the
// weakest word counts most, then the average, then a text typed exactly as a name). sure: guesses do not count.
// own( word ): how well a word fits by a rule of the caller's own (a FIT value; null: by the record). A thing with
// rules of its own brings its score along as rec.score( plan, sure ) (js/tree.js offRows).
export function score( p, rec, sure = false, own = null ) {
  if ( typeof rec?.score === 'function' ) return rec.score( p, sure );
  if ( ! p.words.length ) return 0;
  let low = 99, sum = 0;
  for ( let i = 0; i < p.words.length; i ++ ) {
    const f = own?.( p.words[ i ] ) ?? fitOf( p, i, rec, sure );
    if ( ! f ) return 0;
    if ( f < low ) low = f;
    sum += f;
  }
  const whole = p.words.length > 1 && rec.texts.includes( p.words.join( ' ' ) ) ? 1 : 0;
  return low * 1000 + Math.round( sum / p.words.length * 10 ) * 10 + whole;
}

// the weakest fit among the words of a score (a FIT value)
export const weakest = ( s ) => Math.floor( s / 1000 );

// The one rule every list follows: the things that fit the text surely and, only when there are none, the
// things that fit it by a guess. items: any list; recOf( item ): its record; sureOnly: never guess (a list
// beside one that already found sure fits); vi: the page shows Vietnamese names. Returns
// { hits: [ { item, score, lead } ], sure } in the list's own order (a list that ranks puts the hits that lead
// first, see leadPlan, then sorts by score).
export function search( text, items, recOf, short = null, sureOnly = false, vi = true ) {
  const p = plan( text, short, vi );
  if ( ! p.words.length ) return { hits: [], sure: true };
  for ( const sure of sureOnly ? [ true ] : [ true, false ] ) {
    const first = sure ? leadPlan( p ) : null;
    const hits = [];
    for ( const item of items ) {
      const rec = recOf( item ), s = score( p, rec, sure );
      if ( s ) hits.push( { item, score: s, lead: ! first || score( first, rec, true ) > 0 } );
    }
    if ( hits.length ) return { hits, sure };
  }
  return { hits: [], sure: true };
}
