#!/usr/bin/env bash
# Downloads the files wals_alignment.py and grambank_flagging.py read and checks their SHA-256 sums. Data files are not
# committed.
#   WALS v2020.6: cldf-datasets/wals cldf/{values,codes}.csv (commit 81298aa), CC BY 4.0.
#   Grambank v1.0.3: grambank/grambank cldf/{values,languages}.csv at tag v1.0.3 (commit 7ae000c,
#            DOI 10.5281/zenodo.7844558), CC BY 4.0.
# Usage: fetch.sh <dir>  (creates <dir>/wals and grambank; about 55 MB)
set -euo pipefail

out=${1:?usage: fetch.sh <dir>}
mkdir -p "$out/wals" "$out/grambank"

wals=https://raw.githubusercontent.com/cldf-datasets/wals/81298aa26d01fdc11b769bcc7fa87ad9e43d7ccd/cldf
for file in values.csv codes.csv; do
  curl -sSfL -o "$out/wals/$file" "$wals/$file"
done

grambank=https://raw.githubusercontent.com/grambank/grambank/7ae000cf740f93cdb3e4ec67010668d6795337a9/cldf
for file in values.csv languages.csv; do
  curl -sSfL -o "$out/grambank/$file" "$grambank/$file"
done

sha256sum -c - <<SUMS
2d672f80dbe8cf1839061af0301650bde60c326bbb486835c93ab7304b5b06cd  $out/wals/values.csv
88c402d840ddeaf08545aea8395b593e9a1c44fe18353306a01dc839ea6a49b9  $out/wals/codes.csv
b5ad64804fb092496c4447938a1a5143f502c95e0799833db97b064c13d22363  $out/grambank/values.csv
25042195d5fb84806fba3877fd47ad47b4946c84e32a822adcf5bb4832a5b416  $out/grambank/languages.csv
SUMS
