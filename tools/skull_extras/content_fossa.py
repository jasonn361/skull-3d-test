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
        [('identity', 'Hố thái dương là vùng lõm nông ở mặt bên hộp sọ: trên là các đường thái dương, dưới là cung gò má, trước là mỏm trán của xương gò má.',
          'The temporal fossa is the shallow hollow on the side of the skull: the temporal lines above, the zygomatic arch below, the frontal process of the zygomatic bone in front.',
          ['wp-temporal-fossa', 'radiopaedia-temporal-fossa']),
         ('floor', 'Sàn hố thái dương do bốn xương tạo nên: xương trán, xương đỉnh, phần trai xương thái dương và cánh lớn xương bướm.',
          'Four bones make the floor of the temporal fossa: the frontal, the parietal, the squamous part of the temporal and the greater wing of the sphenoid.',
          ['wp-temporal-fossa', 'radiopaedia-temporal-fossa'])]),
}
REGION = {'frontal_bone': 'neurocranium'}
