# Voice and valency

How common passives, antipassives, reflexives, reciprocals, causatives, applicatives and related constructions are in the world's languages, where they occur, and whether the antipassive goes with ergative alignment and the passive with accusative alignment.

These are the counts behind the article [Passive, antipassive, middle and the rest. Voice and valency.](https://lemula.app/linguistics/voice-and-valency)

## Running

```sh
./fetch.sh data
mkdir -p results
python3 -I voice_counts.py data/wals data/grambank results/wals-voice.md results/grambank-voice.md
```

`fetch.sh` downloads the sources into `data/` (about 56 MB) and checks their SHA-256 sums. The script needs only the Python standard library, version 3.12 or later, and runs in a few seconds. A rerun writes the same files byte for byte.

## Method

The groupings of values and every comparison are defined in `voice_counts.py`. [`summary.md`](summary.md) gives the main numbers in prose.

### Features

WALS has one chapter for each construction: reciprocals (106A), passives (107A), antipassives (108A, with their productivity in 108B), applicatives (109A and 109B), periphrastic causatives (110A) and causatives formed on the verb (111A). Each chapter has its own sample, from 118 to 373 languages. Grambank asks yes-or-no questions of about 2,400 languages, often one for a marker on the verb and one for a separate word, as GB147 and GB302 do for the passive. A combined feature is yes when either answer is yes and no only when both are no. Dialects are left out.

### Genera and families

In WALS a genus, a group of related languages about as old as Germanic or Romance, counts once in every cell where it has a language, and in a second count only for the value most of its languages have. Creoles, pidgins and sign languages count as one genus per language. Grambank has no genera, so its unit is the Glottolog family, with each isolate as a family of its own. A comparison holds in a macroarea when its direction is the same there at the level of genera or families.

### Voice and alignment

The antipassive and the passive are crossed with two WALS features of alignment: case on full noun phrases (98A) and person marking on the verb (100A). A third grouping calls a language ergative when either feature is ergative, and accusative when either is accusative and neither is ergative. In Grambank, alignment comes from flagging: whether P is marked differently from S anywhere (GB408), and whether A is (GB409). Fisher's exact test compares the groups. It treats languages and genera as independent, which they are not, so its p-values serve only to rank the comparisons.

Polinsky's WALS chapter 108 sorts the 48 antipassive languages into an ergative and an accusative column. The script compares her columns with the WALS alignment codes.

## Limits

- WALS samples are chosen per chapter, and crosses use only their overlap: 142 languages for 98A and 108A, 188 for 98A and 107A. The ergative groups hold 11 to 32 languages, and many macroareas have only a few genera in a group.
- 17 of the 48 antipassive languages in WALS have no alignment code, among them well-known ergative languages such as Dyirbal, Archi and Chechen.
- The datasets define the constructions differently. WALS 107A leaves out anticausatives and inverses; Grambank counts mediopassives and anticausatives as passives. WALS 108A needs no marker on the verb; Grambank GB148 asks for a productive bound marker. Grambank has no feature for the middle, the anticausative or the periphrastic causative.
- WALS 110A has no value for languages without a periphrastic causative, so it gives no share. Its author notes that many sources describe only the causative formed on the verb.
- Grambank families are coarse: Austronesian is one unit.

## Results

| File | Contents |
|---|---|
| [`results/wals-voice.md`](results/wals-voice.md) | WALS chapters 106–111: samples and overlaps, counts by value, genus and macroarea, the 48 antipassive languages with their alignment codes, and every cross with alignment. |
| [`results/grambank-voice.md`](results/grambank-voice.md) | Every Grambank feature of voice and valency with shares by macroarea and family, the crosses with flagging, and WALS against Grambank on shared languages. |
| [`summary.md`](summary.md) | A hand-written summary: how common each construction is, where it occurs, the antipassive and ergative alignment, the passive and accusative alignment, what the WALS chapters say, and caveats. |

Some numbers in the article come from elsewhere: the ranking of verb pairs from Haspelmath (1993) and Haspelmath et al. (2014), Heaton's (2017) counts of antipassives, and the counts of passives by case alignment that the article quotes from the [article on alignment](https://lemula.app/linguistics/morphosyntactic-alignment). The article's counts by case alignment use the standard nominative-accusative type of 98A alone: 33 of 46 languages with a passive and 3 of 36 with an antipassive. The grouped rows here add the marked-nominative type, which gives 37 of 52 and 3 of 41. Both are in `results/wals-voice.md`.

## Sources

| Source | Version | Licence |
|---|---|---|
| WALS: Dryer & Haspelmath (eds.) 2013, *The World Atlas of Language Structures Online*, [wals.info](https://wals.info); chapters 106 by Maslova & Nedjalkov, 107 by Siewierska, 108 and 109 by Polinsky, 110 and 111 by Song, 98 by Comrie, 100 by Siewierska | `cldf-datasets/wals` v2020.6, commit 81298aa | CC BY 4.0 |
| Grambank: Skirgård et al. 2023, *Grambank v1.0.3*, [doi.org/10.5281/zenodo.7844558](https://doi.org/10.5281/zenodo.7844558); described in *Science Advances* 9(16), eadg6175 | `grambank/grambank` v1.0.3, commit 7ae000c | CC BY 4.0 |

The results are under CC BY 4.0; see [results/LICENSE.md](results/LICENSE.md).
