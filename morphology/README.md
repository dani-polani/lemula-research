# Morphological types

How the world's languages spread over the separate parameters that typologists use in place of the classical isolating, agglutinative, fusional and polysynthetic types; whether those parameters vary independently of each other; which combinations are rare; and what else tends to go with a given kind of morphology.

These are the counts behind the article [Isolating, agglutinative, fusional, polysynthetic. Morphological types.](https://lemula.app/linguistics/morphological-types)

## Running

```sh
./fetch.sh data
mkdir -p results
python3 -I morphology_counts.py data/wals data/grambank data/grambank-analysed/fusion_score.tsv \
  results/wals-morphology.md results/grambank-morphology.md
python3 -I consequences_counts.py data/wals data/grambank results/consequences-counts.md
```

`fetch.sh` downloads the sources into `data/` (about 56 MB) and checks their SHA-256 sums. The scripts need only the Python standard library, version 3.12 or later, and run in a few seconds. A rerun writes the same files byte for byte.

## Method

The groupings of values and every test are defined in the two scripts. [`summary.md`](summary.md) gives the main numbers of `morphology_counts.py` in prose, and `consequences-counts.md` opens with a summary table of its own.

### Parameters

`morphology_counts.py` counts 17 WALS chapters: fusion, exponence and verbal synthesis (20A to 22A, by Bickel & Nichols), the locus of marking (23A to 25B), prefixes against suffixes (26A), reduplication (27A), syncretism in person marking (29A), case (49A, 51A), gender (30A to 32A) and person marking on the verb (102A). In WALS, fusion means bound against free markers, and exponence means how many categories one marker carries. Grambank asks about bound and free markers separately but has no question on exponence or on the number of categories in the verb. Its 70 features used here cover bound and free marking of tense, aspect, number and person, case, gender agreement, reduplication and inflection classes.

### Independence

Ten pairs of WALS chapters are crossed cell by cell, with the observed count against the count expected if the two were independent, Cramér's V, Spearman's rho for ordered values, and yes-or-no comparisons. The rarest cells list their languages. Grambank repeats the main crosses on samples of about 2,000 languages.

### Rare combinations

Can one language have a verb with few inflectional categories, six or more cases and gender? In WALS an analytic verb is one with 0 to 3 categories on the most inflected verb form (22A); a strict reading takes 0 or 1. Grambank has no count of categories, so its proxy is a verb with no bound tense, aspect, mood or person marking. Each combination is compared with the number expected from the shares of its traits in the same sample.

### Fusion score

Skirgård et al. (2023) score how much of a language's grammar uses bound markers. The score is recomputed from Grambank v1.0.3 with their definition and their R script, `make_theo_score_fusion.R` in grambank-analysed: the mean over 61 features, with half credit on six of them, for languages with at most 25% of answers missing. The published scores are downloaded only to check the recomputation. All 1,509 values agree to within 2.2e-16.

### What goes with morphology

`consequences_counts.py` makes 30 comparisons in WALS and 12 in Grambank: whether tone, word order, the locus of marking, dropped subjects, free word order, inflection classes, suppletion, numeral classifiers and syllable structure go with a given morphological property. Each gives the share in two groups by language, the same by genus or family, Fisher's exact test, and the number of macroareas where the difference points the same way.

### Genera and families

In WALS a genus, a group of related languages about as old as Germanic or Romance, is the unit of control; each genus counts for the value most of its languages have, with ties counted half. Creoles, pidgins and sign languages count as one genus per language. Grambank has no genera, so its unit is the Glottolog family. Fisher's exact test treats languages and genera as independent, which they are not, so its p-values only rank the comparisons.

## Limits

- Every chapter has its own sample, and the chapters of Bickel & Nichols cover only 145 to 165 languages. The ten crosses hold 113 to 174 languages, and their rare cells 0 to 5.
- 20A codes two sampled markers, one for case and one for tense or aspect, not a whole language. 22A counts inflection only, so West Greenlandic, with its long derived verbs, falls in the same group as Russian.
- "Analytic verb" depends on the definition. The WALS group with 0 to 3 categories and Grambank's verbs with no bound marking agree on 2 of 22 shared languages.
- Some codings conflict with descriptions: Ket's verb is coded with 2 or 3 categories in 22A.
- The fusion score includes case and agreement features, so its link with case and gender is partly built in.
- Grambank families are coarse: Austronesian is one unit. West Greenlandic is in Eurasia in WALS and in North America in Grambank.

## Results

| File | Contents |
|---|---|
| [`results/wals-morphology.md`](results/wals-morphology.md) | The 17 WALS chapters: samples, overlaps and distributions by genus and macroarea; ten crosses with every cell and the languages in rare cells; analytic verb, rich case and gender in one language; well-known languages across the chapters. |
| [`results/grambank-morphology.md`](results/grambank-morphology.md) | Grambank features grouped by WALS chapter, bound against free marking, large-sample crosses, the rare combinations in Grambank, the fusion score with its check against the published values, and Grambank against WALS on shared languages. |
| [`results/consequences-counts.md`](results/consequences-counts.md) | What goes with morphological properties: a summary table, then each comparison by language, by genus or family and by macroarea, with the languages in each group. |
| [`summary.md`](summary.md) | A hand-written summary of the first two files: findings, distributions, independence, the rare combinations, the fusion score, well-known languages and caveats. |

Some numbers in the article come from elsewhere: Greenberg's (1960) indices from his paper, the corpus counts of Futrell et al. (2015), and the shares of plural marking (WALS 33A, 34A), tense and aspect affixes (69A) and negation (112A) in the article's table of choices, which were counted from the same WALS files outside these scripts.

## Sources

| Source | Version | Licence |
|---|---|---|
| WALS: Dryer & Haspelmath (eds.) 2013, *The World Atlas of Language Structures Online*, [wals.info](https://wals.info) | `cldf-datasets/wals` v2020.6, commit 81298aa | CC BY 4.0 |
| Grambank: Skirgård et al. 2023, *Grambank v1.0.3*, [doi.org/10.5281/zenodo.7844558](https://doi.org/10.5281/zenodo.7844558); described in *Science Advances* 9(16), eadg6175 | `grambank/grambank` v1.0.3, commit 7ae000c | CC BY 4.0 |
| Published fusion scores: `R_grambank/output/fusion_score/fusion_score.tsv` in `grambank/grambank-analysed`; archived as [doi.org/10.5281/zenodo.7740822](https://doi.org/10.5281/zenodo.7740822) | commit fc99131 (2023-08-28); read only as a check | CC BY 4.0, as stated for the Zenodo archive; the GitHub repository has no licence file |

The fusion score follows Skirgård, Hedvig et al. 2023. Grambank reveals the importance of genealogical constraints on linguistic diversity and highlights the impact of language loss. *Science Advances* 9(16). eadg6175, Materials and Methods.

The results are under CC BY 4.0; see [results/LICENSE.md](results/LICENSE.md).
