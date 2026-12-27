#!/usr/bin/env bash
# Downloads the file phoible_base_rates.py reads and checks its SHA-256 sum. Data files are not committed.
#   PHOIBLE: phoible/dev data/phoible.csv at commit 614c823 (PHOIBLE 2.0 with fixes to 2026-09-08).
#            phoible.org states CC BY-SA 3.0 for the data.
# Usage: fetch.sh <dir>  (creates <dir>/phoible; about 26 MB)
set -euo pipefail

out=${1:?usage: fetch.sh <dir>}
mkdir -p "$out/phoible"

phoible=https://raw.githubusercontent.com/phoible/dev/614c823cdf76127550fb2180bdf27a051c2972d5/data
curl -sSfL -o "$out/phoible/phoible.csv" "$phoible/phoible.csv"

sha256sum -c - <<SUMS
0816e698563b68ec6a309bab404a06dfb221d4334aa5ffcbc0c18f2bd01844b8  $out/phoible/phoible.csv
SUMS
