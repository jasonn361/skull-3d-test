# Wording of the app's texts (Vietnamese and English)

The person, 2026-12-28: "do a grammar fix for the vietnamese language. My friend used it and the grammar and
language sucks", then "Same for the English". The sentences were correct in what they said, but many read like
a translation or like a chat, not like a textbook. This folder holds the style, the rewording done so far, and a
check that keeps new texts in the same style.

The aim: **Vietnamese as a Vietnamese anatomy teacher writes it** (the model is the VTT book), **English as an
anatomy textbook writes it** (Gray's, Moore, OpenStax; terms after Terminologia Anatomica). Only the style of
those books is followed. No sentence is copied from them.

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

### Vietnamese

| Not | But |
| --- | --- |
| `nó`, `chúng`, `của nó` for a bone, a muscle or any part | name the part again, or `xương này`, `cơ này`, `hai xương này`, `mặt khớp này`; or carry on without a subject (`Phía trên là …`) |
| `bám từ`, `bám gốc từ`, `bắt nguồn từ` for a muscle | origin: `có nguyên ủy ở …`; insertion: `bám tận vào …`; any attachment: `bám vào …`, `là chỗ bám của …` |
| `được cấp máu bởi …`, `được chi phối bởi …` | `do động mạch … cấp máu`, `do thần kinh … chi phối` |
| bones that `gặp nhau`; a surface that `khớp với` | `khớp với nhau`, `tiếp khớp với …`, `tại khớp gối` |
| `Tên … đến từ chữ Latin …, nghĩa là …` | `Tên … bắt nguồn từ tiếng Latin …, có nghĩa là …`; `từ Latin …` (a word, not a letter) |
| `u nhỏ`, `cục xương` | `củ`, `mấu`, `chỗ xương nhô lên` |
| `sần sùi` | `gồ ghề` |
| `chĩa xuống`, `chúc xuống` | `hướng xuống dưới` |
| `cái gờ`, `cái nêm`, `xòe ra như cái quạt` | `gờ xương`, `hình nêm`, `tỏa ra hình quạt` |
| `băng chéo`, `băng qua` | `bắt chéo` |
| `máu nuôi kém` | `được cấp máu kém` |
| `hai chân` (the limbs), `phụ duỗi`, `dựng nên`, `tả` | `hai chi dưới`, `hỗ trợ duỗi`, `tạo nên`, `mô tả` |
| `Sách khác nhau`, `Sách Việt`, `mỗi nguồn ghi một khác` | `Các sách ghi khác nhau`, `Sách giải phẫu Việt Nam`, `khác nhau tùy tài liệu` |
| `Bác sĩ dùng … để …` | `Trên lâm sàng, … được dùng để …` |

- How to hold a bone starts with `Đặt …`, as the VTT book writes it.
- These are good as they are: `sờ được dưới da`, `ngăn cách`, `nối với … bởi`, `được giới hạn bởi`, `là một xương …`.
- A Vietnamese tip may quote an English mnemonic, and the Latin name is a labelled line: both are the project's
  own exceptions to "never mix languages".

### English (British spelling)

| Not | But |
| --- | --- |
| `you can feel it`, `Hold it …`, `Doctors use …` | `is subcutaneous and can be palpated`, `The bone is placed …`, `is used clinically to …` |
| `inner / outer side`, `the front / back of the tibia`, `top`, `underside` | `medial / lateral`, `anterior / posterior surface (aspect, part)`, `superior`, `inferior surface`; `internal / external` for the skull and for hollow parts |
| bones that `meet` at a joint or a suture | `articulates with … at the …`; two sutures or two borders may meet |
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
| `node tools/wording/check.mjs` | Reads every sentence of the app (content, landmarks, the page's own words in `js/*.js`) and fails on a text that breaks a rule above, or when an old sentence is back. Part of the iPad check `names`, so of the release gate. |
| `python3 tools/wording/fix.py` | Puts the new wording into the data files. Run it after any build tool that writes content. It can run any number of times. `--check` changes nothing. `--sources` also corrects the sentences kept inside the build tools. |
| `python3 tools/wording/review.py list <pack>` | Lists the sentences of a pack that nobody has read yet, Vietnamese over English, each with an id. |
| `python3 tools/wording/review.py add edits.tsv <name>` | Takes a list of `id<TAB>new sentence` into `tables/`, after checking that numbers, sides, names, labels and blanks are untouched. |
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

## A new text

Write it by the rules, then run `node tools/wording/check.mjs`. When it names your sentence, write the
sentence again; the message says how. When the rule is wrong for this one sentence, add it to `known.json`
under `fine` with the reason (`"<id>": "why"`; the id stands in the message).

`known.json` `old` lists the cards, facts and questions (`file#id#language`) whose texts broke a rule on the day
the check was written and still wait for their turn. The rewording goes pack by pack, and `node tools/wording/check.mjs --known` drops what is done. The list
only gets shorter. A new text never goes into it.

When a build tool writes a sentence that was reworded, the check says "an old sentence is back". Run
`python3 tools/wording/fix.py`, and `python3 tools/wording/fix.py --sources` once so that the builder itself
holds the new wording. A sentence that the builder makes from a template (an f-string) is corrected in the
builder by hand, with a rule in `rules.py` for what is already built.
