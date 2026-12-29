"""Vietnamese names of the soft tissue (muscles, tendons, ligaments, joint capsules): the name of the Võ Trường Toản
(VTT) lecture first, every other name under it as "còn gọi" (the person, 2026-12-17: "If anything follow vtt uni books";
2026-12-16: every card shows its other Vietnamese names).

1. SWAP   a part whose main name was another than the book's takes the book's (page of the printed book beside it),
          in every Vietnamese sentence, question and landmark name too. The old name stays the part's other name
          (names.vi_alt): the "còn gọi" line shows it, the part search finds it and a typed answer with it is right.
2. TEXT   running text that called a part by its other name says the name its card has.
3. ALSO   other names found word for word in a Vietnamese text (named beside each) go into the card's names.vi_alt.
4. "còn gọi" rows: the line under a card's name and the part search read content/alt_names.json only, so every other
          name that a soft-tissue card stores (names.vi_alt) gets its row there. HIDE holds what is no name of its own
          (a shortening), with the reason.

The bones' landmarks have their own list, tools/names/vtt_bones.py, and the English names one spelling,
tools/names/en_spelling.py; this tool runs both too.
Run it after any builder of a layer or a bone page, then node tools/relations/across.mjs. Idempotent.

    python3 tools/names/vtt_names.py            writes what is left to do
    python3 tools/names/vtt_names.py --check    writes nothing; exit 1 with a list when something is left to do
"""
import glob, json, os, re, sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
SOFT = {'muscle', 'ligament', 'nerve', 'vessel', 'organ'}

# part: (name before, the VTT book's name, page, "pack/file" it is switched in; None = everywhere)
SWAP = {
    'muscle.bulbospongiosus': ('cơ hành xốp', 'cơ hành hang', '337, 338, 340', None),
    'muscle.coccygeus': ('cơ cụt', 'cơ ngồi cụt', '334, 338, 340', None),
    'muscle.abductor_hallucis': ('cơ giạng ngón chân cái', 'cơ dạng ngón chân cái', '130', None),
    'muscle.abductor_digiti_minimi': ('cơ giạng ngón chân út', 'cơ dạng ngón chân út', '130', None),
    'lig.anterior_talofibular': ('dây chằng sên mác trước', 'dây chằng mác sên trước', '111', None),
    'lig.posterior_talofibular': ('dây chằng sên mác sau', 'dây chằng mác sên sau', '111', None),
    'lig.calcaneofibular': ('dây chằng gót mác', 'dây chằng mác gót', '111', None),
    'lig.long_plantar': ('dây chằng dài ở gan chân', 'dây chằng gan chân dài', '131', None),
    # (only in the arm: the hip's zona orbicularis is the book's "dây chằng vòng", p. 108)
    'lig.annular_radius': ('dây chằng vòng', 'dây chằng vòng quay', '92', r'upper_limb\w*/.*'),
    'lig.ulnar_collateral_wrist': ('dây chằng bên trụ cổ tay', 'dây chằng bên cổ tay trụ', '83', None),
    # (p. 339 has the old name for the muscle of a woman; the model is a man)
    'muscle.external_urethral_sphincter': ('cơ thắt niệu đạo', 'cơ thắt ngoài niệu đạo', '337', None),
    # (the book's three parts of the muscle: "Phần đòn", "Phần ức sườn", "Phần bụng")
    'muscle.pectoralis_major.clavicular_head': ('đầu đòn cơ ngực lớn', 'phần đòn cơ ngực lớn', '83', r'upper_limb\w*/.*'),
    'muscle.pectoralis_major.sternocostal_head': ('đầu ức sườn cơ ngực lớn', 'phần ức sườn cơ ngực lớn', '83', r'upper_limb\w*/.*'),
    # parts of a muscle that the book names as muscles of their own, or by another word (tools/soft_landmarks/heads.py has their texts).
    # Its "cơ dài cổ" and "cơ dài đầu" are also its names of longus colli and longus capitis (p. 39): see ALSO
    'muscle.iliocostalis.muscle.iliocostalis.lumborum': ('phần thắt lưng cơ chậu sườn', 'cơ chậu sườn thắt lưng', '70, 71', r'back_muscles/.*'),
    'muscle.iliocostalis.muscle.iliocostalis.thoracis': ('phần ngực cơ chậu sườn', 'cơ chậu sườn ngực', '70, 71', r'back_muscles/.*'),
    'muscle.iliocostalis.muscle.iliocostalis.cervicis': ('phần cổ cơ chậu sườn', 'cơ chậu sườn cổ', '70, 71', r'back_muscles/.*'),
    'muscle.longissimus.muscle.longissimus.thoracis': ('phần ngực cơ dài', 'cơ dài ngực', '70, 71', r'back_muscles/.*'),
    'muscle.spinalis.muscle.spinalis.thoracis': ('phần ngực cơ gai', 'cơ gai ngực', '71', r'back_muscles/.*'),
    'muscle.semispinalis.muscle.semispinalis.cervicis': ('phần cổ cơ bán gai', 'cơ bán gai cổ', '71', r'back_muscles/.*'),
    'muscle.semispinalis.muscle.semispinalis.capitis': ('phần đầu cơ bán gai', 'cơ bán gai đầu', '71', r'back_muscles/.*'),
    'muscle.thyro_arytenoid.thyro_epiglottic_part': ('phần giáp nắp cơ giáp phễu', 'cơ giáp nắp', '193', r'neck_muscles/.*'),
    'muscle.lateral_pterygoid.superior_head': ('đầu trên cơ chân bướm ngoài', 'bó trên cơ chân bướm ngoài', '35', r'head_muscles/.*'),
    'muscle.lateral_pterygoid.inferior_head': ('đầu dưới cơ chân bướm ngoài', 'bó dưới cơ chân bướm ngoài', '35', r'head_muscles/.*'),
    # (the book's ear chapter, three times "ĐM hàm"; the teeth's texts said so already. The artery has no card yet:
    #  its other name is kept on its row in content/skull/entities.json)
    'artery.maxillary': ('động mạch hàm trên', 'động mạch hàm', '155, 157, 160', None),
    # (follows its joint, tools/names/vtt_bones.py)
    'cart.carpometacarpal': ('sụn khớp của khớp cổ tay – bàn tay', 'sụn khớp của khớp cổ tay – đốt bàn tay', '92, 111, 131', None),
    # (not in the book: one spelling with its artery and its vein, as other books write it)
    'nerve.thoracodorsal': ('thần kinh ngực – lưng', 'thần kinh ngực lưng', None, None),
}
# other names that the book spells differently (in names.vi_alt)
ALT = {'cơ giạng ngón cái': 'cơ dạng ngón cái', 'cơ giạng ngón út': 'cơ dạng ngón út'}
# running text: ("pack/file", words, the name the card has)
TEXT = [
    (r'lower_limb_ligaments/.*', 'dây chằng bắt chéo trước', 'dây chằng chéo trước'),
    (r'lower_limb_ligaments/.*', 'dây chằng bắt chéo sau', 'dây chằng chéo sau'),
    (r'lower_limb_nerves/.*', 'dây chằng cùng gai', 'dây chằng cùng gai ngồi'),
    (r'lower_limb_muscles/.*', 'các động mạch cơ bụng chân', 'các động mạch bụng chân'),
    # ("hố cơ hai bụng" is the bone's own name, also at the start of a sentence; the memory tips need the word, see TIPS)
    (r'(skull|head_nerves)/(cards|facts|relations)', '(?<![Hh]ố )cơ hai bụng', 'cơ nhị thân'),
    (r'skull/.*', 'cơ thổi kèn', 'cơ mút'),
    (r'skull/.*', 'cơ cằm – lưỡi', 'cơ cằm lưỡi'),
    (r'skull/.*', 'cơ cằm – móng', 'cơ cằm móng'),
    (r'skull/.*', 'cơ hàm – móng', 'cơ hàm móng'),
    (r'skull/.*', 'cơ ức – đòn – chũm', 'cơ ức đòn chũm'),
    (r'skull/.*', 'dây chằng nha chu', 'dây chằng quanh răng'),
    (r'skull/relations', 'thần kinh răng dưới', 'thần kinh huyệt răng dưới'),
    (r'head_nerves/.*', 'cơ nâng mí trên', 'cơ nâng mi trên'),
    (r'head_nerves/.*', 'cơ trâm – hầu', 'cơ trâm hầu'),
    (r'head_muscles/.*', 'thần kinh hàm móng', 'thần kinh cơ hàm móng'),
    (r'(vertebral_column|neck_muscles)/.*', 'cơ thẳng đầu ngoài', 'cơ thẳng đầu bên'),
    (r'neck_muscles/.*', 'dây chằng trâm móng', 'dây chằng trâm – móng'),
    (r'upper_limb/.*', 'cơ dạng dài và cơ duỗi ngắn ngón cái', 'cơ dạng ngón cái dài và cơ duỗi ngón cái ngắn'),
    (r'upper_limb_muscles/.*', 'thần kinh dưới đòn', 'thần kinh cơ dưới đòn'),
    (r'head_muscles/.*', 'đầu trên: mặt dưới cánh lớn xương bướm; đầu dưới', 'bó trên: mặt dưới cánh lớn xương bướm; bó dưới'),
    # ("thoát vị đĩa đệm" is the name of the illness)
    (r'(vertebral_column|pelvis)/.*', '(?<!hoát vị )đĩa đệm', 'đĩa gian đốt sống'),
]
# memory tips whose key word is the other name ("Hôi": hai bụng) say both
TIPS = [('Cơ hai bụng bám vào xương móng', 'Cơ hai bụng (cơ nhị thân) bám vào xương móng')]
# other names of a part, each word for word from a text:
#   VTT = the book, with its page; DC = the course text "Đại cương hệ vận động" (source vn-dai-cuong-he-van-dong);
#   YH = Y Hà Nội's lessons (testyhoc.vn); MSD = msdmanuals.com/vi; LC = nhathuoclongchau.com.vn; TA = tamanhhospital.vn;
#   BRS = BRS Physiology in Vietnamese (trungtamthuoc.com)
# Left out: the foot's names that leave the word "chân" away ("cơ gấp ngắn ngón cái" is the hand's), and the book's name
# for the bulbospongiosus of a woman (p. 338, "cơ khít âm môn"): it belongs to a female model.
ALSO = {
    'muscle.gluteus_maximus': [('cơ mông to', 'DC')],
    'muscle.gluteus_medius': [('cơ mông trung', 'LC')],
    'muscle.gluteus_minimus': [('cơ mông nhỏ', 'DC')],
    'muscle.piriformis': [('cơ tháp', 'DC, MSD'), ('cơ quả lê', 'MSD, LC')],
    'muscle.semimembranosus': [('cơ bán mạc', 'DC, LC')],
    'muscle.gracilis': [('cơ thẳng trong', 'DC')],
    'muscle.adductor_longus': [('cơ khép nhỡ', 'DC')],
    'muscle.adductor_brevis': [('cơ khép bé', 'DC')],
    'muscle.tibialis_anterior': [('cơ cẳng chân trước', 'DC')],
    'muscle.extensor_digitorum_longus': [('cơ duỗi dài các ngón chân', 'DC'), ('cơ duỗi chung ngón chân', 'DC')],
    'muscle.extensor_hallucis_longus': [('cơ duỗi dài ngón chân cái', 'DC')],
    'muscle.fibularis_longus': [('cơ mác bên dài', 'DC')],
    'muscle.fibularis_brevis': [('cơ mác bên ngắn', 'DC')],
    'muscle.plantaris': [('cơ gan chân dài', 'DC')],
    'muscle.calcaneal_tendon': [('gân Achilles', 'VTT 127')],
    'muscle.flexor_digitorum_longus': [('cơ gấp dài các ngón chân', 'DC')],
    'muscle.extensor_digitorum_brevis': [('cơ duỗi ngắn ngón chân', 'DC')],
    'muscle.flexor_digitorum_brevis': [('cơ gấp ngắn các ngón chân', 'DC')],
    'muscle.quadratus_plantae': [('cơ gấp phụ', 'VTT 131'), ('cơ thịt vuông', 'DC')],
    'muscle.dorsal_interossei': [('các cơ liên cốt mu chân', 'DC')],
    'muscle.plantar_interossei': [('các cơ liên cốt gan chân', 'DC, of all of them')],
    'muscle.pectoralis_major': [('cơ ngực to', 'DC, YH')],
    'muscle.serratus_anterior': [('cơ răng to', 'DC')],
    'muscle.deltoid': [('cơ đenta', 'VTT 81')],
    'muscle.flexor_digitorum_superficialis': [('cơ gấp nông các ngón tay', 'DC')],
    'muscle.flexor_digitorum_profundus': [('cơ gấp chung sâu ngón tay', 'DC')],
    'muscle.extensor_digitorum': [('cơ duỗi chung ngón tay', 'DC')],
    'muscle.extensor_indicis': [('cơ duỗi riêng ngón trỏ', 'DC')],
    'muscle.palmar_interossei': [('các cơ liên cốt gan tay', 'DC, of all of them')],
    'muscle.dorsal_interossei_hand': [('các cơ liên cốt mu tay', 'DC, of all of them')],
    'muscle.external_intercostals': [('các cơ liên sườn ngoài', 'BRS')],
    'muscle.internal_intercostals': [('các cơ liên sườn trong', 'BRS')],
    'muscle.innermost_intercostals': [('các cơ liên sườn trong cùng', 'TA, of all three layers')],
    'muscle.external_urethral_sphincter': [('cơ thắt vân', 'VTT 337')],
    'muscle.longissimus.muscle.longissimus.cervicis': [('cơ dài cổ', 'VTT 70, 71')],
    'muscle.longissimus.muscle.longissimus.capitis': [('cơ dài đầu', 'VTT 70, 71')],
    'lig.tibial_collateral': [('dây chằng bên trong', 'TA')],
    'lig.fibular_collateral': [('dây chằng bên ngoài', 'TA')],
    'lig.patellar': [('gân bánh chè', 'MSD, LC')],
    'lig.zona_orbicularis': [('đai vòng', 'YH')],
    'nerve.tibial': [('thần kinh hông khoeo trong', 'DC')],
    'nerve.superficial_fibular': [('thần kinh cơ bì', 'DC')],
    'nerve.deep_fibular': [('thần kinh chày trước', 'DC')],
    'nerve.sural': [('thần kinh hiển ngoài', 'DC')],
    'nerve.medial_sural_cutaneous': [('thần kinh hiển chày', 'DC')],
    'nerve.lateral_sural_cutaneous': [('thần kinh hiển mác', 'DC')],
    **{f'nerve.intercostal_{i}': [(f'thần kinh liên sườn {n}', 'DC, LC')]
       for i, n in enumerate('I II III IV V VI VII VIII IX X XI'.split(), 1)},
}
# stored other names that get no "còn gọi" row
HIDE = {
    'muscle.superficial_transverse_perineal': {'cơ ngang nông': 'shortened'},
    'muscle.deep_transverse_perineal': {'cơ ngang sâu': 'shortened'},
    'lig.interosseous_sacroiliac': {'dây chằng liên cốt': 'shortened; the foot has ligaments of that name too'},
    # (left out with the skull's names of the same kind, 2026-12-16)
    'lig.sphenomandibular': {'dây chằng bướm hàm': 'shortened'},
    'lig.stylomandibular': {'dây chằng trâm hàm': 'shortened'},
    'lig.stylohyoid': {'dây chằng trâm móng': 'the same name without its dash'},
    'nerve.thoracodorsal': {'thần kinh ngực – lưng': 'the same name with a dash'},
}


def low(s):
    return re.sub(r'\s+', ' ', s.strip()).lower()


def words(pattern, unless=''):
    """The words with a small or a capital first letter, not inside a longer word; `unless`: what may not follow."""
    look, first, rest = re.match(r'(\(\?<!.*?\))?(.)(.*)', pattern).groups()
    return re.compile(rf'{look or ""}(?<!\w)([{first}{first.upper()}]){rest}(?!\w)' + (f'(?!{unless})' if unless else ''))


RULES = [(where, words(old, new[len(old):] if new.startswith(old) else ''), new) for old, new, _, where in SWAP.values()]
RULES += [(where, words(old, new[len(old):] if new.startswith(old) else ''), new) for where, old, new in TEXT]


def sentence(s, at):
    for where, pat, new in RULES:
        if not where or re.fullmatch(where, at):
            s = pat.sub(lambda m: (new[0].upper() if m.group(1).isupper() else new[0]) + new[1:], s)
    for old, new in TIPS:
        s = s.replace(old, new)
    return s


def walk(o, at, key=None):
    """Switches the names in one parsed file (`at`: "pack/file"); True when something changed."""
    done = False
    if isinstance(o, list):
        for x in o:
            done |= walk(x, at)
        return done
    if not isinstance(o, dict):
        return False
    if isinstance(o.get('pack'), str) and at.endswith('/index'):
        at = o['pack'] + '/index'      # (content/index.json: a part's row names its pack)
    vi = o.get('vi')
    if isinstance(vi, str):
        o['vi'] = sentence(vi, at)
        done = o['vi'] != vi
        was = next((old for old, new, _, where in SWAP.values() if low(new) == low(o['vi']) and (not where or re.fullmatch(where, at))), None)
        alt = o.get('vi_alt') or []
        if (was and ('vi_alt' in o or key == 'names')) or any(low(a) in ALT for a in alt):
            alt = [a for a in (ALT.get(low(a), a) for a in alt) if low(a) != low(o['vi'])]
            if was and low(was) not in map(low, alt):
                alt.insert(0, was)
            if alt != o.get('vi_alt'):
                o['vi_alt'] = alt; done = True
        if was and o.get('vi_draft'):
            o['vi_draft'] = False; done = True      # (the book has it word for word)
    if at.endswith('/cards') and o.get('id') in ALSO:
        names = o['names']
        have = {low(a) for a in [names['vi'], *names.get('vi_alt', [])]}
        more = [a for a, _ in ALSO[o['id']] if low(a) not in have]
        if more:
            names['vi_alt'] = names.get('vi_alt', []) + more; done = True
    for k, v in o.items():
        if k not in ('vi', 'vi_alt', 'en'):
            done |= walk(v, at, k)
    return done


# the ways the content files are written, so that a file keeps its own
WAYS = [dict(), dict(separators=(',', ':')), dict(indent=1), dict(indent=2), dict(indent=0)]


def load(path):
    """(data, how it is written) of a JSON file; how = None when no known way gives the same bytes."""
    text = open(path, encoding='utf-8', newline='').read()
    data = json.loads(text)
    for way in WAYS:
        s = json.dumps(data, ensure_ascii=False, **way)
        if text in (s, s + '\n'):
            return data, (way, text[len(s):])
    return data, None


def save(path, data, how):
    with open(path, 'w', encoding='utf-8', newline='') as f:
        f.write(json.dumps(data, ensure_ascii=False, **how[0]) + how[1])


def soft_regions():
    s = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    reg = json.loads(re.search(r'var REG = (\{.*?\}); // registry', s).group(1))
    return [r['id'] for r in reg['regions'] if r.get('layer_of') and SOFT & set(r.get('layers', []))]


def unshown(names, eid, rows):
    """The other names of a soft-tissue card that its "còn gọi" line does not show (nor HIDE leaves out on purpose)."""
    have = {low(a) for a in rows.get(eid, {}).get('vi', [])} | {low(a) for a in HIDE.get(eid, {})} | {low(names.get('vi') or '')}
    return [a for a in names.get('vi_alt') or [] if low(a) not in have]


def main():
    check, left = '--check' in sys.argv, []
    files = sorted(glob.glob(os.path.join(ROOT, 'content', '**', '*.json'), recursive=True)) + sorted(glob.glob(os.path.join(ROOT, 'models', '*', 'manifest.json')))
    soft, cards = soft_regions(), {}
    for p in files:
        name = os.path.relpath(p, ROOT).replace(os.sep, '/')
        parts = name[:-5].split('/')[1:]
        if parts[-1] in ('alt_names', 'relations_across', 'motions') or parts[0] == 'drape':
            continue      # (the rows are written below; relations_across is built by tools/relations/across.mjs)
        data, how = load(p)
        if walk(data, '/'.join(parts if len(parts) > 1 else ['', *parts])):
            left.append(name)
            if not check:
                assert how, f'{name}: written in a way this tool does not know'
                save(p, data, how)
        if parts[-1] == 'cards' and parts[0] in soft:
            cards.update({c['id']: c['names'] for c in data['cards']})
    p = os.path.join(ROOT, 'content', 'alt_names.json')
    A, how = load(p)
    rows, before = A['names'], json.dumps(A)
    for eid, names in cards.items():
        add = unshown(names, eid, rows)
        if add:
            left.append(f'{eid}: ' + ', '.join(add))
        vi = [a for a in rows.get(eid, {}).get('vi', []) if low(a) != low(names['vi'])] + add
        if vi != rows.get(eid, {}).get('vi', []):
            rows[eid] = {**rows.get(eid, {}), 'vi': vi}
    if json.dumps(A) != before and not check:
        save(p, A, how)
    print('\n'.join(('left to do: ' if check else 'done: ') + x for x in left))
    print(f'NAMES CHECK: {"FAIL" if left and check else "PASS"} ({len(cards)} soft-tissue cards)')
    import en_spelling, vtt_bones      # (here, because they use this file's helpers)
    bones, spelling = vtt_bones.report(check), en_spelling.report(check)
    sys.exit(1 if (left or bones or spelling) and check else 0)


if __name__ == '__main__':
    main()
