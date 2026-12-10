#!/usr/bin/env bash
# Downloads the files syllable_counts.py and syllable_figures.py read and checks their SHA-256 sums. Data files are
# not committed.
#   PHOIBLE: phoible/dev data/phoible.csv at commit 614c823 (PHOIBLE 2.0 with fixes to 2026-09-08).
#            phoible.org states CC BY-SA 3.0 for the data.
#   Glottolog 5.3: glottolog/glottolog-cldf cldf/languages.csv at tag v5.3 (commit 072ca0d), CC BY 4.0.
#   WALS v2020.6: cldf-datasets/wals cldf/{values,languages,codes}.csv (commit 81298aa), CC BY 4.0.
#   Phonotacticon 1.0 (Joo & Hsu): Zenodo record 10623743 (DOI 10.5281/zenodo.10623743), Phonotacticon1_0.csv,
#            CC BY 4.0. The CLDF segmentation of the same data, cldf/{sequences,languages}.csv in
#            ianjoo/Phonotacticon at commit 7533501, serves as a check of our own segmentation.
#   Lexibank 2 (lexibank/lexibank-analysed), release v2.2 (commit 46a2c4c, DOI 10.5281/zenodo.20712996):
#            cldf/forms.csv.zip, cldf/languages.csv, cldf/phonology-values.csv. CC BY 4.0 for the collection;
#            source datasets carry their own licences (see syllable_counts.py).
#   Natural Earth 1:110m land: nvkelso/natural-earth-vector geojson/ne_110m_land.geojson at commit ca96624, public
#            domain.
# Usage: fetch.sh <dir>  (creates <dir>/phoible, glottolog, wals, phonotacticon, lexibank and ne)
set -euo pipefail

out=${1:?usage: fetch.sh <dir>}
mkdir -p "$out/phoible" "$out/glottolog" "$out/wals" "$out/phonotacticon" "$out/lexibank" "$out/ne"

phoible=https://raw.githubusercontent.com/phoible/dev/614c823cdf76127550fb2180bdf27a051c2972d5/data
curl -sSfL -o "$out/phoible/phoible.csv" "$phoible/phoible.csv"

glottolog=https://raw.githubusercontent.com/glottolog/glottolog-cldf/072ca0d0410039fb8b779be8fc165bac575d2cda/cldf
curl -sSfL -o "$out/glottolog/languages.csv" "$glottolog/languages.csv"

wals=https://raw.githubusercontent.com/cldf-datasets/wals/81298aa26d01fdc11b769bcc7fa87ad9e43d7ccd/cldf
for file in values.csv languages.csv codes.csv; do
  curl -sSfL -o "$out/wals/$file" "$wals/$file"
done

curl -sSfL -o "$out/phonotacticon/Phonotacticon1_0.csv" \
  "https://zenodo.org/records/10623743/files/Phonotacticon1_0.csv?download=1"
phonotacticon=https://raw.githubusercontent.com/ianjoo/Phonotacticon/75335014ba4f8a19a27636b1aadd1f89ff4800de/cldf
for file in sequences.csv languages.csv; do
  curl -sSfL -o "$out/phonotacticon/$file" "$phonotacticon/$file"
done

lexibank=https://raw.githubusercontent.com/lexibank/lexibank-analysed/46a2c4c63ae2cbb698cfd5ceb34cfee613eba8c4/cldf
for file in forms.csv.zip languages.csv phonology-values.csv; do
  curl -sSfL -o "$out/lexibank/$file" "$lexibank/$file"
done

curl -sSfL -o "$out/ne/ne_110m_land.geojson" \
  "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/ca96624a56bd078437bca8184e78163e5039ad19/geojson/ne_110m_land.geojson"

sha256sum -c - <<SUMS
0816e698563b68ec6a309bab404a06dfb221d4334aa5ffcbc0c18f2bd01844b8  $out/phoible/phoible.csv
1a50a393bc81568b656f9522be18aa4f80f38e94309ba6c863d583234adfbb89  $out/glottolog/languages.csv
2d672f80dbe8cf1839061af0301650bde60c326bbb486835c93ab7304b5b06cd  $out/wals/values.csv
10e0742f158dadd4ef9484797ef7606a337306ee49a110a58c8e658826d3290e  $out/wals/languages.csv
88c402d840ddeaf08545aea8395b593e9a1c44fe18353306a01dc839ea6a49b9  $out/wals/codes.csv
262d0628dfde1b6dad81c889882971fc25f98a4f34b0c0bfc8a70f5544b5013f  $out/phonotacticon/Phonotacticon1_0.csv
a2c0408607421dad5bd7acedb53baf07abe525b21f9705df2ac17ec8acd7debe  $out/phonotacticon/sequences.csv
5ae705d33952f4a4c27830f6d0295a15dff54623c0fcd081f01df87a8bb519be  $out/phonotacticon/languages.csv
ec63a2ac7ea5da96c4b7ff3b1b75b0c5b5f181de9c153843d747b8b9ba2522df  $out/lexibank/forms.csv.zip
324471478232de35c6d2840abd1e56fa602ea3fa5038b7da9e9e272678b19e42  $out/lexibank/languages.csv
c803c15ee595ab9b01541733b9576b50d5e21a60b3a2a6ee28ee6e66e1981b93  $out/lexibank/phonology-values.csv
9e0729ee253ca7d7a5c4ae9395fb1902264c5377c52e224d13dd85010e2835d9  $out/ne/ne_110m_land.geojson
SUMS
