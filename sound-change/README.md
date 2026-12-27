# Sound change

Which kinds of sound change are common and which are rare in the largest list of recorded changes, the Index Diachronica, how often a change and its reverse turn up, and how many present-day languages have the sounds such changes start from.

These are the counts behind the article [Lenition, assimilation, loss and the rest. Types of sound change.](https://lemula.app/linguistics/types-of-sound-change)

## Running

```sh
./fetch.sh data
mkdir -p results
python3 -I sound_change_counts.py data results/counts.md
python3 -I phoible_base_rates.py data results/base-rates.md
```

`fetch.sh` downloads the sources into `data/` (about 27 MB) and checks their SHA-256 sums. The scripts need only the Python standard library, version 3.12 or later, use no random numbers and run in about a second. A rerun writes the same files byte for byte.

`results/counts.md` is not stored here. It is built from the Index Diachronica, whose licence, CC BY-NC-SA 3.0, bars commercial use and asks that adaptations carry the same licence; the file the script writes falls under it. The script and this description are under MIT and CC BY 4.0 like the rest of the repository.

## Method

The units and every rule are defined in `sound_change_counts.py`. In short:

### The Index Diachronica

The Index Diachronica collects lists of sound changes, one section for each stage in the history of a language, such as Latin to French. Language builders compiled it from forum threads and published sources, and its last version, 10.2, dates from 2016. The study reads chridd's machine-readable conversion, which splits each change line into the sound before, the sound after and the context.

Sections 1 to 5 are front matter and stay out. So do section 46, which repeats vowel shifts given in other sections, and section 47, a list of changes language builders asked about because they look unlikely. That leaves 9,070 change lines in 694 sections and 40 top-level groups, most of them language families.

### Units

A change line holds one or more segment pairs (from > to); a chain a > b > c gives two pairs. A pair counts once per section, however many lines of the section repeat it under different conditions. Every row gives three measures:

- sections that list the pair. Sister languages share changes, so the Index copies some changes into several sections, and this measure counts them more than once.
- sources, the distinct stages the sections start from, so that "Proto-Tanna to Kwamera" and "Proto-Tanna to Lenakel" count once. This measure counts one change that happened twice in the daughters of one language, such as Indo-European p > f in Germanic and in Old Irish, only once.
- groups, the top-level groups of the Index. A change in ten groups happened at least ten times independently, so this is a lower bound. A few groups are disputed macro-families, such as Altaic, which makes the bound lower still.

### Kinds of change

A parser written for the study reads each side of a pair as IPA, with place, manner, voicing, length and secondary articulation for consonants and height, backness and rounding for vowels, or as one of the Index's class letters (V for any vowel, T for a voiceless stop and so on). It reads both sides of 13,597 of the 14,955 pairs (91%) and gives a kind to 12,923 (86%). The rest hold indexed reconstructions such as s₁ and h₂, variants with ~, tone numbers on consonants, clicks or prose.

The position of a change (word-final, between vowels and so on) comes from the contexts written on its line. A line without a context counts as unconditioned, which also catches conditions given in prose.

Two random samples of 40 pairs were checked by hand. The first found two parser errors, both fixed. The second found one real change left without a kind (Polish sʲ > ɕ), and glides counted as consonants in the position classes. There is no formal error rate.

### Sounds in PHOIBLE

`phoible_base_rates.py` counts the share of PHOIBLE's 3,020 inventories that have each of eight sounds the article compares: k, t͡ʃ, s, h, p, f, t and θ. A sound counts with the place variants PHOIBLE writes for it, such as dental t̪ for t and t̠ʃ for t͡ʃ. Every inventory counts, several of one language included.

## Limits

- The Index lists the changes its contributors wrote down. Well-studied languages have many lists: Indo-European accounts for 31% of the change lines and Austronesian, next, for 10%. Its preface warns that changes may appear more than once and makes no warrant that the lists are complete or correct.
- Sources vary in quality. 121 of the 694 sections cite Wikipedia among their sources, and 12 name only a contributor; `results/counts.md` §1 lists the twelve.
- A count leaves out how many languages had the sound a change starts from. The PHOIBLE shares are a rough guide only, since they describe present-day languages and many sections start from a proto-language.
- Vowel loss is undercounted, since many lists state it in prose ("final vowels are lost") or with class letters the parser reads only in part. Vowel nasalization written as VN > Ṽ falls under "other sequence change". Tone changes get no kind.
- Some sections, among them Bantu and Lakes Plain, give correspondences between a proto-language and a daughter rather than ordered changes. They are counted like the rest.
- A path such as p > f > h that runs over several stages sits in separate sections, which the count doesn't join.

## Results

| File | Contents |
|---|---|
| `results/counts.md` | The Index by group and source (§1), kinds of change (§2), 70 changes beside their reverses with the sections of the rare ones (§3), palatalization by consonant, trigger and outcome (§4), lenition paths (§5), loss and insertion by position (§6), the most frequent exact pairs (§7), vowel changes (§8), metathesis (§9) and the size of the Index's own list of curiosities (§10). It gives section numbers and titles and quotes no line of the Index. Built by `sound_change_counts.py`; not stored here. |
| [`results/base-rates.md`](results/base-rates.md) | The share of PHOIBLE inventories with each of the eight sounds. |
| [`other-sources.md`](other-sources.md) | Other sources that count sound changes or the processes behind them, and the published counts the article cites beside the Index. |

The published counts in the article, such as Bateman's on palatalization, come from the works it cites; `other-sources.md` summarises them with pages.

## Sources

| Source | Version | Licence |
|---|---|---|
| Index Diachronica: Pogostick Man (comp.) 2016, *Index Diachronica* v.10.2, in chridd's machine-readable conversion, searchable at [chridd.nfshost.com/diachronica](https://chridd.nfshost.com/diachronica/) | `chridd/diachronica` commit 0d8a979; the repository has left Bitbucket, and `fetch.sh` takes both files from [Software Heritage](https://archive.softwareheritage.org) by their SHA-256 | CC BY-NC-SA 3.0, as stated in its §2; chridd claims no copyright on the conversion |
| PHOIBLE: Moran & McCloy (eds.) 2019, *PHOIBLE 2.0*, [phoible.org](https://phoible.org) | `phoible/dev` at commit 614c823 | CC BY-SA 3.0, as stated on phoible.org |

`results/base-rates.md` is under CC BY-SA 4.0; see [results/LICENSE.md](results/LICENSE.md). `results/counts.md`, which you build yourself, falls under the Index's CC BY-NC-SA.
