"""Trunk muscles' actions for js/muscle_motion.js: content/trunk_muscles/motions.json (thread "Add trunk muscles").

Every muscle part gets the joint movements of its main action (the action facts in data.py, two sources each):
the joints and movements themselves come from content/joints.json (thread "Set up movable joints"), copied
here as the leg's motions file does (sets expanded). A muscle that moves no joint (diaphragm, transversus
abdominis, pyramidalis, levator ani, external anal sphincter) gets a joint-free "contract" motion. An
aponeurosis plays with its muscle (inguinal ligament: external oblique; linea alba: transversus abdominis).
Left parts use the left joint where one exists (_l), else the same right-side movement of the scapula (the arm
of the trunk view is only the faint mirror).    python3 tools/trunk_muscles/build_motions.py [joints.json]
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
from data import TREE  # noqa: E402
MID = 'trunk_muscles'
JF = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'content/joints.json')
J = json.load(open(JF, encoding='utf-8'))
report = json.load(open(os.path.join(ROOT, f'models/{MID}/build_report.json'), encoding='utf-8'))
PARTS = {p['id']: p for p in report['parts']}


def ribs(kind, side, nums=range(1, 13)):
    return [f'costovertebral_{n}_{kind}' + ('_l' if side == 'l' else '') for n in nums]


def spine(move, side, part='thoracolumbar'):
    """a spine set; 'same'/'opposite' lateral flexion or rotation follow the muscle's side"""
    if move in ('lateral_flexion_same', 'rotation_same', 'rotation_opposite'):
        base, rel = move.rsplit('_', 1)
        right = (side == 'r') == (rel == 'same')
        move = f'{base}_{"right" if right else "left"}'
    return J['sets'][f'{part}_spine_{move}']['motions']


def opp(side): return 'l' if side == 'r' else 'r'


# muscle -> function(side) -> [motion ids]; side 'r', 'l' or None (midline)
ACT = {
    'trapezius': lambda s: ['sternoclavicular_elevation', 'sternoclavicular_retraction', 'acromioclavicular_upward_rotation'],
    'latissimus_dorsi': lambda s: ['glenohumeral_extension', 'glenohumeral_medial_rotation'],
    'rhomboid_major': lambda s: ['sternoclavicular_retraction', 'acromioclavicular_downward_rotation'],
    'rhomboid_minor': lambda s: ['sternoclavicular_retraction', 'acromioclavicular_downward_rotation'],
    'levator_scapulae': lambda s: ['sternoclavicular_elevation', 'acromioclavicular_downward_rotation'],
    'serratus_posterior_superior': lambda s: ribs('elevation', s, range(1, 5)),   # (VTT p. 69)
    'serratus_posterior_inferior': lambda s: ribs('depression', s, range(9, 13)),
    'splenius_capitis': lambda s: [f'atlanto_axial_rotation_{"right" if s == "r" else "left"}'] + spine('rotation_same', s, 'cervical'),
    'splenius_cervicis': lambda s: spine('rotation_same', s, 'cervical'),
    'iliocostalis': lambda s: spine('lateral_flexion_same', s, 'thoracolumbar'),
    'longissimus': lambda s: spine('lateral_flexion_same', s, 'spine'.replace('spine', 'thoracolumbar')),
    'spinalis': lambda s: spine('extension', s, 'thoracic'),
    'semispinalis': lambda s: ['atlanto_occipital_extension'] + spine('extension', s, 'cervical') + spine('rotation_opposite', s, 'thoracic'),
    'multifidus': lambda s: spine('extension', s, 'lumbar'),
    'rotatores': lambda s: spine('rotation_opposite', s, 'thoracic'),
    'interspinales': lambda s: spine('extension', s, 'cervical'),
    # the neck's (C1 to T1) and the lumbar ones
    'intertransversarii': lambda s: [m for m in spine('lateral_flexion_same', s, 'cervical') if not m.startswith('atlanto_occipital')]
                                    + spine('lateral_flexion_same', s, 'lumbar'),
    'levatores_costarum': lambda s: ribs('elevation', s),
    'external_intercostals': lambda s: ribs('elevation', s),
    'internal_intercostals': lambda s: ribs('depression', s),
    'innermost_intercostals': lambda s: ribs('depression', s),
    'transversus_thoracis': lambda s: ribs('depression', s, range(2, 7)),
    'subcostales': lambda s: ribs('depression', s, range(8, 12)),
    'rectus_sheath': lambda s: spine('flexion', s, 'lumbar'),
    'rectus_abdominis': lambda s: spine('flexion', s, 'lumbar'),
    'external_oblique': lambda s: spine('flexion', s, 'lumbar') + spine('rotation_opposite', s, 'lumbar'),
    'inguinal_ligament': lambda s: spine('flexion', s, 'lumbar') + spine('rotation_opposite', s, 'lumbar'),
    'internal_oblique': lambda s: spine('lateral_flexion_same', s, 'lumbar'),
    'quadratus_lumborum': lambda s: spine('lateral_flexion_same', s, 'lumbar'),
    'coccygeus': lambda s: ['sacrococcygeal_flexion'],
}


# the card's one-line action name per muscle (js/motion_ui.js prefers it over the joined movement names);
# wording follows the action facts in data.py. {s}/{o} = same/opposite side.
LABEL = {
    'trapezius': ('nâng vai, kéo vai ra sau và xoay xương vai lên trên', 'elevates, retracts and upwardly rotates the scapula'),
    'latissimus_dorsi': ('duỗi và xoay trong cánh tay', 'extends and medially rotates the arm'),
    'rhomboid_major': ('kéo xương vai ra sau và xoay xuống dưới', 'retracts and downwardly rotates the scapula'),
    'rhomboid_minor': ('kéo xương vai ra sau và xoay xuống dưới', 'retracts and downwardly rotates the scapula'),
    'levator_scapulae': ('nâng xương vai và xoay xuống dưới', 'elevates and downwardly rotates the scapula'),
    'serratus_posterior_superior': ('nâng các xương sườn I–IV', 'elevates ribs 1–4'),
    'serratus_posterior_inferior': ('hạ các xương sườn IX–XII', 'depresses ribs 9–12'),
    'splenius_capitis': ('xoay đầu và cổ về {vs}', 'rotates the head and neck to the {es}'),
    'splenius_cervicis': ('xoay cổ về {vs}', 'rotates the neck to the {es}'),
    'iliocostalis': ('nghiêng cột sống về {vs}', 'bends the spine to the {es}'),
    'longissimus': ('nghiêng cột sống về {vs}', 'bends the spine to the {es}'),
    'spinalis': ('duỗi cột sống ngực', 'extends the thoracic spine'),
    'semispinalis': ('duỗi đầu và cột sống cổ, xoay cột sống ngực về {vo}', 'extends the head and neck, rotates the thoracic spine to the {eo}'),
    'multifidus': ('duỗi cột sống thắt lưng', 'extends the lumbar spine'),
    'rotatores': ('xoay cột sống ngực về {vo}', 'rotates the thoracic spine to the {eo}'),
    'interspinales': ('duỗi cột sống cổ', 'extends the cervical spine'),
    'intertransversarii': ('nghiêng cột sống cổ và cột sống thắt lưng về {vs}', 'bends the cervical and lumbar spine to the {es}'),
    'levatores_costarum': ('nâng các xương sườn', 'elevates the ribs'),
    'external_intercostals': ('nâng các xương sườn (hít vào)', 'elevate the ribs (breathing in)'),
    'internal_intercostals': ('hạ các xương sườn (thở ra)', 'depress the ribs (breathing out)'),
    'innermost_intercostals': ('hạ các xương sườn (thở ra)', 'depress the ribs (breathing out)'),
    'transversus_thoracis': ('hạ các xương sườn II–VI', 'depresses ribs 2–6'),
    'rectus_abdominis': ('gấp thân', 'flexes the trunk'),
    'external_oblique': ('gấp thân và xoay thân về {vo}', 'flexes the trunk and rotates it to the {eo}'),
    'inguinal_ligament': ('chuyển động cùng cơ chéo bụng ngoài', 'moves with the external oblique'),
    'internal_oblique': ('nghiêng thân về {vs}', 'bends the trunk to the {es}'),
    'quadratus_lumborum': ('nghiêng thân về {vs}', 'bends the trunk to the {es}'),
    'coccygeus': ('kéo xương cụt ra trước', 'pulls the coccyx forwards'),
    'diaphragm': ('hạ vòm hoành (hít vào)', 'lowers its dome (breathing in)'),
    'transversus_abdominis': ('ép thành bụng vào trong', 'draws the abdominal wall in'),
    'linea_alba': ('chuyển động cùng cơ ngang bụng', 'moves with the transversus abdominis'),
    'pyramidalis': ('căng đường trắng', 'tenses the linea alba'),
    'levator_ani': ('nâng sàn chậu', 'lifts the pelvic floor'),
    'external_anal_sphincter': ('đóng ống hậu môn', 'closes the anal canal'),
    # (2026-12-28: VTT p. 59 says they raise the ribs, every other source that they lower them: no direction in the Vietnamese words)
    'subcostales': ('vận động các xương sườn (khi thở)', 'depress the ribs (breathing out)'),
    'rectus_sheath': ('đi cùng cơ thẳng bụng', 'moves with rectus abdominis'),
    'cremaster': ('kéo tinh hoàn lên', 'raises the testis'),
    'bulbospongiosus': ('ép hành dương vật', 'compresses the bulb of the penis'),
    'ischiocavernosus': ('ép trụ dương vật', 'compresses the crus of the penis'),
    'superficial_transverse_perineal': ('co cơ', 'contraction'),
    'deep_transverse_perineal': ('giữ vững trung tâm gân đáy chậu', 'supports the perineal body'),
    'external_urethral_sphincter': ('thắt niệu đạo màng', 'constricts the membranous urethra'),
}
VSIDE = {'r': ('bên phải', 'right'), 'l': ('bên trái', 'left')}


def bb(pid):
    b = PARTS[pid]['bbox']; return b['min'], b['max']


def mid(a, b): return [round((x + y) / 2, 5) for x, y in zip(a, b)]


def contract(pid):
    """the joint-free motion of a muscle that moves no joint (js/muscle_motion.js "contract")"""
    lo, hi = bb(pid); c = mid(lo, hi)
    name = pid.split('.', 1)[1]
    if name == 'diaphragm':      # the dome descends, the rim (costal margin, lumbar crura) stays
        return {'fixed': [c[0], round(lo[1] + 0.25 * (hi[1] - lo[1]), 5), c[2]], 'axis': [0, -1, 0], 'amount': 0.2}
    if name.startswith('transversus_abdominis') or name == 'linea_alba':   # draws the wall in toward the midline
        return {'fixed': [0.0, c[1], c[2]], 'radial': True, 'amount': 0.12}
    if name.startswith('pyramidalis'):   # pulls toward the pubic crest
        return {'fixed': [c[0], lo[1], c[2]], 'axis': [0, -1, 0], 'amount': 0.2}
    if name.startswith('levator_ani'):   # lifts the pelvic floor
        return {'fixed': [c[0], hi[1], c[2]], 'axis': [0, 1, 0], 'amount': 0.15}
    if name.startswith('cremaster'):      # draws the testis up toward the inguinal canal
        return {'fixed': [c[0], hi[1], c[2]], 'axis': [0, 1, 0], 'amount': 0.15}
    if name.startswith(('bulbospongiosus', 'ischiocavernosus')) or name == 'external_urethral_sphincter':   # squeeze what they wrap
        return {'fixed': c, 'radial': True, 'amount': 0.15}
    if name.startswith(('superficial_transverse_perineal', 'deep_transverse_perineal')):   # shorten toward the perineal body (midline)
        return {'fixed': [0.0, c[1], c[2]], 'amount': 0.2}
    if name == 'external_anal_sphincter':   # closes around the anal canal
        return {'fixed': c, 'radial': True, 'amount': 0.2}
    raise KeyError(pid)


FREE = {'diaphragm', 'transversus_abdominis', 'linea_alba', 'pyramidalis', 'levator_ani', 'external_anal_sphincter', 'cremaster',
        'bulbospongiosus', 'ischiocavernosus', 'superficial_transverse_perineal', 'deep_transverse_perineal', 'external_urethral_sphincter'}
muscles, used, motions, labels = {}, [], {}, {}
for pid in PARTS:
    name = pid[len('muscle.'):]
    side = None
    if name.endswith('_r') or name.endswith('_l'): name, side = name[:-2], name[-1]
    v, e = LABEL[name]
    sm, op = VSIDE.get(side or 'r'), VSIDE.get(opp(side or 'r'))
    labels[pid] = {'vi': v.format(vs=sm[0], vo=op[0]), 'en': e.format(es=sm[1], eo=op[1])}
    if name in FREE:
        mid_ = f'contract_{pid[len("muscle."):]}'
        motions[mid_] = {'kind': 'contract', 'muscle': pid, **contract(pid),
                         'name': {'vi': 'co cơ', 'en': 'contraction'}}
        muscles[pid] = [mid_]
        continue
    ids = ACT[name](side)
    if side == 'l':   # a left joint where the joints file has one
        ids = [i + '_l' if (i + '_l') in J['motions'] and not i.endswith('_l') and not i.startswith(('intervertebral', 'atlanto', 'costovertebral', 'sacro')) else i for i in ids]
    missing = [i for i in ids if i not in J['motions']]
    assert not missing, (pid, missing)
    muscles[pid] = list(dict.fromkeys(ids))
    used += ids

# the joints and movements used (copied, as the leg's file holds them)
mo = {i: J['motions'][i] for i in dict.fromkeys(used)}
jo = {m['joint']: J['joints'][m['joint']] for m in mo.values() if m.get('joint') in J['joints']}
mo.update(motions)


def walk(groups):
    for g in groups:
        gid, vi, en, ms = g
        if ms and isinstance(ms[0], tuple):
            kids = []
            for sg in ms:
                k = [p for m in sg[3] for p in PARTS if p in (f'muscle.{m}_r', f'muscle.{m}_l', f'muscle.{m}')]
                yield sg[0], k; kids += k
            yield gid, kids
        elif gid:
            yield gid, [p for m in ms for p in PARTS if p in (f'muscle.{m}_r', f'muscle.{m}_l', f'muscle.{m}')]


groups = {gid: ps for _, _, _, gs in TREE for gid, ps in walk(gs)}
out = {'version': 2, 'about': 'trunk muscles\' main actions for js/muscle_motion.js; joints and movements copied from content/joints.json; '
       'written by tools/trunk_muscles/build_motions.py', 'joints': jo, 'motions': mo, 'muscles': muscles, 'groups': groups, 'labels': labels}
with open(os.path.join(ROOT, f'content/{MID}/motions.json'), 'w', encoding='utf-8') as f:
    json.dump(out, f, ensure_ascii=False, separators=(',', ':')); f.write('\n')
print('muscles', len(muscles), '| joint movements', len(mo) - len(motions), '| contract', len(motions), '| groups', len(groups))
