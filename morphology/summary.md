# Morphological types as independent parameters: counts from WALS and Grambank

A hand-written summary of the counts. Every number here comes from the generated files in `results/`:

- `wals-morphology.md`: the 17 WALS chapters (samples, overlaps, distributions by value, genus and macroarea), ten
  cross-tabulations with every cell, rare-cell languages, observed/expected ratios, Cramér's V, Spearman's rho and
  yes/no tests with genus control; the combination question with full language lists; the well-known languages
  across all chapters.
- `grambank-morphology.md`: 70 Grambank features grouped by the WALS chapter they bear on, combined features,
  bound against free marking, large-sample independence tests with family control, the combination question in
  Grambank, the fusion score (definition, check against the published file, distribution, well-known languages,
  comparison with WALS), Grambank against WALS on shared languages.

`consequences-counts.md`, what tends to go with morphological properties, has its own summary at its top.

## Summary of findings

1. The study counts 17 WALS chapters (20A, 21A, 21B, 22A, 23A, 24A, 25A, 25B, 26A, 27A, 29A, 49A, 51A, 30A, 31A,
   32A, 102A). 28A Case Syncretism is not counted. Latin is not in WALS.
2. Independence holds for most pairs, by language and by genus. Verbal synthesis does not predict the number of
   cases (Spearman's rho 0.03, n = 111; 0.05 by genus) or gender (rho 0.00, n = 113). Fusion does not predict
   exponence of TAM (Cramér's V 0.07) or verbal synthesis (V 0.15). Case and gender agreement are independent in
   both datasets (WALS rho -0.06, n = 160; Grambank 32% against 30%, V 0.02, n = 1,877).
3. Two dependencies remain. (a) None of the 16 cumulative-case languages is coded
   exclusively isolating or tonal in 20A (12 are exclusively concatenative; Plains Cree, Paiwan and Tukang Besi are
   isolating/concatenative, and 20A does not say which of the two sampled formatives is the free one; Lugbara is
   ablaut/concatenative). Only 5 exclusively isolating or tonal languages have case at all (Khasi, Lahu, Hakha
   Lai, Rapanui, Yoruba), so the test has no power. Cumulative TAM does occur with free markers (Wari', Koyra
   Chiini) and tone (Lango). (b) At the isolating extreme the features cluster: Grambank
   languages with no bound TAM and no person marking on the verb (179, in 15 families) have case on nouns in 9%
   against 55% of the rest, by family 7% against 66%, and in all 6 macroareas.
4. Analytic verb, rich case and gender. With "analytic verb" read as WALS 22A 0-3 categories, all three traits together (analytic
   verb, 6 or more cases, gender) occur in 2 of 106 languages: Kannada and Ket. Independence predicts 3.0, so the
   combination is rare because each trait is uncommon, not because the traits avoid each other. With the strict
   readings the combination is unattested: WALS 0-1 categories with 8 or more cases and gender, 0 of 106 (expected
   0.4; none of the four 0-1 languages coded for 49A has more than 2 cases); Grambank no bound TAM and no person
   marking with core and oblique case and gender agreement, 0 of 1,857 (expected 16.1). An analytic verb with case on core and oblique
   nouns is rare in Grambank: 6 languages against 53 expected.
5. Fusion score (Skirgård et al. 2023): recomputed from Grambank v1.0.3 with the published definition; the
   1,509 recomputed values match the published file (largest difference 2.2e-16). Median 0.325, range 0 to 0.654
   (Tariana). Mandarin 0.049, English 0.295, Japanese 0.303, Lezgian 0.311, Welsh 0.316, Hindi 0.364, Irish 0.379,
   Latin 0.426, Turkish 0.434, Egyptian Arabic 0.450, West Greenlandic 0.466, Russian 0.500, Swahili 0.500, Standard
   Arabic 0.519. Vietnamese and Mohawk are not scored (28% and 35% of answers missing; the cut-off is 25%).

## Distributions per chapter (short)

Languages, share of languages; "genera" = share of genera by plurality. Full tables with macroareas in
`wals-morphology.md`.

| Chapter | Sample | Distribution |
| --- | --- | --- |
| 20A fusion | 165 lg, 151 genera | exclusively concatenative 125 (76%); exclusively isolating 16 (10%); isolating/concatenative 13 (8%); ablaut/concatenative 5 (3%); exclusively tonal 3; tonal/concatenative 2; tonal/isolating 1. Africa 38% exclusively concatenative, North America 94% |
| 21A exponence, case | 162 | monoexponential 71 (44%); case + number 8 (5%); case + referentiality 6 (4%); case + TAM 2 (1%); no case 75 (46%). Cumulative = 16 of 87 languages with case (18%) |
| 21B exponence, TAM | 160 | monoexponential 127 (79%); TAM + agreement 19 (12%); + agreement + diathesis 4; + agreement + construct 1; + polarity 5; no TAM 4 |
| 22A verbal synthesis | 145, 136 genera | 0-1 categories 5 (3%: Mandarin, Vietnamese, Sango, Maybrat, Nahali); 2-3: 24 (17%); 4-5: 52 (36%); 6-7: 31 (21%); 8-9: 24 (17%); 10-11: 7 (5%); 12-13: 2 (1%). Eurasia 39% at 0-3; North America 48% at 8 or more |
| 23A locus, clause | 236 | head 71 (30%); dependent 63 (27%); double 58 (25%); none 42 (18%); other 2 |
| 24A locus, possession | 236 | head 78 (33%); dependent 98 (42%); double 22 (9%); none 32 (14%); other 6 |
| 25A whole-language locus | 236 | head 47 (20%); dependent 46 (19%); double 16 (7%); zero 6 (3%); inconsistent or other 121 (51%) |
| 25B zero marking of A and P | 235 | zero 16 (7%); non-zero 219 (93%) |
| 26A prefixing vs suffixing | 969, 407 genera | little affixation 141 (15%); strongly suffixing 406 (42%); weakly suffixing 123 (13%); equal 147 (15%); weakly prefixing 94 (10%); strong prefixing 58 (6%). Genera: 14 / 38 / 16 / 17 / 10 / 4%. Eurasia 65% strongly suffixing, 2% prefixing |
| 27A reduplication | 368 | productive full and partial 278 (76%); full only 35 (10%); none 55 (15%) |
| 29A syncretism, verbal person | 198 | no subject marking 57 (29%); syncretic 60 (30%); not syncretic 81 (41%) |
| 49A number of cases | 261, 202 genera | none 100 (38%); 2: 23 (9%); 3: 9; 4: 9; 5: 12 (5%); 6-7: 37 (14%); 8-9: 23 (9%); 10 or more: 24 (9%); borderline only 24 (9%). 6 or more: 84 (32%). No case in Papunesia 70%, Africa 56%, Eurasia 22%, Australia 12% |
| 51A position of case affixes | 1,031 | suffixes 452 (44%); prefixes 38 (4%); postpositional clitics 123 (12%); none 379 (37%); other types 39 |
| 30A number of genders | 257, 172 genera | none 145 (56%); two 50 (19%); three 26 (10%); four 12 (5%); five or more 24 (9%). No gender in Africa 22%, Papunesia 78%, North America 80% |
| 31A sex-based gender | 257 | none 145; sex-based 84 (33%); non-sex-based 28 (11%) |
| 32A gender assignment | 257 | none 145; semantic 53 (21%); semantic and formal 59 (23%) |
| 102A verbal person marking | 378 | none 82 (22%); A only 73 (19%); P only 24 (6%); A or P 6 (2%); A and P 193 (51%) |

The [universals](../universals/) study uses two of these chapters: Universal 27 (26A × 85A, 254 of 326, 78%) and
Universal 30 (102A × 69A, 213 of 247, 86%). `morphology_counts.py` recounts both with the same result.

## Independence: the cross-tabulations

Each cross covers only languages coded for both chapters. V and rho by language / with each genus weighted to 1.

| Pair | Languages (genera) | Association | What it shows |
| --- | --- | --- | --- |
| 20A fusion × 21A case exponence | 159 (146) | V 0.19 / 0.21 | Cumulative case in 12 of 67 concatenative-only case languages (18%), 4 of 15 mixed, 0 of 5 isolating or tonal (too few to test) |
| 20A fusion × 21B TAM exponence | 157 (145) | V 0.07 / 0.06 | Cumulative TAM 18% (21/115) with concatenative only, 16% (3/19) with isolating or tonal; p = 1.0 |
| 20A fusion × 22A synthesis | 137 (129) | V 0.15 / 0.16 | 6 or more categories in 44% (46/105) of concatenative-only and 40% (6/15) of isolating or tonal languages |
| 21A × 21B, case against TAM exponence | 160 (147) | V 0.14 / 0.14 | Cumulative TAM in 19% (3/16) of cumulative-case and 14% (10/69) of monoexponential-case languages; p = 0.70 |
| 22A synthesis × 49A cases | 123 (116); 111 without borderline | rho 0.03 / 0.05; V 0.15 / 0.14 | Any case: 68% (0-3 categories), 47% (4-5), 65% (6+). 6+ cases: 50%, 28%, 46% |
| 22A synthesis × 30A genders | 113 (106) | rho 0.00 / 0.02; V 0.04 / 0.03 | Gender: 38% (9/24), 42% (17/40), 39% (19/49) |
| 22A synthesis × 32A assignment | 113 (106) | V 0.08 / 0.05 | Formal assignment among gender languages 44%, 59%, 42% (small groups) |
| 49A cases × 30A genders | 174 (146); 160 without borderline | rho -0.06 / -0.03; V 0.14 / 0.11 | Gender: no case 38% (27/72), 2-5 cases 49% (17/35), 6+ 28% (15/53); 6+ against none p = 0.34, holds in 1 of 6 areas. Two-gender systems are scarce with 6+ cases (3 of 53, O/E 0.41) |
| 26A affixation × 20A fusion | 152 (139) | V 0.44 / 0.41 | Linked by definition: 11 of 18 "little affixation" languages are isolating or tonal (O/E 5.5). Direction of affixation does not matter: concatenative only in 87% of suffixing and 81% of prefixing languages, p = 0.53 |
| 26A affixation × 22A synthesis | 137 (129) | V 0.12 / 0.13 | 6+ categories in 44% of suffixing and 43% of prefixing languages, and in 6 of 18 "little affixation" languages |

Examples for the rare cells (full lists in `wals-morphology.md`):

- Free markers, synthetic verb: Hakha Lai and Rapanui have isolating formatives (20A), little affixation (26A) and
  8-9 verbal categories (22A); Fijian and Hausa have isolating formatives and 6-7. This is the case chapter 22
  describes: Hakha Lai's future *làay* is a separate phonological word but part of the verb word.
- Bound markers, analytic verb: Maybrat, Nahali and Sango are exclusively concatenative with 0-1 verbal categories.
- Cumulation with free markers or tone: Wari' (isolating, TAM + agreement; chapter 21's own example), Koyra Chiini
  (isolating, TAM + polarity), Lango (tonal, TAM + agreement + construct).
- Exponence is per category: Russian has case + number cumulation and monoexponential TAM; only Modern Greek,
  Kayardild and Tukang Besi cumulate both case and TAM. Turkish and Russian are both exclusively concatenative,
  Turkish monoexponential and Russian cumulative.
- Few verbal categories, many cases: Lezgian, Finnish, Brahui, Martuthunira (2-3 categories, 10 or more cases).
- Many verbal categories, no case: Lakhota (10-11), Haida, Oneida, Slave (8-9).
- Many cases and many genders: Hunzib, Ingush (10 or more cases, five or more genders), Nunggubuyu.

Grambank, large samples with family control:

| Cross | Languages (families) | Result |
| --- | --- | --- |
| Case on nouns × adnominal gender agreement | 1,877 (264) | gender agreement 32% with case, 30% without; families 32% / 36%; V 0.02. Independent |
| Bound TAM × case on nouns | 2,024 (289) | case in 58% with bound TAM, 13% without; families 68% / 20%; 6 of 6 areas; V 0.31 / 0.25 |
| No bound TAM or person marking × case | 2,112 (296) | case 9% (15/171) against 55%; families 7% / 66%; 0 of 6 areas higher |
| No bound TAM or person marking × gender agreement | 1,947 (270) | 6% (11/170) against 36%; families 10% / 33% (p = 0.071) |
| Bound TAM × gender agreement | 1,895 (269) | 37% / 10% of languages but 32% / 30% of families (p = 0.82): genealogical, not structural |
| Person indexing × case | 2,135 (299) | 57% / 34% of languages; families 66% / 54% (p = 0.060); 4 of 6 areas. Weak |

So the presence or absence of any verbal inflection goes with case, while the amount of verbal inflection (22A) does
not. Grambank's "no bound TAM" group is mostly mainland Southeast Asia, Austronesian and West Africa: Austronesian 66,
Austroasiatic 39, Sino-Tibetan 29, Atlantic-Congo 10, Hmong-Mien 10 of the 179.

Bound and free marking are not opposite ends of one scale: 1,091 of 1,726 Grambank languages (63%) have both a bound
TAM marker and a free TAM word (75% of the bound-TAM languages). Verbal prefixes and suffixes co-occur in 1,206 of
2,061 (59%). Number on nouns is more either/or: both bound and free in 99 of 1,864 (5%).

## Analytic verb, rich case and gender in one language

Definitions: analytic verb = 22A 0-3 categories (strict: 0-1); rich case = 49A 6 or more cases
(strict: 8 or more); gender = 30A two or more genders, or Grambank adnominal gender agreement (GB170, GB171,
GB172, GB198). 49A "borderline only" counts as neither rich nor none. "Expected" = the count if the traits were
independent, from their shares in the same sample.

Base rates: analytic verb 29 of 145 (20%), rich case 84 of 261 (32%), gender 112 of 257 (44%).

| Combination (WALS) | Sample | Languages | Expected | Genera / families |
| --- | --- | --- | --- | --- |
| Analytic verb + rich case | 123 | 11 (9%) | 8.2 | 10 / 8 |
| Analytic verb + gender | 113 | 9 (8%) | 9.6 | 8 / 6 |
| Rich case + gender | 174 | 15 (9%) | 20.4 | 15 / 13 |
| All three | 106 | 2 (2%) | 3.0 | 2 / 2 |
| Strict: 0-1 categories + 8+ cases | 123 | 0 | 0.9 | |
| Strict: 0-1 categories + gender | 113 | 1 (Maybrat) | 1.6 | |
| Strict: all three | 106 | 0 | 0.4 | |
| With Grambank agreement instead of 30A: all three | 79 | 2 (Burmese, Ket) | 3.0 | |
| 30A, else Grambank agreement: all three | 114 | 2 (Kannada, Ket) | 3.2 | |

- All three: Kannada (Dravidian, Eurasia; 2-3 categories, 6-7 cases, three genders) and Ket (Yeniseian, Eurasia;
  2-3 categories, 10 or more cases, three genders). Kannada's gender shows on the verb and pronouns, not on
  adnominals (Grambank GB170-GB198 all 0), so it drops out under the adnominal definition. Ket has a sex- and
  animacy-based system with demonstrative agreement (GB171). Burmese passes the adnominal definition only through
  GB198 (numeral agreement) while it has no gender features and has numeral classifiers (GB057), so it is a weak case.
- Analytic verb + rich case (11): Martuthunira (Pama-Nyungan, Australia), Khalkha (Altaic, Eurasia), Brahui
  (Dravidian, Eurasia), Kannada (Dravidian, Eurasia), Lezgian (Nakh-Daghestanian, Eurasia), Burmese (Sino-Tibetan,
  Eurasia), Garo (Sino-Tibetan, Eurasia), Finnish (Uralic, Eurasia), Nenets (Uralic, Eurasia), Ket (Yeniseian,
  Eurasia), Rama (Chibchan, North America). Nine of eleven are in Eurasia; all are at 2-3 categories, none at 0-1.
- Analytic verb + gender (9): Kisi (Niger-Congo, Africa), Supyire (Niger-Congo, Africa), Kannada (Dravidian,
  Eurasia), English, German, Hindi (Indo-European, Eurasia), Ket (Yeniseian, Eurasia), Tagalog (Austronesian,
  Papunesia), Maybrat (Maybrat, Papunesia; the only one at 0-1).
- Rich case + gender (15): Oromo (Harar) (Afro-Asiatic, Africa); Nunggubuyu (Gunwinyguan), Mangarrayi
  (Mangarrayi-Maran), Wambaya (Mirndi), Dyirbal (Pama-Nyungan), Wardaman (Yangmanic), all Australia; Mundari
  (Austro-Asiatic), Burushaski (isolate), Kannada (Dravidian), Russian (Indo-European), Hunzib, Ingush, Lak
  (Nakh-Daghestanian), Ket (Yeniseian), all Eurasia; Alamblak (Sepik, Papunesia).
- The opposite profile, synthetic verb (6 or more categories) + no case + no gender: 9 of 106 (8%; expected 11.0),
  in 8 genera and 6 families: Bagirmi, Lango, Yoruba (Africa), Haida (North America), Chamorro, Fijian, Rapanui,
  Tukang Besi, Amele (Papunesia). Its pairs: synthetic + no case 16 of 123 (expected 20.6); synthetic + no gender
  30 of 113 (29.5); no case + no gender 45 of 174 (44.3).
- Three-way table, 97 languages coded for all three (borderline left out): every one of the 18 cells of
  verb (0-3 / 4-5 / 6+) × case (none / 2-5 / 6+) × gender (yes / no) is filled. Three cells hold one language:
  0-3 categories, no case, gender (Tagalog); 0-3 categories, 2-5 cases, no gender (Armenian, Eastern); 4-5
  categories, 6+ cases, gender (Russian).

Grambank proxy (no category counts there): "analytic verb" = no bound TAM and no person indexing (179 of 2,282, 8%),
"case" = case on core and oblique nouns (648 of 2,190, 30%), adnominal gender agreement (655 of 1,998, 33%).
Analytic + case: 6 of 2,127 (expected 53.2): Ama (Nyimang, Africa), Honi, Khams Tibetan, Khezha Naga, Zaiwa
(Sino-Tibetan, Eurasia), Tiri-Mea (Austronesian, Papunesia). Analytic + gender agreement: 11 of 1,947 (expected
56.2): Mpade (Afro-Asiatic), Bafut, Hyam, Mundabli-Mufu, Paasaal (Atlantic-Congo), Khasi, Pnar, War-Jaintia
(Austroasiatic), Tagabawa, Teop (Austronesian), Wari' (Chapacuran). Case + gender agreement: 134 of 1,896 (expected
178.2; 41 families, Indo-European 29, Afro-Asiatic 19, Nakh-Daghestanian 17, Dravidian 12). All three: 0 of 1,857
(expected 16.1). Opposite profile (bound TAM and person marking, no case, no gender agreement): 261 of 1,802 (14%;
expected 399.4; Austronesian 109).

In short: a language can combine a verb with few inflectional categories, six or more cases and
gender (Kannada, Ket); in WALS this happens as often as chance predicts. A verb with no inflection at all together
with case and gender agreement is not attested in either dataset, and case alone is rare with such verbs (6
languages in Grambank, 53 expected). The rare combination is the fully isolating verb with nominal inflection, not
the moderately analytic verb.

## Grambank features and the fusion score

Features that bear on the chapters (counts in `grambank-morphology.md`): bound TAM GB082, GB083, GB084, GB086,
GB312; free TAM GB119-GB121 (auxiliary verb), GB519-GB521 (particle); verbal affixes GB079, GB080, GB081; other
verbal morphology GB107, GB108, GB113, GB155; person indexing GB089-GB094; case GB070-GB073, adpositions GB074,
GB075; possession GB430-GB433; number bound GB042-GB044, GB165, GB166, free GB316-GB320; gender system GB030,
GB051-GB054, GB192, GB321; gender agreement GB170-GB172, GB198; number agreement GB184-GB186; incorporation GB124,
GB116; reduplication GB158-GB160; allomorphy and inflection classes GB039, GB041, GB110, GB111.

No Grambank feature measures exponence or counts verbal categories. Skirgård et al. (2023): "The nature of the
questions in the Grambank questionnaire prevents us from exploring other typological concepts like Bickel and
Nichols' 'exponence'". So 21A, 21B and 22A have no Grambank counterpart; 29A (syncretism) has none either.

Combined shares (any of the features = 1): bound TAM 87% (1,887 / 2,164); free TAM word 79%; person indexing 74%;
verbal affixes other than person 92%; case on nouns 51%; bound number 60%; free number word 20%; adnominal gender
agreement 33% (Africa 63%, Papunesia 14%); gender in agreement or 3rd person pronouns 42%; reduplication 81%.

Fusion score, published definition. Skirgård et al. 2023, *Science Advances* 9: eadg6175 (CC BY 4.0), Materials and
Methods: fusion is the "degree to which a language encodes meanings and functions with bound morphology as opposed
to phonologically free-standing markers". Code: `R_grambank/make_theo_score_fusion.R` in grambank-analysed (Zenodo
10.5281/zenodo.7740822, v1.0, CC BY 4.0; the GitHub repository has no licence file). Each feature has a value in the
Boundness column of Grambank's parameters.csv: 1 (55 features), 0.5 (6: GB047, GB048, GB049, GB071, GB073,
GB146), 0 (16 free-marking features). The script drops the 0 features (the reversing line is commented out), counts
a 1 on a 0.5 feature as 0.5, and takes the mean over the answered features; languages with more than 25% of all 195
answers missing are not scored, and dialects are reduced first to the row with the fewest gaps (`make_wide.R`). The
maximum possible score is (55 + 3) / 61 = 0.95. The published file was computed on Grambank v1.0; values,
languages and parameters are byte-identical in v1.0.3. Recomputed here: the same 1,509 languages, largest
difference 2.2e-16. The published file serves only as this check; none of its values is copied here.

Shcherbakova et al. 2023 (*Science Advances* 9: eadf7704, CC BY-NC) used a different fusion metric: their own feature
selection (derivation GB047-GB049, GB146 and pronoun case GB071, GB073 excluded), 1,291 languages, Turkish 0.44,
Tariana 0.7, Vietnamese not scored. Not recomputed. Their erratum (2024) concerns speaker counts, not the metric;
the editorial expression of concern was rescinded.

Distribution: median 0.325, quartiles 0.220 and 0.410, mean 0.310, max 0.654 (Tariana), 13 languages at 0, all in
mainland Southeast Asia, southern China and north-east India (Thavung, Hu, Prai, Rumai Palaung, Ahom, Lachi, Moken,
Moklen, Tsat and others). Macroarea medians: North America 0.402, South America
0.402, Africa 0.356, Australia 0.342, Eurasia 0.331, Papunesia 0.250. Families: Austroasiatic median 0.083,
Austronesian 0.230, Uralic 0.352, Indo-European 0.411, Uto-Aztecan 0.442. 23 of the 1,509 are languages Grambank
holds only as a dialect row.

Against WALS: median 0.427 for 20A concatenative-only languages (74) against 0.153 for isolating or tonal (9);
26A little affixation 0.201 (82) against suffixing 0.379 (265) and prefixing 0.366 (58); Spearman's rho with 22A
0.28 (n = 87; 0.30 by genus). The score measures how many grammatical domains use bound marking, not word length:
West Greenlandic (0.466) scores below Russian and Swahili (0.500), because the 61 features include gender and
number agreement, which it lacks.

## Well-known languages (WALS values; Grambank fusion)

"–" = not coded. Full table with all 17 chapters in `wals-morphology.md`.

| Language | 20A fusion | 21A case exp. | 22A synthesis | 26A affixes | 49A cases | 30A genders | 102A person | Fusion |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Mandarin | isolating/concat. | monoexp. | 0-1 | strongly suffixing | none | none | none | 0.049 |
| Vietnamese | isolating | no case | 0-1 | little affixation | none | none | none | not scored |
| Japanese | concatenative | monoexp. | 4-5 | strongly suffixing | 8-9 | – | none | 0.303 |
| Turkish | concatenative | monoexp. | 6-7 | strongly suffixing | 6-7 | none | A only | 0.434 |
| Welsh | – | – | – | strongly suffixing | none | – | A only | 0.316 |
| Irish | – | – | – | equal | 2 | – | A only | 0.379 |
| Russian | concatenative | case + number | 4-5 | strongly suffixing | 6-7 | three | A only | 0.500 |
| Latin | not in WALS | | | | | | | 0.426 |
| West Greenlandic | concatenative | case + number | 4-5 | strongly suffixing | 8-9 | none | A and P | 0.466 |
| Mohawk | – | – | – | weakly prefixing | – | – | A and P | not scored |
| Swahili | concatenative | no case | 4-5 | weakly prefixing | none | five or more | A and P | 0.500 |
| Arabic (Egyptian) | ablaut/concat. | no case | 6-7 | weakly suffixing | none | two | A and P | 0.450 |
| English | concatenative | no case | 2-3 | strongly suffixing | 2 | three | A only | 0.295 |
| Lezgian | concatenative | monoexp. | 2-3 | strongly suffixing | 10+ | none | none | 0.311 |
| Hindi | concatenative | monoexp. | 2-3 | strongly suffixing | – | two | A only | 0.364 |

Modern Standard Arabic is coded in WALS for few chapters (26A strongly suffixing, 51A case suffixes); its Grambank
fusion is 0.519. 21B is monoexponential for all of these except Egyptian Arabic (TAM + agreement + diathesis) and
Hindi (TAM + agreement). Points the table makes: Lezgian has an analytic-range verb and 10 or more cases; Swahili has
no case, five or more genders and both A and P on the verb; Russian and Turkish share fusion and differ in exponence;
West Greenlandic's verb has 4-5 inflectional categories, the bin of Russian and Japanese, because 22A counts
inflection and not derivation; Mandarin is "strongly suffixing" in 26A (aspect suffixes) with 0-1 verbal categories.
Grambank fills the WALS gaps for Welsh, Irish and Mohawk: Welsh and Irish have bound TAM, person indexing and
gender agreement; Mohawk bound TAM, person indexing and gender agreement (case not coded).

## Caveats

- Samples differ per chapter: 20A-22A 145-165 languages, 23A-25B 236, 49A 261, 30A-32A 257, 102A 378, 27A 368, 26A
  969, 51A 1,031. Cross-tabs: 22A × 49A 123, 22A × 30A 113, 49A × 30A 174, all three 106. Bickel and Nichols'
  chapters are small, so cells for rare values hold 0-5 languages.
- What each chapter codes:
  - 20A codes the phonological fusion of two sampled formatives, one case and one TAM marker, merged into one value
    because "nearly 90%" of languages have the same type for both (chapter 20). It is not a whole-language type. Its
    "fusion" means bound against free, not Sapir's "fusional".
  - 21A and 21B code what else the sampled case or TAM formative expresses; 46% of the 21A sample has no case.
  - 22A counts inflectional categories on the maximally inflected verb form: derivation excluded, TAM counted as
    one category unless in separate slots, free particles counted when morphologically dependent (chapter 22).
    "0-3 categories" therefore includes English, Finnish, Hindi and Kannada, which have bound tense and agreement.
  - 26A is Dryer's weighted index of prefixes against suffixes over inflectional categories; "little affixation" is
    little inflection overall.
  - 49A counts case categories with the unmarked base form as a case ("2 cases" = one overt case); "borderline"
    means only peripheral cases are marked.
  - 30A counts any agreement class, including gender shown only on free pronouns (English "three"). 31A and 32A
    share its sample.
- "Analytic verb" depends on the definition: the WALS 0-3 group and Grambank's "no bound TAM or person marking"
  agree on 2 of 22 shared languages. Grambank codes bound TAM for Mandarin (GB086, the aspect suffixes *le*,
  *zhe*), so Mandarin is not "analytic" in the Grambank proxy. The two answers to the question in §4 rest on these
  different definitions.
- Ket at 22A 2-3 is a WALS coding that conflicts with descriptions of Ket's complex verb. Kannada's gender is
  pronominal and verbal, not adnominal.
- WALS 30A and Grambank adnominal agreement agree on 89% of 159 shared languages; 49A case and Grambank case on
  nouns on 86% of 170.
- Chapter 20 says 75% exclusively concatenative; the data give 125 of 165 (75.8%).
- Fisher p and the normal-approximation p for rho treat languages and genera as independent; Grambank families are
  coarse (Austronesian is one unit), and macroarea rows often hold 0-5 genera.
- The fusion score includes case and agreement features, so its link with case and gender is partly built in. The
  25% cut-off leaves out Vietnamese and Mohawk; the unofficial value with the same formula (0.000 and 0.500) is in
  the Grambank table, labelled as not published.
- West Greenlandic is in Eurasia in WALS and North America in Grambank.
