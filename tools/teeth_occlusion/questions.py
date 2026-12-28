"""Practice questions for the tooth numbering and occlusion cards (2026-12-17). Called by
tools/skull_questions/build.py (which writes content/skull/questions.json as a whole), so they survive
its reruns. Topic cards are not review items (the engine asks about parts and landmarks), so each question
is about a tooth or a cusp that the review shows on the model:
- numbering: "which FDI / Universal / Palmer number has the highlighted tooth" (mcq, template number, 4
  choices written as numbers through option_names; the true/false questions come from them in the page);
- occlusion: overjet and overbite on the upper central incisor, the curves of Spee and Wilson on a lower
  molar cusp they pass through, Angle's classes I-III on the upper first molar's mesiobuccal cusp
  (mcq, template articulation: asked in the "names + detail" review and in the mock exam).
Only facts with status cross_checked and two or more sources are used (person's facts rule)."""

SYM = {'1': '{n}┘', '2': '└{n}', '3': '┌{n}', '4': '{n}┐'}
UNI = {'1': lambda n: 9 - n, '2': lambda n: 8 + n, '3': lambda n: 25 - n, '4': lambda n: 24 + n}
SYSTEMS = {
    'fdi': ({'vi': 'Răng được tô sáng mang số nào theo hệ thống FDI?', 'en': 'Which FDI number does the highlighted tooth have?'},
            lambda q, n: q + str(n), ['f.teeth.fdi', 'f.teeth.fdi_quadrants']),
    'universal': ({'vi': 'Răng được tô sáng mang số nào theo hệ thống Universal?', 'en': 'Which Universal number does the highlighted tooth have?'},
                  lambda q, n: str(UNI[q](n)), ['f.teeth_numbering.universal']),
    'palmer': ({'vi': 'Răng được tô sáng mang ký hiệu nào theo hệ thống Palmer?', 'en': 'How is the highlighted tooth written in Palmer notation?'},
               lambda q, n: SYM[q].format(n=n), ['f.teeth_numbering.palmer']),
}
CURVE_NAMES = {
    'overjet': {'vi': 'độ cắn chìa', 'en': 'overjet'}, 'overbite': {'vi': 'độ cắn trùm', 'en': 'overbite'},
    'spee': {'vi': 'đường cong Spee', 'en': 'curve of Spee'}, 'wilson': {'vi': 'đường cong Wilson', 'en': 'curve of Wilson'},
}


def make(cards, facts, ok_fact):
    out = []
    teeth = sorted(c for c in cards if c.startswith('tooth_') and cards[c]['type'] == 'bone')
    for t in teeth:
        q, n = t[6], int(t[7])
        for sys_id, (prompt, label, fids) in SYSTEMS.items():
            if not all(ok_fact(facts.get(f)) for f in fids): continue
            if sys_id == 'palmer':   # the same tooth in the four quadrants: the sign is what is asked
                opts = [t] + [f'tooth_{x}{n}' for x in '1234' if x != q]
            else:                    # its nearest neighbours in the quadrant
                same = sorted((x for x in teeth if x[6] == q and x != t), key=lambda x: abs(int(x[7]) - n))[:3]
                opts = [t] + same
            names = {o: {'vi': label(o[6], int(o[7])), 'en': label(o[6], int(o[7]))} for o in opts}
            # after the answer: the system's rule for the right one; each other number says which tooth
            # it is (the tooth's own fact would be its FDI sentence under a Palmer or Universal sign)
            why = {t: fids[-1] if sys_id == 'fdi' else fids[0]}
            why_text = {}
            for o in opts[1:]:
                nm = cards[o]['names']
                fdi = '' if sys_id == 'fdi' else f' (FDI {o[6:8]})'
                why_text[o] = {'vi': f'là {nm["vi"]}{fdi}.', 'en': f'is the {nm["en"]}{fdi}.'}
            out.append({'item': t, 'depth': 'core', 'id': f'mcq.number:{t}:{sys_id}', 'kind': 'mcq', 'template': 'number',
                        'prompt': prompt, 'options': opts, 'option_names': names, 'answer': t, 'facts': list(fids), 'fact': fids[0],
                        'why': why, 'why_text': why_text})

    # the option keys are parts the engine needs, not what the options say: each "why not" line is the
    # named concept's own fact, or none (null), never the key part's identity fact
    def concept(item, qid, prompt, keys, names, answer, fids, whys=None):
        if not all(ok_fact(facts.get(f)) for f in fids): return
        assert item in cards and all(k in cards for k in keys), (qid, keys)
        whys = whys or [None] * len(keys)
        why = {k: (fids[0] if k == answer else (w if w and ok_fact(facts.get(w)) else None)) for k, w in zip(keys, whys)}
        out.append({'item': item, 'depth': 'core', 'id': qid, 'kind': 'mcq', 'template': 'articulation', 'prompt': prompt,
                    'options': keys, 'option_names': dict(zip(keys, names)), 'answer': answer, 'facts': list(fids), 'fact': fids[0],
                    'why': why})

    four = [CURVE_NAMES[k] for k in ('overjet', 'overbite', 'spee', 'wilson')]
    fw = ['f.occlusion.overjet.identity', 'f.occlusion.overbite.identity', 'f.occlusion.curve_of_spee.identity', 'f.occlusion.curve_of_wilson.identity']
    inc = ['tooth_11', 'tooth_21', 'tooth_12', 'tooth_22']
    concept('tooth_11', 'mcq.articulation:tooth_11:overjet',
            {'vi': 'Độ chồng theo chiều ngang (mức độ răng cửa hàm trên nằm ra trước so với răng cửa hàm dưới) gọi là gì?',
             'en': 'What is the horizontal overlap (the distance by which the upper incisors lie in front of the lower incisors) called?'},
            inc, four, 'tooth_11', ['f.occlusion.overjet.identity'], fw)
    concept('tooth_11', 'mcq.articulation:tooth_11:overbite',
            {'vi': 'Độ chồng theo chiều đứng (mức độ răng cửa hàm trên phủ xuống trước răng cửa hàm dưới) gọi là gì?',
             'en': 'What is the vertical overlap (the distance by which the upper incisors extend down over the lower incisors) called?'},
            inc, four, 'tooth_21', ['f.occlusion.overbite.identity'], fw)
    m1 = ['teeth.lower_first_molar.' + x for x in ('mesiobuccal_cusp', 'distobuccal_cusp', 'mesiolingual_cusp', 'distolingual_cusp')]
    concept(m1[0], 'mcq.articulation:' + m1[0] + ':curve_of_spee',
            {'vi': 'Đường cong trước – sau đi từ đỉnh múi răng nanh qua các đỉnh múi ngoài của răng cối nhỏ và răng cối lớn hàm dưới (như múi được tô sáng) gọi là gì?',
             'en': "What is the name of the anteroposterior curve that runs from the cusp tip of the lower canine along the buccal cusp tips of the premolars and molars (such as the highlighted cusp)?"},
            m1, [four[2], four[3], four[0], four[1]], m1[0], ['f.occlusion.curve_of_spee.identity'], [fw[2], fw[3], fw[0], fw[1]])
    concept(m1[1], 'mcq.articulation:' + m1[1] + ':curve_of_spee_shape',
            {'vi': 'Ở hàm dưới, đường cong Spee (đi qua múi được tô sáng) có hình gì?', 'en': 'In the lower arch, what shape is the curve of Spee (through the highlighted cusp)?'},
            m1[1:4], [{'vi': 'lõm lên trên', 'en': 'concave (dips upwards)'}, {'vi': 'lồi xuống dưới', 'en': 'convex'}, {'vi': 'thẳng', 'en': 'straight'}],
            m1[1], ['f.occlusion.curve_of_spee.shape'])
    m2 = ['teeth.lower_second_molar.' + x for x in ('mesiobuccal_cusp', 'mesiolingual_cusp', 'distobuccal_cusp', 'distolingual_cusp')]
    concept(m2[0], 'mcq.articulation:' + m2[0] + ':curve_of_wilson',
            {'vi': 'Đường cong ngang (từ bên này sang bên kia) nối múi ngoài và múi trong của các răng cối lớn cùng tên hai bên (như múi được tô sáng) gọi là gì?',
             'en': 'What is the name of the side-to-side curve that joins the buccal and lingual cusps of the corresponding left and right molars (such as the highlighted cusp)?'},
            m2, [four[3], four[2], four[0], four[1]], m2[0], ['f.occlusion.curve_of_wilson.identity'], [fw[3], fw[2], fw[0], fw[1]])
    u1 = ['teeth.upper_first_molar.' + x for x in ('mesiobuccal_cusp', 'distobuccal_cusp', 'mesiopalatal_cusp')]
    where = [{'vi': 'nằm đúng vào rãnh ngoài', 'en': 'in the buccal groove'},
             {'vi': 'nằm phía trước (phía gần) rãnh ngoài', 'en': 'in front of (mesial to) the buccal groove'},
             {'vi': 'nằm phía sau (phía xa) rãnh ngoài', 'en': 'behind (distal to) the buccal groove'}]
    cls_f = ['f.teeth.lower_first_molar.mesiobuccal_groove.angle_class_one', 'f.occlusion.angle.class_two', 'f.occlusion.angle.class_three']
    for cls, ans, fid in (('I', 0, cls_f[0]), ('II', 1, cls_f[1]), ('III', 2, cls_f[2])):
        concept(u1[0], f'mcq.articulation:{u1[0]}:angle_class_{cls}',
                {'vi': f'Theo phân loại Angle, ở khớp cắn loại {cls}, múi được tô sáng (múi gần ngoài của răng cối lớn thứ nhất hàm trên) nằm ở đâu so với rãnh ngoài của răng cối lớn thứ nhất hàm dưới?',
                 'en': f"In Angle's class {cls}, where does the highlighted cusp (the mesiobuccal cusp of the upper first molar) lie in relation to the buccal groove of the lower first molar?"},
                u1, where, u1[ans], [fid, 'f.occlusion.angle.basis'], cls_f)
    return out
