"""Batch 4: temporal fossa (entity temporal_fossa was card-only)."""

SOURCES = [
    {"id": "wp-temporal-fossa", "title": "Temporal fossa (Wikipedia)", "publisher": "wikipedia",
     "url": "https://en.wikipedia.org/wiki/Temporal_fossa", "licence": "CC BY-SA 4.0", "use": "cite", "lang": "en"},
    {"id": "radiopaedia-temporal-fossa", "title": "Temporal fossa (Radiopaedia)", "publisher": "radiopaedia",
     "url": "https://radiopaedia.org/articles/temporal-fossa", "licence": "CC BY-NC-SA 3.0; read and cite only", "use": "cite", "lang": "en"},
]

ITEMS = {
    'temporal_fossa': ('core',
        {'vi': 'hố thái dương', 'vi_alt': [], 'en': 'temporal fossa', 'la': 'fossa temporalis', 'vi_draft': False},
        [('identity', 'Hố thái dương là vùng lõm nông ở mặt bên hộp sọ: giới hạn trên là các đường thái dương, giới hạn dưới là cung gò má, giới hạn trước là mỏm trán của xương gò má.',
          'The temporal fossa is the shallow depression on the lateral aspect of the skull, bounded above by the temporal lines, below by the zygomatic arch and in front by the frontal process of the zygomatic bone.',
          ['wp-temporal-fossa', 'radiopaedia-temporal-fossa']),
         ('floor', 'Sàn hố thái dương do bốn xương tạo nên: xương trán, xương đỉnh, phần trai xương thái dương và cánh lớn xương bướm.',
          'Four bones form the floor of the temporal fossa: the frontal bone, the parietal bone, the squamous part of the temporal bone and the greater wing of the sphenoid.',
          ['wp-temporal-fossa', 'radiopaedia-temporal-fossa'])]),
}
REGION = {'frontal_bone': 'neurocranium'}
