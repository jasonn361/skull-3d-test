# Wording of the app's texts (Vietnamese and English)

The person, 2026-12-28: "do a grammar fix for the vietnamese language. My friend used it and the grammar and
language sucks", then "Same for the English". The sentences were correct in what they said, but many read like
a translation or like a chat, not like a textbook. This folder holds the style, the rewording done so far, and a
check that keeps new texts in the same style.

The aim: **Vietnamese as a Vietnamese anatomy teacher writes it** (the model is the VTT book), **English as an
anatomy textbook writes it** (Gray's, Moore, OpenStax; terms after Terminologia Anatomica). Only the style of
those books is followed. No sentence is copied from them.

**Each language is its own version, neither is a translation of the other** (the person, 2026-12-28: "differs
languages should have different versions of information localized specifically for that language"). The English page
follows English books in its facts, names, groups, emphasis and memory tips and never speaks of Vietnamese or of a
Vietnamese book. The Vietnamese page follows the VTT book. Where the books differ, the two pages differ:

- One id may say different things in `text.vi` and `text.en`. Its list of sources is one list, with the books of both.
- A fact, a card's line, a question, a memory tip or a row of the relations with `"langs": ["en"]` or `["vi"]` shows on
  that page only. A row of a card and a question hide by themselves when a fact they tell is not shown in the page's
  language, so the mark on the fact is enough.
- A heading or a part of a parts list (`tree.json`) takes `"langs"` too (`js/joined.js`, `tools/textbook_groups`).
- What the English page shows stands on two English sources that do not copy each other. `tools/sources/second.py`
  writes such second sources from `tools/sources/second/NN.json`; its `hide` list takes a fact without an English
  source off the English page. `node tests/person_rules.mjs` fails when a fact lacks one, `node tools/sources/check.mjs`
  when a row or a tip does. A paper's `publisher` in `content/sources.json` is its journal, not the archive it is read in.

Rewording changes words only. A fact, a number, a side, a name or an id never changes, and nothing is added or
left out. Names are not this folder's business: they follow the VTT book and Terminologia Anatomica
(`tools/names`, `tools/caps`).

## The rules

### Both languages

- A card describes the part: third person, present tense, one fact in a sentence. It does not speak to the
  reader and gives no orders. Memory tips are the one place that may speak to the student, and may draw a
  picture ("Chêm là cái nêm"). A mnemonic keeps its own words.
- Where anatomy has a term, the sentence uses it. An everyday word may explain it once, in brackets.
- A name stands in a sentence exactly as the app names the part (`content/index.json`).
- The short labels stay as they are: `Nguyên ủy:`, `Bám tận:`, `Động tác:`, `Thần kinh:`, `Mạch máu:` and
  `Origin:`, `Insertion:`, `Action:`, `Nerve:`, `Blood supply:`. The text after a label goes on in lower case.
- A list of names inside a sentence has `and` / `và` before its last name: "a, b and c", "a, b và c". The page's
  code makes such a list with `listOf()` of `js/i18n.js`, never with `.join( ', ' )`. A list after a label
  ("Kinds: a, b, c") stays a comma list.
- Rewording adds nothing and loses nothing. Every word of quantity or frequency ("only", "mostly", "in some
  people", "chỉ", "phần lớn"), every region word ("of the wrist") and every limit of the old sentence stands in
  the new one, and no new one comes in, however true it is.
- A label is followed by one colon only. Two ends: `Attachments: from A to B`, `Chỗ bám: từ A tới B`. Two
  parts: `Origin: the anterior belly arises from …; the posterior belly from …`, `Nguyên ủy: bụng trước ở …;
  bụng sau ở …`.
- A sentence that the app shows never says that the sources differ on a fact: a disputed fact is not shown at
  all, so the disputed part is left out and what all sources agree on stays. (A row of a card is hidden while
  one of its facts is not cross-checked: `sentences()` in `js/content.js`. A text stored with a disputed fact
  may say "Textbooks differ", "Các sách ghi khác nhau": nobody sees it until the fact is settled.)
- The question "X: what is notable?" / "X: có đặc điểm gì?" stays as the build tools write it.

A second reader who had not written the sentences read a random sample on 2026-12-28. The rules marked
"second reading" below were too strict before it, or were missing. Those marked "full reading" came out of the
reading of every sentence that no sample had held.

### Vietnamese

| Not | But |
| --- | --- |
| `nó`, `của nó` for a bone, a muscle or any part; `chúng` with no plural named before it | name the part again, or `xương này`, `cơ này`, `hai xương này`, `mặt khớp này`; or carry on without a subject (`Phía trên là …`). `chúng`, `của chúng` are right after a plural just named in the same sentence: `liên kết các xương cổ tay với nhau và giữ vững chúng` (second reading) |
| `bám từ`, `bám gốc từ`, `bắt nguồn từ` for a muscle | origin: `có nguyên ủy ở …`; insertion: `bám tận vào …`; any attachment: `bám vào …`, `là chỗ bám của …` |
| `được cấp máu bởi …`, `được chi phối bởi …`, `được tạo bởi …` with a short agent | `do động mạch … cấp máu`, `do thần kinh … chi phối`, `do … tạo nên` |
| `do … cấp máu`, `do … tạo nên` with a long agent (a list, from about 12 words or 60 letters): the verb comes too late | `được cấp máu bởi a, b, c và d`, `được tạo nên bởi …`, `được chi phối bởi …`, or the sentence turned round with `gồm` (second reading) |
| two bones or two articular surfaces at a joint that `gặp nhau` | `khớp với nhau`, `khớp với …`, `tiếp khớp với …`, `tại khớp gối` (`khớp với` and `tiếp khớp với` are both right) |
| two rami, borders, lines, lips, curves or sutures that `khớp với nhau` | only bones and articular surfaces `khớp`: `hai ngành này gặp nhau ở khớp mu`; also `hợp lại ở đường giữa`, `liên tiếp với`, `tiếp giáp` (second reading) |
| `Tên … đến từ chữ Latin …, nghĩa là …` | `Tên … bắt nguồn từ tiếng Latin …, có nghĩa là …`; `từ Latin …` (a word, not a letter) |
| `u nhỏ`, `cục xương` | `củ`, `mấu`, `chỗ xương nhô lên` |
| `sần sùi` | `gồ ghề` |
| `chĩa xuống`, `chúc xuống` | `hướng xuống dưới` |
| `cái gờ`, `cái nêm`, `xòe ra như cái quạt` | `gờ xương`, `hình nêm`, `tỏa ra hình quạt` |
| `băng chéo` | `bắt chéo`, only for crossing at an angle |
| `bắt ngang`, `vắt ngang` | `bắc ngang (qua)` for a part that lies across another; `chạy qua`, `đi qua` for a plain course (`chạy qua gan chân`) (second reading) |
| `chạy tiếp theo …`, `là sự tiếp tục của …` (a vessel) | `Động mạch khoeo tiếp theo động mạch đùi` (second reading) |
| `trên mặt lưng`, `trên mặt ngoài`, `trên bờ dưới` after a landmark's name (reads as "upper") | `ở mặt lưng`, `ở mặt ngoài`, `thuộc bờ dưới` (second reading) |
| `cùng xương cùng`, `gần nằm ngang`, `gần phẳng` | `cùng với xương cùng`, `gần như nằm ngang`, `gần như phẳng` (second reading) |
| `“cằm” là cằm (gai cằm)` (a name's part explained by itself) | `“cằm” chỉ gai cằm` (second reading) |
| `giữ các xương cổ tay với nhau` (word for word from "holds together") | `liên kết các xương cổ tay với nhau` (second reading) |
| `máu nuôi kém` | `được cấp máu kém` |
| `hai chân` (the limbs), `phụ duỗi`, `dựng nên`, `tả` | `hai chi dưới`, `hỗ trợ duỗi`, `tạo nên`, `mô tả` |
| `Sách khác nhau`, `Sách Việt`, `mỗi nguồn ghi một khác` | `Các sách ghi khác nhau`, `Sách giải phẫu Việt Nam`, `khác nhau tùy tài liệu` |
| `Bác sĩ dùng … để …` | `Trên lâm sàng, … được dùng để …` |
| `mỏm gai đốt sống ngực II đến V`, `xương sườn 1 đến 4` | several of a kind take `các` and Roman numerals: `mỏm gai các đốt sống ngực II đến V`, `các xương sườn I đến IV`, `các đốt ngón tay II đến V`; the codes stay (`C5`, `L1–L4`) (full reading) |
| `gập khuỷu`, `đối chiếu ngón cái`, `khớp bàn ngón` | `gấp khuỷu`, `đối ngón cái`, `khớp bàn – đốt` (`gập góc`, `gập lại` for a bend or a fold are right) (full reading) |
| `Động tác:` in front of a part that does not contract (a raphe, a common tendon, an aponeurosis) | `Chức năng:` (`Function:` in English) (full reading) |
| `răng hàm trên`, `răng hàm dưới` for all the teeth of a jaw (`răng hàm` alone is a molar) | `răng của hàm trên`, `răng của hàm dưới`; the names `huyệt răng hàm trên`, `cung răng hàm trên` stay (readings of the inside views and the chest organs) |
| `cổ chân phải được cắt` (reads as "must be cut") | `cổ chân bên phải được cắt` (the same readings) |
| `mốc`, `mốc giải phẫu` for a named feature of a bone or another part ("landmark") | `chi tiết giải phẫu` where it stands alone (a heading, a button), `chi tiết` inside a sentence: `Chọn tất cả các chi tiết thuộc xương đùi.` So the VTT book: "Mỗi chi tiết giải phẫu có một tên riêng". `mốc` stays for a point by which one finds or measures something else: `góc ức là mốc để tìm xương sườn II` (the person asked for the word, 2026-12-29) |
| `Chi tiết` alone on a button or as a heading (it reads as "details") | the full term, or the plural `Các chi tiết` where the box is too small (the card's tab) |
| `'…'` or `"…"` around a quoted word | `“…”` in both languages (full reading) |

- How to hold a bone starts with `Đặt …`, as the VTT book writes it.
- These are good as they are: `sờ được dưới da`, `ngăn cách`, `nối với … bởi`, `được giới hạn bởi`, `là một xương …`.
- **A Vietnamese memory tip works in Vietnamese alone.** It never quotes, translates or explains an English mnemonic
  ("The lady between two majors", 2026-12-28); where no good Vietnamese tip can be made, the page shows none. What
  works: a sentence whose first letters give the names (`Chị Dung Đi Mua Thịt Ngon`), a rhyme, a likeness, the sense
  of the Vietnamese name itself. The tips are kept in `tools/tips` (`vi.py`, `en.py`), and `build.py --check`
  compares every first letter with the thing it stands for.
- **A tip may tell where a Latin name comes from when that sense shows something on the part.** The person's own
  example (2026-12-29): "Tên clavicle bắt nguồn từ tiếng Latin clavicula, có nghĩa là chiếc chìa khóa nhỏ. Khi giơ tay
  sang ngang, xương đòn xoay quanh trục dọc của xương, giống chìa khóa xoay trong ổ khóa." The name's origin, its
  sense in Vietnamese, and the sense seen on the bone: that is what makes it a good tip.
- The Latin name stands as its own labelled line; it is the one exception to "never mix languages".

### English (British spelling)

| Not | But |
| --- | --- |
| `you can feel it`, `Hold it …`, `Doctors use …` | `is subcutaneous and can be palpated`, `The bone is placed …`, `is used clinically to …` |
| `inner / outer side`, `the front / back of the tibia`, `top`, `underside` | `medial / lateral`, `anterior / posterior surface (aspect, part)`, `superior`, `inferior surface`; `internal / external` for the skull and for hollow parts |
| bones or articular surfaces that `meet` at a joint or a suture | `articulates with … at the …`; two sutures, borders, rami, lines or lips meet (`the ischiopubic rami of the two sides, which meet at the pubic symphysis`) (second reading) |
| `the head of femur`, `the neck of talus` inside a sentence | `the head of the femur`: a bone's name takes `the` in a sentence; a muscle's name takes none (second reading) |
| `Acting together: extends …` for a muscle of both sides | `Acting alone, rotates …; acting together, the two muscles extend …` (second reading) |
| `On the third rib, a typical rib: …` | `The third rib is a typical rib; …` (second reading) |
| `flexes … to the side` in a card's action line | `flexes … laterally` (the Play row labels keep their plain words) |
| `bump`, `knob`, `bony block` | the kind of projection: `tubercle`, `tuberosity`, `process`, `prominence`, `eminence` |
| `sits`, `makes / is made by`, `holds` (a cavity), `breaks` | `lies`, `forms / is formed by`, `contains`, `may fracture` |
| `the X tendon`, `receives X` | `the tendon of X`, `gives insertion to X`, `gives attachment to X` |
| `is supplied with blood by …` | `receives its blood supply from …` (a nerve: `is supplied by the … nerve`) |
| `big toe`, `knuckle joint`, `tip joint`, `middle joint` | `great toe`, `metacarpophalangeal joint`, `distal / proximal interphalangeal joint` |
| `center`, `fiber`, `toward`, `stabilize`, `runs forward and upward` | `centre`, `fibre`, `towards`, `stabilise`, `runs forwards and upwards` (the adverb; `a forward projection` stays) |
| `it's`, `doesn't` | the words written out |

- Plain words stay where a textbook has them too: `in front of`, `behind`, `above`, `below`, `the back of the
  hand`, `the front of the thigh`.

## The tools

| Command | What it does |
| --- | --- |
| `node tools/wording/check.mjs` | Reads every sentence of the app (content, landmarks, the page's own words in `js/*.js`, the pages) and fails on a text that breaks a rule above, or when an old sentence is back. Part of the iPad check `names`, so of the release gate. |
| `python3 tools/wording/join.py` | In the middle of `git merge --no-commit --no-ff origin/main`: joins the data files that both sides changed, card by card and sentence by sentence, so that neither the new cards nor the wording is lost. It puts a changed name into the reworded sentence and lists every place that both sides changed: read each. |
| `node tools/wording/pass.mjs` | Fails while a text of the app has not been through the wording pass: a sentence, a memory tip, a practice question, a name, a button or a line of a page that no reading in `read/` holds. Part of the iPad check `names` too. `sheet` and `record`: see "A new or changed text". |
| `python3 tools/wording/fix.py` | Puts the new wording into the data files. Run it after any build tool that writes content. It can run any number of times. `--check` changes nothing. `--sources` also corrects the sentences kept inside the build tools. |
| `python3 tools/wording/review.py list <pack>` | Lists the sentences of a pack that nobody has read yet, Vietnamese over English, each with an id. |
| `python3 tools/wording/review.py add edits.tsv <name>` | Takes a list of `id<TAB>new sentence` into `tables/`, after checking that numbers, sides, names, labels and blanks are untouched. |
| `python3 tools/tips/build.py` | Writes each language's own memory tips (`tools/tips/vi.py`, `en.py`) into the packs. `--check`: every first letter fits its name. |
| `python3 tools/sources/second.py --hide` | Writes the second English sources (`tools/sources/second/NN.json`) into the packs, and takes a fact without an English source off the English page. |
| `node tests/person_rules.mjs` | The person's rules on every shown text: English never speaks of Vietnamese, two English sources for an English fact, no English mnemonic in a Vietnamese tip, no English words in Vietnamese. |
| `python3 tools/wording/same_data.py OLD NEW` | Before a release: compares two copies of the site (main and the branch) and passes only when nothing but sentences differs: no name, number, id, key, model or picture. |

How a text gets its new wording (`texts.py`):

1. `tables/<lang>-*.json`: old sentence beside new sentence, for free text. Whole texts are swapped, never parts.
2. `rules.py` `RULES`: one pattern for every text that a template makes ("X được cấp máu bởi Y."). It also
   covers the texts a later build adds.
3. Texts built from a sentence follow it by themselves: `Xương chậu: ` in front of the sentence (joint cards,
   the reason after a wrong answer), the sentence with a blank (fill-in questions), several sentences joined.
   When the blank hides the very words that changed, the fill-in cannot follow and `fix.py` says so
   ("cannot follow"). Write the fill-in into a table: with its new wording, or with itself as the new
   wording when it is right as it stands.
4. `rules.py` `SWAPS`: a word with one right form everywhere (`big toe` to `great toe`, `toward` to `towards`,
   `forward` to `forwards` where it is an adverb).

The data files keep their layout: a changed string is put back in its own place, nothing else is rewritten.

## A new or changed text

The person's rule (2026-12-28): "Any new material should go through the english and Vietnamese wording and grammar
pass". It holds for every text the app shows: sentences, memory tips, practice questions, names, buttons and menus. The
release check `node tools/wording/pass.mjs` (part of the iPad check `names`) fails until all of them have been read.

1. **Write** by the rules above, both languages, Vietnamese as its own sentence and not as a translation. After a build
   tool ran: `python3 tools/wording/fix.py`, then the names (`tools/names/vtt_names.py`) and
   `node tools/relations/across.mjs`.
2. **Check**: `node tools/wording/check.mjs`. When it names your sentence, write the sentence again; the message says
   how. When a rule is wrong for this one sentence, add it to `known.json` under `fine` with the reason (`"<id>": "why"`;
   the id stands in the message).
3. **Sheet**: `node tools/wording/pass.mjs sheet /tmp/new` writes every text that nobody has read yet, Vietnamese and
   English side by side, with the reader's brief on top (`/tmp/new.md`), and `/tmp/new.json` for step 5.
4. **A fresh reader**: somebody who did not write the texts reads the sheet and answers for every number (`12 ok`,
   `13 vi: the whole new sentence`, `14 ? a doubt`). In this project the coordinator starts the reader: put the sheet
   where the reader can open it and ask for one. Put the reader's sentences into the app, or write `13 kept: why`.
5. **Enter it**: `node tools/wording/pass.mjs record /tmp/new.json answers.txt "What was read" "who read"` writes one
   new file into `read/`. Commit it with the texts. It enters only what was answered for, so a sentence that you change
   afterwards is asked for again: make a new, short sheet.

Nobody writes into `read/` by hand, and nothing is entered that was not read. Two branches never touch the same file
there, so they join without a clash. `read/waiting.txt` lists the texts of the inside views (`bone_tissue`, `cut_*`), which
their own release writes anew and reads; like `known.json` it only gets shorter.

**Joining main** when both branches changed the same packs: `git merge --no-commit --no-ff origin/main`, then
`python3 tools/wording/join.py` (never one side whole: that loses the other's cards or its sentences), then `fix.py`,
`vtt_names.py` and `across.mjs` as in step 1, then `node tools/wording/pass.mjs` again: a name that one branch changed
inside the other's sentences makes new sentences.

`known.json` `old` lists the cards, facts and questions (`file#id#language`) whose texts broke a rule on the day
the check was written and still wait for their turn. The rewording goes pack by pack, and `node tools/wording/check.mjs --known` drops what is done. The list
only gets shorter. A new text never goes into it.

When a build tool writes a sentence that was reworded, the check says "an old sentence is back". Run
`python3 tools/wording/fix.py`, and `python3 tools/wording/fix.py --sources` once so that the builder itself
holds the new wording. A sentence that the builder makes from a template (an f-string) is corrected in the
builder by hand, with a rule in `rules.py` for what is already built.
