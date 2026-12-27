#!/usr/bin/env bash
# Downloads the concept lists overlap.py reads and checks their SHA-256 sums. Data files are not committed.
#   Concepticon 3.4.0: concepticon/concepticon-data concepticondata/conceptlists/<list>.tsv at tag v3.4.0 (commit
#            918bc44, DOI 10.5281/zenodo.14923393), sixteen lists. CC BY 4.0.
# Usage: fetch.sh <dir>  (creates <dir>/concepticon; under 1 MB)
set -euo pipefail

out=${1:?usage: fetch.sh <dir>}
mkdir -p "$out/concepticon"

concepticon=https://raw.githubusercontent.com/concepticon/concepticon-data/918bc44e123952a6ab5733be36c2d463799c23b4/concepticondata/conceptlists
for list in \
  Swadesh-1955-100 Wiktionary-2003-207 Dolgopolsky-1964-15 Yakhontov-1956-35 Kassian-2010-116 \
  Starostin-2010-50 Holman-2008-40 Tadmor-2009-100 Pagel-2013-23 Blust-2008-210 Matisoff-1978-200 \
  Goddard-2011-63 Buck-1949-1110 Key-2016-1310 Haspelmath-2009-1460 Snider-2004-1700; do
  curl -sSfL -o "$out/concepticon/$list.tsv" "$concepticon/$list.tsv"
done

sha256sum -c - <<SUMS
1ce003eccf51d0d991b7634a5dec77826fe60ae15a6dab6b0cc86f38e2b77f8f  $out/concepticon/Swadesh-1955-100.tsv
ff7e8a0307e7cca7f33524eae213889b923c6de8fa4d45a0c59d6560801c06bf  $out/concepticon/Wiktionary-2003-207.tsv
145d8cf45053c9ac5abdf9cadeece079b10748e6eeb19b885c4ef08acbaf018c  $out/concepticon/Dolgopolsky-1964-15.tsv
12327017a672ad1c171b1e6a3217515fc4e908f4ee558877ef180cf02a09587a  $out/concepticon/Yakhontov-1956-35.tsv
391ea494b5910b97457fe57476e606bb17c151320bed1f2fb6e47b85bcefd67d  $out/concepticon/Kassian-2010-116.tsv
a45c1fadcf632ff674d295f472c0512b069c52e869090a08e8ebcdcf6a1e14a7  $out/concepticon/Starostin-2010-50.tsv
b47181429d1d20bd482105364f2661e8cd8539030974b50557490dbd82466493  $out/concepticon/Holman-2008-40.tsv
669d45c92b9a06a3831280aed2cb7488c3d99e836144f8e49b0a4116b6513348  $out/concepticon/Tadmor-2009-100.tsv
12ab2e59a67276e598c837a7ef503e44d44363b75abe07b5c05c570193178417  $out/concepticon/Pagel-2013-23.tsv
5f70f36b9cb4b0efc19a22700c14af06311e918e19aa361b9b0efaae899abf38  $out/concepticon/Blust-2008-210.tsv
1b3a31bc83161127efee6c3c5641ab1b24d5eb2944b92f1c49c91747f11acf6d  $out/concepticon/Matisoff-1978-200.tsv
b5c7e400c834a980df913d84ebcf257e54cb6c53ce50b377ba520416b29850de  $out/concepticon/Goddard-2011-63.tsv
1920b9318dd640ac219b62887324b0a987ee06bfd2d8114cdee2a51bb6f58aa7  $out/concepticon/Buck-1949-1110.tsv
5011f9a27087a561919b1fa273215df3e11ab7a05bc9da07797554a2c81cff24  $out/concepticon/Key-2016-1310.tsv
5160fc3cb86e5f35f57d33b3316c097c83c455bf6d9ad312990778676b0a4895  $out/concepticon/Haspelmath-2009-1460.tsv
e02fa075db7faa3077650ef6afc66a22d202abbcad1e025ae55a9728443cdee6  $out/concepticon/Snider-2004-1700.tsv
SUMS
