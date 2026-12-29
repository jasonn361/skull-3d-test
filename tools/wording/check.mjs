#!/usr/bin/env node
// Wording check for every sentence of the app, in both languages (person, 2026-12-28: "do a grammar fix for the
// vietnamese language. My friend used it and the grammar and language sucks", "Same for the English").
// The style: Vietnamese as a Vietnamese anatomy teacher writes it, English as an anatomy textbook does. The rules
// with examples are in README.md beside this file; each fault below names its own way out.
//   node tools/wording/check.mjs            every text; exit 1 when a text breaks a rule
//   node tools/wording/check.mjs --all      also list the old texts that still wait for their rewording
//   node tools/wording/check.mjs --json     the findings as JSON
//   node tools/wording/check.mjs --known    write known.json anew: the texts of today that break a rule (see below)
// It looks at sentences only. Names are not its business (tools/names, tools/caps), nor is the mixing of
// languages (iPad check `language`), nor capitals and dashes (tools/caps/check.mjs).
// It fails on:
//  1. a text that breaks a style rule (FAULTS below);
//  2. an old sentence that tools/wording/tables has a new wording for: a build tool brought it back. Run
//     `python3 tools/wording/fix.py` after the build, and `python3 tools/wording/fix.py --sources` once to
//     correct the sentence where the builder keeps it.
//  3. a list of names that the page's code puts into a sentence with commas only ("only in the upper limb, lower
//     limb so far"): js/i18n.js listOf() writes "and" / "và" before the last name.
//  4. a line of the install page (cai-dat.html) that the app (js/i18n.js) does not say in the same words.
// known.json lists the cards, facts and questions whose texts broke a rule on the day the check was written
// and have not been reworded yet (the rewording goes pack by pack). It only ever gets shorter: a NEW text never
// goes into it. The same sentence in another place (a line that a build tool copies from such a card) waits with it. A new text that breaks a rule is written again; when a rule is wrong for it, its id goes under
// "fine" with the reason.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { id, shown } from './shown.mjs';

const HERE = path.dirname( fileURLToPath( import.meta.url ) );
const ROOT = path.resolve( HERE, '../..' );
const args = process.argv.slice( 2 );

// ---- the texts ------------------------------------------------------------------------------------------------
// (shown.mjs; kind: 'content', 'tip' (memory tips speak to the student), 'ui' (the page's own words), 'word' (one word
// alone on a button: only the rules that name this kind))
function* texts() {
  for ( const t of shown( ROOT ) ) if ( t.kind === 'page' ) yield { ...t, kind: 'ui' }; else if ( [ 'content', 'tip', 'ui', 'word' ].includes( t.kind ) ) yield t;
}

// ---- the rules -----------------------------------------------------------------------------------------------
// [ language, kinds, pattern, what to write instead ]. A pattern is kept narrow: it must not fire on a sentence
// that a textbook would print. \b does not know Vietnamese letters, so the Vietnamese patterns use B and E.
const B = '(?<![\\p{L}\\p{N}])', E = '(?![\\p{L}\\p{N}])';
const vi = ( s, f = 'u' ) => new RegExp( s.replace( /<</g, B ).replace( />>/g, E ), f );
const ALL = [ 'content', 'tip', 'ui' ], TEXT = [ 'content', 'tip' ], CARD = [ 'content' ];
const FAULTS = [
  // Vietnamese
  [ 'vi', ALL, vi( '<<[Nn]ó>>' ), 'no "nó" for a bone, a muscle or any part: name it again, or write "xương này", "cơ này", "mặt khớp này"' ],
  // ("chúng" is right after a plural named in the same text; "được … bởi" is right before a long list: second reading, 2026-12-28)
  [ 'vi', ALL, vi( '^(?:(?!<<(?:[Cc]ác|[Nn]hững|[Hh]ai|[Bb]a|[Bb]ốn|[Nn]ăm|[Ss]áu|[Bb]ảy|[Tt]ám|[Nn]hiều|[Mm]ọi)>>)[^])*?<<[Cc]húng>>(?! ta>>)' ), '"chúng" needs a plural named before it in the same text ("các xương cổ tay … giữ vững chúng"): else write "các xương này", "hai cơ này", or name them again' ],
  [ 'vi', ALL, vi( 'được (cấp máu|chi phối|nuôi dưỡng) (chủ yếu )?bởi (?![^.;]{60,})' ), 'with a short agent write "do … cấp máu", "do … chi phối" (the textbook\'s order); "được … bởi" stands only before a long list (60 letters or more)' ],
  [ 'vi', TEXT, vi( '<<do (?:(?! (?:tạo nên|tạo thành|hợp thành|cấp máu|chi phối)>>)[^.;:]){75,}? (tạo nên|tạo thành|hợp thành|cấp máu|chi phối)>>' ), 'the agent between "do" and its verb is too long to read: write "được tạo nên bởi …", "được cấp máu bởi …", or turn the sentence round with "gồm"' ],
  [ 'vi', TEXT, vi( '<<bắt ngang>>' ), 'write "bắc ngang (qua)" for a part that lies across another; "bắt chéo" only for crossing at an angle' ],
  [ 'vi', TEXT, vi( '<<chạy tiếp theo>>|<<là sự tiếp tục của>>' ), 'a vessel that continues another: "Động mạch khoeo tiếp theo động mạch đùi" (the textbook\'s wording)' ],
  [ 'vi', TEXT, vi( '<<cùng (xương|khớp|đám rối|các đốt sống|đốt sống|dây chằng) cùng>>' ), 'write "cùng với" before a name that has "cùng" (sacral) in it, so that the two words are not read as one' ],
  // (second reading, round 2: one name for one thing, and turns that a Vietnamese teacher does not write)
  [ 'vi', TEXT, vi( '<<thần kinh sống>>' ), 'a spinal nerve is "thần kinh gai sống", as the VTT book writes it' ],
  [ 'vi', TEXT, vi( '<<ngành (trước|sau)>>' ), 'the branches of a spinal nerve are "nhánh trước" and "nhánh sau" ("ngành" is the ramus of a bone)' ],
  [ 'vi', TEXT, vi( '<<nhân nhầy>>' ), 'the core of an intervertebral disc is "nhân tủy", as the VTT book writes it' ],
  [ 'vi', TEXT, vi( '<<[Xx]ương đốt bàn(?! chân)' ), 'a bone of the hand is "xương bàn tay" (the app\'s name); a bone of the foot is "xương đốt bàn chân", written in full' ],
  [ 'vi', TEXT, vi( '<<mặt nhĩ>>' ), 'the ear-shaped surface is "diện nhĩ" (the app\'s name)' ],
  [ 'vi', TEXT, vi( '<<gợi đến hình>>' ), 'write "gợi hình ảnh …" ("Tên ổ cối gợi hình ảnh lòng cối")' ],
  [ 'vi', TEXT, vi( '<<cử động [^.;,]{0,20}trên nhau>>' ), 'bones move "so với nhau"; only "trượt trên nhau" (glide on each other) takes "trên"' ],
  [ 'vi', TEXT, vi( '<<giữ (?!vững)[^.;,:]{0,70} với nhau>>' ), '"giữ … với nhau" is the English turn: write "liên kết … với nhau"' ],
  [ 'vi', TEXT, vi( '“([^”]+)” chỉ \\1(?![\\p{L}])' ), 'a word is not explained by itself (“lưỡi” chỉ lưỡi): name the two attachments, "xương móng (“móng”) và lưỡi"' ],
  [ 'vi', TEXT, vi( '^Củ [^.;,]*? là (một )?củ (tròn )?nhỏ>>(?! hơn)' ), 'a tubercle is not defined as a small tubercle: "là một chỗ gồ nhỏ …"' ],
  [ 'vi', TEXT, vi( '<<(thiếu|không có|vắng mặt)[^.;]*: chỉ (gặp )?ở khoảng' ), 'after saying that a part is rarely missing, say who lacks it ("chỉ khoảng 2–3% số người không có cơ này"): "chỉ gặp ở …" reads as how many have it' ],
  // (full reading: every sentence that no sample had held)
  [ 'vi', TEXT, vi( '<<gập (khuỷu|gối|cổ|hông|thân|cột sống|các ngón|ngón|cẳng|đùi|cánh tay|bàn|đầu)>>' ), 'the movement of a joint is "gấp" ("gập góc", "gập lại" are right for a bend or a fold)' ],
  [ 'vi', TEXT, vi( '<<khớp bàn ngón>>' ), 'write "khớp bàn – đốt" (one short name for the joints at the base of the fingers and toes)' ],
  [ 'vi', TEXT, /(?<!huyệt )(?<!ổ )(?<!cung )răng hàm (trên|dưới)(?![\p{L}])/iu, '"răng hàm" alone is a molar: for all the teeth of a jaw write "răng của hàm trên / dưới" (tools/wording/fix.py does it)' ],
  [ 'vi', TEXT, /(?<!bên )phải được(?![\p{L}])/iu, '"cổ chân phải được cắt" reads as "must be cut": write "cổ chân bên phải được cắt"' ],
  [ 'vi', TEXT, vi( '<<(xương sườn|đốt sống( (cổ|ngực|thắt lưng|cùng|cụt))?|xương bàn tay|xương đốt bàn chân) \\d' ), 'vertebrae, ribs and the bones of hand and foot are counted in Roman numerals: "xương sườn IV", "đốt sống ngực V" (a code stays: T5)' ],
  [ 'vi', TEXT, vi( '<<bám (gốc )?từ>>' ), 'a muscle\'s origin: "có nguyên ủy ở …"; its insertion: "bám tận vào …"' ],
  [ 'vi', TEXT, vi( '<<nguyên ủy (một phần )?từ>>' ), 'a muscle\'s origin: "có nguyên ủy ở …" ("nguyên ủy" is a noun, not a verb)' ],
  [ 'vi', TEXT, vi( '<<(cơ|đầu|bó|phần)( [^.,;:]{0,40})? bắt nguồn từ(?! (tiếng|từ|chữ|tên)>>)' ), 'a muscle\'s origin: "có nguyên ủy ở …" ("bắt nguồn từ" is for a word: "bắt nguồn từ tiếng Hy Lạp")' ],
  [ 'vi', TEXT, vi( '<<đến từ (chữ|tiếng|từ)>>' ), 'a name\'s origin: "bắt nguồn từ tiếng Latin …", "bắt nguồn từ tiếng Hy Lạp …"' ],
  [ 'vi', TEXT, vi( '<<[Cc]hữ (Latin|Hy Lạp)>>' ), 'write "từ Latin …", "tiếng Hy Lạp …" (a word, not a letter)' ],
  [ 'vi', TEXT, vi( '<<(cục xương|u nhỏ|sần sùi|chĩa|chúc( mạnh)? (xuống|ra|vào|lên)|cái (gờ|mấu|mỏm|hố|rãnh|lỗ|khuyết)|máu nuôi|xương ống chân)>>' ), 'an everyday word where the textbook has its own: củ, mấu, gồ ghề, hướng (xuống dưới), gờ xương, được cấp máu' ],
  [ 'vi', CARD, vi( '<<cái (nêm|quạt)>>' ), 'a card gives the shape: hình nêm, hình quạt (a memory tip may draw the picture: "Chêm là cái nêm")' ],
  [ 'vi', CARD, vi( '<<[Bb]ạn>>' ), 'a card speaks of the part, not to the student: no "bạn" ("sờ được dưới da", not "bạn sờ thấy")' ],
  [ 'vi', ALL, vi( '<<(của của|là là|và và|ở ở|các các|những những|được được|có có|với với|vào vào|trong trong|một một)>>' ), 'a word stands twice' ],
  // (the person, 2026-12-29: "is landmakr the correct translation for Vietnamese or should it use something lese". VTT,
  // pages 6, 8 and 9: "Mỗi chi tiết giải phẫu có một tên riêng"; it keeps "mốc" for a point by which one finds another)
  [ 'vi', [ 'ui', 'word' ], vi( '<<[Mm]ốc>>' ), 'a named feature of a bone (landmark) is "chi tiết giải phẫu", alone or on a button, and "chi tiết" inside a sentence, as the VTT book writes it' ],
  [ 'vi', TEXT, vi( '<<([Cc]ác|[Mm]ọi|[Nn]hững|[Tt]ất cả) mốc>>|<<[Mm]ốc (giải phẫu|này|nào|cốt lõi|mở rộng|số \\d|của (xương|răng|cơ|dây chằng))' ), '"mốc" is only a point by which one finds or measures something else ("góc ức là mốc để tìm xương sườn II"); a named feature is "chi tiết (giải phẫu)"' ],
  [ 'vi', TEXT, vi( 'được tô sáng được' ), '"được" twice in a row: "Răng được tô sáng có ký hiệu gì …"' ],
  // English
  [ 'en', CARD, /\b(you|your|yours|you're|you'll)\b/i, 'a card is in the third person: "is palpable", "can be felt", not "you can feel"' ],
  [ 'en', CARD, /(^|[.!?;:] )((Hold|Place|Put|Turn|Take) (it|the bone|this bone|the tooth)|Look at|Note that|Notice|Remember|Imagine|Think of|Feel for|Run your)\b/i, 'no orders in a card: describe the part ("The head faces upwards and medially"), do not tell the reader what to do' ],
  [ 'en', TEXT, /\b(it's|that's|there's|don't|doesn't|can't|isn't|aren't|won't|didn't|wasn't)\b/i, 'no contractions: write the words out' ],
  [ 'en', TEXT, /\bbig toes?\b/i, 'the term is "great toe" (Terminologia Anatomica: hallux)' ],
  [ 'en', TEXT, /\b(bumps?|knobs?|bony block|lump of bone)\b/i, 'name the kind of projection: tubercle, tuberosity, process, prominence, eminence' ],
  [ 'en', TEXT, /\bunderside\b/i, 'write "inferior surface" (or plantar, palmar)' ],
  [ 'en', TEXT, /\b(inner|outer) (surface|side|border|edge|end|aspect|face|margin|half|third|part|wall|corner)\b/i, 'write medial or lateral for a limb, internal or external for the skull and hollow parts' ],
  [ 'en', TEXT, /(?<!\bin )\b(front|back) of the (?!(hand|head|neck|thigh|leg|knee|elbow|forearm|arm|upper arm|shoulder|wrist|ankle|foot|trunk|chest|abdomen|mouth|throat|eye|heel|calf|ear|hip|joint|skull|tongue|nose)\b)/i, 'for a bone or a landmark write "anterior surface (aspect, part) of the …", "posterior surface of the …"; "in front of" and "the back of the hand" are fine' ],
  [ 'en', TEXT, /\b(is|are) supplied with blood by\b/i, 'write "receives its blood supply from …"' ],
  [ 'en', TEXT, /(?<!\b(?:sutures?|rami|ramus|borders?|margins?|lines?|lips?|crests?|ridges?|halves|arches|fibres) )\bmeets?\b[^.;]*\b(joint|suture|symphysis)\b/i, 'bones and articular surfaces articulate: "articulates with … at the … joint (suture)"; two sutures, borders, rami, lines or lips meet' ],
  [ 'en', ALL, /\b(centers?|centered|fibers?|colored|colors?|neighbor\w*|tumors?|esophag\w+|hematoma\w*|hemorrhag\w+|anesthe\w+|edema|toward|gray matter)\b|\b(?!(size|sized|sizes|seize|seized|seizes|prize|prized|capsize|resize)\b)[a-z]+i(ze|zes|zed|zing|zation)\b/, 'British spelling, as in the rest of the app: centre, fibre, neighbouring, oesophagus, haematoma, towards, stabilise' ],
  // (second reading, round 2)
  [ 'en', TEXT, /: The ____/, 'a fill-in goes on in lower case after the part\'s name: "Femur: the ____ is …"' ],
  [ 'en', TEXT, /^Which bone does the (?!(long head|short head) )(?![^?]* (muscle|sphincter|constrictor) (arise|insert))/, 'a muscle\'s name stands without an article ("Which bone does lateral pterygoid insert on?"); a part of a muscle and a name that ends in muscle, sphincter or constrictor take one' ],
  [ 'en', TEXT, /\b(tubercle|tuberosity) is an? ((small|large|rounded|rough|low) )*\1\b/i, 'a tubercle is not defined as a tubercle: prominence, elevation, eminence' ],
  [ 'en', TEXT, /\b(absent|missing|lacking)\b[^.;]*: in only about\b/i, 'after saying that a part is rarely absent, say who lacks it ("only about 2 to 3% of people lack it")' ],
  [ 'en', TEXT, /\b[Ss]its\b/, 'a part lies, is situated or rests: not "sits"' ],   // (SITS, the rotator cuff's letters, is no verb)
  [ 'en', TEXT, /\bknuckle joints?\b|\b(tip|middle) joints?\b/i, 'name the joint: metacarpophalangeal, proximal or distal interphalangeal' ],
  [ 'en', ALL, /\b(the|a|an|of|to|in|on|is|are|and|with|at|by|for|from) \1\b/i, 'a word stands twice' ],
  // both
  [ '*', TEXT, /"|(^|[\s(])'[^']{2,}'/, 'quotation marks are “…” in both languages' ],
  [ '*', ALL, / {2,}/, 'two spaces in a row' ],
  [ '*', ALL, /[^\s(“"'‘] [,.;!?](?![.\d])/, 'a space before a punctuation mark' ],
  [ '*', ALL, /[\p{L}\)][,;][\p{L}]/u, 'no space after a comma or a semicolon' ],
  [ '*', TEXT, /\(\s*\)|\(\s+\S|\S\s+\)/, 'an empty bracket, or a space inside a bracket' ],
];

// ---- run -----------------------------------------------------------------------------------------------------
const knownFile = path.join( HERE, 'known.json' );
const known = fs.existsSync( knownFile ) ? JSON.parse( fs.readFileSync( knownFile, 'utf8' ) ) : { old: [], fine: {} };
const waiting = new Set( known.old || [] );
const fineIds = Object.keys( known.fine || {} ), fine = { has: ( key ) => fineIds.some( ( k ) => k.length >= 7 && key.startsWith( k ) ) }; // (the 7 letters of the message are enough)
const tables = { vi: new Map(), en: new Map() };
const tablesDir = path.join( HERE, 'tables' );
if ( fs.existsSync( tablesDir ) ) for ( const f of fs.readdirSync( tablesDir ).sort() ) {
  const lang = f.split( '-' )[ 0 ];
  if ( tables[ lang ] && f.endsWith( '.json' ) ) for ( const [ o, n ] of Object.entries( JSON.parse( fs.readFileSync( path.join( tablesDir, f ), 'utf8' ) ) ) ) if ( o !== n ) tables[ lang ].set( o, n );
}
for ( const lang of [ 'vi', 'en' ] ) for ( const n of new Set( tables[ lang ].values() ) ) tables[ lang ].delete( n ); // a wording that is also a new one

const findings = [], old = [], seen = new Set(), today = new Set();
let count = 0;
// every place a text stands in: a text waits when one of its places is on the list of known.json, so a sentence that
// a build tool copies from a card that still waits (a line lent to an inside view) is old there too, not a new fault
const all = [ ...texts() ], places = new Map();
for ( const t of all ) { const k = id( t.lang, t.text ) + t.kind; if ( ! places.has( k ) ) places.set( k, [] ); places.get( k ).push( t.where ); }
for ( const t of all ) {
  const key = id( t.lang, t.text );
  if ( seen.has( key + t.kind ) ) continue;
  seen.add( key + t.kind );
  count ++;
  if ( t.kind !== 'ui' && tables[ t.lang ].has( t.text ) ) { findings.push( { ...t, id: key, why: 'an old sentence is back (a build tool wrote it): run python3 tools/wording/fix.py, and fix.py --sources once. New wording: ' + tables[ t.lang ].get( t.text ) } ); continue; }
  const whys = FAULTS.filter( ( [ lang, kinds, re ] ) => ( lang === '*' || lang === t.lang ) && kinds.includes( t.kind ) && re.test( t.text ) ).map( ( f ) => f[ 3 ] );
  if ( ! whys.length || fine.has( key ) ) continue;
  const at = places.get( key + t.kind );
  for ( const w of at ) today.add( w );
  const waits = at.some( ( w ) => waiting.has( w ) );
  for ( const why of whys ) ( waits ? old : findings ).push( { ...t, id: key, why, places: at } );
}

// a sentence that the app shows never says that books differ (the person's rule: what books dispute is not shown).
// The app shows a card's line when every fact it tells is cross-checked, and a fact's own text when the fact is
// (sentences() and factLines() in js/content.js); a disputed fact keeps its text in the files and is hidden.
const DIFFER = {
  en: /\b(books?|textbooks?|sources?|authors?|authorities|accounts) (differ|disagree|vary)\b|\bdiffers? between (sources|books|textbooks|authors)\b|\bdepending on the (book|source|textbook)\b|\bsome (English |Vietnamese )?(text)?books (call|describe|place|give|count|divide|say|number)\b|\b(is|are) disputed\b/i,
  vi: vi( '(sách|nguồn|tài liệu|tác giả)[^.;:]{0,30}(khác nhau|không thống nhất|chưa thống nhất)|<<tùy (sách|tài liệu|nguồn)>>|<<[Mm]ột số (sách|tài liệu|tác giả)>>|<<[Cc]ó (sách|tài liệu)>>|<<còn tranh cãi>>' ),
};
for ( const dir of fs.readdirSync( path.join( ROOT, 'content' ), { withFileTypes: true } ).filter( ( d ) => d.isDirectory() ).map( ( d ) => d.name ).sort() ) {
  const read = ( n ) => { const f = path.join( ROOT, 'content', dir, n ); return fs.existsSync( f ) ? JSON.parse( fs.readFileSync( f, 'utf8' ) ) : null; };
  const facts = read( 'facts.json' ), cards = read( 'cards.json' );
  if ( ! facts || ! Array.isArray( facts.facts ) ) continue;
  const shown = new Map( facts.facts.map( ( f ) => [ f.id, f.status === 'cross_checked' ] ) );
  const says = ( file, at, text ) => { for ( const lang of [ 'vi', 'en' ] ) if ( typeof text?.[ lang ] === 'string' && DIFFER[ lang ].test( text[ lang ] ) ) findings.push( { file, at, where: file + '#' + at + '#' + lang, lang, kind: 'content', text: text[ lang ], id: id( lang, text[ lang ] ),
    why: 'a sentence that the app shows says that books differ: mark its fact "disputed" (the app then hides it) or take the disputed part out, see tools/wording/notes_out.py' } ); };
  for ( const f of facts.facts ) if ( shown.get( f.id ) ) says( `content/${ dir }/facts.json`, f.id, f.text );
  for ( const c of cards?.cards || [] ) for ( const part of [ 'core', 'extra' ] ) for ( const row of c.text?.[ part ] || [] ) {
    if ( row.facts_in_text?.length && row.facts_in_text.every( ( k ) => shown.get( k ) ) ) says( `content/${ dir }/cards.json`, c.id, row );
  }
  // a memory tip that rests on a disputed fact (refers_to names it) is hidden like the fact; no shown tip says that books differ
  for ( const part of Object.values( read( 'tips.json' )?.parts || {} ) ) for ( const tip of part.tips || [] ) {
    if ( tip.checked?.status !== 'checked' ) continue;
    for ( const key of [ 'text', 'why', 'caveat' ] ) says( `content/${ dir }/tips.json`, tip.id, tip[ key ] );
    for ( const ref of tip.refers_to || [] ) if ( shown.get( ref ) === false ) findings.push( { file: `content/${ dir }/tips.json`, at: tip.id, where: `content/${ dir }/tips.json#${ tip.id }#disputed`,
      lang: '*', kind: 'content', text: tip.text?.vi || tip.text?.en, id: id( '*', tip.id + ref ), why: `the tip rests on ${ ref }, which is not cross-checked: mark the tip "disputed" too, see tools/wording/notes_out.py` } );
  }
}

// names joined for a sentence: the value of a slot of fill(), or of a .replace( '{slot}', … ), made with .join( ', ' )
const JOINED = /(\{\s*\w+\s*:[^{}]*\.join\(\s*(['"]), \2\s*\))|(\.replace\(\s*['"]\{\w+\}['"]\s*,[^;]*\.join\(\s*(['"]), \4\s*\))/;
for ( const f of fs.readdirSync( path.join( ROOT, 'js' ) ).sort() ) {
  if ( ! f.endsWith( '.js' ) || /cases|selftest|devicetest|speedtest/.test( f ) ) continue;
  fs.readFileSync( path.join( ROOT, 'js', f ), 'utf8' ).split( '\n' ).forEach( ( line, i ) => {
    if ( JOINED.test( line ) ) findings.push( { file: 'js/' + f, at: 'line ' + ( i + 1 ), where: 'js/' + f + '#list', lang: '*', kind: 'ui', text: line.trim(), id: id( '*', f + line.trim() ),
      why: 'a list of names inside a sentence is joined with commas only: use listOf() of js/i18n.js ("a, b and c", "a, b và c")' } );
  } );
}

// the install page (cai-dat.html) holds the app's words a second time, so that it opens without the app: every line of
// it is a line of js/i18n.js. (2026-12-29: the Vietnamese steps still named Safari's and Edge's menus in English there,
// long after the app itself said them in Vietnamese)
{
  const all = [ ...shown( ROOT ) ], app = new Set( all.filter( ( t ) => t.file === 'js/i18n.js' ).map( ( t ) => t.text.replace( /^← /, '' ) ) );
  for ( const t of all ) if ( t.file === 'cai-dat.html' && /\s/.test( t.text ) && ! app.has( t.text ) ) findings.push( { ...t, id: id( t.lang, t.text ),
    why: 'the install page says something else than the app: every line of cai-dat.html is a line of js/i18n.js (guide_…); correct both' } );
}

if ( args.includes( '--known' ) ) {
  const keep = fs.existsSync( knownFile ) ? [ ...waiting ].filter( ( k ) => today.has( k ) ) : [ ...today ];
  fs.writeFileSync( knownFile, JSON.stringify( { note: 'old: the cards, facts and questions (file#id#language) whose texts broke a wording rule when the check was written and still wait for their rewording. This list only gets shorter (node tools/wording/check.mjs --known drops what has been reworded). A new text is never added: write it again, or put its id under "fine" with the reason.', fine: known.fine || {}, old: keep.sort() }, null, 1 ) + '\n' );
  console.log( `known.json: ${ keep.length } old texts still wait` );
} else {
  const stale = [ ...waiting ].filter( ( k ) => ! today.has( k ) ).length;
  if ( args.includes( '--json' ) ) console.log( JSON.stringify( { findings, old }, null, 1 ) );
  else {
    const show = ( x ) => console.log( `${ x.file } ${ x.at } [${ x.lang } ${ x.id.slice( 0, 7 ) }] ${ x.why }\n    ${ JSON.stringify( x.text.slice( 0, 220 ) ) }` );
    if ( args.includes( '--all' ) ) old.forEach( show );
    findings.slice( 0, 300 ).forEach( show );
    console.log( `wording: ${ count } texts read; ${ new Set( old.map( ( x ) => x.id ) ).size } old texts still wait for their rewording (known.json)${ stale ? `; ${ stale } entries of known.json are done: node tools/wording/check.mjs --known` : '' }` );
    console.log( findings.length ? `WORDING CHECK: FAIL (${ findings.length })` : 'WORDING CHECK: PASS' );
  }
  process.exitCode = findings.length ? 1 : 0; // (not process.exit: a long list must reach a pipe whole)
}
