#!/usr/bin/env bash
set -euo pipefail
# Create the submission ZIP only AFTER recording video, adding real screenshots,
# filling contribution details, and making a real database dump.
test -f db/dumps/cse412_group44_aan_phase3.dump || { echo 'Missing real database dump: run ./scripts/create_database_dump.sh'; exit 1; }
if grep -RqE '\[PASTE|\[INSERT|\[REPLACE|\[ADD' docs/*.md; then
 echo 'Finish marked placeholders in docs before packaging'; exit 1
fi
python - <<'PY'
from pathlib import Path
p=Path('docs/VIDEO_LINK.txt')
assert p.exists() and ('youtube.com/' in p.read_text() or 'youtu.be/' in p.read_text()), 'Provide actual YouTube video URL in docs/VIDEO_LINK.txt'
PY
zip -rq ../CSE412_Group44_AAN_Phase3_FINAL.zip . -x 'venv/*' '.venv/*' '__pycache__/*' '*.pyc' '.git/*' '.env' '.DS_Store'
echo 'Created ../CSE412_Group44_AAN_Phase3_FINAL.zip'
