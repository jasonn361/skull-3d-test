# Pelvis view: the new pelvis-wide cards, facts and sources (2026-12-17), from the prep list
# /mnt/project-files/pelvis-prep/pelvis-landmarks.md (sources E1-E5, V1-V11 there).
# Rules kept: every fact has two independent agreeing sources; Vietnamese view in Vietnamese only, English view in
# English only; a second Vietnamese name goes in vi_alt ("còn gọi"); centimetre values, angle degrees, the pelvic
# inclination, the pelvic axis, the lumbosacral joint and the list of the brim's parts are held (sources differ or
# one source only) and are not written here.

SOURCES = [
    {"id": "openstax-ap2e-pelvic-girdle", "title": "Anatomy and Physiology 2e, 8.3 The Pelvic Girdle and Pelvis (OpenStax)", "publisher": "openstax",
     "url": "https://openstax.org/books/anatomy-and-physiology-2e/pages/8-3-the-pelvic-girdle-and-pelvis", "licence": "CC BY 4.0; read and cite", "use": "cite", "lang": "en"},
    {"id": "dartmouth-bha-ch31", "title": "Basic Human Anatomy, ch. 31: The bones, joints and walls of the pelvis (Dartmouth)", "publisher": "dartmouth",
     "url": "https://humananatomy.host.dartmouth.edu/BHA/public_html/part_6/chapter_31.html", "licence": "not stated; read and cite only", "use": "cite", "lang": "en"},
    {"id": "mcmaster-bony-pelvis", "title": "Bony Pelvis - Male and Female (McMaster, eCampusOntario)", "publisher": "ecampusontario",
     "url": "https://ecampusontario.pressbooks.pub/macanatomy/chapter/bony-pelvis", "licence": "see page; read and cite only", "use": "cite", "lang": "en"},
    {"id": "wp-linea-terminalis", "title": "Linea terminalis (Wikipedia)", "publisher": "wikipedia",
     "url": "https://en.wikipedia.org/wiki/Linea_terminalis", "licence": "CC BY-SA 4.0; read and cite", "use": "cite", "lang": "en"},
    {"id": "hmu-cau-tao-co-the-p167", "title": "Cấu tạo cơ thể, tr. 167 (Đại học Y Hà Nội)", "publisher": "hmu",
     "url": "https://yhn.edu.vn/portals/0/tailieu/chung/cautaocothe/files/basic-html/page167.html", "licence": "not stated; read and cite only", "use": "cite", "lang": "vi"},
    {"id": "hmu-giai-phau-nguoi-academia", "title": "Giải phẫu người (Đại học Y Hà Nội, bản PDF trên academia.edu)", "publisher": "hmu",
     "url": "https://www.academia.edu/35113889/Giai_Phau_Nguoi_DH_Y_HN", "licence": "not stated; read and cite only", "use": "cite", "lang": "vi"},
    {"id": "ykhoa-san-khoa-58", "title": "Sản khoa cơ bản số 58: Khung chậu về phương diện sản khoa (ykhoa.org)", "publisher": "ykhoa",
     "url": "https://ykhoa.org/san-khoa-co-ban-so-58-khung-chau-ve-phuong-dien-san-khoa/", "licence": "not stated; read and cite only", "use": "cite", "lang": "vi"},
    {"id": "hmu-gpcn-p105", "title": "Giải phẫu chức năng hệ vận động, tr. 104-105 (Đại học Y Hà Nội)", "publisher": "hmu",
     "url": "https://yhn.edu.vn/portals/0/tailieu/PHCN/giaiphauchucnang/files/basic-html/page105.html", "licence": "not stated; read and cite only", "use": "cite", "lang": "vi"},
    {"id": "studocu-tb-khung-chau", "title": "Cấu tạo khung chậu và đáy chậu (ĐH Y Dược Thái Bình, Studocu)", "publisher": "studocu",
     "url": "https://www.studocu.vn/vn/document/dai-hoc-y-duoc-thai-binh/dai-hoc-y-duoc-thai-binh/12-cau-tao-khung-chau-va-day-chau/138309322", "licence": "student upload; read and cite only", "use": "cite", "lang": "vi"},
    {"id": "tamanh-xuong-mu", "title": "Xương mu (Bệnh viện Tâm Anh)", "publisher": "tamanh",
     "url": "https://tamanhhospital.vn/co-the-nguoi/xuong-mu/", "licence": "not stated; read and cite only", "use": "cite", "lang": "vi"},
    {"id": "hmu-luan-an-minh", "title": "Luận án Lê Nguyễn Diên Minh, mục 1.1.1.1 (Đại học Y Hà Nội)", "publisher": "hmu",
     "url": "https://sdh.hmu.edu.vn/images/00_TVLA_Minh_33_CTCH.pdf", "licence": "not stated; read and cite only", "use": "cite", "lang": "vi"},
    {"id": "bsykhoa-khung-chau-nu", "title": "Đại cương khung chậu nữ về phương diện sản khoa (bsykhoa)", "publisher": "bsykhoa",
     "url": "https://bsykhoa.wordpress.com/2022/10/15/dai-cuong-khung-chau-nu-ve-phuong-dien-san-khoa/", "licence": "not stated; read and cite only", "use": "cite", "lang": "vi"},
    {"id": "bspara-khung-chau-nu", "title": "Khung chậu nữ về phương diện sản khoa (bspara)", "publisher": "bspara",
     "url": "https://bspara.wordpress.com/2017/03/17/khung-chau-nu-ve-phuong-dien-san-khoa/", "licence": "not stated; read and cite only", "use": "cite", "lang": "vi"},
]

E1, E2, E3, E4, E5 = 'openstax-ap2e-pelvic-girdle', 'tma-pelvic-girdle', 'dartmouth-bha-ch31', 'mcmaster-bony-pelvis', 'wp-linea-terminalis'
V1, V2, V3, V5, V6, V8, V10, V11 = ('hmu-cau-tao-co-the-p167', 'hmu-giai-phau-nguoi-academia', 'ykhoa-san-khoa-58', 'studocu-tb-khung-chau',
                                   'tamanh-xuong-mu', 'hmu-luan-an-minh', 'bsykhoa-khung-chau-nu', 'bspara-khung-chau-nu')
TMA_COCCYX = 'tma-coccyx'


def fact(fid, about, kind, vi, en, refs, depth='core'):
    return {"id": fid, "about": about, "kind": kind, "text": {"vi": vi, "en": en}, "depth": depth, "status": "cross_checked",
            "sources": [{"ref": r} for r in refs], "neighbours": []}


FACTS = [
    fact('f.bony_pelvis.composition', 'bony_pelvis', 'identity',
         'Chậu hông do hai xương chậu ở hai bên và phía trước, cùng với xương cùng và xương cụt ở phía sau tạo nên.',
         'The bony pelvis is formed by the two hip bones at the sides and in front, and by the sacrum and the coccyx behind.', [E1, E2, V1, V2]),
    fact('f.bony_pelvis.divisions', 'bony_pelvis', 'relation',
         'Đường vô danh chia chậu hông thành chậu hông lớn ở trên và chậu hông bé ở dưới.',
         'The pelvic brim divides the bony pelvis into the greater pelvis above and the lesser pelvis below.', [E1, E2, V1]),
    fact('f.pelvis.greater_pelvis.identity', 'pelvis.greater_pelvis', 'identity',
         'Chậu hông lớn là phần chậu hông nằm trên đường vô danh; thành bên của chậu hông lớn là phần loe rộng của hai xương cánh chậu.',
         'The greater pelvis is the part of the bony pelvis above the pelvic brim; its lateral walls are formed by the flared upper parts of the two ilia.', [E1, E2, V1]),
    fact('f.pelvis.greater_pelvis.abdomen', 'pelvis.greater_pelvis', 'relation',
         'Chậu hông lớn thuộc về ổ bụng và nâng đỡ các tạng ở phần dưới ổ bụng.',
         'The greater pelvis belongs to the abdominal cavity and supports the organs of the lower abdomen.', [E1, E2], depth='extra'),
    fact('f.pelvis.lesser_pelvis.identity', 'pelvis.lesser_pelvis', 'identity',
         'Chậu hông bé là phần chậu hông nằm dưới đường vô danh, giữa eo chậu trên và eo chậu dưới.',
         'The lesser pelvis is the part of the bony pelvis below the pelvic brim, between the pelvic inlet and the pelvic outlet.', [E1, E2, V1]),
    fact('f.pelvis.lesser_pelvis.cavity', 'pelvis.lesser_pelvis', 'relation',
         'Chậu hông bé bao quanh ổ chậu, nơi chứa các tạng trong chậu.',
         'The lesser pelvis surrounds the pelvic cavity, which contains the pelvic organs.', [E1, E2], depth='extra'),
    fact('f.pelvis.pelvic_inlet.identity', 'pelvis.pelvic_inlet', 'identity',
         'Eo chậu trên là lỗ trên của chậu hông bé, được giới hạn bởi đường vô danh.',
         'The pelvic inlet is the upper opening of the lesser pelvis, bounded by the pelvic brim.', [E1, E3, V1, V2]),
    fact('f.pelvis.pelvic_inlet.male', 'pelvis.pelvic_inlet', 'shape',
         'Ở nam, eo chậu trên có hình trái tim; ở nữ, eo này rộng hơn và có hình bầu dục hoặc tròn.',
         'In males the pelvic inlet is heart-shaped; in females it is wider, and oval or round.', [E1, E4], depth='extra'),
    fact('f.pelvis.linea_terminalis.identity', 'pelvis.linea_terminalis', 'identity',
         'Đường vô danh là bờ xương chạy vòng quanh eo chậu trên, làm ranh giới giữa chậu hông lớn và chậu hông bé.',
         'The linea terminalis (pelvic brim) is the bony rim around the pelvic inlet; it is the boundary between the greater and the lesser pelvis.', [E3, E5, V3, V11]),
    fact('f.pelvis.pelvic_outlet.identity', 'pelvis.pelvic_outlet', 'identity',
         'Eo chậu dưới là lỗ dưới của chậu hông bé.',
         'The pelvic outlet is the lower opening of the lesser pelvis.', [E1, E2, V1, V3]),
    fact('f.pelvis.pelvic_outlet.bounds', 'pelvis.pelvic_outlet', 'relation',
         'Eo chậu dưới được giới hạn ở phía trước bởi bờ dưới khớp mu, ở hai bên bởi hai ụ ngồi và ở phía sau bởi đỉnh xương cụt.',
         'The pelvic outlet is bounded in front by the inferior border of the pubic symphysis, at the sides by the ischial tuberosities, and behind by the apex of the coccyx.', [E1, E3, V3]),
    fact('f.pelvis.pubic_arch.identity', 'pelvis.pubic_arch', 'identity',
         'Cung mu do ngành ngồi – mu của hai bên tạo nên; hai ngành này khớp với nhau tại khớp mu.',
         'The pubic arch is formed by the ischiopubic rami of the two sides, which are united at the pubic symphysis.', [E1, E3, V5]),
    fact('f.pelvis.subpubic_angle.identity', 'pelvis.subpubic_angle', 'identity',
         'Góc dưới mu là góc giữa hai ngành dưới xương mu, ngay dưới khớp mu.',
         'The subpubic angle is the angle between the two inferior pubic rami, just below the pubic symphysis.', [E1, E3, V5]),
    fact('f.pelvis.subpubic_angle.male', 'pelvis.subpubic_angle', 'shape',
         'Góc dưới mu ở nam hẹp hơn ở nữ.',
         'The subpubic angle is narrower in males than in females.', [E1, E2, E4], depth='extra'),
    fact('f.joint.pubic_symphysis.identity', 'joint.pubic_symphysis', 'identity',
         'Khớp mu là khớp nối hai xương mu với nhau ở đường giữa, phía trước.',
         'The pubic symphysis is the joint that unites the two pubic bones in the midline anteriorly.', [E1, E2, V5, V6]),
    fact('f.joint.pubic_symphysis.disc', 'joint.pubic_symphysis', 'shape',
         'Giữa hai mặt khớp của khớp mu có một đĩa sụn sợi.',
         'A disc of fibrocartilage lies between the two articular surfaces of the pubic symphysis.', [E1, E2, V6], depth='extra'),
    fact('f.joint.sacroiliac.identity', 'joint.sacroiliac', 'identity',
         'Khớp cùng chậu là khớp giữa diện nhĩ của xương cùng và diện nhĩ của xương chậu, mỗi bên một khớp.',
         'The sacroiliac joint lies between the auricular surface of the sacrum and the auricular surface of the hip bone; there is one joint on each side.', [E1, E3, V3, V5]),
    fact('f.space.greater_sciatic_foramen.identity', 'space.greater_sciatic_foramen', 'identity',
         'Lỗ ngồi lớn là lỗ do khuyết ngồi lớn tạo nên, được dây chằng cùng gai ngồi và dây chằng cùng ụ ngồi khép lại.',
         'The greater sciatic foramen is the opening formed when the greater sciatic notch is closed by the sacrospinous and sacrotuberous ligaments.', [E1, E3]),
    fact('f.space.lesser_sciatic_foramen.identity', 'space.lesser_sciatic_foramen', 'identity',
         'Lỗ ngồi bé là lỗ do khuyết ngồi bé tạo nên, được dây chằng cùng gai ngồi và dây chằng cùng ụ ngồi khép lại.',
         'The lesser sciatic foramen is the opening formed when the lesser sciatic notch is closed by the sacrospinous and sacrotuberous ligaments.', [E1, E3]),
    fact('f.joint.sacrococcygeal.identity', 'joint.sacrococcygeal', 'identity',
         'Khớp cùng – cụt là khớp giữa đỉnh xương cùng và nền xương cụt.',
         'The sacrococcygeal joint lies between the apex of the sacrum and the base of the coccyx.', [E3, TMA_COCCYX, V11]),
]


def lm_card(cid, kind, depth, vi, vi_alt, en, facts_core, facts_extra=(), part='hip_bone', on_model=None):
    fx = {f['id']: f for f in FACTS}
    row = lambda fid: {"vi": fx[fid]['text']['vi'], "en": fx[fid]['text']['en'], "facts_in_text": [fid]}
    card = {"id": cid, "type": "landmark", "part": part, "kind": kind, "depth": depth, "regions": ["pelvis"], "whole": True,
            "names": {"vi": vi, "vi_alt": list(vi_alt), "en": en, "vi_draft": True},
            "text": {"core": [row(f) for f in facts_core], "extra": [row(f) for f in facts_extra]},
            "facts": list(facts_core) + list(facts_extra)}
    if on_model:
        card['on_model'] = on_model
    if cid in VIEWS:
        card['view'] = list(VIEWS[cid])
    return card


# the side a pelvis-wide item is seen from when it is picked: [theta, phi] in the viewer's frame (front 0, pi/2;
# back pi; the right side -pi/2; phi 0 from above, pi from below)
VIEWS = {
    'pelvis.pelvic_inlet': (0, 0.6), 'pelvis.lesser_pelvis': (0, 0.6), 'pelvis.linea_terminalis': (0, 0.6),
    'pelvis.greater_pelvis': (0, 1.05), 'pelvis.pelvic_outlet': (0, 2.6), 'pelvis.pubic_arch': (0, 2.05),
    'pelvis.subpubic_angle': (0, 2.05), 'joint.pubic_symphysis': (0, 1.75), 'joint.sacroiliac': (3.1416, 1.2),
    'space.greater_sciatic_foramen': (-2.2, 1.6), 'space.lesser_sciatic_foramen': (-2.2, 1.75),
    'joint.sacrococcygeal': (3.1416, 1.75),
}


# the bony pelvis as a whole: a group card over the four bones (tree group "bony_pelvis")
def group_card():
    fx = {f['id']: f for f in FACTS}
    row = lambda fid: {"vi": fx[fid]['text']['vi'], "en": fx[fid]['text']['en'], "facts_in_text": [fid]}
    return {"id": "bony_pelvis", "type": "group", "names": {"vi": "khung chậu", "vi_alt": ["chậu hông"], "en": "pelvis", "vi_draft": True},
            "home": "pelvis", "also": [], "text": {"core": [row('f.bony_pelvis.composition'), row('f.bony_pelvis.divisions')], "extra": []},
            "facts": ['f.bony_pelvis.composition', 'f.bony_pelvis.divisions']}


# id: (kind, depth, vi, vi_alt, en, core facts, extra facts)
NEW = {
    'pelvis.greater_pelvis': ('area', 'core', 'chậu hông lớn', ['đại khung'], 'greater pelvis', ['f.pelvis.greater_pelvis.identity'], ['f.pelvis.greater_pelvis.abdomen']),
    'pelvis.lesser_pelvis': ('area', 'core', 'chậu hông bé', ['tiểu khung'], 'lesser pelvis', ['f.pelvis.lesser_pelvis.identity'], ['f.pelvis.lesser_pelvis.cavity']),
    'pelvis.pelvic_inlet': ('area', 'core', 'eo chậu trên', [], 'pelvic inlet', ['f.pelvis.pelvic_inlet.identity'], ['f.pelvis.pelvic_inlet.male']),
    'pelvis.linea_terminalis': ('line', 'core', 'đường vô danh', ['gờ vô danh'], 'linea terminalis (pelvic brim)', ['f.pelvis.linea_terminalis.identity'], []),
    'pelvis.pelvic_outlet': ('area', 'core', 'eo chậu dưới', [], 'pelvic outlet', ['f.pelvis.pelvic_outlet.identity', 'f.pelvis.pelvic_outlet.bounds'], []),
    'pelvis.pubic_arch': ('line', 'core', 'cung mu', ['vòm vệ'], 'pubic arch', ['f.pelvis.pubic_arch.identity'], []),
    'pelvis.subpubic_angle': ('area', 'core', 'góc dưới mu', ['góc vòm vệ'], 'subpubic angle', ['f.pelvis.subpubic_angle.identity'], ['f.pelvis.subpubic_angle.male']),
    'joint.pubic_symphysis': ('area', 'core', 'khớp mu', ['khớp vệ'], 'pubic symphysis', ['f.joint.pubic_symphysis.identity'], ['f.joint.pubic_symphysis.disc']),
    'joint.sacroiliac': ('area', 'core', 'khớp cùng chậu', [], 'sacroiliac joint', ['f.joint.sacroiliac.identity'], []),
    'space.greater_sciatic_foramen': ('area', 'core', 'lỗ ngồi lớn', [], 'greater sciatic foramen', ['f.space.greater_sciatic_foramen.identity'], []),
    'space.lesser_sciatic_foramen': ('area', 'core', 'lỗ ngồi bé', [], 'lesser sciatic foramen', ['f.space.lesser_sciatic_foramen.identity'], []),
    'joint.sacrococcygeal': ('area', 'extra', 'khớp cùng – cụt', [], 'sacrococcygeal joint', ['f.joint.sacrococcygeal.identity'], []),
}

# the note under a drawn item whose outline the bones alone do not close (a ligament not in the model yet)
NOTES = {
    'space.greater_sciatic_foramen': {"vi": "Đường viền chỉ gần đúng: một bờ của lỗ là dây chằng, chưa có trên mô hình.",
                                      "en": "The outline is approximate: one border of the opening is a ligament, not in the model yet."},
    'space.lesser_sciatic_foramen': {"vi": "Đường viền chỉ gần đúng: một bờ của lỗ là dây chằng, chưa có trên mô hình.",
                                     "en": "The outline is approximate: one border of the opening is a ligament, not in the model yet."},
    'pelvis.pelvic_outlet': {"vi": "Chỉ tô phần xương của bờ eo; các dây chằng ở hai bên phía sau chưa có trên mô hình.",
                             "en": "Only the bony parts of its rim are coloured; the ligaments at its back sides are not in the model yet."},
}
