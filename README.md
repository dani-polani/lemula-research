# Lemula research

Scripts, data and results behind the linguistics articles on [lemula.app](https://lemula.app). Each folder is one study. Its fetch script downloads the sources at pinned versions and checks their SHA-256 sums, and its scripts rebuild the results byte for byte.

## Studies

| Folder | Question | Sources |
|---|---|---|
| [`sound-inventories/`](sound-inventories/) | Which sounds the world's languages have, how many, which come together, and how the inventories of published conlangs compare. | PHOIBLE 2.0, Glottolog 5.3, WALS, CLIPS, Natural Earth |
| [`syllables/`](syllables/) | How common simple and complex syllables are, how long onsets and codas get, which consonants and clusters they allow, and how often clusters follow the sonority scale. | WALS, Phonotacticon 1.0, Lexibank 2, PHOIBLE 2.0, Glottolog 5.3, Natural Earth |
| [`language-families/`](language-families/) | How many basic words related languages share and how that changes with time and borrowing, whether daughters agree on the word of their recorded ancestor, which sound correspondences cognates show, how many words unrelated languages have that look alike, and how many families and isolates the world has. | IE-CoR 1.2.1, Lexibank 2, Glottolog 5.3 and 5.4 |

## Licences

- Code (`*.py`, `*.sh`): [MIT](LICENSE).
- Texts written for this repository (READMEs, notes such as `clips-corrections.md`): [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- Results built from third-party data (`*/results/`): the licence that data allows, stated in each `results/LICENSE.md`.
- Third-party data is not stored here. The fetch scripts download it from its publishers, and their licences apply to it.

## Citing

GitHub shows [CITATION.cff](CITATION.cff) as "Cite this repository". Please cite the original data sources as well: each study's README lists them.
