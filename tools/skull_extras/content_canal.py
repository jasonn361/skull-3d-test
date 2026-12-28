"""Batch 6: the mandibular canal (entity space.mandibular_canal was card-only)."""

SOURCES = []   # wp-mandible, kh-the-mandible, tma-mandible are in content/sources.json

ITEMS = {
    'space.mandibular_canal': ('core',
        {'vi': 'ống hàm dưới', 'vi_alt': ['ống răng dưới', 'ống thần kinh răng dưới', 'kênh xương hàm dưới'],
         'en': 'mandibular canal', 'la': 'canalis mandibulae', 'vi_draft': False},
        [('identity', 'Ống hàm dưới chạy trong xương hàm dưới, từ lỗ hàm dưới ở mặt trong ngành xuống dưới và ra trước, dưới chân các răng, tới lỗ cằm.',
          'The mandibular canal runs within the mandible, from the mandibular foramen on the medial surface of the ramus downwards and forwards, below the roots of the teeth, to the mental foramen.',
          ['wp-mandible', 'kh-the-mandible', 'tma-mandible'])]),
}
REGION = {'mandible': 'facial_skeleton'}
