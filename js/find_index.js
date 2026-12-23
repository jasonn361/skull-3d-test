// What the part search can open that the page has not loaded (person, 2026-12-22; before, only the bones of
// the other regions were looked through): the parts and landmarks of the other regions, and the parts of the
// layers that are not in the view (the ligaments while only the bones are shown). No look here either:
// js/region_picker.js draws the list, js/main.js opens a hit, js/search_match.js does the matching.
//
// Made in the page from files that are kept up to date anyway, so a new part is found without a step of its own:
//   content/index.json             every entity's names; in3d + pack for the things of a region
//   content/textbook_regions.json  the layer regions (registry "member"): their region and their exact parts
//                                  (the iPad gate "textbook" keeps it true; index.json files many layer parts
//                                  under the bone pack that first named them)
//   content/alt_names.json, content/latin_names.json   other names, Latin names
//   content/search_abbr.json       short forms that are not first letters ("TMJ"), each with its sources
import { record, shortForms, search, weakest } from './search_match.js';

// the short forms once read (null before; an empty table when the file cannot be read)
export const found = { short: null };
let shortLoad = null;
export function loadShort( url = 'content/search_abbr.json' ) {
  if ( ! shortLoad ) {
    shortLoad = fetch( url, { cache: 'no-cache' } ).then( ( r ) => ( r.ok ? r.json() : null ) ).then( shortForms, () => shortForms( null ) )
      .then( ( table ) => { found.short = table; return table; } );
  }
  return shortLoad;
}

// the layers that come with the bones (js/mix.js HARD): no switch of their own
const HARD = new Set( [ 'bone', 'tooth', 'cartilage' ] );

// Every thing the search can open, in the order of content/index.json:
//   { id, vi, en, region (the region it belongs to), pack (the registry region that holds its model: the region
//     itself, or a layer region), layer (the layer to have on: 'bone' for all that comes with the bones),
//     landmark (true: a place on a part), part (the part a place is on, else null), rec (js/search_match.js record), order }
// registry: content/registry.json as the page has it; index, book: the two files' data; alt, latin: the tables
// of js/content.js (a Map each, or null).
export function makeEntries( ...from ) { return [ ...entriesOf( ...from ) ]; }
function *entriesOf( registry, index, book, alt = null, latin = null ) {
  const regions = registry?.regions || [], byId = new Map( regions.map( ( r ) => [ r.id, r ] ) );
  const ents = index?.entities || {};
  const base = ( r ) => !! r && r.status === 'ready' && ! r.members?.length && ! r.mix;
  // the layer region of each part the textbook list names (the first one that lists it)
  const layerOf = new Map();
  for ( const m of regions ) {
    if ( m.status !== 'member' ) continue;
    const want = book?.members?.[ m.id ];
    const home = byId.get( want?.region || m.layer_of?.[ 0 ] ), layer = want?.layer || m.layers?.[ 0 ];
    if ( ! base( home ) || ! layer ) continue;
    const at = { region: home.id, pack: m.id, layer: HARD.has( layer ) ? 'bone' : layer };
    layerOf.set( '>' + m.id, at );
    for ( const id of want?.parts || [] ) if ( ! layerOf.has( id ) ) layerOf.set( id, at );
  }
  let order = 0;
  for ( const [ id, e ] of Object.entries( ents ) ) {
    if ( ! e || ! ( e.vi || e.en ) ) continue;
    // a part of a layer region (wherever the index files it), else a thing shown in 3D in its own pack
    let at = layerOf.get( id );
    if ( ! at ) {
      if ( ! e.in3d ) continue;
      const pack = byId.get( e.pack );
      at = base( pack ) ? { region: pack.id, pack: pack.id, layer: 'bone' } : layerOf.get( '>' + e.pack );
      if ( ! at ) continue;
    }
    const a = alt?.get( id );
    yield { id, vi: e.vi || '', en: e.en || '', region: at.region, pack: at.pack, layer: at.layer, landmark: !! e.part && ! layerOf.has( id ), part: e.part || null,
      rec: record( [ e.vi, e.en, ...( a?.vi || [] ), ...( a?.en || [] ) ], [ latin?.get( id ) ] ), order: order ++ };
  }
}

export class FindIndex {
  // registry: the registry; read( what ): a promise of 'index' and 'book' (the two files' data), 'alt' and
  // 'latin' (the tables of js/content.js) and 'short' (the table of loadShort). What cannot be read is null,
  // and the rest still works.
  constructor( { registry, read } ) {
    this.registry = registry;
    this.read = read;
    this.entries = null;
    this.short = null;
    this.loading = null;
  }

  load() {
    if ( ! this.loading ) {
      const get = ( what ) => Promise.resolve().then( () => this.read( what ) ).catch( () => null );
      this.loading = Promise.all( [ 'index', 'book', 'alt', 'latin', 'short' ].map( get ) ).then( async ( [ index, book, alt, latin, short ] ) => {
        // (thousands of names: a few milliseconds at a time, the page goes on between)
        const all = [];
        let t0 = performance.now();
        for ( const e of entriesOf( this.registry, index, book, alt, latin ) ) {
          all.push( e );
          if ( performance.now() - t0 > 4 ) { await new Promise( ( ok ) => setTimeout( ok, 0 ) ); t0 = performance.now(); }
        }
        this.short = short || null;
        this.named = index?.entities || {};
        this.entries = all;
      } );
    }
    return this.loading;
  }

  // a region's place in the registry (head to toe): equal hits list the higher region first
  rank( id ) { const i = ( this.registry?.regions || [] ).findIndex( ( r ) => r.id === id ); return i < 0 ? 1e6 : i; }

  // the region of a view (its regions: their ids) that a member of it belongs to: itself, or the one it is a layer of
  regionOf( pack, regions ) {
    const of = ( this.registry?.regions || [] ).find( ( r ) => r.id === pack )?.layer_of || [];
    return [ pack, ...of ].find( ( id ) => regions?.includes( id ) ) || regions?.[ 0 ] || pack;
  }

  // The hits for a text, best first. view: { packs: the packs the page has loaded (a Set; their things are in
  // its own list), regions: the regions of the view }. A hit is an entry with its score and near (true: in a
  // region of the view, in a layer that is not loaded). Two lists, each at most `limit` long: near, then far.
  // Within a list: what a typed short form itself stands for before what only shares its first letters (lead,
  // js/search_match.js leadPlan), how well the text fits, a part before a landmark, head to toe, then the file's order.
  // sureOnly: no guesses (the page's own list already found what fits surely); vi: the page shows Vietnamese.
  // (2026-12-22) What the page has loaded but does not show, because its layer is turned off, is not in the page's own
  // list either: view.rows, those parts and their landmarks (js/tree.js offRows: { id, part: the model's part, card,
  // landmark, on, of, vi, en, rec, pick, pack: the member of the view that holds the part, layer }). They are near, marked
  // here (true), and stand before what is not loaded. The page's own list shows everything that fits, so all of it is
  // listed: only what is not loaded counts for the limit. hereOnly: nothing but these (a text of one character).
  find( text, view, { limit = 8, sureOnly = false, vi = true, hereOnly = false } = {} ) {
    if ( ! this.entries ) return { near: [], far: [], sure: true };
    const packs = view?.packs || new Set(), regions = new Set( view?.regions || [] );
    const rows = view?.rows || [], held = new Set( rows.map( ( x ) => x.card ) );
    // (a bone that two regions share is filed under one of them: the pelvis has the hip bone, a part of the leg's files)
    const pool = hereOnly ? [] : this.entries.filter( ( x ) => ! packs.has( x.pack ) && ! held.has( x.id ) );
    // (a landmark on several parts: on both sides of a bone or on a kind of tooth, that bone or tooth; over several bones,
    // as the pelvic inlet, the region its card belongs to and not the first bone's, or none when that is not in the view)
    const regionOf = ( x ) => { const own = x.landmark && ! x.on ? this.hit( x.card )?.region : ''; return own === '' ? this.regionOf( x.pack, view.regions ) : regions.has( own ) ? own : null; };
    const onOf = ( x ) => x.on || ( x.of && this.named[ x.of ]?.[ vi ? 'vi' : 'en' ] ) || '';
    rows.forEach( ( x, i ) => pool.push( { ...x, here: true, on: onOf( x ), region: regionOf( x ), order: i } ) );
    const r = search( text, pool, ( x ) => x.rec, this.short, sureOnly, vi );
    const hits = r.hits.map( ( { item, score, lead } ) => ( { ...item, score, lead, near: !! item.here || regions.has( item.region ) } ) )
      .sort( ( a, b ) => ( b.lead ? 1 : 0 ) - ( a.lead ? 1 : 0 ) || ( b.here ? 1 : 0 ) - ( a.here ? 1 : 0 ) || ( a.here ? b.score % 10 - a.score % 10 : 0 ) || weakest( b.score ) - weakest( a.score ) || ( a.landmark ? 1 : 0 ) - ( b.landmark ? 1 : 0 ) || b.score - a.score
        || this.rank( a.region ) - this.rank( b.region ) || a.order - b.order );
    let n = 0;
    return { near: hits.filter( ( h ) => h.near && ( h.here || ++ n <= limit ) ), far: hits.filter( ( h ) => ! h.near ).slice( 0, limit ), sure: r.sure };
  }

  // The thing with this id as the list holds it, for a row of a card that leads to a part of another layer or
  // region (the Relations tab, js/feat_relations.js), which opens it as a hit of the search opens: a hit as
  // find() gives one, with near (in a region of the view) and held (true: in a pack the page has loaded, so
  // there is nothing to open). Null when the app has no such thing, or before the list is read.
  hit( id, view ) {
    if ( ! this.entries ) return null;
    if ( ! this.byId ) {
      this.byId = new Map();
      for ( const e of this.entries ) if ( ! this.byId.has( e.id ) ) this.byId.set( e.id, e );
    }
    const e = this.byId.get( id );
    return e ? { ...e, score: 0, lead: false, near: new Set( view?.regions || [] ).has( e.region ), held: !! view?.packs?.has( e.pack ) } : null;
  }
}
