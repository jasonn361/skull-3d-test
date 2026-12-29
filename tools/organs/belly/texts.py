"""What the cards of the belly's organs and headings say (refs.py: F and the short names of the sources).

The Vietnamese sentences follow the VTT lecture (chapter IX, p. 218-280) and the Y Hà Nội lessons, the English ones Gray's
Anatomy, OpenStax, TeachMeAnatomy and university departments. They are two versions, not translations of one another
(person, 2026-12-28): what only one language's books teach stands in that language alone. A number in which the books of a
language disagree is left out: the length of the small intestine's parts, of the anal canal, of the ascending colon and
the volume of the stomach in Vietnamese; the length of the small intestine, the rectum, the anal canal and the cystic
duct, the level of the cardia and the commonest place of the appendix in English.

FUNCTION: the first line of a card (its "function" fact). MORE: (key, fact), the key makes the fact's id, so it stays.
GROUP_FACTS: the line of a heading. BORDERS: (part, its neighbour, key, fact)."""
from refs import F

FUNCTION = {
    # ---- thực quản
    'organ.oesophagus_abdominal': F(
        'Thực quản là ống cơ nối hầu với dạ dày; phần bụng của thực quản đi từ lỗ thực quản của cơ hoành đến lỗ tâm vị của dạ dày.',
        'The oesophagus carries food from the pharynx to the stomach; its abdominal part is the short segment between the oesophageal hiatus of the diaphragm and the stomach.',
        'V Yo', 'T:oesophagus G:oesophagus'),
    # ---- phúc mạc
    'organ.lesser_omentum': F(
        'Mạc nối nhỏ là nếp phúc mạc gồm hai lá, nối gan với bờ cong vị nhỏ của dạ dày và đoạn đầu của tá tràng.',
        'The lesser omentum is a double layer of peritoneum that connects the liver with the lesser curvature of the stomach and the first part of the duodenum.',
        'V Yb', 'T:peritoneum G:abdomen S:lab'),
    'organ.greater_omentum': F(
        'Mạc nối lớn đi từ bờ cong vị lớn của dạ dày xuống phủ trước các quai ruột non như một tạp dề; mạc này chứa mỡ và góp phần hạn chế nhiễm trùng trong ổ bụng.',
        'The greater omentum hangs from the greater curvature of the stomach over the front of the small intestine like an apron; it stores fat and can wrap around an inflamed organ, which limits the spread of infection.',
        'V Yb', 'O:system G:abdomen T:peritoneum S:cavity U:bowel'),
    'organ.transverse_mesocolon': F(
        'Mạc treo kết tràng ngang nối kết tràng ngang với thành bụng sau; các mạch máu của kết tràng ngang đi giữa hai lá của mạc treo này.',
        'The transverse mesocolon connects the transverse colon to the posterior abdominal wall; the vessels of the transverse colon run between its two layers.',
        'V Yb Am', 'G:abdomen U:bowel'),
    'organ.parietal_peritoneum': F(
        'Phúc mạc thành lót mặt trong thành bụng; nhờ bề mặt trơn láng và luôn ẩm ướt của phúc mạc, các tạng trượt lên nhau dễ dàng.',
        'The parietal peritoneum lines the walls of the abdomen and pelvis; a thin film of serous fluid allows the organs to glide over one another.',
        'V Yb', 'O:system T:cavity G:abdomen'),
    # ---- dạ dày
    'organ.stomach': F(
        'Dạ dày nhận thức ăn từ thực quản, nghiền và trộn thức ăn với dịch vị rồi đẩy xuống tá tràng.',
        'The stomach receives food from the oesophagus, mixes it with gastric juice to form chyme and releases the chyme gradually into the duodenum.',
        'V Yd', 'O:stomach T:stomach'),
    # ---- ruột non
    'organ.duodenum': F(
        'Tá tràng là đoạn đầu của ruột non, nơi mật và dịch tụy đổ vào ống tiêu hóa qua nhú tá lớn.',
        'The duodenum is the first part of the small intestine; it receives chyme from the stomach, and bile and pancreatic juice through the major duodenal papilla.',
        'V Yd', 'T:small O:bowel'),
    'organ.jejunum': F(
        'Hỗng tràng tiếp theo tá tràng từ góc tá hỗng tràng; các nếp vòng và nhung mao ở đây làm tăng diện tích hấp thu các chất dinh dưỡng.',
        'The jejunum is the part of the small intestine that follows the duodenum; its circular folds and villi provide a large surface for the absorption of nutrients.',
        'V Yd Vr', 'O:bowel G:small'),
    'organ.ileum': F(
        'Hồi tràng là đoạn cuối của ruột non, đi từ hỗng tràng đến góc hồi manh tràng; đoạn này tiếp tục hấp thu các chất dinh dưỡng rồi đổ vào ruột già.',
        'The ileum is the last part of the small intestine; it opens into the large intestine at the ileocaecal valve, which controls the flow of chyme and prevents reflux.',
        'V Yd Vr', 'T:small O:bowel'),
    'organ.mesentery': F(
        'Mạc treo ruột non treo hỗng tràng và hồi tràng vào thành bụng sau; giữa hai lá của mạc treo có các nhánh của động mạch và tĩnh mạch mạc treo tràng trên, thần kinh, mạch bạch huyết và hạch bạch huyết.',
        'The mesentery suspends the jejunum and the ileum from the posterior abdominal wall; the branches of the superior mesenteric vessels, nerves and lymphatics run between its two layers.',
        'V Yd', 'G:abdomen T:small T:peritoneum'),
    # ---- ruột già
    'organ.caecum': F(
        'Manh tràng là đoạn đầu của ruột già, có hình túi, nhận các chất từ hồi tràng qua van hồi manh tràng.',
        'The caecum is the blind pouch at the beginning of the large intestine; it receives the contents of the ileum through the ileocaecal valve.',
        'V Yr', 'T:caecum O:bowel G:large'),
    'organ.appendix': F(
        'Ruột thừa là một ống hẹp hình con giun, thông với manh tràng; thành ruột thừa có nhiều nang bạch huyết.',
        'The appendix is a narrow, blind-ended tube attached to the caecum; its wall contains a large amount of lymphoid tissue.',
        'V Yr', 'T:appendix O:bowel'),
    'organ.ascending_colon': F(
        'Kết tràng lên nhận các chất từ manh tràng và hấp thu nước; đoạn này đi dọc bên phải ổ bụng lên đến mặt tạng của gan.',
        'The ascending colon passes upwards from the caecum to the right lobe of the liver, where it turns at the right colic flexure; like the rest of the colon, it absorbs water and salts from the intestinal contents.',
        'V Yr Vk Ak', 'T:colon O:bowel'),
    'organ.transverse_colon': F(
        'Kết tràng ngang nối góc kết tràng phải với góc kết tràng trái; đoạn này dài khoảng 50 cm và di động vì được treo bởi mạc treo kết tràng ngang.',
        'The transverse colon runs across the abdomen from the right to the left colic flexure; it is the longest and most mobile part of the colon.',
        'V Yr', 'G:large T:colon'),
    'organ.descending_colon': F(
        'Kết tràng xuống đi từ góc kết tràng trái, dọc bên trái ổ bụng, đến kết tràng xích ma; đoạn này dài khoảng 25 cm.',
        'The descending colon passes down the left side of the abdomen, from the left colic flexure to the sigmoid colon.',
        'V Yr', 'T:colon O:bowel G:large'),
    'organ.sigmoid_colon': F(
        'Kết tràng xích ma nối kết tràng xuống với trực tràng; đoạn này dài khoảng 40 cm, rất di động và tận cùng ngang mức đốt sống cùng III.',
        'The sigmoid colon is the S-shaped last part of the colon; it leads from the descending colon to the rectum, which begins at the level of the third sacral vertebra.',
        'V Yr', 'T:colon O:bowel G:large'),
    'organ.rectum': F(
        'Trực tràng nối kết tràng xích ma với ống hậu môn, dài khoảng 12 cm; đoạn này giữ phân cho đến khi phân được thải ra ngoài.',
        'The rectum extends from the sigmoid colon to the anal canal; it stores faeces until defecation.',
        'V Yr Ar Ak', 'T:rectum Er'),
    'organ.anal_canal': F(
        'Ống hậu môn là đoạn cuối của ống tiêu hóa, đi xuống dưới và ra sau, xuyên qua hoành chậu hông và tận cùng ở hậu môn; các cơ thắt hậu môn giữ cho ống này đóng kín, trừ khi đại tiện.',
        'The anal canal is the last part of the digestive tract; its internal and external sphincters keep it closed except during defecation.',
        'V Yr', 'T:anal U:rectum O:bowel'),
    # ---- tụy, lách
    'organ.pancreas': F(
        'Tụy là một tuyến vừa ngoại tiết vừa nội tiết: tuyến này tiết dịch tụy vào tá tràng để tiêu hóa thức ăn, tiết insulin và glucagon vào máu để điều hòa đường huyết.',
        'The pancreas is both an exocrine and an endocrine gland: it secretes digestive juice into the duodenum, and insulin and glucagon into the blood.',
        'V Yd', 'T:pancreas O:liver'),
    'organ.spleen': F(
        'Lách là cơ quan bạch huyết nằm trên đường tuần hoàn máu; tạng này giữ lại và loại bỏ các hồng cầu già.',
        'The spleen is a lymphoid organ: it filters the blood, removes old red blood cells and takes part in immune responses.',
        'V Yl', 'T:spleen O:lymph'),
    # ---- gan và đường mật
    'organ.liver': F(
        'Gan là tạng lớn nhất cơ thể, chiếm khoảng 2% trọng lượng cơ thể ở người lớn; gan tiết mật và tham gia nhiều hoạt động chuyển hóa.',
        'The liver is the largest gland in the body; it produces bile, processes the nutrients absorbed from the intestine and removes toxins from the blood.',
        'V Yg', 'O:liver T:liver'),
    'organ.falciform_ligament': F(
        'Dây chằng liềm là nếp phúc mạc hình liềm, nối mặt hoành của gan với cơ hoành và phần thành bụng trước ở trên rốn.',
        'The falciform ligament is a sickle-shaped fold of peritoneum that attaches the liver to the anterior abdominal wall and the diaphragm.',
        'V Yg', 'O:system G:liver T:liver'),
    'organ.coronary_ligament': F(
        'Dây chằng vành nối phần sau mặt hoành của gan với cơ hoành, ở nơi phúc mạc lật từ gan lên cơ hoành.',
        'The coronary ligament attaches the liver to the diaphragm; its anterior and posterior layers enclose the bare area of the liver.',
        'V Yg', 'T:liver G:liver U:organs'),
    'organ.right_hepatic_duct': F(
        'Ống gan phải dẫn mật từ gan phải; tại cửa gan, ống này hợp với ống gan trái thành ống gan chung.',
        'The right hepatic duct drains bile from the right lobe of the liver and unites with the left hepatic duct to form the common hepatic duct.',
        'V Yg', 'T:gallbladder G:liver O:liver'),
    'organ.left_hepatic_duct': F(
        'Ống gan trái dẫn mật từ gan trái; tại cửa gan, ống này hợp với ống gan phải thành ống gan chung.',
        'The left hepatic duct drains bile from the left lobe of the liver and unites with the right hepatic duct to form the common hepatic duct.',
        'V Yg', 'T:gallbladder G:liver O:liver'),
    'organ.common_hepatic_duct': F(
        'Ống gan chung do ống gan phải và ống gan trái hợp thành ở cửa gan; ống này dài khoảng 3 cm, dẫn mật đến chỗ hợp với ống túi mật.',
        'The common hepatic duct carries bile away from the liver; it is formed by the right and left hepatic ducts and joins the cystic duct to form the bile duct.',
        'V Yg', 'T:gallbladder O:liver G:liver'),
    'organ.gallbladder': F(
        'Túi mật dự trữ và cô đặc mật do gan tiết ra.',
        'The gallbladder stores and concentrates the bile produced by the liver and releases it when food reaches the small intestine.',
        'Vt At', 'T:gallbladder O:liver'),
    'organ.cystic_duct': F(
        'Ống túi mật dẫn mật từ túi mật đến chỗ hợp với ống gan chung, nơi bắt đầu của ống mật chủ; ống này dài 3 đến 4 cm.',
        'The cystic duct connects the neck of the gallbladder with the common hepatic duct; bile enters and leaves the gallbladder through it.',
        'V Yg', 'T:gallbladder Ec'),
    'organ.bile_duct': F(
        'Ống mật chủ do ống gan chung và ống túi mật hợp thành; ống này dẫn mật xuống tá tràng, đổ vào nhú tá lớn.',
        'The bile duct carries bile to the duodenum; it is formed by the union of the common hepatic duct and the cystic duct.',
        'V Yg', 'T:gallbladder O:liver G:liver'),
}

MORE = {
    'organ.oesophagus_abdominal': [
        ('length', F(None, 'The abdominal part is only about 1.25 cm long.', '', 'T:oesophagus G:oesophagus')),
    ],
    'organ.lesser_omentum': [
        ('border', F('Ở bờ phải, hai lá của mạc nối nhỏ liên tiếp với nhau thành một bờ tự do; bờ này bao bọc cuống gan và nằm ở phía trước lỗ mạc nối.',
                     'The free right edge encloses the portal triad (hepatic portal vein, hepatic artery proper and bile duct) and forms the anterior boundary of the omental foramen.',
                     'V Yb', 'T:peritoneum G:abdomen S:lab')),
        ('parts', F(None, 'It consists of two parts: the hepatogastric ligament, a broad thin sheet, and the hepatoduodenal ligament, its thicker free edge.',
                    '', 'T:peritoneum S:lab')),
    ],
    'organ.greater_omentum': [
        ('layers', F('Mạc nối lớn gồm bốn lá phúc mạc: hai lá trước đi xuống rồi quặt ngược lên thành hai lá sau, đến dính vào kết tràng ngang và mạc treo kết tràng ngang.',
                     'It consists of four layers: a double sheet of peritoneum descends from the stomach, folds back on itself and ascends to the transverse colon.',
                     'V Yb', 'T:peritoneum G:abdomen')),
    ],
    'organ.transverse_mesocolon': [
        ('levels', F('Mạc treo kết tràng ngang chia ổ phúc mạc thành hai tầng: tầng trên chứa dạ dày, gan và lách; tầng dưới chứa hỗng tràng và hồi tràng.',
                     'It divides the greater sac into a supracolic compartment, which contains the stomach, liver and spleen, and an infracolic compartment, which contains the small intestine.',
                     'V Am', 'T:cavity S:cavity S:lab')),
    ],
    'organ.parietal_peritoneum': [
        ('cavity', F('Ổ phúc mạc là khoang giữa phúc mạc thành và phúc mạc tạng; ổ này kín ở nam, còn ở nữ thì thông với bên ngoài qua các vòi tử cung.',
                     'The peritoneal cavity lies between the parietal and visceral layers; it is a closed sac in the male, whereas in the female the uterine tubes open into it.',
                     'V Yb', 'T:cavity G:abdomen')),
    ],
    'organ.stomach': [
        ('shape', F('Dạ dày là đoạn giãn to nhất của ống tiêu hóa; khi rỗng, dạ dày có hình chữ J, với hai thành (trước, sau) và hai bờ cong (nhỏ, lớn).',
                    'It is J-shaped and has two surfaces, anterior and posterior, and two curvatures, lesser and greater.',
                    'V Yd', 'T:stomach G:stomach')),
        ('parts', F('Các phần của dạ dày từ trên xuống là tâm vị, đáy vị, thân vị và phần môn vị.',
                    'It has four parts: the cardia, the fundus, the body and the pylorus.', 'V Yd', 'T:stomach O:stomach')),
        ('position', F('Dạ dày nằm dưới vòm hoành trái, ở vùng thượng vị và vùng hạ sườn trái.',
                       'It lies mainly in the epigastric and left hypochondriac regions.', 'V Yd', 'T:stomach G:stomach', 'all')),
        ('muscle', F('Lớp cơ của dạ dày gồm thớ dọc ở nông, thớ vòng ở giữa và thớ chéo ở trong; thớ vòng dày lên ở môn vị thành cơ thắt môn vị.',
                     'Its muscular coat has three layers, longitudinal, circular and oblique; the circular layer thickens at the pylorus to form the pyloric sphincter.',
                     'V Yd', 'O:stomach G:stomach', 'all')),
        ('folds', F('Khi dạ dày rỗng, niêm mạc gấp thành nhiều nếp dọc (nếp vị).',
                    'When the stomach is empty, its lining forms folds (rugae), which flatten as it fills.', 'V Yd', 'O:stomach G:stomach', 'all')),
    ],
    'organ.duodenum': [
        ('shape', F('Tá tràng dài khoảng 25 cm, uốn cong hình chữ C ôm quanh đầu tụy và gồm bốn phần: phần trên, phần xuống, phần ngang và phần lên.',
                    'It is about 25 cm long, curves in a C around the head of the pancreas and has four parts: superior, descending, horizontal and ascending.',
                    'V Yd', 'T:small G:small')),
        ('fixed', F('Hành tá tràng di động; phần còn lại của tá tràng dính vào thành bụng sau.',
                    'Apart from its beginning, it is retroperitoneal and fixed to the posterior abdominal wall.', 'V Yd', 'T:small U:bowel G:small')),
        ('name', F(None, 'Its name comes from the Latin for twelve: it is about as long as the breadth of twelve fingers.', '', 'T:small G:small', 'all')),
    ],
    'organ.jejunum': [
        ('compare', F('Hỗng tràng có đường kính lớn hơn và nhiều nếp vòng hơn hồi tràng; giữa hai đoạn không có ranh giới rõ rệt.',
                      'Compared with the ileum, the jejunum has a thicker, redder wall and more prominent circular folds; there is no sharp boundary between the two.',
                      'V Yd', 'G:small U:organs T:small')),
        ('position', F('Các quai hỗng tràng nằm ở phía trên các quai hồi tràng.',
                       'The coils of the jejunum lie mainly above and to the left of those of the ileum.', 'V Yd', 'T:small G:small')),
    ],
    'organ.ileum': [
        ('lymph', F('Thành hồi tràng có nhiều nang bạch huyết tập trung thành mảng (mảng Peyer).',
                    'Its wall contains many aggregated lymphoid nodules (Peyer’s patches).', 'V Yd', 'G:small O:bowel')),
        ('meckel', F('Ở một số ít người, hồi tràng có túi thừa Meckel ở bờ tự do; túi thừa này là di tích của ống noãn hoàng.',
                     'In about 2% of people the ileum has a Meckel’s diverticulum, a small pouch on its antimesenteric border that remains from the vitelline duct.',
                     'V Yd', 'G:small Me', 'all')),
    ],
    'organ.mesentery': [
        ('shape', F('Mạc treo ruột non có hình quạt gấp nếp: rễ mạc treo dài khoảng 15 cm, còn bờ ruột dài bằng hỗng tràng và hồi tràng.',
                    'It is shaped like a folded fan: its root is only about 15 cm long, whereas its intestinal border is about 6 m long.',
                    'V Yd', 'G:abdomen D')),
    ],
    'organ.caecum': [
        ('position', F('Manh tràng nằm trong hố chậu phải, tựa lên cơ chậu và cơ thắt lưng lớn, phía trước áp vào thành bụng trước.',
                       'It lies in the right iliac fossa, on the iliacus and the psoas major.', 'V Yr', 'G:large Ap')),
        ('size', F('Manh tràng cao khoảng 6 cm.', 'It is about 6 cm long.', 'V Yr', 'O:bowel G:large', 'all')),
    ],
    'organ.appendix': [
        ('mesoappendix', F('Mạc treo ruột thừa có hình tam giác; động mạch ruột thừa đi trong bờ tự do của mạc treo này.',
                           'A small fold of peritoneum, the mesoappendix, suspends it from the terminal ileum and carries the appendicular artery.',
                           'V Yr Yb', 'T:appendix U:organs G:abdomen')),
        ('length', F('Ruột thừa dài từ 2 đến 20 cm.', 'It is about 8 cm long on average.', 'V Yr', 'G:large O:bowel')),
        ('mcburney', F('Trên thành bụng trước, gốc ruột thừa ứng với điểm Mc Burney, ở chỗ nối một phần ba ngoài và hai phần ba trong của đường nối gai chậu trước trên phải với rốn.',
                       'On the abdominal wall, McBurney’s point marks the usual position of its base: one third of the way from the right anterior superior iliac spine to the umbilicus.',
                       'V Yr', 'T:appendix U:organs U:bowel')),
    ],
    'organ.ascending_colon': [
        ('fixed', F('Kết tràng lên dính vào thành bụng sau và nằm trước thận phải.', 'It is retroperitoneal, so it is fixed to the posterior abdominal wall.',
                    'V Yr', 'T:colon O:bowel U:bowel')),
    ],
    'organ.transverse_colon': [
        ('mesentery', F(None, 'It is intraperitoneal: the transverse mesocolon suspends it from the posterior abdominal wall, so that it can hang down as far as the pelvis.',
                        '', 'T:colon D27')),
    ],
    'organ.descending_colon': [
        ('narrower', F('Kết tràng xuống có đường kính nhỏ hơn và nằm sâu hơn kết tràng lên.', None, 'V Yr', '')),
        ('fixed', F(None, 'It is retroperitoneal and passes over the lateral border of the left kidney.', '', 'T:colon G:large')),
    ],
    'organ.sigmoid_colon': [
        ('length', F(None, 'It is about 40 cm long.', '', 'T:colon G:large')),
        ('mesocolon', F('Kết tràng xích ma được treo vào thành chậu bởi mạc treo kết tràng xích ma; rễ của mạc treo này có hình chữ V ngược.',
                        'The sigmoid mesocolon attaches it to the pelvic wall; the root of this fold has the shape of an inverted V.',
                        'V Yb Yr', 'S:cavity G:abdomen D')),
    ],
    'organ.rectum': [
        ('no_bands', F('Trực tràng không có túi thừa mạc nối; ba dải cơ dọc tỏa đều quanh trực tràng.',
                       'Unlike the colon, it has no taeniae, haustra or omental appendices.', 'V Yr', 'T:rectum U:organs')),
        ('level', F(None, 'It begins at the level of the third sacral vertebra and follows the curve of the sacrum and the coccyx.', '', 'T:rectum O:bowel G:large')),
        ('folds', F('Mặt trong trực tràng có ba nếp ngang.', 'Its lining forms three transverse folds.', 'V Yr', 'T:rectum O:bowel', 'all')),
        ('front', F('Ở nam, trực tràng nằm sau bàng quang và hai túi tinh; ở nữ, trực tràng nằm sau tử cung và âm đạo.',
                    'In the male it lies behind the bladder, the seminal vesicles and the prostate, in the female behind the uterus and the vagina.',
                    'V Yr Ar', 'T:rectum G:large', 'all')),
    ],
    'organ.anal_canal': [
        ('sphincters', F(None, 'The internal sphincter is smooth muscle and involuntary; the external sphincter is skeletal muscle and under voluntary control.',
                         '', 'O:bowel U:rectum T:anal')),
        ('lining', F('Niêm mạc ống hậu môn có các cột hậu môn; chân các cột nối với nhau bởi các van hậu môn, tạo nên đường lược.',
                     'Its upper part has longitudinal folds, the anal columns, joined at their lower ends by the anal valves, which together form the pectinate line.',
                     'V Yr', 'T:anal O:bowel U:rectum', 'all')),
    ],
    'organ.pancreas': [
        ('position', F('Tụy nằm vắt ngang trước cột sống thắt lưng, ở sau dạ dày, đi từ phần xuống của tá tràng đến gần rốn lách.',
                       'It lies behind the stomach on the posterior abdominal wall and is retroperitoneal, apart from its tail.',
                       'V Yd', 'T:pancreas G:pancreas U:organs')),
        ('parts', F('Đầu tụy nằm trong vòng cung của tá tràng, thân tụy chạy chếch lên trên và sang trái, đuôi tụy hướng về rốn lách.',
                    'From right to left it consists of the head, with the uncinate process, the neck, the body and the tail.',
                    'V Yd', 'T:pancreas G:pancreas U:organs')),
        ('ducts', F('Ống tụy chính chạy theo trục của tụy từ đuôi đến đầu, cùng ống mật chủ đổ vào nhú tá lớn; ống tụy phụ đổ vào nhú tá bé.',
                    'The main pancreatic duct runs the length of the gland and joins the bile duct at the hepatopancreatic ampulla; an accessory duct may open separately at the minor duodenal papilla.',
                    'V Yd', 'T:pancreas G:pancreas U:organs')),
    ],
    'organ.spleen': [
        ('position', F('Lách nằm sâu dưới vòm hoành trái, ở bên trái dạ dày và ngay trên góc kết tràng trái.',
                       'It lies in the left upper part of the abdomen, under the diaphragm and the lower ribs, and normally cannot be felt.', 'V Yl', 'T:spleen G:spleen')),
        ('soft', F('Lách nặng khoảng 200 g, có màu đỏ sẫm, xốp và dễ vỡ.', 'It is soft and has only a thin capsule, so it ruptures easily.', 'V Yl', 'T:spleen G:spleen')),
        ('ligaments', F('Dây chằng vị lách nối rốn lách với dạ dày, còn dây chằng hoành lách nối rốn lách với đuôi tụy.',
                        'The gastrosplenic ligament connects it to the stomach, and the splenorenal ligament connects it to the left kidney.',
                        'V Vl', 'T:spleen G:spleen D28')),
    ],
    'organ.liver': [
        ('position', F('Gan chiếm hầu hết vùng hạ sườn phải, vùng thượng vị và lấn sang vùng hạ sườn trái; giới hạn trên của gan ở khoang gian sườn IV bên phải.',
                       'It occupies the right hypochondrium and the epigastrium and extends into the left hypochondrium, directly beneath the diaphragm.',
                       'V Yg', 'T:liver G:liver')),
        ('surfaces', F('Gan có hai mặt: mặt hoành lồi, áp sát vào cơ hoành, và mặt tạng phẳng, hướng xuống dưới và ra sau.',
                       'It has a smooth, convex diaphragmatic surface and an irregular visceral surface, moulded by the neighbouring organs.',
                       'V Yg', 'T:liver G:liver')),
        ('lobes', F('Dây chằng liềm chia mặt hoành của gan thành thùy phải và thùy trái; ở mặt tạng còn có thêm thùy vuông và thùy đuôi.',
                    'It has a large right lobe and a smaller left lobe; the quadrate and caudate lobes lie on the visceral surface, separated by the porta hepatis.',
                    'V Yg', 'T:liver G:liver')),
        ('bare', F('Gan được phúc mạc che phủ, trừ vùng trần ở phần sau của mặt hoành, nơi gan dính vào cơ hoành.',
                   'It is covered by peritoneum, except mainly on the bare area, where it is in direct contact with the diaphragm.',
                   'V Yg', 'T:liver G:liver')),
    ],
    'organ.falciform_ligament': [
        ('border', F('Bờ tự do của dây chằng liềm đi từ rốn đến bờ dưới của gan và chứa dây chằng tròn của gan, di tích của tĩnh mạch rốn.',
                     'Its free edge contains the round ligament of the liver, the remnant of the umbilical vein.', 'V Yg', 'T:liver G:liver')),
    ],
    'organ.coronary_ligament': [
        ('triangular', F('Hai lá của dây chằng vành giới hạn vùng trần của gan và gặp nhau ở hai đầu gan, tạo nên dây chằng tam giác phải và dây chằng tam giác trái.',
                         'At the right and left ends its two layers meet and form the right and left triangular ligaments.', 'V Yg', 'T:liver G:liver')),
    ],
    'organ.gallbladder': [
        ('shape', F('Túi mật có hình quả lê, dài khoảng 8 cm, nằm trong hố túi mật ở mặt tạng của gan và gồm ba phần: đáy, thân và cổ.',
                    'It is a pear-shaped sac with a fundus, a body and a neck, and lies in a fossa on the visceral surface of the liver, between the right and quadrate lobes.',
                    'V Yg', 'T:gallbladder G:liver')),
    ],
    'organ.cystic_duct': [
        ('folds', F('Niêm mạc của ống túi mật tạo thành nếp xoắn.', 'Its lining is raised into a spiral fold.', 'V Yg', 'Ec G:liver')),
    ],
    'organ.bile_duct': [
        ('course', F('Ống mật chủ đi xuống trong bờ tự do của mạc nối nhỏ, ở sau phần trên của tá tràng, rồi trong một rãnh ở mặt sau đầu tụy trước khi vào thành tá tràng.',
                     'It descends in the free border of the lesser omentum, behind the first part of the duodenum and then behind the head of the pancreas.',
                     'V Yg', 'T:gallbladder G:liver T:peritoneum D28')),
        ('ampulla', F('Trong thành tá tràng, ống mật chủ thường hợp với ống tụy chính thành bóng gan tụy, mở vào tá tràng ở nhú tá lớn.',
                      'In the wall of the duodenum it joins the main pancreatic duct at the hepatopancreatic ampulla, which opens at the major duodenal papilla.',
                      'V Yg', 'T:gallbladder O:liver G:liver')),
    ],
}

GROUP_FACTS = {
    'o_peritoneum': F('Phúc mạc là màng thanh mạc gồm phúc mạc thành lót mặt trong thành bụng, phúc mạc tạng bọc các tạng, và các nếp nối hai phần này: mạc treo, mạc nối và dây chằng.',
                      'The peritoneum is a serous membrane: its parietal layer lines the abdominal wall, its visceral layer covers the organs, and mesenteries, omenta and ligaments connect the two.',
                      'V Yb', 'O:system T:peritoneum G:abdomen'),
    'o_small_intestine': F('Ruột non dài khoảng 6 đến 7 m, đi từ môn vị đến góc hồi manh tràng và gồm ba đoạn: tá tràng, hỗng tràng và hồi tràng.',
                           'The small intestine extends from the pylorus to the ileocaecal junction and has three parts, the duodenum, the jejunum and the ileum; most digestion and absorption take place in it.',
                           'V Yd', 'T:small O:bowel'),
    'o_large_intestine': F('Ruột già dài khoảng 1,5 m, xếp thành hình chữ U ngược quanh các quai ruột non; ruột già hấp thu nước và tạo thành phân.',
                           'The large intestine is about 1.5 m long and frames the small intestine; it absorbs water and salts and forms faeces.',
                           'V Yr Vg Vk', 'O:bowel G:large T:colon'),
    'o_duodenum_pancreas': F('Tá tràng ôm quanh đầu tụy và nhận các ống tiết của tụy; vì có liên hệ chặt chẽ với nhau, hai tạng được gọi chung là khối tá tụy.', None, 'V Yd', ''),
    'o_liver_biliary': F('Gan tiết mật; mật theo ống gan và ống mật chủ (đường mật chính) xuống tá tràng, còn túi mật và ống túi mật là đường mật phụ.',
                         'The liver produces bile; the hepatic ducts, the cystic duct and the bile duct carry it to the gallbladder and the duodenum.',
                         'V Yg', 'T:gallbladder O:liver'),
}

BORDERS = [
    # (a, b, key, fact): "a borders b", said on a's card
    ('organ.stomach', 'organ.liver', 'liver', F('Thùy trái của gan nằm phía trước dạ dày.', 'The left lobe of the liver lies in front of the stomach.', 'V Yd', 'T:stomach G:stomach')),
    ('organ.stomach', 'muscle.diaphragm', 'diaphragm', F('Đáy vị nằm dưới vòm hoành trái; cơ hoành ngăn cách dạ dày với phổi trái và màng phổi trái.',
                                                         'The fundus lies under the left dome of the diaphragm, which separates the stomach from the left lung and pleura.',
                                                         'V Yd', 'T:stomach G:stomach')),
    ('organ.stomach', 'organ.pancreas', 'pancreas', F('Tụy nằm sau dạ dày và được ngăn cách với dạ dày bởi túi mạc nối.', 'The pancreas lies behind the stomach, separated from it by the omental bursa (lesser sac).',
                                                      'V Yd', 'T:pancreas G:pancreas')),
    ('organ.stomach', 'organ.spleen', 'spleen', F('Lách nằm ở bên trái dạ dày, với mặt dạ dày áp vào đáy vị.', 'The spleen lies behind and to the left of the stomach, with its gastric surface against it.',
                                                  'V Yl Yd', 'T:spleen G:spleen')),
    ('organ.stomach', 'organ.transverse_colon', 'transverse_colon', F('Kết tràng ngang nằm dọc phía dưới bờ cong vị lớn; dây chằng vị kết tràng nối hai tạng này với nhau.',
                                                                      'The transverse colon lies below the greater curvature; the gastrocolic ligament connects the two.',
                                                                      'V Yb', 'S:lab U:bowel G:abdomen')),
    ('organ.duodenum', 'organ.gallbladder', 'gallbladder', F('Phần trên của tá tràng nằm dưới gan và túi mật.', 'The gallbladder lies in front of the first part of the duodenum.',
                                                             'V Yd', 'T:gallbladder G:small')),
    ('organ.duodenum', 'organ.transverse_colon', 'transverse_colon', F('Kết tràng ngang bắt chéo phía trước phần xuống của tá tràng.', 'The transverse colon crosses in front of the descending part of the duodenum.',
                                                                       'V Yd', 'T:small G:small')),
    ('organ.pancreas', 'organ.spleen', 'spleen', F('Đuôi tụy đi trong dây chằng hoành lách đến gần rốn lách.', 'The tail of the pancreas reaches towards the hilum of the spleen within the splenorenal ligament.',
                                                   'V Yd', 'T:pancreas G:pancreas U:organs')),
    ('organ.pancreas', 'organ.bile_duct', 'bile_duct', F('Ống mật chủ chạy trong một rãnh ở mặt sau đầu tụy.', 'The bile duct descends behind the head of the pancreas, often in a groove on its surface.',
                                                         'V Yd Yg', 'T:pancreas G:pancreas')),
    ('organ.spleen', 'muscle.diaphragm', 'diaphragm', F('Lách nằm trong ô dưới hoành trái, mặt hoành của lách áp vào cơ hoành.',
                                                        'Its diaphragmatic surface lies against the diaphragm, which separates it from the left lung and the ninth to eleventh ribs.',
                                                        'V Yl Vl', 'T:spleen G:spleen D28')),
    ('organ.rectum', 'sacrum', 'sacrum', F('Trực tràng nằm trước xương cùng và xương cụt.', 'The rectum lies in front of the sacrum and the coccyx.', 'V Yr', 'T:rectum G:large')),
    ('organ.anal_canal', 'muscle.external_anal_sphincter', 'external_sphincter', F('Cơ thắt ngoài hậu môn bao quanh ống hậu môn.', 'The external anal sphincter surrounds the anal canal.',
                                                                                   'V Yr', 'T:anal U:rectum')),
    ('organ.anal_canal', 'muscle.levator_ani', 'levator_ani', F('Ống hậu môn đi xuyên qua hoành chậu hông, do cơ nâng hậu môn và cơ ngồi cụt tạo nên.',
                                                                'The puborectalis, part of the levator ani, forms a sling around the junction of the rectum with the anal canal.', 'V Yr', 'T:anal U:rectum')),
]
