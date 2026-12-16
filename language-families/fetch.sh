#!/usr/bin/env bash
# Downloads the files family_counts.py reads and checks their SHA-256 sums. Data files are not committed.
#   IE-CoR v1.2.1: lexibank/iecor cldf/{forms,cognates,cognatesets,loans,languages,parameters,clades}.csv (commit
#            dd1ebc9, DOI 10.5281/zenodo.23183358). CC BY 4.0.
#   Lexibank 2 (lexibank/lexibank-analysed), release v2.2 (commit 46a2c4c, DOI 10.5281/zenodo.20712996):
#            cldf/forms.csv.zip, cldf/languages.csv, cldf/concepts.csv. CC BY 4.0 for the collection; source datasets
#            carry their own licences (see family_counts.py).
#   Glottolog 5.3: glottolog/glottolog-cldf cldf/languages.csv at tag v5.3 (commit 072ca0d), CC BY 4.0.
#   Glottolog 5.4: the same file at tag v5.4 (commit 84977fc), CC BY 4.0; only to show what changed.
# Usage: fetch.sh <dir>  (creates <dir>/iecor, lexibank, glottolog and glottolog-5.4; about 72 MB)
set -euo pipefail

out=${1:?usage: fetch.sh <dir>}
mkdir -p "$out/iecor" "$out/lexibank" "$out/glottolog" "$out/glottolog-5.4"

iecor=https://raw.githubusercontent.com/lexibank/iecor/dd1ebc997bc38c824fb18a1ef234bbf2c229420b/cldf
for file in forms.csv cognates.csv cognatesets.csv loans.csv languages.csv parameters.csv clades.csv; do
  curl -sSfL -o "$out/iecor/$file" "$iecor/$file"
done

lexibank=https://raw.githubusercontent.com/lexibank/lexibank-analysed/46a2c4c63ae2cbb698cfd5ceb34cfee613eba8c4/cldf
for file in forms.csv.zip languages.csv concepts.csv; do
  curl -sSfL -o "$out/lexibank/$file" "$lexibank/$file"
done

glottolog=https://raw.githubusercontent.com/glottolog/glottolog-cldf
curl -sSfL -o "$out/glottolog/languages.csv" "$glottolog/072ca0d0410039fb8b779be8fc165bac575d2cda/cldf/languages.csv"
curl -sSfL -o "$out/glottolog-5.4/languages.csv" "$glottolog/84977fcab99ddca540550ba99984a32e908a7fcf/cldf/languages.csv"

sha256sum -c - <<SUMS
055ce127b4033d6b96f5589228bf9a63b20564a0c0d19e5b9e97fe80b1a77202  $out/iecor/forms.csv
08473d6c668d266cb2477d2941a18563b219e8979d9b7e38a87b243b22a7fd34  $out/iecor/cognates.csv
983e3bd5d1f1dc5b834d449a627b0cd7a0722946cf7915aa6c8522883d26d850  $out/iecor/cognatesets.csv
9ff104f0b5a2f6f9d65d2ed7c0e293aa09cdb70674a38b1a250c3340e0ba7c26  $out/iecor/loans.csv
f46b326b117c7d0c5fba53225c4003c97f754e84549fb79495cc7daece0e8836  $out/iecor/languages.csv
659f799cca4cc76ee12e8d7388de57cc8d8b72553de24db479bb029a2215c0ea  $out/iecor/parameters.csv
7174a3cb7b69c5632edbdd6fb333ccad704c11e1b51b402407af99d835c797b6  $out/iecor/clades.csv
ec63a2ac7ea5da96c4b7ff3b1b75b0c5b5f181de9c153843d747b8b9ba2522df  $out/lexibank/forms.csv.zip
324471478232de35c6d2840abd1e56fa602ea3fa5038b7da9e9e272678b19e42  $out/lexibank/languages.csv
1f598454f4fff8dcaad133e4530cc42ab48e32ce0e8607e385988a45388aca2d  $out/lexibank/concepts.csv
1a50a393bc81568b656f9522be18aa4f80f38e94309ba6c863d583234adfbb89  $out/glottolog/languages.csv
ecadbfd440f3d0c28182f676b7e49c6e38fd3d40774c7ae3d90bf28ca137fe90  $out/glottolog-5.4/languages.csv
SUMS
