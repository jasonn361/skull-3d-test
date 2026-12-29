// The question runner (6.1 to 6.4), without any page: no DOM, no three.js, no strings of its
// own. It takes the section's files (tree.json, cards.json, facts.json, questions.json), the
// store (store.js) and a clock, and it
//   - lays the items out in tree order with their kinds (the kind order of 6.3, per mode);
//   - plans the day (review.js) and hands out the next question of the daily review, of a
//     card's Questions tab or of a practice station;
//   - judges an answer exactly as 6.1 and 6.2 say, and writes the event through the store.
// What the page draws (the prompt's string key, the item to mark on the model, the options with
// their "why not" facts, the fill's sentence) comes back as plain data; the page turns it into
// words with its own strings.
// The clock and the zone come in from outside (now(), zone), so the self-test can drive whole
// days with a fake clock and the store's memory backend.

import { schedule, answeredOn, kindList, pickKind, planDay, studyDay, MODES } from './review.js';
import { MAIN_PARTS } from './main_parts.js';
import { allNow } from './turns.js';

export const TAP_MM = 8; // a tap this close to a landmark (or to its line anchor) can name it (Q6)
export const STATION_SIZE = 8;
export const KINDS = [ 'name_it', 'point_it', 'mcq', 'fill', 'reveal' ];
const TEMPLATES = [ 'identity', 'orientation', 'attachment', 'articulation', 'number', 'origin', 'insertion', 'clinical', 'shape', 'name_meaning' ];
const DETAIL = [ 'attachment', 'articulation', 'number', 'origin', 'insertion' ]; // the templates "names + detail" adds to the review
const BLANK = '____';
// The day the daily review began to ask about more than bones and landmarks: the muscles, ligaments and nerves, the
// parts of a cut view (type 'part' below). Before it they came up only in tests, so an answer given before it does not
// make a part due: it enters like any other new item, at the day's pace (review.js planDay). Never a day to come.
export const PARTS_FROM = '2026-12-22';

// The fixed prompt of a "name it" by what the item is (Engine.kind): a part is asked as a bone only
// when it is one. A part with no kind (a joint capsule among the ligaments, a tendon among the
// muscles, a part of a cut view) is asked as "which part"; the same for a group.
const NAME_PROMPT = { bone: 'q_name_it_bone', tooth: 'q_name_it_tooth', cartilage: 'q_name_it_cartilage', muscle: 'q_name_it_muscle',
  ligament: 'q_name_it_ligament', nerve: 'q_name_it_nerve', vessel: 'q_name_it_vessel' };
const GROUP_PROMPT = { bone: 'q_name_it_group', tooth: 'q_name_it_teeth', cartilage: 'q_name_it_cartilages' };
// every prompt key a "name it" can carry (the self-test checks each one's wording)
export const NAME_PROMPTS = [ 'q_name_it', 'q_name_it_main', 'q_name_it_part', 'q_name_it_parts', ...Object.values( NAME_PROMPT ), ...Object.values( GROUP_PROMPT ) ];

// The words of a main part's name that stand before its bone's: "shaft of the femur" > shaft, "chỏm xương đùi" and "chỏm đùi"
// > chỏm, "mảnh cung đốt sống cổ" > mảnh cung, "mỏm trán (xương hàm trên)" > mỏm trán. A name that does not say its bone
// ("mỏm chân bướm", "mảnh sàng", "acromial end") has none.
const ENDS = { head: /^(chỏm|đầu)(?= )/i, neck: /^cổ(?= )/i, body: /^thân(?= )/i, base: /^(nền|đế)(?= )/i };
function plainWords( name, key ) {
  if ( typeof name !== 'string' ) return [];
  const last = key.slice( key.lastIndexOf( '.' ) + 1 ), n = name.replace( /\s*\([^)]*\)/g, '' ).trim(), out = n === name ? [] : [ n ];
  const at = n.search( / (of|xương|đốt|cơ) / ), w = at > 0 ? n.slice( 0, at ) : /^(head|neck|shaft|body|base|root|crown)$/.test( n ) ? n : ENDS[ last ] && ( ENDS[ last ].exec( n ) || [] )[ 0 ];
  if ( w ) out.push( w );
  // the long part of a long bone is its shaft or its body; so is that of a rib
  if ( w === 'shaft' ) out.push( 'body' );
  if ( w === 'body' && /^(clavicle|rib_\d+)\.body$/.test( key ) ) out.push( 'shaft' );
  return out;
}
// The ways a bone's name stands behind (or, in English, before) the name of its part: "head of the femur", "femoral head",
// "head of the 2nd metatarsal", "metatarsal head", "body of C4", "vertebral body"; "chỏm xương đùi", "chỏm đùi", "thân xương",
// "thân đốt sống", "đầu sườn 1". after: following the part's word; before: ahead of it (English only).
const ADJECTIVE = { femur: 'femoral', humerus: 'humeral', radius: 'radial', ulna: 'ulnar', tibia: 'tibial', fibula: 'fibular', talus: 'talar', clavicle: 'clavicular',
  mandible: 'mandibular', maxilla: 'maxillary', axis: 'vertebral', atlas: 'vertebral', stapes: 'stapedial', rib: 'costal' };
const ORDINAL = [ 'first', 'second', 'third', 'fourth', 'fifth', 'sixth', 'seventh', 'eighth', 'ninth', 'tenth', 'eleventh', 'twelfth' ];
const ROMAN = [ 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI', 'XII' ];
const nth = ( i ) => ( i + 1 ) + ( [ 'st', 'nd', 'rd' ][ i ] || 'th' );
// a number at the end of a name in digits: "xương sườn I" is "xương sườn 1"
const inDigits = ( x ) => x.replace( / ([IVX]+)$/, ( all, r ) => ( ROMAN.includes( r ) ? ' ' + ( ROMAN.indexOf( r ) + 1 ) : all ) );
function boneForms( names, part ) {
  const texts = ( list ) => list.filter( ( n ) => typeof n === 'string' && n ), after = { en: new Set(), vi: new Set() }, before = new Set();
  for ( const n of texts( [ names.en ] ) ) {
    const short = n.replace( / bone$/, '' ), spelled = short.replace( /^([a-z]+)(?= )/, ( w ) => ( ORDINAL.includes( w ) ? nth( ORDINAL.indexOf( w ) ) : w ) );
    const plain = spelled.replace( /^\d+(st|nd|rd|th) /, '' ).replace( / of the .*$/, '' ), code = /^([CTL]\d+) vertebra$/.exec( n );
    for ( const x of [ n, short, spelled, plain ] ) { after.en.add( x ); before.add( x ); }
    if ( code ) { for ( const x of [ code[ 1 ], 'vertebra', 'a vertebra' ] ) after.en.add( x ); before.add( 'vertebral' ); }
    const adjective = ADJECTIVE[ part ] || ADJECTIVE[ plain ];
    if ( adjective ) before.add( adjective );
  }
  for ( const n of texts( [ names.vi ].concat( names.vi_alt || [] ) ) ) for ( const x of [ n, n.replace( /^xương /, '' ) ] ) {
    for ( const y of [ x, inDigits( x ), x.replace( / [IVX]+$/, '' ).replace( / ngón (tay|chân)$/, '' ) ] ) after.vi.add( y );
    if ( /^xương /.test( n ) ) after.vi.add( 'xương' );
    for ( const y of /^đốt sống/.exec( n ) || [] ) after.vi.add( y );
  }
  if ( part === 'atlas' ) after.en.add( 'C1' );
  if ( part === 'axis' ) after.en.add( 'C2' );
  if ( part === 'atlas' || part === 'axis' ) after.en.add( 'a vertebra' ).add( 'vertebra' );
  if ( part === 'tooth' ) { after.en.add( 'tooth' ).add( 'a tooth' ); before.add( 'tooth' ); after.vi.add( 'răng' ); }
  return { after, before };
}

const isPlain = ( v ) => !! v && typeof v === 'object' && ! Array.isArray( v );
const str = ( v ) => typeof v === 'string' ? v : '';
const BOTH = [ 'vi', 'en' ];
// { vi, en }, both given; in a question that is asked in one language only (its langs), that one
const isText = ( v, q ) => isPlain( v ) && ( q?.langs || BOTH ).every( ( lang ) => !! str( v[ lang ] ) );

// Typed answers are compared without tone marks and case (the search's rule in tree.js: NFD, the
// combining marks removed, the d with stroke mapped to d by hand), and with the spaces at the
// ends dropped and runs of spaces taken as one. A curly apostrophe counts as a straight one and a
// full stop at the end is dropped (an iPad keyboard makes both on its own: smart punctuation,
// and a double tap of the space bar). A hyphen or en dash between words is a space.
export function fold( s ) {
  return String( s == null ? '' : s ).normalize( 'NFD' ).replace( /[\u0300-\u036f]/g, '' ).replace( /[\u0111\u0110]/g, 'd' )
    .replace( /[\u2018\u2019]/g, '\'' ).toLowerCase()
    // a hyphen or dash between two words counts as a space ('gai chau truoc-tren', lean 1b plan 2.3)
    .replace( /([a-z0-9])\s*[-\u2010\u2011\u2013]\s*(?=[a-z0-9])/g, '$1 ' )
    .replace( /\s+/g, ' ' ).replace( /[\s.]+$/, '' ).trim();
}
// a hyphen inside a word, which many books leave out: "sacroiliac joint" is right for "sacro-iliac joint"
const HYPHEN = /[a-z][-\u2010\u2011][a-z]/i, HYPHENS = /([a-z])[-\u2010\u2011](?=[a-z])/gi;
// The folded form without the English articles: "the femur" is the femur, "attachment of patellar ligament to tibia" is
// "attachment of the patellar ligament to the tibia". Only the plain
// word "the" before a space counts (looked for before the tone marks go, so a Vietnamese word
// that folds to "the", such as the word for "body", is never taken for it).
export function bare( s ) {
  return fold( String( s == null ? '' : s ).normalize( 'NFC' ).replace( /(^|\s)the(?=\s)/gi, '$1' ) );
}
// The numbers in a text, in order ('2 - 3,5 cm' gives [ 2, 3.5 ]).
export function numbersIn( s ) {
  const out = [];
  const re = /\d+(?:[.,]\d+)?/g;
  let m;
  while ( ( m = re.exec( String( s == null ? '' : s ) ) ) ) out.push( Number( m[ 0 ].replace( ',', '.' ) ) );
  return out;
}

// A small seeded random source: the same seed gives the same order (an option order that stays
// put after a reload, a station that the self-test can repeat).
export function seeded( seed ) {
  let h = 2166136261;
  for ( const ch of String( seed ) ) { h ^= ch.codePointAt( 0 ); h = Math.imul( h, 16777619 ); }
  let a = h >>> 0;
  return () => {
    a = ( a + 0x6D2B79F5 ) >>> 0;
    let t = a;
    t = Math.imul( t ^ ( t >>> 15 ), t | 1 );
    t ^= t + Math.imul( t ^ ( t >>> 7 ), t | 61 );
    return ( ( t ^ ( t >>> 14 ) ) >>> 0 ) / 4294967296;
  };
}
function shuffled( list, random ) {
  const a = list.slice();
  for ( let i = a.length - 1; i > 0; i -- ) { const j = Math.floor( random() * ( i + 1 ) ); const x = a[ i ]; a[ i ] = a[ j ]; a[ j ] = x; }
  return a;
}

// The slot of a question in its item's kind list: the five kinds of "names only" (a reveal is
// either the identity reveal or the orientation reveal), else a detail slot 'kind.template'.
// A fill asked with choices (Engine._withChoices) keeps the slot of a fill: it takes another form, not another turn.
export function slotOf( q ) {
  const kind = q.was || q.kind;
  if ( q.template === 'orientation' && kind === 'reveal' ) return 'orientation';
  if ( q.template === 'identity' ) return kind;
  return kind + '.' + q.template;
}

// ---- the engine: the files, checked and indexed

// files: { tree, cards, facts, questions } (the parsed JSON files of the section); partNames:
// { partId: { vi, en, vi_alt } } for parts without a card of their own (the manifest's names). An
// item's name comes from questions.json's item_names first (the 5 metatarsals as single bones
// have no card), then from its card, then from partNames. A question that does not fit is left
// out and named in engine.problems (ASCII), never thrown.
// The Parts panel's tree (tree.json version 2: region > layer > group > part) in the form this
// engine walks: regions > one group > items, and groups_of_parts from the group nodes that carry
// a card. An older (version 1) tree is returned as it is.
export function treeForEngine( tree ) {
  if ( ! isPlain( tree ) || tree.version !== 2 || ! Array.isArray( tree.nodes ) ) return tree;
  const groups = {};
  // the parts under a node, each with the layer (bones, muscles, ligaments...) it stands in
  const partsOf = ( n, layer = null ) => ( typeof n === 'string' ? [ { part: n, home: true, layer } ] : isPlain( n ) && typeof n.part === 'string' ? [ { part: n.part, home: true, layer } ]
    : isPlain( n ) && Array.isArray( n.children ) ? n.children.flatMap( ( k ) => partsOf( k, n.kind === 'layer' && typeof n.layer === 'string' ? n.layer : layer ) ) : [] );
  const walk = ( n ) => {
    if ( ! isPlain( n ) || ! Array.isArray( n.children ) ) return;
    if ( n.kind === 'group' && typeof n.card === 'string' ) groups[ n.card ] = { label: n.label, parts: partsOf( n ).map( ( x ) => x.part ) };
    n.children.forEach( walk );
  };
  tree.nodes.forEach( walk );
  return { version: 1, section: tree.section, label: tree.label, groups_of_parts: groups,
    regions: tree.nodes.filter( isPlain ).map( ( r ) => ( { id: r.id, label: r.label, groups: [ { id: 'bones', items: partsOf( r ) } ] } ) ) };
}

// derive: also make the true/false and "choose all that fit" questions from the file's multiple
// choice questions (the page does; the engine tests leave it off unless a case asks)
// partKinds: what each part of the model is, by its id without the side ('bone', 'tooth',
// 'cartilage', 'muscle', 'ligament', 'nerve', or null for a part with no kind); progress.js
// partKindsOf makes it from the manifest. Without it a bone card is a bone, as before.
// otherNames( id ): the other names a card shows ({ vi: [], en: [] }, content/alt_names.json) or undefined; a typed one is right.
export function makeEngine( from ) { return allNow( engineSteps( from ) ); }
// the same in steps (js/turns.js): the questions of the whole body take the page 70 ms
export function * engineSteps( { tree, cards, facts, questions, partNames, partKinds, otherNames, derive } ) {
  const e = new Engine();
  if ( typeof otherNames === 'function' ) e.otherNames = otherNames;
  yield * e._build( treeForEngine( tree ), cards, facts, questions, partNames, partKinds );
  if ( derive ) yield * e._derive();
  return e;
}
const SOME = 40;   // so many of a long list make a step

export class Engine {

  * _build( tree, cards, facts, questions, partNames, partKinds ) {
    this.partKinds = isPlain( partKinds ) ? partKinds : null;
    this.problems = [];
    this.cards = new Map();
    for ( const c of ( isPlain( cards ) && Array.isArray( cards.cards ) ? cards.cards : [] ) ) if ( isPlain( c ) && typeof c.id === 'string' ) this.cards.set( c.id, c );
    this.facts = new Map();
    this.identity = new Map(); // card id -> its identity fact
    this.attach = new Map(); // muscle en -> [ attachment facts ]
    const fx = isPlain( facts ) && Array.isArray( facts.facts ) ? facts.facts : [];
    for ( const f of fx ) {
      if ( ! isPlain( f ) || typeof f.id !== 'string' ) continue;
      this.facts.set( f.id, f );
      if ( f.kind === 'identity' && ! this.identity.has( f.about ) ) this.identity.set( f.about, f );
      if ( f.kind === 'attachment' && f.object && typeof f.object.en === 'string' ) {
        if ( ! this.attach.has( f.object.en ) ) this.attach.set( f.object.en, [] );
        this.attach.get( f.object.en ).push( f );
      }
    }
    this.muscles = new Map();
    for ( const m of ( isPlain( facts ) && Array.isArray( facts.muscles ) ? facts.muscles : [] ) ) if ( isPlain( m ) && typeof m.en === 'string' ) this.muscles.set( m.en, m );
    this.partNames = isPlain( partNames ) ? partNames : {};
    this.itemNames = isPlain( questions ) && isPlain( questions.item_names ) ? questions.item_names : {};
    this.groups = isPlain( tree ) && isPlain( tree.groups_of_parts ) ? tree.groups_of_parts : {};
    this.regions = [];
    yield;
    yield * this._questions( isPlain( questions ) && Array.isArray( questions.questions ) ? questions.questions : [] );
    yield * this._landmarkChoices();
    yield * this._layout( tree );
  }

  // ---- questions made from the file's multiple choice questions (no new facts, no new prose):
  // - true_false: the mcq's own question with one of its options as the proposed answer; true
  //   when it is the mcq's answer. Two from each mcq: its answer and one of its other options.
  // - choose_all: "choose every landmark on this bone" (below).
  * _derive() {
    let n = 0;
    const add = ( q ) => {
      if ( this.q.has( q.id ) ) return;
      this.q.set( q.id, q );
      if ( ! this.byItem.has( q.item ) ) this.byItem.set( q.item, new Map() );
      const slots = this.byItem.get( q.item ), sl = slotOf( q );
      if ( ! slots.has( sl ) ) slots.set( sl, [] );
      slots.get( sl ).push( q );
    };
    const mcqs = [ ...this.q.values() ].filter( ( q ) => q.kind === 'mcq' && ! q.was );
    for ( const q of mcqs ) {
      if ( ++ n % SOME === 0 ) yield;
      const answer = this.answerOf( q );
      const others = q.options.filter( ( k ) => k !== answer );
      if ( ! others.length ) continue;
      const r = seeded( q.id );
      const wrong = others[ r() * others.length | 0 ];
      // which comes first is drawn too (true was always first: a pattern she could learn)
      for ( const claim of r() < 0.5 ? [ answer, wrong ] : [ wrong, answer ] ) {
        add( { id: 'tf:' + q.id + ':' + claim, item: q.item, depth: q.depth, kind: 'true_false', template: q.template,
          base: q.id, claim, answer: claim === answer, fact: q.fact, facts: Array.isArray( q.facts ) ? q.facts.slice() : [], ...( q.langs && { langs: q.langs } ) } );
      }
    }
    // choose_all: "choose every landmark on this bone", for a bone with two or more asked
    // landmarks. Only names that say nothing of their bone are offered (not "head of femur", and
    // not a name that two landmarks share, like "base"); the wrong ones are landmarks of other bones.
    // Landmarks of bones only: with the muscles on, "insertion of pectoralis major" stood among the wrong answers of the
    // humerus, where that muscle does insert. So the question is the same whatever layers are on.
    const onBone = ( part ) => ( this.cards.get( part ) || {} ).type === 'bone';
    const lms = [ ...this.items.entries() ].filter( ( [ id, it ] ) => it.type === 'landmark' && onBone( it.part ) && this.byItem.has( id ) );
    const nameCount = new Map();
    // counted over every landmark card, asked or not (Core leaves some out)
    for ( const [ id, c ] of this.cards ) {
      if ( ++ n % SOME === 0 ) yield;
      if ( c.type === 'landmark' && onBone( c.part ) ) for ( const x of this._forms( id ) ) nameCount.set( fold( x ), ( nameCount.get( fold( x ) ) || 0 ) + 1 );
    }
    const boneWords = new Set();
    for ( const [ id, it ] of this.items ) if ( it.type !== 'landmark' && it.type !== 'part' ) for ( const x of this._forms( id ) ) {
      const w = fold( x ).replace( /^(xuong|cac xuong|nhom xuong) /, '' ).replace( /^the /, '' );
      if ( w.length >= 3 ) { boneWords.add( w ); boneWords.add( w.replace( /s$/, '' ) ); }
    }
    const words = [ ...boneWords ].map( ( w ) => w );
    const GENERIC = new Set( [ 'the', 'of', 'anterior', 'posterior', 'medial', 'lateral', 'superior', 'inferior', 'border', 'surface', 'body', 'head', 'neck', 'base', 'shaft', 'margin', 'area', 'line', 'crest', 'tubercle', 'tuberosity', 'process', 'notch', 'facet', 'apex' ] );
    const plain = ( id ) => {
      const n = this.names( id );
      if ( ! n || ! n.vi || ! n.en ) return false;
      const forms = [ n.vi, n.en ].map( fold );
      if ( forms.some( ( f ) => ( nameCount.get( f ) || 0 ) > 1 ) ) return false;
      // a name of position words only ("anterior border") could be on any bone
      if ( fold( n.en ).split( ' ' ).every( ( w ) => GENERIC.has( w ) ) ) return false;
      return ! forms.some( ( f ) => words.some( ( w ) => ( ' ' + f + ' ' ).includes( ' ' + w + ' ' ) ) );
    };
    const byBone = new Map();
    for ( const [ id, it ] of lms ) {
      if ( ++ n % SOME === 0 ) yield;
      if ( ! it.part || ! plain( id ) ) continue;
      if ( ! byBone.has( it.part ) ) byBone.set( it.part, [] );
      byBone.get( it.part ).push( id );
    }
    for ( const [ bone, own ] of byBone ) {
      yield;
      const it = this.items.get( bone );
      if ( ! it || it.type !== 'bone' || ! this.byItem.has( bone ) || own.length < 2 ) continue;
      const r = seeded( 'all:' + bone );
      const right = shuffled( own.slice(), r ).slice( 0, 3 );
      const others = [ ...byBone.entries() ].filter( ( [ b ] ) => b !== bone ).flatMap( ( [ , l ] ) => l );
      const wrong = shuffled( others, r ).slice( 0, 3 );
      if ( wrong.length < 2 ) continue;
      // nor when an option repeats a word of the bone's own name ("medial sesamoid")
      const own4 = this._forms( bone ).flatMap( ( x ) => fold( x ).split( ' ' ) ).filter( ( w ) => w.length >= 4 && ! [ 'xuong', 'bone', 'bones', 'foot', 'chan', 'cua' ].includes( w ) ).map( ( w ) => w.replace( /s$/, '' ) );
      if ( right.concat( wrong ).some( ( k ) => this._forms( k ).some( ( x ) => own4.some( ( w ) => fold( x ).includes( w ) ) ) ) ) continue;
      add( { id: 'all:' + bone + ':landmarks', item: bone, depth: 'core', kind: 'choose_all', template: 'identity',
        options: right.concat( wrong ), right, facts: [] } );
    }
  }

  * _questions( list ) {
    this.q = new Map();
    this.byItem = new Map(); // item -> Map slot -> [ q ]
    let n = 0;
    for ( const q of list ) {
      if ( ++ n % SOME === 0 ) yield;
      const why = this._refuse( q );
      if ( why ) { this.problems.push( 'question ' + ( isPlain( q ) ? str( q.id ) : '?' ) + ': ' + why ); continue; }
      this.q.set( q.id, q );
      if ( ! this.byItem.has( q.item ) ) this.byItem.set( q.item, new Map() );
      const slots = this.byItem.get( q.item );
      const s = slotOf( q );
      if ( ! slots.has( s ) ) slots.set( s, [] );
      slots.get( s ).push( q );
    }
  }
  // ---- no landmark's name is typed (person, 2026-12-28: landmarks overlap, so a typed name may mean the one beside it)

  // Whether an answer may be asked for in writing: a whole part (a bone, a muscle, a nerve ...) or a main part of one
  // (js/main_parts.js). Any other landmark is picked from choices, and so is a layer, zone or canal of an inside view (inner).
  inWriting( key ) {
    const c = this.cards.get( key ) || {};
    return ( c.type !== 'landmark' && ! c.inner ) || MAIN_PARTS.has( key );
  }
  // The questions that would have a landmark's name typed: a fill becomes a multiple choice question with the same id,
  // sentence and slot, so whatever was answered before still counts and nothing in the schedule moves; a "name it" shows
  // its choices whatever she set (view). One without choices is left out and named in problems.
  * _landmarkChoices() {
    let n = 0;
    for ( const q of [ ...this.q.values() ] ) {
      if ( ++ n % SOME === 0 ) yield;
      let to = q;
      if ( q.kind === 'fill' && q.template !== 'number' && ! this.rightOf( q ).some( ( k ) => this.inWriting( k ) ) ) to = this._withChoices( q );
      else if ( q.kind === 'name_it' && ! this.inWriting( q.item ) && this.nameOptions( q ).length < 2 ) to = null;
      if ( to === q ) continue;
      const slots = this.byItem.get( q.item ), s = slotOf( q ), list = slots.get( s ), at = list.indexOf( q );
      if ( to ) { this.q.set( q.id, to ); list[ at ] = to; continue; }
      this.problems.push( 'question ' + q.id + ': a landmark without choices' );
      this.q.delete( q.id );
      list.splice( at, 1 );
      if ( ! list.length ) slots.delete( s );
      if ( ! slots.size ) this.byItem.delete( q.item );
    }
  }
  // The fill as a multiple choice question, or null: its own options when the file gives them, else those the landmark's
  // name is picked from. was: what it is in the file.
  _withChoices( q ) {
    const answer = this.answerOf( q ), also = Array.isArray( q.accept ) ? q.accept : [];
    const src = Array.isArray( q.options ) ? q : q.template === 'identity' ? this._nameSource( q ) : null;
    const options = src ? src.options.filter( ( k ) => k === answer || ! also.includes( k ) ) : [];
    if ( options.length < 2 || ! options.includes( answer ) ) return null;
    return Object.assign( {}, q, { kind: 'mcq', was: 'fill', options }, isPlain( src.option_names ) ? { option_names: src.option_names } : null );
  }
  _refuse( q ) {
    if ( ! isPlain( q ) || typeof q.id !== 'string' || ! q.id ) return 'no id';
    if ( this.q.has( q.id ) ) return 'id twice';
    if ( typeof q.item !== 'string' || ! q.item ) return 'no item';
    if ( ! KINDS.includes( q.kind ) ) return 'kind';
    if ( ! TEMPLATES.includes( q.template ) ) return 'template';
    if ( q.langs !== undefined && ! ( Array.isArray( q.langs ) && q.langs.length && q.langs.every( ( lang ) => BOTH.includes( lang ) ) ) ) return 'langs';
    if ( q.kind === 'mcq' && ! ( Array.isArray( q.options ) && q.options.length >= 2 && q.options.includes( this.answerOf( q ) ) ) ) return 'mcq options';
    if ( q.kind === 'fill' && ! ( isText( q.text, q ) && ( q.langs || BOTH ).every( ( lang ) => q.text[ lang ].includes( BLANK ) ) ) ) return 'fill text';
    if ( q.kind === 'fill' && q.template === 'number' && numbersIn( q.answer ).length < 1 ) return 'number';
    if ( q.kind === 'fill' && ( q.template === 'attachment' || q.template === 'articulation' ) && ! ( Array.isArray( q.accept ) && q.accept.length ) ) return 'accept';
    if ( q.kind === 'point_it' && q.template === 'attachment' ) return 'point_it about a muscle';
    // a tap on a group is judged against its members: without their list it cannot be judged
    if ( q.kind === 'point_it' && ( this.cards.get( q.item ) || {} ).type === 'group' && ! ( isPlain( this.groups[ q.item ] ) && Array.isArray( this.groups[ q.item ].parts ) ) ) return 'group parts';
    if ( q.kind === 'reveal' && q.template !== 'identity' && typeof q.fact !== 'string' ) return 'reveal fact';
    // the fields shown or accepted in place of the engine's own: a malformed one leaves the
    // question out (a name she sees, or a typed answer marked right, must come from the file as
    // the generator wrote it)
    if ( q.prompt !== undefined && ! isText( q.prompt, q ) ) return 'prompt';
    if ( q.option_names !== undefined ) {
      if ( ! isPlain( q.option_names ) ) return 'option_names';
      for ( const k of Object.keys( q.option_names ) ) if ( ! ( Array.isArray( q.options ) && q.options.includes( k ) && isText( q.option_names[ k ], q ) ) ) return 'option_names ' + k;
    }
    // why_text (F5, F13): an option's own "why not" line; accept_names (F6): an accepted place's
    // name with its bone. Keyed by an option, or by an id of accept, each { vi, en }.
    for ( const [ f, keys ] of [ [ 'why_text', q.options ], [ 'accept_names', q.accept ] ] ) {
      if ( q[ f ] === undefined ) continue;
      if ( ! isPlain( q[ f ] ) ) return f;
      for ( const k of Object.keys( q[ f ] ) ) if ( ! ( Array.isArray( keys ) && keys.includes( k ) && isText( q[ f ][ k ], q ) ) ) return f + ' ' + k;
    }
    if ( q.accept_text !== undefined && ! ( Array.isArray( q.accept_text ) && q.accept_text.every( ( x ) => typeof x === 'string' ) ) ) return 'accept_text';
    if ( q.accept_also !== undefined ) {
      if ( ! Array.isArray( q.accept_also ) ) return 'accept_also';
      for ( const id of q.accept_also ) if ( typeof id !== 'string' || ! this._knows( id ) ) return 'accept_also ' + str( id );
    }
    return null;
  }
  // an item id the engine has a name for (a card, item_names or the part names)
  _knows( id ) { return this.cards.has( id ) || isPlain( this.itemNames[ id ] ) || isPlain( this.partNames[ id ] ); }

  // Items, their types and the tree order: regions in the file's order; under each region its
  // home parts; a group's card, then its members, each with its landmarks (the landmarks of a
  // part in cards.json order). Items the walk does not reach come last, in questions.json order.
  // A type for what the review does with an item, not a list of what it may be: 'landmark',
  // 'bone', 'group', 'metatarsal' (a single one, without a card) and 'part', which is every other
  // card (a muscle, a ligament, a nerve, a part of a cut view, whatever layer comes next).
  * _layout( tree ) {
    // the id a part of the model is asked by: its own, or the one without its side (the tree lists
    // "rib_1_r" and "rib_1_l", the card and the questions are of rib_1)
    const own = ( part ) => ( this.cards.has( part ) || this.byItem.has( part ) ? part : part.replace( /_[rl]$/, '' ) );
    this.members = new Map(); // group card -> its parts, by those ids, each once
    for ( const [ k, g ] of Object.entries( this.groups ) ) if ( isPlain( g ) && Array.isArray( g.parts ) ) this.members.set( k, [ ...new Set( g.parts.map( own ) ) ] );
    const metatarsals = this.members.get( 'metatarsals' ) || [];
    // where each part stands in the tree (its home first): the region and the layer
    const stands = new Map();
    for ( const r of ( isPlain( tree ) && Array.isArray( tree.regions ) ? tree.regions : [] ) ) {
      if ( ! isPlain( r ) || typeof r.id !== 'string' ) continue;
      this.regions.push( r.id );
      for ( const g of Array.isArray( r.groups ) ? r.groups : [] ) for ( const it of ( isPlain( g ) && Array.isArray( g.items ) ? g.items : [] ) ) {
        if ( isPlain( it ) && it.home && typeof it.part === 'string' && ! stands.has( own( it.part ) ) ) stands.set( own( it.part ), { region: r.id, layer: it.layer || null } );
      }
    }
    const typeOf = ( c ) => ( [ 'landmark', 'bone', 'group' ].includes( c.type ) ? c.type : c.type === 'region' ? null : 'part' );
    this.items = new Map();
    yield;
    let n = 0;
    for ( const id of this.byItem.keys() ) {
      if ( ++ n % SOME === 0 ) yield;
      const c = this.cards.get( id );
      const type = c ? typeOf( c ) : metatarsals.includes( id ) ? 'metatarsal' : null;
      if ( ! type ) { this.problems.push( 'item ' + id + ': no card' ); continue; }
      const part = type === 'landmark' ? c.part : id;
      const at = stands.get( own( part ) ) || stands.get( ( this.members.get( part ) || [] ).find( ( m ) => stands.has( m ) ) ) || { region: null, layer: null };
      const isPart = type === 'part' || ( type === 'landmark' && this.cards.has( part ) && typeOf( this.cards.get( part ) ) === 'part' );
      this.items.set( id, { id, type, part, group: type === 'metatarsal' ? 'metatarsals' : null, regions: this._regionsOf( c, at.region, isPart ), core: type !== 'landmark' || c.depth === 'core', layer: at.layer } );
    }
    yield;
    const order = [], done = new Set();
    const landmarks = new Map(), groups = new Map(); // of each part, in the files' order
    for ( const c of this.cards.values() ) if ( c.type === 'landmark' ) { if ( ! landmarks.has( c.part ) ) landmarks.set( c.part, [] ); landmarks.get( c.part ).push( c.id ); }
    for ( const [ k, parts ] of this.members ) for ( const p of new Set( [ k, ...parts ] ) ) { if ( ! groups.has( p ) ) groups.set( p, [] ); groups.get( p ).push( k ); }
    const push = ( id ) => { if ( this.items.has( id ) && ! done.has( id ) ) { done.add( id ); order.push( id ); } };
    const pushPart = ( id ) => { push( id ); for ( const k of landmarks.get( id ) || [] ) push( k ); };
    for ( const part of stands.keys() ) {
      for ( const g of groups.get( part ) || [] ) {
        if ( done.has( 'group:' + g ) ) continue;
        done.add( 'group:' + g );
        push( g );
        for ( const m of this.members.get( g ) ) pushPart( m );
      }
      pushPart( part );
    }
    for ( const id of this.byItem.keys() ) push( id );
    for ( const it of this.items.values() ) if ( it.type === 'metatarsal' ) { const g = this.items.get( it.group ); it.regions = g ? g.regions.slice() : it.regions; if ( ! g ) it.group = null; }
    yield;
    this.order = order;
    this.info = {};
    this.under = new Map(); // part -> the part itself and its landmarks, by their place in the order
    order.forEach( ( id, i ) => {
      const it = this.items.get( id );
      this.info[ id ] = { type: it.type, regions: it.regions, core: it.core, group: it.group, from: it.type === 'part' ? PARTS_FROM : null };
      if ( ! this.under.has( it.part ) ) this.under.set( it.part, [] );
      this.under.get( it.part ).push( i );
    } );
  }
  // The regions of the tree an item is studied under: those its card names, as far as the tree has them. A card may name
  // its region by an id the tree does not have ("cranial" for the neurocranium, or a view of the muscles alone), or name
  // none (most landmarks of the skull): such an item never came up as new. It is studied where its part stands in the
  // tree. A part that is no bone (type 'part'), and its landmarks, always are: the parts list is the textbook's order.
  // here: the region the item's part stands in, or null.
  _regionsOf( card, here, isPart ) {
    const landmark = !! card && card.type === 'landmark';
    const named = ! card ? [] : landmark ? ( Array.isArray( card.regions ) ? card.regions : [] ) : card.home ? [ card.home ] : [];
    if ( ! this.regions.length ) return named.slice();
    const home = ( ( landmark ? this.cards.get( card.part ) : card ) || {} ).home;
    const out = named.map( ( r ) => ( isPart && here && r === home ? here : r ) ).filter( ( r ) => this.regions.includes( r ) );
    return out.length ? [ ...new Set( out ) ] : [ here || this.regions[ 0 ] ];
  }

  item( id ) { return this.items.get( id ) || null; }
  question( qid ) { return this.q.get( qid ) || null; }
  // one of the questions this engine holds (only those were checked when the file was read)
  _held( q ) { return isPlain( q ) && typeof q.id === 'string' && this.q.get( q.id ) === q; }
  answerOf( q ) { return q.answer !== undefined ? q.answer : q.item; }
  // The keys of a question's right answer, as its verdict carries them: the set of a "choose all", every accepted
  // place of a fill (a number as text), a true/false's multiple choice answer, else its one answer. Also asked where a
  // right answer is written out without a verdict (a question left unanswered, a test read back: js/exam.js).
  rightOf( q ) {
    if ( q.kind === 'choose_all' ) return q.right.slice();
    if ( q.kind === 'true_false' ) { const base = this.q.get( q.base ); return [ base ? this.answerOf( base ) : q.claim ]; }
    if ( q.kind === 'point_it' ) return [ q.item ];
    // (what "Show answer" lists: an attachment fill's accept, the muscle's sites only)
    if ( q.kind === 'fill' ) return q.template === 'number' ? [ String( q.answer ) ] : Array.isArray( q.accept ) ? q.accept.slice() : [ this.answerOf( q ) ];
    return [ this.answerOf( q ) ];
  }
  // An answer key's names as the question shows them (its option_names, as on its buttons; a true/false
  // question: its multiple choice's), else the item's names. Used where the right answer is written out.
  answerName( qid, key ) {
    const q = this.q.get( qid );
    const src = q && q.kind === 'true_false' ? this.q.get( q.base ) : q;
    return src ? this._shown( src, key ) : this.names( key );
  }

  // The kind list of an item in a mode ('names' or 'detail'): what the daily review asks. "Names
  // + detail" adds only the attachment, articulation and number questions (6.4); the reveals of
  // clinical, shape and name-meaning facts are never part of the review's rotation.
  kinds( id, mode ) {
    const it = this.items.get( id ), slots = this.byItem.get( id );
    if ( ! it || ! slots ) return [];
    const base = new Set(), detail = [];
    for ( const s of slots.keys() ) if ( s.indexOf( '.' ) < 0 ) base.add( s ); else if ( DETAIL.includes( s.slice( s.indexOf( '.' ) + 1 ) ) ) detail.push( s );
    return kindList( it.type, mode, base, detail );
  }
  // Every slot of an item for the card's Questions tab, whatever the mode: the kind list of
  // "names + detail", then the item's other slots (the clinical, shape and name-meaning reveals,
  // asked nowhere else) in questions.json order.
  tabKinds( id ) {
    const slots = this.byItem.get( id );
    if ( ! this.items.get( id ) || ! slots ) return [];
    const list = this.kinds( id, 'detail' );
    for ( const s of slots.keys() ) if ( ! list.includes( s ) ) list.push( s );
    return list;
  }
  // The question an item brings when it has `counted` counted events.
  questionFor( id, mode, counted ) {
    const pick = pickKind( counted, this.kinds( id, mode ) );
    if ( ! pick ) return null;
    const qs = this.byItem.get( id ).get( pick.kind );
    return qs[ pick.turn % qs.length ];
  }
  // Every question of an item in a mode, in its kind order; mode 'all': every question of the
  // item, in the order of tabKinds (the Questions tab).
  questionsOf( id, mode ) {
    const out = [];
    for ( const k of mode === 'all' ? this.tabKinds( id ) : this.kinds( id, mode ) ) for ( const q of this.byItem.get( id ).get( k ) ) out.push( q );
    return out;
  }
  // The items of a part: the part and its landmarks; a group, the group, its members and their landmarks; tree order.
  _of( id ) {
    const at = new Set( [ id, ...( this.members.get( id ) || [] ) ].flatMap( ( p ) => this.under.get( p ) || [] ) );
    return [ ...at ].sort( ( a, b ) => a - b ).map( ( i ) => this.order[ i ] );
  }
  // The items of a card: a landmark card, the landmark; any other, the items of its part or group.
  cardItems( cardId ) {
    const c = this.cards.get( cardId );
    if ( c && c.type === 'landmark' ) return this.items.has( cardId ) ? [ cardId ] : [];
    return this._of( cardId );
  }
  // The station's pins: landmarks of the region that have a name_it question, core first, each
  // part shuffled by the seed; at most STATION_SIZE.
  stationItems( region, seed ) {
    const r = seeded( seed );
    const inR = this.order.filter( ( id ) => { const it = this.items.get( id ); return it.type === 'landmark' && it.regions.includes( region ) && this.byItem.get( id ).has( 'name_it' ); } );
    const core = shuffled( inR.filter( ( id ) => this.items.get( id ).core ), r );
    const rest = shuffled( inR.filter( ( id ) => ! this.items.get( id ).core ), r );
    return core.concat( rest ).slice( 0, STATION_SIZE );
  }

  // The items of one part, for "Study one part" in the Review panel: focus 'region:<id>' (every
  // item placed in the region) or 'bone:<id>' (a part of any layer, a bone or a muscle, and its
  // landmarks; a group card with its members and their landmarks); tree order; [] for a focus
  // that names nothing. (The word 'bone' is from the days of bones only; it stands in saved picks.)
  partItems( focus ) {
    // a custom pick (Practice > Custom): 'set:' and the parts joined by ',' (every item once, tree order)
    if ( String( focus || '' ).startsWith( 'set:' ) ) {
      const want = new Set( String( focus ).slice( 4 ).split( ',' ).flatMap( ( f ) => ( /^set:/.test( f ) ? [] : this.partItems( f ) ) ) );
      return this.order.filter( ( k ) => want.has( k ) );
    }
    const m = /^(region|bone):(.+)$/.exec( String( focus || '' ) );
    if ( ! m ) return [];
    const id = m[ 2 ];
    if ( m[ 1 ] === 'region' ) return ( this._inRegions().get( id ) || [] ).slice();
    const top = this.items.get( id );
    return top ? ( top.type === 'landmark' || top.type === 'metatarsal' ? [] : this._of( id ) ) : this.members.has( id ) ? this._of( id ) : [];
  }
  // region id -> its items, in tree order (the items never change; the review's first page asks for each region twice)
  _inRegions() {
    if ( ! this._byRegion ) {
      this._byRegion = new Map();
      for ( const k of this.order ) for ( const r of new Set( this.items.get( k ).regions ) ) { if ( ! this._byRegion.has( r ) ) this._byRegion.set( r, [] ); this._byRegion.get( r ).push( k ); }
    }
    return this._byRegion;
  }
  // The parts to pick from: the regions that hold items, then every part and group that is asked, in
  // tree order, each with the layer it stands in (a single metatarsal is studied with its group)
  studyParts() {
    const out = [];
    for ( const r of this.regions ) if ( this.partItems( 'region:' + r ).length ) out.push( { focus: 'region:' + r, kind: 'region', id: r } );
    for ( const k of this.order ) { const it = this.items.get( k ); if ( it.type !== 'landmark' && it.type !== 'metatarsal' ) out.push( { focus: 'bone:' + k, kind: 'bone', id: k, layer: it.layer } ); }
    return out;
  }

  // ---- names and "why not"

  names( key ) {
    if ( isPlain( this.itemNames[ key ] ) ) return this.itemNames[ key ];
    const c = this.cards.get( key );
    if ( c && isPlain( c.names ) ) return c.names;
    if ( isPlain( this.partNames[ key ] ) ) return this.partNames[ key ];
    const m = this.muscles.get( key );
    if ( m ) return { vi: m.vi, en: m.en, vi_alt: Array.isArray( m.vi_alt ) ? m.vi_alt : [] };
    const f = ( this.attach.get( key ) || [] )[ 0 ];
    return f ? { vi: f.object.vi, en: f.object.en, vi_alt: [] } : null;
  }
  // What an item is, for the wording of a question about it: 'landmark', 'bone', 'tooth',
  // 'cartilage', 'muscle', 'ligament', 'nerve', or null (no kind: it is asked as "which part").
  // The card says what the item is taught as, the model (partKinds) what the part is: a bone
  // card is a bone unless the model says its part is something else (a cartilage of the larynx
  // or of a rib), and a muscle, ligament or nerve card has that kind only when the model agrees
  // (a tendon or a joint capsule does not; the cartilage of a joint, shown with the ligaments, is a
  // cartilage). A group has the kind its members share.
  kind( id ) {
    const c = this.cards.get( id );
    if ( c && c.type === 'landmark' ) return 'landmark';
    // a tooth or a group of teeth is never called a bone (its card's home is the teeth row)
    if ( c && c.home === 'teeth' ) return 'tooth';
    const model = this.partKinds;
    const ofPart = ( part ) => {
      if ( ! model ) return undefined;
      const k = model[ part ] !== undefined ? model[ part ] : model[ str( part ).replace( /_[rl]$/, '' ) ];
      return k === undefined ? undefined : ( typeof k === 'string' ? k : null );
    };
    if ( c && c.type === 'group' ) {
      const g = this.groups[ id ];
      const parts = isPlain( g ) && Array.isArray( g.parts ) ? g.parts : [];
      if ( ! model ) return 'bone';
      const kinds = new Set( parts.map( ofPart ) );
      const k = kinds.size === 1 ? [ ...kinds ][ 0 ] : null;
      return typeof k === 'string' ? k : null;
    }
    // a bone card, or a single metatarsal (no card of its own)
    if ( ! c || c.type === 'bone' ) {
      const k = ofPart( id );
      return k === undefined ? 'bone' : k;
    }
    if ( c.type === 'muscle' || c.type === 'ligament' || c.type === 'nerve' || c.type === 'vessel' ) { const k = ofPart( id ); return ! c.subtype && ( k === c.type || k === 'cartilage' ) ? k : null; }
    return null;
  }
  // The fixed prompt of a "name it" about the item, and of the identity questions that reuse it.
  // options: the choices shown with it (none when she types the name). The kind is named only when
  // another choice is of that kind too: "which cartilages" above three groups of ribs, or "which
  // ligament" above three membranes, would give the answer away, so those ask "which part".
  // claim: the one answer proposed with it (true or false). The kind is named only when the claim is
  // of that kind: "which ligament" above a membrane's name would say "false" by itself.
  namePrompt( id, options = null, claim = null ) {
    let k = this.kind( id );
    if ( k === 'landmark' ) return 'q_name_it';
    if ( k && claim !== null ) { if ( this.kind( claim ) !== k ) k = null; }
    else if ( k && Array.isArray( options ) && ! options.some( ( o ) => o !== id && this.kind( o ) === k ) ) k = null;
    return ( this.cards.get( id ) || {} ).type === 'group' ? ( GROUP_PROMPT[ k ] || 'q_name_it_parts' ) : ( NAME_PROMPT[ k ] || 'q_name_it_part' );
  }
  // The prompt of a "name it" that has a main part's name typed: it says that a main part is meant, not a landmark on it.
  _mainPrompt( id ) {
    const c = this.cards.get( id ) || {};
    return c.home !== 'teeth' && this.kind( str( c.part ) || id.slice( 0, id.lastIndexOf( '.' ) ) ) === 'bone' ? 'q_name_it_main' : 'q_name_it_part';
  }
  // The names of a card or part that a typed answer may be: vi, en, every vi_alt (as written).
  _forms( key ) {
    const n = this.names( key );
    if ( ! n ) return [];
    return [ n.vi, n.en ].concat( Array.isArray( n.vi_alt ) ? n.vi_alt : [] ).filter( ( x ) => typeof x === 'string' );
  }
  // The accepted typed forms of a card or part, folded.
  accepted( key ) {
    return [ ...new Set( this._forms( key ).map( fold ).filter( ( x ) => x ) ) ];
  }
  shown( f ) { return !! f && f.status === 'cross_checked'; }

  // One option's "why not" (6.2): the fact that says what it is, or for a name whose identity fact
  // is not cross-checked { fact: null, part } (the page writes "This is {name}, on {bone}").
  // whyText: the question's own line for the option (why_text) or null; the page shows it in place
  // of the fact's sentence when it is there.
  why( q, key ) {
    return Object.assign( this._why( q, key ), { whyText: this._whyText( q, key ) } );
  }
  _why( q, key ) {
    // null: the question gives this option no "why not" line (its key is a part the option does not name)
    if ( isPlain( q.why ) && q.why[ key ] === null ) return { key, fact: null };
    if ( isPlain( q.why ) && typeof q.why[ key ] === 'string' && this.shown( this.facts.get( q.why[ key ] ) ) ) return { key, fact: q.why[ key ] };
    if ( q.template === 'attachment' ) {
      const fs = ( this.attach.get( key ) || [] ).filter( ( f ) => this.shown( f ) );
      const bone = str( ( this.cards.get( q.item ) || {} ).part );
      const f = fs.find( ( x ) => x.about === q.item ) || fs.find( ( x ) => bone && str( x.about ).indexOf( bone + '.' ) === 0 ) || fs[ 0 ];
      return f ? { key, fact: f.id, about: f.about } : { key, fact: null, about: null };
    }
    const f = this.identity.get( key );
    if ( this.shown( f ) ) return { key, fact: f.id };
    const c = this.cards.get( key );
    return { key, fact: null, part: c && c.part ? c.part : key };
  }
  _whyText( q, key ) {
    const t = isPlain( q.why_text ) ? q.why_text[ key ] : null;
    return isText( t, q ) ? t : null;
  }
  // What "Show answer" lists on an attachment fill (F6): one entry per id of accept, in its order,
  // with the name the file gives it (accept_names: the name with its bone) or else the item's
  // own names. null for any other question.
  acceptNames( q ) {
    if ( ! ( q.kind === 'fill' && q.template === 'attachment' && Array.isArray( q.accept ) ) ) return null;
    const own = isPlain( q.accept_names ) ? q.accept_names : {};
    return q.accept.map( ( id ) => ( { id, names: isText( own[ id ], q ) ? own[ id ] : this.names( id ) } ) );
  }

  // ---- what the page shows

  // A question as the page needs it. opts: { typeName, day } (the option order is shuffled by
  // the question and the day, so it stays the same after a reload). promptText: the question's
  // own prompt { vi, en } from the file, shown in place of the kind's fixed prompt (the key in
  // prompt) when it is there. An option's names: its entry in the question's option_names when
  // there is one (the name with its bone), else the item's names; the option is judged by its key.
  // An option of an mcq also carries whyText (its why_text entry or null, F5). An mcq with a text is a sentence with a blank. acceptNames: what
  // "Show answer" lists on an attachment fill (F6), null on any other question.
  view( q, opts ) {
    if ( ! this._held( q ) ) return null;
    const o = opts || {};
    const it = this.items.get( q.item );
    const type = it ? it.type : null;
    const v = { qid: q.id, item: q.item, itemType: type, kind: q.kind, template: q.template, slot: slotOf( q ),
      prompt: null, promptText: isText( q.prompt, q ) ? q.prompt : null, text: isPlain( q.text ) ? q.text : null, mark: null, options: null, typed: false, fact: typeof q.fact === 'string' ? q.fact : null,
      back: null, names: this.names( q.item ), acceptNames: this.acceptNames( q ) };
    const members = type === 'group' && isPlain( this.groups[ q.item ] ) && Array.isArray( this.groups[ q.item ].parts ) ? this.groups[ q.item ].parts.slice() : null;
    v.mark = { type: type === 'metatarsal' ? 'bone' : type, id: q.item, part: it ? it.part : q.item, parts: members || [ it ? it.part : q.item ] };
    const random = seeded( q.id + '|' + ( o.day || '' ) );
    if ( q.kind === 'name_it' ) {
      const opts4 = this.nameOptions( q );
      v.typed = opts4.length < 2 || ( !! o.typeName && this.inWriting( q.item ) );
      // by what the item is: a tooth, a cartilage, a muscle... is never called a bone (namePrompt)
      v.prompt = v.typed && MAIN_PARTS.has( q.item ) ? this._mainPrompt( q.item ) : this.namePrompt( q.item, v.typed ? null : opts4 );
      if ( ! v.typed ) v.options = shuffled( opts4, random ).map( ( key ) => ( { key, names: this._shown( this._nameSource( q ), key ) } ) );
    } else if ( q.kind === 'mcq' ) {
      // (a fill asked with choices: its sentence, in view.text, is the question)
      v.prompt = q.template === 'identity' && ! q.was ? this.namePrompt( q.item, q.options ) : null;
      v.options = shuffled( q.options, random ).map( ( key ) => ( { key, names: this._shown( q, key ), whyText: this._whyText( q, key ) } ) );
    } else if ( q.kind === 'true_false' ) {
      const base = this.q.get( q.base );
      v.prompt = base && base.template === 'identity' ? this.namePrompt( q.item, null, q.claim ) : null;
      v.promptText = base && isText( base.prompt, base ) ? base.prompt : null;
      v.claim = q.claim;
      v.claimNames = this._shown( base, q.claim );
    } else if ( q.kind === 'choose_all' ) {
      v.prompt = 'q_choose_all_landmarks';
      v.options = shuffled( q.options, random ).map( ( key ) => ( { key, names: this._shown( q, key ) } ) );
    } else if ( q.kind === 'point_it' ) {
      v.prompt = 'q_point_it';
    } else if ( q.kind === 'fill' ) {
      v.typed = true;
    } else if ( q.kind === 'reveal' ) {
      v.prompt = q.template === 'orientation' ? 'q_orientation' : null;
      v.back = { card: q.item, facts: q.template === 'identity' ? [] : [ q.fact ], side: q.template === 'orientation' ? 'right' : null };
    }
    // asked about what is marked on the model: "which bone is highlighted?", but also "which FDI number does the
    // highlighted tooth have?" (2026-12-22: in a test that tooth was not marked). Its words tell, so a new one is not missed.
    v.onModel = q.kind === 'name_it' || q.kind === 'point_it' || q.template === 'identity' || /\bhighlighted\b|được tô sáng/i.test( v.promptText ? v.promptText.en || v.promptText.vi : '' );
    return v;
  }
  // The options of a name_it: its own when the file gives them, else those of the item's
  // identity mcq.
  nameOptions( q ) { const s = this._nameSource( q ); return s ? s.options.slice() : []; }
  // the question whose options a name_it uses (with their option_names), or null: itself, the item's multiple choice, or
  // (for a fill asked with choices) its name_it
  _nameSource( q ) {
    if ( Array.isArray( q.options ) && q.options.includes( q.item ) ) return q;
    const slots = this.byItem.get( q.item );
    for ( const s of [ 'mcq', 'name_it' ] ) { const m = slots && slots.get( s ); if ( m && m[ 0 ] && Array.isArray( m[ 0 ].options ) && m[ 0 ].options.includes( q.item ) ) return m[ 0 ]; }
    return null;
  }
  _shown( src, key ) {
    const o = src && isPlain( src.option_names ) ? src.option_names[ key ] : null;
    return isText( o, src ) ? o : this.names( key );
  }
  // The names a typed answer may be: those of the card, and the other names its card shows ("còn gọi", "also called").
  _typedForms( key ) {
    const other = this.otherNames && this.otherNames( key );
    return this._forms( key ).concat( other ? ( other.vi || [] ).concat( other.en || [] ) : [] );
  }
  // A main part by its plain word, which is what a textbook calls it on its own bone: "head", "chỏm", "shaft" or "body" of
  // the femur; and each of its names with the bone's (boneForms). Not a word that another landmark of the bone goes by too.
  _plainForms( key ) {
    if ( ! MAIN_PARTS.has( key ) ) return [];
    const part = key.slice( 0, key.lastIndexOf( '.' ) ), own = this.names( key ) || {}, other = ( this.otherNames && this.otherNames( key ) ) || {}, taken = new Set();
    for ( const o of this.cards.keys() ) if ( o !== key && o.startsWith( part + '.' ) ) for ( const n of this._typedForms( o ) ) for ( const w of [ n, ...plainWords( n, o ) ] ) taken.add( fold( w ) );
    const { after, before } = boneForms( this.names( part ) || {}, part ), forms = new Set();
    // (a name without a plain word, "acromial end", is joined with the bone's as it stands)
    const words = ( list ) => new Set( list.filter( ( n ) => typeof n === 'string' ).flatMap( ( n ) => { const w = plainWords( n, key ); return w.length ? w : [ n ]; } ).filter( ( w ) => ! taken.has( fold( w ) ) ) );
    for ( const w of words( [ own.en ].concat( other.en || [] ) ) ) { forms.add( w ); for ( const n of after.en ) forms.add( w + ' of ' + n ); for ( const n of before ) forms.add( n + ' ' + w ); }
    for ( const w of words( [ own.vi ].concat( own.vi_alt || [], other.vi || [] ) ) ) { forms.add( w ); for ( const n of after.vi ) forms.add( w + ' ' + n ); }
    return [ ...forms ];
  }
  // A typed answer is right when it is a name of one of the keys or one of the question's
  // accept_text forms (the short name of B4, the Arabic and ordinal forms of B6), with a hyphen inside a word or without it, compared
  // folded, or folded without the articles ("the") on both sides.
  _typedRight( q, raw, keys ) {
    const typed = fold( raw ), b = bare( raw );
    const forms = Array.isArray( q.accept_text ) ? q.accept_text.slice() : [];
    for ( const key of keys ) forms.push( ...this._typedForms( key ) );
    if ( keys.includes( q.item ) ) forms.push( ...this._plainForms( q.item ) );
    for ( const x of forms.slice() ) if ( typeof x === 'string' && / [IVX]+$/.test( x ) ) forms.push( inDigits( x ) );
    for ( const x of forms.slice() ) if ( typeof x === 'string' && HYPHEN.test( x ) ) forms.push( x.replace( HYPHENS, '$1' ) );
    return forms.some( ( x ) => typeof x === 'string' && ( fold( x ) === typed || ( !! bare( x ) && bare( x ) === b ) ) );
  }

  // an attachment fill's verdict carries the names "Show answer" lists (acceptNames)
  _withNames( q, v ) { const n = this.acceptNames( q ); if ( n ) v.acceptNames = n; return v; }

  // ---- judging

  // resp, by kind:
  //   name_it, mcq: { pick: key } (an option) or, typed, { typed: text };
  //   fill: { typed: text } or { show: true } ("Show answer": counted as not known);
  //   reveal: { mark: 'remembered' | 'not_yet' };
  //   point_it: { tap: { part, landmark, dist, anchor, area } }: the part hit (base id; '_r' is
  //     dropped), the nearest landmark to the hit point (core or all) with its distance and the
  //     distance to its line anchor in mm (null when it has none), and the area landmark whose
  //     triangles were hit (or null).
  // Returns { valid, ok, right: [ keys ], touched, why }: valid false (nothing to record) for an
  // answer that is not one, such as a reveal without its mark or an empty typed answer. An mcq's
  // why entries carry whyText; an attachment fill's verdict carries acceptNames (as the view).
  judge( q, resp ) {
    const r = isPlain( resp ) ? resp : {};
    const no = { valid: false, ok: null, right: [], touched: null, why: null };
    if ( ! this._held( q ) ) return no;
    const answer = this.answerOf( q );
    if ( q.kind === 'reveal' ) {
      if ( r.mark !== 'remembered' && r.mark !== 'not_yet' ) return no;
      return { valid: true, ok: r.mark === 'remembered', right: [], touched: null, why: null };
    }
    if ( q.kind === 'true_false' ) {
      if ( typeof r.pick !== 'boolean' ) return no;
      return { valid: true, ok: r.pick === q.answer, right: this.rightOf( q ), claimTrue: q.answer, touched: null, why: null };
    }
    if ( q.kind === 'choose_all' ) {
      if ( ! Array.isArray( r.picks ) || ! r.picks.length || ! r.picks.every( ( k ) => q.options.includes( k ) ) ) return no;
      const got = new Set( r.picks );
      const ok = got.size === q.right.length && q.right.every( ( k ) => got.has( k ) );
      return { valid: true, ok, right: this.rightOf( q ), touched: null, why: null };
    }
    if ( q.kind === 'point_it' ) {
      // "I don't know, show me": counted as not known, the right place shown
      if ( r.show === true ) return { valid: true, ok: false, right: this.rightOf( q ), touched: null, why: null, shown: true };
      const t = isPlain( r.tap ) ? r.tap : null;
      if ( ! t || typeof t.part !== 'string' || ! t.part ) return no;
      const part = t.part.replace( /_r$/, '' );
      const it = this.items.get( q.item );
      const near = typeof t.landmark === 'string' && ( ( typeof t.dist === 'number' && t.dist <= TAP_MM ) || ( typeof t.anchor === 'number' && t.anchor <= TAP_MM ) );
      let ok, touched;
      if ( it && it.type === 'landmark' ) {
        // a tap on the landmark's own painted region is right, whatever its card kind (a point
        // landmark painted over a wide surface, like the femur's body, was judged by its pin only)
        ok = t.area === q.item || ( t.landmark === q.item && near );
        touched = t.area || ( near ? t.landmark : part );
      } else if ( it && it.type === 'group' ) {
        // (a group of paired parts lists both sides, "rib_1_r" and "rib_1_l", and a tap names the part without its side:
        // every tap on a true rib was marked wrong)
        ok = ( this.groups[ q.item ].parts || [] ).some( ( p ) => p === part || p.replace( /_[rl]$/, '' ) === part );
        touched = part;
      } else {
        ok = part === q.item;
        touched = part;
      }
      return { valid: true, ok: !! ok, right: this.rightOf( q ), touched, why: null };
    }
    if ( q.kind === 'fill' ) {
      const right = this.rightOf( q );
      if ( r.show === true ) return this._withNames( q, { valid: true, ok: false, right, touched: null, why: null, shown: true } );
      if ( typeof r.typed !== 'string' || ! fold( r.typed ) ) return no;
      let ok;
      if ( q.template === 'number' ) {
        const want = numbersIn( q.answer ), got = numbersIn( r.typed );
        ok = ( want.length === got.length && want.every( ( x, i ) => x === got[ i ] ) ) || this._typedRight( q, r.typed, [] );
      } else {
        // an attachment fill also takes the bones its sites lie on (accept_also, B8)
        const keys = q.template === 'attachment' && Array.isArray( q.accept_also ) ? right.concat( q.accept_also ) : right;
        ok = this._typedRight( q, r.typed, keys );
      }
      return this._withNames( q, { valid: true, ok, right, touched: null, why: null } );
    }
    // name_it and mcq
    const options = q.kind === 'mcq' ? q.options : this.nameOptions( q );
    let ok;
    if ( typeof r.pick === 'string' ) {
      if ( ! options.includes( r.pick ) ) return no;
      ok = r.pick === answer;
    } else if ( typeof r.typed === 'string' && fold( r.typed ) && q.kind === 'name_it' ) {
      ok = this._typedRight( q, r.typed, [ answer ] );
    } else return no;
    const why = q.kind === 'mcq' ? options.map( ( key ) => this.why( q, key ) ) : null;
    return { valid: true, ok, right: this.rightOf( q ), touched: null, why };
  }
}

// ---- the runner: the engine, the store and the clock together

// opts: { engine, store, now(): epoch ms, zone (null: the device's), mode ('names' default),
//   typeName (false), region (null), random() for stations (default Math.random) }.
// the most questions of one "Study one part" round
export const STUDY_MAX = 20;

export class Runner {

  constructor( o ) {
    this.engine = o.engine;
    this.store = o.store;
    this._now = o.now || ( () => Date.now() );
    this.zone = o.zone || null;
    this.mode = MODES.includes( o.mode ) ? o.mode : 'names';
    this.typeName = !! o.typeName;
    this.region = o.region || null;
    this._random = o.random || Math.random;
    this._added = { day: null, ids: [] };
  }
  setMode( m ) { if ( MODES.includes( m ) ) this.mode = m; }
  setTypeName( on ) { this.typeName = !! on; }
  setRegion( r ) { this.region = r || null; }
  today() { return studyDay( this._now(), this.zone ); }
  counted( id ) { return schedule( this.store.eventsOf()( id ), this.zone ).n; }

  // The day's plan (review.js planDay) from the store's events. Call store.flush() first when
  // the panel opens, so kept events are written and another tab's answers are read.
  plan() {
    const e = this.engine;
    const nt = this.store.newToday();
    return planDay( { now: this._now(), zone: this.zone, order: e.order, info: e.info, eventsOf: this.store.eventsOf(),
      newToday: nt, region: this.region, regions: e.regions, added: this._todayAdded() } );
  }
  // True when the "Review" button gets its dot: items are due (6.5). New items alone light no
  // dot (no pressure, Q18).
  hasWork() { return this.plan().due.length > 0; }

  // "Add to today's review" on a card: its items join today's list after the due items; no due
  // date moves. Returns the ids added (in memory for this visit only).
  add( cardId ) {
    const a = this._todayList();
    const out = [];
    for ( const id of this.engine.cardItems( cardId ) ) if ( ! a.includes( id ) ) { a.push( id ); out.push( id ); }
    return out;
  }
  _todayList() {
    const d = this.today();
    if ( this._added.day !== d ) this._added = { day: d, ids: [] };
    return this._added.ids;
  }
  _todayAdded() { return this._todayList().slice(); }

  // The daily review: the plan's list, one question per item.
  review() {
    const p = this.plan();
    const fresh = new Set( p.fresh );
    return new Sequence( this, 'review', p.list.map( ( id ) => ( { id } ) ), { fresh, plan: p } );
  }
  // A card's Questions tab: every question of its items, once each, in kind order, whatever the
  // mode (the mode changes only what the review asks, 6.4). An answer here is stored with src
  // 'tab'; the first graded event of the day counts, whatever its source.
  tab( cardId ) {
    const steps = [];
    for ( const id of this.engine.cardItems( cardId ) ) for ( const q of this.engine.questionsOf( id, 'all' ) ) steps.push( { id, q } );
    return new Sequence( this, 'tab', steps, {} );
  }
  // "Study one part": the part's items, due ones first (earliest due first), then those never
  // seen, then the rest, least known first; at most STUDY_MAX, one question each, its kind the
  // review's next one (one turn on when it was already answered today, so a second round the same
  // day asks it another way). Stored with src 'study': the first graded event of a day counts,
  // whatever its source, so the daily review and the part's study move on together.
  study( focus ) {
    const e = this.engine, evOf = this.store.eventsOf(), today = this.today();
    const rows = e.partItems( focus ).map( ( id, i ) => { const ev = evOf( id ); return { id, i, s: schedule( ev, this.zone ), done: answeredOn( ev, this.zone, today ) }; } );
    const due = rows.filter( ( x ) => x.s.s > 0 && x.s.due <= today ).sort( ( a, b ) => ( a.s.due < b.s.due ? - 1 : a.s.due > b.s.due ? 1 : a.i - b.i ) );
    const fresh = rows.filter( ( x ) => x.s.s === 0 );
    const rest = rows.filter( ( x ) => x.s.s > 0 && x.s.due > today ).sort( ( a, b ) => ( a.s.s - b.s.s ) || ( a.i - b.i ) );
    const steps = [];
    for ( const x of due.concat( fresh, rest ) ) {
      if ( steps.length >= STUDY_MAX ) break;
      const q = e.questionFor( x.id, this.mode, x.s.n + ( x.done ? 1 : 0 ) );
      if ( q ) steps.push( { id: x.id, q } );
    }
    return new Sequence( this, 'study', steps, { focus } );
  }
  // A practice station: 8 landmarks of the region, each a name_it (both modes).
  station( region ) {
    const ids = this.engine.stationItems( region, region + '|' + this._now() + '|' + this._random() );
    const steps = ids.map( ( id ) => ( { id, q: this.engine.byItem.get( id ).get( 'name_it' )[ 0 ] } ) );
    return new Sequence( this, 'station', steps, { region } );
  }
}

// One run of questions: current(), answer( resp ), next(). The review's question for an item is
// chosen when the item comes up (its kind from its counted events); an item answered meanwhile
// (another tab, the Questions tab) is passed over.
export class Sequence {

  constructor( runner, src, steps, extra ) {
    this.runner = runner;
    this.src = src;
    this.steps = steps;
    this.plan = extra.plan || null;
    this.region = extra.region || null;
    this.focus = extra.focus || null;
    this._fresh = extra.fresh || new Set();
    this.index = - 1;
    this._cur = null;
    this.next();
  }
  get total() { return this.steps.length; }
  get done() { return this._cur === null; }
  current() { return this._cur ? this._cur.view : null; }

  // Moves to the next question; returns its view, or null at the end. A question left without an
  // answer is simply passed (nothing is stored; a due item stays due).
  next() {
    const r = this.runner, e = r.engine;
    this._cur = null;
    while ( ++ this.index < this.steps.length ) {
      const st = this.steps[ this.index ];
      let q = st.q;
      if ( ! q ) {
        const evs = r.store.eventsOf()( st.id );
        if ( answeredOn( evs, r.zone, r.today() ) ) continue; // already answered today
        const s = schedule( evs, r.zone );
        q = e.questionFor( st.id, r.mode, s.n );
        if ( ! q ) continue;
      }
      this._cur = { q, id: st.id, verdict: null, view: e.view( q, { typeName: r.typeName, day: r.today() } ) };
      this._cur.view.src = this.src;
      this._cur.view.index = this.index;
      this._cur.view.total = this.steps.length;
      return this._cur.view;
    }
    return null;
  }

  // Judges the answer and, when it is a real answer, writes it (the first one only: a second
  // answer to the same question returns the first verdict). Returns the verdict with
  //   write: the store's promise ({ saved, event, status }), or null when nothing is stored;
  //   record: what was stored ({ item, q, kind, src, ok, newToday }), or null.
  answer( resp ) {
    const c = this._cur;
    if ( ! c ) return { valid: false, ok: null, right: [], touched: null, why: null, write: null, record: null };
    if ( c.verdict ) return c.verdict;
    const r = this.runner;
    const v = r.engine.judge( c.q, resp );
    if ( ! v.valid ) return Object.assign( v, { write: null, record: null } );
    const newToday = this.src === 'review' && this._fresh.has( c.id ) && r.counted( c.id ) === 0;
    const record = { item: c.id, q: c.q.id, kind: c.q.kind, src: this.src, ok: v.ok, newToday, region: r.region };
    c.verdict = Object.assign( v, { record, write: r.store.save( record ) } );
    return c.verdict;
  }
}
