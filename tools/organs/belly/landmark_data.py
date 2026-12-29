"""Landmarks of the belly's organs: their names, what their cards say and the rule that finds each one (landmarks.py).

What is marked: every place the VTT lecture names on these organs or labels in its figures (chapter IX, p. 222-280) under
the lecture's own name, its other names and the Y Hà Nội lessons' as "còn gọi"; the English names are those of Terminologia
Anatomica and the English books. The places are the same in both languages, the sentences are not: each language has its
own, after its own books (refs.py). Core = a heading of its own or a label in the figures; all = named in passing.
What lies inside an organ (folds, papillae, valves, columns, the liver's segments) is marked in the cut views.

L(the card's id without "organ.", its part or parts, Vietnamese, [còn gọi], English, [other English names], Latin (TA98) or
None, depth, the facts: what it is first; zone=True for a whole side (a wash under the other marks), contains=what lies in
it). Several parts: one card whose place runs over all of them. The rule has the name of the card."""
from refs import F
from pieces import PIECES

MEMBER_OF = {p[0]: p[1] for p in PIECES}
ROWS, LINES = {'abdomen': [], 'pelvis': []}, {}


def L(name, parts, vi, also, en, also_en, latin, depth, *facts, **opt):
    cid, parts = 'organ.' + name, tuple('organ.' + p for p in parts.split())
    place = {MEMBER_OF[p].split('_')[0] for p in parts}
    assert len(place) == 1 and cid not in LINES, cid
    if 'contains' in opt:
        opt['contains'] = ['organ.' + c for c in opt['contains'].split()]
    ROWS[place.pop()].append((cid, parts if len(parts) > 1 else parts[0], vi, also, en, also_en, latin, depth, name, opt))
    LINES[cid] = list(facts)


# ================================================================================================ the peritoneum
L('parietal_peritoneum.right_paracolic_gutter', 'parietal_peritoneum', 'hành lang kết tràng phải', ['rãnh cạnh đại tràng phải'],
  'right paracolic gutter', [], 'Sulcus paracolicus', 'core',
  F('Hành lang kết tràng phải là rãnh của ổ phúc mạc nằm giữa kết tràng lên và thành bụng bên.',
    'The right paracolic gutter is the groove between the ascending colon and the lateral abdominal wall.', 'V Yb', 'T:colon S:lab'),
  F(None, 'Fluid from an inflamed or infected organ can spread along it to other parts of the abdomen.', '', 'T:colon S:lab'))
L('parietal_peritoneum.left_paracolic_gutter', 'parietal_peritoneum', 'hành lang kết tràng trái', ['rãnh cạnh đại tràng trái'],
  'left paracolic gutter', [], 'Sulcus paracolicus', 'core',
  F('Hành lang kết tràng trái là rãnh của ổ phúc mạc nằm giữa kết tràng xuống và thành bụng bên.',
    'The left paracolic gutter is the groove between the descending colon and the lateral abdominal wall.', 'V Yb', 'T:colon S:lab'))
L('lesser_omentum.hepatogastric_ligament', 'lesser_omentum', 'dây chằng gan vị', [], 'hepatogastric ligament', [], 'Ligamentum hepatogastricum', 'core',
  F('Dây chằng gan vị là phần của mạc nối nhỏ nối gan với bờ cong vị nhỏ của dạ dày.',
    'The hepatogastric ligament is the broad, thin part of the lesser omentum between the liver and the lesser curvature of the stomach.', 'V Yb', 'T:peritoneum S:lab D28'))
L('lesser_omentum.hepatoduodenal_ligament', 'lesser_omentum', 'dây chằng gan tá tràng', [], 'hepatoduodenal ligament', [], 'Ligamentum hepatoduodenale', 'core',
  F('Dây chằng gan tá tràng là phần bên phải của mạc nối nhỏ, nối gan với phần trên của tá tràng.',
    'The hepatoduodenal ligament is the thick right part of the lesser omentum between the liver and the first part of the duodenum.', 'V Yb Yg', 'T:peritoneum S:lab D28'),
  F('Cuống gan đi trong dây chằng này, gồm tĩnh mạch cửa ở sau, động mạch gan riêng ở phía trước bên trái và ống mật chủ ở phía trước bên phải.',
    'It contains the portal triad: the hepatic portal vein, the hepatic artery proper and the bile duct.', 'V Yg', 'T:liver T:peritoneum D28 S:lab'))
L('lesser_omentum.free_border', 'lesser_omentum', 'bờ tự do của mạc nối nhỏ', ['bờ phải của mạc nối nhỏ'], 'free border of the lesser omentum', ['free edge of the lesser omentum'], None, 'core',
  F('Bờ tự do là bờ phải của mạc nối nhỏ, nơi hai lá của mạc này liên tiếp với nhau; bờ này nằm trước lỗ mạc nối.',
    'The free border is the right edge of the lesser omentum; behind it lies the omental foramen, the entrance to the omental bursa.', 'V Yb', 'T:cavity G:abdomen S:lab'))
L('greater_omentum.gastrocolic_ligament', 'greater_omentum', 'dây chằng vị kết tràng', ['dây chằng vị đại tràng'], 'gastrocolic ligament', [], 'Ligamentum gastrocolicum', 'core',
  F('Dây chằng vị kết tràng là phần của mạc nối lớn đi từ bờ cong vị lớn tới kết tràng ngang rồi rủ xuống trước các quai ruột non.',
    'The gastrocolic ligament is the part of the greater omentum that joins the greater curvature of the stomach to the transverse colon and hangs down in front of the small intestine.',
    'V Yb', 'S:lab U:bowel G:abdomen'))
L('greater_omentum.gastrosplenic_ligament', 'greater_omentum', 'dây chằng vị lách', ['mạc nối vị lách'], 'gastrosplenic ligament', ['gastrolienal ligament'], 'Ligamentum gastrosplenicum', 'core',
  F('Dây chằng vị lách là phần của mạc nối lớn nối bờ cong vị lớn với lách.',
    'The gastrosplenic ligament is the part of the greater omentum between the greater curvature of the stomach and the hilum of the spleen.', 'V Yb Vl', 'T:spleen G:spleen D28'),
  F(None, 'It contains the short gastric vessels.', '', 'G:spleen D28 Rs'))
L('greater_omentum.gastrophrenic_ligament', 'greater_omentum', 'dây chằng vị hoành', ['mạc treo vị hoành'], 'gastrophrenic ligament', [], 'Ligamentum gastrophrenicum', 'all',
  F('Dây chằng vị hoành là phần của mạc nối lớn nối đáy vị với cơ hoành.',
    'The gastrophrenic ligament is the part of the greater omentum between the fundus of the stomach and the diaphragm.', 'V Yb', 'G:stomach U:lecture'))
L('transverse_mesocolon.root', 'transverse_mesocolon', 'rễ mạc treo kết tràng ngang', ['rễ mạc treo đại tràng ngang'], 'root of the transverse mesocolon', [], None, 'core',
  F('Rễ mạc treo kết tràng ngang bám vào mặt trước đầu tụy rồi chạy sang trái dọc theo thân tụy.',
    'The root of the transverse mesocolon runs across the front of the head of the pancreas and along the anterior border of its body.', 'V Yb', 'G:pancreas D28 T:pancreas'))
L('mesentery.root', 'mesentery', 'rễ mạc treo ruột non', ['rễ mạc treo tiểu tràng'], 'root of the mesentery', [], 'Radix mesenterii', 'core',
  F('Rễ mạc treo ruột non bám vào thành bụng sau theo một đường chếch từ góc tá hỗng tràng xuống góc hồi manh tràng, ở trước khớp cùng – chậu phải.',
    'The root of the mesentery is its line of attachment to the posterior abdominal wall; it runs obliquely from the duodenojejunal flexure to the right sacro-iliac joint.',
    'V Yd', 'D27 Em Rm G:abdomen'),
  F('Rễ này bắt chéo phần ngang của tá tràng, động mạch chủ bụng, tĩnh mạch chủ dưới, niệu quản phải và cơ thắt lưng lớn phải.',
    'It crosses the horizontal part of the duodenum, the aorta, the inferior vena cava, the right ureter and the right psoas major.', 'V Yd', 'Em Rm G:small'))
L('mesentery.intestinal_border', 'mesentery', 'bờ ruột của mạc treo', ['bờ mạc treo'], 'intestinal border of the mesentery', [], None, 'core',
  F('Bờ ruột là bờ của mạc treo bám vào hỗng tràng và hồi tràng; tại đây hai lá phúc mạc tách ra để bọc lấy ruột.',
    'The intestinal border is the edge of the mesentery that is attached to the jejunum and the ileum; there its two layers part to enclose the bowel.', 'V Yd', 'G:abdomen D'))

# ================================================================================================ the stomach
L('stomach.anterior_wall', 'stomach', 'thành trước của dạ dày', ['mặt trước của dạ dày'], 'anterior surface of the stomach', ['anterior wall of the stomach'], 'Paries anterior', 'core',
  F('Thành trước của dạ dày liên quan ở trên với cơ hoành và thùy trái của gan, ở dưới với thành bụng trước.',
    'The anterior surface of the stomach faces the diaphragm, the left lobe of the liver and the anterior abdominal wall.', 'V Yd', 'G:stomach T:stomach'), zone=True)
L('stomach.posterior_wall', 'stomach', 'thành sau của dạ dày', ['mặt sau của dạ dày'], 'posterior surface of the stomach', ['posterior wall of the stomach'], 'Paries posterior', 'core',
  F('Thành sau của dạ dày liên quan qua túi mạc nối với tụy, thận trái, tuyến thượng thận trái và mạc treo kết tràng ngang.',
    'The posterior surface of the stomach rests on the stomach bed, which includes the diaphragm, the spleen, the left kidney and suprarenal gland, the pancreas and the transverse mesocolon.',
    'V Yd', 'G:stomach T:stomach D27'), zone=True)
L('stomach.lesser_curvature', 'stomach', 'bờ cong vị nhỏ', ['bờ cong vị bé', 'bờ cong nhỏ', 'bờ cong bé'], 'lesser curvature of the stomach', [], 'Curvatura minor', 'core',
  F('Bờ cong vị nhỏ là bờ phải của dạ dày, đi từ tâm vị tới môn vị; mạc nối nhỏ bám vào bờ này.',
    'The lesser curvature is the short, concave right border of the stomach; the hepatogastric ligament is attached to it.', 'V Yd', 'G:stomach T:stomach D27'))
L('stomach.greater_curvature', 'stomach', 'bờ cong vị lớn', ['bờ cong lớn'], 'greater curvature of the stomach', [], 'Curvatura major', 'core',
  F('Bờ cong vị lớn đi vòng quanh đáy vị, xuống dưới rồi sang phải tới môn vị; mạc nối lớn bám vào bờ này.',
    'The greater curvature is the long, convex left border of the stomach; it arches over the fundus, and the greater omentum hangs from it.', 'V Yd Yb', 'G:stomach T:stomach D27'))
L('stomach.cardia', 'stomach', 'tâm vị', ['phần tâm vị'], 'cardia of the stomach', ['cardia'], 'Cardia', 'core',
  F('Tâm vị là vùng của dạ dày vây quanh lỗ tâm vị.', 'The cardia is the part of the stomach that surrounds the cardiac orifice.', 'V Yd', 'T:stomach D27 O:stomach'))
L('stomach.cardiac_orifice', 'stomach oesophagus_abdominal', 'lỗ tâm vị', [], 'cardiac orifice of the stomach', ['cardial orifice'], 'Ostium cardiacum', 'core',
  F('Lỗ tâm vị là chỗ thực quản thông với dạ dày, nằm ở bên trái đường giữa, sau sụn sườn VII trái.',
    'The cardiac orifice is the opening through which the oesophagus leads into the stomach.', 'V Yd', 'G:stomach T:stomach O:stomach'))
L('stomach.cardiac_notch', 'stomach', 'khuyết tâm vị', [], 'cardiac notch of the stomach', ['cardial notch', 'angle of His'], 'Incisura cardiaca', 'core',
  F('Khuyết tâm vị là góc nhọn nằm giữa bờ trái của thực quản và đáy vị.',
    'The cardiac notch is the acute angle between the left border of the oesophagus and the fundus of the stomach.', 'V Yd', 'G:stomach D27'))
L('stomach.fundus', 'stomach', 'đáy vị', ['phình vị'], 'fundus of the stomach', [], 'Fundus gastricus', 'core',
  F('Đáy vị là phần cao nhất của dạ dày, nằm ở trên và bên trái lỗ tâm vị; phần này lên tới mức khoang gian sườn V trái.',
    'The fundus is the rounded part of the stomach above the level of the cardiac orifice, under the left dome of the diaphragm.', 'V Yd', 'T:stomach D27 O:stomach'))
L('stomach.body', 'stomach', 'thân vị', [], 'body of the stomach', [], 'Corpus gastricum', 'core',
  F('Thân vị nằm dưới đáy vị, từ mặt phẳng ngang qua lỗ tâm vị tới mặt phẳng chếch qua khuyết góc.',
    'The body is the large central part of the stomach, between the fundus and the pyloric part.', 'V Yd', 'T:stomach O:stomach D27'))
L('stomach.angular_notch', 'stomach', 'khuyết góc', [], 'angular notch of the stomach', ['angular incisure', 'incisura angularis'], 'Incisura angularis', 'core',
  F('Khuyết góc là chỗ gấp của bờ cong vị nhỏ, đánh dấu ranh giới giữa thân vị và phần môn vị.',
    'The angular notch is the lowest point of the lesser curvature; it marks the junction of the body with the pyloric part.', 'V Yd', 'T:stomach D27 G:stomach'))
L('stomach.pyloric_part', 'stomach', 'phần môn vị', [], 'pyloric part of the stomach', [], 'Pars pylorica', 'core',
  F('Phần môn vị nối tiếp thân vị, nằm ngang và gồm hang môn vị rồi đến ống môn vị.',
    'The pyloric part leads from the body of the stomach to the duodenum; it consists of the pyloric antrum followed by the pyloric canal.', 'V Yd', 'T:stomach D27 O:stomach'),
  zone=True, contains='stomach.pyloric_antrum stomach.pyloric_canal stomach.pylorus')
L('stomach.pyloric_antrum', 'stomach', 'hang môn vị', ['hang vị'], 'pyloric antrum', [], 'Antrum pyloricum', 'core',
  F('Hang môn vị là đoạn đầu phình to của phần môn vị, tiếp nối với thân vị.',
    'The pyloric antrum is the wider beginning of the pyloric part and connects it with the body of the stomach.', 'V Yd', 'O:stomach D27 T:stomach'))
L('stomach.pyloric_canal', 'stomach', 'ống môn vị', [], 'pyloric canal', [], 'Canalis pyloricus', 'core',
  F('Ống môn vị là đoạn thu hẹp nối hang môn vị với môn vị.', 'The pyloric canal is the narrow passage from the pyloric antrum to the pylorus.', 'V Yd', 'O:stomach D27 T:stomach'))
L('stomach.pylorus', 'stomach', 'môn vị', [], 'pylorus', [], 'Pylorus', 'core',
  F('Môn vị là chỗ dạ dày thông với tá tràng, nằm ở bên phải đốt sống thắt lưng I; tại đây lớp cơ vòng dày lên thành cơ thắt môn vị.',
    'The pylorus is the outlet of the stomach, at the level of the first lumbar vertebra; its sphincter controls the passage of chyme into the duodenum.', 'V Yd', 'T:stomach U:surface G:stomach'))

# ================================================================================================ the small intestine
L('duodenum.duodenojejunal_flexure', 'duodenum jejunum', 'góc tá hỗng tràng', [], 'duodenojejunal flexure', [], 'Flexura duodenojejunalis', 'core',
  F('Góc tá hỗng tràng là chỗ tá tràng gập lại để tiếp nối với hỗng tràng, nằm ở bên trái đốt sống thắt lưng II.',
    'The duodenojejunal flexure is the sharp forward bend at which the duodenum becomes the jejunum, on the left side of the aorta.', 'V Yd', 'D27 G:small T:small'),
  F(None, 'The suspensory muscle of the duodenum holds it to the diaphragm.', '', 'G:small T:small Kd'))
L('ileum.ileocaecal_junction', 'ileum caecum', 'góc hồi manh tràng', [], 'ileocaecal junction', ['ileocecal junction'], None, 'core',
  F('Góc hồi manh tràng là chỗ hồi tràng đổ vào ruột già, giữa manh tràng ở dưới và kết tràng lên ở trên.',
    'The ileocaecal junction is where the ileum opens into the large intestine, between the caecum and the ascending colon.', 'V Yr', 'T:caecum D27 O:bowel'),
  F(None, 'The ileocaecal valve at this point limits the backflow of contents into the ileum.', '', 'T:small O:bowel'))
L('duodenum.superior_part', 'duodenum', 'phần trên của tá tràng', ['khúc ngang trên', 'khúc I của tá tràng'], 'superior part of the duodenum', ['first part of the duodenum'], 'Pars superior', 'core',
  F('Phần trên của tá tràng tiếp theo môn vị, chạy chếch lên trên, ra sau và sang phải ở ngay dưới gan.',
    'The superior part of the duodenum runs from the pylorus to the right and backwards, below the liver and the gallbladder.', 'V Yd', 'D27 G:small'),
  contains='duodenum.cap')
L('duodenum.cap', 'duodenum', 'hành tá tràng', ['bóng tá tràng'], 'duodenal cap', ['duodenal bulb', 'ampulla of the duodenum'], 'Ampulla', 'core',
  F('Hành tá tràng là đoạn đầu phình to của phần trên; đoạn này di động giữa mạc nối nhỏ và mạc nối lớn.',
    'The duodenal cap is the beginning of the superior part, next to the pylorus; unlike the rest of the duodenum it is mobile, because peritoneum covers it in front and behind.', 'V Yd', 'D27 T:small'))
L('duodenum.descending_part', 'duodenum', 'phần xuống của tá tràng', ['khúc xuống', 'khúc II của tá tràng'], 'descending part of the duodenum', ['second part of the duodenum'], 'Pars descendens', 'core',
  F('Phần xuống của tá tràng chạy thẳng xuống ở bên phải đầu tụy, trước thận phải.',
    'The descending part of the duodenum runs down along the head of the pancreas, in front of the right kidney and its vessels.', 'V Yd', 'T:small D27 G:small'),
  F('Ống mật chủ và ống tụy chính đổ vào phần này ở nhú tá lớn.', 'The bile duct and the pancreatic duct open into it at the major duodenal papilla.', 'V Yd', 'T:small D27 G:small'))
L('duodenum.horizontal_part', 'duodenum', 'phần ngang của tá tràng', ['khúc ngang dưới', 'khúc III của tá tràng'], 'horizontal part of the duodenum', ['inferior part of the duodenum', 'third part of the duodenum'],
  'Pars horizontalis', 'core',
  F('Phần ngang của tá tràng chạy từ phải sang trái ở dưới đầu tụy, trước tĩnh mạch chủ dưới và động mạch chủ bụng.',
    'The horizontal part of the duodenum runs to the left below the head of the pancreas, across the inferior vena cava and the aorta.', 'V Yd', 'T:small D27 G:small'),
  F('Các mạch mạc treo tràng trên bắt chéo phía trước phần này.', 'The superior mesenteric vessels pass in front of it.', 'V Yd', 'T:small D27 G:small'))
L('duodenum.ascending_part', 'duodenum', 'phần lên của tá tràng', ['khúc lên', 'khúc IV của tá tràng'], 'ascending part of the duodenum', ['fourth part of the duodenum'], 'Pars ascendens', 'core',
  F('Phần lên của tá tràng chạy lên dọc bên trái động mạch chủ bụng tới góc tá hỗng tràng.',
    'The ascending part of the duodenum climbs on the left of the aorta to the duodenojejunal flexure.', 'V Yd', 'D27 G:small Kd'))
L('duodenum.superior_flexure', 'duodenum', 'góc tá tràng trên', ['gối tá tràng trên'], 'superior duodenal flexure', [], 'Flexura duodeni superior', 'all',
  F('Góc tá tràng trên là chỗ gập góc giữa phần trên và phần xuống của tá tràng.',
    'The superior duodenal flexure is the bend between the superior and the descending part of the duodenum.', 'V Yd', 'Kd Is'))
L('duodenum.inferior_flexure', 'duodenum', 'góc tá tràng dưới', ['gối tá tràng dưới'], 'inferior duodenal flexure', [], 'Flexura duodeni inferior', 'all',
  F('Góc tá tràng dưới là chỗ gập góc giữa phần xuống và phần ngang của tá tràng.',
    'The inferior duodenal flexure is the bend between the descending and the horizontal part of the duodenum.', 'V Yd', 'Kd If'))

# ================================================================================================ the large intestine
L('colon.taeniae', 'caecum ascending_colon transverse_colon descending_colon', 'dải cơ dọc của ruột già', ['dải sán đại tràng'], 'taeniae coli', ['teniae coli', 'taenia coli', 'tenia coli'], 'Taeniae coli', 'core',
  F('Các dải cơ dọc do lớp cơ dọc của ruột già tập trung lại tạo nên, chạy dọc theo mặt ngoài của ruột.',
    'The taeniae coli are three bands into which the longitudinal muscle of the colon is gathered.', 'V Yr', 'T:colon D27 O:bowel'),
  F('Ở manh tràng, ba dải cơ dọc gặp nhau tại gốc ruột thừa, nên có thể lần theo các dải này để tìm ruột thừa.',
    'They converge on the base of the appendix.', 'V Yr', 'D27 Ra'))
L('colon.haustra', 'caecum ascending_colon transverse_colon descending_colon', 'túi phình kết tràng', ['bướu đại tràng'], 'haustra of the colon', ['haustra coli', 'sacculations of the colon'], 'Haustra coli', 'core',
  F('Túi phình kết tràng là những chỗ thành ruột phồng ra giữa các dải cơ dọc, cách nhau bởi những chỗ thắt ngang.',
    'The haustra are the pouches of the wall of the colon; the taeniae, which are shorter than the bowel, gather the wall into them.', 'V Yr', 'T:colon O:bowel D27'))
L('colon.omental_appendices', 'ascending_colon transverse_colon descending_colon', 'túi thừa mạc nối', ['bờm mỡ', 'mẩu phụ mạc nối'], 'omental appendices', ['epiploic appendices', 'appendices epiploicae'],
  'Appendices omentales', 'core',
  F('Túi thừa mạc nối là những túi phúc mạc nhỏ chứa mỡ, bám ở mặt ngoài của kết tràng.',
    'The omental appendices are small pouches of peritoneum filled with fat on the outer surface of the colon.', 'V Yr', 'T:colon D27 O:bowel'))
L('colon.right_flexure', 'ascending_colon transverse_colon', 'góc kết tràng phải', ['góc gan', 'góc đại tràng phải', 'kết tràng góc gan'], 'right colic flexure', ['hepatic flexure'], 'Flexura coli dextra', 'core',
  F('Góc kết tràng phải là chỗ kết tràng lên gập sang trái để tiếp nối với kết tràng ngang, nằm dưới thùy phải của gan.',
    'The right colic flexure is the bend between the ascending and the transverse colon, below the right lobe of the liver.', 'V Yr', 'T:colon G:large D27'))
L('colon.left_flexure', 'transverse_colon descending_colon', 'góc kết tràng trái', ['góc lách', 'góc đại tràng trái', 'kết tràng góc lách'], 'left colic flexure', ['splenic flexure'], 'Flexura coli sinistra', 'core',
  F('Góc kết tràng trái là chỗ kết tràng ngang gập xuống dưới để tiếp nối với kết tràng xuống, nằm dưới lách.',
    'The left colic flexure is the bend between the transverse and the descending colon, below the spleen; it lies higher than the right one and is more acute.', 'V Yr', 'G:large D27'),
  F('Dây chằng hoành kết tràng cố định góc này vào cơ hoành.', 'The phrenicocolic ligament attaches it to the diaphragm.', 'V Yr', 'T:colon G:large D27'))
L('appendix.base', 'appendix', 'gốc ruột thừa', [], 'base of the appendix', [], None, 'core',
  F('Gốc ruột thừa bám vào mặt sau trong của manh tràng, ở dưới góc hồi manh tràng, nơi ba dải cơ dọc gặp nhau.',
    'The base of the appendix arises from the posteromedial wall of the caecum, where the three taeniae coli meet.', 'V Yr', 'D27 Ap T:appendix'))
L('appendix.tip', 'appendix', 'đầu ruột thừa', ['đỉnh ruột thừa'], 'tip of the appendix', [], None, 'core',
  F('Đầu ruột thừa là đầu tịt của ruột thừa; vị trí của đầu này thay đổi, chẳng hạn ở sau manh tràng hoặc trong chậu hông.',
    'The tip is the free, blind end of the appendix; it may lie behind the caecum, over the pelvic brim or in other positions.', 'V Yr', 'T:appendix G:large'))
L('appendix.mesoappendix', 'appendix', 'mạc treo ruột thừa', [], 'mesoappendix', ['mesentery of the appendix'], 'Mesoappendix', 'core',
  F('Mạc treo ruột thừa là nếp phúc mạc hình tam giác nối ruột thừa với phần dưới của mạc treo ruột non; động mạch ruột thừa đi trong nếp này.',
    'The mesoappendix is the small fold of peritoneum that suspends the appendix from the terminal ileum and carries the appendicular artery.', 'V Yr Yb', 'T:appendix D27 G:abdomen'))

# ================================================================================================ the pancreas
L('pancreas.head', 'pancreas', 'đầu tụy', [], 'head of the pancreas', [], 'Caput pancreatis', 'core',
  F('Đầu tụy dẹt theo chiều trước sau và nằm trong vòng cung của tá tràng.', 'The head is the widest part of the pancreas; it lies in the curve of the duodenum.', 'V Yd', 'T:pancreas G:pancreas D28'))
L('pancreas.uncinate_process', 'pancreas', 'mỏm móc', ['tiểu tụy'], 'uncinate process of the pancreas', [], 'Processus uncinatus', 'core',
  F('Mỏm móc tách ra từ phần dưới của đầu tụy và ôm phía sau các mạch mạc treo tràng trên.',
    'The uncinate process is a hook-like projection from the lower part of the head; it extends to the left behind the superior mesenteric vessels.', 'V Yd', 'T:pancreas D28 G:pancreas'))
L('pancreas.notch', 'pancreas', 'khuyết tụy', [], 'pancreatic notch', [], 'Incisura pancreatis', 'core',
  F('Khuyết tụy nằm giữa đầu tụy và thân tụy, là chỗ các mạch mạc treo tràng trên ấn vào tụy.',
    'The pancreatic notch separates the uncinate process from the neck of the pancreas.', 'V Yd', 'In G:pancreas'))
L('pancreas.neck', 'pancreas', 'cổ tụy', ['eo tụy'], 'neck of the pancreas', [], 'Collum pancreatis', 'core',
  F('Cổ tụy là chỗ hơi thắt lại giữa đầu tụy và thân tụy; tĩnh mạch cửa bắt đầu ở sau cổ tụy.',
    'The neck is the short part between the head and the body; behind it the superior mesenteric and the splenic vein unite to form the hepatic portal vein.', 'V Yd Yg', 'T:pancreas G:pancreas D28'))
L('pancreas.body', 'pancreas', 'thân tụy', [], 'body of the pancreas', [], 'Corpus pancreatis', 'core',
  F('Thân tụy chạy chếch lên trên và sang trái ở sau dạ dày; thân tụy có ba mặt (trước, sau, dưới) và ba bờ (trên, dưới, trước).',
    'The body runs to the left behind the stomach; it has an anterior, a posterior and an inferior surface.', 'V Yd', 'T:pancreas D28 G:pancreas'),
  contains='pancreas.anterior_surface pancreas.posterior_surface pancreas.inferior_surface pancreas.superior_border pancreas.anterior_border pancreas.inferior_border pancreas.omental_tuber', zone=True)
L('pancreas.tail', 'pancreas', 'đuôi tụy', [], 'tail of the pancreas', [], 'Cauda pancreatis', 'core',
  F('Đuôi tụy là đầu trái của tụy; phần này di động và cùng các mạch lách đi tới rốn lách.',
    'The tail is the narrow left end of the pancreas; it lies in the splenorenal ligament and reaches towards the hilum of the spleen.', 'V Yd', 'T:pancreas G:pancreas D28'))
L('pancreas.anterior_surface', 'pancreas', 'mặt trước của thân tụy', [], 'anterior surface of the body of the pancreas', ['anterosuperior surface of the pancreas'], 'Facies anterosuperior', 'all',
  F('Mặt trước của thân tụy được phúc mạc phủ; túi mạc nối ngăn cách mặt này với dạ dày.',
    'The anterior surface of the body faces the stomach, with the omental bursa between them.', 'V Yd', 'G:pancreas T:pancreas'))
L('pancreas.posterior_surface', 'pancreas', 'mặt sau của thân tụy', [], 'posterior surface of the body of the pancreas', [], 'Facies posterior', 'all',
  F('Mặt sau của thân tụy dính vào thành bụng sau.', 'The posterior surface of the body has no peritoneal covering; the splenic vein runs along it.', 'V Yd', 'G:pancreas D28'))
L('pancreas.inferior_surface', 'pancreas', 'mặt dưới của thân tụy', ['mặt trước dưới của thân tụy'], 'inferior surface of the body of the pancreas', ['antero-inferior surface of the pancreas'],
  'Facies anteroinferior', 'all',
  F('Mặt dưới của thân tụy hẹp, nằm giữa bờ trước và bờ dưới.', 'The inferior surface of the body is narrow and faces downwards, below the attachment of the transverse mesocolon.', 'V Yd', 'G:pancreas D28'))
L('pancreas.superior_border', 'pancreas', 'bờ trên của thân tụy', [], 'superior border of the body of the pancreas', [], 'Margo superior', 'all',
  F('Động mạch lách chạy dọc theo bờ trên của thân tụy.', 'The splenic artery runs to the left along the superior border of the body.', 'V Yd', 'T:pancreas D28 G:pancreas'))
L('pancreas.anterior_border', 'pancreas', 'bờ trước của thân tụy', [], 'anterior border of the body of the pancreas', [], 'Margo anterior', 'all',
  F('Bờ trước ngăn cách mặt trước với mặt dưới của thân tụy.', 'The transverse mesocolon is attached along the anterior border of the body.', 'V Yd', 'G:pancreas D28'))
L('pancreas.inferior_border', 'pancreas', 'bờ dưới của thân tụy', [], 'inferior border of the body of the pancreas', [], 'Margo inferior', 'all',
  F('Bờ dưới ngăn cách mặt sau với mặt dưới của thân tụy.', 'The inferior border separates the posterior from the inferior surface of the body.', 'V Yd', 'G:pancreas D28'))
L('pancreas.omental_tuber', 'pancreas', 'củ mạc nối của tụy', ['củ mạc nối'], 'omental tuber of the pancreas', ['omental eminence of the pancreas', 'tuber omentale'], 'Tuber omentale', 'all',
  F('Củ mạc nối là chỗ nhô lên ở đầu phải bờ trên của thân tụy, nằm phía sau mạc nối nhỏ.',
    'The omental tuber is a prominence of the body next to the neck; it touches the back of the lesser omentum.', 'V Yd', 'Io G:pancreas'))

# ================================================================================================ the spleen
L('spleen.diaphragmatic_surface', 'spleen', 'mặt hoành của lách', ['mặt ngoài của lách'], 'diaphragmatic surface of the spleen', [], 'Facies diaphragmatica', 'core',
  F('Mặt hoành của lách lồi, hướng ra ngoài và áp vào vòm hoành.',
    'The diaphragmatic surface is smooth and convex; the diaphragm separates it from the ninth to eleventh left ribs.', 'V Vl Lc', 'G:spleen Ks D28'), zone=True)
L('spleen.gastric_surface', 'spleen', 'mặt dạ dày của lách', ['mặt trước trong của lách'], 'gastric surface of the spleen', ['gastric impression of the spleen'], 'Facies gastrica', 'core',
  F('Mặt dạ dày của lách lõm, áp vào dạ dày và có rốn lách.', 'The gastric surface is concave and lies against the back of the stomach.', 'V Vl Lc', 'G:spleen Sp Ks'),
  contains='spleen.hilum')
L('spleen.renal_surface', 'spleen', 'mặt thận của lách', ['mặt sau trong của lách'], 'renal surface of the spleen', ['renal impression of the spleen'], 'Facies renalis', 'core',
  F('Mặt thận của lách lõm, áp vào thận trái và tuyến thượng thận trái.', 'The renal surface lies against the left kidney.', 'V Vl Lc', 'G:spleen Ks Rs'))
L('spleen.colic_surface', 'spleen', 'mặt kết tràng của lách', ['đáy lách', 'mặt đại tràng của lách'], 'colic surface of the spleen', ['colic impression of the spleen'], 'Facies colica', 'core',
  F('Mặt kết tràng của lách nằm trên góc kết tràng trái và dây chằng hoành kết tràng.', 'The colic surface rests on the left colic flexure.', 'V Vl Lc', 'G:spleen Ks Rs'))
L('spleen.hilum', 'spleen', 'rốn lách', [], 'hilum of the spleen', ['splenic hilum'], 'Hilum splenicum', 'core',
  F('Rốn lách là nơi các mạch và thần kinh của lách đi vào và đi ra.', 'The hilum is the cleft on the visceral surface through which the splenic vessels and nerves enter and leave.', 'V Vl Lc', 'G:spleen D28 Es'))
L('spleen.superior_border', 'spleen', 'bờ trên của lách', ['bờ trước của lách'], 'superior border of the spleen', [], 'Margo superior', 'core',
  F('Bờ trên của lách cong lồi ra trước, sắc và có nhiều khía.',
    'The superior border is sharp and notched; its notches can be felt when the spleen is enlarged.', 'V Lc', 'T:spleen G:spleen D28'))
L('spleen.inferior_border', 'spleen', 'bờ dưới của lách', ['bờ sau của lách'], 'inferior border of the spleen', [], 'Margo inferior', 'core',
  F('Bờ dưới của lách thẳng, nằm giữa mặt hoành và mặt thận.', 'The inferior border separates the diaphragmatic from the renal surface.', 'V Lc', 'G:spleen Ks'))
L('spleen.anterior_end', 'spleen', 'đầu trước của lách', [], 'anterior extremity of the spleen', ['anterior end of the spleen'], 'Extremitas anterior', 'core',
  F('Đầu trước của lách rộng, hướng xuống dưới và ra trước.', 'The anterior extremity is the broad lower end of the spleen, near the left colic flexure.', 'V Lc', 'G:spleen D28 Rs'))
L('spleen.posterior_end', 'spleen', 'đầu sau của lách', ['đỉnh lách'], 'posterior extremity of the spleen', ['posterior end of the spleen'], 'Extremitas posterior', 'core',
  F('Đầu sau của lách hướng lên trên và ra sau, chen vào giữa dạ dày và cơ hoành.', 'The posterior extremity is the upper end of the spleen, directed towards the vertebral column.', 'V Lc', 'G:spleen An'))

# ================================================================================================ the liver
L('liver.diaphragmatic_surface', 'liver', 'mặt hoành của gan', ['mặt trên của gan'], 'diaphragmatic surface of the liver', [], 'Facies diaphragmatica', 'core',
  F('Mặt hoành của gan lồi, trơn láng và áp sát vào cơ hoành; mặt này gồm bốn phần: trên, trước, phải và sau.',
    'The diaphragmatic surface is smooth and convex and fits beneath the diaphragm.', 'V Yg', 'T:liver D28 Kl'),
  zone=True, contains='liver.superior_part liver.anterior_part liver.right_part liver.posterior_part liver.cardiac_impression liver.bare_area liver.groove_vena_cava liver.fissure_ligamentum_venosum '
                      'liver.suprarenal_impression')
L('liver.superior_part', 'liver', 'phần trên mặt hoành của gan', [], 'superior part of the diaphragmatic surface of the liver', [], 'Pars superior', 'all',
  F('Phần trên của mặt hoành nằm dưới vòm hoành và có ấn tim.', 'The superior part of the diaphragmatic surface lies under the domes of the diaphragm and bears the cardiac impression.', 'V Yg', 'G:liver Ta'))
L('liver.anterior_part', 'liver', 'phần trước mặt hoành của gan', [], 'anterior part of the diaphragmatic surface of the liver', [], 'Pars anterior', 'all',
  F('Phần trước của mặt hoành tiếp xúc với cơ hoành và thành bụng trước.', 'The anterior part of the diaphragmatic surface faces the diaphragm and the anterior abdominal wall; the falciform ligament is attached to it.',
    'V Yg', 'G:liver T:liver'))
L('liver.right_part', 'liver', 'phần phải mặt hoành của gan', [], 'right part of the diaphragmatic surface of the liver', [], 'Pars dextra', 'all',
  F('Phần phải của mặt hoành áp vào cơ hoành; cơ hoành ngăn cách phần này với phổi phải, màng phổi phải và các xương sườn.',
    'The right part of the diaphragmatic surface belongs to the right lobe; the diaphragm separates it from the lower right ribs.', 'V Yg', 'G:liver Il'))
L('liver.posterior_part', 'liver', 'phần sau mặt hoành của gan', [], 'posterior part of the diaphragmatic surface of the liver', [], 'Pars posterior', 'all',
  F('Phần sau của mặt hoành có vùng trần, rãnh tĩnh mạch chủ dưới và mặt sau của thùy đuôi.',
    'The posterior part of the diaphragmatic surface contains the bare area, which touches the diaphragm directly.', 'V Yg', 'G:liver T:liver'))
L('liver.cardiac_impression', 'liver', 'ấn tim của gan', ['ấn tim'], 'cardiac impression of the liver', [], 'Impressio cardiaca', 'all',
  F('Ấn tim là chỗ lõm ở phần trên mặt hoành của gan, ứng với vị trí của tim trên cơ hoành.',
    'The cardiac impression is a shallow hollow on the superior part of the diaphragmatic surface, below the heart.', 'V Yg', 'G:liver Ta'))
L('liver.visceral_surface', 'liver', 'mặt tạng của gan', ['mặt dưới của gan'], 'visceral surface of the liver', [], 'Facies visceralis', 'core',
  F('Mặt tạng của gan hướng xuống dưới và ra sau, mang vết ấn của các tạng liền kề.',
    'The visceral surface faces downwards, backwards and to the left; the neighbouring organs leave impressions on it.', 'V Yg', 'D28 T:liver Kg'),
  zone=True, contains='liver.quadrate_lobe liver.porta_hepatis liver.gallbladder_fossa liver.fissure_round_ligament liver.gastric_impression liver.renal_impression liver.colic_impression '
                      'liver.duodenal_impression liver.caudate_process liver.papillary_process')
L('liver.inferior_border', 'liver', 'bờ dưới của gan', [], 'inferior border of the liver', [], 'Margo inferior', 'core',
  F('Bờ dưới của gan là bờ sắc ngăn cách mặt hoành với mặt tạng; bờ này chạy dọc theo bờ sườn phải rồi bắt chéo vùng thượng vị.',
    'The inferior border is the sharp edge that separates the diaphragmatic from the visceral surface.', 'V Yg', 'D28 G:liver'))
L('liver.right_lobe', 'liver', 'thùy phải của gan', ['thùy gan phải'], 'right lobe of the liver', [], 'Lobus hepatis dexter', 'core',
  F('Thùy phải của gan nằm ở bên phải dây chằng liềm và, ở mặt tạng, bên phải hố túi mật và rãnh tĩnh mạch chủ dưới.',
    'The right lobe is the largest lobe of the liver; the falciform ligament separates it from the left lobe on the diaphragmatic surface.', 'V Yg', 'G:liver Kl T:liver'), zone=True)
L('liver.left_lobe', 'liver', 'thùy trái của gan', ['thùy gan trái'], 'left lobe of the liver', [], 'Lobus hepatis sinister', 'core',
  F('Thùy trái của gan nằm ở bên trái dây chằng liềm và, ở mặt tạng, bên trái khe dây chằng tròn và khe dây chằng tĩnh mạch.',
    'The left lobe is smaller and flatter than the right lobe.', 'V Yg', 'G:liver Kl'), zone=True)
L('liver.quadrate_lobe', 'liver', 'thùy vuông của gan', ['thùy vuông'], 'quadrate lobe of the liver', [], 'Lobus quadratus', 'core',
  F('Thùy vuông nằm ở mặt tạng, trước cửa gan, giữa hố túi mật và khe dây chằng tròn.',
    'The quadrate lobe lies on the visceral surface in front of the porta hepatis, between the gallbladder and the fissure for the round ligament.', 'V Yg', 'T:liver Kl G:liver'))
L('liver.caudate_lobe', 'liver', 'thùy đuôi của gan', ['thùy đuôi'], 'caudate lobe of the liver', ['Spigelian lobe'], 'Lobus caudatus', 'core',
  F('Thùy đuôi nằm sau cửa gan, giữa rãnh tĩnh mạch chủ dưới và khe dây chằng tĩnh mạch.',
    'The caudate lobe lies behind the porta hepatis, between the inferior vena cava and the fissure for the ligamentum venosum.', 'V Yg', 'T:liver Kl G:liver'),
  contains='liver.caudate_process liver.papillary_process')
L('liver.caudate_process', 'liver', 'mỏm đuôi của gan', ['củ đuôi', 'mỏm đuôi'], 'caudate process of the liver', [], 'Processus caudatus', 'all',
  F('Mỏm đuôi là phần của thùy đuôi nằm ở bên phải, giữa hố túi mật và rãnh tĩnh mạch chủ dưới.',
    'The caudate process is the bridge of liver tissue that connects the caudate lobe with the right lobe.', 'V Yg', 'G:liver Rp Wl'))
L('liver.papillary_process', 'liver', 'củ gai của gan', ['mỏm nhú', 'củ gai'], 'papillary process of the liver', [], 'Processus papillaris', 'all',
  F('Củ gai là phần lồi của thùy đuôi nằm sát cửa gan, ở bên trái mỏm đuôi.',
    'The papillary process is the lower part of the caudate lobe that projects to the left.', 'V Yg', 'Rp Wl'))
L('liver.porta_hepatis', 'liver', 'cửa gan', ['rốn gan', 'rãnh ngang của gan'], 'porta hepatis', ['hilum of the liver'], 'Porta hepatis', 'core',
  F('Cửa gan là khe ngang ở mặt tạng, nơi các thành phần của cuống gan đi vào và đi ra khỏi gan.',
    'The porta hepatis is the transverse fissure between the quadrate and the caudate lobe; the hepatic portal vein, the hepatic arteries, the hepatic ducts, nerves and lymphatics pass through it.',
    'V Yg', 'T:liver Kl G:liver'))
L('liver.gallbladder_fossa', 'liver', 'hố túi mật', ['rãnh túi mật'], 'fossa for the gallbladder', ['gallbladder fossa'], 'Fossa vesicae biliaris', 'core',
  F('Hố túi mật đi từ bờ dưới của gan tới đầu phải của cửa gan và chứa túi mật.', 'The fossa for the gallbladder lies between the quadrate and the right lobe and lodges the gallbladder.',
    'V Yg', 'T:gallbladder G:liver Kl'))
L('liver.fissure_round_ligament', 'liver', 'khe dây chằng tròn', [], 'fissure for the round ligament', ['fissure for the ligamentum teres'], 'Fissura ligamenti teretis', 'core',
  F('Khe dây chằng tròn đi từ bờ dưới của gan tới đầu trái của cửa gan, chứa dây chằng tròn và ngăn cách thùy vuông với thùy trái.',
    'The fissure for the round ligament separates the quadrate lobe from the left lobe and holds the ligament, the remnant of the left umbilical vein.', 'V Yg', 'D28 G:liver T:liver'))
L('liver.fissure_ligamentum_venosum', 'liver', 'khe dây chằng tĩnh mạch', [], 'fissure for the ligamentum venosum', [], 'Fissura ligamenti venosi', 'core',
  F('Khe dây chằng tĩnh mạch ngăn cách thùy đuôi với thùy trái và chứa dây chằng tĩnh mạch, di tích của ống tĩnh mạch thời kỳ phôi thai.',
    'The fissure for the ligamentum venosum separates the caudate lobe from the left lobe; the ligament in it is the remnant of the ductus venosus.', 'V Yg', 'D28 T:liver G:liver'))
L('liver.groove_vena_cava', 'liver', 'rãnh tĩnh mạch chủ dưới', [], 'groove for the inferior vena cava', ['groove for the vena cava'], 'Sulcus venae cavae', 'core',
  F('Rãnh tĩnh mạch chủ dưới nằm ở bên phải thùy đuôi; các tĩnh mạch gan đổ vào tĩnh mạch chủ dưới tại đây.',
    'The inferior vena cava lies in this groove on the back of the liver, and the hepatic veins open into it here.', 'V Yg', 'D28 T:liver G:liver'))
L('liver.bare_area', 'liver', 'vùng trần của gan', ['vùng trần'], 'bare area of the liver', [], 'Area nuda', 'core',
  F('Vùng trần nằm giữa hai lá của dây chằng vành; vùng này không có phúc mạc phủ và dính vào cơ hoành.',
    'The bare area lies between the layers of the coronary ligament; it has no peritoneal covering and touches the diaphragm directly.', 'V Yg', 'T:liver D28 G:liver'))
L('liver.notch_round_ligament', 'liver', 'khuyết dây chằng tròn', [], 'notch for the round ligament', ['notch for the ligamentum teres'], 'Incisura ligamenti teretis', 'core',
  F('Khuyết dây chằng tròn là chỗ lõm ở bờ dưới của gan do dây chằng tròn tạo nên.', 'The notch for the round ligament is the indentation of the inferior border where the round ligament reaches the liver.',
    'V Yg', 'G:liver Ta'))
L('liver.gastric_impression', 'liver', 'ấn dạ dày', [], 'gastric impression of the liver', [], 'Impressio gastrica', 'core',
  F('Ấn dạ dày là chỗ lõm ở mặt tạng của thùy trái, nơi gan úp lên dạ dày.', 'The gastric impression is the hollow on the visceral surface of the left lobe that fits over the stomach.', 'V Yg', 'G:liver Wl Kg'))
L('liver.renal_impression', 'liver', 'ấn thận', [], 'renal impression of the liver', [], 'Impressio renalis', 'core',
  F('Ấn thận là chỗ lõm ở phía sau mặt tạng của thùy phải, nơi gan áp vào thận phải.', 'The renal impression is the hollow on the visceral surface of the right lobe made by the right kidney.', 'V Yg', 'G:liver Kg'))
L('liver.suprarenal_impression', 'liver', 'ấn thượng thận', [], 'suprarenal impression of the liver', ['adrenal impression of the liver'], 'Impressio suprarenalis', 'all',
  F('Ấn thượng thận nằm ở phía sau thùy phải, trong vùng trần, nơi gan áp vào tuyến thượng thận phải.', 'The suprarenal impression lies on the right lobe where the right suprarenal gland touches the liver.', 'V Yg', 'G:liver Kg'))
L('liver.colic_impression', 'liver', 'ấn đại tràng', ['ấn kết tràng'], 'colic impression of the liver', [], 'Impressio colica', 'core',
  F('Ấn đại tràng nằm ở phía trước mặt tạng của thùy phải, nơi gan áp vào góc kết tràng phải.', 'The colic impression lies at the front of the visceral surface of the right lobe, over the right colic flexure.', 'V Yg', 'G:liver Kg'))
L('liver.duodenal_impression', 'liver', 'ấn tá tràng', ['ấn môn vị tá tràng'], 'duodenal impression of the liver', [], 'Impressio duodenalis', 'all',
  F('Ấn tá tràng nằm ở phía trong mặt tạng của thùy phải, nơi gan tiếp giáp với tá tràng.', 'The duodenal impression lies beside the neck of the gallbladder, where the liver touches the duodenum.', 'V Yg', 'G:liver Kg'))
L('falciform_ligament.round_ligament', 'falciform_ligament', 'dây chằng tròn của gan', ['dây chằng tròn'], 'round ligament of the liver', ['ligamentum teres hepatis'], 'Ligamentum teres hepatis', 'core',
  F('Dây chằng tròn của gan là di tích của tĩnh mạch rốn, đi trong bờ tự do của dây chằng liềm từ rốn tới gan.',
    'The round ligament is the cord that remains from the umbilical vein; it runs in the free edge of the falciform ligament.', 'V Yg', 'T:liver G:liver D28'))
L('coronary_ligament.anterior_layer', 'coronary_ligament', 'lá trên của dây chằng vành', ['lá trước của dây chằng vành', 'dây chằng vành trên'], 'anterior layer of the coronary ligament',
  ['upper layer of the coronary ligament'], None, 'core',
  F('Lá trên của dây chằng vành giới hạn vùng trần ở phía trên và liên tiếp với dây chằng liềm.',
    'The anterior layer of the coronary ligament forms the upper boundary of the bare area and is continuous with the falciform ligament.', 'V Yg', 'G:liver D28'))
L('coronary_ligament.posterior_layer', 'coronary_ligament', 'lá dưới của dây chằng vành', ['lá sau của dây chằng vành', 'dây chằng vành dưới'], 'posterior layer of the coronary ligament',
  ['lower layer of the coronary ligament'], None, 'core',
  F('Lá dưới của dây chằng vành giới hạn vùng trần ở phía dưới và liên tiếp với mạc nối nhỏ.',
    'The posterior layer of the coronary ligament forms the lower boundary of the bare area.', 'V Yg', 'G:liver D28 T:liver'))
L('coronary_ligament.right_triangular_ligament', 'coronary_ligament', 'dây chằng tam giác phải', [], 'right triangular ligament', [], 'Ligamentum triangulare dextrum', 'core',
  F('Dây chằng tam giác phải do hai lá của dây chằng vành gặp nhau ở đầu phải của gan tạo nên, nối gan với cơ hoành.',
    'The right triangular ligament is formed where the two layers of the coronary ligament meet on the right; it attaches the right lobe to the diaphragm.', 'V Yg', 'T:liver D28 G:liver'))
L('coronary_ligament.left_triangular_ligament', 'coronary_ligament', 'dây chằng tam giác trái', [], 'left triangular ligament', [], 'Ligamentum triangulare sinistrum', 'core',
  F('Dây chằng tam giác trái do hai lá của dây chằng vành gặp nhau ở đầu trái của gan tạo nên, nối gan với cơ hoành.',
    'The left triangular ligament attaches the left lobe of the liver to the diaphragm.', 'V Yg', 'T:liver D28 G:liver'))

# ================================================================================================ gallbladder and bile ducts
L('gallbladder.fundus', 'gallbladder', 'đáy túi mật', [], 'fundus of the gallbladder', [], 'Fundus vesicae biliaris', 'core',
  F('Đáy túi mật nhô ra ở bờ dưới của gan; đáy ứng với chỗ bờ ngoài cơ thẳng bụng gặp bờ sườn phải.',
    'The fundus is the rounded end of the gallbladder; it usually projects beyond the inferior border of the liver, at the level of the ninth right costal cartilage.', 'V Yg', 'U:surface G:liver Kg'))
L('gallbladder.body', 'gallbladder', 'thân túi mật', [], 'body of the gallbladder', [], 'Corpus vesicae biliaris', 'core',
  F('Thân túi mật nằm trong hố túi mật ở mặt tạng của gan, chạy từ đáy ra sau tới cổ túi mật.',
    'The body is the largest part of the gallbladder and lies in its fossa on the visceral surface of the liver.', 'V Yg', 'T:gallbladder Kg'))
L('gallbladder.neck', 'gallbladder', 'cổ túi mật', [], 'neck of the gallbladder', [], 'Collum vesicae biliaris', 'core',
  F('Cổ túi mật hẹp và gấp khúc, tiếp nối với ống túi mật.', 'The neck is the narrow, curved part that is continuous with the cystic duct.', 'V Yg', 'T:gallbladder D28 G:liver'))
L('bile_ducts.hepatic_union', 'right_hepatic_duct left_hepatic_duct common_hepatic_duct', 'chỗ hợp của ống gan phải và ống gan trái', [], 'union of the right and left hepatic ducts', ['confluence of the hepatic ducts'], None, 'core',
  F('Tại cửa gan, ống gan phải và ống gan trái hợp thành ống gan chung.', 'The right and left hepatic ducts unite near the porta hepatis to form the common hepatic duct.', 'V Yg', 'T:gallbladder D28 G:liver'))
L('bile_ducts.cystic_union', 'common_hepatic_duct cystic_duct bile_duct', 'chỗ hợp của ống gan chung và ống túi mật', [], 'union of the common hepatic duct and the cystic duct', [], None, 'core',
  F('Tại đây ống gan chung và ống túi mật hợp thành ống mật chủ.', 'The common hepatic duct and the cystic duct unite to form the bile duct.', 'V Yg', 'T:gallbladder D28 O:liver'))
L('bile_duct.supraduodenal_part', 'bile_duct', 'đoạn trên tá tràng của ống mật chủ', ['đoạn trên tá tràng'], 'supraduodenal part of the bile duct', [], None, 'core',
  F('Đoạn trên tá tràng đi trong bờ tự do của mạc nối nhỏ, ở bên phải động mạch gan riêng và phía trước tĩnh mạch cửa.',
    'The supraduodenal part descends in the free border of the lesser omentum, on the right of the hepatic artery proper and in front of the hepatic portal vein.', 'V Yg', 'G:liver D28 Eb'))
L('bile_duct.retroduodenal_part', 'bile_duct', 'đoạn sau tá tràng của ống mật chủ', ['đoạn sau tá tràng'], 'retroduodenal part of the bile duct', [], None, 'core',
  F('Đoạn sau tá tràng đi ở phía sau phần trên của tá tràng.', 'The retroduodenal part passes behind the superior part of the duodenum.', 'V Yg', 'T:gallbladder D28 Eb'))
L('bile_duct.pancreatic_part', 'bile_duct', 'đoạn sau tụy của ống mật chủ', ['đoạn sau tụy'], 'pancreatic part of the bile duct', [], None, 'core',
  F('Đoạn sau tụy chạy trong một rãnh ở mặt sau đầu tụy tới phần xuống của tá tràng.',
    'The pancreatic part runs behind the head of the pancreas or through its tissue to the descending part of the duodenum.', 'V Yg', 'D28 Eb G:liver'))

# ================================================================================================ the pelvis
L('sigmoid_colon.sigmoid_mesocolon', 'sigmoid_colon', 'mạc treo kết tràng xích ma', ['mạc treo đại tràng sigma', 'mạc treo kết tràng chậu hông'], 'sigmoid mesocolon', [], 'Mesocolon sigmoideum', 'core',
  F('Mạc treo kết tràng xích ma là nếp phúc mạc treo kết tràng xích ma vào thành chậu, nhờ đó đoạn ruột này rất di động.',
    'The sigmoid mesocolon is the fold of peritoneum that attaches the sigmoid colon to the pelvic wall; its length makes this part of the colon very mobile.', 'V Yr', 'T:colon D27'))
L('sigmoid_colon.taeniae', 'sigmoid_colon', 'dải cơ dọc của kết tràng xích ma', [], 'taeniae coli of the sigmoid colon', ['teniae coli of the sigmoid colon'], 'Taeniae coli', 'core',
  F('Các dải cơ dọc của kết tràng xích ma tỏa đều ra khi tới trực tràng.', 'The taeniae coli of the sigmoid colon broaden at its lower end and form a complete muscle layer around the rectum.', 'V Yr', 'T:colon G:large'))
L('sigmoid_colon.omental_appendices', 'sigmoid_colon', 'túi thừa mạc nối của kết tràng xích ma', ['bờm mỡ của kết tràng xích ma'], 'omental appendices of the sigmoid colon', ['epiploic appendices of the sigmoid colon'],
  'Appendices omentales', 'core',
  F('Túi thừa mạc nối của kết tràng xích ma là những túi phúc mạc nhỏ chứa mỡ; ở trực tràng không còn các túi này.',
    'The omental appendices of the sigmoid colon are small pouches of peritoneum filled with fat; they end at the junction with the rectum.', 'V Yr', 'T:colon T:rectum U:organs'))
L('rectum.ampulla', 'rectum', 'bóng trực tràng', [], 'rectal ampulla', ['ampulla of the rectum'], 'Ampulla recti', 'core',
  F('Bóng trực tràng là phần phình to của trực tràng, ở trên ống hậu môn.', 'The rectal ampulla is the widened lower part of the rectum; it relaxes to store faeces until defecation.', 'V Yr', 'T:rectum G:large'))
L('rectum.sacral_flexure', 'rectum', 'góc cùng của trực tràng', ['góc cùng'], 'sacral flexure of the rectum', [], 'Flexura sacralis', 'core',
  F('Góc cùng là chỗ trực tràng cong theo mặt trước xương cùng và xương cụt.', 'The sacral flexure is the curve of the rectum that follows the sacrum and the coccyx and is concave forwards.', 'V Yr', 'T:rectum G:large'))
L('rectum.anorectal_flexure', 'rectum', 'góc hậu môn – trực tràng', ['góc đáy chậu'], 'anorectal flexure', ['perineal flexure', 'anorectal angle'], 'Flexura anorectalis', 'core',
  F('Góc hậu môn – trực tràng là chỗ trực tràng gập ra sau để tiếp nối với ống hậu môn.',
    'The anorectal flexure is the bend at which the rectum turns backwards into the anal canal; the pull of the puborectalis produces it.', 'V Yr', 'T:rectum U:rectum'))
L('anal_canal.anorectal_junction', 'rectum anal_canal', 'chỗ nối hậu môn – trực tràng', ['đường nối hậu môn – trực tràng'], 'anorectal junction', [], 'Junctio anorectalis', 'core',
  F('Chỗ nối hậu môn – trực tràng là nơi bóng trực tràng thắt hẹp lại thành ống hậu môn.', 'The anorectal junction is where the rectum passes through the pelvic floor and becomes the anal canal.', 'V Yr', 'T:rectum T:anal U:rectum'))
L('anal_canal.anus', 'anal_canal', 'hậu môn', ['lỗ hậu môn'], 'anus', [], 'Anus', 'core',
  F('Hậu môn là lỗ ngoài của ống hậu môn, nơi ống tiêu hóa mở ra da.', 'The anus is the external opening of the anal canal, the end of the digestive tract.', 'V Yr', 'T:anal O:bowel'))
