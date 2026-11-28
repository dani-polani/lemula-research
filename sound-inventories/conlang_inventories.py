"""
Conlangs against natural languages: the full sound inventories of published constructed languages compared with
PHOIBLE, one inventory per language, as in inventory_counts.py.

Usage: conlang_inventories.py <data_dir> <conlangs_json> <out_md> [<out_json>]

  data_dir       the directory fetch.sh fills (PHOIBLE, Glottolog, PHOIBLE's UPSID table, CLIPS)
  conlangs_json  conlang inventories compiled from their creators' descriptions, each with its sources
  out_md         the report
  out_json       if given, receives the data of the article's figures and of the inventory checker's conlang view

Sample: the CLIPS inventories (Ng & Sleight 2023) that could be checked against a description, with
inventory_figures.CLIPS_CORRECTIONS applied, and every conlang of conlangs_json. The ten CLIPS conlangs with no
description to check against are left out (UNCHECKED_CLIPS); conlangs_json may describe one of them from a
description of its own.

Measures, all on consonants and monophthongs, sounds compared as inventory_figures.py compares them:
    - inventory size, distinct sounds across the sample and sounds in at least half of it, each against random
      samples of as many natural languages;
    - typicality: the mean share of natural languages that have each sound of an inventory (the frequency index of
      Ng & Sleight 2023, here on PHOIBLE), for each conlang against all natural languages;
    - over- and under-used sounds: the share of conlangs against the share of natural languages, and against the
      share of European languages (EUROPE: Glottolog's Eurasia macroarea within these bounds), since most of the
      conlangs' makers spoke European languages;
    - for the inventory checker, the number of conlangs with each of its sounds in any form (inventory_counts
      CHART_SOUNDS);
    - the natural languages each conlang shares most sounds with, and those closest to the conlangs on average:
      the sounds two inventories share out of all the sounds either has (Jaccard), over the checker's sounds in
      any form, so that an aspirated t counts with t and a long a with a, as in the figures of over-used sounds.
"""
import json
import statistics
import sys
import unicodedata
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import inventory_counts as ic  # noqa: E402
import inventory_figures as fig  # noqa: E402

UNCHECKED_CLIPS = {"aui", "barsoomian", "draconic", "furbish", "golic_volcan", "old_sindarin", "syldavian", "talossan",
                   "teonaht", "vulcan"}

# The checked CLIPS conlangs: name, creator, year first published, kind. Kinds as in conlangs_json: auxlang
# (auxiliary), engelang (engineered and philosophical), artlang-media (made for a film, a series or a game) and
# artlang-fiction (made for a book or the maker's own invented world).
CLIPS_CONLANGS = {
    "atlantean": ("Atlantean", "Marc Okrand", 2001, "artlang-media"),
    "brithenig": ("Brithenig", "Andrew Smith", 1996, "artlang-fiction"),
    "dothraki": ("Dothraki", "David J. Peterson", 2011, "artlang-media"),
    "dni": ("D'ni", "Richard A. Watson", 1997, "artlang-media"),
    "eskayan": ("Eskayan", "Mariano Datahan", 1920, "auxlang"),
    "esperanto": ("Esperanto", "L. L. Zamenhof", 1887, "auxlang"),
    "interlingua": ("Interlingua", "International Auxiliary Language Association", 1951, "auxlang"),
    "ithkuil_revised": ("Ithkuil", "John Quijada", 2011, "engelang"),
    "klingon": ("Klingon", "Marc Okrand", 1985, "artlang-media"),
    "laadan": ("Láadan", "Suzette Haden Elgin", 1984, "engelang"),
    "loglan": ("Loglan", "James Cooke Brown", 1960, "engelang"),
    "lojban": ("Lojban", "Logical Language Group", 1987, "engelang"),
    "navi": ("Na'vi", "Paul Frommer", 2009, "artlang-media"),
    "quenya": ("Quenya", "J. R. R. Tolkien", 1954, "artlang-fiction"),
    "sindarin": ("Sindarin", "J. R. R. Tolkien", 1954, "artlang-fiction"),
    "toki_pona": ("Toki Pona", "Sonja Lang", 2001, "engelang"),
    "tsolyani": ("Tsolyani", "M. A. R. Barker", 1975, "artlang-fiction"),
    "valyrian": ("High Valyrian", "David J. Peterson", 2013, "artlang-media"),
    "verdurian": ("Verdurian", "Mark Rosenfelder", 1995, "artlang-fiction"),
    "volapuk": ("Volapük", "Johann Martin Schleyer", 1879, "auxlang"),
    "wenedyk": ("Wenedyk", "Jan van Steenbergen", 2002, "artlang-fiction"),
}
KINDS = ("auxlang", "engelang", "artlang-media", "artlang-fiction")
NEAREST_KEPT = 3
CLOSEST_KEPT = 12
# Natural languages whose place among the closest to the conlangs the report gives whatever it is.
CLOSEST_NAMED = ("English", "French", "German", "Italian", "Polish", "Romanian", "Russian", "Spanish")
# Latitude and longitude bounds of Europe, from the Atlantic islands to the Urals and the Caucasus.
EUROPE = {"latitude": (35.0, 72.0), "longitude": (-25.0, 45.0)}
TYPICALITY_BINS = 40
RANKS_KEPT = 80


@dataclass(frozen=True)
class Conlang:
    key: str
    name: str
    creator: str
    year: int
    kind: str
    sources: tuple[str, ...]
    keys: fig.Keys


@dataclass(frozen=True)
class KeyInventory:
    """The parts of ic.Inventory that ic.has_chart_sound reads, for an inventory given as sound keys."""
    consonant_keys: frozenset[str]
    vowel_keys: frozenset[str]
    roots: frozenset[str]


def keys_of(consonants: list[str], vowels: list[str], name: str) -> fig.Keys:
    consonant_keys, vowel_keys = set(), set()
    for symbol in consonants:
        consonant_keys.add(ic.sound_key(ic.normalize_symbol(unicodedata.normalize("NFC", symbol)), "consonant"))
    for symbol in vowels:
        normal = ic.normalize_symbol(unicodedata.normalize("NFC", symbol))
        if not ic.is_monophthong(normal):
            raise ValueError(f"{name}: {symbol!r} is listed as a vowel but is not a monophthong")
        vowel_keys.add(ic.sound_key(normal, "vowel"))
    return fig.Keys(frozenset(consonant_keys), frozenset(vowel_keys))


def clips_conlangs(data_dir: Path) -> list[Conlang]:
    table = fig.upsid_table(data_dir / "upsid" / "UPSID_IPA_correspondences.tsv")
    names, codes = fig.clips_lists(data_dir / "clips" / "inventories.py")
    if set(names) != set(CLIPS_CONLANGS) | UNCHECKED_CLIPS:
        raise ValueError(f"CLIPS lists other conlangs than expected: {sorted(set(names) ^ (set(CLIPS_CONLANGS) | UNCHECKED_CLIPS))}")
    out = []
    for key, (name, creator, year, kind) in CLIPS_CONLANGS.items():
        keys = fig.corrected(key, fig.conlang_keys(codes[key], table))
        out.append(Conlang(key, name, creator, year, kind,
                           ("https://github.com/SaraBlalockNg/fake-upsid", "clips-corrections.md"), keys))
    return out


def compiled_conlangs(path: Path) -> list[Conlang]:
    data = json.loads(path.read_text(encoding="utf-8"))
    out = []
    for key, entry in data.items():
        if key in CLIPS_CONLANGS:
            raise ValueError(f"{key} is a checked CLIPS conlang; correct it in CLIPS_CORRECTIONS instead")
        if entry["kind"] not in KINDS:
            raise ValueError(f"{key}: unknown kind {entry['kind']!r}")
        if not entry["sources"]:
            raise ValueError(f"{key}: no source")
        out.append(Conlang(key, entry["name"], entry["creator"], int(entry["year"]), entry["kind"],
                           tuple(entry["sources"]), keys_of(entry["consonants"], entry["vowels"], key)))
    return out


def in_europe(lang: ic.Language, glottolog: ic.Glottolog) -> bool:
    row = glottolog.rows[lang.unit]
    if lang.macroarea != "Eurasia" or not row["Latitude"] or not row["Longitude"]:
        return False
    latitude, longitude = float(row["Latitude"]), float(row["Longitude"])
    return (EUROPE["latitude"][0] <= latitude <= EUROPE["latitude"][1]
            and EUROPE["longitude"][0] <= longitude <= EUROPE["longitude"][1])


def chart_set(inv) -> frozenset[str]:
    return frozenset(sound.symbol for sound in ic.CHART_SOUNDS if ic.has_chart_sound(inv, sound))


def shared(a: frozenset[str], b: frozenset[str]) -> float:
    return len(a & b) / len(a | b)


def typicality_histogram(values: list[float]) -> list[int]:
    counts = [0] * TYPICALITY_BINS
    for value in values:
        counts[min(TYPICALITY_BINS - 1, int(value * TYPICALITY_BINS))] += 1
    return counts


def build(data_dir: Path, conlangs_path: Path) -> tuple[str, dict]:
    invs = ic.load_phoible(data_dir / "phoible" / "phoible.csv", include_marginal=False)
    glottolog = ic.Glottolog(ic.load_csv(data_dir / "glottolog" / "languages.csv"))
    units, _ = ic.group_by_unit(glottolog, invs)
    langs = ic.select(glottolog, units, ic.choose_drawn)
    natural = [fig.inventory_keys(lang.inv) for lang in langs]
    share = fig.shares([k.all for k in natural])

    conlangs = clips_conlangs(data_dir) + compiled_conlangs(conlangs_path)
    by_key = {c.key: c for c in conlangs}
    comparison = fig.conlang_comparison(natural, {c.key: c.keys for c in conlangs}, share)
    typicality = {key: (value, below) for key, value, below in comparison["typicality"]}

    chart_counts = {sound.symbol: sum(1 for c in conlangs if ic.has_chart_sound(
        KeyInventory(c.keys.consonants, c.keys.vowels, c.keys.roots), sound)) for sound in ic.CHART_SOUNDS}
    by_kind = {kind: [typicality[c.key][0] for c in conlangs if c.kind == kind] for kind in KINDS}
    natural_sets = [(lang.name, chart_set(lang.inv)) for lang in langs]
    conlang_sets = {c.key: chart_set(KeyInventory(c.keys.consonants, c.keys.vowels, c.keys.roots)) for c in conlangs}
    nearest = {c.key: sorted(((round(shared(conlang_sets[c.key], sounds), 2), name) for name, sounds in natural_sets),
                             key=lambda pair: (-pair[0], pair[1]))[:NEAREST_KEPT] for c in conlangs}
    closeness = sorted(((round(statistics.mean(shared(s, sounds) for s in conlang_sets.values()), 3), name)
                        for name, sounds in natural_sets), key=lambda pair: (-pair[0], pair[1]))
    closest_rank = {name: rank for rank, (_, name) in enumerate(closeness, start=1)}
    # A language's place depends on the description drawn for it, so every PHOIBLE inventory of a named language is
    # placed among the drawn ones.
    by_name = {lang.name: lang for lang in langs}
    closest_ranges = {}
    for name in CLOSEST_NAMED:
        means = [statistics.mean(shared(s, chart_set(inv)) for s in conlang_sets.values())
                 for inv in units[by_name[name].unit]]
        ranks = [1 + sum(1 for value, _ in closeness if value > mean) for mean in means]
        closest_ranges[name] = [min(ranks), max(ranks), len(ranks)]
    conlang_qualities = sorted(len({ic.root_key(k, "vowel") for k in c.keys.vowels}) for c in conlangs)
    europe = [lang for lang in langs if in_europe(lang, glottolog)]
    europe_counts = {sound.symbol: sum(1 for lang in europe if ic.has_chart_sound(lang.inv, sound))
                     for sound in ic.CHART_SOUNDS}

    data = {
        "source": "CLIPS (Ng & Sleight 2023), corrected; conlang descriptions as listed; PHOIBLE 2.0, one inventory "
                  "per Glottolog 5.3 language; calculated by Lemula, CC BY-SA 4.0",
        "conlangs": [[c.name, c.kind, len(c.keys.all), typicality[c.key][0], typicality[c.key][1]]
                     for c in sorted(conlangs, key=lambda c: typicality[c.key][0])],
        "naturalTypicality": typicality_histogram(comparison["natural_typicality"]),
        "naturalTypicalityMedian": round(statistics.median(comparison["natural_typicality"]), 3),
        "naturalTypicalityRange": [round(fig.quantile(comparison["natural_typicality"], q), 3) for q in (0.05, 0.95)],
        "sizes": comparison["sizes"],
        "types": comparison["types"],
        "core": comparison["core"],
        "rank": {name: values[:RANKS_KEPT] for name, values in comparison["rank"].items()},
        "over": comparison["over"],
        "under": comparison["under"],
        "checker": {"conlangs": len(conlangs), "sounds": chart_counts},
        "europe": {"languages": len(europe), "sounds": europe_counts},
        "nearest": {c.name: [[name, value] for value, name in nearest[c.key]] for c in conlangs},
        "closest": [[name, value] for value, name in closeness[:CLOSEST_KEPT]],
        "closestRanks": {name: closest_rank[name] for name in CLOSEST_NAMED},
        "closestRanges": closest_ranges,
        "vowelQualities": {"conlangMedian": statistics.median(conlang_qualities),
                           "conlangFive": sum(1 for q in conlang_qualities if q == 5),
                           "naturalMedian": statistics.median(lang.inv.quality_count for lang in langs)},
    }

    r = ic.Report()
    r.w("# Conlangs against natural languages")
    r.w()
    r.w("Generated by `conlang_inventories.py`; do not edit by hand, rerun the script. Natural languages as in "
        "`counts.md`: PHOIBLE 2.0, one inventory per Glottolog 5.3 language, marginal phonemes left out. Conlangs: "
        f"{len(CLIPS_CONLANGS)} CLIPS inventories checked against their descriptions and corrected "
        "(`clips-corrections.md`), and the conlangs of the compiled file, each with its sources. Inventories: "
        "consonants and monophthongs.")
    r.w()
    r.w(f"{len(conlangs)} conlangs: " + ", ".join(f"{kind} {sum(1 for c in conlangs if c.kind == kind)}"
                                                  for kind in KINDS) + ".")
    r.w()
    r.w("## 1. Size and variety")
    r.w()
    c = comparison
    r.w(f"Median inventory: {c['sizes']['conlang']:g} sounds in conlangs, {c['sizes']['natural']:g} in natural "
        "languages.")
    r.w()
    r.w(f"Distinct sounds across the {len(conlangs)} conlangs: {c['types']['conlang']}. Across {fig.SAMPLE_DRAWS:,} "
        f"random samples of {len(conlangs)} natural languages: median {c['types']['p50']}, 5-95% "
        f"{c['types']['p5']}-{c['types']['p95']}.")
    r.w()
    r.w(f"Sounds in at least half of the inventories: conlangs {c['core']['conlang']}; natural samples median "
        f"{c['core']['p50']}, 5-95% {c['core']['p5']}-{c['core']['p95']}.")
    r.w()
    r.w(ic.md_table(["Rank", "Conlangs", "Natural median", "Natural 5-95%"],
                    [[rank, f"{c['rank']['conlang'][rank - 1] / 10:.0f}%" if rank <= len(c['rank']['conlang'])
                      else "0%", f"{c['rank']['p50'][rank - 1] / 10:.0f}%",
                      f"{c['rank']['p5'][rank - 1] / 10:.0f}-{c['rank']['p95'][rank - 1] / 10:.0f}%"]
                     for rank in (1, 5, 10, 15, 20, 25, 30, 40, 50, 60, 80)]))
    r.w()
    r.w("## 2. Typicality")
    r.w()
    r.w("The mean share of natural languages that have each sound of the inventory. Natural languages: median "
        f"{statistics.median(c['natural_typicality']):.3f}, 5-95% {fig.quantile(c['natural_typicality'], 0.05):.3f}-"
        f"{fig.quantile(c['natural_typicality'], 0.95):.3f}.")
    r.w()
    r.w(ic.md_table(["Conlang", "Kind", "Sounds", "Typicality", "Natural languages below"],
                    [[by_key[key].name, by_key[key].kind, len(by_key[key].keys.all), f"{value:.3f}", f"{below}%"]
                     for key, value, below in sorted(c["typicality"], key=lambda t: t[1])]))
    r.w()
    r.w(ic.md_table(["Kind", "Conlangs", "Median typicality"],
                    [[kind, len(values), f"{statistics.median(values):.3f}" if values else "-"]
                     for kind, values in by_kind.items()]))
    r.w()
    r.w("## 3. Over- and under-used sounds")
    r.w()
    r.w(f"Sounds in at least {fig.OVER_UNDER_MIN_SHARE:.0%} of the conlangs or of the natural languages, by the "
        "difference between the two shares.")
    r.w()
    r.w(ic.md_table(["Over-used in conlangs", "Conlangs", "Natural"],
                    [[k, f"{a / 10:.0f}%", f"{b / 10:.0f}%"] for k, a, b in c["over"]]))
    r.w()
    r.w(ic.md_table(["Under-used in conlangs", "Conlangs", "Natural"],
                    [[k, f"{a / 10:.0f}%", f"{b / 10:.0f}%"] for k, a, b in c["under"]]))
    r.w()
    r.w(f"Conlang sounds no natural language in the sample has: {' '.join(c['absent']) or 'none'}.")
    r.w()
    r.w("## 4. The inventory checker's sounds")
    r.w()
    r.w("Conlangs and European languages with each sound of the checker in any form, as `checker.json` counts all "
        f"natural languages. European languages: {len(europe)} of the sample, in Glottolog's Eurasia macroarea between "
        f"latitudes {EUROPE['latitude'][0]:g} and {EUROPE['latitude'][1]:g} and longitudes {EUROPE['longitude'][0]:g} "
        f"and {EUROPE['longitude'][1]:g}.")
    r.w()
    r.w(ic.md_table(["Sound", "Conlangs", "European languages"],
                    [[symbol, f"{count} ({count / len(conlangs):.0%})",
                      f"{europe_counts[symbol]} ({europe_counts[symbol] / len(europe):.0%})"]
                     for symbol, count in chart_counts.items() if count or europe_counts[symbol]]))
    r.w()
    r.w("## 5. Nearest natural languages")
    r.w()
    r.w("Shared sounds: the sounds two inventories have in common out of all the sounds either has, over the checker's "
        "sounds in any form.")
    r.w()
    r.w(ic.md_table(["Conlang", "Natural languages with the most shared sounds"],
                    [[c.name, "; ".join(f"{name} {value:.2f}" for value, name in nearest[c.key])] for c in conlangs]))
    r.w()
    r.w(f"Natural languages closest to the conlangs on average (mean shared sounds over the {len(conlangs)} conlangs):")
    r.w()
    r.w(ic.md_table(["Rank", "Language", "Mean shared sounds"],
                    [[rank, name, f"{value:.3f}"] for rank, (value, name) in enumerate(closeness[:CLOSEST_KEPT], start=1)]))
    r.w()
    r.w("Places of named languages among the " + f"{len(natural_sets):,}: "
        + ", ".join(f"{name} {closest_rank[name]}" for name in CLOSEST_NAMED) + ". Every PHOIBLE inventory of "
        "each, placed among the drawn languages (best to worst, number of inventories): "
        + ", ".join(f"{name} {lo}-{hi} ({n})" for name, (lo, hi, n) in closest_ranges.items()) + ".")
    r.w()
    r.w(f"Vowel qualities: median {statistics.median(conlang_qualities):g} in conlangs, "
        f"{sum(1 for q in conlang_qualities if q == 5)} of the {len(conlangs)} with exactly five; median "
        f"{statistics.median(lang.inv.quality_count for lang in langs):g} in natural languages.")
    r.w()
    r.w("## 6. Inventories")
    r.w()
    r.w(ic.md_table(["Conlang", "Creator", "Year", "Kind", "Sounds", "Inventory", "Sources"],
                    [[cl.name, cl.creator, cl.year, cl.kind, len(cl.keys.all),
                      " ".join(sorted(ic.display(k) for k in cl.keys.all)), " ".join(cl.sources)]
                     for cl in sorted(conlangs, key=lambda cl: cl.name)]))
    return r.text(), data


def main() -> None:
    if len(sys.argv) not in (4, 5):
        sys.exit(__doc__)
    text, data = build(Path(sys.argv[1]), Path(sys.argv[2]))
    Path(sys.argv[3]).write_text(text, encoding="utf-8")
    if len(sys.argv) == 5:
        Path(sys.argv[4]).write_bytes(ic.compact(data))


if __name__ == "__main__":
    main()
