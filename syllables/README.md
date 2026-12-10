# Syllables and consonant clusters

How common simple and complex syllables are in the world's languages, how long onsets and codas get, which consonants and clusters they allow, and how often clusters follow the sonority scale.

These are the counts behind the article [Syllables, consonant clusters and what a language allows](https://lemula.app/linguistics/phonotactics).

## Running

```sh
./fetch.sh data
mkdir -p results
python3 -I syllable_counts.py data results/syllable-counts.md results/syllable-map.json
python3 -I syllable_figures.py results/syllable-map.json data results/figures.json
```

`fetch.sh` downloads the sources into `data/` (about 120 MB) and checks their SHA-256 sums. The scripts need only the Python standard library, version 3.12 or later, and take under a minute. A rerun writes the same files byte for byte.

## Method

### Languages and families

A language is a Glottolog language, and dialects are merged into theirs. Families are Glottolog's top-level families, with each isolate as a family of one. Many tables add a family mean: the share within each family, averaged over the families, so that large families don't outweigh the others.

### Syllable structure

Feature 12A of the World Atlas of Language Structures (WALS) sorts 486 languages into simple, moderately complex and complex syllables. For 426 of them PHOIBLE has a consonant inventory. Where PHOIBLE has several inventories of one language, a fixed hash picks one, the same one as in the [sound inventories](../sound-inventories/) study.

### Onsets, codas and clusters

Phonotacticon lists the onsets and codas of 516 lects (languages and dialects) of Eurasia as unsegmented strings such as `pl bl vl ml`. The script splits each string by the longest match against the lect's own phoneme list. Of 27,010 forms, 26,984 (99.9%) come out the same as in the authors' own segmentation.

The script reads some entries differently from the source:

- *i*, *u* and *y* next to a consonant inside an onset or a coda are read as glides. Guiqiong, for example, writes its medial glides this way.
- Forms with a vowel slot, such as `CV` in the Spanish entry, are left out.
- For the cluster grids only, English gets *sp*, *st* and *sk*, which its entry lacks (Hayes & Wilson 2008: 395), and Russian *ц* and *ч* are written *t͡s* and *t͡ɕ*. `syllable-counts.md` §4.8 lists every change.

Cluster tables ignore length, aspiration and secondary articulation, so *pʲr* counts as *pr*.

### Sonority

Clusters are rated on two scales. Clements's has four steps: obstruent, nasal, liquid, glide. The other has five, with stops below fricatives. An onset rises if sonority climbs at every step toward the vowel. It sits on a plateau if sonority never falls but two neighbours are equal, and falls otherwise. Codas are rated the same way from the vowel outward. Each lect counts once, however many clusters it lists.

### Wordlists

Lexibank 2 covers the whole world, and Phonotacticon covers Eurasia. One wordlist per language, 2,627 in all, shows the clusters that start words and the consonants that end them. Six source datasets with non-commercial licences are left out, along with lists of fewer than 100 words. A cluster counts for a language when at least two of its words have it.

## Limits

- Phonotacticon covers languages with a long published grammar. Indo-European and Sino-Tibetan make up 54% of its lects.
- Lexibank wordlists are short, with a median of 244 words, and some use spelling-like transcriptions: many of their initial *nj* clusters stand for the single sound *ɲ*. They are good for finding out whether words end in consonants, and poor for ranking clusters.
- Every count is of the shapes a language allows. How often each shape occurs in speech is not counted.
- Some Phonotacticon entries look like errors, such as Aromanian without codas. They are counted as published.

## Results

| File | Contents |
|---|---|
| [`results/syllable-counts.md`](results/syllable-counts.md) | All the tables: syllable structure by region and family (§2), syllables and consonant inventories (§3), onsets, codas, clusters and sonority in Phonotacticon (§4), word edges in Lexibank (§5). |
| [`results/syllable-map.json`](results/syllable-map.json) | Points for world maps from WALS, Phonotacticon and Lexibank, and the two-consonant onsets of English, Spanish, Russian and Japanese. |
| [`results/figures.json`](results/figures.json) | The data behind the article's map and cluster grids. |

Two sets of numbers in the article come from elsewhere. The conlang shares were read from feature 12 of [CALS](https://cals.info) on 29 November 2026. The syllables from Latin to Spanish were counted in Lemula's demo project.

## Sources

| Source | Version | Licence |
|---|---|---|
| WALS: Dryer & Haspelmath (eds.) 2013, *The World Atlas of Language Structures Online*, [wals.info](https://wals.info); feature 12A by Ian Maddieson, [chapter 12](https://wals.info/chapter/12) | `cldf-datasets/wals` v2020.6, commit 81298aa | CC BY 4.0 |
| Phonotacticon: Joo & Hsu 2024, *Phonotacticon 1.0*, [doi.org/10.5281/zenodo.10623743](https://doi.org/10.5281/zenodo.10623743); described in Joo & Hsu 2025, *Linguistic Typology* 29(2), 405–431 | Zenodo record 10623743; the authors' segmentation from `ianjoo/Phonotacticon` at commit 7533501 | CC BY 4.0 |
| Lexibank 2: Blum, Barrientos, Englisch, Forkel, Greenhill, Rzymski & List 2026, [doi.org/10.5281/zenodo.20712996](https://doi.org/10.5281/zenodo.20712996) | `lexibank/lexibank-analysed` v2.2, commit 46a2c4c | CC BY 4.0; the [source datasets](https://github.com/lexibank/lexibank-analysed/blob/v2.2/etc/lexibank.tsv) have their own licences, and only those under CC BY 4.0 or CC0 are used |
| PHOIBLE: Moran & McCloy (eds.) 2019, *PHOIBLE 2.0*, [phoible.org](https://phoible.org) | `phoible/dev` at commit 614c823 | CC BY-SA 3.0, as stated on phoible.org |
| Glottolog: Hammarström, Forkel, Haspelmath & Bank 2026, *Glottolog 5.3*, [glottolog.org](https://glottolog.org) | `glottolog-cldf` tag v5.3 | CC BY 4.0 |
| Natural Earth 1:110m land, [naturalearthdata.com](https://www.naturalearthdata.com) | `nvkelso/natural-earth-vector` at commit ca96624 | public domain |

The entries of the four lects in the cluster grids rest on Gut 2009 (English), Clegg & Fails 2018 (Spanish), Koga 2007 (Russian) and Iwasaki 2013 (Japanese).

The results are under CC BY 4.0; see [results/LICENSE.md](results/LICENSE.md).
