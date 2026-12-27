# Language universals

How many languages of the World Atlas of Language Structures (WALS) follow each of Greenberg's (1963) universals that its features can test, how often the predicted value occurs without the condition, and whether a universal still holds when related languages count once and each part of the world is checked on its own. Dryer's correlations with the order of verb and object and three tests from phonology and the lexicon are counted the same way.

These are the counts behind the article [Language universals. Greenberg's list and what holds today.](https://lemula.app/linguistics/language-universals)

## Running

```sh
./fetch.sh data
mkdir -p results
python3 -I wals_universals.py data/wals results/wals-counts.md results/wals-exceptions.csv
```

`fetch.sh` downloads WALS into `data/` (about 5 MB) and checks the SHA-256 sums. The script needs only the Python standard library, version 3.12 or later, and runs in about a second. A rerun writes the same files byte for byte.

## Method

The tests and every way of counting are defined in `wals_universals.py`, and each section of the results repeats Greenberg's wording beside the reading used for WALS. In short:

### Tests

A test crosses two WALS features, sometimes one or three, and scores the languages coded for all of them. Each language follows the universal, breaks it, or is not scored. Values the universal says nothing about, such as no dominant order or no adpositions, stay visible in the tables and are left out of the shares.

- 27 tests of Greenberg's universals: 1 to 5, 7, 9 to 12, 17, 18, 21, 24, 27, 30, 36, 38, 41, 43 and 45. Universal 12 is split into its two halves. Universal 18 is tested for demonstratives, for numerals and for both, Universal 21 as a whole and by halves, and Universal 41 with two WALS features for case.
- 6 of Dryer's correlations with the order of object and verb. The order of adjective and noun is the control: Dryer (1988) showed that it does not follow the order of verb and object.
- 3 tests from phonology and the lexicon: voiced fricatives and voiced plosives (WALS 4A), nasal consonants (18A), and separate words for blue, red and yellow (134A, 135A).

Universals 7, 10, 11, 30, 38 and 43 are approximations, since no WALS feature asks Greenberg's question. The results list the universals WALS can't test, with the reason for each.

### Base rates

For an implication "if X, then Y", the share of Y among languages without X is given as well. A high share says little when Y is common anyway. 92% of languages with gender mark the plural on nouns, and so do 91% of languages without gender.

### Genera and macroareas

WALS puts every language in a genus, a group of related languages about as old as Germanic or Romance. A genus counts in every cell where it has a language, and in a second count only for the outcome most of its languages have. Creoles, pidgins and sign languages, which WALS files under one pseudo-genus each, count as one genus per language. Following Dryer (1989, 1992), a tendency holds in a macroarea when the genera that follow it outnumber those with an exception. WALS has six macroareas.

## Limits

- Each WALS feature has its own sample, and a test uses only the languages coded for all its features. Scored samples run from 12 languages (Universal 11) to 1,187 (Universal 1).
- WALS codes the dominant order, not every order a language allows. Greenberg often included alternative orders, so a test can be stricter or looser than his wording; each section says how.
- WALS has many languages from well-described regions and large families. Counting genera removes most of the weight of close relatives. It doesn't remove neighbours that borrowed an order from each other, and the macroarea check catches those only roughly.
- The CLDF dataset is a 2020 export of WALS Online 2013. Some codings may have been revised in the literature since.

## Results

| File | Contents |
|---|---|
| [`results/wals-counts.md`](results/wals-counts.md) | A summary table of all 36 tests and the main findings; for each test Greenberg's wording, how it is read in WALS, the tables by language and by genus, the base rate, the exceptions by family and the counts by macroarea; the universals WALS can't test. |
| [`results/wals-exceptions.csv`](results/wals-exceptions.csv) | Every exception language of every test, with its family, genus, macroarea and WALS values. |

Some numbers in the article come from elsewhere: Greenberg's own sample and notes, Dryer's counts by genus (1989, 1992), Cinque's (2005) count of orders under Universal 20, and the claims Verkerk et al. (2025) tested on Grambank.

## Sources

| Source | Version | Licence |
|---|---|---|
| WALS: Dryer & Haspelmath (eds.) 2013, *The World Atlas of Language Structures Online*, [wals.info](https://wals.info) | `cldf-datasets/wals` v2020.6, commit 81298aa | CC BY 4.0 |

The wording of the universals quoted in the results is from Greenberg, Joseph H. 1963. Some universals of grammar with particular reference to the order of meaningful elements. In Greenberg, Joseph H. (ed.), *Universals of language*, 58–90. Cambridge, MA: MIT Press. The genus and macroarea checks follow Dryer, Matthew S. 1989. Large linguistic areas and language sampling. *Studies in Language* 13(2). 257–292, and Dryer, Matthew S. 1992. The Greenbergian word order correlations. *Language* 68(1). 81–138.

The results are under CC BY 4.0; see [results/LICENSE.md](results/LICENSE.md).
