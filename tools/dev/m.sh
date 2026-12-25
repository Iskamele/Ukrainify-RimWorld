#!/bin/zsh
# m.sh <pack> ...: lint, batch, merge packs of local/packs
cd "${0:A:h}/../.."
for n in "$@"; do P=local/packs/$n; python3 tools/pack.py lint $P.json $P.tsv && python3 tools/pack.py batch $P.json $P.tsv > $P.batch && python3 tools/merge.py $P.batch --status ai && echo "merged $n"; done
