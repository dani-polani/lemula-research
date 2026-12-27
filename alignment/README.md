# Morphosyntactic alignment

How often languages group the single argument of an intransitive verb (S) with the agent (A) or with the patient (P) of a transitive one, in case on nouns, case on pronouns and person marking on the verb, and how the alignment of case on nouns goes with word order, passives and antipassives.

These are the counts behind the article [Accusative, ergative and the rest. Morphosyntactic alignment.](https://lemula.app/linguistics/morphosyntactic-alignment)

## Running

```sh
./fetch.sh data
mkdir -p results
python3 -I wals_alignment.py data/wals > results/wals.md
python3 -I grambank_flagging.py data/grambank > results/grambank.md
```

`fetch.sh` downloads the sources into `data/` (about 55 MB) and checks their SHA-256 sums. The scripts need only the Python standard library, version 3.12 or later, and take a few seconds. A rerun writes the same files byte for byte.

## Method

### WALS

`wals_alignment.py` counts six WALS features: the alignment of case marking of full noun phrases (98A) and of pronouns (99A), the alignment of verbal person marking (100A), ditransitive constructions with the verb 'give' (105A), passives (107A) and antipassives (108A). It then crosses 98A with 99A, with the order of subject, object and verb (81A), with 107A and with 108A. A cross-table covers only the languages coded for both features.

Each language counts once, and there is no vote by family or genus. WALS gives each language one value per feature. In 98A, "neutral" includes every language without case on nouns, and a language whose alignment splits by tense or aspect counts under its rarer type, so Hindi counts as tripartite and Georgian as active (Comrie 2013).

### Grambank

`grambank_flagging.py` reads three Grambank features: "Is there any accusative alignment of flagging?" (GB408), and the same for ergative (GB409) and neutral (GB410) alignment. Flagging is marking by case or by adposition. Grambank asks whether a language shows the pattern anywhere, so one language can answer yes to two or three of them. A language counts when it is coded yes or no on all three. The tables count languages first, with dialects left out, then all varieties, dialects included.

## Limits

- The WALS samples are small: 190 languages for 98A and 172 for 99A. The counts are of languages, so large families weigh more than small ones.
- One WALS value per language hides splits and mixed systems. Grambank shows which patterns a language has, but not how much of the language each covers.

## Results

| File | Contents |
|---|---|
| [`results/wals.md`](results/wals.md) | Counts of 98A, 99A, 100A, 105A, 107A and 108A, and 98A crossed with 99A, 81A, 107A and 108A. |
| [`results/grambank.md`](results/grambank.md) | Languages with any accusative, ergative and neutral flagging (GB408 to GB410), and the combinations they show. |

The article quotes the WALS counts. The Grambank counts show how many languages have each pattern somewhere, which one WALS value per language can't show.

## Sources

| Source | Version | Licence |
|---|---|---|
| WALS: Dryer & Haspelmath (eds.) 2013, *The World Atlas of Language Structures Online*, [wals.info](https://wals.info); features 98A and 99A by Bernard Comrie, 100A and 107A by Anna Siewierska, 105A by Martin Haspelmath, 108A by Maria Polinsky, 81A by Matthew S. Dryer | `cldf-datasets/wals` v2020.6, commit 81298aa | CC BY 4.0 |
| Grambank: Skirgård et al. 2023, *Grambank v1.0.3*, [doi.org/10.5281/zenodo.7844558](https://doi.org/10.5281/zenodo.7844558); described in Skirgård et al. 2023, *Science Advances* 9(16), eadg6175 | `grambank/grambank` tag v1.0.3, commit 7ae000c | CC BY 4.0 |

The rule for splits follows Comrie, Bernard. 2013. Alignment of case marking of full noun phrases. In Dryer, Matthew S. & Haspelmath, Martin (eds.), *The World Atlas of Language Structures Online*. [wals.info/chapter/98](https://wals.info/chapter/98).

The results are under CC BY 4.0; see [results/LICENSE.md](results/LICENSE.md).
