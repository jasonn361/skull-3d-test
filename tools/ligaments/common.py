"""Shared helpers for the ligament data files (tools/ligaments/data_<region>.py)."""


def S(sid, title, publisher, url, lang='en', use='cite', licence=None):
    """A content/sources.json entry."""
    return {'id': sid, 'title': title, 'publisher': publisher, 'url': url, 'lang': lang, 'use': use,
            'licence': licence or 'not stated; read and cite only'}


def wp(*titles):
    """Wikipedia article sources, id wp-<title-with-dashes>."""
    return [S('wp-' + t.lower().replace(' ', '-'), t + ' (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/' + t.replace(' ', '_'),
              licence='CC BY-SA 4.0') for t in titles]
