#!/usr/bin/env bash
# Downloads the files wals_universals.py reads and checks their SHA-256 sums. Data files are not committed.
#   WALS v2020.6: cldf-datasets/wals cldf/{values,codes,languages,parameters}.csv at tag v2020.6 (commit 81298aa),
#            CC BY 4.0.
# Usage: fetch.sh <dir>  (creates <dir>/wals; about 5 MB)
set -euo pipefail

out=${1:?usage: fetch.sh <dir>}
mkdir -p "$out/wals"

wals=https://raw.githubusercontent.com/cldf-datasets/wals/81298aa26d01fdc11b769bcc7fa87ad9e43d7ccd/cldf
for file in values.csv codes.csv languages.csv parameters.csv; do
  curl -sSfL -o "$out/wals/$file" "$wals/$file"
done

sha256sum -c - <<SUMS
2d672f80dbe8cf1839061af0301650bde60c326bbb486835c93ab7304b5b06cd  $out/wals/values.csv
88c402d840ddeaf08545aea8395b593e9a1c44fe18353306a01dc839ea6a49b9  $out/wals/codes.csv
10e0742f158dadd4ef9484797ef7606a337306ee49a110a58c8e658826d3290e  $out/wals/languages.csv
8f84ecf07e67ec59a750c52544cc2654e461a1ff6fed44bd4a7259579c7cd894  $out/wals/parameters.csv
SUMS
