#!/usr/bin/env bash
# Downloads the files sound_change_counts.py and phoible_base_rates.py read and checks their SHA-256 sums. Data files
# are not committed.
#   Index Diachronica v.10.2 in chridd's machine-readable conversion: html/diachronica-data and data.txt of the
#            repository chridd/diachronica at commit 0d8a979. The repository is gone from Bitbucket; Software Heritage
#            keeps both files under their SHA-256 sums. Index Diachronica is licensed CC BY-NC-SA 3.0.
#   PHOIBLE: phoible/dev data/phoible.csv at commit 614c823 (PHOIBLE 2.0 with fixes to 2026-09-08).
#            phoible.org states CC BY-SA 3.0 for the data.
# Usage: fetch.sh <dir>  (creates <dir>/diachronica and phoible; about 27 MB)
set -euo pipefail

out=${1:?usage: fetch.sh <dir>}
mkdir -p "$out/diachronica" "$out/phoible"

archive=https://archive.softwareheritage.org/api/1/content
# The archive refuses curl's default name.
client='lemula-research/1.0 (https://lemula.app)'
data_sha=a563f61346050044f0974d0a2f614799a5d62401cab39d773866030fe6037462
text_sha=c434e816d7465def01bf1a1d2bd9e41f2cd8391cd67c6491ee35b4e9c647a97c
curl -sSfL -A "$client" -o "$out/diachronica/diachronica-data" "$archive/sha256:$data_sha/raw/"
curl -sSfL -A "$client" -o "$out/diachronica/data.txt" "$archive/sha256:$text_sha/raw/"

phoible=https://raw.githubusercontent.com/phoible/dev/614c823cdf76127550fb2180bdf27a051c2972d5/data
curl -sSfL -o "$out/phoible/phoible.csv" "$phoible/phoible.csv"

sha256sum -c - <<SUMS
$data_sha  $out/diachronica/diachronica-data
$text_sha  $out/diachronica/data.txt
0816e698563b68ec6a309bab404a06dfb221d4334aa5ffcbc0c18f2bd01844b8  $out/phoible/phoible.csv
SUMS
