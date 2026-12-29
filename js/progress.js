// The daily review's model (lean 1b plan, pass 3): the section's questions filtered, the study
// engine (questions.js) and the runner on her progress store (store.js). No DOM here.
import { engineSteps, Runner } from './questions.js';
import { allNow } from './turns.js';
import { studyDay } from './review.js';
import { getLang } from './i18n.js';
import { loaded } from './content.js';

// a row, fact or question with a langs list belongs to those languages' pages only
const langOk = ( row, lang ) => ! row?.langs || ! lang || row.langs.includes( lang );

// the kinds the panel can show; pass 4 adds name_it and point_it (questions on the model)
// No "Remembered / Not yet" reveal is asked (his word, 2026-12-15): every question tests her. The
// true/false and "choose all" questions are made by the engine from the multiple choice ones.
export const ASK_KINDS = [ 'mcq', 'fill', 'name_it', 'point_it' ];

const isPlain = ( v ) => !! v && typeof v === 'object' && ! Array.isArray( v );

// A question is asked only when every fact it would show is cross-checked (the fact rule: a fact
// is shown only when two publishers of different classes agree). The engine does not look at a
// fact's status, so the page does it here. A reveal of a part's identity shows no fact of its own.
export function factsShown( q, facts, lang = getLang() ) {
  const ids = new Set();
  if ( typeof q.fact === 'string' ) ids.add( q.fact );
  if ( Array.isArray( q.facts ) && ! ( q.kind === 'reveal' && q.template === 'identity' ) ) for ( const f of q.facts ) ids.add( f );
  if ( isPlain( q.why ) ) for ( const f of Object.values( q.why ) ) if ( f !== null ) ids.add( f ); // null: an option without a "why not" line
  for ( const id of ids ) if ( facts.get( id )?.status !== 'cross_checked' || ! langOk( facts.get( id ), lang ) ) return false;
  return true;
}

// The section's filter, before makeEngine (the engine applies none): review.skip_kinds
// ('kind.template'), review.skip_ids, the kinds the panel shows, and the fact rule.
// Returns { data, dropped: { kind, id, kinds, facts } }.
// landmarks 'core': a question about a landmark outside the Core set is left out (cards: the
// section's cards by id; a landmark card has depth 'core' or another depth).
export function filterQuestions( data, what ) { return allNow( filterSteps( data, what ) ); }
function * filterSteps( data, { skipKinds = [], skipIds = [], askKinds = ASK_KINDS, facts = new Map(), landmarks = 'all', cards = new Map(), lang = getLang() } = {} ) {
  const kinds = new Set( skipKinds ), ids = new Set( skipIds ), ask = new Set( askKinds );
  const dropped = { kind: 0, id: 0, kinds: 0, facts: 0, depth: 0 };
  const outsideCore = ( q ) => { const c = cards.get( q.item ); return landmarks === 'core' && !! c && c.type === 'landmark' && c.depth !== 'core'; };
  const list = [];
  let n = 0;
  for ( const q of isPlain( data ) && Array.isArray( data.questions ) ? data.questions : [] ) {
    if ( ++ n % 100 === 0 ) yield;
    if ( ! isPlain( q ) ) continue;
    if ( kinds.has( q.kind + '.' + q.template ) ) dropped.kind ++;
    else if ( ids.has( q.id ) ) dropped.id ++;
    else if ( ! ask.has( q.kind ) ) dropped.kinds ++;
    else if ( ! langOk( q, lang ) || ! factsShown( q, facts, lang ) ) dropped.facts ++;
    else if ( outsideCore( q ) ) dropped.depth ++;
    else list.push( q );
  }
  return { data: Object.assign( {}, data, { questions: list } ), dropped };
}

// partNames for the engine: the manifest's parts without the side ('femur_r' -> 'femur').
export function partNamesOf( manifest ) {
  const out = {};
  for ( const p of manifest?.parts || [] ) {
    if ( ! p || typeof p.id !== 'string' ) continue;
    const id = p.id.replace( /_[rl]$/, '' );
    if ( ! out[ id ] && p.vi && p.en ) out[ id ] = { vi: p.vi, en: p.en };
  }
  return out;
}

// What each part of the model is, for the wording of a question about it ('femur_r' -> 'femur'):
// 'tooth' by its material, else its layer ('bone' when the manifest names none: the bone
// regions). A layer also holds parts that are not of its kind (a joint capsule, a disc or a
// meniscus among the ligaments, a tendon among the muscles, a trunk of a plexus among the nerves):
// a part of a soft layer counts as that kind only when its own Vietnamese name begins with the
// textbook's word for it, else it has no kind (null) and is asked as "which part". A layer with
// no word here (organs) has no kind either. The cartilage of the joint surfaces is shown with the
// ligaments and is a cartilage (its class says so).
const KIND_WORDS = { cartilage: [ 'sụn' ], muscle: [ 'cơ' ], ligament: [ 'dây chằng' ], nerve: [ 'thần kinh', 'dây thần kinh' ],
  vessel: [ 'động mạch', 'tĩnh mạch', 'các động mạch', 'các tĩnh mạch', 'cung mạch', 'cung động mạch', 'cung tĩnh mạch', 'mạng mạch' ] };
export function partKindsOf( manifest ) {
  const out = {};
  for ( const p of manifest?.parts || [] ) {
    if ( ! p || typeof p.id !== 'string' ) continue;
    const id = p.id.replace( /_[rl]$/, '' );
    if ( out[ id ] !== undefined ) continue;
    const layer = p.material === 'tooth' ? 'tooth' : p.class === 'joint_cartilage' ? 'cartilage' : typeof p.layer === 'string' ? p.layer : p.material === 'bone' ? 'bone' : null;
    const name = typeof p.vi === 'string' ? p.vi.trim().toLocaleLowerCase( 'vi' ) : '';
    const words = KIND_WORDS[ layer ];
    out[ id ] = layer === 'bone' || layer === 'tooth' ? layer : words && words.some( ( w ) => name.startsWith( w + ' ' ) ) ? layer : null;
  }
  return out;
}

// The engine and its runner. content: the section's SectionContent (cards, facts, muscles). In steps (js/turns.js), or in one go.
export function makeReview( from ) { return allNow( reviewSteps( from ) ); }
export function * reviewSteps( { tree, content, questions, manifest, section, store, now, zone = null, mode, typeName, askKinds = ASK_KINDS, landmarks = 'all' } ) {
  const review = section.review || {}, lang = getLang(); // (one language for all of it, also when she changes it between two steps)
  const f = yield * filterSteps( questions, { skipKinds: review.skip_kinds, skipIds: review.skip_ids, askKinds, facts: content.facts, landmarks, cards: content.cards, lang } );
  yield;
  const engine = yield * engineSteps( {
    tree,
    cards: { cards: [ ...content.cards.values() ] },
    facts: { facts: [ ...content.facts.values() ].filter( ( fact ) => langOk( fact, lang ) ), muscles: [ ...content.muscles.values() ] },
    questions: f.data,
    partNames: partNamesOf( manifest ),
    partKinds: partKindsOf( manifest ),
    otherNames: ( id ) => loaded.altNames?.get( id ), // (asked at each answer: the file may come after the questions)
    derive: true,
  } );
  const runner = new Runner( { engine, store, now, zone, mode, typeName } );
  return { engine, runner, dropped: f.dropped, count: f.data.questions.length };
}

// review_done's date: day/month without leading zeros (8/12), the same in both languages.
export function shortDate( day ) {
  const m = typeof day === 'string' && day.match( /^(\d{4})-(\d{2})-(\d{2})$/ );
  return m ? Number( m[ 3 ] ) + '/' + Number( m[ 2 ] ) : '';
}

export { studyDay };
