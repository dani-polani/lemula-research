# Sound inventories

How many sounds languages have and which ones, which sounds come together, and how the inventories of published conlangs compare with natural languages.

## Running

```sh
./fetch.sh data
python3 -I inventory_counts.py data/phoible/phoible.csv data/glottolog/languages.csv data/wals results/counts.md results/checker.json
pip install -r requirements.txt
python3 -I inventory_figures.py data results/figures.md results/figures.json
python3 -I conlang_inventories.py data conlang-inventories.json results/conlangs.md results/conlangs.json
```

`fetch.sh` downloads the sources into `data/` and checks their SHA-256 sums. `inventory_counts.py` needs only the Python standard library. `inventory_figures.py` and `conlang_inventories.py` need numpy, scipy and networkx; with the versions in `requirements.txt` (run on Python 3.13) a rerun writes the same files byte for byte. Each script's docstring describes its method in full.

## Method in brief

- **One inventory per language.** PHOIBLE has 3,020 inventories. Dialects are merged into their Glottolog language, and of several inventories of one language a fixed hash picks one, which gives 2,084 languages. Phonemes PHOIBLE marks as marginal are left out.
- **Groups of sounds.** Large inventories have more of every sound, so each sound's presence is compared with languages of the same inventory size. Correlations between the corrected values form a graph, and a consensus of 100 Louvain runs splits it into groups.
- **Conlangs.** The CLIPS inventories are converted from UPSID codes with PHOIBLE's table and corrected against the authors' descriptions ([clips-corrections.md](clips-corrections.md)). Natural languages are compared through random samples of 31, the number of conlangs.
- **38 conlangs.** `conlang_inventories.py` takes the 21 CLIPS inventories that could be checked against a description, corrected, and 17 inventories compiled from published descriptions, most of them by the makers ([conlang-inventories.json](conlang-inventories.json), each with its sources and notes). It compares inventory sizes, typicality (the mean share of natural languages that have each sound of an inventory), the sounds conlangs use more or less often than natural languages and than European languages, and the natural languages whose sounds are closest to each conlang's (shared sounds out of all the sounds of both inventories).

## Results

| File | Contents |
|---|---|
| [`results/counts.md`](results/counts.md) | Inventory sizes, how common each sound is, sounds that come in series and pairs, comparison with WALS and published figures. |
| [`results/figures.md`](results/figures.md) | Groups of sounds and where they are common, the pair matrix, conlangs against natural languages, the consonant and vowel charts by frequency. |
| [`results/figures.json`](results/figures.json) | The data behind the charts. |
| [`results/conlangs.md`](results/conlangs.md) | 38 conlangs against natural languages: size and variety, typicality, over- and under-used sounds, the closest natural languages, every inventory with its sources. |
| [`results/conlangs.json`](results/conlangs.json) | The data behind the conlang charts and the conlang view of the inventory checker. |
| [`results/checker.json`](results/checker.json) | The data behind the inventory checker: how many languages have each of 136 sounds, the usual partners of each sound, and the distributions of consonant and vowel counts. `counts.md` §8 lists the same data as a table. |

## Sources

| Source | Version | Licence |
|---|---|---|
| PHOIBLE: Moran & McCloy (eds.) 2019, *PHOIBLE 2.0*, [phoible.org](https://phoible.org) | `phoible/dev` at commit 614c823 (PHOIBLE 2.0 with fixes to 2026-09-08) | CC BY-SA 3.0, as stated on phoible.org |
| UPSID to IPA table, part of PHOIBLE | the same commit | as PHOIBLE |
| Glottolog: Hammarström, Forkel, Haspelmath & Bank, *Glottolog 5.3*, [glottolog.org](https://glottolog.org) | `glottolog-cldf` tag v5.3 | CC BY 4.0 |
| WALS: Dryer & Haspelmath (eds.), *The World Atlas of Language Structures Online*, [wals.info](https://wals.info) | `cldf-datasets/wals` at commit 81298aa | CC BY 4.0 |
| CLIPS: Ng & Sleight, [*Properties of Constructed Language Phonological Inventories*](https://digital.lib.washington.edu/researchworks/handle/1773/50050) | `SaraBlalockNg/fake-upsid` at commit 48f4ac1 | MIT, © 2017 Sara Ng |
| Natural Earth 1:110m land, [naturalearthdata.com](https://www.naturalearthdata.com) | `nvkelso/natural-earth-vector` at commit ca96624 | public domain |

The results are under CC BY-SA 4.0 because they adapt PHOIBLE; see [results/LICENSE.md](results/LICENSE.md).
