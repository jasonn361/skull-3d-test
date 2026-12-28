"""Batch 7: dental alveoli of the maxilla and the mandible."""

SOURCES = [
    {"id": "wp-dental-alveolus", "title": "Dental alveolus (Wikipedia)", "publisher": "wikipedia",
     "url": "https://en.wikipedia.org/wiki/Dental_alveolus", "licence": "CC BY-SA 4.0", "use": "cite", "lang": "en"},
]

_FACT = ('identity', 'Huyệt răng là các hốc trong mỏm huyệt răng (phần huyệt răng ở xương hàm dưới) chứa chân răng; dây chằng quanh răng nối chân răng với thành huyệt.',
         'The dental alveoli are the sockets in the alveolar process (the alveolar part of the mandible) that lodge the roots of the teeth; the periodontal ligament attaches each root to the wall of its socket.',
         ['wp-dental-alveolus', 'kh-periodontal-ligament'])
ITEMS = {
    'maxilla.dental_alveoli': ('core',
        {'vi': 'huyệt răng hàm trên', 'vi_alt': ['ổ răng hàm trên'], 'en': 'dental alveoli of the maxilla', 'la': 'alveoli dentales maxillae', 'vi_draft': False},
        [_FACT]),
    'mandible.dental_alveoli': ('core',
        {'vi': 'huyệt răng hàm dưới', 'vi_alt': ['ổ răng hàm dưới'], 'en': 'dental alveoli of the mandible', 'la': 'alveoli dentales mandibulae', 'vi_draft': False},
        [_FACT]),
}
REGION = {}
