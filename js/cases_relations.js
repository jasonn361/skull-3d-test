// Self-test cases of the Relations tab ("Liên quan"). They run in every section: a section
// without a pack (content/packs.json) must show no trace of the tab; one with a pack is walked
// through its own data, so a new pack is tested with no change here.
import { getLang, t, textIn } from './i18n.js';
import { readJson as joinedJson } from './joined.js'; // brief 64: a file address may be a list (a region made of other regions)
import { RELATION_GROUPS, contentPartId, modelPartId } from './content.js';
import { RELATION_COLOURS, groupKey } from './feat_relations.js';

const $ = ( id ) => document.getElementById( id );
const wait = ( ms ) => new Promise( ( resolve ) => setTimeout( resolve, ms ) );
const all = ( root, selector ) => [ ...root.querySelectorAll( selector ) ];

async function until( ready, limit = 6000 ) {
  const end = performance.now() + limit;
  while ( ! ready() && performance.now() < end ) await wait( 30 );
  return !! ready();
}

export async function runCases( app, { check, stage, out } ) {
  stage( 'relations' );
  const feature = await app.relationsReady;
  const evidence = out.relations = { cases: {} };
  const test = ( name, ok, detail ) => {
    evidence.cases[ name ] = !! ok;
    check( name, ok, detail === undefined ? undefined : JSON.stringify( detail ).slice( 0, 700 ) );
  };
  if ( ! feature ) {
    const packs = await fetch( app.section.packsUrl || 'content/packs.json', { cache: 'no-cache' } ).then( ( r ) => r.ok ? r.json() : null ).catch( () => null );
    const listed = !! packs?.packs?.some( ( pack ) => pack.id === app.section.id );
    evidence.pack = false;
    test( 'relations: a section with no pack has no Relations tab, summary or back button',
      ! listed && ! $( 'card-tab-relations' ) && ! $( 'card-panel-relations' ) && ! $( 'relations-summary' ) && ! $( 'card-back' ) && ! app.relations, { listed } );
    return;
  }
  const { viewer } = app;
  const { index, host } = feature;
  const panel = feature.panel;
  const original = { depth: app.state.depth, onModel: app.state.relOnModel, lang: getLang(), spread: viewer.spreadOnSelect, selected: viewer.selected };
  viewer.spreadOnSelect = false;
  evidence.pack = index.pack?.id || true;
  evidence.rows = index.rows.length;

  const setDepth = ( depth ) => { if ( app.state.depth !== depth ) { host.setSetting( 'depth', depth ); host.refreshCard(); } };
  const setOnModel = ( on ) => { if ( feature.onModel !== on ) { host.setSetting( 'relOnModel', on ); host.refreshCard(); } };
  const setLanguage = ( lang ) => { if ( getLang() !== lang ) document.querySelector( `#lang-seg button[data-lang="${ lang }"]` ).click(); };
  const root = () => panel.querySelector( '.rel' );
  const show = async ( part, group = null, row = null ) => {
    if ( viewer.selected !== part ) viewer.select( part );
    host.revealCard();
    feature.open = group;
    feature.row = row;
    feature.showTab();
    host.refreshCard();
    await until( () => root()?.dataset.card === contentPartId( part ) );
    feature.sync();
    return root();
  };
  const rowsOf = ( group ) => {
    const box = panel.querySelector( `.rel-grp[data-group="${ group }"]` );
    return box ? all( box, '.rel-row' ) : [];
  };
  const countOf = ( group ) => Number( panel.querySelector( `.rel-grp[data-group="${ group }"] .rel-count` )?.textContent );

  // a part of this model, not a bone of another region that only the movements need
  const drawn = ( part ) => !! part && viewer.parts.has( part ) && ! viewer.parts.get( part ).missing && ! viewer.parts.get( part ).aux;
  // what an entity is in this model: a part, or the right and the left one; and the side a part is on
  const sidesOf = ( id ) => [ id, id + '_r', id + '_l' ].filter( drawn );
  const sideOf = ( part ) => part.match( /_[rl]$/ )?.[ 0 ] || '';
  // the parts of this model that have rows, richest first
  const cards = [ ...viewer.parts.keys() ]
    .map( ( part ) => ( { part, id: contentPartId( part ), views: index.relationsFor( contentPartId( part ), 'all' ) } ) )
    .filter( ( card ) => card.views.length && drawn( card.part ) )
    .sort( ( a, b ) => b.views.length - a.views.length );
  evidence.cards = cards.length;
  test( 'relations: the pack is loaded and parts of the model have rows', index.rows.length > 0 && cards.length > 0, { rows: index.rows.length, cards: cards.length } );
  if ( ! cards.length ) return;

  try {
    // ---- brief 57: nothing from a disputed fact is shown, and no "Sources differ" badge ----
    stage( 'relations: disputed facts hidden' );
    {
      const fu = app.section.factsUrl || '', bases = ( Array.isArray( fu ) ? fu : [ fu ] ).map( ( u ) => u.replace( /facts\.json$/, '' ) );
      const factsDoc = await joinedJson( bases.map( ( b ) => b + 'facts.json' ) );
      const relsDoc = await joinedJson( bases.map( ( b ) => b + 'relations.json' ) );
      const disputed = factsDoc.facts.filter( ( f ) => f.status === 'disputed' );
      const dIds = new Set( disputed.map( ( f ) => f.id ) );
      const banned = disputed.flatMap( ( f ) => [ f.text?.vi, f.text?.en ] ).filter( Boolean );
      const mDisputed = ( factsDoc.muscles || [] ).filter( ( m ) => m.disputed );
      for ( const m of mDisputed ) banned.push( m.disputed.vi, m.disputed.en );
      const dRels = relsDoc.relations.filter( ( r ) => r.status === 'disputed' || dIds.has( r.fact ) );
      evidence.disputed = { facts: disputed.length, relations: dRels.length, muscles: mDisputed.length };
      const rowIds = new Set( index.rows.map( ( r ) => r.id ) );
      test( 'disputed: no relation resting on a disputed fact is in the relation index', dRels.every( ( r ) => ! rowIds.has( r.id ) ), dRels.map( ( r ) => r.id ) );
      test( 'disputed: no shown relation has a status other than cross-checked', index.rows.every( ( r ) => r.status === 'cross_checked' ) );
      const content = app.sectionCard?.content;
      if ( content ) test( 'disputed: no card sentence or fact line of the content layer is a disputed one',
        [ ...content.cards.values() ].every( ( c ) => content.factLines( c, 'all' ).every( ( f ) => ! dIds.has( f.id ) )
          && content.sentences( c, 'all' ).every( ( row ) => ! ( row.facts_in_text || [] ).some( ( id ) => dIds.has( id ) ) ) ) );
      const partsToOpen = new Set();
      for ( const c of content ? content.cards.values() : [] ) {
        if ( ! ( c.facts || [] ).some( ( id ) => dIds.has( id ) ) ) continue;
        const key = c.type === 'landmark' ? c.part : c.id;
        const part = modelPartId( key, viewer.parts );
        if ( part && ! viewer.parts.get( part )?.missing ) partsToOpen.add( part );
      }
      for ( const r of dRels ) for ( const end of [ r.a, r.b ] ) {
        const part = modelPartId( contentPartId( index.boneOf( end ) || end ), viewer.parts );
        if ( part && ! viewer.parts.get( part )?.missing ) partsToOpen.add( part );
      }
      if ( mDisputed.length && modelPartId( 'metacarpal_1', viewer.parts ) ) partsToOpen.add( modelPartId( 'metacarpal_1', viewer.parts ) );
      const leaks = [];
      for ( const lang of [ 'vi', 'en' ] ) {
        setLanguage( lang );
        for ( const part of [ ...partsToOpen ].slice( 0, 24 ) ) {
          for ( const depth of [ 'core', 'all' ] ) {
            setDepth( depth );
            await show( part );
            const card = $( 'card' );
            const text = card.textContent;
            for ( const b of banned ) if ( b && text.includes( b ) ) leaks.push( lang + ':' + part + ':' + b.slice( 0, 30 ) );
            if ( card.querySelector( '[data-fact-status="disputed"]' ) ) leaks.push( lang + ':' + part + ':disputed element' );
            if ( text.includes( textIn( 'badge_disputed', lang ) ) ) leaks.push( lang + ':' + part + ':badge' );
          }
        }
      }
      setLanguage( original.lang );
      setDepth( original.depth );
      evidence.disputed.opened = partsToOpen.size;
      test( 'disputed: no opened card or Relations view shows a disputed fact\'s text or the Sources differ badge', leaks.length === 0, leaks.slice( 0, 6 ) );
      // questions: the stored file (when there is one) holds none, and the engine shows only cross-checked facts
      const qUrl = app.section.questionsUrl;
      if ( qUrl ) {
        const qs = await joinedJson( qUrl );
        const bad = ( qs.questions || [] ).filter( ( q ) => [ q.fact, ...( q.facts || [] ), ...Object.values( q.why || {} ) ].some( ( id ) => dIds.has( id ) ) );
        test( 'disputed: no stored question rests on a disputed fact', bad.length === 0, bad.slice( 0, 4 ).map( ( q ) => q.id ) );
      }
    }
    // ---- the data: stored once, seen from both ends ----
    stage( 'relations: both ends' );
    const oneEnd = [];
    for ( const rel of index.rows ) {
      if ( rel.langs && ! rel.langs.includes( getLang() ) ) continue;   // a row for the other language's page only is not listed here
      // (a view may stand for several stored rows: one joint through several surfaces, one sentence)
      const has = ( view ) => ( view.rels || [ view.rel ] ).includes( rel );
      const fromB = index.relationsFor( rel.b, 'all' ).some( ( view ) => has( view ) && view.side === 'b' );
      const home = index.boneOf( rel.a ) || rel.a;
      const fromA = index.relationsFor( home, 'all' ).some( ( view ) => has( view ) && view.side === 'a' && ( view.other === rel.b || view.rels?.length > 1 ) );
      if ( ! fromA || ! fromB ) oneEnd.push( rel.id );
    }
    test( 'relations: every relation is listed from both of its ends', ! oneEnd.length, oneEnd.slice( 0, 8 ) );
    const ids = index.rows.map( ( rel ) => rel.id );
    test( 'relations: every relation has its own id, a known type and a shown sentence',
      new Set( ids ).size === ids.length && index.rows.every( ( rel ) => index.types[ rel.type ] && rel.text?.en && rel.text?.vi && rel.status === 'cross_checked' ) );
    // a joint named on one bone is reachable from the bone it faces (the arrow), in the model
    const lost = [];
    for ( const card of cards ) {
      for ( const view of card.views ) {
        if ( view.rel.type !== 'articulates_at' || view.side !== 'a' ) continue;
        for ( const other of view.others ) if ( ! index.entity( other ) ) lost.push( view.rel.id + ':' + other );
      }
    }
    test( 'relations: every bone a joint row names is a known part', ! lost.length, lost.slice( 0, 8 ) );
    // one row per thing: a joint reached through several surfaces is one row listing them; the
    // same checked sentence never twice on a card
    const twice = [];
    for ( const card of cards ) {
      const joints = new Set(), sentences = new Set();
      for ( const view of card.views ) {
        if ( view.rel.type === 'articulates_at' && view.side === 'a' ) {
          if ( joints.has( view.rel.b ) ) twice.push( card.id + ' joint ' + view.rel.b );
          joints.add( view.rel.b );
        }
        for ( const rel of view.rels || [ view.rel ] ) {
          if ( rel.type !== 'clinical' ) continue;
          const key = view.other + '|' + ( rel.fact || rel.text?.en );
          if ( sentences.has( key ) && ! ( view.rels || [] ).slice( 1 ).includes( rel ) ) twice.push( card.id + ' ' + key );
          sentences.add( key );
        }
      }
    }
    test( 'relations: one row per joint on a card (its surfaces listed), and no clinical sentence twice on a card', ! twice.length, twice.slice( 0, 8 ) );
    // one row for a run of neighbours ("spinous processes of T2 to T5", an entity with members): it stands once on the
    // card of each bone of the run, at the place on that bone; on the muscle's card it is one row, and the places of
    // the run have no row of their own beside it
    const runOff = [], told = ( view, rel ) => ( view.rels || [ view.rel ] ).includes( rel ), on = ( id ) => index.boneOf( id ) || id;
    const spoken = index.rows.filter( ( rel ) => ! rel.langs || rel.langs.includes( getLang() ) );
    const runs = spoken.filter( ( rel ) => index.isSet( rel.b ) );
    for ( const rel of runs ) {
      const members = index.membersOf( rel.b );
      for ( const part of new Set( members.map( on ) ) ) {
        const views = index.relationsFor( part, 'all' ).filter( ( view ) => told( view, rel ) );
        if ( views.length !== 1 || ! members.includes( views[ 0 ].at ) || on( views[ 0 ].at ) !== part || views[ 0 ].other !== rel.a ) runOff.push( rel.id + ' on ' + part );
      }
      const mine = index.relationsFor( on( rel.a ), 'all' ).filter( ( view ) => view.side === 'a' && view.rel.type === rel.type );
      if ( mine.filter( ( view ) => told( view, rel ) && view.other === rel.b ).length !== 1 || mine.some( ( view ) => view.other !== rel.b && members.includes( view.other ) && view.rel.a === rel.a ) ) runOff.push( rel.id + ' on its own card' );
    }
    evidence.runs = runs.length;
    test( 'relations: a run of neighbours (T2 to T5) is one row, on the card of each of its bones and on the card of what is attached there', ! runOff.length, { runs: runs.length, bad: runOff.slice( 0, 8 ) } );
    // what is said of a whole that the app shows as several parts (the quadriceps) stands on the card of each part when
    // the row says so ("each"), and only then
    const eachOff = [];
    for ( const rel of spoken ) for ( const [ end, far ] of [ [ rel.a, rel.b ], [ rel.b, rel.a ] ] ) for ( const part of index.isSet( end ) ? [] : index.wholes[ end ]?.parts || [] ) {
      const there = index.relationsFor( part, 'all' ).filter( ( view ) => told( view, rel ) ).length;
      if ( there !== ( rel.each && part !== far ? 1 : 0 ) ) eachOff.push( rel.id + ' on ' + part + ': ' + there );
    }
    test( 'relations: what is said of each part of a whole stands on the card of each part, and nothing else of the whole does', ! eachOff.length, eachOff.slice( 0, 8 ) );
    // the head, the belly or the branch a row is about stands after its phrase, in the page's language alone
    const detailOff = [];
    for ( const rel of spoken.filter( ( one ) => one.detail ) ) for ( const lang of [ 'vi', 'en' ] ) for ( const end of [ rel.a, rel.b ] ) {
      const card = index.isSet( end ) ? on( index.membersOf( end )[ 0 ] ) : on( end ), other = lang === 'vi' ? 'en' : 'vi';
      const line = index.relationsFor( card, 'all' ).filter( ( view ) => told( view, rel ) ).map( ( view ) => feature.phrase( view, lang ) ).join( ' | ' );
      if ( ! rel.detail[ lang ] || ! line.includes( rel.detail[ lang ] ) || ( rel.detail.vi !== rel.detail.en && line.includes( rel.detail[ other ] ) ) ) detailOff.push( rel.id + ' ' + lang + ' on ' + card + ': ' + line );
    }
    test( 'relations: the head, belly or branch a row is about is named after its phrase, in the language of the page', ! detailOff.length, detailOff.slice( 0, 8 ) );
    // one heading once: the Clinical list of a card (bones, landmarks and group cards such as the
    // tarsals) never shows one heading twice, in Vietnamese or English; the notes at one place are
    // one row that keeps every note
    const heads = [];
    const headCards = [ ...new Set( [ ...cards.map( ( card ) => card.id ), ...[ ...index.entities.values() ].filter( ( entity ) => entity.layer === 'bone' ).map( ( entity ) => entity.id ) ] ) ];
    for ( const id of headCards ) {
      for ( const depth of [ 'core', 'all' ] ) {
        const views = index.relationsFor( id, depth ).filter( ( view ) => view.rel.type === 'clinical' );
        for ( const lang of [ 'vi', 'en' ] ) {
          const seen = new Set();
          for ( const view of views ) {
            const head = feature.title( view, lang ).trim().toLocaleLowerCase( lang );
            if ( seen.has( head ) ) heads.push( id + ' ' + depth + ' ' + lang + ' "' + head + '"' );
            seen.add( head );
          }
        }
      }
    }
    test( 'relations: no Clinical heading twice on a card (vi and en)', ! heads.length, heads.slice( 0, 8 ) );

    // ---- the tab, its place and its number ----
    stage( 'relations: the tab' );
    setLanguage( 'vi' );
    setDepth( 'core' );
    const top = cards[ 0 ];
    viewer.select( top.part );
    host.revealCard();
    await until( () => !! $( 'card-tab-relations' ) && ! $( 'card' ).hidden );
    const tabIds = all( $( 'card-tabs' ), '[role="tab"]' ).filter( ( tab ) => ! tab.hidden ).map( ( tab ) => tab.id.replace( 'card-tab-', '' ) );
    const want = [ 'overview', 'landmarks', 'relations', 'questions', 'notes' ].filter( ( id ) => tabIds.includes( id ) );
    test( 'relations: the tab sits after Overview and Landmarks and before Questions', tabIds.includes( 'relations' ) && tabIds.join() === want.join(), tabIds );
    const tab = $( 'card-tab-relations' );
    const coreTotal = index.counts( top.id, 'core' ).total;
    test( 'relations: the tab is named in the language and carries the Core count',
      tab.textContent.includes( textIn( 'tab_relations', 'vi' ) ) && Number( tab.querySelector( '.tab-count' )?.textContent ) === coreTotal, { text: tab.textContent, coreTotal } );
    if ( feature.card ) {
      feature.card.showTab( 'overview' );
      const line = $( 'relations-summary' );
      const sameTotal = Number( line?.dataset.total ) === index.counts( top.id, 'all' ).total;   // the Overview always counts all
      test( 'relations: the Overview has one summary line in place of the attachment box', !! line && sameTotal && ! $( 'bone-attachments' ), { total: line?.dataset.total } );
      line?.click();
      test( 'relations: a tap on the summary line opens the tab', feature.card.active === 'relations' && ! panel.hidden && !! root() );
    }

    // ---- the groups: fixed order, closed, counts follow Core | All ----
    stage( 'relations: groups and counts' );
    await show( top.part );
    const order = all( panel, '.rel-grp' ).map( ( box ) => box.dataset.group );
    test( 'relations: the groups stand in one order, and none that has rows is left out', order.join() === index.groupsFor( top.id ).join()
      && RELATION_GROUPS.every( ( group ) => order.includes( group ) || ! index.counts( top.id, 'all' )[ group ] ), order );
    // no group with rows is ever left out, and one without rows stands only for a layer that the part's region has not
    // got yet (coordinator, 2026-12-28)
    const layerOf = { ligaments: 'ligament', muscles: 'muscle', nerves: 'nerve', vessels: 'vessel' };
    const kinds = new Map(), groupBad = [];
    for ( const card of cards ) {
      const layer = index.entity( card.id )?.layer, drawn = index.groupsFor( card.id );
const live = index.layersAt( card.id ), counts = index.counts( card.id, 'all' );
      if ( ! live || drawn.some( ( group ) => ! counts[ group ] && ( ! layerOf[ group ] || live.has( layerOf[ group ] ) ) ) || card.views.some( ( view ) => ! drawn.includes( view.group ) ) ) groupBad.push( card.id );
      if ( ! kinds.has( layer ) ) kinds.set( layer, card );
    }
    for ( const [ layer, card ] of kinds ) {
      await show( card.part );
      const boxes = all( panel, '.rel-grp' ).map( ( box ) => box.dataset.group );
      if ( boxes.join() !== index.groupsFor( card.id ).join() ) groupBad.push( layer + ' ' + card.id + ': ' + boxes.join() );
    }
    await show( top.part );
    const turned = cards.filter( ( card ) => /insertion.*origin/.test( card.views.filter( ( view ) => view.group === 'attachments' ).map( ( view ) => view.rel.type ).join() ) );
    test( 'relations: a muscle\'s origins stand before its insertions', ! turned.length, turned.slice( 0, 8 ).map( ( card ) => card.id ) );
    test( 'relations: an empty group stands only for a layer the region has not got yet, and no card leaves out a group that has rows', ! groupBad.length, { bad: groupBad.slice( 0, 8 ), kinds: [ ...kinds.keys() ] } );
    test( 'relations: every group is closed until it is tapped', ! panel.querySelector( '.rel-grp.open' ) && ! panel.querySelector( '.rel-row' ) );
    // (the rows once stood in a second column, past the screen's edge on an upright iPad)
    const first = RELATION_GROUPS.find( ( group ) => countOf( group ) > 0 );
    feature.toggleGroup( first );
    const room = panel.getBoundingClientRect(), rowBoxes = rowsOf( first ).map( ( row ) => row.getBoundingClientRect() );
    test( 'relations: a group opens under its own heading, its rows inside the card', rowBoxes.length === countOf( first ) && rowBoxes.every( ( r ) => r.width > 0 && r.left >= room.left - 1 && r.right <= Math.min( room.right, innerWidth ) + 1 ),
      { group: first, room: [ Math.round( room.left ), Math.round( room.right ) ], rows: rowBoxes.map( ( r ) => [ Math.round( r.left ), Math.round( r.right ) ] ) } );
    feature.toggleGroup( first );
    const depthBad = [];
    let withSwitch = 0, withoutSwitch = 0, fewerInCore = 0;
    // six cards, one of them with more rows in All than in Core (where the view has one)
    const differs = ( card ) => index.counts( card.id, 'core' ).total < index.counts( card.id, 'all' ).total;
    const some = cards.slice( 0, 6 );
    if ( ! some.some( differs ) ) some.push( ...cards.filter( differs ).slice( 0, 1 ) );
    for ( const card of some ) {
      const twin = ! differs( card );
      for ( const depth of [ 'core', 'all' ] ) {
        setDepth( depth );
        await show( card.part );
        const counts = index.counts( card.id, depth );
        const pressed = panel.querySelector( '#rel-depth [aria-pressed="true"]' );
        // Core and All the same: no switch, the page just shows the rows; otherwise the switch carries the counts
        if ( twin ) { if ( panel.querySelector( '#rel-depth' ) ) depthBad.push( card.id + ' ' + depth + ' switch shown though Core = All' ); }
        else if ( pressed?.dataset.depth !== depth || Number( pressed.dataset.count ) !== counts.total ) depthBad.push( card.id + ' ' + depth + ' control' );
        for ( const group of index.groupsFor( card.id ) ) {
          if ( countOf( group ) !== counts[ group ] ) depthBad.push( card.id + ' ' + depth + ' ' + group + ' count' );
          if ( ! counts[ group ] ) continue;
          feature.toggleGroup( group );
          if ( ! panel.querySelector( `.rel-grp[data-group="${ group }"].open` ) ) feature.toggleGroup( group );
          const rows = rowsOf( group );
          const wantIds = index.relationsFor( card.id, depth ).filter( ( view ) => view.group === group ).map( ( view ) => view.rel.id ).sort().join();
          if ( rows.map( ( row ) => row.dataset.rel ).sort().join() !== wantIds ) depthBad.push( card.id + ' ' + depth + ' ' + group + ' rows' );
          if ( depth === 'core' && rows.some( ( row ) => row.dataset.depth !== 'core' ) ) depthBad.push( card.id + ' ' + group + ' extra row in Core' );
          if ( rows.some( ( row ) => ! row.querySelector( '.rel-row-name' )?.textContent.trim() ) ) depthBad.push( card.id + ' ' + group + ' row with no name' );
        }
      }
      if ( twin ) withoutSwitch ++; else { withSwitch ++; if ( index.counts( card.id, 'core' ).total < index.counts( card.id, 'all' ).total ) fewerInCore ++; }
    }
    evidence.depthSwitch = { withSwitch, withoutSwitch, fewerInCore };
    test( 'relations: the counts and the rows of every group follow Core | All', ! depthBad.length, depthBad.slice( 0, 8 ) );
    test( 'relations: a bone whose Core and All differ has the switch and Core lists fewer rows (and one with the same has none)', ( withSwitch > 0 || ! cards.some( differs ) ) && fewerInCore === withSwitch, evidence.depthSwitch );
    // the first card with extra rows: a tap on All switches the depth of the whole card
    const rich = cards.find( ( card ) => index.counts( card.id, 'core' ).total < index.counts( card.id, 'all' ).total ) || top;
    setDepth( 'core' );
    await show( rich.part );
    const allButton = panel.querySelector( '#rel-depth [data-depth="all"]' );
    const before = Number( panel.querySelector( '#rel-depth [data-depth="core"]' )?.dataset.count );
    allButton?.click();
    test( 'relations: a tap on All switches the depth of the whole card', !! allButton && app.state.depth === 'all' && panel.querySelector( '#rel-depth [aria-pressed="true"]' )?.dataset.depth === 'all' && Number( allButton.dataset.count ) >= before );
    setDepth( 'core' );
    await show( rich.part );
    const hinted = all( panel, '.rel-grp' ).filter( ( box ) => {
      const counts = { core: index.counts( rich.id, 'core' )[ box.dataset.group ], all: index.counts( rich.id, 'all' )[ box.dataset.group ] };
      const more = box.querySelector( '.rel-more' )?.textContent || '';
      return counts.all > counts.core ? ! more.includes( String( counts.all - counts.core ) ) : counts.all === 0 ? more !== t( 'rel_later' ) : !! more;
    } ).map( ( box ) => box.dataset.group );
    test( 'relations: a group says how many more rows All has, and an empty layer says it comes later', ! hinted.length, hinted );

    // ---- the regions a bone takes part in ----
    if ( app.section.id === 'lower_limb' && viewer.parts.has( 'femur_r' ) ) {
      await show( 'femur_r' );
      const line = panel.querySelector( '.rel-regions' );
      test( 'relations: the femur says its main region and that it takes part in the hip and the knee',
        line?.dataset.home === 'thigh' && line.dataset.also.split( ' ' ).sort().join() === 'hip,knee' && line.querySelectorAll( '.rel-region' ).length === 2, { home: line?.dataset.home, also: line?.dataset.also } );
    }
    if ( app.section.id === 'upper_limb' && viewer.parts.has( 'humerus_r' ) ) {
      // brief 41: the arm's bone that belongs to two regions
      await show( 'humerus_r' );
      const line = panel.querySelector( '.rel-regions' );
      test( 'relations: the humerus says its main region and that it takes part in the shoulder',
        line?.dataset.home === 'arm' && line.dataset.also === 'shoulder' && line.querySelectorAll( '.rel-region' ).length === 1, { home: line?.dataset.home, also: line?.dataset.also } );
    }
    // brief 64 fix: the main-region line names the region in the page's language and never shows a
    // raw id ("vertebrae", "thoracic_cage"): one part for every distinct home of the cards, in vi and en
    {
      const content = feature.card?.content, groups = feature.card?.groups;
      const byHome = new Map(), bones = cards.some( ( card ) => index.entity( card.id )?.layer === 'bone' );
      for ( const part of viewer.parts.keys() ) {
        if ( viewer.parts.get( part )?.missing ) continue;
        const card = content?.cardForPart( contentPartId( part ), groups );
        if ( card?.home && ! byHome.has( card.home ) ) byHome.set( card.home, { part, also: card.also || [] } );
      }
      const ids = new Set( [ ...byHome.keys() ] );
      for ( const { also } of byHome.values() ) for ( const id of also ) ids.add( id );
      const idLike = ( text ) => /[a-z0-9]+_[a-z0-9_]+/.test( text ) || [ ...ids ].some( ( id ) => new RegExp( '(^|[^\\p{L}])' + id + '($|[^\\p{L}])', 'u' ).test( text ) );
      const bad = [], seen = [];
      for ( const lang of [ 'vi', 'en' ] ) {
        setLanguage( lang );
        for ( const [ home, { part } ] of byHome ) {
          await show( part );
          const line = panel.querySelector( '.rel-regions' );
          const texts = line ? [ line.querySelector( '.rel-region-home' )?.textContent || '', ...all( line, '.rel-region' ).map( ( chip ) => chip.textContent ) ] : [];
          const word = ( texts[ 0 ] || '' ).replace( /^[^:]*:\s*/, '' );
          seen.push( lang + ' ' + home + ': ' + ( texts[ 0 ] || '(hidden)' ) );
          // (the nerves or the vessels without the bones: their list names the limb, not its regions; no line then)
          if ( ! line ) { if ( bones ) bad.push( lang + ' ' + home + ': no main-region line' ); }
          else if ( ! word.trim() || texts.some( idLike ) ) bad.push( lang + ' ' + home + ': ' + texts.join( ' | ' ) );
        }
      }
      setLanguage( original.lang );
      evidence.homeRegions = seen;
      test( 'relations: the main-region line names every home region in vi and en, with no raw id', byHome.size > 0 && ! bad.length, { bad: bad.slice( 0, 8 ), homes: [ ...byHome.keys() ] } );
    }

    // ---- a row: it opens its sentence and lights its place ----
    stage( 'relations: a row and its place' );
    setDepth( 'all' );
    const regions = feature.landmarks?.regions || null;
    let lit = null;
    if ( regions ) {
      for ( const card of cards ) {
        const view = card.views.find( ( item ) => item.place && feature.hasRegion( item.place ) && item.group !== 'muscles' )
          || card.views.find( ( item ) => item.place && feature.hasRegion( item.place ) );
        if ( view ) { lit = { card, view }; break; }
      }
    }
    evidence.placeRow = lit ? lit.view.rel.id : null;
    if ( lit ) {
      setOnModel( false );
      await show( lit.card.part, lit.view.group );
      const row = feature.rowNode( lit.view.rel.id );
      row.querySelector( '.rel-row-main' ).click();
      await until( () => !! panel.querySelector( '.rel-detail' ) );
      const detail = panel.querySelector( '.rel-detail' );
      test( 'relations: the detail shows one language only (no second-language title) and no review tag', ! detail.querySelector( '.rel-alt' ) && ! /Đã đối chiếu|Cross-checked|Bản nháp|Draft/.test( detail.textContent ) );
      const sentence = detail?.querySelector( '.rel-sentence' );
      test( 'relations: a tap on a row opens its checked sentence under it',
        detail?.dataset.rel === lit.view.rel.id && sentence?.textContent.includes( lit.view.rel.text.vi ) && sentence.dataset.factStatus === 'cross_checked', { rel: lit.view.rel.id } );
      const display = regions.display;
      test( 'relations: the row lights its place on the bone',
        feature.paint?.selected === lit.view.place && display?.part === lit.card.part && display.ids.includes( lit.view.place ) && display.selected === lit.view.place,
        { paint: feature.paint?.selected, display: display && { part: display.part, ids: display.ids, selected: display.selected } } );
      feature.rowNode( lit.view.rel.id ).querySelector( '.rel-row-main' ).click();
      test( 'relations: a second tap closes the row and clears the light', ! panel.querySelector( '.rel-detail' ) && ! feature.paint && feature.landmarks.relationPaint === null );
    }
    // a row with a memory tip shows the bulb and the tip
    let tipped = null;
    for ( const card of cards ) {
      const view = card.views.find( ( item ) => index.tipsFor( item.rel, 'vi', false ).length );
      if ( view ) { tipped = { card, view }; break; }
    }
    evidence.tipRow = tipped ? tipped.view.rel.id : null;
    if ( tipped ) {
      await show( tipped.card.part, tipped.view.group, tipped.view.rel.id );
      const row = feature.rowNode( tipped.view.rel.id );
      test( 'relations: a row with a checked memory tip shows the bulb, and the open row shows the tip',
        row?.dataset.tip === '1' && !! panel.querySelector( '.rel-detail .rel-tip' ), { row: tipped.view.rel.id } );
    }

    // ---- rows whose far end is not in the 3D model ----
    stage( 'relations: not in 3D' );
    // (the list of what the app has outside this page is read first: an arrow or a mark waits for it)
    const unloaded = ( id ) => host.findUnloaded?.( id, null );
    unloaded( top.id );
    const listRead = await until( () => unloaded( top.id ) !== undefined, 15000 );
    // a far end that the app shows in 3D: a part of this page's model, a space or a joint painted on its bones, or a
    // thing of a layer or a region that is not loaded (the list of the part search)
    const inPage = ( end ) => drawn( modelPartId( index.boneOf( end ) || end, viewer.parts ) ) || ( app.landmarks?.byCard.get( end ) || [] ).some( ( entry ) => drawn( entry.part ) );
    const away = ( end ) => [ end, index.entity( end ) ? index.boneOf( end ) : null ].some( ( id ) => { const hit = id && unloaded( id ); return !! hit && ! hit.held; } );
    // a far end that names a whole is asked through its parts: content/relation_types.json "wholes" (the quadriceps:
    // its four heads), else its members, down to the last (the carpal bones)
    const partsOf = ( end, seen = new Set() ) => {
      if ( seen.has( end ) ) return [];
      seen.add( end );
      const list = index.wholes[ end ]?.parts || index.entity( end )?.members || [];
      return list.length ? list.flatMap( ( id ) => partsOf( id, seen ) ) : [ end ];
    };
    const known = ( end ) => [ end, ...partsOf( end ) ];
    const wholeCard = ( id ) => { const type = app.sectionCard?.content?.cards.get( id )?.type; return type === 'group' || type === 'region'; };
    const bad3d = [];
    let no3d = 0, arrows = 0, far = 0, wholes = 0, places = 0;
    for ( const card of cards.slice( 0, 4 ) ) {
      for ( const group of RELATION_GROUPS ) {
        if ( ! index.counts( card.id, 'all' )[ group ] ) continue;
        await show( card.part, group );
        for ( const row of rowsOf( group ) ) {
          const go = row.querySelector( '.rel-go' ), mark = row.querySelector( '.rel-no3d' );
          if ( go ) {
            arrows ++;
            // to one thing only: a part of the model that is not the card's own, a place painted on its bones, the card
            // of a whole whose parts are in the model, or a thing that is not loaded
            const { to, whole, found, where, mark: spot } = go.dataset, hit = found ? unloaded( found ) : null;
            const entry = spot ? app.landmarks?.byId.get( spot ) : null, says = card.views.find( ( item ) => item.rel.id === row.dataset.rel );
            const place = !! entry && drawn( entry.part ) && [ says.other, ...says.others ].includes( entry.card.id );
            const here = drawn( to ) && to !== card.part;
            const set = !! whole && wholeCard( whole ) && feature.target( says )?.parts.every( ( id ) => viewer.parts.has( id ) );
            const there = !! hit && ! hit.held && where === ( hit.near ? 'layer' : 'region' );
            if ( there ) far ++;
            if ( set ) wholes ++;
            if ( place ) places ++;
            if ( [ to, whole, found, spot ].filter( Boolean ).length !== 1 || ! ( here || set || there || place ) || row.dataset.no3d ) bad3d.push( row.dataset.rel + ' arrow' );
          }
          if ( mark ) {
            no3d ++;
            const view = card.views.find( ( item ) => item.rel.id === row.dataset.rel );
            const ends = view.others.length ? view.others : [ view.other ];
            // the mark is only for what the app does not have: not for a part of the model (of any layer, shown
            // or switched off), not for a part of a layer or a region that is not loaded and not for a whole with
            // such parts
            if ( go || ends.flatMap( known ).some( inPage ) || ends.flatMap( known ).some( away ) || row.dataset.no3d !== '1' || mark.textContent !== t( 'rel_no3d' ) || mark.matches( 'button, a, [tabindex]' ) ) bad3d.push( row.dataset.rel + ' mark' );
          }
        }
      }
    }
    evidence.no3d = no3d;
    evidence.arrows = arrows;
    evidence.far = far;
    evidence.wholes = wholes;
    evidence.places = places;
    test( 'relations: a row says "not in 3D" only when the app does not have its far end; an arrow leads to a part of the model, to a whole of it, to a place painted on it or to a part that is not loaded',
      listRead && ! bad3d.length && ( no3d > 0 || arrows > 0 ), { bad: bad3d.slice( 0, 8 ), no3d, arrows, far, wholes, places, listRead } );

    // ---- a part of one side (the left parietal bone joins the left temporal bone) ----
    stage( 'relations: sides' );
    const across = [], sided = {};
    for ( const side of [ '_l', '_r' ] ) {
      const some = cards.filter( ( card ) => sideOf( card.part ) === side && card.views.some( ( view ) => feature.farEnds( view ).some( ( id ) => sidesOf( index.boneOf( id ) || id ).length > 1 ) ) );
      sided[ side ] = 0;
      for ( const card of some.slice( 0, 3 ) ) {
        for ( const group of RELATION_GROUPS ) {
          if ( ! index.counts( card.id, 'all' )[ group ] ) continue;
          await show( card.part, group );
          for ( const go of all( panel, '.rel-row .rel-go[data-to]' ) ) {
            const { to } = go.dataset;
            if ( sidesOf( contentPartId( to ) ).length < 2 ) continue;
            sided[ side ] ++;
            if ( sideOf( to ) !== side ) across.push( card.part + ' > ' + to );
          }
        }
      }
    }
    evidence.sided = sided;
    test( 'relations: a row of a part of one side leads to the part of the same side, where the model has both', ! across.length, { across: across.slice( 0, 8 ), sided } );

    // ---- a row that names a space or a joint painted on the bones (the popliteal fossa, the pubic symphysis) ----
    stage( 'relations: a painted place' );
    let spotted = null;
    for ( const card of cards ) {
      const view = card.views.find( ( item ) => feature.target( ( feature.cardId = card.id, item ) )?.mark );
      if ( view ) { spotted = { card, view }; break; }
    }
    evidence.place = spotted ? spotted.view.rel.id : null;
    if ( spotted ) {
      const { card, view } = spotted, landmarks = app.landmarks;
      viewer.select( null );
      await show( card.part, view.group );
      const shownParts = () => [ ...viewer.parts.values() ].filter( ( p ) => ! p.hidden ).length;
      const before = { shown: shownParts(), apart: viewer.apart.on }, go = feature.rowNode( view.rel.id ).querySelector( '.rel-go' ), id = go.dataset.mark;
      const entry = landmarks.byId.get( id );
      go.click();
      await until( () => landmarks.active === id && viewer.selected === entry.part );
      const back = $( 'card-back' );
      test( 'relations: a row that names a painted space or joint opens it on its bone, with the way back',
        entry.card.id === view.other && landmarks.active === id && viewer.selected === entry.part && app.sectionCard.active === 'landmarks' && !! back && ! back.hidden && back.dataset.to === card.part,
        { id, active: landmarks.active, selected: viewer.selected, tab: app.sectionCard.active, to: back?.dataset.to } );
      back?.click();
      await until( () => viewer.selected === card.part && feature.shown() && viewer.apart.on === before.apart );
      test( 'relations: Back from a painted place returns to the part, its tab and its open group, and to the model as it was',
        viewer.selected === card.part && feature.shown() && feature.current === view.group && ! landmarks.active && back.hidden && shownParts() === before.shown && viewer.apart.on === before.apart,
        { selected: viewer.selected, current: feature.current, active: landmarks.active, shown: shownParts(), before, apart: viewer.apart.on } );
    }

    // ---- a row that names a whole (coordinator, 2026-12-22: "open that whole and light up all of it") ----
    stage( 'relations: a whole' );
    let named = null;
    for ( const card of cards ) {
      const view = card.views.find( ( item ) => feature.target( ( feature.cardId = card.id, item ) )?.card );
      if ( view ) { named = { card, view, target: feature.target( view ) }; break; }
    }
    evidence.whole = named ? named.view.rel.id + ' > ' + named.target.card : null;
    if ( named ) {
      const { card, view, target } = named, box = $( 'card' );
      const lit = () => ( viewer._tints ? [ ...viewer._tints.keys() ].sort().join() : '' );
      const kinds = viewer._spreadKinds.size > 1, kind = viewer._spreadKind( target.parts[ 0 ] );
      // the layers its parts are not of are see-through, and only while it is lit
      const faded = () => [ ...viewer.parts.values() ].filter( ( p ) => p.mesh?.visible && p.faded ).map( ( p ) => viewer._spreadKind( p.def.id ) );
      const others = ( list ) => ( kinds ? list.length > 0 && ! list.includes( kind ) : ! list.length );
      const open = async () => {
        viewer.select( null );
        await show( card.part, view.group );
        feature.rowNode( view.rel.id ).querySelector( '.rel-go' ).click();
        await until( () => app.sectionCard.group === target.card && lit() );
      };
      await open();
      const back = $( 'card-back' );
      test( 'relations: a row that names a whole opens its card, lights all its parts and nothing else, with nothing selected and the other layers see-through',
        app.sectionCard.group === target.card && ! box.hidden && ! viewer.selected && lit() === [ ...target.parts ].sort().join() && target.parts.every( ( id ) => ! viewer.parts.get( id ).hidden )
          && others( faded() ) && ! viewer.apart.on,
        { whole: target.card, group: app.sectionCard.group, selected: viewer.selected, lit: lit().slice( 0, 200 ), faded: faded().length, apart: viewer.apart.on } );
      test( 'relations: the card of a whole has the way back to the part it was opened from', !! back && ! back.hidden && back.dataset.to === card.part, { to: back?.dataset.to } );
      back?.click();
      await until( () => viewer.selected === card.part && root()?.dataset.card === card.id );
      feature.sync();
      const own = lit();
      test( 'relations: Back from a whole returns to the part, its tab and its open group, and the whole is no longer lit',
        viewer.selected === card.part && feature.shown() && feature.current === view.group && ! app.sectionCard.group && ! target.parts.every( ( id ) => own.split( ',' ).includes( id ) ) && ! faded().length && back.hidden,
        { selected: viewer.selected, current: feature.current, lit: own.slice( 0, 120 ), faded: faded().length } );
      await open();
      $( 'card-close' ).click();
      await until( () => ! lit() );
      test( 'relations: closing the card of a whole puts out its light and forgets the way back', ! lit() && ! faded().length && ! app.sectionCard.group && box.hidden && back.hidden,
        { lit: lit().slice( 0, 120 ), faded: faded().length, group: app.sectionCard.group } );
    }

    // ---- jump and back ----
    stage( 'relations: jump and back' );
    let hop = null;
    for ( const card of cards ) {
      const view = card.views.find( ( item ) => item.group === 'joints' && feature.target( ( feature.cardId = card.id, item ) )?.part );
      if ( view ) { hop = { card, view }; break; }
    }
    evidence.jump = hop ? hop.view.rel.id : null;
    // (muscles without the bones: every row leads out of the view, to its layer or its region)
    test( 'relations: some row can jump to another part of the model', !! hop || ! cards.some( ( card ) => index.entity( card.id )?.layer === 'bone' ) );
    if ( hop ) {
      viewer.select( null );
      await until( () => ! $( 'card-back' ) || $( 'card-back' ).hidden );
      await show( hop.card.part, 'joints' );
      const noBack = ! $( 'card-back' ) || $( 'card-back' ).hidden;
      const go = feature.rowNode( hop.view.rel.id ).querySelector( '.rel-go' );
      const to = go.dataset.to;
      go.click();
      await until( () => viewer.selected === to && root()?.dataset.card === contentPartId( to ) );
      const back = $( 'card-back' );
      const landed = viewer.selected === to && feature.shown() && root().dataset.card === contentPartId( to );
      test( 'relations: the arrow goes to the other part and opens its Relations tab', noBack && landed, { to, selected: viewer.selected, noBack } );
      test( 'relations: the card head then has a back button that names where it returns to',
        !! back && ! back.hidden && back.dataset.to === hop.card.part && back.textContent.toLocaleLowerCase( 'vi' ).includes( index.name( hop.card.id, 'vi' ).toLocaleLowerCase( 'vi' ) ) && back.getBoundingClientRect().height >= 40,
        { to: back?.dataset.to, text: back?.textContent, height: back?.getBoundingClientRect().height } );
      const opened = feature.row && feature.rowNode( feature.row );
      test( 'relations: the jump opens the matching row on the other part', !! opened && feature.current === 'joints', { row: feature.row } );
      back?.click();
      await until( () => viewer.selected === hop.card.part && root()?.dataset.card === hop.card.id );
      test( 'relations: Back returns to the first part, its tab and its open group, and the button goes',
        viewer.selected === hop.card.part && feature.shown() && feature.current === 'joints' && ( ! $( 'card-back' ) || $( 'card-back' ).hidden ),
        { selected: viewer.selected, current: feature.current } );
      // a pick by hand forgets the way back
      feature.rowNode( hop.view.rel.id ).querySelector( '.rel-go' ).click();
      await until( () => viewer.selected === to );
      const third = cards.find( ( card ) => card.part !== to && card.part !== hop.card.part );
      if ( third ) {
        viewer.select( third.part );
        await until( () => ! $( 'card-back' ) || $( 'card-back' ).hidden );
        test( 'relations: choosing a part by hand drops the back button', ! $( 'card-back' ) || $( 'card-back' ).hidden );
      }
    }

    // ---- show on model ----
    stage( 'relations: show on model' );
    setDepth( 'all' );
    // the parts that join a part: of its own side, of both sides for a part in the middle (a vertebra and its ribs),
    // and the one of the other side at a joint between the two (the sagittal suture)
    const joins = ( card ) => {
      const side = sideOf( card.part ), out = new Set( index.articulating( card.id, 'all' ).flatMap( sidesOf ).filter( ( part ) => ! side || ! sideOf( part ) || sideOf( part ) === side ) );
      if ( side && card.views.some( ( { rel } ) => rel.type === 'articulates_at' && index.entity( rel.b )?.paired ) ) for ( const part of sidesOf( card.id ) ) out.add( part );
      out.delete( card.part );
      return [ ...out ].sort();
    };
    const tinted = () => ( viewer._tints ? [ ...viewer._tints.keys() ].sort() : [] );
    const jointed = cards.find( ( card ) => joins( card ).length );
    if ( jointed ) {
      setOnModel( true );
      const wrong = [], tried = {};
      for ( const side of [ '', '_l', '_r' ] ) {
        for ( const card of cards.filter( ( item ) => sideOf( item.part ) === side && joins( item ).length ).slice( 0, 3 ) ) {
          await show( card.part, 'joints' );
          tried[ card.part ] = tinted().length;
          if ( tinted().join() !== joins( card ).join() ) wrong.push( { part: card.part, tints: tinted(), want: joins( card ) } );
        }
      }
      test( 'relations: Show on model tints the parts of the same side, both of a pair for a part in the middle, and the other one of a pair at a joint between the two', ! wrong.length, { wrong: wrong.slice( 0, 3 ), tried } );
      await show( jointed.part, 'joints' );
      const wantTints = joins( jointed ), tints = tinted();
      const colours = viewer._tints ? [ ...new Set( [ ...viewer._tints.values() ].map( ( tone ) => '#' + ( tone?.base?.getHex ? tone.base.getHex() : Number( tone?.base ?? tone ) ).toString( 16 ).padStart( 6, '0' ).toUpperCase() ) ) ] : [];
      evidence.tinted = tints.length;
      test( 'relations: Show on model tints the bones that join the selected one, in one colour, and the legend says which',
        tints.length > 0 && tints.join() === wantTints.join() && colours.join() === RELATION_COLOURS.joins && ! tints.includes( jointed.part )
          && panel.querySelector( '.rel-legend' )?.dataset.legend === 'joints' && $( 'rel-onmodel' ).getAttribute( 'aria-pressed' ) === 'true',
        { tints, wantTints, colours } );
      $( 'rel-onmodel' ).click();
      test( 'relations: switching it off clears the tint and the legend', ! viewer._tints && ! panel.querySelector( '.rel-legend' ) && $( 'rel-onmodel' ).getAttribute( 'aria-pressed' ) === 'false' && app.state.relOnModel === false );
      $( 'rel-onmodel' ).click();
      const againOn = !! viewer._tints && viewer._tints.size === tints.length;
      feature.card ? feature.card.showTab( 'overview' ) : ( feature.active = false, host.refreshCard() );
      feature.sync();
      const offTab = ! viewer._tints;
      viewer.select( null );
      feature.sync();
      test( 'relations: the tint comes back with the switch and goes when the tab or the card is left', againOn && offTab && ! viewer._tints, { againOn, offTab } );
    }
    const muscled = regions && cards.find( ( card ) => card.views.some( ( view ) => view.group === 'muscles' && ( view.rel.type === 'origin' || view.rel.type === 'insertion' ) && feature.hasRegion( view.place ) ) );
    if ( muscled ) {
      setOnModel( true );
      await show( muscled.part, 'muscles' );
      const kinds = new Map();
      for ( const view of muscled.views ) {
        if ( view.group !== 'muscles' || ! feature.hasRegion( view.place ) || ( view.rel.type !== 'origin' && view.rel.type !== 'insertion' ) ) continue;
        kinds.set( view.place, kinds.has( view.place ) && kinds.get( view.place ) !== view.rel.type ? 'both' : view.rel.type );
      }
      const display = regions.display;
      const right = [ ...kinds ].every( ( [ place, kind ] ) => display?.colours?.get( place ) === RELATION_COLOURS[ kind ] && display.ids.includes( place ) );
      evidence.painted = kinds.size;
      test( 'relations: with Muscles open, the attachment sites are painted in two colours (insertion, origin) and the legend names them',
        right && display.ids.length === kinds.size && panel.querySelectorAll( '.rel-legend-item' ).length === 2, { sites: kinds.size, shown: display?.ids.length } );
      setOnModel( false );
      feature.sync();
      test( 'relations: switching it off takes the paint away and gives the landmarks back their own colours', ! feature.paint && feature.landmarks.relationPaint === null && ! regions.display?.colours );
      setOnModel( true );
    }

    // ---- both languages, and no draft marks for the student ----
    stage( 'relations: languages' );
    setDepth( 'all' );
    const langBad = [];
    const texts = {};
    for ( const lang of [ 'vi', 'en' ] ) {
      setLanguage( lang );
      const firstGroup = RELATION_GROUPS.find( ( group ) => index.counts( top.id, 'all' )[ group ] );
      await show( top.part, firstGroup );
      if ( $( 'card-tab-relations' ).firstChild.textContent.trim() !== textIn( 'tab_relations', lang ) ) langBad.push( lang + ' tab' );
      for ( const group of index.groupsFor( top.id ) ) {
        const name = panel.querySelector( `.rel-grp[data-group="${ group }"] .rel-grp-name` )?.textContent;
        if ( name !== textIn( groupKey( group, index.entity( top.id )?.layer ), lang ) ) langBad.push( lang + ' ' + group );
      }
      if ( ! $( 'rel-onmodel' ).textContent.includes( textIn( 'rel_on_model', lang ) ) ) langBad.push( lang + ' switch' );
      const rows = rowsOf( firstGroup );
      texts[ lang ] = rows.map( ( row ) => row.querySelector( '.rel-row-name' ).textContent ).join( '|' );
      for ( const row of rows ) {
        const view = index.relationsFor( top.id, 'all' ).find( ( item ) => item.rel.id === row.dataset.rel );
        if ( row.querySelector( '.rel-row-name' ).textContent.trim().toLocaleLowerCase( lang ).indexOf( feature.title( view, lang ).toLocaleLowerCase( lang ) ) !== 0 ) langBad.push( lang + ' ' + row.dataset.rel );
      }
      const marks = all( panel, '.badge, .tag' ).filter( ( node ) => /draft|nh[aá]p|to check/i.test( node.textContent ) );
      const draftWords = [ textIn( 'tag_draft', lang ), textIn( 'badge_cross_checked', lang ), textIn( 'badge_to_check', lang ) ].filter( Boolean );
      if ( new URLSearchParams( location.search ).get( 'dev' ) !== '1' ) {
        const text = panel.textContent;
        if ( marks.length || draftWords.some( ( word ) => text.includes( word ) ) ) langBad.push( lang + ' draft mark' );
      }
    }
    evidence.langBad = langBad;
    test( 'relations: the tab, the groups, the switch and the rows are in the chosen language', ! langBad.filter( ( item ) => ! item.endsWith( 'draft mark' ) ).length && texts.vi !== texts.en, langBad.slice( 0, 8 ) );
    test( 'relations: no Draft or checking mark is shown to the student', ! langBad.some( ( item ) => item.endsWith( 'draft mark' ) ), langBad );
    // every row of every part: a title in both languages
    const nameless = [];
    for ( const card of cards ) {
      feature.cardId = card.id;
      for ( const view of card.views ) for ( const lang of [ 'vi', 'en' ] ) if ( ! feature.title( view, lang ) ) nameless.push( view.rel.id + ' ' + lang );
    }
    test( 'relations: every row of every part has a title in both languages', ! nameless.length, nameless.slice( 0, 8 ) );
    // (2026-12-22: "second metacarpal (base of the second metacarpal)", "Origin: neck of femur (femur)")
    const doubled = new Set();
    for ( const card of cards ) for ( const view of card.views ) for ( const id of [ ...( view.others || [] ), view.other ] ) for ( const lang of [ 'vi', 'en' ] ) {
      const bone = index.boneOf( id ), low = ( of ) => feature.entityName( of, lang ).toLocaleLowerCase( lang );
      if ( bone && bone !== id && low( bone ) && feature.boneLabel( id, lang ).toLocaleLowerCase( lang ).split( low( bone ) ).length !== 2 ) doubled.add( feature.boneLabel( id, lang ) );
    }
    // (and "medial border" alone, on the rhomboid's card, said no bone at all)
    for ( const card of cards ) for ( const view of card.views ) for ( const lang of view.group === 'attachments' ? [ 'vi', 'en' ] : [] ) {
      const bone = index.boneOf( view.other ), title = feature.title( view, lang );
      if ( bone && ! title.toLocaleLowerCase( lang ).includes( feature.entityName( bone, lang ).toLocaleLowerCase( lang ) ) ) doubled.add( title + ' without its bone' );
    }
    test( 'relations: a place is named with its bone, and the bone is said once', ! doubled.size, [ ...doubled ].slice( 0, 8 ) );
  } finally {
    setLanguage( original.lang );

    host.setSetting( 'depth', original.depth );
    host.setSetting( 'relOnModel', original.onModel );
    feature.open = null;
    feature.row = null;
    if ( feature.card ) feature.card.showTab( 'overview' ); else feature.active = false;
    viewer.select( original.selected || null );
    host.refreshCard();
    feature.sync();
    viewer.setTints( null );
    viewer.spreadOnSelect = original.spread;
  }
}
