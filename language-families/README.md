# Language families and cognates

How many basic words related languages share, how that share falls with time and with borrowing, how often the daughters of a recorded ancestor agree on its word, which sound correspondences their cognates show, how many words unrelated languages have that look alike by chance, and how many families and isolates the world has.

These are the counts behind the article [Proto-languages, daughters and cognates. Language families.](https://lemula.app/linguistics/language-families)

## Running

```sh
./fetch.sh data
mkdir -p results
python3 -I family_counts.py data results/family-counts.md
```

`fetch.sh` downloads the sources into `data/` (about 73 MB) and checks their SHA-256 sums. The script needs only the Python standard library, version 3.12 or later, uses no random numbers and takes under a minute. A rerun writes the same file byte for byte.

## Method

The units and every way of counting are defined at the top of `family_counts.py`. In short:

### Shared words

IE-CoR gives each of 160 Indo-European varieties one main word, rarely two, for each of 170 meanings, and groups the words of one meaning into cognate sets. Two varieties share a meaning when their words are in the same cognate set. The share is the number of shared meanings over the meanings for which both have a word.

A cognate set that starts with a borrowing is a loan set. The main count leaves out parallel loan sets, in which each language borrowed the word for itself, and keeps the rest. Four other counts show how much loans change the result: every shared set, no loan sets at all, meanings with a loan dropped, and loans joined to the set of their source word.

On this basis the script compares chosen pairs, groups all 5,778 pairs of present-day varieties by their nearest common clade, sets old stages such as Latin and Vedic against their modern descendants, and counts which main words of Classical Latin the Romance languages keep.

### Do the daughters agree on the ancestor?

For each meaning, the cognate set that most of the daughters have is compared with the main word of the recorded ancestor: Latin against five or sixteen Romance languages, and Old Icelandic against six Scandinavian ones.

### Sound correspondences

Words of one cognate set are aligned sound by sound, and the pairs of aligned sounds are counted for Spanish and Portuguese, Spanish and Italian, and English and German, with first sounds of English and German, and of Latin and English, counted on their own.

### Look-alikes

Two words of the same meaning look alike when their first two consonants fall into the same two of Dolgopolsky's ten classes, as Turchin, Peiros & Gell-Mann (2010) apply the idea. The classes are LingPy's `dolgo` model, which Lexibank ships for every form.

The meanings are the 100 of Swadesh's list of 1955. Wordlists with at least 80 of them cover 1,188 languages of 220 Glottolog families and isolates; one list per family is kept, the one with most meanings, then the lowest SHA-256 of its ID. That gives 24,090 pairs of languages from different families that share at least 60 meanings. The same rule is then applied to known pairs, related and not, and to IE-CoR's cognates, to see how many real cognates it finds.

### Families

Families are Glottolog's top-level families, without the eight groups of another kind (sign languages, pidgins, artificial languages and the like). Isolates are languages with no family. Glottolog 5.3 is the base, and 5.4 is counted beside it to show what changed.

## Limits

- IE-CoR left out meanings that languages borrow often, so its shares of loans are lower than they would be for a whole vocabulary.
- The look-alike rule sees only consonant classes, and Lexibank's wordlists mix phonemic and spelling-like transcriptions. It measures chance resemblance roughly; it can't tell a cognate from a loan.
- One wordlist stands for each family in the look-alike sample, and most of those lists come from a single source dataset. A different choice of lists moves the averages a little; §5.3 of the results shows how much the rule and the sample change them.
- Counts of families and isolates follow one catalogue at one version. Other classifications give other numbers.

## Results

| File | Contents |
|---|---|
| [`results/family-counts.md`](results/family-counts.md) | All the tables: shared words in IE-CoR by pair, by closeness on the tree and over time, Latin words kept in Romance, agreement of daughters on the ancestor's word (§2), loans (§3), sound correspondences (§4), look-alikes between unrelated and related languages (§5), families of the world (§6). |

Some numbers in the article come from elsewhere: the share of loans in English across 1,460 meanings from the World Loanword Database (Grant 2009), and every example word from the sources the article cites.

## Sources

| Source | Version | Licence |
|---|---|---|
| IE-CoR: Heggarty, Anderson & Scarborough (eds.) 2024, *Indo-European Cognate Relationships database*, [doi.org/10.5281/zenodo.23183358](https://doi.org/10.5281/zenodo.23183358) | `lexibank/iecor` v1.2.1, commit dd1ebc9 | CC BY 4.0 |
| Lexibank 2: Blum, Barrientos, Englisch, Forkel, Greenhill, Rzymski & List 2026, [doi.org/10.5281/zenodo.20712996](https://doi.org/10.5281/zenodo.20712996) | `lexibank/lexibank-analysed` v2.2, commit 46a2c4c | CC BY 4.0; the [source datasets](https://github.com/lexibank/lexibank-analysed/blob/v2.2/etc/lexibank.tsv) have their own licences, and the six whose licences bar commercial use or derivatives are left out |
| Glottolog: Hammarström, Forkel, Haspelmath & Bank 2026, *Glottolog 5.3* and *5.4*, [glottolog.org](https://glottolog.org) | `glottolog-cldf` tags v5.3 (commit 072ca0d) and v5.4 (commit 84977fc) | CC BY 4.0 |

The look-alike rule follows Turchin, Peter, Peiros, Ilia & Gell-Mann, Murray. 2010. Analyzing genetic connections between languages by matching consonant classes. *Journal of Language Relationship* 3. 117–126.

The results are under CC BY 4.0; see [results/LICENSE.md](results/LICENSE.md).
