# Latin names ("Tên Latin" / "Latin" line)

Person, 2026-12-17: the Vietnamese view shows each part's and landmark's official Latin name as
its own labelled line ("Tên Latin: *Os frontale*"), on cards, landmark cards, review answers and
the notes label pages' answers. Person, 2026-12-18: the English view gets the same line, "Latin: …".
This is the one allowed place for Latin in either view.

Rebuild (after any new entity; run tools/merge_content.py first so content/index.json is current):

    git clone --depth 1 https://github.com/mhalle/ta98-sqlite /tmp/ta98
    python3 -I tools/latin_names/match.py /tmp/ta98/db/ta98.sqlite .   # refreshes auto.json
    python3 -I tools/latin_names/build.py /tmp/ta98/db/ta98.sqlite      # writes content/latin_names.json + REPORT.md

- manual.json wins (checked by hand; null = no line). Every name must be a TA98 Latin term or
  official Latin synonym; build.py stops otherwise. Numbered bones (costa VI, vertebra thoracica
  VIII, os metacarpi III) and teeth are rules in build.py, listed in REPORT.md.
- Where TA98 reordered words (m. radialis brevis extensor carpi), the TA precursor term with the
  same words in the usual order is shown (musculus extensor carpi radialis brevis).
- Abbreviations are written out (lig. -> ligamentum, m. -> musculus), TA's bracketed codes dropped.
- No line where TA98 has no term: dental grooves/pits, tooth thirds, cephalometric points, bone
  histology, tarsal facets, occlusion terms. Never invent one.
