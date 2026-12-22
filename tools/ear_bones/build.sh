#!/bin/sh
# Steps 3 to 5 of README.md: the content of the ear bones. $1: ta98.sqlite (github.com/mhalle/ta98-sqlite)
set -e
cd "$(dirname "$0")/../.."
python3 tools/ear_bones/build_content.py
python3 tools/ear_bones/landmarks.py
python3 tools/ear_bones/build_content.py
python3 -I tools/latin_names/match.py "$1" . | tail -1 | cut -c1-200
python3 -I tools/latin_names/build.py "$1" | tail -3 | cut -c1-300
python3 tools/relations/painted.py | tail -1 | cut -c1-200
python3 tools/relations/names.py | tail -1 | cut -c1-200
node tools/relations/across.mjs | tail -1 | cut -c1-200
node tools/relations/check.mjs | tail -1
