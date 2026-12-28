"""Batch 5: the whole orbital margin."""

SOURCES = []   # wp-orbit and kh-bones-of-the-orbit are in content/sources.json already

ITEMS = {
    'orbital_margin': ('core',
        {'vi': 'bờ ổ mắt', 'vi_alt': [], 'en': 'orbital margin', 'la': 'margo orbitalis', 'vi_draft': False},
        [('identity', 'Bờ ổ mắt là vành xương bao quanh lối vào ổ mắt, do ba xương tạo nên: xương trán, xương gò má và xương hàm trên.',
          'The orbital margin is the bony rim around the orbital opening, formed by three bones: the frontal bone, the zygomatic bone and the maxilla.',
          ['wp-orbit', 'kh-bones-of-the-orbit']),
         ('parts', 'Bờ trên do xương trán tạo nên; bờ ngoài do mỏm gò má xương trán và xương gò má; bờ dưới do xương gò má và xương hàm trên; bờ trong do mỏm trán xương hàm trên và xương trán.',
          'The superior margin is formed by the frontal bone; the lateral margin by the zygomatic process of the frontal bone and the zygomatic bone; the inferior margin by the zygomatic bone and the maxilla; the medial margin by the frontal process of the maxilla and the frontal bone.',
          ['wp-orbit', 'kh-bones-of-the-orbit'])]),
}
REGION = {}   # (the frontal bone's region comes from the face batch)
