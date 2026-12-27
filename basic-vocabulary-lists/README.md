# Basic vocabulary lists

Which meanings the basic vocabulary lists share, from Swadesh's lists to the short lists of stable meanings, the regional lists and the NSM primes, how many of each list's meanings two large topical lists hold, and which meanings only one list has.

These are the counts behind the article [Not only Swadesh. Basic vocabulary lists.](https://lemula.app/linguistics/basic-vocabulary-lists)

## Running

```sh
./fetch.sh data
mkdir -p results
python3 -I overlap.py data results/overlap.md
```

`fetch.sh` downloads sixteen concept lists from Concepticon into `data/` (under 1 MB) and checks their SHA-256 sums. The script needs only the Python standard library, version 3.12 or later, uses no random numbers and runs in under a second. A rerun writes the same file byte for byte.

## Method

The rules are defined at the top of `overlap.py`, each with a comment.

### The lists

Every list is read from its copy in Concepticon:

| Name in the tables | Concepticon list | Publication |
|---|---|---|
| Swadesh 100 | Swadesh-1955-100 | Swadesh 1955 |
| Swadesh 207 | Wiktionary-2003-207 | Swadesh 1952 and 1955, merged |
| Dolgopolsky 15 | Dolgopolsky-1964-15 | Dolgopolsky 1964 |
| Yakhontov 35 | Yakhontov-1956-35 | Starostin 1991 |
| GLD 110 | Kassian-2010-116 | Kassian et al. 2010 |
| GLD 50 | Starostin-2010-50 | Starostin 2010 |
| ASJP 40 | Holman-2008-40 | Holman et al. 2008 |
| Leipzig–Jakarta | Tadmor-2009-100 | Tadmor 2009 |
| Ultraconserved 23 | Pagel-2013-23 | Pagel et al. 2013 |
| ABVD 210 | Blust-2008-210 | Greenhill, Blust & Gray 2008 |
| CALMSEA | Matisoff-1978-200 | Matisoff 1978, 2000 |
| NSM primes | Goddard-2011-63 | Goddard 2011 |
| IDS | Key-2016-1310 | Key & Comrie 2023 |
| WOLD | Haspelmath-2009-1460 | Haspelmath & Tadmor 2009 |
| Buck | Buck-1949-1110 | Buck 1949 |
| SILCAWL | Snider-2004-1700 | Snider & Roberts 2004 |

Concepticon holds two versions of the 207-item list. Wiktionary-2003-207 is the merger of Swadesh's lists of 1952 and 1955 that is usually cited; Comrie-1977-207 is an earlier merger with other glosses. For Blust's list the study takes the ABVD's 210 of 2008, the list the database collects, rather than Blust's 200 of 1981. Swadesh's lists of 1950 and 1952 stay out, since the 207 holds the 1952 list.

### Meanings

An item counts as the concept set Concepticon links it to. An item with no link is left out, and an item linked to two sets counts twice.

Concepticon links some items to a narrower or a broader set than other lists link the same basic meaning to: HEAD LOUSE beside LOUSE, ARM OR HAND beside HAND, WE (INCLUSIVE) beside WE. Such sets count as one meaning, by the table `SAME_MEANING` in the script. A set that joins two meanings, as CALMSEA's "ear/hear" and "sun/day", counts as the first, and Dolgopolsky's single item for "who" and "what" counts as "who". Concepticon also gives some items of different sense one set: ASJP's "breast (woman's)" and the GLD's "breast" (the chest) count as one meaning, and "leg/foot" counts as "foot".

Two links are corrected. The first row of the 2011 NSM chart holds I and YOU, and Concepticon links it to I alone, so the script counts both. CALMSEA's "palm" sits among the body parts, between "finger/toe" and "penis", and Concepticon links it to PALM TREE, so the script counts PALM OF HAND. The second correction rests on the order of the list.

A list's size is the number of meanings it comes to. The GLD's 116 rows come to 110, since its semantic specification splits I and me, inclusive and exclusive we, and two senses each of "round", "thin" and "you" into separate rows. CALMSEA comes to 210: Concepticon's copy, taken from the reprint of 2000, holds the 200 numbered items, nine sub-items numbered from 51a to 200b, and item 30 ("vagina or breast/milk") linked to two sets. The NSM primes come to 57 of the chart's 63: Concepticon links 56 rows, and the correction adds YOU.

### Tables

The meanings on most lists and the meanings only one list has are counted over eleven comparative lists, Swadesh 100 to CALMSEA. The NSM primes join the second count only, since they show what the comparative lists leave out. The coverage table checks each basic list against the IDS and WOLD.

## Limits

- Every count rests on Concepticon's links, and a link is a judgement of sense. Another reading of an item can move a cell.
- Concepticon links Buck's list (1,032 of 1,110 entries, taken from the book's index of headings) and SILCAWL (1,403 of 1,700) only in part. A coverage column for either would show meanings as missing that the list has, so both appear only in the last table.
- Concepticon has the NSM charts of 2001 (42 primes), 2002 (59) and 2011 (63), not the current chart of 65. Seven rows of the 2011 chart have no link: be (specificational), be (locational), like~way, maybe, for some time, moment, on one side.
- Two lists share a meaning when both link an item to the same concept set. Their glosses and notes, which guide the collector, can still differ.

## Results

| File | Contents |
|---|---|
| [`results/overlap.md`](results/overlap.md) | The meanings each pair of the twelve basic lists shares, how many meanings of each list the IDS and WOLD hold, the meanings on nine or more of the eleven comparative lists, the meanings only one list has, and how many items of each Concepticon list are linked. |

The article's tables also include Lemula's two word lists, matched through WOLD. They are not part of this study.

## Sources

| Source | Version | Licence |
|---|---|---|
| Concepticon: List, Tjuka, Blum, Kučerová, Barrientos Ugarte, Rzymski, Greenhill & Forkel (eds.) 2025, *Concepticon 3.4.0*, [doi.org/10.5281/zenodo.14923393](https://doi.org/10.5281/zenodo.14923393) | `concepticon/concepticon-data` tag v3.4.0, commit 918bc44 | CC BY 4.0 |

The lists themselves come from these publications:

- Buck, Carl Darling. 1949. *A dictionary of selected synonyms in the principal Indo-European languages: A contribution to the history of ideas*. Chicago: University of Chicago Press.
- Dolgopolsky, Aharon B. 1964. Gipoteza drevnejšego rodstva jazykovyx semej Severnoj Evrazii s verojatnostnoj točki zrenija [A probabilistic hypothesis of the oldest relationship among the language families of Northern Eurasia]. *Voprosy jazykoznanija* 1964(2). 53–63.
- Goddard, Cliff. 2011. Chart of NSM semantic primes, 4 January 2011.
- Greenhill, Simon J., Blust, Robert & Gray, Russell D. 2008. The Austronesian Basic Vocabulary Database: From bioinformatics to lexomics. *Evolutionary Bioinformatics* 4. 271–283.
- Haspelmath, Martin & Tadmor, Uri (eds.) 2009. *World Loanword Database.* Leipzig: Max Planck Institute for Evolutionary Anthropology. [wold.clld.org](https://wold.clld.org).
- Holman, Eric W., Wichmann, Søren, Brown, Cecil H., Velupillai, Viveka, Müller, André & Bakker, Dik. 2008. Explorations in automated language classification. *Folia Linguistica* 42(3–4). 331–354.
- Kassian, Alexei, Starostin, George, Dybo, Anna & Chernov, Vasiliy. 2010. The Swadesh wordlist: An attempt at semantic specification. *Journal of Language Relationship* 4. 46–89.
- Key, Mary Ritchie & Comrie, Bernard (eds.) 2023. *The Intercontinental Dictionary Series.* Leipzig: Max Planck Institute for Evolutionary Anthropology. [ids.clld.org](https://ids.clld.org).
- Matisoff, James A. 1978. *Variational semantics in Tibeto-Burman: The "organic" approach to linguistic comparison* (Occasional Papers of the Wolfenden Society on Tibeto-Burman Linguistics 6). Philadelphia: Institute for the Study of Human Issues.
- Matisoff, James A. 2000. On the uselessness of glottochronology for the subgrouping of Tibeto-Burman. In Renfrew, Colin, McMahon, April & Trask, Larry (eds.), *Time depth in historical linguistics*, vol. 2, 333–371. Cambridge: McDonald Institute for Archaeological Research.
- Pagel, Mark, Atkinson, Quentin D., Calude, Andreea S. & Meade, Andrew. 2013. Ultraconserved words point to deep language ancestry across Eurasia. *Proceedings of the National Academy of Sciences* 110(21). 8471–8476.
- Snider, Keith & Roberts, James. 2004. SIL Comparative African Word List (SILCAWL). *Journal of West African Languages* 31(2). 73–122.
- Starostin, George. 2010. Preliminary lexicostatistics as a basis for language classification: A new approach. *Journal of Language Relationship* 3. 79–116.
- Starostin, Sergej A. 1991. *Altajskaja problema i proisxoždenie japonskogo jazyka* [The Altaic problem and the origin of the Japanese language]. Moscow: Nauka.
- Swadesh, Morris. 1952. Lexico-statistic dating of prehistoric ethnic contacts: With special reference to North American Indians and Eskimos. *Proceedings of the American Philosophical Society* 96(4). 452–463.
- Swadesh, Morris. 1955. Towards greater accuracy in lexicostatistic dating. *International Journal of American Linguistics* 21(2). 121–137.
- Tadmor, Uri. 2009. Loanwords in the world's languages: Findings and results. In Haspelmath, Martin & Tadmor, Uri (eds.), *Loanwords in the world's languages: A comparative handbook*, 55–75. Berlin: De Gruyter Mouton.

The results are under CC BY 4.0; see [results/LICENSE.md](results/LICENSE.md).
