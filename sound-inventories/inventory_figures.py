#!/usr/bin/env python3
"""Figure data for the sound inventories study: groups of sounds that come together, a world map of inventories, the
consonant and vowel charts by frequency, and full conlang inventories (CLIPS) against natural languages.

Usage:
    python3 -I inventory_figures.py <data-dir> <out_md> <out_json>

<data-dir> is the directory fetch.sh fills. Besides the files inventory_counts.py reads, it uses:
    upsid/UPSID_IPA_correspondences.tsv  PHOIBLE's table from UPSID ASCII codes to IPA (phoible/dev 614c823).
    clips/inventories.py                 CLIPS (Ng & Sleight 2023): 31 published conlangs in UPSID ASCII codes,
                                         github.com/SaraBlalockNg/fake-upsid at 48f4ac1, MIT licence. Parsed as
                                         data with ast, never imported.
    ne/ne_110m_land.geojson              Natural Earth 1:110m land, public domain (nvkelso/natural-earth-vector
                                         at ca96624).
Needs numpy, scipy and networkx; <out_md> records their versions. On NixOS:
    nix-shell -p "python3.withPackages (ps: [ps.numpy ps.scipy ps.networkx])" --run "python3 -I ..."
A rerun with the same library versions writes the same files.

The sample is inventory_counts.py's main unit: one inventory per Glottolog language, marginal phonemes left out.
An inventory here is its consonants and monophthongs as sound keys (inventory_counts.sound_key). Diphthongs are left
out on both sides: PHOIBLE's sources list them inconsistently, and the CLIPS lists mix them in unevenly.

Groups of sounds:
    - Sounds in at least 3% of languages.
    - Presence corrected for inventory size: 1 or 0 minus the sound's share among languages in the same tenth of
      inventory sizes. Large inventories have more of everything, so without the correction most rare sounds
      correlate with each other.
    - Pearson correlation of the corrected values; a graph joins two sounds when it is above 0.05.
    - Louvain communities (networkx, resolution 1.3) in 100 runs with seeds 0-99. Two sounds share a group when
      average linkage on the share of runs that put them together joins them at 0.5 or more: a single run depends
      on its seed and on the order of the sounds.
    - The pair matrix: the 7 sounds of each group that come most often with the rest of it (pairs with its other
      sounds, observed over expected, pooled), and for every two of them the number of languages that have both
      against the number expected if the two were independent within each tenth of inventory sizes. Sounds in
      half of all languages or more go with everything; the matrix leaves them out.
    - Where a group lives: languages with at least two of its characteristic sounds (those in fewer than a quarter
      of all languages), by Glottolog macroarea, against the macroarea shares of the whole sample. The world map
      marks the same languages.

Conlangs: the 31 CLIPS inventories converted with PHOIBLE's table, codes the table lacks mapped by hand
(CLIPS_EXTRA_CODES), then CLIPS_CORRECTIONS applied. Natural languages are compared through random samples of 31.
"""
import ast
import csv
import json
import math
import random
import statistics
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import inventory_counts as ic  # noqa: E402

import networkx as nx  # noqa: E402
import numpy as np  # noqa: E402
import scipy  # noqa: E402
from scipy.cluster.hierarchy import fcluster, linkage  # noqa: E402
from scipy.spatial.distance import squareform  # noqa: E402

GROUP_MIN_SHARE = 0.03
EDGE_MIN_CORRELATION = 0.05
LOUVAIN_RESOLUTION = 1.3
LOUVAIN_RUNS = 100
CONSENSUS_CUT = 0.5
MATRIX_SOUNDS_PER_GROUP = 7
COMMON_SHARE = 0.5
CHARACTERISTIC_SHARE = 0.25
# A group is named after the one marker sound it holds; the run fails when groups and markers stop matching.
GROUP_MARKERS = {
    "kp": "west-africa",
    "tʰ": "asia",
    "kʼ": "ejectives",
    "ʈ": "australia",
    "mb": "prenasalized",
    "ĩ": "nasal-vowels",
    "iː": "long-vowels",
    "kʷ": "labialized",
    "β": "spirants",
}

SAMPLE_SEED = 599
SAMPLE_DRAWS = 2000
RANKS_SHOWN = 200
SLOPE_RANKS = 60
OVER_UNDER_MIN_SHARE = 0.1

# CLIPS codes PHOIBLE's UPSID table lacks. Suffixes ':' (long) and '{~}' (nasalized) are read generally.
CLIPS_EXTRA_CODES = {
    "p'": ("pʼ", "consonant"), "t'": ("tʼ", "consonant"), "k'": ("kʼ", "consonant"), "q'": ("qʼ", "consonant"),
    "tD'": ("t̪ʼ", "consonant"), "ts'": ("tsʼ", "consonant"), "tS'": ("tʃʼ", "consonant"),
    "?'": ("ʔʼ", "consonant"), "sW": ("sʷ", "consonant"), "rA.": ("ɻ", "consonant"), "rAW.": ("ɻʷ", "consonant"),
    "ps": ("ps", "consonant"), "bz": ("bz", "consonant"), "ks": ("ks", "consonant"), "gz": ("ɡz", "consonant"),
    "thlF": ("tɬʰ", "consonant"), "tsD": ("t̪s̪", "consonant"), "dzD": ("d̪z̪", "consonant"),
    "tC,": ("tɕ", "consonant"), "s,": ("ɕ", "consonant"), "kj": ("kʲ", "consonant"),
    "i_cen": ("ɨ", "vowel"), "E9": ("ɛˤ", "vowel"),
}
# Vowel sequences in the CLIPS lists that the UPSID table does not have as diphthongs.
CLIPS_DIPHTHONGS = {
    "aI", "aU", "eI", "EI", "EU", "OE", "OI", "oI", "oU", "iU", "uI", "UI", "IU", "OU", "3I", "3U", '"@I', '"@U',
    "E)I", "E)U", "a_j", "Ej", "Ij", "oj", "uj", "a_w", "Ew", "Iw", "ii", "io:", "eIa", "eua", "o:y", "a:e", "a:o",
    "ia:", "ie:", "ua:", "uo:", "ue", "ue:",
}
# Na'vi's list in CLIPS reads 'EI''i': a missing comma joins the diphthong 'EI' and the vowel 'i'.
CLIPS_SPLIT_CODES = {"EIi": ["EI", "i"]}
# Corrections to the converted CLIPS inventories, checked against the sources named (2026-11-26). Most errors are
# already in CLIPS; "tɬʰ" (Tsolyani) and "ʈʂ͇" (Wenedyk) come from the code mapping. "remove" also takes allophones
# and loan sounds that CLIPS lists as phonemes, since PHOIBLE lists phonemes only. Not checked for want of a source:
# Barsoomian, Draconic, Furbish, Golic Vulcan, Vulcan, Syldavian, Talossan, Teonaht, Old Sindarin, aUI (sources
# disagree). Toki Pona, Lojban and Interlingua match their sources.
CLIPS_CORRECTIONS: dict[str, dict[str, list[str]]] = {
    # en.wikipedia.org/wiki/Atlantean_language; ɪ ɛ ɔ ə are allophones there
    "atlantean": {"add": ["u"], "remove": ["ɪ", "ɛ", "ɔ", "ə"]},
    # en.wikipedia.org/wiki/Brithenig; aː ɔː are not phonemic
    "brithenig": {"add": ["l", "j", "w", "u"], "remove": ["aː", "ɔː"]},
    # en.wikipedia.org/wiki/Dothraki_language: u only after q in names; ħ ɾ ɑ ɛ ɔ are allophones
    "dothraki": {"add": [], "remove": ["u", "ħ", "ɾ", "ɑ", "ɛ", "ɔ"]},
    # en.wikibooks.org/wiki/D%27ni/Alphabet_and_Phonology: o was coded as a diphthong
    "dni": {"add": ["o"], "remove": []},
    # en.wikipedia.org/wiki/Eskayan_language: CLIPS copied its Boholano Visayan list
    "eskayan": {"add": ["l", "u", "dʒ"], "remove": ["dz", "ə"]},
    # en.wikipedia.org/wiki/Esperanto_phonology: dz is marginal
    "esperanto": {"add": ["dʒ", "t"], "remove": ["dz"]},
    # ithkuil.net/01_phonology.html
    "ithkuil_revised": {"add": ["f", "ʔ", "iː", "eː", "oː", "uː", "ɛ"], "remove": ["ʔʼ", "i", "e", "o", "u", "ɜ"]},
    # en.wikipedia.org/wiki/Klingon_language
    "klingon": {"add": ["tʰ"], "remove": []},
    # en.wikipedia.org/wiki/L%C3%A1adan
    "laadan": {"add": ["ɛ"], "remove": ["ɜ"]},
    # en.wikipedia.org/wiki/Loglan: tʃ dʒ are clusters; e ɔ duplicate E O; j w are vowel variants
    "loglan": {"add": [], "remove": ["tʃ", "dʒ", "e", "ɔ", "j", "w"]},
    # en.wikipedia.org/wiki/Na%27vi_language: r is the syllabic rr; ʊ is a variant
    "navi": {"add": [], "remove": ["r", "ʊ"]},
    # en.wikipedia.org/wiki/Quenya
    "quenya": {"add": ["r̥"], "remove": []},
    # en.wikipedia.org/wiki/Sindarin: CLIPS typed y: twice for a:, and lists i ɪ, u ʊ and their long forms as pairs
    "sindarin": {"add": ["aː", "r̥"], "remove": ["ɪ", "ʊ", "ɪː", "ʊː"]},
    # en.wikipedia.org/wiki/Tsolyani_language: ɯ is a second symbol for y
    "tsolyani": {"add": ["ʒ", "ø", "ə", "ɔ", "tɬ"], "remove": ["ɯ", "tɬʰ"]},
    # en.wikipedia.org/wiki/Valyrian_languages: χ is not a phoneme; ʒ j w ɾ θ x are allophones or loans
    "valyrian": {"add": [], "remove": ["χ", "ʒ", "j", "w", "ɾ", "θ", "x"]},
    # www.zompist.com/vergram.html: no trill
    "verdurian": {"add": [], "remove": ["r"]},
    # en.wikipedia.org/wiki/Volap%C3%BCk: θ is not a phoneme; the others are allophones or loans
    "volapuk": {"add": [], "remove": ["θ", "dz", "dʒ", "z", "ʒ", "ɑ", "ɔ", "æ", "ð", "ŋ"]},
    # en.wikipedia.org/wiki/Wenedyk, after Polish phonology; ŋ ɣ ɣʲ xʲ are allophones
    "wenedyk": {"add": ["ʂ", "dʑ", "ʈʂ"], "remove": ["ʈʂ͇", "ŋ", "ɣ", "ɣʲ", "xʲ"]},
}

# Consonant chart: manner rows, place columns, each cell the voiceless and voiced roots it shows.
PLACES = ["bilabial", "labiodental", "dental", "alveolar", "postalveolar", "retroflex", "alveolo-palatal", "palatal",
          "velar", "uvular", "pharyngeal", "glottal"]
CONSONANT_CHART = [
    ("plosive", ["p b", "", "", "t d", "", "ʈ ɖ", "ȶ ȡ", "c ɟ", "k ɡ", "q ɢ", "ʡ", "ʔ"]),
    ("nasal", ["m", "ɱ", "", "n", "", "ɳ", "ȵ", "ɲ", "ŋ", "ɴ", "", ""]),
    ("trill", ["ʙ", "", "", "r", "", "", "", "", "", "ʀ", "", ""]),
    ("tap", ["", "ⱱ", "", "ɾ", "", "ɽ", "", "", "", "", "", ""]),
    ("fricative", ["ɸ β", "f v", "θ ð", "s z", "ʃ ʒ", "ʂ ʐ", "ɕ ʑ", "ç ʝ", "x ɣ", "χ ʁ", "ħ ʕ", "h ɦ"]),
    ("lateral fricative", ["", "", "", "ɬ ɮ", "", "", "", "", "", "", "", ""]),
    ("affricate", ["", "pf", "", "ts dz", "tʃ dʒ", "ʈʂ ɖʐ", "tɕ dʑ", "", "", "", "", ""]),
    ("approximant", ["", "ʋ", "", "ɹ", "", "ɻ", "", "j", "ɰ", "", "", ""]),
    ("lateral approximant", ["", "", "", "l", "", "ɭ", "ȴ", "ʎ", "ʟ", "", "", ""]),
]
OTHER_CONSONANTS = ["w", "ʍ", "ɥ", "kp", "ɡb", "ŋm", "ɓ", "ɗ"]
# Vowel chart: (root, height 0 close .. 6 open, backness 0 front .. 2 back, rounded).
VOWEL_CHART = [
    ("i", 0, 0, False), ("y", 0, 0, True), ("ɨ", 0, 1, False), ("ʉ", 0, 1, True), ("ɯ", 0, 2, False),
    ("u", 0, 2, True), ("ɪ", 1, 0.4, False), ("ʏ", 1, 0.4, True), ("ʊ", 1, 1.6, True), ("e", 2, 0, False),
    ("ø", 2, 0, True), ("ɘ", 2, 1, False), ("ɵ", 2, 1, True), ("ɤ", 2, 2, False), ("o", 2, 2, True),
    ("ə", 3, 1, False), ("ɛ", 4, 0, False), ("œ", 4, 0, True), ("ɜ", 4, 1, False), ("ɞ", 4, 1, True),
    ("ʌ", 4, 2, False), ("ɔ", 4, 2, True), ("æ", 5, 0, False), ("ɐ", 5, 1, False), ("a", 6, 0.5, False),
    ("ɶ", 6, 0, True), ("ɑ", 6, 2, False), ("ɒ", 6, 2, True),
]

# Equal Earth projection constants (Šavrič, Patterson and Jenny 2018).
EE_A = (1.340264, -0.081106, 0.000893, 0.003796)
MAP_WIDTH = 1000


@dataclass(frozen=True)
class Keys:
    consonants: frozenset[str]
    vowels: frozenset[str]

    @property
    def all(self) -> frozenset[str]:
        return self.consonants | self.vowels

    @property
    def roots(self) -> frozenset[str]:
        return frozenset({ic.root_key(k, "consonant") for k in self.consonants}
                         | {ic.root_key(k, "vowel") for k in self.vowels})


def inventory_keys(inv: ic.Inventory) -> Keys:
    vowels = [ic.normalize_symbol(v) for v in inv.raw["vowel"]]
    return Keys(frozenset(inv.consonant_keys),
                frozenset(ic.sound_key(v, "vowel") for v in vowels if ic.is_monophthong(v)))


def shares(sets: list[frozenset[str]]) -> dict[str, float]:
    counts: Counter = Counter()
    for s in sets:
        counts.update(s)
    return {k: c / len(sets) for k, c in counts.items()}


def permille(share: float) -> int:
    return round(1000 * share)


# ---------------------------------------------------------------- groups of sounds

@dataclass
class Group:
    id: str
    sounds: list[str]
    languages: int
    areas: list[tuple[str, float]]
    together: float


def size_bins(sizes: np.ndarray) -> np.ndarray:
    """The tenth of inventory sizes each language falls in."""
    edges = np.quantile(sizes, np.linspace(0, 1, 11)[1:-1])
    return np.searchsorted(edges, sizes, side="right")


def size_corrected(presence: np.ndarray, sizes: np.ndarray) -> np.ndarray:
    bins = size_bins(sizes)
    expected = np.zeros_like(presence)
    for b in np.unique(bins):
        expected[bins == b] = presence[bins == b].mean(axis=0)
    return presence - expected


def pair_counts(keys: list[Keys], sounds: list[str]) -> tuple[np.ndarray, np.ndarray]:
    """Languages with both sounds of each pair, and how many would have both if the two were independent within
    each tenth of inventory sizes. The diagonals are zero."""
    presence = np.array([[k in lang_keys.all for k in sounds] for lang_keys in keys], dtype=float)
    bins = size_bins(np.array([len(lang_keys.all) for lang_keys in keys]))
    observed = presence.T @ presence
    expected = np.zeros_like(observed)
    for b in np.unique(bins):
        expected += np.count_nonzero(bins == b) * np.outer(*[presence[bins == b].mean(axis=0)] * 2)
    np.fill_diagonal(observed, 0)
    np.fill_diagonal(expected, 0)
    return observed, expected


def co_assignment(graph: nx.Graph, size: int) -> np.ndarray:
    together = np.zeros((size, size))
    for seed in range(LOUVAIN_RUNS):
        for members in nx.community.louvain_communities(graph, weight="weight", resolution=LOUVAIN_RESOLUTION,
                                                        seed=seed):
            index = list(members)
            together[np.ix_(index, index)] += 1
    return together / LOUVAIN_RUNS


def characteristic(members: list[str], share: dict[str, float]) -> frozenset[str]:
    found = frozenset(k for k in members if share[k] < CHARACTERISTIC_SHARE)
    if len(found) < 2:
        raise ValueError(f"group {members} has fewer than two sounds below {CHARACTERISTIC_SHARE:.0%}")
    return found


def has_group(keys: Keys, sounds: frozenset[str]) -> bool:
    return len(keys.all & sounds) >= 2


def group_mask(keys: Keys, groups: list["Group"], share: dict[str, float]) -> int:
    return sum(1 << g for g, group in enumerate(groups) if has_group(keys, characteristic(group.sounds, share)))


def group_area_lifts(langs: list[ic.Language], keys: list[Keys], members: list[str],
                     share: dict[str, float]) -> tuple[int, list[tuple[str, float]]]:
    with_group = [lang for lang, k in zip(langs, keys) if has_group(k, characteristic(members, share))]
    base = Counter(lang.macroarea for lang in langs)
    here = Counter(lang.macroarea for lang in with_group)
    lifts = [(area, (here[area] / len(with_group)) / (base[area] / len(langs))) for area in ic.MACROAREAS]
    return len(with_group), sorted(lifts, key=lambda al: -al[1])


def pair_matrix(keys: list[Keys], groups: list[Group], share: dict[str, float]) -> dict:
    """The MATRIX_SOUNDS_PER_GROUP sounds of each group that come most often with its other sounds, with the number of
    languages that have each, and the pair counts between all of them, the upper triangle row by row."""
    chosen: list[tuple[str, int, float]] = []
    for g, group in enumerate(groups):
        members = [k for k in group.sounds if share[k] < COMMON_SHARE]
        observed, expected = pair_counts(keys, members)
        pooled = observed.sum(axis=1) / expected.sum(axis=1)
        best = sorted(range(len(members)), key=lambda i: (-pooled[i], members[i]))[:MATRIX_SOUNDS_PER_GROUP]
        chosen += [(members[i], g, float(pooled[i])) for i in best]
    observed, expected = pair_counts(keys, [k for k, _, _ in chosen])
    return {
        "sounds": [[ic.display(k), sum(1 for lang_keys in keys if k in lang_keys.all), g] for k, g, _ in chosen],
        "pooled": [round(p, 2) for _, _, p in chosen],
        "pairs": [[int(observed[i, j]), round(float(expected[i, j]), 1)]
                  for i in range(len(chosen)) for j in range(i + 1, len(chosen))],
    }


def sound_groups(langs: list[ic.Language], keys: list[Keys], share: dict[str, float]) -> dict:
    candidates = sorted((k for k, s in share.items() if s >= GROUP_MIN_SHARE), key=lambda k: (-share[k], k))
    presence = np.array([[k in lang_keys.all for k in candidates] for lang_keys in keys], dtype=float)
    sizes = np.array([len(lang_keys.all) for lang_keys in keys])
    correlation = np.corrcoef(size_corrected(presence, sizes).T)
    graph = nx.Graph()
    graph.add_nodes_from(range(len(candidates)))
    for i in range(len(candidates)):
        for j in range(i + 1, len(candidates)):
            if correlation[i, j] > EDGE_MIN_CORRELATION:
                graph.add_edge(i, j, weight=float(correlation[i, j]))
    together = co_assignment(graph, len(candidates))
    labels = fcluster(linkage(squareform(1 - together, checks=False), "average"), CONSENSUS_CUT, "distance")

    groups: list[Group] = []
    group_of: dict[int, int] = {}
    for label in sorted(set(labels)):
        index = np.flatnonzero(labels == label)
        members = [candidates[i] for i in index]
        markers = [m for m in GROUP_MARKERS if ic.normalize_symbol(m) in members]
        if len(markers) != 1:
            raise ValueError(f"group {members} holds markers {markers}; update GROUP_MARKERS")
        group_of[label] = len(groups)
        count, lifts = group_area_lifts(langs, keys, members, share)
        groups.append(Group(GROUP_MARKERS[markers[0]], members, count, lifts,
                            float(together[np.ix_(index, index)].mean())))
    if len(groups) != len(GROUP_MARKERS):
        raise ValueError(f"{len(groups)} groups for {len(GROUP_MARKERS)} markers")
    order = sorted(range(len(groups)), key=lambda g: list(GROUP_MARKERS.values()).index(groups[g].id))
    rank = {g: i for i, g in enumerate(order)}
    groups = [groups[g] for g in order]

    sounds = [[ic.display(candidates[i]), permille(share[candidates[i]]), rank[group_of[labels[i]]]]
              for i in range(len(candidates)) if share[candidates[i]] < COMMON_SHARE]
    common = [ic.display(k) for k in candidates if share[k] >= COMMON_SHARE]
    return {
        "candidates": len(candidates),
        "edges": graph.number_of_edges(),
        "groups": groups,
        "sounds": sounds,
        "common": common,
        "matrix": pair_matrix(keys, groups, share),
        "masks": [group_mask(lang_keys, groups, share) for lang_keys in keys],
    }


# ---------------------------------------------------------------- world map

def equal_earth(lon: float, lat: float) -> tuple[float, float]:
    a1, a2, a3, a4 = EE_A
    theta = math.asin(math.sqrt(3) / 2 * math.sin(math.radians(lat)))
    t2 = theta * theta
    t6 = t2 * t2 * t2
    x = 2 * math.sqrt(3) * math.radians(lon) * math.cos(theta) / (3 * (9 * a4 * t6 * t2 + 7 * a3 * t6
                                                                      + 3 * a2 * t2 + a1))
    y = theta * (a4 * t6 * t2 + a3 * t6 + a2 * t2 + a1)
    return x, y


EE_X_MAX = equal_earth(180, 0)[0]
EE_Y_MAX = equal_earth(0, 90)[1]
MAP_SCALE = MAP_WIDTH / (2 * EE_X_MAX)
MAP_HEIGHT = round(2 * EE_Y_MAX * MAP_SCALE)


def to_map(lon: float, lat: float) -> tuple[int, int]:
    x, y = equal_earth(lon, lat)
    return round((x + EE_X_MAX) * MAP_SCALE), round((EE_Y_MAX - y) * MAP_SCALE)


def land_path(geojson: dict) -> str:
    parts = []
    for feature in geojson["features"]:
        geometry = feature["geometry"]
        polygons = geometry["coordinates"] if geometry["type"] == "MultiPolygon" else [geometry["coordinates"]]
        for polygon in polygons:
            for ring in polygon:
                if max(lat for _, lat in ring) < -60:
                    continue  # Antarctica: no languages, and it would take a fifth of the height
                points = []
                for lon, lat in ring:
                    point = to_map(lon, lat)
                    if not points or point != points[-1]:
                        points.append(point)
                if len(points) >= 3:
                    parts.append("M" + " ".join(f"{x} {y}" for x, y in points) + "Z")
    return "".join(parts)


def world_map(langs: list[ic.Language], glottolog: ic.Glottolog, masks: list[int], land: dict) -> dict:
    points = []
    missing = 0
    for lang, mask in zip(langs, masks):
        row = glottolog.rows[lang.unit]
        if not row["Latitude"] or not row["Longitude"]:
            missing += 1
            continue
        x, y = to_map(float(row["Longitude"]), float(row["Latitude"]))
        points.append([x, y, lang.inv.consonant_count, lang.inv.quality_count, mask, lang.name])
    return {"width": MAP_WIDTH, "height": MAP_HEIGHT, "land": land_path(land), "points": points, "missing": missing}


# ---------------------------------------------------------------- conlangs (CLIPS)

def clips_lists(path: Path) -> tuple[list[str], dict[str, list[str]]]:
    lists = {}
    for node in ast.parse(path.read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.value, ast.List):
            values = [element.value for element in node.value.elts if isinstance(element, ast.Constant)]
            lists[node.targets[0].id] = values
    names = lists["dict_keys"]
    return names, {name: lists[name] for name in names}


def upsid_table(path: Path) -> dict[str, tuple[str, str]]:
    table = {}
    with path.open(encoding="utf-8") as source:
        for row in csv.DictReader(source, delimiter="\t", quoting=csv.QUOTE_NONE):
            segment_class = ("diphthong" if row["diph"] == "TRUE" else "vowel" if row["vowl"] == "TRUE"
                             else "consonant")
            table[row["upsidCharCode"]] = (row["Phoneme"], segment_class)
    return table


def convert_code(code: str, table: dict[str, tuple[str, str]]) -> tuple[str, str]:
    if code in CLIPS_DIPHTHONGS:
        return code, "diphthong"
    if code in table:
        return table[code]
    if code in CLIPS_EXTRA_CODES:
        return CLIPS_EXTRA_CODES[code]
    for suffix, mark in (("{~}", ic.NASALIZED), (":", "ː")):
        if code.endswith(suffix):
            symbol, segment_class = convert_code(code[:-len(suffix)], table)
            return symbol + mark, segment_class
    raise KeyError(f"CLIPS code without a mapping: {code!r}")


def conlang_keys(codes: list[str], table: dict[str, tuple[str, str]]) -> Keys:
    consonants, vowels = set(), set()
    for code in (part for c in codes for part in CLIPS_SPLIT_CODES.get(c, [c])):
        symbol, segment_class = convert_code(code, table)
        symbol = ic.normalize_symbol(symbol)
        if segment_class == "consonant":
            consonants.add(ic.sound_key(symbol, "consonant"))
        elif segment_class == "vowel" and ic.is_monophthong(symbol):
            vowels.add(ic.sound_key(symbol, "vowel"))
    return Keys(frozenset(consonants), frozenset(vowels))


def corrected(name: str, keys: Keys) -> Keys:
    fix = CLIPS_CORRECTIONS.get(name)
    if fix is None:
        return keys
    consonants, vowels = set(keys.consonants), set(keys.vowels)
    for symbol in fix.get("remove", []):
        key = ic.normalize_symbol(symbol)
        if key not in consonants | vowels:
            raise ValueError(f"{name}: correction removes {symbol!r}, which the list lacks")
        consonants.discard(key)
        vowels.discard(key)
    for symbol in fix.get("add", []):
        key = ic.normalize_symbol(symbol)
        (vowels if ic.is_monophthong(key) else consonants).add(key)
    return Keys(frozenset(consonants), frozenset(vowels))


def rank_curve(sets: list[frozenset[str]]) -> list[float]:
    return sorted(shares(sets).values(), reverse=True)


def log_slope(curve: list[float]) -> float:
    """Least-squares slope of log share against log rank over the first SLOPE_RANKS ranks: a Zipf-style exponent."""
    points = [(math.log(r), math.log(curve[r - 1])) for r in range(1, min(SLOPE_RANKS, len(curve)) + 1)]
    mean_x = statistics.mean(x for x, _ in points)
    mean_y = statistics.mean(y for _, y in points)
    return (sum((x - mean_x) * (y - mean_y) for x, y in points)
            / sum((x - mean_x) ** 2 for x, _ in points))


def quantile(sorted_values: list[float], q: float) -> float:
    return sorted_values[min(len(sorted_values) - 1, round(q * (len(sorted_values) - 1)))]


def conlang_comparison(natural: list[Keys], conlangs: dict[str, Keys], share: dict[str, float]) -> dict:
    count = len(conlangs)
    natural_sets = [k.all for k in natural]
    conlang_sets = [k.all for k in conlangs.values()]

    def typicality(keys: frozenset[str]) -> float:
        return statistics.mean(share.get(k, 0.0) for k in keys)

    natural_typicality = sorted(typicality(s) for s in natural_sets)
    conlang_typicality = []
    for name, keys in conlangs.items():
        value = typicality(keys.all)
        below = sum(1 for t in natural_typicality if t < value)
        conlang_typicality.append([name, round(value, 3), round(100 * below / len(natural_typicality))])

    rng = random.Random(SAMPLE_SEED)
    curves, types, cores, slopes = [], [], [], []
    for _ in range(SAMPLE_DRAWS):
        sample = rng.sample(natural_sets, count)
        curve = rank_curve(sample)
        curves.append(curve)
        types.append(len(curve))
        cores.append(sum(1 for s in curve if s >= 0.5))
        slopes.append(log_slope(curve))
    conlang_curve = rank_curve(conlang_sets)
    conlang_counts = Counter(k for s in conlang_sets for k in s)
    # Ties among conlangs fall back on the natural share, so the sound at a rank is fixed between runs.
    conlang_ranked = sorted(conlang_counts, key=lambda k: (-conlang_counts[k], -share.get(k, 0.0), k))
    natural_ranked = sorted(share, key=lambda k: (-share[k], k))
    band = {name: [] for name in ("p5", "p50", "p95")}
    for r in range(RANKS_SHOWN):
        at_rank = sorted(curve[r] if r < len(curve) else 0.0 for curve in curves)
        for name, q in (("p5", 0.05), ("p50", 0.5), ("p95", 0.95)):
            band[name].append(permille(quantile(at_rank, q)))

    conlang_share = shares(conlang_sets)
    sounds = {k for k in set(share) | set(conlang_share)
              if max(share.get(k, 0.0), conlang_share.get(k, 0.0)) >= OVER_UNDER_MIN_SHARE}
    difference = sorted(sounds, key=lambda k: (conlang_share.get(k, 0.0) - share.get(k, 0.0), k))
    def row(k: str) -> list:
        return [ic.display(k), permille(conlang_share.get(k, 0.0)), permille(share.get(k, 0.0))]
    absent = sorted(ic.display(k) for k in conlang_share if k not in share)
    return {
        "names": list(conlangs),
        "inventories": {name: sorted(ic.display(k) for k in keys.all) for name, keys in conlangs.items()},
        "sizes": {"natural": statistics.median(len(s) for s in natural_sets),
                  "conlang": statistics.median(len(s) for s in conlang_sets)},
        "typicality": conlang_typicality,
        "natural_typicality": natural_typicality,
        "rank": {"conlang": [permille(s) for s in conlang_curve[:RANKS_SHOWN]], **band},
        "rank_sounds": {"conlang": [[ic.display(k), conlang_counts[k]] for k in conlang_ranked[:RANKS_SHOWN]],
                        "natural": [[ic.display(k), permille(share[k])] for k in natural_ranked[:RANKS_SHOWN]]},
        "types": {"conlang": len(conlang_curve), "p5": quantile(sorted(types), 0.05),
                  "p50": quantile(sorted(types), 0.5), "p95": quantile(sorted(types), 0.95)},
        "core": {"conlang": sum(1 for s in conlang_curve if s >= 0.5), "p50": quantile(sorted(cores), 0.5),
                 "p5": quantile(sorted(cores), 0.05), "p95": quantile(sorted(cores), 0.95)},
        "slope": {"conlang": round(log_slope(conlang_curve), 3), "p50": round(quantile(sorted(slopes), 0.5), 3),
                  "p5": round(quantile(sorted(slopes), 0.05), 3), "p95": round(quantile(sorted(slopes), 0.95), 3)},
        "over": [row(k) for k in reversed(difference[-15:])],
        "under": [row(k) for k in difference[:15]],
        "absent": absent,
        "conlang_share": conlang_share,
    }


# ---------------------------------------------------------------- charts by frequency

def charts(natural: list[Keys], conlangs: list[Keys]) -> dict:
    natural_roots = shares([k.roots for k in natural])
    conlang_roots = shares([k.roots for k in conlangs])

    def cell(root: str) -> list:
        return [ic.display(root), permille(natural_roots.get(root, 0.0)), permille(conlang_roots.get(root, 0.0))]

    def any_click(sets: list[frozenset[str]]) -> float:
        return sum(1 for s in sets if any(ic.is_click(k) for k in s)) / len(sets)

    consonants = [[manner, [[cell(root) for root in roots.split()] for roots in row]]
                  for manner, row in CONSONANT_CHART]
    other = [cell(root) for root in OTHER_CONSONANTS]
    other.append(["clicks", permille(any_click([k.consonants for k in natural])),
                  permille(any_click([k.consonants for k in conlangs]))])
    vowels = [[ic.display(root), height, back, rounded, permille(natural_roots.get(root, 0.0)),
               permille(conlang_roots.get(root, 0.0))] for root, height, back, rounded in VOWEL_CHART]
    return {"places": PLACES, "consonants": consonants, "other": other, "vowels": vowels}


# ---------------------------------------------------------------- report

def build(data_dir: Path) -> tuple[str, dict]:
    invs = ic.load_phoible(data_dir / "phoible" / "phoible.csv", include_marginal=False)
    glottolog = ic.Glottolog(ic.load_csv(data_dir / "glottolog" / "languages.csv"))
    units, _ = ic.group_by_unit(glottolog, invs)
    langs = ic.select(glottolog, units, ic.choose_drawn)
    keys = [inventory_keys(lang.inv) for lang in langs]
    share = shares([k.all for k in keys])

    groups = sound_groups(langs, keys, share)
    land = json.loads((data_dir / "ne" / "ne_110m_land.geojson").read_text(encoding="utf-8"))
    world = world_map(langs, glottolog, groups["masks"], land)

    table = upsid_table(data_dir / "upsid" / "UPSID_IPA_correspondences.tsv")
    names, codes = clips_lists(data_dir / "clips" / "inventories.py")
    conlangs = {name: corrected(name, conlang_keys(codes[name], table)) for name in names}
    comparison = conlang_comparison(keys, conlangs, share)
    natural_group_counts = Counter(bin(mask).count("1") for mask in groups["masks"])
    conlang_groups = {name: group_mask(k, groups["groups"], share) for name, k in conlangs.items()}
    chart = charts(keys, list(conlangs.values()))

    r = ic.Report()
    r.w("# Sound inventories: figure data")
    r.w()
    r.w("Generated by `inventory_figures.py`; do not edit by hand, rerun the script. Data as in `counts.md`, plus "
        "PHOIBLE's UPSID correspondence table, CLIPS (Ng & Sleight 2023, MIT) and Natural Earth 1:110m land "
        f"(public domain). Libraries: numpy {np.__version__}, scipy {scipy.__version__}, networkx {nx.__version__}. "
        "Method: the script's docstring.")
    r.w()
    r.w(f"Sample: {len(langs):,} languages, one inventory each. Inventory: consonants and monophthongs "
        f"(median {statistics.median(len(k.all) for k in keys):g} sounds).")
    r.w()
    r.w("## 1. Groups of sounds")
    r.w()
    r.w(f"{groups['candidates']} sounds in at least {GROUP_MIN_SHARE:.0%} of languages, {groups['edges']} links "
        f"above r = {EDGE_MIN_CORRELATION}. \"Together\" is the share of the {LOUVAIN_RUNS} runs in which two sounds "
        f"of the group fall in one community, averaged over the group's pairs. Sounds in {COMMON_SHARE:.0%} of "
        "languages or more are left off the pair matrix. Where a group lives counts languages with two or more of "
        f"its characteristic sounds, those in fewer than {CHARACTERISTIC_SHARE:.0%} of languages (underlined).")
    r.w()
    rows = []
    for group in groups["groups"]:
        common = [k for k in group.sounds if share[k] >= COMMON_SHARE]
        rare = [f"_{ic.display(k)}_" if share[k] < CHARACTERISTIC_SHARE else ic.display(k)
                for k in group.sounds if share[k] < COMMON_SHARE]
        areas = ", ".join(f"{area} ×{lift:.1f}" for area, lift in group.areas[:2])
        rows.append([group.id, " ".join(rare), " ".join(ic.display(k) for k in common),
                     f"{group.together:.2f}", f"{group.languages:,}", areas])
    r.w(ic.md_table(["Group", "Sounds", "Common sounds placed here", "Together", "Languages with 2+",
                     "Most over-represented"], rows))
    r.w()
    m = groups["matrix"]
    r.w(f"The pair matrix: the {MATRIX_SOUNDS_PER_GROUP} sounds of each group that come most often with its other "
        "sounds. \"With the group\": languages with the sound and another sound of the group, over the number "
        "expected if they were independent within each tenth of inventory sizes, pooled over the group's sounds.")
    r.w()
    strongest = {}
    size = len(m["sounds"])
    pair_index = 0
    for i in range(size):
        for j in range(i + 1, size):
            gi, gj = m["sounds"][i][2], m["sounds"][j][2]
            observed, expected = m["pairs"][pair_index]
            pair_index += 1
            if gi == gj and expected > 0 and observed / expected > strongest.get(gi, (0, ""))[0]:
                strongest[gi] = (observed / expected, f"{m['sounds'][i][0]} + {m['sounds'][j][0]}: {observed} "
                                 f"languages, {expected:g} expected")
    r.w(ic.md_table(["Group", "Sounds, with the group (×)", "Strongest pair"],
                    [[group.id, " ".join(f"{sym} {pooled:.1f}" for (sym, _, g), pooled in zip(m["sounds"], m["pooled"])
                                         if g == gi), f"{strongest[gi][1]} (×{strongest[gi][0]:.1f})"]
                     for gi, group in enumerate(groups["groups"])]))
    r.w()
    r.w("## 2. World map")
    r.w()
    r.w(f"{len(world['points']):,} languages placed by Glottolog coordinates, {world['missing']} without "
        f"coordinates left off. Equal Earth projection, {MAP_WIDTH}×{MAP_HEIGHT}; land path "
        f"{len(world['land']):,} characters.")
    r.w()
    r.w("## 3. Conlangs (CLIPS) against natural languages")
    r.w()
    c = comparison
    r.w(f"{len(c['names'])} conlangs. Corrections applied: {len(CLIPS_CORRECTIONS)} conlangs. Median inventory: "
        f"{c['sizes']['conlang']:g} conlang, {c['sizes']['natural']:g} natural.")
    r.w()
    r.w(f"Distinct sounds across the {len(c['names'])} conlangs: {c['types']['conlang']}. Across "
        f"{SAMPLE_DRAWS:,} random samples of {len(c['names'])} natural languages: median {c['types']['p50']}, "
        f"5-95% {c['types']['p5']}-{c['types']['p95']}.")
    r.w()
    r.w(f"Sounds in at least half of the inventories: conlangs {c['core']['conlang']}; natural samples median "
        f"{c['core']['p50']}, 5-95% {c['core']['p5']}-{c['core']['p95']}.")
    r.w()
    r.w("Rank curve, share of inventories with the sound at each rank (natural: median and 5-95% of the samples):")
    r.w()
    r.w(ic.md_table(["Rank", "Conlangs", "Natural median", "Natural 5-95%"],
                    [[rank, f"{c['rank']['conlang'][rank - 1] / 10:.0f}%" if rank <= len(c['rank']['conlang'])
                      else "0%", f"{c['rank']['p50'][rank - 1] / 10:.0f}%",
                      f"{c['rank']['p5'][rank - 1] / 10:.0f}-{c['rank']['p95'][rank - 1] / 10:.0f}%"]
                     for rank in (1, 5, 10, 15, 20, 25, 30, 40, 50, 60, 80, 100)]))
    r.w()
    r.w("Typicality: the mean share of languages that have each sound of the inventory. Natural languages: "
        f"median {statistics.median(c['natural_typicality']):.3f}, 5-95% "
        f"{quantile(c['natural_typicality'], 0.05):.3f}-{quantile(c['natural_typicality'], 0.95):.3f}.")
    r.w()
    r.w(ic.md_table(["Conlang", "Sounds", "Typicality", "Natural languages below"],
                    [[name, len(c["inventories"][name]), f"{value:.3f}", f"{pct}%"]
                     for name, value, pct in sorted(c["typicality"], key=lambda t: t[1])]))
    r.w()
    r.w(ic.md_table(["Over-used in conlangs", "Conlangs", "Natural"],
                    [[k, f"{a / 10:.0f}%", f"{b / 10:.0f}%"] for k, a, b in c["over"]]))
    r.w()
    r.w(ic.md_table(["Under-used in conlangs", "Conlangs", "Natural"],
                    [[k, f"{a / 10:.0f}%", f"{b / 10:.0f}%"] for k, a, b in c["under"]]))
    r.w()
    r.w(f"Conlang sounds no language in the sample has: {' '.join(c['absent']) or 'none'}.")
    r.w()
    r.w("Sounds at the top ranks (conlangs: number of the 31 inventories; natural: share of all languages):")
    r.w()
    r.w(ic.md_table(["Rank", "Conlangs", "Natural"],
                    [[rank, f"{c['rank_sounds']['conlang'][rank - 1][0]} {c['rank_sounds']['conlang'][rank - 1][1]}",
                      f"{c['rank_sounds']['natural'][rank - 1][0]} {c['rank_sounds']['natural'][rank - 1][1] / 10:.0f}%"]
                     for rank in range(1, 31)]))
    r.w()
    r.w(f"Zipf-style slope (log share against log rank, ranks 1-{SLOPE_RANKS}): conlangs {c['slope']['conlang']}; "
        f"natural samples median {c['slope']['p50']}, 5-95% {c['slope']['p5']} to {c['slope']['p95']}.")
    r.w()
    r.w("Groups of sounds per inventory (a group counts with two or more of its characteristic sounds):")
    r.w()
    conlang_group_counts = Counter(bin(m).count("1") for m in conlang_groups.values())
    r.w(ic.md_table(["Groups", "Natural languages", "Conlangs"],
                    [[g, f"{natural_group_counts[g]:,} ({100 * natural_group_counts[g] / len(langs):.1f}%)",
                      conlang_group_counts[g]] for g in range(max(max(natural_group_counts),
                                                                   max(conlang_group_counts)) + 1)]))
    r.w()
    r.w("Conlangs with groups: " + "; ".join(
        f"{name} {', '.join(g.id for i, g in enumerate(groups['groups']) if mask >> i & 1)}"
        for name, mask in conlang_groups.items() if mask) + ".")
    r.w()
    r.w("Converted inventories (consonants and monophthongs):")
    r.w()
    r.w(ic.md_table(["Conlang", "Sounds", "Inventory"],
                    [[name, len(inv), " ".join(inv)] for name, inv in c["inventories"].items()]))
    r.w()
    r.w("## 4. Consonant and vowel charts")
    r.w()
    r.w("Share of languages with each sound in any form (aspirated, long, ejective and so on count), natural / "
        "conlang, in per mille.")
    r.w()
    r.w(ic.md_table(["Manner"] + PLACES,
                    [[manner] + [" ".join(f"{s} {n}/{k}" for s, n, k in cell) for cell in row]
                     for manner, row in chart["consonants"]]))
    r.w()
    r.w("Other: " + ", ".join(f"{s} {n}/{k}" for s, n, k in chart["other"]) + ".")
    r.w()
    r.w("Vowels: " + ", ".join(f"{s} {n}/{k}" for s, _, _, _, n, k in chart["vowels"]) + ".")
    r.w()

    data = {
        "source": "PHOIBLE 2.0 (phoible/dev 614c823), one inventory per Glottolog 5.3 language, CC BY-SA 3.0; "
                  "CLIPS (Ng & Sleight 2023), MIT; Natural Earth, public domain",
        "languages": len(langs),
        "groups": [{"id": g.id, "languages": g.languages, "areas": [[a, round(l, 1)] for a, l in g.areas[:2]]}
                   for g in groups["groups"]],
        "sounds": groups["sounds"],
        "common": groups["common"],
        "matrix": {k: groups["matrix"][k] for k in ("sounds", "pairs")},
        "map": {k: world[k] for k in ("width", "height", "land", "points")},
        "chart": chart,
        "conlangs": {
            "names": c["names"],
            "sizes": c["sizes"],
            "typicality": c["typicality"],
            "naturalTypicality": [round(t, 3) for t in c["natural_typicality"]],
            "rank": c["rank"],
            "rankSounds": c["rank_sounds"],
            "types": c["types"],
            "core": c["core"],
            "slope": c["slope"],
            "groups": conlang_groups,
            "over": c["over"],
            "under": c["under"],
        },
    }
    return r.text(), data


def main() -> None:
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    text, data = build(Path(sys.argv[1]))
    Path(sys.argv[2]).write_text(text, encoding="utf-8")
    Path(sys.argv[3]).write_bytes(ic.compact(data))


if __name__ == "__main__":
    main()
