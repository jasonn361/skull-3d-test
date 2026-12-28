"""The cards, facts and sources of tools/teeth_occlusion/build.py (2026-12-17, brief 14 side items: tooth
numbering and occlusion). Facts rule (person, 2026-12-16): each fact here has two independent sources
that agree (never two Wikipedia pages alone); things the sources give differently (normal overjet and
overbite in mm, the year Angle published) are left out. No model length is ever stated."""

SOURCES = [
    {"id": "wp-malocclusion", "title": "Malocclusion (Wikipedia)", "publisher": "wikipedia",
     "url": "https://en.wikipedia.org/wiki/Malocclusion", "licence": "CC BY-SA 4.0; read and cite", "use": "cite", "lang": "en"},
    {"id": "wp-curve-of-spee", "title": "Curve of Spee (Wikipedia)", "publisher": "wikipedia",
     "url": "https://en.wikipedia.org/wiki/Curve_of_Spee", "licence": "CC BY-SA 4.0; read and cite", "use": "cite", "lang": "en"},
    {"id": "wp-overjet", "title": "Overjet (Wikipedia)", "publisher": "wikipedia",
     "url": "https://en.wikipedia.org/wiki/Overjet", "licence": "CC BY-SA 4.0; read and cite", "use": "cite", "lang": "en"},
    {"id": "wp-overbite", "title": "Overbite (Wikipedia)", "publisher": "wikipedia",
     "url": "https://en.wikipedia.org/wiki/Overbite", "licence": "CC BY-SA 4.0; read and cite", "use": "cite", "lang": "en"},
    {"id": "wp-universal-numbering", "title": "Universal Numbering System (Wikipedia)", "publisher": "wikipedia",
     "url": "https://en.wikipedia.org/wiki/Universal_Numbering_System", "licence": "CC BY-SA 4.0; read and cite", "use": "cite", "lang": "en"},
    {"id": "wp-dental-notation", "title": "Dental notation (Wikipedia)", "publisher": "wikipedia",
     "url": "https://en.wikipedia.org/wiki/Dental_notation", "licence": "CC BY-SA 4.0; read and cite", "use": "cite", "lang": "en"},
    {"id": "pmc-5324496", "title": "Krishnamurthy S et al. An Assessment of Curve of Spee in Healthy Human Permanent Dentitions. J Clin Diagn Res 2017",
     "publisher": "pmc", "url": "https://pmc.ncbi.nlm.nih.gov/articles/PMC5324496", "licence": "see article; read and cite", "use": "cite", "lang": "en"},
    {"id": "clevelandclinic-overjet", "title": "Overjet (Cleveland Clinic)", "publisher": "clevelandclinic",
     "url": "https://my.clevelandclinic.org/health/diseases/overjet", "licence": "not stated; read and cite only", "use": "cite", "lang": "en"},
    {"id": "tapchiyhcd-lech-lac-khop-can-son-la", "title": "Tình trạng lệch lạc khớp cắn của học sinh trung học phổ thông tại huyện Yên Châu, tỉnh Sơn La (Tạp chí Y học Cộng đồng)",
     "publisher": "tapchiyhcd", "url": "https://tapchiyhcd.vn/index.php/yhcd/article/download/1706/1131/1333", "licence": "not stated; read and cite only (terms)", "use": "cite", "lang": "vi"},
]

HAJTO = "s2-hajto-de-en-tooth-chart"
WOELFEL = "s2-pocketdentistry-ooth-alignment-of-teeth-in-dental-arches"
ONT = "ontario-dentitions-a"

def F(fid, about, kind, vi, en, refs, depth="core"):
    return {"id": fid, "about": about, "kind": kind, "text": {"vi": vi, "en": en}, "depth": depth,
            "status": "cross_checked", "sources": [{"ref": r} for r in refs], "neighbours": []}

FACTS = [
    # numbering
    F("f.teeth_numbering.systems", "teeth_numbering", "identity",
      "Có ba cách đánh số răng thường dùng: FDI, Universal và Palmer.",
      "Three tooth numbering systems are in common use: FDI, Universal and Palmer.", [HAJTO, "wp-dental-notation"]),
    F("f.teeth_numbering.universal", "teeth_numbering", "identity",
      "Hệ thống Universal đánh số răng vĩnh viễn từ 1 đến 32: số 1 là răng cối lớn thứ ba hàm trên bên phải, đếm dọc hàm trên đến 16 (răng cối lớn thứ ba hàm trên bên trái), rồi từ 17 (răng cối lớn thứ ba hàm dưới bên trái) dọc hàm dưới đến 32 (răng cối lớn thứ ba hàm dưới bên phải).",
      "The Universal system numbers the permanent teeth 1 to 32: 1 is the upper right third molar, the count runs along the upper arch to 16 (upper left third molar), then from 17 (lower left third molar) along the lower arch to 32 (lower right third molar).",
      [HAJTO, "wp-universal-numbering", ONT]),
    F("f.teeth_numbering.universal_primary", "teeth_numbering", "identity",
      "Với răng sữa, hệ thống Universal dùng các chữ cái A đến T theo cùng thứ tự.",
      "For the deciduous (milk) teeth the Universal system uses the letters A to T in the same order.", [HAJTO, "wp-universal-numbering"]),
    F("f.teeth_numbering.palmer", "teeth_numbering", "identity",
      "Hệ thống Palmer đếm từ 1 đến 8 tính từ đường giữa trong mỗi phần tư hàm và đánh dấu phần tư bằng một dấu góc: ┘ hàm trên bên phải, └ hàm trên bên trái, ┐ hàm dưới bên phải, ┌ hàm dưới bên trái.",
      "Palmer notation counts 1 to 8 from the midline in each quadrant and marks the quadrant with an angle sign: ┘ upper right, └ upper left, ┐ lower right, ┌ lower left.",
      [HAJTO, "wp-dental-notation", ONT]),
    F("f.teeth_numbering.palmer_primary", "teeth_numbering", "identity",
      "Với răng sữa, hệ thống Palmer dùng các chữ cái A đến E.",
      "For the deciduous teeth Palmer notation uses the letters A to E.", [HAJTO, "wp-dental-notation"]),
    F("f.teeth_numbering.example", "teeth_numbering", "identity",
      "Ví dụ: răng cối lớn thứ nhất hàm trên bên phải là 16 theo FDI, 3 theo Universal và 6┘ theo Palmer.",
      "For example, the upper right first molar is 16 in FDI, 3 in Universal and 6┘ in Palmer.", [HAJTO, "wp-dental-notation", "wp-universal-numbering"]),
    # occlusion
    F("f.occlusion.identity", "occlusion", "identity",
      "Khớp cắn là sự tiếp xúc giữa các răng của hàm trên và các răng của hàm dưới.",
      "Occlusion is the contact between the upper and the lower teeth.", ["ontario-dentitions", "usnavy-dt1-31", "wp-occlusion-dentistry"]),
    F("f.occlusion.curves", "occlusion", "shape",
      "Đường cong Spee (theo chiều trước – sau) và đường cong Wilson (theo chiều ngang, từ bên này sang bên kia) cùng tạo nên độ cong của mặt phẳng nhai.",
      "The curve of Spee (anteroposterior) and the curve of Wilson (side to side) together give the occlusal plane its curvature.", ["usnavy-dt1-31", WOELFEL]),
    # Spee
    F("f.occlusion.curve_of_spee.identity", "occlusion.curve_of_spee", "identity",
      "Đường cong Spee là đường cong trước – sau của mặt nhai: ở hàm dưới, đường cong này đi từ đỉnh múi răng nanh qua các đỉnh múi ngoài của răng cối nhỏ và răng cối lớn.",
      "The curve of Spee is the anteroposterior curve of the occlusal surfaces: in the lower arch it runs from the cusp tip of the canine along the buccal cusp tips of the premolars and molars.",
      ["wp-curve-of-spee", "pmc-5324496", WOELFEL]),
    F("f.occlusion.curve_of_spee.shape", "occlusion.curve_of_spee", "shape",
      "Đường cong này lõm lên trên ở hàm dưới và lồi xuống dưới ở hàm trên.",
      "It is concave upwards in the lower arch and convex in the upper arch.", ["pmc-5324496", WOELFEL, "usnavy-dt1-31"]),
    F("f.occlusion.curve_of_spee.name", "occlusion.curve_of_spee", "history",
      "Đường cong này mang tên Ferdinand Graf von Spee, người mô tả đầu tiên.",
      "It is named after Ferdinand Graf von Spee, who first described it.", ["wp-curve-of-spee", "pmc-5324496"]),
    # Wilson
    F("f.occlusion.curve_of_wilson.identity", "occlusion.curve_of_wilson", "identity",
      "Đường cong Wilson là đường cong ngang (từ bên này sang bên kia) của các răng sau, nhìn từ phía trước: đường cong này nối múi ngoài và múi trong của các răng cối lớn cùng tên hai bên.",
      "The curve of Wilson is the side-to-side curve of the posterior teeth, seen from the front: it joins the buccal and lingual cusps of the corresponding left and right molars.",
      [WOELFEL, "ontario-dentitions-a", "anatomystandard-occlusion", "wp-curve-of-spee"]),
    # Angle
    F("f.occlusion.angle.basis", "occlusion.angle_classes", "identity",
      "Edward Angle chia khớp cắn thành ba loại I, II và III, dựa vào vị trí múi gần ngoài của răng cối lớn thứ nhất hàm trên so với rãnh ngoài của răng cối lớn thứ nhất hàm dưới.",
      "Edward Angle divided occlusion into three classes, I, II and III, according to the position of the mesiobuccal cusp of the upper first molar relative to the buccal groove of the lower first molar.",
      ["wp-malocclusion", "usnavy-dt1-32", ONT]),
    F("f.occlusion.angle.class_two", "occlusion.angle_classes", "clinical",
      "Loại II: cung răng dưới lùi về sau so với cung răng trên; múi gần ngoài của răng cối lớn thứ nhất hàm trên nằm phía trước (phía gần) rãnh ngoài của răng cối lớn thứ nhất hàm dưới.",
      "Class II: the lower arch is set back relative to the upper arch; the mesiobuccal cusp of the upper first molar lies in front of (mesial to) the buccal groove of the lower first molar.",
      ["wp-malocclusion", "wp-occlusion-dentistry", ONT]),
    F("f.occlusion.angle.class_two_div_one", "occlusion.angle_classes", "clinical",
      "Loại II tiểu loại 1: các răng cửa hàm trên chìa ra trước.",
      "Class II division 1: the upper front teeth are proclined (tilted forwards).", ["wp-malocclusion", ONT]),
    F("f.occlusion.angle.class_two_div_two", "occlusion.angle_classes", "clinical",
      "Loại II tiểu loại 2: các răng cửa giữa hàm trên ngả ra sau và các răng cửa bên chồng lên các răng cửa giữa.",
      "Class II division 2: the upper central incisors are retroclined (tilted backwards) and the lateral incisors overlap them.", ["wp-malocclusion", ONT]),
    F("f.occlusion.angle.class_three", "occlusion.angle_classes", "clinical",
      "Loại III: cung răng dưới ra trước so với cung răng trên; múi gần ngoài của răng cối lớn thứ nhất hàm trên nằm phía sau (phía xa) rãnh ngoài của răng cối lớn thứ nhất hàm dưới.",
      "Class III: the lower arch is set forward relative to the upper arch; the mesiobuccal cusp of the upper first molar lies behind (distal to) the buccal groove of the lower first molar.",
      ["wp-malocclusion", "wp-occlusion-dentistry", ONT]),
    # overjet / overbite
    F("f.occlusion.overjet.identity", "occlusion.overjet", "identity",
      "Độ cắn chìa là độ chồng theo chiều ngang, tức khoảng cách mà răng cửa hàm trên nhô ra trước răng cửa hàm dưới.",
      "Overjet is the horizontal overlap: the distance by which the upper incisors lie in front of the lower incisors.",
      ["wp-overjet", "usnavy-dt1-32", "clevelandclinic-overjet"]),
    F("f.occlusion.overbite.identity", "occlusion.overbite", "identity",
      "Độ cắn trùm là độ chồng theo chiều đứng, tức mức độ răng cửa hàm trên phủ xuống trước răng cửa hàm dưới.",
      "Overbite is the vertical overlap: the distance by which the upper incisors extend down over the lower incisors.",
      ["wp-overbite", "usnavy-dt1-32", "clevelandclinic-overjet"]),
]

def S(fid, extra=False):
    return fid, extra

# id, names, core facts, extra facts
CARDS = [
    ("teeth_numbering", {"vi": "cách đánh số răng", "vi_alt": [], "en": "tooth numbering", "vi_draft": True},
     ["f.teeth_numbering.systems", "f.teeth.fdi", "f.teeth.fdi_quadrants", "f.teeth_numbering.universal", "f.teeth_numbering.palmer", "f.teeth_numbering.example"],
     ["f.teeth.fdi_deciduous", "f.teeth_numbering.universal_primary", "f.teeth_numbering.palmer_primary"]),
    ("occlusion", {"vi": "khớp cắn", "vi_alt": [], "en": "occlusion", "vi_draft": False},
     ["f.occlusion.identity", "f.teeth.arch_count", "f.teeth.fdi_quadrants", "f.occlusion.curves"],
     []),
    ("occlusion.curve_of_spee", {"vi": "đường cong Spee", "vi_alt": [], "en": "curve of Spee", "vi_draft": False},
     ["f.occlusion.curve_of_spee.identity", "f.occlusion.curve_of_spee.shape"], ["f.occlusion.curve_of_spee.name"]),
    ("occlusion.curve_of_wilson", {"vi": "đường cong Wilson", "vi_alt": [], "en": "curve of Wilson", "vi_draft": True},
     ["f.occlusion.curve_of_wilson.identity", "f.occlusion.curves"], []),
    ("occlusion.angle_classes", {"vi": "phân loại Angle", "vi_alt": [], "en": "Angle classification", "vi_draft": False},
     ["f.occlusion.angle.basis", "f.teeth.lower_first_molar.mesiobuccal_groove.angle_class_one", "f.occlusion.angle.class_two", "f.occlusion.angle.class_three"],
     ["f.occlusion.angle.class_two_div_one", "f.occlusion.angle.class_two_div_two"]),
    ("occlusion.overjet", {"vi": "độ cắn chìa", "vi_alt": [], "en": "overjet", "vi_draft": False},
     ["f.occlusion.overjet.identity", "f.occlusion.overbite.identity"], []),
    ("occlusion.overbite", {"vi": "độ cắn trùm", "vi_alt": ["độ cắn phủ"], "en": "overbite", "vi_draft": False},
     ["f.occlusion.overbite.identity", "f.occlusion.overjet.identity"], []),
]
