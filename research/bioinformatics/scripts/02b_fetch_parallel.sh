#!/usr/bin/env bash
# Parallel (3 workers) curl fetch of Europe PMC full-text XML; skips files already present.
# Usage: bash scripts/02b_fetch_parallel.sh raw/search/candidates.json raw/xml
set -u
CANDS=$1; OUT=$2
python -I -c "import json,sys; [print(r['ftid']) for r in json.load(open(sys.argv[1],encoding='utf-8'))]" "$CANDS" | tr -d '\r' > "$OUT/../ids.txt"
fetch() {
  id=$1; out=$2
  f="$out/$id.xml"
  if [ -s "$f" ] && [ $(wc -c < "$f") -gt 2000 ]; then return; fi
  curl -sS --retry 3 --retry-delay 5 --max-time 120 -A "paper-structure-research/0.1" -o "$f" \
    "https://www.ebi.ac.uk/europepmc/webservices/rest/$id/fullTextXML" || echo "FAIL $id"
  sleep 0.3
}
export -f fetch
xargs -P 3 -I{} bash -c 'fetch "$@"' _ {} "$OUT" < "$OUT/../ids.txt"
echo "files: $(ls "$OUT" | wc -l)"
