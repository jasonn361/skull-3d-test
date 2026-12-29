#!/usr/bin/env node
// Release check: no landmark's name is ever typed in the daily review, a quiz or the mock exam (person, 2026-12-28:
// "landmarks overlap, make it multiple choice, but for parts of a bone allow written answers"). It is picked, from choices
// that are other places with other names. Only the main parts of js/main_parts.js may be typed.
//
// No browser: the page's own modules and files (tools/page_modules.mjs), every view of the picker, both languages, with
// "answer names by typing" switched on.
// 1. A question answered by typing asks for a number, a whole part, or a listed main part.
// 2. A landmark that is picked has at least three choices; no two of them have a name in common, and no wrong one holds the
//    right one or lies in it by its card. (That they lie apart on the model: tools/landmark_levels/choices.py --check.)
// 3. A sentence with a blank that is now asked with choices keeps its id, its sentence and its turn in the review.
// 4. Every main part listed is a landmark of the app.
// 5. A main part asked in writing is right by its plain word ("head", "shaft", "acromial end") and by the ways a textbook joins
//    it with its bone (TAKEN); the plain word of another main part of the same bone is wrong, and so is what stands under
//    REFUSED. Whatever is typed, every other name that a card shows ("còn gọi", "also called") is right.
// 6. The layers, zones and canals of an inside view (cards bc_...) are marked "inner", so they are picked like landmarks.
// usage: node tools/written_answers/check.mjs [site folder]     -> "WRITTEN ANSWERS: PASS|FAIL", exit code 0 | 1
import { loadPage } from '../page_modules.mjs';

const { views, open, review, load } = await loadPage( process.argv[ 2 ] );
const [ { MAIN_PARTS }, { fold, slotOf }, { askedLine, answerLine, saidLine } ] = await Promise.all( [ 'main_parts', 'questions', 'exam' ].map( load ) );

const TAKEN = { 'femur.head': 'femoral head;chỏm xương;chom xuong dui;head of the femur', 'femur.neck': 'femoral neck;cổ giải phẫu', 'femur.body': 'femoral shaft;thân xương;body of the femur',
  'vertebra_c4.body': 'vertebral body;body of C4;thân đốt sống', 'axis.pedicle': 'pedicle of C2;cuống cung đốt sống', 'rib_1.head': 'head of the 1st rib;chỏm sườn;đầu sườn 1', 'metatarsal_2.head': 'metatarsal head;head of the 2nd metatarsal;chỏm xương bàn chân 2',
  'proximal_phalanx_hand_3.base': 'base of the proximal phalanx;nền đốt gần', 'tooth.root': 'root of the tooth;tooth root', 'stapes.base': 'footplate;đế xương bàn đạp', 'clavicle.sternal_end': 'medial end of the clavicle;đầu trong', 'mandible.ramus': 'mandibular ramus;ngành' };
const REFUSED = { 'femur.head': 'femur;xương đùi;radial head;head of the humerus', 'axis.pedicle': 'cung;vertebra;đốt sống', 'rib_1.head': 'rib;xương sườn I', 'tooth.root': 'tooth;răng;crown', 'clavicle.sternal_end': 'lateral end;clavicle', 'talus.body': 'shaft' };
const met = new Set();
const faults = new Map(); // question id -> the first thing wrong with it
const known = new Set(), typed = new Set(), picked = new Set(), turned = new Set();
for ( const id of views ) {
  const v = open( id );
  for ( const c of v.content.cards.values() ) if ( c.type === 'landmark' ) known.add( c.id );
  for ( const c of v.content.cards.values() ) if ( c.id.startsWith( 'bc_' ) && ! c.inner ) faults.set( c.id, id + ', ' + c.id + ': a layer of an inside view without "inner"' );
  const file = new Map( v.questions.questions.map( ( q ) => [ q.id, q ] ) );
  for ( const lang of [ 'vi', 'en' ] ) {
    const { engine: e } = review( v, lang, { typeName: true } );
    const landmark = ( k ) => { const c = e.cards.get( k ) || {}; return c.type === 'landmark' || !! c.inner; };
    const names = ( q, k ) => { const n = e.answerName( q.id, k ) || {}, own = e.names( k ) || {}; return new Set( [ n[ lang ], own[ lang ], ...( lang === 'vi' ? own.vi_alt || [] : [] ) ].filter( Boolean ).map( fold ) ); };
    const holds = ( a, b ) => ( ( e.cards.get( a ) || {} ).contains || [] ).includes( b );
    for ( const p of e.problems ) if ( /without choices/.test( p ) && ! faults.has( p ) ) faults.set( p, id + ' ' + lang + ', ' + p );
    for ( const q of e.q.values() ) {
      const say = ( what ) => { if ( ! faults.has( q.id ) ) faults.set( q.id, id + ' ' + lang + ', ' + q.id + ': ' + what ); };
      const view = e.view( q, { typeName: true } );
      const right = e.rightOf( q ), all = q.template !== 'number' && right.length > 0 && right.every( landmark );
      if ( view.typed && all ) {
        if ( ! right.some( ( k ) => MAIN_PARTS.has( k ) ) ) say( 'the name of a landmark has to be typed' );
        else typed.add( q.id );
        if ( q.template === 'identity' && MAIN_PARTS.has( q.item ) ) {
          const part = q.item.slice( 0, q.item.lastIndexOf( '.' ) + 1 ), word = ( k ) => k.slice( part.length ).replace( /_/g, ' ' );
          if ( e.judge( q, { typed: word( q.item ) } ).ok !== true ) say( 'its plain word "' + word( q.item ) + '" is not taken' );
          for ( const k of MAIN_PARTS ) if ( k !== q.item && k.startsWith( part ) && ! k.slice( part.length ).includes( '.' ) && e.judge( q, { typed: word( k ) } ).ok !== false ) say( 'takes "' + word( k ) + '", which is another main part' );
        }
      }
      if ( view.typed && q.template === 'identity' ) {
        const other = e.otherNames( q.item ) || {}, takes = ( x ) => e.judge( q, { typed: x } ).ok;
        for ( const x of [ ...other.vi || [], ...other.en || [], ...( TAKEN[ q.item ] || '' ).split( ';' ).filter( Boolean ) ] ) if ( ! takes( x ) ) say( 'does not take "' + x + '"' );
        for ( const x of ( REFUSED[ q.item ] || '' ).split( ';' ).filter( Boolean ) ) if ( takes( x ) ) say( 'takes "' + x + '"' );
        met.add( q.item );
      }
      if ( ( q.kind === 'mcq' || q.kind === 'name_it' ) && ! view.typed && landmark( e.answerOf( q ) ) && q.template === 'identity' ) {
        picked.add( q.id );
        const answer = e.answerOf( q ), keys = view.options.map( ( o ) => o.key );
        if ( keys.length < 3 ) say( 'only ' + keys.length + ' choices' );
        const taken = new Set();
        for ( const k of keys ) { const n = names( q, k ); if ( [ ...n ].some( ( x ) => taken.has( x ) ) ) say( 'two choices have a name in common: ' + k ); for ( const x of n ) taken.add( x ); }
        for ( const k of keys ) if ( k !== answer && ( holds( k, answer ) || holds( answer, k ) ) ) say( 'a wrong choice lies in the right one, or holds it: ' + k );
      }
      if ( q.was ) {
        turned.add( q.id );
        const from = file.get( q.id );
        if ( ! from || from.kind !== q.was || from.item !== q.item || from.text !== q.text ) say( 'not the question of the file any more' );
        if ( slotOf( q ) !== slotOf( from ) || ! e.questionsOf( q.item, 'detail' ).includes( q ) ) say( 'lost its turn in the review' );
        // shown, listed after a test, and read back from a test taken when it was typed
        if ( view.kind !== 'mcq' || ! view.options || ! view.text || ! /____/.test( view.text[ lang ] ) ) say( 'no sentence with choices' );
        if ( ! askedLine( e, view ).includes( '…' ) || ! answerLine( e, view, null ) ) say( 'not listed with its sentence and its answer' );
        if ( ! String( saidLine( e, view, { touched: null }, { typed: 'xyz' } ) ).includes( 'xyz' ) || ! saidLine( e, view, { touched: null }, { show: true } ) ) say( 'an answer typed before is not read back' );
      }
    }
  }
}
for ( const k of [ ...Object.keys( TAKEN ), ...Object.keys( REFUSED ) ] ) if ( ! met.has( k ) ) faults.set( k, k + ' is not asked in writing any more: take it out of the lists of this check' );
for ( const k of MAIN_PARTS ) if ( ! known.has( k ) ) faults.set( k, 'js/main_parts.js: no landmark ' + k );
for ( const line of [ ...faults.values() ].slice( 0, 40 ) ) console.log( line );
if ( faults.size > 40 ) console.log( '... and ' + ( faults.size - 40 ) + ' more' );
console.log( views.length + ' views: ' + picked.size + ' questions let a landmark be picked (' + turned.size + ' of them a sentence with a blank), ' + typed.size + ' may ask for a main part in writing' );
console.log( 'WRITTEN ANSWERS: ' + ( faults.size || ! picked.size ? 'FAIL (' + faults.size + ')' : 'PASS' ) );
process.exit( faults.size || ! picked.size ? 1 : 0 );
