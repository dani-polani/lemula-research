#!/usr/bin/env bash
# Downloads the files inventory_counts.py and inventory_figures.py read and checks their SHA-256 sums. Data files are
# not committed.
#   PHOIBLE: phoible/dev data/phoible.csv at commit 614c823 (PHOIBLE 2.0 with fixes to 2026-09-08).
#            phoible.org states CC BY-SA 3.0 for the data.
#   Glottolog 5.3: glottolog/glottolog-cldf cldf/languages.csv at tag v5.3 (commit 072ca0d), CC BY 4.0.
#   WALS v2020.6: cldf-datasets/wals cldf/{values,languages,codes}.csv (commit 81298aa), CC BY 4.0.
#   UPSID codes to IPA: phoible/dev raw-data/UPSID/UPSID_IPA_correspondences.tsv at commit 614c823.
#   CLIPS (Ng & Sleight 2023): SaraBlalockNg/fake-upsid inventories.py at commit 48f4ac1, MIT licence.
#   Natural Earth 1:110m land: nvkelso/natural-earth-vector geojson/ne_110m_land.geojson at commit ca96624, public
#   domain.
# Usage: fetch.sh <dir>  (creates <dir>/phoible, glottolog, wals, upsid, clips and ne)
set -euo pipefail

out=${1:?usage: fetch.sh <dir>}
mkdir -p "$out/phoible" "$out/glottolog" "$out/wals" "$out/upsid" "$out/clips" "$out/ne"

phoible=https://raw.githubusercontent.com/phoible/dev/614c823cdf76127550fb2180bdf27a051c2972d5/data
curl -sSfL -o "$out/phoible/phoible.csv" "$phoible/phoible.csv"

glottolog=https://raw.githubusercontent.com/glottolog/glottolog-cldf/072ca0d0410039fb8b779be8fc165bac575d2cda/cldf
curl -sSfL -o "$out/glottolog/languages.csv" "$glottolog/languages.csv"

wals=https://raw.githubusercontent.com/cldf-datasets/wals/81298aa26d01fdc11b769bcc7fa87ad9e43d7ccd/cldf
for file in values.csv languages.csv codes.csv; do
  curl -sSfL -o "$out/wals/$file" "$wals/$file"
done

curl -sSfL -o "$out/upsid/UPSID_IPA_correspondences.tsv" \
  "https://raw.githubusercontent.com/phoible/dev/614c823cdf76127550fb2180bdf27a051c2972d5/raw-data/UPSID/UPSID_IPA_correspondences.tsv"
curl -sSfL -o "$out/clips/inventories.py" \
  "https://raw.githubusercontent.com/SaraBlalockNg/fake-upsid/48f4ac1e58592493809f39f607502d7f2f368790/inventories.py"
curl -sSfL -o "$out/ne/ne_110m_land.geojson" \
  "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/ca96624a56bd078437bca8184e78163e5039ad19/geojson/ne_110m_land.geojson"

sha256sum -c - <<SUMS
0816e698563b68ec6a309bab404a06dfb221d4334aa5ffcbc0c18f2bd01844b8  $out/phoible/phoible.csv
1a50a393bc81568b656f9522be18aa4f80f38e94309ba6c863d583234adfbb89  $out/glottolog/languages.csv
2d672f80dbe8cf1839061af0301650bde60c326bbb486835c93ab7304b5b06cd  $out/wals/values.csv
10e0742f158dadd4ef9484797ef7606a337306ee49a110a58c8e658826d3290e  $out/wals/languages.csv
88c402d840ddeaf08545aea8395b593e9a1c44fe18353306a01dc839ea6a49b9  $out/wals/codes.csv
abd73cfed42ea89726d00e205be8f4648a44b14e3f9206ac56ae47d902b1d93f  $out/upsid/UPSID_IPA_correspondences.tsv
214db45c17531067043cf3a5b5f2eb82156eda2b2325de1aabba9249e376ff4d  $out/clips/inventories.py
9e0729ee253ca7d7a5c4ae9395fb1902264c5377c52e224d13dd85010e2835d9  $out/ne/ne_110m_land.geojson
SUMS
