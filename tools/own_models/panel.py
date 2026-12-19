import sys, numpy as np
from PIL import Image, ImageDraw, ImageFont
font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 34)
small = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 26)
COLS = [('live', 'Hiện tại'), ('L0', 'Mới – gần nhất'), ('L1', 'Mới – mức 2'), ('L2', 'Mới – mức 3'), ('L3', 'Mới – xa nhất')]
def crop_box(paths):
    box = None
    for p in paths:
        a = np.asarray(Image.open(p).convert('L')); m = a < 90; m[:260] = False; m[:, :200] = False; m[2040:] = False
        ys, xs = np.nonzero(m)
        b = (xs.min(), ys.min(), xs.max(), ys.max())
        box = b if box is None else (min(box[0], b[0]), min(box[1], b[1]), max(box[2], b[2]), max(box[3], b[3]))
    pad = 30; return (box[0] - pad, box[1] - pad, box[2] + pad, box[3] + pad)
d0 = ImageDraw.Draw(Image.new('RGB', (1, 1)))
def panel(part, views, title, out, tris, H=700, first='Hiện tại'):
    rows = []
    for v in views:
        paths = [f'pics/{c}_{part}_{v}.png' for c, _ in COLS]; b = crop_box(paths)
        ims = [Image.open(p).crop(b) for p in paths]; s = H / ims[0].height
        rows.append([im.resize((int(im.width * s), H)) for im in ims])
    rows = [[im if im.width >= 250 else (lambda c: (c.paste(im, ((250 - im.width) // 2, 0)), c)[1])(Image.new('RGB', (250, H), (226, 231, 238))) for im in r] for r in rows]
    W = max(max(sum(im.width for im in r) + 20 * 6 for r in rows), int(d0.textlength(title, font=font)) + 40); Ht = 90 + 70 + len(rows) * (H + 20)
    cv = Image.new('RGB', (W, Ht), 'white'); d = ImageDraw.Draw(cv); d.text((20, 20), title, fill='black', font=font)
    x = 20
    for i, (c, lab) in enumerate(COLS):
        w = rows[0][i].width; d.text((x, 90), first if i == 0 else lab, fill='black', font=small); d.text((x, 120), f'{tris[i]} tam giác', fill='#555', font=small); x += w + 20
    y = 160
    for r in rows:
        x = 20
        for im in r: cv.paste(im, (x, y)); x += im.width + 20
        y += H + 20
    cv.save(out); print(out, cv.size)
import json
G = json.load(open('out/gates.json')); L = json.load(open('out/gates_live.json'))
def t(pid): return ['%d' % {'femur_r': 3794, 'hip_bone_r': 3788, 'rectus_femoris_r': 8276}[pid]] + [str(g['tris']) for g in G if g['part'] == pid]
import os; os.makedirs('/mnt/project-files/own-models-pilot', exist_ok=True)
D = '/mnt/project-files/own-models-pilot/'
panel('femur', ['front', 'back'], 'Xương đùi phải: mô hình hiện tại và mô hình sạch mới (4 mức)', D + '1-xuong-dui.png', t('femur_r'))
panel('hip', ['right', 'front'], 'Xương chậu phải: mô hình hiện tại và mô hình sạch mới (4 mức)', D + '2-xuong-chau.png', t('hip_bone_r'), H=560)
panel('rf', ['front'], 'Cơ thẳng đùi (thử nghiệm, chưa đạt): nguồn và 4 mức mới', D + '3-co-thang-dui.png', t('rectus_femoris_r'), first='Nguồn')
