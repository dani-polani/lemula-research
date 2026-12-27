#!/usr/bin/env bash
# Downloads the files case_counts.py, case_shares.py and case_map.py read and checks their SHA-256 sums. Data files are
# not committed.
#   WALS v2020.6: cldf-datasets/wals cldf/{values,codes,languages,parameters}.csv (commit 81298aa), CC BY 4.0.
#   Grambank v1.0.3: grambank/grambank cldf/{values,languages,parameters}.csv at tag v1.0.3 (commit 7ae000c,
#            DOI 10.5281/zenodo.7844558), CC BY 4.0.
#   Universal Dependencies 2.19: the train, dev and test files of 18 treebanks, each pinned to the commit of its r2.19
#            tag. Every treebank used is CC BY-SA 4.0 (README of each repository). Left out: treebanks under licences
#            that bar commercial use (Hungarian-Szeged, Estonian-EDT and -EWT, Basque-BDT, Hindi-HDTB); Hindi-PUD,
#            whose Case values are not documented; Komi-Zyrian, whose value names differ from the general ones;
#            Buryat-BDT, with no documentation of its cases; Chukchi-HSE, with no Case feature on nouns; Moksha-JR,
#            too small beside Erzya-JR.
#   Natural Earth 1:110m land: nvkelso/natural-earth-vector geojson/ne_110m_land.geojson at commit ca96624, public
#            domain. Only the map reads it.
# Usage: fetch.sh <dir>  (creates <dir>/wals, grambank, ud and ne; about 240 MB)
set -euo pipefail

out=${1:?usage: fetch.sh <dir>}
mkdir -p "$out/wals" "$out/grambank" "$out/ud" "$out/ne"

wals=https://raw.githubusercontent.com/cldf-datasets/wals/81298aa26d01fdc11b769bcc7fa87ad9e43d7ccd/cldf
for file in values.csv codes.csv languages.csv parameters.csv; do
  curl -sSfL -o "$out/wals/$file" "$wals/$file"
done

grambank=https://raw.githubusercontent.com/grambank/grambank/7ae000cf740f93cdb3e4ec67010668d6795337a9/cldf
for file in values.csv languages.csv parameters.csv; do
  curl -sSfL -o "$out/grambank/$file" "$grambank/$file"
done

# repository, commit of tag r2.19, file prefix, splits
while read -r repo commit prefix splits; do
  for split in ${splits//,/ }; do
    file="$prefix-ud-$split.conllu"
    curl -sSfL -o "$out/ud/$file" "https://raw.githubusercontent.com/UniversalDependencies/$repo/$commit/$file"
  done
done <<'TREEBANKS'
UD_Finnish-TDT a4966aac577d75ee43887c22b22d9522fb0a9caa fi_tdt train,dev,test
UD_North_Sami-Giella 225a5e66d1f6fc35cfae9ba4d94def048e02f122 sme_giella train,test
UD_Erzya-JR 4dd3295968a6df912c33d366a78296ad3a56ae5a myv_jr train,test
UD_Turkish-BOUN 0def94a229dcbc28d32192b0138b560c075c6d87 tr_boun train,dev,test
UD_Uyghur-UDT 98311aaf890dbccf1702266bcbd6081ea7bf3a28 ug_udt train,dev,test
UD_Kazakh-KTB 52c07f5dbfec2855ce4ddc322220a5dd21dbc661 kk_ktb train,test
UD_Georgian-GLC ab9ba99f6ab9e3af254920486d003afacfd05940 ka_glc train,dev,test
UD_Armenian-ArmTDP 81bf2c0abaa186753b4e10c9dc8d31390274f1b7 hy_armtdp train,dev,test
UD_Kurmanji-MG b204f79bfd1bd69f720ae85f4601004a3cce22f9 kmr_kurmanji train,test
UD_Sanskrit-Vedic fb2ffc939af77408cbaa9ebc1962503b83452e25 sa_vedic train,dev,test
UD_Latin-CIRCSE 5fff3a77c4386006e7e0f0db8dd6fd5c0f4d7523 la_circse train,dev,test
UD_Latin-LLCT ea247fcae4a9eff57fc44f91b8c2848a4a6f26cf la_llct train,dev,test
UD_Lithuanian-ALKSNIS e1b2267cd00787e4965e16e06ee27df645f4cdad lt_alksnis train,dev,test
UD_Russian-GSD 486a9c07204286d630944a905bdf854a6f471f20 ru_gsd train,dev,test
UD_Croatian-SET 9a49ebed4310ae8ed16b477cc8d2ca3f567160c7 hr_set train,dev,test
UD_Icelandic-Modern 649ff840340c4716a8db47bfbc182ab6918378da is_modern train,dev,test
UD_German-GSD 81d8c3612a88f5867fd089e9c0a5466ef230078b de_gsd train,dev,test
UD_Romanian-RRT a654775d0b273f12169d8db623c8913c1433af75 ro_rrt train,dev,test
TREEBANKS

curl -sSfL -o "$out/ne/ne_110m_land.geojson" \
  "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/ca96624a56bd078437bca8184e78163e5039ad19/geojson/ne_110m_land.geojson"

sha256sum -c - <<SUMS
2d672f80dbe8cf1839061af0301650bde60c326bbb486835c93ab7304b5b06cd  $out/wals/values.csv
88c402d840ddeaf08545aea8395b593e9a1c44fe18353306a01dc839ea6a49b9  $out/wals/codes.csv
10e0742f158dadd4ef9484797ef7606a337306ee49a110a58c8e658826d3290e  $out/wals/languages.csv
8f84ecf07e67ec59a750c52544cc2654e461a1ff6fed44bd4a7259579c7cd894  $out/wals/parameters.csv
b5ad64804fb092496c4447938a1a5143f502c95e0799833db97b064c13d22363  $out/grambank/values.csv
25042195d5fb84806fba3877fd47ad47b4946c84e32a822adcf5bb4832a5b416  $out/grambank/languages.csv
ff5a675e6e2417b6e1746230b6649429be688f4e16df0da99bbabe4eff52dc80  $out/grambank/parameters.csv
01e8e674973592747ffe9a8c77fcf9d2f5936a8484e731ad4f76254318a8952c  $out/ud/de_gsd-ud-dev.conllu
595070aa50b706a91dc66f17c296f7a9a25cbc75269f177c27680fb1c21528ab  $out/ud/de_gsd-ud-test.conllu
6cb1b600029292fb7bf60531a1d6d7824544791d732c0f7abae8102a2ac337bf  $out/ud/de_gsd-ud-train.conllu
e4c0f4d3afc4a66b71a64756d62f900d1e4c3b58d9bc548dea330f12f15d89b0  $out/ud/fi_tdt-ud-dev.conllu
3317528f16ab74333dce44051971e1ed0d115c8ffa1359a20f3bddb8e63498ee  $out/ud/fi_tdt-ud-test.conllu
07217d128d3752e61f1249c1e57de402ca17b31d2fba479d4f857ff78e28b40d  $out/ud/fi_tdt-ud-train.conllu
2e35eacb1790428860bb0ab4d7ff2b9537146d53093e72e4a4ce4e7f512ff2d4  $out/ud/hr_set-ud-dev.conllu
9d766b171f4fa06c8e6da5d1d1712cf763d80d294f45b92ae96ef4c6e6c649e5  $out/ud/hr_set-ud-test.conllu
c52be3eedff5bc7b5e2175a8e57f64853f344a0c19870c52d914c7ad238ad8cb  $out/ud/hr_set-ud-train.conllu
968d15cd466d4601dea675b135f4ba7b72cd94e30c67b408c26f69fb463f8788  $out/ud/hy_armtdp-ud-dev.conllu
1d8e20312013ddf277e789ec961104fd3de981cd1fcb8087796f22b43ae354a6  $out/ud/hy_armtdp-ud-test.conllu
ff3a446b751d56668a9e40ce8490d297b62fc31164ccf94e8baea10f87697987  $out/ud/hy_armtdp-ud-train.conllu
69f65bfeec6467af1875ef2520d9b2b2749815dcc11e6ddadaa3eb3c31c4f51b  $out/ud/is_modern-ud-dev.conllu
d746fdc1c4ea1aea83e9136293aca2b57028e8fbb43229d3d57ba5cb4fcbc412  $out/ud/is_modern-ud-test.conllu
dd8f3f9aeaef70a46b392392739375a25ea1638550087c34081bfcca43a8484e  $out/ud/is_modern-ud-train.conllu
09071606f369c8481b4cf2b50249b656026e7aa368c6b5365011ce5cc0780809  $out/ud/ka_glc-ud-dev.conllu
387a0c8bba7b1d37aaac9d6461b5833840ddb8783ba344d54dfb7616d54f5bb1  $out/ud/ka_glc-ud-test.conllu
3db2b2ec574b01bc5880b6603cece9aaad52d7f625db6d3275768645dea00b5a  $out/ud/ka_glc-ud-train.conllu
706fe3d8951649a8a302fe7ebf0866f808750b67a703b0512b732eb966e4a6ed  $out/ud/kk_ktb-ud-test.conllu
6297597914a3f319db573573f927a6577c702f5fa00dcd653162aab46026aeaa  $out/ud/kk_ktb-ud-train.conllu
7b50aa2f3547642f9d1c9e737ccc33b3cad59b179a0a403a29f89b38b7047102  $out/ud/kmr_kurmanji-ud-test.conllu
12b4ba91cca2748fb4bcdca03d6fb31c8792ee5e649b17f3209c68abd9ad17db  $out/ud/kmr_kurmanji-ud-train.conllu
b9d9b609841e630c86a582b1679a220b92edc7e4ed1b7d88d6e2fb132196e414  $out/ud/la_circse-ud-dev.conllu
f492948f750925f597fd0cb8054e20bd6e628d75737cf0065259ca81f0f6a1cb  $out/ud/la_circse-ud-test.conllu
56d92508d9d1a7d29f32ad4cdde79377b04f78a0392cfdee2235d99eee44ee6e  $out/ud/la_circse-ud-train.conllu
040457f2e47265a5676c83ce236e1d625af41eda8f779812841e8ba84e28480c  $out/ud/la_llct-ud-dev.conllu
81d9f57de66d83303ad4df54a60cd445ac089b50070d369831a632b4cf948e64  $out/ud/la_llct-ud-test.conllu
c2a5d35cbec2c93e9772a8bbddbf963c7f438570a430e316bc47071214012d51  $out/ud/la_llct-ud-train.conllu
663efe80a2e0d00b24a23b3ed62a442de22b1446c5b65b98cc2b895c8203a9fe  $out/ud/lt_alksnis-ud-dev.conllu
ee504cb91657edef65a35b567381724f21143b7dc7cee9e79c3a2b218ba70c21  $out/ud/lt_alksnis-ud-test.conllu
c52e4add685641ed585f85e792c93aa74784d8f985fbdc21b9621ae0e1b16c87  $out/ud/lt_alksnis-ud-train.conllu
bfb777baebab6df3bce736f44b1934d6e44b7e09a61fe925ecf7d850fb248908  $out/ud/myv_jr-ud-test.conllu
c067e2ea0b03c3473c879f253a9ce7e5c0303a4a8c4380837a45788b7490150c  $out/ud/myv_jr-ud-train.conllu
b81e3848e9e9fb06afd32867a8795208edc3305df981aedc361c8273dc84a3bf  $out/ud/ro_rrt-ud-dev.conllu
32a2f7b9fc82c1e82d9959ce8c5ec7b7840f725177aa06b497b51f6834801989  $out/ud/ro_rrt-ud-test.conllu
15c7a90a45f8a7ae809c09f6ec9cf2250bf4cf323cf0cbfcda7cfc4dbac4ea19  $out/ud/ro_rrt-ud-train.conllu
c83c6910d30e285adc3981693b03b360059367f18377fe0b95734a12b0a4f904  $out/ud/ru_gsd-ud-dev.conllu
f0154fdc5a057de719bee82ae753bce2aba9ec99873d2aff4ae6c55310374c13  $out/ud/ru_gsd-ud-test.conllu
f434e52cdc24a154df0de850b86ea0fc829d51f11d33211fa09753d3e3a35584  $out/ud/ru_gsd-ud-train.conllu
f103e93cea236173afe93652c1ed251bc1dd2716c230ab95eab31a8090527871  $out/ud/sa_vedic-ud-dev.conllu
242546c3d6709c7c30d9c443039eb1483bc6d8f45b4873f821b60c19756cce43  $out/ud/sa_vedic-ud-test.conllu
05829c606047956b25aa6ebbd1fd2b11255ed04840fb90c3661f102b556c791d  $out/ud/sa_vedic-ud-train.conllu
b276ad5df5cad1b11412cbab1d89a8bf6e3983cddcf3c62140912c0a0bde0ecc  $out/ud/sme_giella-ud-test.conllu
2da7620d329d6974f4fa4c313bde62780544ed1a0d0351b02d8999543a97dbf3  $out/ud/sme_giella-ud-train.conllu
b3531bb26337b3ef258796e6948d2c3469e71704613b9373cd87f341409e2d8d  $out/ud/tr_boun-ud-dev.conllu
c7f234f6a7c1b7025f8cab9025239286836e971b653fb1dd3f266a84ac74dbeb  $out/ud/tr_boun-ud-test.conllu
ae54aef82e69cb7ccc54703a07e2ebcde66c2e4453a5debfac1eb78dfed60e9f  $out/ud/tr_boun-ud-train.conllu
c2a7762b3383c756e512027891325330b5c6c25dc16bd045fa148f46d2c9ef5a  $out/ud/ug_udt-ud-dev.conllu
fd314c6478d00be84d843ba1a83b017b5cd4d7c7f3edb805644cd910b198327d  $out/ud/ug_udt-ud-test.conllu
4e3c06c276cb4012612e08ad69fb2cc973111bac90c3ced9f9aab7e65aa6c083  $out/ud/ug_udt-ud-train.conllu
9e0729ee253ca7d7a5c4ae9395fb1902264c5377c52e224d13dd85010e2835d9  $out/ne/ne_110m_land.geojson
SUMS
