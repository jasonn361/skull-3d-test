"""The sources of the belly organs' texts, and the way a fact is written down.

Each language has a text of its own from books of its own (person, 2026-12-28): the Vietnamese one rests on the Võ
Trường Toản lecture and the Y Hà Nội lessons, the English one on Gray's Anatomy, OpenStax, TeachMeAnatomy and
university departments; the two may say different things, and neither names a book of the other language. A fact shown
in a language needs two sources of that language that agree (build_content.py checks it). Nothing here is copied text."""

T, Y, G, X = 'teachmeanatomy', 'testyhoc.vn', 'gray', 'openstax'
_TMA = 'https://teachmeanatomy.info/abdomen/'
_GRAY = 'https://theodora.com/anatomy/'
_OX = 'https://openstax.org/books/anatomy-and-physiology-2e/pages/'
_TT = 'https://anatomy.ttuhscep.edu/'
_HV = 'https://hvdic.thivien.net/whv/'
_PD, _CC, _RC = 'public domain text; read and cite', 'CC BY 4.0', 'not stated; read and cite only'


def _s(key, sid, title, publisher, url, lang='en', licence=_RC):
    return key, {'id': sid, 'title': title, 'publisher': publisher, 'url': url, 'lang': lang, 'licence': licence}


_ROWS = [
    # ---------------------------------------------------------------- Vietnamese
    ('V', 'vtt-bai-giang-giai-phau-2026'), ('Yo', 'yhn-mieng-thuc-quan'), ('Yl', 'yhn-tim-he-bach-huyet'), ('Yt', 'yhn-thanh-nguc-bung'),      # (in the app already)
    _s('Yb', 'yhn-o-bung-phuc-mac', 'Ổ bụng và phúc mạc (Giải phẫu Y Hà Nội)', Y, 'https://testyhoc.vn/o-bung-va-phuc-mac-giai-phau-y-ha-noi', 'vi'),
    _s('Yd', 'yhn-da-day-ruot-non-tuy', 'Dạ dày, ruột non và tụy (Giải phẫu Y Hà Nội)', Y, 'https://testyhoc.vn/da-day-ruot-non-va-tuy-giai-phau-y-ha-noi', 'vi'),
    _s('Yr', 'yhn-ruot-gia', 'Ruột già (Giải phẫu Y Hà Nội)', Y, 'https://testyhoc.vn/giai-phau-ruot-gia-giai-phau-y-ha-noi', 'vi'),
    _s('Yg', 'yhn-gan-duong-mat', 'Gan, đường mật ngoài gan và cuống gan (Giải phẫu Y Hà Nội)', Y, 'https://testyhoc.vn/gan-duong-mat-ngoai-gan-va-cuong-gan', 'vi'),
    _s('Vt', 'vinmec-tui-mat', 'Túi mật (Vinmec, Cơ thể người)', 'vinmec', 'https://www.vinmec.com/vie/co-the-nguoi/tui-mat-155', 'vi'),
    _s('Vr', 'vinmec-ruot-non', 'Ruột non (Vinmec, Cơ thể người)', 'vinmec', 'https://www.vinmec.com/vie/co-the-nguoi/ruot-non-69', 'vi'),
    _s('Vk', 'vinmec-ket-trang', 'Kết tràng (Vinmec, Cơ thể người)', 'vinmec', 'https://www.vinmec.com/vie/co-the-nguoi/ket-trang-195', 'vi'),
    _s('At', 'tamanh-tui-mat', 'Túi mật (Bệnh viện Tâm Anh, Cơ thể người)', 'tamanh', 'https://tamanhhospital.vn/co-the-nguoi/tui-mat/', 'vi'),
    _s('Ak', 'tamanh-dai-trang', 'Đại tràng (Bệnh viện Tâm Anh, Cơ thể người)', 'tamanh', 'https://tamanhhospital.vn/co-the-nguoi/dai-trang/', 'vi'),
    _s('Am', 'tamanh-mac-treo-dai-trang-ngang', 'Mạc treo đại tràng ngang (Bệnh viện Tâm Anh, Cơ thể người)', 'tamanh',
       'https://tamanhhospital.vn/co-the-nguoi/mac-treo-dai-trang-ngang/', 'vi'),
    _s('Ar', 'tamanh-truc-trang', 'Trực tràng (Bệnh viện Tâm Anh, Cơ thể người)', 'tamanh', 'https://tamanhhospital.vn/co-the-nguoi/truc-trang/', 'vi'),
    _s('Vg', 'vinmec-ruot-gia', 'Cấu tạo và chức năng của ruột già (Vinmec, Cơ thể người)', 'vinmec', 'https://www.vinmec.com/vie/co-the-nguoi/ruot-gia-152', 'vi'),
    _s('Vl', 'vinmec-la-lach', 'Lá lách (Vinmec, Cơ thể người)', 'vinmec', 'https://www.vinmec.com/vie/co-the-nguoi/la-lach-147', 'vi'),
    _s('Lc', 'longchau-lach', 'Giải phẫu lách: cấu tạo, chức năng và các bệnh lý thường gặp (Long Châu)', 'longchau',
       'https://nhathuoclongchau.com.vn/bai-viet/giai-phau-lach-cau-tao-chuc-nang-va-cac-benh-ly-thuong-gap.html', 'vi'),
    # ---------------------------------------------------------------- English
    ('T:oesophagus', 'tma-oesophagus'),      # (in the app already)
    _s('T:peritoneum', 'tma-peritoneum', 'The Peritoneum (TeachMeAnatomy)', T, _TMA + 'areas/peritoneum/'),
    _s('T:cavity', 'tma-peritoneal-cavity', 'The Peritoneal Cavity (TeachMeAnatomy)', T, _TMA + 'areas/peritoneal-cavity/'),
    _s('T:stomach', 'tma-stomach', 'The Stomach (TeachMeAnatomy)', T, _TMA + 'gi-tract/stomach/'),
    _s('T:small', 'tma-small-intestine', 'The Small Intestine (TeachMeAnatomy)', T, _TMA + 'gi-tract/small-intestine/'),
    _s('T:caecum', 'tma-cecum', 'The Caecum (TeachMeAnatomy)', T, _TMA + 'gi-tract/cecum/'),
    _s('T:appendix', 'tma-appendix', 'The Appendix (TeachMeAnatomy)', T, _TMA + 'gi-tract/appendix/'),
    _s('T:colon', 'tma-colon', 'The Colon (TeachMeAnatomy)', T, _TMA + 'gi-tract/colon/'),
    _s('T:rectum', 'tma-rectum', 'The Rectum (TeachMeAnatomy)', T, _TMA + 'gi-tract/rectum/'),
    _s('T:anal', 'tma-anal-canal', 'The Anal Canal (TeachMeAnatomy)', T, _TMA + 'gi-tract/anal-canal/'),
    _s('T:liver', 'tma-liver', 'The Liver (TeachMeAnatomy)', T, _TMA + 'viscera/liver/'),
    _s('T:gallbladder', 'tma-gallbladder', 'The Gallbladder and Biliary Tract (TeachMeAnatomy)', T, _TMA + 'viscera/gallbladder/'),
    _s('T:pancreas', 'tma-pancreas', 'The Pancreas (TeachMeAnatomy)', T, _TMA + 'viscera/pancreas/'),
    _s('T:spleen', 'tma-spleen', 'The Spleen (TeachMeAnatomy)', T, _TMA + 'viscera/spleen/'),
    _s('G:abdomen', 'gray-abdomen', "The abdomen (Gray's Anatomy, 1918, theodora.com)", G, _GRAY + 'the_abdomen.html', licence=_PD),
    _s('G:oesophagus', 'gray-oesophagus', "The oesophagus (Gray's Anatomy, 1918, theodora.com)", G, _GRAY + 'the_esophagus.html', licence=_PD),
    _s('G:stomach', 'gray-stomach', "The stomach (Gray's Anatomy, 1918, theodora.com)", G, _GRAY + 'the_stomach.html', licence=_PD),
    _s('G:small', 'gray-small-intestine', "The small intestine (Gray's Anatomy, 1918, theodora.com)", G, _GRAY + 'the_small_intestine.html', licence=_PD),
    _s('G:large', 'gray-large-intestine', "The large intestine (Gray's Anatomy, 1918, theodora.com)", G, _GRAY + 'the_large_intestine.html', licence=_PD),
    _s('G:liver', 'gray-liver', "The liver (Gray's Anatomy, 1918, theodora.com)", G, _GRAY + 'the_liver.html', licence=_PD),
    _s('G:pancreas', 'gray-pancreas', "The pancreas (Gray's Anatomy, 1918, theodora.com)", G, _GRAY + 'the_pancreas.html', licence=_PD),
    _s('G:spleen', 'gray-spleen', "The spleen (Gray's Anatomy, 1918, theodora.com)", G, _GRAY + 'the_spleen.html', licence=_PD),
    _s('O:system', 'openstax-ap2e-23-1', 'Anatomy and Physiology 2e, 23.1 Overview of the Digestive System (OpenStax)', X,
       _OX + '23-1-overview-of-the-digestive-system', licence=_CC),
    _s('O:stomach', 'openstax-ap2e-23-4', 'Anatomy and Physiology 2e, 23.4 The Stomach (OpenStax)', X, _OX + '23-4-the-stomach', licence=_CC),
    _s('O:bowel', 'openstax-ap2e-23-5', 'Anatomy and Physiology 2e, 23.5 The Small and Large Intestines (OpenStax)', X,
       _OX + '23-5-the-small-and-large-intestines', licence=_CC),
    _s('O:liver', 'openstax-ap2e-23-6', 'Anatomy and Physiology 2e, 23.6 Accessory Organs in Digestion: The Liver, Pancreas, and Gallbladder (OpenStax)', X,
       _OX + '23-6-accessory-organs-in-digestion-the-liver-pancreas-and-gallbladder', licence=_CC),
    _s('O:lymph', 'openstax-ap2e-21-1', 'Anatomy and Physiology 2e, 21.1 Anatomy of the Lymphatic and Immune Systems (OpenStax)', X,
       _OX + '21-1-anatomy-of-the-lymphatic-and-immune-systems', licence=_CC),
    _s('U:organs', 'ttuhsc-viscera-abdomen', 'Viscera of the abdomen (TTUHSC anatomy tables)', 'ttuhsc', _TT + 'anatomytables/viscera_abdomen.html'),
    _s('U:bowel', 'ttuhsc-peritoneum-intestines', 'Peritoneal cavity and intestines (TTUHSC anatomy tables)', 'ttuhsc',
       _TT + 'gastrointestinal_system/peritoneum_tables.html'),
    _s('U:lecture', 'ttuhsc-peritoneum-lecture', 'Peritoneal cavity and intestines, lecture notes (TTUHSC)', 'ttuhsc', _TT + 'schemes/peritoneum_lecture.html'),
    _s('U:surface', 'ttuhsc-topographical-abdomen', 'Topographical anatomy of the abdomen (TTUHSC anatomy tables)', 'ttuhsc', _TT + 'anatomytables/topogr_abdomen.html'),
    _s('U:rectum', 'ttuhsc-rectum', 'Rectum, anal canal and pelvic floor (TTUHSC anatomy tables)', 'ttuhsc', _TT + 'schemes/rectum_tables.html'),
    _s('S:cavity', 'wsu-peritoneal-cavity', 'The peritoneal cavity and mesenteries (WSU gross anatomy textbook)', 'wsu',
       'https://learning.medicine.wsu.edu/gross-anatomy/textbook/17-intro-peritoneal-cavity/peritoneal-cavity'),
    _s('S:lab', 'wsu-lab-23-peritoneal-cavity', 'Lab 23: Peritoneal cavity and supracolic region (WSU gross anatomy)', 'wsu', 'https://learning.medicine.wsu.edu/?p=33747'),
    _s('D', 'dartmouth-bha-ch26', "Basic Human Anatomy (O'Rahilly et al.), Chapter 26: The abdominal viscera and peritoneum (Dartmouth)", 'dartmouth',
       'https://humananatomy.host.dartmouth.edu/BHA/public_html/part_5/chapter_26.html'),
    _s('Me', 'merck-meckel-diverticulum', 'Meckel Diverticulum (Merck Manual, professional version)', 'merck',
       'https://www.merckmanuals.com/professional/gastrointestinal-disorders/diverticular-disease/meckel-diverticulum'),
    _s('Ra', 'radiopaedia-taeniae-coli', 'Taeniae coli (Radiopaedia)', 'radiopaedia', 'https://radiopaedia.org/articles/taeniae-coli?lang=us'),
    _s('Ap', 'anatomyapp-cecum-appendix', 'Cecum and vermiform appendix (anatomy.app)', 'anatomy.app', 'https://anatomy.app/encyclopedia/cecum-and-vermiform-appendix'),
    _s('Ec', 'els-cystic-duct', 'Cystic duct (Elsevier Complete Anatomy)', 'elsevier',
       'https://www.elsevier.com/resources/anatomy/digestive-system/accessory-digestive-organs/cystic-duct/17810'),
    _s('D27', 'dartmouth-bha-ch27', "Basic Human Anatomy (O'Rahilly et al.), Chapter 27: The esophagus, stomach and intestines (Dartmouth)", 'dartmouth',
       'https://humananatomy.host.dartmouth.edu/BHA/public_html/part_5/chapter_27.html'),
    _s('D28', 'dartmouth-bha-ch28', "Basic Human Anatomy (O'Rahilly et al.), Chapter 28: The liver, biliary passages, pancreas and spleen (Dartmouth)", 'dartmouth',
       'https://humananatomy.host.dartmouth.edu/BHA/public_html/part_5/chapter_28.html'),
    _s('Er', 'clevelandclinic-rectum', 'Rectum: function, anatomy, length and location (Cleveland Clinic)', 'clevelandclinic',
       'https://my.clevelandclinic.org/health/body/24785-rectum-function'),
    _s('Eb', 'els-bile-duct', 'Bile duct (Elsevier Complete Anatomy)', 'elsevier',
       'https://www.elsevier.com/resources/anatomy/digestive-system/accessory-digestive-organs/bile-duct/23602'),
    _s('Ed', 'els-duodenum', 'Duodenum (Elsevier Complete Anatomy)', 'elsevier',
       'https://www.elsevier.com/resources/anatomy/digestive-system/digestive-canal/duodenum/22178'),
    _s('Em', 'els-root-of-mesentery', 'Root of mesentery (Elsevier Complete Anatomy)', 'elsevier',
       'https://elsevier.com/resources/anatomy/digestive-system/peritoneum/root-of-mesentery/21992'),
    _s('Es', 'els-spleen', 'Spleen (Elsevier Complete Anatomy)', 'elsevier',
       'https://www.elsevier.com/resources/anatomy/lymphoid-system/lymphoid-organs/spleen/21697'),
    _s('Kd', 'kenhub-duodenum', 'Duodenum (Kenhub)', 'kenhub', 'https://kenhub.com/en/library/anatomy/the-duodenum'),
    _s('Kl', 'kenhub-liver', 'Liver (Kenhub)', 'kenhub', 'https://www.kenhub.com/en/library/anatomy/liver'),
    _s('Kg', 'kenhub-liver-and-gallbladder', 'Liver and gallbladder (Kenhub)', 'kenhub', 'https://www.kenhub.com/en/library/anatomy/liver-and-gallbladder'),
    _s('Ks', 'kenhub-spleen', 'Spleen (Kenhub)', 'kenhub', 'https://www.kenhub.com/en/library/anatomy/the-spleen'),
    _s('Is', 'imaios-superior-duodenal-flexure', 'Superior duodenal flexure (IMAIOS e-Anatomy)', 'imaios',
       'https://www.imaios.cn/en/e-anatomy/anatomical-structures/superior-duodenal-flexure-14225128'),
    _s('If', 'imaios-inferior-duodenal-flexure', 'Inferior duodenal flexure (IMAIOS e-Anatomy)', 'imaios',
       'https://www.imaios.cn/en/e-anatomy/anatomical-structures/inferior-duodenal-flexure-14225224'),
    _s('In', 'imaios-pancreatic-notch', 'Pancreatic notch (IMAIOS e-Anatomy)', 'imaios',
       'https://www.imaios.cn/en/e-anatomy/anatomical-structures/pancreatic-notch-14346252'),
    _s('Io', 'imaios-omental-eminence-pancreas', 'Omental eminence of the pancreas (IMAIOS e-Anatomy)', 'imaios',
       'https://www.imaios.cn/en/e-anatomy/anatomical-structures/omental-eminence-14346036'),
    _s('Il', 'imaios-diaphragmatic-surface-liver', 'Diaphragmatic surface of the liver (IMAIOS e-Anatomy)', 'imaios',
       'https://www.imaios.cn/en/e-anatomy/anatomical-structures/diaphragmatic-surface-14226128'),
    _s('Rm', 'radiopaedia-root-of-mesentery', 'Root of the mesentery (Radiopaedia)', 'radiopaedia', 'https://radiopaedia.org/articles/53276'),
    _s('Rp', 'radiopaedia-papillary-process', 'Papillary process of the caudate lobe (Radiopaedia)', 'radiopaedia',
       'https://www.radiopaedia.org/articles/papillary-process-of-the-caudate-lobe?lang=us'),
    _s('Rs', 'radiopaedia-spleen', 'Spleen (Radiopaedia)', 'radiopaedia', 'https://radiopaedia.org/articles/9737'),
    _s('Sp', 'sp-spleen', 'Anatomy, abdomen and pelvis: spleen (StatPearls)', 'statpearls', 'https://www.statpearls.com/point-of-care/29374'),
    _s('An', 'anatomyatlases-spleen', 'Topography of the spleen (Anatomy Atlases)', 'anatomyatlases', 'https://anatomyatlases.org/HumanAnatomy/Topography/Spleen.shtml'),
    _s('Ta', 'ta98-liver', 'Terminologia Anatomica (1998): liver (A05.8.01), IFAA', 'fipat',
       'https://ifaa.unifr.ch/Public/EntryPage/TA98%20Tree/TA98%20EN/05.8.01%20TA98%20EN.htm'),
    _s('Wl', 'wp-lobes-of-liver', 'Lobes of liver (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Lobes_of_liver', licence='CC BY-SA 4.0'),
    # ---------------------------------------------------------------- memory tips: where a name comes from, and rules students pass on
    _s('Hm', 'thivien-manh', 'Chữ “manh” (Từ điển Hán Nôm, thivien.net)', 'thivien', _HV + '%E7%9B%B2', 'vi'),
    _s('Hv', 'thivien-vi-da-day', 'Chữ “vị” (Từ điển Hán Nôm, thivien.net)', 'thivien', _HV + '%E8%83%83', 'vi'),
    _s('Ho', 'thivien-mon', 'Chữ “môn” (Từ điển Hán Nôm, thivien.net)', 'thivien', _HV + '%E9%96%80', 'vi'),
    _s('Ht', 'thivien-tam', 'Chữ “tâm” (Từ điển Hán Nôm, thivien.net)', 'thivien', _HV + '%E5%BF%83', 'vi'),
    _s('Hh', 'thivien-hoi', 'Chữ “hồi” (Từ điển Hán Nôm, thivien.net)', 'thivien', _HV + '%E8%BF%B4', 'vi'),
    _s('Hr', 'thivien-truc', 'Chữ “trực” (Từ điển Hán Nôm, thivien.net)', 'thivien', _HV + '%E7%9B%B4', 'vi'),
    _s('Ha', 'thivien-ta', 'Chữ “tá” (Từ điển Hán Nôm, thivien.net)', 'thivien', _HV + '%E6%89%93', 'vi'),
    _s('Hu', 'thivien-trung', 'Chữ “trùng” (Từ điển Hán Nôm, thivien.net)', 'thivien', _HV + '%E8%9F%B2', 'vi'),
    _s('Lt', 'longchau-ta-trang', 'Tìm hiểu về tá tràng: vị trí, vai trò và các bệnh thường gặp (Long Châu)', 'longchau',
       'https://nhathuoclongchau.com.vn/bai-viet/tim-hieu-ve-ta-trang-vi-tri-vai-tro-va-cac-benh-thuong-gap.html', 'vi'),
    _s('Tm', 'tamanh-manh-trang', 'Manh tràng (Bệnh viện Tâm Anh, Cơ thể người)', 'tamanh', 'https://tamanhhospital.vn/co-the-nguoi/manh-trang/', 'vi'),
    _s('Tx', 'tamanh-ung-thu-dai-trang-sigma', 'Ung thư đại tràng sigma (Bệnh viện Tâm Anh)', 'tamanh', 'https://tamanhhospital.vn/ung-thu-dai-trang-sigma/', 'vi'),
    _s('Dn', 'dartmouth-etymology-abdominal-viscera', 'Etymology of abdominal visceral terms (Dartmouth)', 'dartmouth',
       'https://humananatomy.host.dartmouth.edu/BHA/public_html/resources/etymology/Abdominal_viscera.htm'),
    _s('Eg', 'ecampusontario-polyglot-anatomy', 'A polyglot guide to human anatomy (Greek and Latin Roots II, eCampusOntario)', 'ecampusontario',
       'https://ecampusontario.pressbooks.pub/greeklatinroots2/chapter/%C2%A7140-a-polyglot-guide-to-human-anatomy/', licence='CC BY 4.0'),
    _s('Mc', 'merriam-webster-cardia', 'Cardia (Merriam-Webster)', 'merriam-webster', 'https://merriam-webster.com/dictionary/-cardia'),
    _s('Pd', 'radiopaedia-porta-hepatis-mnemonic', 'Order of structures in the porta hepatis, mnemonic (Radiopaedia)', 'radiopaedia',
       'https://radiopaedia.org/articles/order-of-structures-in-the-porta-hepatis-mnemonic'),
    _s('Aq', 'anatomyapp-spleen', 'Spleen (anatomy.app)', 'anatomy.app', 'https://anatomy.app/article/spleen'),
    _s('Ws', 'wp-sigmoid-colon', 'Sigmoid colon (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Sigmoid_colon', licence='CC BY-SA 4.0'),
    ('Wm', 'wp-anatomy-mnemonics'), ('Km', 'kh-mnemonics'),      # (in the app already)
]
KEY = {k: (r if isinstance(r, str) else r['id']) for k, r in _ROWS}
SOURCES = [r for _, r in _ROWS if not isinstance(r, str)]


def ids(short):
    """'V Yb' -> the two source ids"""
    return [KEY[k] for k in short.split()]


def F(vi, en, v='', e='', depth='core'):
    """One fact: the Vietnamese sentence and the English one, `v` the Vietnamese sources, `e` the English ones (the short
    names above). None for a language whose books do not teach it: the fact, its line and its question then belong to the
    other language alone."""
    return (vi, en, (ids(v) if vi else []) + (ids(e) if en else []), depth)
