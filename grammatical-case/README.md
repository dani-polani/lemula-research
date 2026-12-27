# Grammatical case

How many cases the world's languages have and where, how case on nouns differs from case on pronouns, how case goes with adpositions, word order and syncretism, how WALS and Grambank agree, and how often each case occurs in running text.

These are the counts behind two articles: [Grammatical case. What cases are and how many a language has.](https://lemula.app/linguistics/grammatical-case) and [List of grammatical cases. What each case does, with examples.](https://lemula.app/linguistics/list-of-grammatical-cases)

## Running

```sh
./fetch.sh data
mkdir -p results
python3 -I case_counts.py data results/case-counts.md
python3 -I case_shares.py data/ud results/case-shares.md
python3 -I case_map.py data results/case-map.json
```

`fetch.sh` downloads the sources into `data/` (about 240 MB) and checks their SHA-256 sums. The scripts need only the Python standard library, version 3.12 or later, use no random numbers and take a few seconds. A rerun writes the same files byte for byte.

## Method

### What counts as a case

The sources define case differently, and each table says which definition it uses.

- WALS feature 49A (Iggesen) counts the productive cases of full nouns. A clitic marker counts when it is bound to the noun, and the vocative never counts. Two, three, four and five cases each have a value of their own; larger systems fall into bins of six or seven, eight or nine, and ten or more. A language whose only case markers express places or instruments, with none for subject and object, is coded "exclusively borderline", which the article calls "only adverbial cases".
- Grambank asks yes-or-no questions: are there morphological cases for core arguments (subject and object) or for other noun phrases, on nouns (GB070, GB072) and on personal pronouns (GB071, GB073)? It counts clitics as morphological case too.
- Universal Dependencies counts the case tags its annotators put on each word of a text.

### Families and genera

In the WALS tables each genus, and separately each family, counts once, for the value most of its languages have; tied values share the vote. Creoles, pidgins and sign languages, which WALS files under the pseudo-family "other", count one unit per language. In the Grambank tables each Glottolog family counts once in the same way, and every isolate is a family of its own. Many tables add a column without the Indo-European languages.

### WALS chapters and cross-tables

Besides 49A, `case_counts.py` counts seven more WALS chapters on case: whether pronouns or other nominals have more or fewer cases than nouns (50A), syncretism (28A), whether the case marker also expresses number or another category (21A), the position of case affixes (51A), whether 'with' of company and of instrument share a marker (52A), and the marking of comparatives (121A) and of predicative possession (117A). It crosses the number of cases with several of them and with word order (81A), adpositions (85A) and the alignment of case on nouns (98A). A cross-table covers only the languages coded for both chapters.

### Grambank against WALS

WALS languages are matched to Grambank languages by Glottocode, and their answers on case on nouns and on pronouns are compared. §5.8 of `case-counts.md` names the languages behind the main disagreements.

### Cases in running text

The Universal Dependencies treebanks are read with all their splits (train, dev and test) together. A word counts when it is tagged NOUN (a common noun); proper nouns, adjectives and determiners are left out. A share is of the nouns that carry a Case feature. A form the treebank leaves ambiguous between two cases, such as Romanian `Acc,Nom`, is one value; `case-shares.md` lists it under both cases, marked.

- `case_counts.py` reads 14 treebanks and also counts pronouns (PRON).
- `case_shares.py` reads 18 treebanks, nouns only, and gives one table per case with each treebank's share and the rank of that case in the treebank. Treebanks with fewer than 3,000 nouns carrying Case are marked small; their rare cases show what occurs, not how often.

A few values are renamed after the treebank's own documentation: Finnish `Ins` is the instructive, Georgian `Ess` the adverbial, Armenian `Dat` the genitive-dative form, and Kurmanji `Acc`, `Nom` and `Con` the oblique, the direct and the construct (ezafe).

Every treebank used is under CC BY-SA 4.0. Treebanks under licences that bar commercial use are left out, among them the only Hungarian treebank (Szeged) and those of Estonian (EDT, EWT) and Basque (BDT), and also Hindi-HDTB. Five more are left out for other reasons: Hindi-PUD, whose Case values are not documented; Komi-Zyrian, whose value names differ from the general ones; Buryat-BDT, with no documentation of its cases; Chukchi-HSE, with no Case feature on nouns; and Moksha-JR, small beside Erzya-JR.

### Map

`case_map.py` places the 261 languages of WALS 49A at the Atlas's coordinates on an Equal Earth projection, 1,000 units wide, over the Natural Earth land outline without Antarctica. Each point is `[x, y, value, name]`, where value is the 49A code. The projection and size match the maps of the [sound inventories](../sound-inventories/) and [syllables](../syllables/) studies.

## Limits

- WALS 49A has 261 languages. Eurasia supplies 83 of them and Australia 16, so the tables give genus and family votes beside the language counts.
- Indo-European has 32 of the 261 languages but is one family of 110. Leaving it out moves no share in §2.1 and §2.2 by more than 3 points. Grambank files some creoles, such as Tok Pisin and Saramaccan, under Indo-European.
- Many disagreements between WALS and Grambank concern markers that sit between a case ending and a separate word, such as Hebrew *et*: the two decide differently whether the marker is bound. Some Grambank values differ between close relatives: Danish and Swedish both form the genitive with *-s*, and only Danish is coded with oblique case on nouns (GB072).
- 49A bins the large systems, so it can't say that Finnish has 15 cases.
- Each language has one treebank here, Latin two, and each treebank covers one or a few written genres. Shares are per noun token. Conventions differ between treebanks: Finnish TDT tags the accusative only on pronouns, Romanian RRT leaves the Case feature off 17,365 nouns and Vedic Sanskrit off 7,404.

## Results

| File | Contents |
|---|---|
| [`results/case-counts.md`](results/case-counts.md) | Inputs (§1); WALS 49A by value, threshold, macroarea and family, with the languages of each value and a table of well-known languages (§2); seven other WALS chapters on case (§3); WALS cross-tables (§4); Grambank features on case, case on nouns and on pronouns, Grambank against WALS (§5); cases of nouns and pronouns in 14 Universal Dependencies treebanks (§6). |
| [`results/case-shares.md`](results/case-shares.md) | The share of each case among the nouns of 18 Universal Dependencies treebanks, one table per case. |
| [`results/case-map.json`](results/case-map.json) | The data behind the world map of WALS 49A. |

Some numbers in the first article come from elsewhere: the conlang counts were read from feature pages 21, 49 and 50 of [CALS](https://cals.info) on 20 December 2026, and every example form comes from the sources the articles cite.

## Sources

| Source | Version | Licence |
|---|---|---|
| WALS: Dryer & Haspelmath (eds.) 2013, *The World Atlas of Language Structures Online*, [wals.info](https://wals.info); features 49A and 50A by Oliver Iggesen, 28A by Matthew Baerman and Dunstan Brown, 21A by Balthasar Bickel and Johanna Nichols, 51A, 81A and 85A by Matthew S. Dryer, 52A by Thomas Stolz, Cornelia Stroh and Aina Urdze, 98A and 99A by Bernard Comrie, 117A and 121A by Leon Stassen | `cldf-datasets/wals` v2020.6, commit 81298aa | CC BY 4.0 |
| Grambank: Skirgård et al. 2023, *Grambank v1.0.3*, [doi.org/10.5281/zenodo.7844558](https://doi.org/10.5281/zenodo.7844558); described in Skirgård et al. 2023, *Science Advances* 9(16), eadg6175 | `grambank/grambank` tag v1.0.3, commit 7ae000c | CC BY 4.0 |
| Universal Dependencies 2.19, [universaldependencies.org](https://universaldependencies.org): Finnish-TDT, North_Sami-Giella, Erzya-JR, Turkish-BOUN, Uyghur-UDT, Kazakh-KTB, Georgian-GLC, Armenian-ArmTDP, Kurmanji-MG, Sanskrit-Vedic, Latin-CIRCSE, Latin-LLCT, Lithuanian-ALKSNIS, Russian-GSD, Croatian-SET, Icelandic-Modern, German-GSD, Romanian-RRT | each treebank at the commit of its `r2.19` tag, listed in `fetch.sh` | CC BY-SA 4.0 |
| Natural Earth 1:110m land, [naturalearthdata.com](https://www.naturalearthdata.com) | `nvkelso/natural-earth-vector` at commit ca96624 | public domain |

`case-map.json` is under CC BY 4.0. `case-counts.md` and `case-shares.md` adapt the Universal Dependencies treebanks and are under CC BY-SA 4.0. See [results/LICENSE.md](results/LICENSE.md).
