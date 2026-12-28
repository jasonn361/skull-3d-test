"""Wordings that come from a template: one rule rewords every text of that shape, also the ones a later build adds.

RULES: (pattern, replacement) per language. A pattern must match the WHOLE text (re.fullmatch); what it keeps goes
into named groups, so that no name, number or id can change. Free sentences are not written here: they stand,
old beside new, in tables/.

SWAPS: (pattern, replacement) per language for a word that has one right form wherever it stands. They run on
every sentence after the tables and the rules. Keep this list very short: a swap cannot read the sentence.
"""

BONES = ('(?:femur|fibula|tibia|talus|calcaneus|navicular|cuboid|pubis|ischium|ilium|humerus|radius|ulna|scapula|clavicle'
         '|sacrum|coccyx|mandible|maxilla|atlas|axis|sternum|manubrium|patella|hyoid|sphenoid|ethmoid|vomer|incus|malleus|stapes)')

RULES = {
    'vi': [
        # blood supply, built from the vessel's name: the textbook's order is "do … cấp máu" (as "do … chi phối").
        # Only with a short agent: a long list between "do" and its verb is hard to read, "được cấp máu bởi …" stays.
        (r'^(?P<a>[^,;:.]+?) được cấp máu bởi (?P<b>[^;:.]{1,60})\.$', r'\g<a> do \g<b> cấp máu.'),
        # tooth numbering: "được" stood twice; now the same shape as the FDI and Universal questions
        (r'^Răng được tô sáng được ghi thế nào theo hệ thống Palmer\?$', 'Răng được tô sáng mang ký hiệu nào theo hệ thống Palmer?'),
        # a muscle's origin on a landmark's card: "nguyên ủy" is a noun, the textbook writes "có nguyên ủy ở …"
        (r'^(?P<a>Cơ [^,;:.]+?) nguyên ủy (?P<p>một phần )?từ (?P<b>[^;:.]+)\.$', r'\g<a> có nguyên ủy \g<p>ở \g<b>.'),
        # a muscle named after its attachments (tools/head_neck/tips.py): no "nó"; the parts of the name are a list
        (r'^Tên (?P<a>[^:]+) kể chỗ bám của nó: (?P<b>.+)\.$',
         lambda m: f'Tên {m.group("a")} cho biết chỗ bám của cơ này: ' + m.group('b').replace(' – “', ', “') + '.'),
        # a tap question names the bone in brackets; not when the landmark's own name already ends with it
        (r'^Chạm vào: (?P<a>.+ (?P<b>(?:xương|đốt sống|đốt) [^()]+?)) \((?P=b)\)$', r'Chạm vào: \g<a>'),
    ],
    'en': [
        (r'^(?P<a>[^,;:.]+?) is supplied with blood by (?P<b>[^;:.]+)\.$', r'\g<a> receives its blood supply from \g<b>.'),
        (r'^(?P<a>[^,;:.]+?) are supplied with blood by (?P<b>[^;:.]+)\.$', r'\g<a> receive their blood supply from \g<b>.'),
        # ("X: what is notable?" stays as the builders write it: the second reading found it the better question.)
        # orientation of a bone (the page's own wording of this question is q_orientation in js/i18n.js)
        (r'^How do you hold this bone the right way up, and which side is it\?$', 'How is this bone oriented, and which side does it belong to?'),
        (r'^The name (?P<a>[^:]+) spells its attachments: (?P<b>.+)$', r'The name \g<a> spells out its attachments: \g<b>'),
        # the teeth: neighbours and opposing teeth of each tooth (one sentence shape for all 28)
        (r'^Towards the midline(?: \(mesial\))? it touches (?P<a>\d+)(?P<p>, its partner across the midline)?; away from the midline \(distal\) it touches (?P<b>\d+)\.$',
         r'Mesially (towards the midline) it is in contact with tooth \g<a>\g<p>; distally (away from the midline) with tooth \g<b>.'),
        (r'^Towards the midline \(mesial\) it touches (?P<a>\d+); behind it \(distal\) the model has no tooth; in life the wisdom tooth (?P<b>\d+) sits there when present\.$',
         r'Mesially (towards the midline) it is in contact with tooth \g<a>; distally the model has no tooth: in life the wisdom tooth \g<b> lies there when present.'),
        (r'^In a normal bite it meets (?P<r>.+)$', r'In normal occlusion it occludes with \g<r>'),
        # a name from the app's list ("Shaft of fibula") takes its article inside a sentence
        (r'^(?P<a>.+ attaches to the (?:[\w-]+ ){1,4}of) (?P<b>' + BONES + r')(?P<c>(?: \([^()]+\))?[.?])$', r'\g<a> the \g<b>\g<c>'),
        (r'^(?P<a>Which of these bones does the (?:[\w-]+ ){1,4}of) (?P<b>' + BONES + r')(?P<c> articulate with\?)$', r'\g<a> the \g<b>\g<c>'),
        # a tap question names the bone in brackets; not when the landmark's own name already holds it
        (r'^Tap: (?P<a>.+ of (?:the )?(?P<b>[\w ]+?)) \((?P=b)(?: bone| vertebra)?\)$', r'Tap: \g<a>'),
    ],
}

SWAPS = {
    'vi': [
        # one label for one line: the card's own word for a muscle's vessels is "Mạch máu" (fact_blood in js/i18n.js)
        (r'^Cấp máu: ', 'Mạch máu: '),
        # all the teeth of a jaw: "răng hàm" alone is a molar. Not in the names "huyệt răng hàm trên", "cung răng hàm trên"
        (r'(?<!uyệt )(?<!ổ )(?<!ung )\b([Rr]ăng) hàm (trên|dưới)\b', r'\1 của hàm \2'),
    ],
    'en': [
        # one label for one line: the card's own word for a muscle's nerve is "Nerve" (fact_nerve in js/i18n.js)
        (r'^Nerve supply: ', 'Nerve: '),
        (r'\b([Bb])ig toe(s?)\b', lambda m: ('G' if m.group(1) == 'B' else 'g') + 'reat toe' + m.group(2)),  # Terminologia Anatomica: great toe (hallux)
        (r'\b([Tt])oward\b', r'\1owards'),  # British spelling, as in the rest of the app
        # the adverb of direction ends in -wards; "a forward projection" (before a noun) is left as it is
        (r'\b([Uu]p|[Dd]own|[Ff]or|[Bb]ack|[Ii]n|[Oo]ut)ward(?=[,.;:)]|$| \(| (?:and|or|to|from|on|into|onto|over|across|along'
         r'|through|towards|at|by|in|as|behind|between|beyond|than|with|until|when|while|past|round|around|under'
         r'|beneath|above|below|against|so|but)\b)', r'\1wards'),
    ],
}
