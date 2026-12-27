#!/usr/bin/env bash
# Downloads the files morphology_counts.py and consequences_counts.py read and checks their SHA-256 sums. Data files
# are not committed.
#   WALS v2020.6: cldf-datasets/wals cldf/{values,codes,languages,parameters}.csv at tag v2020.6 (commit 81298aa),
#            CC BY 4.0.
#   Grambank v1.0.3: grambank/grambank cldf/{values,languages,parameters,codes}.csv at tag v1.0.3 (commit 7ae000c,
#            DOI 10.5281/zenodo.7844558), CC BY 4.0.
#   Fusion scores of Skirgård et al. 2023: grambank/grambank-analysed
#            R_grambank/output/fusion_score/fusion_score.tsv at commit fc99131, the last change to the published output
#            tables (2023-08-28). Read only to check the scores morphology_counts.py recomputes.
# Usage: fetch.sh <dir>  (creates <dir>/wals, grambank and grambank-analysed; about 56 MB)
set -euo pipefail

out=${1:?usage: fetch.sh <dir>}
mkdir -p "$out/wals" "$out/grambank" "$out/grambank-analysed"

wals=https://raw.githubusercontent.com/cldf-datasets/wals/81298aa26d01fdc11b769bcc7fa87ad9e43d7ccd/cldf
for file in values.csv codes.csv languages.csv parameters.csv; do
  curl -sSfL -o "$out/wals/$file" "$wals/$file"
done

grambank=https://raw.githubusercontent.com/grambank/grambank/7ae000cf740f93cdb3e4ec67010668d6795337a9/cldf
for file in values.csv languages.csv parameters.csv codes.csv; do
  curl -sSfL -o "$out/grambank/$file" "$grambank/$file"
done

analysed=https://raw.githubusercontent.com/grambank/grambank-analysed/fc99131c5df9c297e9920334231f3422871ca177/R_grambank
curl -sSfL -o "$out/grambank-analysed/fusion_score.tsv" "$analysed/output/fusion_score/fusion_score.tsv"

sha256sum -c - <<SUMS
2d672f80dbe8cf1839061af0301650bde60c326bbb486835c93ab7304b5b06cd  $out/wals/values.csv
88c402d840ddeaf08545aea8395b593e9a1c44fe18353306a01dc839ea6a49b9  $out/wals/codes.csv
10e0742f158dadd4ef9484797ef7606a337306ee49a110a58c8e658826d3290e  $out/wals/languages.csv
8f84ecf07e67ec59a750c52544cc2654e461a1ff6fed44bd4a7259579c7cd894  $out/wals/parameters.csv
b5ad64804fb092496c4447938a1a5143f502c95e0799833db97b064c13d22363  $out/grambank/values.csv
25042195d5fb84806fba3877fd47ad47b4946c84e32a822adcf5bb4832a5b416  $out/grambank/languages.csv
ff5a675e6e2417b6e1746230b6649429be688f4e16df0da99bbabe4eff52dc80  $out/grambank/parameters.csv
cdcf17f53d56c6b58d52a76cb82c77fe6fd919abb3b9ac836c80f97c537f3263  $out/grambank/codes.csv
0136a030dee2343fc21e631be473398ff2b3c0ac3a07749ce644f08e035deb13  $out/grambank-analysed/fusion_score.tsv
SUMS
