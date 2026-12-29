"""Names and facts of the ethmoid's new landmarks (two independent publishers per fact).
VI names: xoăn mũi giữa / trên as the Y Hà Nội book (testyhoc) and the app's own inferior concha card; ENT usage
"cuốn mũi" kept as còn gọi. Ethmoidal bulla: "bóng sàng" (two Vietnamese ENT papers in Tạp chí Y học Cộng đồng agree),
the Y Hà Nội book's "bọt sàng" kept as còn gọi. Uncinate process: "mỏm móc" (the same two papers), named with its bone
as the app's other "mỏm móc" cards are. The Võ Trường Toản book could not be read for these names this time."""

SOURCES = [
    {"id": "wp-uncinate-ethmoid", "title": "Uncinate process of ethmoid bone (Wikipedia)", "publisher": "wikipedia",
     "url": "https://en.wikipedia.org/wiki/Uncinate_process_of_ethmoid_bone", "licence": "CC BY-SA 4.0", "use": "cite", "lang": "en"},
    {"id": "radiopaedia-uncinate", "title": "Uncinate process (Radiopaedia)", "publisher": "radiopaedia",
     "url": "https://radiopaedia.org/articles/59446", "licence": "CC BY-NC-SA 3.0; read and cite only", "use": "cite", "lang": "en"},
    {"id": "yhcd-mom-moc-788", "title": "Tạp chí Y học Cộng đồng: hình thái mỏm móc, bóng sàng trên CT (bài 788)", "publisher": "tapchiyhcd",
     "url": "https://tapchiyhcd.vn/index.php/yhcd/article/download/788/562/681", "licence": "not stated; read and cite only", "use": "cite", "lang": "vi"},
]

ITEMS = {
    'ethmoid_bone.middle_nasal_concha': ('core',
        {'vi': 'xoăn mũi giữa', 'vi_alt': ['cuốn mũi giữa'], 'en': 'middle nasal concha', 'la': 'concha nasalis media', 'vi_draft': False},
        [('identity', 'Xoăn mũi giữa là một mảnh xương cong, từ mặt trong mê đạo sàng nhô vào ổ mũi.',
          'The middle nasal concha is a curved plate of bone that projects into the nasal cavity from the medial surface of the ethmoidal labyrinth.',
          ['tma-ethmoid-bone', 'kh-ethmoid-bone', 'tyh-xuong-khop-dau']),
         ('relation', 'Dưới xoăn mũi giữa là ngách mũi giữa; xoang trán, xoang hàm trên và các xoang sàng trước đổ vào đây.',
          'Below it lies the middle meatus, where the frontal, maxillary and anterior ethmoidal sinuses open.',
          ['tma-nasal-cavity', 'dartmouth-bha-nose', 'tyh-mui-hau'])]),
    'ethmoid_bone.superior_nasal_concha': ('core',
        {'vi': 'xoăn mũi trên', 'vi_alt': ['cuốn mũi trên'], 'en': 'superior nasal concha', 'la': 'concha nasalis superior', 'vi_draft': False},
        [('identity', 'Xoăn mũi trên là mảnh xương thứ hai của mê đạo sàng nhô vào ổ mũi, ở trên xoăn mũi giữa.',
          'The superior nasal concha is the other plate of the ethmoidal labyrinth that projects into the nasal cavity, above the middle nasal concha.',
          ['tma-ethmoid-bone', 'kh-ethmoid-bone', 'kh-inferior-nasal-concha']),
         ('relation', 'Dưới xoăn mũi trên là ngách mũi trên, nơi các xoang sàng sau đổ vào.',
          'Below it lies the superior meatus, where the posterior ethmoidal sinuses open.',
          ['tma-nasal-cavity', 'dartmouth-bha-nose', 'kh-inferior-nasal-concha', 'tyh-mui-hau'])]),
    'ethmoid_bone.uncinate_process': ('core',
        {'vi': 'mỏm móc xương sàng', 'vi_alt': ['mỏm móc'], 'en': 'uncinate process of ethmoid', 'la': 'processus uncinatus ossis ethmoidalis', 'vi_draft': False},
        [('identity', 'Mỏm móc là một mảnh xương mỏng, cong như lưỡi liềm, từ mê đạo sàng chạy xuống dưới và ra sau.',
          'The uncinate process is a thin, sickle-shaped plate that runs downwards and backwards from the ethmoidal labyrinth.',
          ['wp-uncinate-ethmoid', 'radiopaedia-uncinate']),
         ('relation', 'Giữa mỏm móc và bóng sàng là khe bán nguyệt.',
          'The semilunar hiatus is the gap between the uncinate process and the ethmoidal bulla.',
          ['kh-ethmoid-bone', 'wp-uncinate-ethmoid', 'radiopaedia-uncinate'])]),
    'ethmoid_bone.ethmoidal_bulla': ('core',
        {'vi': 'bóng sàng', 'vi_alt': ['bọt sàng'], 'en': 'ethmoidal bulla', 'la': 'bulla ethmoidalis', 'vi_draft': False},
        [('identity', 'Bóng sàng là chỗ lồi tròn ở thành ngoài ngách mũi giữa, do các xoang sàng giữa đẩy lồi lên.',
          'The ethmoidal bulla is a rounded prominence on the lateral wall of the middle meatus, produced by the middle ethmoidal cells.',
          ['tma-nasal-cavity', 'tyh-xuong-khop-dau']),
         ('relation', 'Khe bán nguyệt nằm ngay dưới bóng sàng, giữa bóng sàng và mỏm móc.',
          'The semilunar hiatus lies just below the bulla, between it and the uncinate process.',
          ['dartmouth-bha-nose', 'kh-ethmoid-bone'])]),
}
