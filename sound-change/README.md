# Sound change

How many present-day languages have the sounds that common sound changes and their rare reverses start from, and what published studies have counted about the frequency of sound changes.

These are the counts behind part of the article [Lenition, assimilation, loss and the rest. Types of sound change.](https://lemula.app/linguistics/types-of-sound-change)

## Running

```sh
./fetch.sh data
mkdir -p results
python3 -I phoible_base_rates.py data results/base-rates.md
```

`fetch.sh` downloads PHOIBLE into `data/` (about 26 MB) and checks its SHA-256 sum. The script needs only the Python standard library, version 3.12 or later, uses no random numbers and runs in under a second. A rerun writes the same file byte for byte.

## Method

A count of changes, such as how often t became θ and how often θ became t, leaves out how many languages had the sound to start from. `phoible_base_rates.py` gives a rough measure of that: the share of PHOIBLE's 3,020 inventories that have each of eight sounds the article compares, k, t͡ʃ, s, h, p, f, t and θ. A sound counts with the place variants PHOIBLE writes for it, such as dental t̪ for t and t̠ʃ for t͡ʃ. Every inventory counts, several of one language included.

[`other-sources.md`](other-sources.md) reviews the sources that count sound changes or the processes behind them, and summarises the published counts the article cites, with pages.

## Limits

- PHOIBLE describes present-day languages, while many recorded changes start from a proto-language, so the shares are a rough guide only.
- A language with several inventories in PHOIBLE counts once for each of them.
- The published counts come from different samples: some balanced, some convenience samples or catalogues, most of them of present-day processes rather than historical changes. `other-sources.md` says which is which.

## Results

| File | Contents |
|---|---|
| [`results/base-rates.md`](results/base-rates.md) | The share of PHOIBLE inventories with each of the eight sounds. |
| [`other-sources.md`](other-sources.md) | Other sources that count sound changes, and the published counts the article cites. |

The article's counts of changes in the Index Diachronica are not part of this study: the Index is licensed CC BY-NC-SA 3.0, which bars commercial use.

## Sources

| Source | Version | Licence |
|---|---|---|
| PHOIBLE: Moran & McCloy (eds.) 2019, *PHOIBLE 2.0*, [phoible.org](https://phoible.org) | `phoible/dev` at commit 614c823 | CC BY-SA 3.0, as stated on phoible.org |

The results are under CC BY-SA 4.0; see [results/LICENSE.md](results/LICENSE.md).
