#!/usr/bin/env python3
"""Count syllable structures and consonant clusters in WALS, PHOIBLE, Phonotacticon and Lexibank.

Usage:
    python3 -I syllable_counts.py <data-dir> <out_md> [<out_map_json>]

<data-dir> is the directory fetch.sh fills (it pins every file by commit or record and checks its SHA-256):
    phoible/phoible.csv               PHOIBLE 2.0 with fixes to 2026-09-08 (phoible/dev commit 614c823)
    glottolog/languages.csv           Glottolog 5.3
    wals/{values,languages,codes}.csv WALS Online v2020.6
    phonotacticon/Phonotacticon1_0.csv  Phonotacticon 1.0 (Zenodo record 10623743)
    phonotacticon/{sequences,languages}.csv  the same data in its authors' CLDF conversion (commit 7533501)
    lexibank/forms.csv.zip, languages.csv, phonology-values.csv   Lexibank 2, release v2.2
<out_map_json>, if given, receives the points for world maps (WALS 12A, Phonotacticon, Lexibank) and the
two-consonant onsets of four lects for cluster grids (onset_grids). Standard library only. A rerun on the same inputs
writes the same files byte for byte.

Units:
    language  a Glottolog language: dialect Glottocodes are merged into their language. Glottocodes of Glottolog
              family nodes stay as their own units. In each source one entry per language is kept (rules below).
    family    Glottolog top-level family; isolates and members of non-genealogical groups (Bookkeeping,
              Unclassifiable, ...) count as families of one. A "family mean" averages the share within each family.

Segments are classified by their IPA letters (segment_class): stop (plosives, affricates, clicks, implosives,
prenasalized and doubly articulated stops: any segment containing a stop letter), fricative (h and ɦ included),
nasal, liquid (laterals and rhotics), glide (j w ɥ ɰ ʋ ʍ and non-syllabic vowels), vowel (vowels, diphthongs and
syllabic consonants). Two sonority scales rate consonant clusters:
    fine      stop 1 < fricative 2 < nasal 3 < liquid 4 < glide 5
    Clements  obstruent 1 < nasal 2 < liquid 3 < glide 4 (Clements 1990; the scale Phonotacticon's authors used)
An onset rises if sonority climbs at every step towards the vowel, sits on a plateau if it never falls but has
equal neighbours, and falls otherwise; a coda is rated the same way read from the vowel outwards. Under the fine
scale s + stop onsets fall; under the Clements scale they sit on a plateau.
"""
import csv
import hashlib
import io
import json
import random
import statistics
import sys
import unicodedata
import zipfile
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Optional

# ---------------------------------------------------------------- symbols

TIE_BARS = {"͡", "͜"}
PLACE_DETAIL = {"̪", "̺", "̻", "̟", "̠", "̝", "̞", "̹", "̜"}
LENGTH = {"ː", "ˑ", "̆"}
NASALIZED = "̃"
PHONATION = {"̤", "̰", "̥", "̊", "̬"}
SECONDARY_MODIFIERS = {"ʰ", "ʱ", "ʼ", "ʷ", "ʲ", "ᶣ", "ˠ", "ˤ", "ˀ", "͈", "͉", "ⁿ", "ᵐ", "ᵑ", "ˡ", "ᵊ", "˞", "̚",
                       "⁺", "ʳ", "ˢ", "ᶨ", "̃", "̈", "̽", "̘", "̙", "̼", "̧", "́", "̀", "̂", "̌", "̄", "̍", "͓"}
SYLLABIC = {"̩", "̍"}
NON_SYLLABIC = "̯"
TONE_CHARACTERS = set("˥˦˧˨˩¹²³⁴⁵⁰0123456789")

CLICK_LETTERS = set("ʘǀǁǃǂ")
STOP_LETTERS = set("pbtdʈɖcɟkɡgqɢʔʡɓɗʄɠʛᶑȶȡ") | CLICK_LETTERS
FRICATIVE_LETTERS = set("ɸβfvθðszʃʒʂʐɕʑçʝxɣχʁħʕhɦɬɮɧʜʢ")
SIBILANT_LETTERS = set("szʃʒʂʐɕʑ")
NASAL_LETTERS = set("mɱnɳɲŋɴȵ")
LIQUID_LETTERS = set("lɭʎʟɫȴrɾɹɻɽʀʙɺⱱ")
GLIDE_LETTERS = set("jwɥɰʋʍ")
VOWEL_LETTERS = set("iyɨʉɯuɪʏʊeøɘɵɤoəɛœɜɞʌɔæɐaɶɑɒɚɝɿʅʮʯᵻᵿ")

CONSONANT_CLASSES = ("stop", "fricative", "nasal", "liquid", "glide")
FINE = {"stop": 1, "fricative": 2, "nasal": 3, "liquid": 4, "glide": 5}
CLEMENTS = {"stop": 1, "fricative": 1, "obstruent": 1, "nasal": 2, "liquid": 3, "glide": 4}
SCALES = {"fine": FINE, "Clements": CLEMENTS}

# Phonotacticon's capital letters for classes of segments (Joo & Hsu 2025, table 3).
PHONOTACTICON_CLASS_LETTERS = {
    "P": "stop", "Č": "stop", "F": "fricative", "S": "fricative", "N": "nasal", "L": "liquid", "Ł": "liquid",
    "G": "glide", "R": "sonorant", "T": "obstruent", "M": "geminate", "C": "consonant", "D": "consonant",
    "W": "consonant", "X": "consonant", "Z": "consonant", "B": "consonant", "K": "consonant", "V": "vowel",
}
SIBILANT_CLASS_LETTERS = {"S"}

NON_GENEALOGICAL = {"book1242", "uncl1493", "pidg1258", "spee1234", "mixe1287", "arti1236", "sign1238", "unat1236"}
MACROAREAS = ["Africa", "Eurasia", "Papunesia", "Australia", "North America", "South America"]

# Lexibank source datasets whose own licence is not CC BY 4.0 or CC0 (Zenodo records read on 2026-11-29). They are
# left out, so every count below rests on CC BY 4.0 or CC0 data.
LEXIBANK_EXCLUDED_DATASETS = {
    "grollemundbantu": "CC BY-NC 4.0",
    "luangthongkumkaren": "CC BY-NC-ND 4.0",
    "papuanvoices": "CC BY-NC 4.0",
    "sawkatokaleya": "CC BY-NC 4.0",
    "vanuatuvoices": "CC BY-NC 4.0",
    "wheelerutoaztecan": "CC BY-NC 4.0",
}
LEXIBANK_MIN_FORMS = 100  # wordlists with fewer segmented forms are too short to show a language's clusters
ATTESTED_WORDS = 2  # a cluster or final consonant counts for a wordlist language when at least this many words show it
NEAR_ZERO_FINAL = 0.02  # "practically no consonant-final words": under 2% of the words

WALS_12A_NAMES = {"1": "Simple", "2": "Moderately complex", "3": "Complex"}
SEED = 20261129


def nfd(text: str) -> str:
    return unicodedata.normalize("NFD", text).replace("ç", "ç")


def drop(text: str, chars) -> str:
    return "".join(ch for ch in text if ch not in chars)


def base_letters(token: str) -> list[str]:
    return [ch for ch in token if ch in CLICK_LETTERS or unicodedata.category(ch) in ("Ll", "Lu", "Lo")]


def segment_class(token: str) -> str:
    """stop, fricative, nasal, liquid, glide, vowel, tone or unknown, from a segment's IPA letters."""
    chars = set(token)
    if chars & TONE_CHARACTERS:
        return "tone"
    if chars & SYLLABIC:
        return "vowel"
    letters = base_letters(token)
    if not letters:
        return "unknown"
    if any(letter in VOWEL_LETTERS for letter in letters):
        if not all(letter in VOWEL_LETTERS for letter in letters):
            return "unknown"
        return "glide" if NON_SYLLABIC in chars and len(letters) == 1 else "vowel"
    if any(letter in STOP_LETTERS for letter in letters):
        return "stop"
    last = letters[-1]
    for name, group in (("fricative", FRICATIVE_LETTERS), ("nasal", NASAL_LETTERS), ("liquid", LIQUID_LETTERS),
                        ("glide", GLIDE_LETTERS)):
        if last in group:
            return name
    return "unknown"


def is_sibilant(token: str) -> bool:
    return segment_class(token) == "fricative" and base_letters(token)[-1] in SIBILANT_LETTERS


def root(token: str) -> str:
    """A segment with length, phonation, secondary articulation, place details and tie bars dropped; affricates and
    other two-letter consonants get a tie bar back for display (t͡s is one segment, ts two)."""
    stripped = drop(token, LENGTH | PHONATION | SECONDARY_MODIFIERS | PLACE_DETAIL | TIE_BARS).replace("g", "ɡ")
    letters = base_letters(stripped)
    if len(letters) == 2 and segment_class(stripped) in CONSONANT_CLASSES:
        return letters[0] + "͡" + letters[1]
    return stripped


def sonority_profile(classes: list[str], scale: dict[str, int], coda: bool) -> str:
    """rise, plateau, fall or unknown for a cluster's segment classes, read towards the vowel for onsets and away
    from it for codas."""
    levels: list[Optional[int]] = []
    for cls in classes:
        if cls == "geminate":
            levels.append(levels[-1] if levels else None)
        else:
            levels.append(scale.get(cls))
    if any(level is None for level in levels):
        return "unknown"
    if coda:
        levels = levels[::-1]
    steps = [b - a for a, b in zip(levels, levels[1:])]
    if all(step > 0 for step in steps):
        return "rise"
    if all(step >= 0 for step in steps):
        return "plateau"
    return "fall"


def class_pattern(classes: list[str], sibilants: list[bool]) -> str:
    names = []
    for cls, sib in zip(classes, sibilants):
        names.append("sibilant" if sib else cls)
    return " + ".join(names)


# ---------------------------------------------------------------- shared data

def load_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as source:
        return list(csv.DictReader(source))


class Glottolog:
    def __init__(self, rows: list[dict[str, str]]):
        self.rows = {row["ID"]: row for row in rows}

    def unit(self, glottocode: str) -> Optional[str]:
        row = self.rows.get(glottocode)
        if row is None:
            return None
        if row["Level"] == "dialect":
            if not row["Language_ID"]:
                raise ValueError(f"dialect without a language: {glottocode}")
            return row["Language_ID"]
        return glottocode

    def family(self, unit: str) -> str:
        family = self.rows[unit]["Family_ID"]
        return unit if not family or family in NON_GENEALOGICAL else family

    def name(self, glottocode: str) -> str:
        return self.rows[glottocode]["Name"]

    def macroarea(self, unit: str) -> str:
        return self.rows[unit]["Macroarea"].split(";")[0]


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


# ---------------------------------------------------------------- statistics helpers

def pct(n: float, total: float) -> str:
    return f"{100 * n / total:.1f}%" if total else "–"


def num(value: float) -> str:
    return str(int(value)) if float(value).is_integer() else f"{value:.1f}"


def quartiles(values: list[float]) -> tuple[float, float, float]:
    if len(values) == 1:
        return values[0], values[0], values[0]
    q1, q2, q3 = statistics.quantiles(values, n=4, method="inclusive")
    return q1, q2, q3


def family_mean(items: list, family_of: Callable, pred: Callable) -> float:
    groups: dict[str, list] = defaultdict(list)
    for item in items:
        groups[family_of(item)].append(item)
    shares = [sum(1 for item in members if pred(item)) / len(members) for members in groups.values()]
    return sum(shares) / len(shares) if shares else 0.0


def ranks(values: list[float]) -> list[float]:
    order = sorted(range(len(values)), key=lambda i: values[i])
    result = [0.0] * len(values)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and values[order[j + 1]] == values[order[i]]:
            j += 1
        average = (i + j) / 2 + 1
        for k in range(i, j + 1):
            result[order[k]] = average
        i = j + 1
    return result


def pearson(xs: list[float], ys: list[float]) -> float:
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    sxx = sum((x - mx) ** 2 for x in xs)
    syy = sum((y - my) ** 2 for y in ys)
    return sxy / (sxx * syy) ** 0.5 if sxx and syy else 0.0


def spearman(xs: list[float], ys: list[float]) -> float:
    return pearson(ranks(xs), ranks(ys))


def superiority(higher: list[float], lower: list[float]) -> float:
    """Probability that a random member of `higher` exceeds a random member of `lower`; ties count half."""
    wins = 0.0
    for h in higher:
        for low in lower:
            wins += 1.0 if h > low else 0.5 if h == low else 0.0
    return wins / (len(higher) * len(lower))


def percentile_interval(values: list[float]) -> tuple[float, float]:
    ordered = sorted(values)
    return ordered[int(0.025 * len(ordered))], ordered[int(0.975 * len(ordered)) - 1]


class Report:
    def __init__(self) -> None:
        self.lines: list[str] = []

    def add(self, *lines: str) -> None:
        self.lines.extend(lines)

    def table(self, header: list[str], rows: list[list]) -> None:
        self.lines.append("| " + " | ".join(header) + " |")
        self.lines.append("|" + "|".join("---" for _ in header) + "|")
        for row in rows:
            self.lines.append("| " + " | ".join(str(cell) for cell in row) + " |")
        self.lines.append("")

    def text(self) -> str:
        return "\n".join(self.lines).rstrip("\n") + "\n"


# ---------------------------------------------------------------- WALS 12A

@dataclass
class WalsLanguage:
    id: str
    name: str
    macroarea: str
    latitude: float
    longitude: float
    glottocode: str
    family: str
    genus: str
    value: str
    unit: Optional[str] = None
    glottolog_family: Optional[str] = None


def load_wals(wals_dir: Path, glottolog: Glottolog) -> tuple[list[WalsLanguage], dict[str, str]]:
    languages = {row["ID"]: row for row in load_csv(wals_dir / "languages.csv")}
    result = []
    consonant_bands = {}
    for row in load_csv(wals_dir / "values.csv"):
        if row["Parameter_ID"] == "1A":
            consonant_bands[row["Language_ID"]] = row["Value"]
        if row["Parameter_ID"] != "12A":
            continue
        lang = languages[row["Language_ID"]]
        item = WalsLanguage(row["Language_ID"], lang["Name"], lang["Macroarea"], float(lang["Latitude"]),
                            float(lang["Longitude"]), lang["Glottocode"], lang["Family"], lang["Genus"], row["Value"])
        if item.value not in WALS_12A_NAMES:
            raise ValueError(f"unexpected 12A value {item.value!r}")
        item.unit = glottolog.unit(item.glottocode) if item.glottocode else None
        item.glottolog_family = glottolog.family(item.unit) if item.unit else None
        result.append(item)
    result.sort(key=lambda w: w.id)
    return result, consonant_bands


def wals_section(report: Report, wals: list[WalsLanguage]) -> None:
    report.add("## 2. WALS 12A: syllable structure", "")
    total = len(wals)
    counts = Counter(w.value for w in wals)
    with_family = [w for w in wals if w.glottolog_family]
    report.add(f"{total} languages. Maddieson's chapter text (§3): \"about 56.5%\" moderately complex, \"Only 61 (about "
               "12.5%)\" simple, \"150 languages (about 30.9% of the total)\" complex.", "")
    rows = []
    for value, name in WALS_12A_NAMES.items():
        rows.append([name, counts[value], pct(counts[value], total),
                     pct(family_mean(wals, lambda w: w.genus, lambda w, v=value: w.value == v), 1),
                     pct(family_mean(with_family, lambda w: w.glottolog_family, lambda w, v=value: w.value == v), 1)])
    report.table(["Category", "Languages", "Share", "Genus mean (WALS genera)", "Family mean (Glottolog families)"],
                 rows)
    chapter = {"1": 61, "3": 150}
    chapter["2"] = total - chapter["1"] - chapter["3"]
    differences = [f"{WALS_12A_NAMES[v]} {chapter[v]} in the text, {counts[v]} in the data" for v in WALS_12A_NAMES
                   if chapter[v] != counts[v]]
    report.add("Chapter text against the data: " + ("; ".join(differences) if differences else "identical")
               + f" (the text's moderately complex count is {total} minus the other two).", "")
    genera = len({w.genus for w in wals})
    families = len({w.glottolog_family for w in with_family})
    report.add(f"Genus mean: {genera} WALS genera, each weighing the same. Family mean: {families} Glottolog "
               f"families over the {len(with_family)} languages with a Glottocode; {total - len(with_family)} WALS "
               "languages have no Glottocode in the CLDF data and are left out of that column: "
               + ", ".join(sorted(w.name for w in wals if not w.glottolog_family)) + ".", "")

    report.add("### 2.1 By macroarea (WALS macroareas)", "")
    rows = []
    for area in MACROAREAS:
        members = [w for w in wals if w.macroarea == area]
        c = Counter(w.value for w in members)
        rows.append([area, len(members)] + [pct(c[v], len(members)) for v in WALS_12A_NAMES])
    report.table(["Macroarea", "Languages"] + list(WALS_12A_NAMES.values()), rows)

    report.add("### 2.2 Languages the chapter names", "")
    named = ["Hawaiian", "Mba", "Fijian", "Igbo", "Yareba", "Darai", "English"]
    rows = []
    for name in named:
        hits = [w for w in wals if w.name == name]
        rows.append([name, ", ".join(f"{WALS_12A_NAMES[w.value]} ({w.id})" for w in hits) or "not in 12A"])
    report.table(["Language", "WALS 12A value"], rows)

    report.add("### 2.3 Larger families (Glottolog), share of their languages in each category", "")
    by_family: dict[str, list[WalsLanguage]] = defaultdict(list)
    for w in with_family:
        by_family[w.glottolog_family].append(w)
    rows = []
    for fam, members in sorted(by_family.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        if len(members) < 8:
            continue
        c = Counter(w.value for w in members)
        rows.append([members[0].family, len(members)] + [pct(c[v], len(members)) for v in WALS_12A_NAMES])
    report.table(["Family (WALS name)", "Languages"] + list(WALS_12A_NAMES.values()), rows)


# ---------------------------------------------------------------- PHOIBLE consonant counts

@dataclass
class Inventory:
    id: int
    glottocode: str
    consonants: set[str] = field(default_factory=set)


def load_phoible_consonants(path: Path) -> dict[int, Inventory]:
    inventories: dict[int, Inventory] = {}
    for row in load_csv(path):
        if row["Marginal"] not in ("TRUE", "FALSE", "NA"):
            raise ValueError(f"unexpected Marginal value {row['Marginal']!r}")
        inv_id = int(row["InventoryID"])
        inv = inventories.setdefault(inv_id, Inventory(inv_id, row["Glottocode"]))
        if row["Marginal"] == "TRUE" or row["SegmentClass"] != "consonant":
            continue
        inv.consonants.add(row["Phoneme"])
    return inventories


def drawn_inventories(glottolog: Glottolog, inventories: dict[int, Inventory]) -> dict[str, Inventory]:
    """One inventory per Glottolog language: the lowest SHA-256 of "<glottocode>:<InventoryID>", the rule of the
    sound inventories study (inventory_counts.py), so both studies use the same inventories."""
    by_unit: dict[str, list[Inventory]] = defaultdict(list)
    for inv in inventories.values():
        unit = glottolog.unit(inv.glottocode) if inv.glottocode != "NA" else None
        if unit:
            by_unit[unit].append(inv)
    return {unit: min(invs, key=lambda inv: hashlib.sha256(f"{unit}:{inv.id}".encode()).hexdigest())
            for unit, invs in by_unit.items()}


def consonant_section(report: Report, wals: list[WalsLanguage], consonant_bands: dict[str, str],
                      drawn: dict[str, Inventory], glottolog: Glottolog) -> None:
    report.add("## 3. Syllable structure and consonant inventory size", "")
    joined = [(w, len(drawn[w.unit].consonants)) for w in wals if w.unit and w.unit in drawn]
    report.add(f"WALS 12A languages with a PHOIBLE inventory of the same Glottolog language: {len(joined)} of "
               f"{len(wals)}. Consonants are counted as PHOIBLE lists them (marginal phonemes left out) in the one "
               "inventory per language that the sound inventories study draws. Maddieson (WALS ch. 12 §4): 484 "
               "languages with both features, \"the correlation coefficient is .203\", averages 19.1 (simple), "
               "22.0 (moderately complex) and 25.8 (complex) consonants.", "")
    by_value: dict[str, list[int]] = defaultdict(list)
    for w, n in joined:
        by_value[w.value].append(n)
    rows = []
    for value, name in WALS_12A_NAMES.items():
        values = sorted(by_value[value])
        q1, q2, q3 = quartiles(values)
        family_values: dict[str, list[int]] = defaultdict(list)
        for w, n in joined:
            if w.value == value:
                family_values[glottolog.family(w.unit)].append(n)
        fam_mean = sum(sum(v) / len(v) for v in family_values.values()) / len(family_values)
        rows.append([name, len(values), f"{sum(values) / len(values):.1f}", num(q2), f"{num(q1)}–{num(q3)}",
                     f"{fam_mean:.1f}"])
    report.table(["12A category", "Languages", "Mean consonants", "Median", "Quartiles",
                  "Mean of family means"], rows)

    xs = [float(w.value) for w, _ in joined]
    ys = [float(n) for _, n in joined]
    r = pearson(xs, ys)
    rho = spearman(xs, ys)
    rng = random.Random(SEED)
    boot = []
    for _ in range(1000):
        sample = [joined[rng.randrange(len(joined))] for _ in joined]
        boot.append(spearman([float(w.value) for w, _ in sample], [float(n) for _, n in sample]))
    lo, hi = percentile_interval(boot)
    families: dict[str, list] = defaultdict(list)
    for item in joined:
        families[glottolog.family(item[0].unit)].append(item)
    family_keys = sorted(families)
    cluster_boot = []
    for _ in range(1000):
        sample = [item for _ in family_keys for item in families[family_keys[rng.randrange(len(family_keys))]]]
        cluster_boot.append(spearman([float(w.value) for w, _ in sample], [float(n) for _, n in sample]))
    clo, chi = percentile_interval(cluster_boot)
    # Within-family permutation: shuffle the 12A values among the languages of each family.
    exceed = 0
    permutations = 2000
    for _ in range(permutations):
        perm_x, perm_y = [], []
        for key in family_keys:
            members = families[key]
            values = [float(w.value) for w, _ in members]
            rng.shuffle(values)
            perm_x.extend(values)
            perm_y.extend(float(n) for _, n in members)
        if spearman(perm_x, perm_y) >= rho:
            exceed += 1
    dev_x, dev_y = [], []
    varied_families = 0
    for key in family_keys:
        members = families[key]
        if len(members) < 2:
            continue
        mx = sum(float(w.value) for w, _ in members) / len(members)
        my = sum(n for _, n in members) / len(members)
        if any(float(w.value) != mx for w, _ in members):
            varied_families += 1
        dev_x.extend(float(w.value) - mx for w, _ in members)
        dev_y.extend(n - my for _, n in members)
    within_r = pearson(dev_x, dev_y)
    family_x = [sum(float(w.value) for w, _ in families[k]) / len(families[k]) for k in family_keys]
    family_y = [sum(n for _, n in families[k]) / len(families[k]) for k in family_keys]
    between_r = pearson(family_x, family_y)
    simple, moderate, complex_ = by_value["1"], by_value["2"], by_value["3"]
    report.add(f"- Pearson r (categories coded 1, 2, 3 against consonant counts): {r:.3f}.",
               f"- Spearman rho: {rho:.3f}; 95% bootstrap interval over languages {lo:.3f} to {hi:.3f}; over "
               f"families (whole families resampled, {len(family_keys)} families) {clo:.3f} to {chi:.3f}.",
               f"- Within-family permutation test (12A values shuffled inside each family, {permutations} runs): "
               f"{exceed} runs reach the observed rho (p ≈ {max(exceed, 1) / permutations:.4f}"
               f"{', upper bound' if exceed == 0 else ''}). Families of one contribute nothing to this test.",
               f"- Within families: Pearson r between deviations from the family mean (12A code and consonant count) "
               f"{within_r:.3f}, over {len(dev_x)} languages in families with 2+ sampled languages ({varied_families} "
               f"of those families mix 12A categories). Between families: Pearson r between family means "
               f"{between_r:.3f} over {len(family_keys)} families.",
               f"- Probability that a random complex-syllable language has more consonants than a random "
               f"simple-syllable one (ties count half): {superiority(complex_, simple):.2f}; complex over "
               f"moderately complex {superiority(complex_, moderate):.2f}; moderately complex over simple "
               f"{superiority(moderate, simple):.2f}. 0.50 would mean no difference.", "")

    report.add("### 3.1 Within macroareas (Glottolog macroareas)", "")
    rows = []
    for area in MACROAREAS:
        members = [(w, n) for w, n in joined if glottolog.macroarea(w.unit) == area]
        if len(members) < 10:
            rows.append([area, len(members), "–", "–", "–", "–"])
            continue
        means = []
        for value in WALS_12A_NAMES:
            vals = [n for w, n in members if w.value == value]
            means.append(f"{sum(vals) / len(vals):.1f} ({len(vals)})" if vals else "–")
        rows.append([area, len(members), f"{spearman([float(w.value) for w, _ in members], [float(n) for _, n in members]):.3f}"]
                    + means)
    report.table(["Macroarea", "Languages", "Spearman rho", "Mean C, simple (n)", "Mean C, moderate (n)",
                  "Mean C, complex (n)"], rows)

    report.add("### 3.2 WALS's own consonant bands (1A) against 12A", "")
    paired = [(w, int(consonant_bands[w.id])) for w in wals if w.id in consonant_bands]
    rho_bands = spearman([float(w.value) for w, _ in paired], [float(b) for _, b in paired])
    report.add(f"WALS languages with both 1A and 12A: {len(paired)} (Maddieson: 484). Spearman rho between the 1A "
               f"band (1 small to 5 large) and 12A: {rho_bands:.3f}. The CLDF data carry 1A bands, not the counts "
               "Maddieson correlated, so this is the closest rerun of his figure from WALS alone.", "")
    rows = []
    for value, name in WALS_12A_NAMES.items():
        bands = Counter(b for w, b in paired if w.value == value)
        n = sum(bands.values())
        rows.append([name, n] + [pct(bands[b], n) for b in range(1, 6)])
    report.table(["12A category", "Languages", "Small (6–14)", "Moderately small (15–18)", "Average (19–25)",
                  "Moderately large (26–33)", "Large (34+)"], rows)


# ---------------------------------------------------------------- Phonotacticon

Position = tuple[str, ...]  # alternatives for one slot; one item unless the source used [..] brackets


@dataclass
class Lect:
    glottocode: str
    name: str
    family_name: str
    longitude: float
    latitude: float
    phonemes: list[str]
    onsets: Optional[list[list[Position]]]
    codas: Optional[list[list[Position]]]
    nuclei: Optional[list[list[Position]]]
    raw_onsets: list[str]
    raw_codas: list[str]
    unit: Optional[str] = None
    family: Optional[str] = None
    fallback_segments: int = 0
    phoneme_order: list[str] = field(default_factory=list)  # the phoneme list as the source orders it
    dropped_forms: list[str] = field(default_factory=list)
    glide_readings: list[str] = field(default_factory=list)
    source: str = ""  # the description the entry is based on: "Gut, Ulrike (2009)"


def grapheme_segments(text: str) -> list[str]:
    """Split IPA text into segments when no phoneme of the lect matches: a letter with its diacritics and modifier
    letters, a tie bar joining the next letter, and a leading prenasalization or preaspiration mark."""
    segments: list[str] = []
    pending = ""
    i = 0
    while i < len(text):
        ch = text[i]
        category = unicodedata.category(ch)
        if ch in ("ⁿ", "ᵐ", "ᵑ") and (not segments or pending):
            pending += ch
            i += 1
            continue
        if category in ("Mn", "Lm", "Sk") and segments:
            segments[-1] += ch
            if ch in TIE_BARS and i + 1 < len(text):
                segments[-1] += text[i + 1]
                i += 1
            i += 1
            continue
        segments.append(pending + ch)
        pending = ""
        i += 1
    if pending:
        segments.append(pending)
    return segments


def segment_text(text: str, inventory: list[str], lect: Lect) -> list[str]:
    """Greedy longest match against the lect's phonemes and Phonotacticon's class letters."""
    result = []
    i = 0
    while i < len(text):
        match = None
        for phoneme in inventory:
            if text.startswith(phoneme, i):
                match = phoneme
                break
        if match is None:
            if text[i] in PHONOTACTICON_CLASS_LETTERS:
                match = text[i]
            else:
                rest = grapheme_segments(text[i:])
                match = rest[0]
                lect.fallback_segments += 1
        # A following modifier letter or diacritic belongs to the matched segment (a phoneme t + ʰ); a tie bar
        # takes the next letter along.
        j = i + len(match)
        while j < len(text) and unicodedata.category(text[j]) in ("Mn", "Lm", "Sk") and text[j] not in ("ⁿ", "ᵐ", "ᵑ"):
            match += text[j]
            if text[j] in TIE_BARS and j + 1 < len(text):
                match += text[j + 1]
                j += 1
            j += 1
        result.append(match)
        i = j
    return result


def parse_form(form: str, inventory: list[str], lect: Lect) -> list[Position]:
    if form == "#":
        return []
    positions: list[Position] = []
    i = 0
    while i < len(form):
        if form[i] == "[":
            end = form.index("]", i)
            positions.append(tuple(segment_text(form[i + 1:end], inventory, lect)))
            i = end + 1
        else:
            end = form.find("[", i)
            end = len(form) if end == -1 else end
            positions.extend((seg,) for seg in segment_text(form[i:end], inventory, lect))
            i = end
    return positions


# In an onset or coda of two or more slots a high vowel letter is a glide: Guiqiong writes its medials as Ci, Cu, Cy
# and Spanish its falling diphthongs before a coda as iC, uC.
GLIDE_READINGS = {"i": nfd("i̯"), "u": nfd("u̯"), "y": nfd("y̯")}


def read_glides(form: list[Position]) -> tuple[list[Position], bool]:
    if len(form) < 2:
        return form, False
    read = [tuple(GLIDE_READINGS.get(alt, alt) for alt in position) for position in form]
    return read, read != form


def holds_vowel(form: list[Position]) -> bool:
    """Whether an onset or coda form of two or more slots still has a vowel once high vowels are read as glides:
    Spanish lists the syllable shapes "CV" and "CCV" among its onsets, German "TNɪ". Such forms are not consonant
    sequences and are left out."""
    return len(form) > 1 and any(alt == "V" or (alt not in PHONOTACTICON_CLASS_LETTERS and segment_class(alt) == "vowel")
                                 for position in form for alt in position)


def load_phonotacticon(path: Path, glottolog: Glottolog) -> list[Lect]:
    lects = []
    for row in load_csv(path):
        phonemes = sorted({nfd(p) for p in row["Phoneme"].split()}, key=lambda p: (-len(p), p))
        lect = Lect(row["Glottocode"], row["Lect"], row["Family"], float(row["lon"]), float(row["lat"]), phonemes,
                    None, None, None, [], [], phoneme_order=[nfd(p) for p in row["Phoneme"].split()],
                    source=f"{row['Author']} ({row['Year']})")
        for column, attr, raw_attr in (("Onset", "onsets", "raw_onsets"), ("Coda", "codas", "raw_codas"),
                                       ("Nucleus", "nuclei", None)):
            value = nfd(row[column]).strip()
            if value == "?":
                continue
            parsed = [(f, parse_form(f, phonemes, lect)) for f in sorted(set(value.split()))]
            if raw_attr:
                read = [(f, *read_glides(form)) for f, form in parsed]
                lect.glide_readings.extend(f"{column.lower()} {f}" for f, _, changed in read if changed)
                parsed = [(f, form) for f, form, _ in read]
                lect.dropped_forms.extend(f"{column.lower()} {f}" for f, form in parsed if holds_vowel(form))
                parsed = [(f, form) for f, form in parsed if not holds_vowel(form)]
                setattr(lect, raw_attr, [f for f, _ in parsed])
            setattr(lect, attr, [form for _, form in parsed])
        lect.unit = glottolog.unit(lect.glottocode)
        if lect.unit is None:
            raise ValueError(f"Phonotacticon Glottocode not in Glottolog: {lect.glottocode} ({lect.name})")
        lect.family = glottolog.family(lect.unit)
        lects.append(lect)
    lects.sort(key=lambda lect: (lect.name, lect.glottocode))
    return lects


def position_class(alternatives: Position) -> tuple[str, bool]:
    """Segment class shared by all alternatives of a slot (or 'mixed'), and whether all are sibilants."""
    classes = set()
    sibilant = True
    for alt in alternatives:
        if alt in PHONOTACTICON_CLASS_LETTERS:
            classes.add(PHONOTACTICON_CLASS_LETTERS[alt])
            sibilant = sibilant and alt in SIBILANT_CLASS_LETTERS
        else:
            classes.add(segment_class(alt))
            sibilant = sibilant and is_sibilant(alt)
    return (classes.pop() if len(classes) == 1 else "mixed"), sibilant


def expand(form: list[Position]) -> list[tuple[str, ...]]:
    combos: list[tuple[str, ...]] = [()]
    for alternatives in form:
        combos = [c + (alt,) for c in combos for alt in alternatives]
    return combos


def is_specified(segment: str) -> bool:
    return segment not in PHONOTACTICON_CLASS_LETTERS


def form_classes(combo: tuple[str, ...]) -> tuple[list[str], list[bool]]:
    classes, sibilants = [], []
    for seg in combo:
        cls, sib = position_class((seg,))
        classes.append(cls)
        sibilants.append(sib)
    return classes, sibilants


@dataclass
class LectProfile:
    lect: Lect
    max_onset: Optional[int] = None
    max_coda: Optional[int] = None
    obligatory_onset: Optional[bool] = None
    no_coda: Optional[bool] = None
    onset_clusters: set[tuple[str, ...]] = field(default_factory=set)  # specified combos, raw segments
    coda_clusters: set[tuple[str, ...]] = field(default_factory=set)
    onset_cluster_classes: list[tuple[list[str], list[bool]]] = field(default_factory=list)
    coda_cluster_classes: list[tuple[list[str], list[bool]]] = field(default_factory=list)
    singleton_codas: Optional[set[str]] = None  # None when a singleton coda is a class letter
    category: Optional[str] = None


def profile_lect(lect: Lect) -> LectProfile:
    p = LectProfile(lect)
    if lect.onsets is not None:
        p.max_onset = max(len(form) for form in lect.onsets)
        p.obligatory_onset = all(len(form) > 0 for form in lect.onsets)
        for form in lect.onsets:
            if len(form) < 2:
                continue
            for combo in expand(form):
                p.onset_cluster_classes.append(form_classes(combo))
                if all(is_specified(seg) for seg in combo):
                    p.onset_clusters.add(combo)
    if lect.codas is not None:
        p.max_coda = max(len(form) for form in lect.codas)
        p.no_coda = p.max_coda == 0
        singles: set[str] = set()
        specified = True
        for form in lect.codas:
            if len(form) == 1:
                for alt in form[0]:
                    if is_specified(alt):
                        singles.add(alt)
                    else:
                        specified = False
            if len(form) < 2:
                continue
            for combo in expand(form):
                p.coda_cluster_classes.append(form_classes(combo))
                if all(is_specified(seg) for seg in combo):
                    p.coda_clusters.add(combo)
        p.singleton_codas = singles if specified else None
    if lect.onsets is not None and lect.codas is not None:
        p.category = twelve_a_category(p.max_onset, p.max_coda,
                                       [classes for classes, _ in p.onset_cluster_classes])
    return p


def twelve_a_category(max_onset: int, max_coda: int, onset_cluster_classes: list[list[str]]) -> str:
    """Maddieson's three categories rebuilt from onsets and codas: simple = at most (C)V; moderately complex = one
    coda consonant at most and two-consonant onsets only with a liquid or glide second; complex = anything more."""
    if max_onset <= 1 and max_coda == 0:
        return "1"
    if max_coda <= 1 and max_onset <= 2 and all(
            len(classes) == 2 and classes[1] in ("liquid", "glide", "sonorant") for classes in onset_cluster_classes):
        return "2"
    return "3"


def cluster_key(combo: tuple[str, ...]) -> str:
    return "".join(root(seg) for seg in combo)


def profile_counts(profiles: list, attr: str, scale: dict[str, int], coda: bool) -> dict[str, float]:
    """Mean over lects of the share of their classifiable clusters that rise, plateau or fall; lects equal."""
    shares: dict[str, list[float]] = defaultdict(list)
    for p in profiles:
        statuses = Counter(sonority_profile(classes, scale, coda) for classes, _ in getattr(p, attr))
        known = sum(n for status, n in statuses.items() if status != "unknown")
        if not known:
            continue
        for status in ("rise", "plateau", "fall"):
            shares[status].append(statuses[status] / known)
    return {status: sum(v) / len(v) for status, v in shares.items()} | {"lects": len(shares.get("rise", []))}


def phonotacticon_section(report: Report, lects: list[Lect], cldf_rows: list[dict[str, str]],
                          cldf_names: dict[str, str], wals: list[WalsLanguage]) -> list[LectProfile]:
    report.add("## 4. Phonotacticon 1.0: onsets and codas in Eurasia", "")
    profiles = [profile_lect(lect) for lect in lects]
    with_onsets = [p for p in profiles if p.max_onset is not None]
    with_codas = [p for p in profiles if p.max_coda is not None]
    with_both = [p for p in profiles if p.category is not None]
    family = lambda p: p.lect.family  # noqa: E731
    units = {p.lect.unit for p in profiles}
    report.add(f"{len(lects)} lects ({len(units)} Glottolog languages, {len({p.lect.family for p in profiles})} "
               f"Glottolog families). Onsets known for {len(with_onsets)}, codas for {len(with_codas)}, both for "
               f"{len(with_both)}; the rest are marked \"?\" in the source. Lects, not languages, are the unit here: "
               f"{len(lects) - len(units)} lect(s) share a Glottolog language with another lect.", "")
    families = Counter(p.lect.family_name for p in profiles)
    report.add("Largest families in the sample (Phonotacticon's family names): "
               + ", ".join(f"{name} {n}" for name, n in sorted(families.items(), key=lambda kv: (-kv[1], kv[0]))[:8])
               + ".", "")

    # Segmentation check against the authors' CLDF segmentation.
    cldf: dict[tuple[str, str, str], set[tuple[int, str]]] = defaultdict(set)
    for row in cldf_rows:
        cldf[(row["Language_ID"], row["Category"], nfd(row["Sequence"]))].add((int(row["Order"]), nfd(row["Segment"])))
    compared = agreed = 0
    disagreements = []
    lect_ids = {lect.name: lect for lect in lects}
    for lect_id, name in sorted(cldf_names.items()):
        lect = lect_ids.get(name)
        if lect is None:
            continue
        for category, raw_forms in (("Onset", lect.raw_onsets), ("Coda", lect.raw_codas)):
            for form in raw_forms:
                if "[" in form or form == "#":
                    continue
                segs = cldf.get((lect_id, category, form))
                if segs is None:
                    continue
                orders = sorted(segs)
                if [o for o, _ in orders] != list(range(1, len(orders) + 1)):
                    continue
                theirs = [s for _, s in orders]
                ours = segment_text(form, lect.phonemes, Lect("", "", "", 0, 0, [], None, None, None, [], []))
                compared += 1
                if ours == theirs:
                    agreed += 1
                else:
                    disagreements.append(f"{lect.name} {category.lower()} {form}: ours {' '.join(ours)}, "
                                         f"CLDF {' '.join(theirs)}")
    fallback = sum(lect.fallback_segments for lect in lects)
    report.add("### 4.1 Segmentation", "",
               "The source lists each onset and coda as an unsegmented string (\"pl bl vl ml\"). The script segments "
               "them by greedy longest match against the lect's own phoneme list, then Phonotacticon's class letters "
               f"(P plosive, L liquid, C any consonant...). Segments not in the phoneme list: {fallback} (epenthetic "
               "glottal stops and the like). Check against the authors' CLDF segmentation of the same forms: "
               f"{agreed} of {compared} onset and coda forms segmented identically ({pct(agreed, compared)}).", "")
    glides = [f"{lect.name} {form}" for lect in lects for form in lect.glide_readings]
    report.add(f"Forms whose high vowel letters (i u y) are read as glides: {len(glides)}, "
               + ", ".join(glides) + ".", "")
    dropped = [f"{lect.name} {form}" for lect in lects for form in lect.dropped_forms]
    report.add("Forms with a vowel slot, left out as not being consonant sequences: "
               + (", ".join(dropped) if dropped else "none") + ".", "")
    if disagreements:
        report.add(f"Disagreements ({len(disagreements)}; the first 30):", "")
        for line in disagreements[:30]:
            report.add(f"- {line}")
        report.add("")

    report.add("### 4.2 Longest onset and coda", "")
    rows = []
    longest_listed = max(max(p.max_onset for p in with_onsets), max(p.max_coda for p in with_codas))
    for length in range(0, longest_listed + 1):
        on = sum(1 for p in with_onsets if p.max_onset == length)
        co = sum(1 for p in with_codas if p.max_coda == length)
        rows.append([length, f"{on} ({pct(on, len(with_onsets))})", f"{co} ({pct(co, len(with_codas))})"])
    report.table(["Longest (segments)", f"Onset, lects of {len(with_onsets)}", f"Coda, lects of {len(with_codas)}"],
                 rows)
    shares = [
        ("No codas at all (coda list is only #)", with_codas, lambda p: p.no_coda),
        ("Obligatory onset (no # in the onset list)", with_onsets, lambda p: p.obligatory_onset),
        ("Onset clusters allowed (longest onset 2+)", with_onsets, lambda p: p.max_onset >= 2),
        ("Onsets of 3+ consonants", with_onsets, lambda p: p.max_onset >= 3),
        ("Coda clusters allowed (longest coda 2+)", with_codas, lambda p: p.max_coda >= 2),
        ("Codas of 3+ consonants", with_codas, lambda p: p.max_coda >= 3),
    ]
    rows = []
    for label, group, pred in shares:
        n = sum(1 for p in group if pred(p))
        rows.append([label, f"{n} of {len(group)}", pct(n, len(group)), pct(family_mean(group, family, pred), 1)])
    report.table(["Feature", "Lects", "Share", "Family mean"], rows)
    rho = spearman([float(p.max_onset) for p in with_both], [float(p.max_coda) for p in with_both])
    report.add(f"Longest onset against longest coda, {len(with_both)} lects: Spearman rho {rho:.3f}.", "")
    onset_bands = [("1", lambda n: n <= 1), ("2", lambda n: n == 2), ("3+", lambda n: n >= 3)]
    coda_bands = [("0", lambda n: n == 0), ("1", lambda n: n == 1), ("2", lambda n: n == 2), ("3+", lambda n: n >= 3)]
    report.table(["Longest onset \\ longest coda"] + [label for label, _ in coda_bands],
                 [[label] + [sum(1 for p in with_both if test(p.max_onset) and ctest(p.max_coda))
                             for _, ctest in coda_bands] for label, test in onset_bands])
    by_family: dict[str, list[LectProfile]] = defaultdict(list)
    for p in with_both:
        by_family[p.lect.family_name].append(p)
    rows = []
    for name, members in sorted(by_family.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        if len(members) < 10:
            continue
        rows.append([name, len(members), num(statistics.median(p.max_onset for p in members)),
                     pct(sum(1 for p in members if p.max_onset >= 2), len(members)),
                     num(statistics.median(p.max_coda for p in members)),
                     pct(sum(1 for p in members if p.max_coda >= 2), len(members)),
                     pct(sum(1 for p in members if p.no_coda), len(members))])
    report.add("By family (Phonotacticon's family names, families with 10+ lects with onset and coda data):", "")
    report.table(["Family", "Lects", "Median longest onset", "Onset clusters", "Median longest coda",
                  "Coda clusters", "No codas"], rows)
    report.add("Lects without codas: " + ", ".join(f"{p.lect.name} ({p.lect.family_name})"
                                                  for p in with_codas if p.no_coda) + ".", "")
    obligatory = Counter(p.lect.family_name for p in with_onsets if p.obligatory_onset)
    report.add("Lects with an obligatory onset, by family: "
               + ", ".join(f"{name} {n}" for name, n in sorted(obligatory.items(), key=lambda kv: (-kv[1], kv[0])))
               + ".", "")
    report.add("Longest onsets and codas (lects with the maximum, with the longest forms as listed):", "")
    for attr, raw_attr, label in (("max_onset", "raw_onsets", "onset"), ("max_coda", "raw_codas", "coda")):
        group = [p for p in profiles if getattr(p, attr) is not None]
        top = sorted(group, key=lambda p: (-getattr(p, attr), p.lect.name))[:12]
        for p in top:
            forms = getattr(p.lect, raw_attr)
            parsed = getattr(p.lect, attr.replace("max_", "") + "s")
            longest = sorted(f for f, form in zip(forms, parsed) if len(form) == getattr(p, attr))
            report.add(f"- {label} {getattr(p, attr)}: {p.lect.name} ({p.lect.family_name}): "
                       + ", ".join(longest[:4]) + (" …" if len(longest) > 4 else ""))
        report.add("")

    report.add("### 4.3 Which consonants close syllables", "")
    vowel_codas = sorted((p.lect.name, seg) for p in with_codas if p.singleton_codas
                         for seg in p.singleton_codas if segment_class(seg) not in CONSONANT_CLASSES)
    for p in with_codas:
        if p.singleton_codas:
            p.singleton_codas = {seg for seg in p.singleton_codas if segment_class(seg) in CONSONANT_CLASSES}
    specified = [p for p in with_codas if p.singleton_codas and not p.no_coda]
    underspecified = sum(1 for p in with_codas if p.singleton_codas is None)
    report.add(f"Lects with codas whose single-consonant codas are listed segment by segment: {len(specified)} "
               f"({underspecified} lects use class letters such as C for them and are left out here). Coda symbols "
               "that are not consonants, left out: " + ", ".join(f"{name} {seg}" for name, seg in vowel_codas) + ".",
               "")
    sizes = sorted(len(p.singleton_codas) for p in specified)
    q1, q2, q3 = quartiles(sizes)
    report.add(f"Number of different single coda consonants: median {num(q2)} (quartiles {num(q1)}–{num(q3)}, "
               f"range {sizes[0]}–{sizes[-1]}).", "")
    class_rows = []
    for cls in CONSONANT_CLASSES + ("affricate",):
        def has(p, c=cls):
            for seg in p.singleton_codas:
                seg_cls = segment_class(seg)
                if c == "affricate":
                    letters = base_letters(drop(seg, SECONDARY_MODIFIERS))
                    if seg_cls == "stop" and len(letters) == 2 and letters[1] in FRICATIVE_LETTERS:
                        return True
                elif seg_cls == c:
                    return True
            return False
        n = sum(1 for p in specified if has(p))
        class_rows.append([cls, n, pct(n, len(specified)), pct(family_mean(specified, family, has), 1)])
    report.add("Share of lects with codas that allow at least one coda of each class:", "")
    report.table(["Class", "Lects", "Share", "Family mean"], class_rows)
    patterns = Counter()
    for p in specified:
        patterns[" + ".join(sorted({segment_class(seg) for seg in p.singleton_codas}))] += 1
    report.add("Commonest sets of coda classes:", "")
    report.table(["Classes allowed as single codas", "Lects", "Share"],
                 [[k, n, pct(n, len(specified))] for k, n in sorted(patterns.items(), key=lambda kv: (-kv[1], kv[0]))[:10]])
    roots = Counter()
    for p in specified:
        for r in {root(seg) for seg in p.singleton_codas}:
            roots[r] += 1
    report.add("Commonest coda consonants (any form: kʰ, kʲ and kː count as k):", "")
    report.table(["Consonant", "Lects", f"Share of {len(specified)}"],
                 [[k, n, pct(n, len(specified))] for k, n in sorted(roots.items(), key=lambda kv: (-kv[1], kv[0]))[:25]])

    report.add("### 4.4 Commonest clusters", "")
    report.add("Clusters listed segment by segment, in any form (diacritics dropped as in §4.3); a bracketed set in the "
               "source ([ptk][lr]) counts as each combination it allows. Share of lects with onset (coda) data.", "")
    for attr, label, group in (("onset_clusters", "onset", with_onsets), ("coda_clusters", "coda", with_codas)):
        for size in (2, 3):
            counts = Counter()
            for p in group:
                for key in {cluster_key(c) for c in getattr(p, attr) if len(c) == size}:
                    counts[key] += 1
            report.add(f"{size}-consonant {label}s:", "")
            report.table(["Cluster", "Lects", f"Share of {len(group)}"],
                         [[k, n, pct(n, len(group))] for k, n in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:20]])

    report.add("Class patterns of two-consonant clusters (lects with at least one cluster of the pattern; class "
               "letters in the source count by their class):", "")
    for attr, label in (("onset_cluster_classes", "onset"), ("coda_cluster_classes", "coda")):
        holders = [p for p in profiles if any(len(c) == 2 for c, _ in getattr(p, attr))]
        counts = Counter()
        for p in holders:
            for key in {class_pattern(c, s) for c, s in getattr(p, attr) if len(c) == 2}:
                counts[key] += 1
        report.add(f"Two-consonant {label}s, {len(holders)} lects with any:", "")
        report.table(["Pattern", "Lects", "Share"],
                     [[k, n, pct(n, len(holders))] for k, n in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:14]])
    three = [p for p in with_onsets if p.max_onset >= 3]
    listed = [p for p in three if any(len(c) == 3 for c in p.onset_clusters)]
    shares = []
    all_sibilant = 0
    for p in listed:
        firsts = [is_sibilant(c[0]) for c in p.onset_clusters if len(c) == 3]
        shares.append(sum(firsts) / len(firsts))
        all_sibilant += all(firsts)
    report.add(f"Three-consonant onsets: {len(three)} lects allow them, {len(listed)} list some segment by segment. In "
               f"{all_sibilant} of those {len(listed)} ({pct(all_sibilant, len(listed))}) every listed three-consonant "
               f"onset begins with a sibilant fricative (s, ʃ, z...); on average {pct(sum(shares) / len(shares), 1)} "
               "of a lect's three-consonant onsets do.", "")

    report.add("### 4.5 Sonority sequencing", "")
    for scale_name, scale in SCALES.items():
        rows = []
        for attr, label, coda in (("onset_cluster_classes", "Onsets", False), ("coda_cluster_classes", "Codas", True)):
            mean = profile_counts(profiles, attr, scale, coda)
            holders = [p for p in profiles
                       if any(sonority_profile(c, scale, coda) != "unknown" for c, _ in getattr(p, attr))]
            with_fall = sum(1 for p in holders
                            if any(sonority_profile(c, scale, coda) == "fall" for c, _ in getattr(p, attr)))
            rows.append([label, mean["lects"], pct(mean.get("rise", 0), 1), pct(mean.get("plateau", 0), 1),
                         pct(mean.get("fall", 0), 1), f"{with_fall} ({pct(with_fall, len(holders))})"])
        report.add(f"{scale_name} scale (clusters of a lect weigh 1/number of its clusters, so each lect counts once):",
                   "")
        report.table(["Clusters", "Lects with clusters", "Rise", "Plateau", "Fall", "Lects with any fall"], rows)
    for attr, label, coda in (("onset_cluster_classes", "onset", False), ("coda_cluster_classes", "coda", True)):
        counts = Counter()
        holders = [p for p in profiles if any(sonority_profile(c, FINE, coda) == "fall" for c, _ in getattr(p, attr))]
        for p in holders:
            keys = set()
            for c, s in getattr(p, attr):
                if sonority_profile(c, FINE, coda) == "fall":
                    keys.add(class_pattern(c, s))
            for key in keys:
                counts[key] += 1
        report.add(f"Falling {label}s on the fine scale, by class pattern ({len(holders)} lects with any):", "")
        report.table(["Pattern", "Lects", "Share"],
                     [[k, n, pct(n, len(holders))] for k, n in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:12]])
        only_sibilant = common = 0
        for p in holders:
            falls = [(c, s) for c, s in getattr(p, attr) if sonority_profile(c, FINE, coda) == "fall"]
            if coda:
                only_sibilant += all(s[-1] and c[-2] == "stop" for c, s in falls)
            else:
                only_sibilant += all(s[0] and c[1] == "stop" for c, s in falls)
                common += all(common_fall(c, s, coda) for c, s in falls)
        if coda:
            report.add(f"Lects whose falling codas all end in stop + sibilant (ks, ts, ps): {only_sibilant} of "
                       f"{len(holders)} ({pct(only_sibilant, len(holders))}).", "")
        else:
            report.add(f"Lects whose falling onsets all begin with sibilant + stop (st, sp, sk): {only_sibilant} of "
                       f"{len(holders)} ({pct(only_sibilant, len(holders))}); with sibilant + stop or a nasal before an "
                       f"obstruent (mb, nd): {common} ({pct(common, len(holders))}).", "")
    falls = Counter()
    for p in profiles:
        for key in {cluster_key(c) for c in p.onset_clusters
                    if sonority_profile(form_classes(c)[0], CLEMENTS, False) == "fall"}:
            falls[key] += 1
    report.add("Commonest onsets that fall even on the Clements scale (lects):", "")
    report.table(["Cluster", "Lects"], [[k, n] for k, n in sorted(falls.items(), key=lambda kv: (-kv[1], kv[0]))[:15]])
    rated = [p for p in profiles
             if any(sonority_profile(c, CLEMENTS, False) != "unknown" for c, _ in p.onset_cluster_classes)]
    s_stop = sum(1 for p in rated if any(s[0] and c[1] == "stop" for c, s in p.onset_cluster_classes))
    report.add(f"Lects with an onset that begins with sibilant + stop (st, sp, sk; a plateau on the Clements scale): "
               f"{s_stop} of the {len(rated)} with rated onset clusters ({pct(s_stop, len(rated))}).", "")
    nasal_obstruent = [p for p in profiles
                       if any(len(c) == 2 and segment_class(c[0]) == "nasal"
                              and segment_class(c[1]) in ("stop", "fricative") for c in p.onset_clusters)]
    families = Counter(p.lect.family_name for p in nasal_obstruent)
    prenasalized = sum(1 for p in nasal_obstruent if any(mark in phoneme for phoneme in p.lect.phonemes
                                                         for mark in ("ⁿ", "ᵐ", "ᵑ")))
    report.add(f"Lects with a two-consonant nasal + obstruent onset (nt, mb, ...): {len(nasal_obstruent)}, by family "
               + ", ".join(f"{name} {n}" for name, n in sorted(families.items(), key=lambda kv: (-kv[1], kv[0])))
               + f". {prenasalized} of them also list prenasalized stops among their phonemes.", "")

    report.add("### 4.6 Rebuilt WALS 12A categories against WALS", "")
    cats = Counter(p.category for p in with_both)
    report.add("Categories rebuilt from the onset and coda lists (twelve_a_category): "
               + ", ".join(f"{WALS_12A_NAMES[v]} {cats[v]} ({pct(cats[v], len(with_both))})" for v in WALS_12A_NAMES)
               + f" of {len(with_both)} lects; family mean "
               + ", ".join(pct(family_mean(with_both, family, lambda p, v=v: p.category == v), 1)
                           for v in WALS_12A_NAMES) + ".", "")
    wals_by_unit = {}
    for w in wals:
        if w.unit:
            wals_by_unit.setdefault(w.unit, w)
    pairs = []
    seen_units = set()
    for p in with_both:
        if p.lect.unit in wals_by_unit and p.lect.unit not in seen_units:
            seen_units.add(p.lect.unit)
            pairs.append((wals_by_unit[p.lect.unit].value, p.category, p.lect.name))
    agree = sum(1 for a, b, _ in pairs if a == b)
    report.add(f"Shared Glottolog languages with WALS 12A: {len(pairs)} (first lect per language); same category in "
               f"{agree} ({pct(agree, len(pairs))}).", "")
    report.table(["WALS \\ Phonotacticon"] + list(WALS_12A_NAMES.values()),
                 [[WALS_12A_NAMES[a]] + [sum(1 for x, y, _ in pairs if x == a and y == b) for b in WALS_12A_NAMES]
                  for a in WALS_12A_NAMES])

    report.add("### 4.7 Named lects", "")
    named = ["English", "German", "Dutch", "Russian", "Polish", "Czech", "Georgian", "Spanish", "Italian",
             "Modern Greek", "Finnish", "Turkish", "Hindi", "Mandarin Chinese", "Cantonese", "Japanese", "Korean",
             "Vietnamese", "Thai", "Hokkaido Ainu", "Khmer", "Burmese", "Tibetan"]
    rows = []
    for name in named:
        for p in profiles:
            if p.lect.name == name:
                codas = ("–" if p.singleton_codas is None else
                         " ".join(sorted(p.singleton_codas)) if len(p.singleton_codas) <= 12 else
                         f"{len(p.singleton_codas)} consonants")
                rows.append([name, "?" if p.max_onset is None else p.max_onset,
                             "?" if p.max_coda is None else p.max_coda,
                             "?" if p.lect.onsets is None else len(p.lect.onsets),
                             "?" if p.lect.codas is None else len(p.lect.codas), codas,
                             WALS_12A_NAMES.get(p.category or "", "?")])
    report.table(["Lect", "Longest onset", "Longest coda", "Onset forms", "Coda forms", "Single codas",
                  "Rebuilt 12A"], rows)
    missing = [name for name in named if not any(p.lect.name == name for p in profiles)]
    if missing:
        report.add("Not in Phonotacticon under these names: " + ", ".join(missing) + ".", "")

    report.add("### 4.8 Two-consonant onsets of four lects", "",
               "For the cluster grids: each lect's two-consonant onsets, with the fixes its entry needs. Consonants "
               "are ordered by class (stops and affricates, fricatives, nasals, liquids, glides), then as the source "
               "lists its phonemes.", "")
    for grid in onset_grids(profiles):
        report.add(f"**{grid['lect']}** ({grid['source']}): {len(grid['onsets'])} onsets. {grid['note']}", "",
                   " ".join(first + second for first, second in grid["onsets"]), "")
    return profiles


# Lects for the cluster grids, with the short citation of the description each entry is based on.
GRID_LECTS = {"English": "Gut 2009", "Spanish": "Clegg & Fails 2018", "Russian": "Koga 2007", "Japanese": "Iwasaki 2013"}
GRID_FIXES: dict[str, dict] = {
    "English": {
        "add": [("s", "p"), ("s", "t"), ("s", "k")],
        "rename": {"r": "ɹ"},
        "note": "The entry has s + stop only inside s[ptk][ɹjlw], so sp, st and sk are added (Hayes & Wilson 2008: "
                "395 list all three); θr is written θɹ like the entry's other onsets.",
    },
    "Spanish": {"note": "The source counts j and w with the vowel, so no glide onsets."},
    "Russian": {
        "rename": {"c": "t͡s", "cʲ": "t͡ɕ"},
        "merge_palatalized": True,
        "note": "Koga writes ц as c and ч as cʲ, shown as t͡s and t͡ɕ; palatalized consonants are merged with their "
                "plain partners, so bl stands for bl and blʲ.",
    },
    "Japanese": {"note": "The source writes palatalized consonants as consonant + j."},
}
GRID_CLASS_ORDER = ("stop", "fricative", "nasal", "liquid", "glide")


def onset_grids(profiles: list[LectProfile]) -> list[dict]:
    grids = []
    for name, citation in GRID_LECTS.items():
        lect = next(p for p in profiles if p.lect.name == name).lect
        if not lect.source.startswith(citation.split()[0]):
            raise ValueError(f"{name}: the entry's source is {lect.source}, not {citation}")
        fixes = GRID_FIXES[name]

        def shown(segment: str) -> str:
            segment = fixes.get("rename", {}).get(segment, segment)
            return segment.replace("ʲ", "") if fixes.get("merge_palatalized") else segment

        profile = next(p for p in profiles if p.lect is lect)
        onsets = {(shown(c[0]), shown(c[1])) for c in profile.onset_clusters if len(c) == 2}
        onsets |= {(shown(a), shown(b)) for a, b in fixes.get("add", [])}
        order = list(dict.fromkeys(shown(p) for p in lect.phoneme_order))

        def key(segment: str) -> tuple[int, int, str]:
            cls = segment_class(segment)
            if cls not in GRID_CLASS_ORDER:
                raise ValueError(f"{name}: onset segment {segment} is a {cls}")
            return GRID_CLASS_ORDER.index(cls), order.index(segment) if segment in order else len(order), segment

        firsts = sorted({a for a, _ in onsets}, key=key)
        seconds = sorted({b for _, b in onsets}, key=key)
        grids.append({
            "lect": name, "source": citation, "note": fixes["note"],
            "first": firsts, "second": seconds,
            "classes": {segment: segment_class(segment) for segment in sorted(set(firsts) | set(seconds), key=key)},
            "onsets": sorted(onsets, key=lambda pair: (key(pair[0]), key(pair[1]))),
        })
    return grids


# ---------------------------------------------------------------- Lexibank

@dataclass
class WordlistLanguage:
    variety: str
    name: str
    dataset: str
    unit: str
    family: str
    macroarea: str
    latitude: Optional[float]
    longitude: Optional[float]
    concepts: int
    words: set[str] = field(default_factory=set)
    word_count: int = 0
    unknown_words: int = 0
    vowelless_words: int = 0
    final_consonant_words: int = 0
    final_obstruent_or_nasal_words: int = 0
    initial: Counter = field(default_factory=Counter)  # cluster (tuple of segments) -> words
    final: Counter = field(default_factory=Counter)
    final_single: Counter = field(default_factory=Counter)  # last consonant root -> words
    medial_cluster_words: int = 0
    initial_run: Counter = field(default_factory=Counter)  # consonants before the first vowel -> words
    final_run: Counter = field(default_factory=Counter)
    examples: dict = field(default_factory=dict)  # cluster tuple -> first word (sorted)
    roots: set[str] = field(default_factory=set)  # every segment root in the wordlist
    category: Optional[str] = None


def select_wordlists(rows: list[dict[str, str]], glottolog: Glottolog) -> tuple[dict[str, WordlistLanguage], Counter]:
    dropped = Counter()
    candidates: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in rows:
        if row["Dataset"] in LEXIBANK_EXCLUDED_DATASETS:
            dropped["licence"] += 1
            continue
        if row["Name"].startswith("Proto"):
            dropped["proto-language"] += 1
            continue
        unit = glottolog.unit(row["Glottocode"])
        if unit is None:
            dropped["Glottocode not in Glottolog 5.3"] += 1
            continue
        if int(row["FormsWithSounds"]) < LEXIBANK_MIN_FORMS:
            dropped[f"fewer than {LEXIBANK_MIN_FORMS} segmented forms"] += 1
            continue
        candidates[unit].append(row)
    chosen = {}
    for unit, members in candidates.items():
        best = min(members, key=lambda r: (-int(r["Concepts"]), -int(r["FormsWithSounds"]), r["ID"]))
        lat = float(best["Latitude"]) if best["Latitude"] else None
        lon = float(best["Longitude"]) if best["Longitude"] else None
        chosen[best["ID"]] = WordlistLanguage(best["ID"], best["Name"], best["Dataset"], unit, glottolog.family(unit),
                                              glottolog.macroarea(unit), lat, lon, int(best["Concepts"]))
    return chosen, dropped


def read_wordlists(path: Path, chosen: dict[str, WordlistLanguage]) -> Counter:
    tokens_dropped = Counter()
    with zipfile.ZipFile(path) as archive, archive.open("forms.csv") as raw:
        for row in csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8", newline="")):
            lang = chosen.get(row["Language_ID"])
            if lang is None:
                continue
            kept = []
            for token in row["Segments"].split():
                if token == "+":
                    continue
                token = nfd(token)
                cls = segment_class(token)
                if cls == "tone":
                    tokens_dropped["tone marks"] += 1
                    continue
                if token in ("∼", "Ø"):
                    tokens_dropped[f"the symbol {token}"] += 1
                    continue
                kept.append(token)
            if kept:
                lang.words.add(" ".join(kept))
    return tokens_dropped


def analyse_wordlist(lang: WordlistLanguage) -> None:
    for word in sorted(lang.words):
        segs = word.split()
        classes = [segment_class(s) for s in segs]
        if "unknown" in classes:
            lang.unknown_words += 1
            continue
        vowels = [i for i, c in enumerate(classes) if c == "vowel"]
        if not vowels:
            lang.vowelless_words += 1
            continue
        lang.word_count += 1
        lang.roots.update(root(seg) for seg in segs)
        first, last = vowels[0], vowels[-1]
        onset = tuple(segs[:first])
        coda = tuple(segs[last + 1:])
        lang.initial_run[len(onset)] += 1
        lang.final_run[len(coda)] += 1
        if len(onset) >= 2:
            lang.initial[onset] += 1
            lang.examples.setdefault(("initial", onset), word)
        if coda:
            lang.final_consonant_words += 1
            if classes[-1] in ("stop", "fricative", "nasal"):
                lang.final_obstruent_or_nasal_words += 1
            lang.final_single[root(coda[-1])] += 1
            if len(coda) >= 2:
                lang.final[coda] += 1
                lang.examples.setdefault(("final", coda), word)
        run = 0
        medial = False
        for c in classes[first:last + 1]:
            if c == "vowel":
                if run >= 2:
                    medial = True
                run = 0
            else:
                run += 1
        if medial:
            lang.medial_cluster_words += 1
    max_onset = max(longest_edge(lang, "initial"), 1)
    max_coda = longest_edge(lang, "final") if frequent(lang.final_consonant_words, lang.word_count) else 0
    classes = [[segment_class(s) for s in c] for c in attested(lang.initial)]
    category = twelve_a_category(max_onset, max_coda, classes)
    if category == "1" and frequent(lang.medial_cluster_words, lang.word_count):
        category = "2"
    lang.category = category


def frequent(n: int, total: int) -> bool:
    """A trait of a whole wordlist (final consonants, medial clusters) counts when 2+ words and 2% of them show it."""
    return n >= ATTESTED_WORDS and n >= NEAR_ZERO_FINAL * total


def longest_edge(lang: WordlistLanguage, edge: str) -> int:
    """Longest word-initial or word-final consonant sequence: a cluster counts when 2+ words have that cluster, a
    single consonant when 2+ words begin (end) with a consonant."""
    clusters = lang.initial if edge == "initial" else lang.final
    runs = lang.initial_run if edge == "initial" else lang.final_run
    longest = max_attested(clusters)
    if longest:
        return longest
    return 1 if sum(n for length, n in runs.items() if length >= 1) >= ATTESTED_WORDS else 0


def common_fall(classes: list[str], sibilants: list[bool], coda: bool) -> bool:
    """The two commonest kinds of falling cluster: s + stop or nasal + obstruent onsets; stop + s codas."""
    if coda:
        return sibilants[-1] and classes[-2] == "stop"
    return (sibilants[0] and classes[1] == "stop") or (classes[0] == "nasal" and classes[1] in ("stop", "fricative"))


def attested(counter: Counter) -> list[tuple[str, ...]]:
    return sorted(c for c, n in counter.items() if n >= ATTESTED_WORDS)


def max_attested(counter: Counter) -> int:
    return max((len(c) for c in attested(counter)), default=0)


def lexibank_section(report: Report, data_dir: Path, glottolog: Glottolog, wals: list[WalsLanguage],
                     profiles: list[LectProfile]) -> list[WordlistLanguage]:
    report.add("## 5. Lexibank 2: consonants at the edges of words", "")
    rows = load_csv(data_dir / "lexibank" / "languages.csv")
    chosen, dropped = select_wordlists(rows, glottolog)
    tokens_dropped = read_wordlists(data_dir / "lexibank" / "forms.csv.zip", chosen)
    langs = sorted(chosen.values(), key=lambda lang: lang.unit)
    for lang in langs:
        analyse_wordlist(lang)
    datasets = Counter(lang.dataset for lang in langs)
    report.add(f"{len(rows)} varieties in {len({r['Dataset'] for r in rows})} datasets. Left out: "
               + "; ".join(f"{reason} {n}" for reason, n in sorted(dropped.items()))
               + ". Datasets left out for their licence: "
               + ", ".join(f"{name} ({lic})" for name, lic in sorted(LEXIBANK_EXCLUDED_DATASETS.items())) + ".", "")
    report.add(f"One wordlist per Glottolog language (the one with the most concepts, then the most segmented "
               f"forms): {len(langs)} languages from {len(datasets)} datasets, {len({l.family for l in langs})} "
               f"families. Largest contributors: "
               + ", ".join(f"{name} {n}" for name, n in sorted(datasets.items(), key=lambda kv: (-kv[1], kv[0]))[:8])
               + ".", "")
    words = sorted(lang.word_count for lang in langs)
    q1, q2, q3 = quartiles(words)
    report.add(f"Distinct words per language (segment strings; tone marks and morpheme boundaries removed): median "
               f"{num(q2)} (quartiles {num(q1)}–{num(q3)}, range {words[0]}–{words[-1]}). Words left out: "
               f"{sum(l.unknown_words for l in langs)} with a segment the classifier does not know, "
               f"{sum(l.vowelless_words for l in langs)} without a vowel or syllabic consonant. Tokens dropped: "
               + ", ".join(f"{k} {n}" for k, n in sorted(tokens_dropped.items())) + ".", "")
    areas = Counter(lang.macroarea for lang in langs)
    report.add("Languages by macroarea: " + ", ".join(f"{a} {areas[a]}" for a in MACROAREAS) + ".", "")
    report.add(f"A cluster or a final consonant counts for a language when at least {ATTESTED_WORDS} of its words "
               "show it; one word can be a loan, a compound or a transcription slip.", "")

    family = lambda lang: lang.family  # noqa: E731
    share_final = lambda lang: lang.final_consonant_words / lang.word_count  # noqa: E731
    report.add("### 5.1 Words that end in a consonant", "")
    bands = [("none", lambda s: s == 0), ("under 2%", lambda s: 0 < s < 0.02), ("2–10%", lambda s: 0.02 <= s < 0.10),
             ("10–30%", lambda s: 0.10 <= s < 0.30), ("30–50%", lambda s: 0.30 <= s < 0.50),
             ("50–70%", lambda s: 0.50 <= s < 0.70), ("70% or more", lambda s: s >= 0.70)]
    rows = []
    for label, test in bands:
        n = sum(1 for lang in langs if test(share_final(lang)))
        rows.append([label, n, pct(n, len(langs)), pct(family_mean(langs, family, lambda l, t=test: t(share_final(l))), 1)])
    report.table(["Share of a language's words ending in a consonant", "Languages", "Share", "Family mean"], rows)
    shares = sorted(share_final(lang) for lang in langs)
    q1, q2, q3 = quartiles(shares)
    report.add(f"Median share of consonant-final words: {pct(q2, 1)} (quartiles {pct(q1, 1)}–{pct(q3, 1)}). Counting "
               "only stops, fricatives and nasals as final consonants (no liquids or glides), the median is "
               f"{pct(statistics.median(lang.final_obstruent_or_nasal_words / lang.word_count for lang in langs), 1)}.",
               "")
    rows = []
    for area in MACROAREAS:
        members = [lang for lang in langs if lang.macroarea == area]
        near_zero = sum(1 for lang in members if share_final(lang) < NEAR_ZERO_FINAL)
        clusters = sum(1 for lang in members if max_attested(lang.initial) >= 2)
        rows.append([area, len(members), pct(statistics.median(share_final(l) for l in members), 1),
                     pct(near_zero, len(members)), pct(clusters, len(members))])
    report.table(["Macroarea", "Languages", "Median consonant-final words", "Under 2% consonant-final",
                  "Word-initial clusters attested"], rows)

    report.add("### 5.2 Longest clusters at the edges", "")
    rows = []
    longest = {edge: Counter(longest_edge(lang, edge) for lang in langs) for edge in ("initial", "final")}
    for length in range(0, max(max(c) for c in longest.values()) + 1):
        rows.append([length] + [f"{longest[edge][length]} ({pct(longest[edge][length], len(langs))})"
                                for edge in ("initial", "final")])
    report.table(["Longest (consonants; a cluster in 2+ words)", "Word-initial", "Word-final"], rows)
    report.add("Longest word-initial and word-final clusters in the sample (one word is enough here; check before "
               "quoting):", "")
    for position, attr in (("initial", "initial"), ("final", "final")):
        items = []
        for lang in langs:
            for cluster, n in getattr(lang, attr).items():
                items.append((len(cluster), n, lang.name, lang.unit, cluster, lang.examples[(position, cluster)]))
        items.sort(key=lambda t: (-t[0], -t[1], t[2], t[4]))
        for length, n, name, unit, cluster, word in items[:12]:
            report.add(f"- {position} {length}: {name} ({glottolog.name(unit)}): /{word.replace(' ', '')}/, "
                       f"cluster {''.join(cluster)} in {n} word{'s' if n > 1 else ''}")
        report.add("")

    report.add("### 5.3 Commonest clusters and final consonants", "")
    for attr, label in (("initial", "word-initial"), ("final", "word-final")):
        for size in (2, 3):
            counts = Counter()
            for lang in langs:
                for key in {cluster_key(c) for c in attested(getattr(lang, attr)) if len(c) == size}:
                    counts[key] += 1
            report.add(f"{size}-consonant {label} clusters (languages where 2+ words show it, of {len(langs)}):", "")
            report.table(["Cluster", "Languages", "Share"],
                         [[k, n, pct(n, len(langs))] for k, n in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:20]])
    report.add("Spelling-like transcriptions: wordlists taken from sources that write ŋ as ng or ɲ as ny/nj give "
               "clusters that are single sounds.", "")
    rows = []
    for edge, cluster, sound in (("initial", ("n", "ɡ"), "ŋ"), ("final", ("n", "ɡ"), "ŋ"), ("initial", ("n", "j"), "ɲ"),
                                 ("final", ("n", "j"), "ɲ")):
        holders = [lang for lang in langs
                   if any(tuple(root(x) for x in c) == cluster for c in attested(getattr(lang, edge)))]
        without = sum(1 for lang in holders if sound not in lang.roots)
        rows.append([f"{edge} {''.join(cluster)}", len(holders), f"{without} ({pct(without, len(holders))})", sound])
    report.table(["Cluster", "Languages with it", "Of those, never using the single sound", "Single sound"], rows)
    with_final = [lang for lang in langs if sum(lang.final_single.values()) >= ATTESTED_WORDS]
    counts = Counter()
    for lang in with_final:
        for key, n in lang.final_single.items():
            if n >= ATTESTED_WORDS:
                counts[key] += 1
    report.add(f"Final consonants (last segment of the word, any form), share of the {len(with_final)} languages with "
               "consonant-final words:", "")
    report.table(["Consonant", "Languages", "Share"],
                 [[k, n, pct(n, len(with_final))] for k, n in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:25]])
    class_counts = Counter()
    for lang in with_final:
        for cls in {segment_class(k) for k, n in lang.final_single.items() if n >= ATTESTED_WORDS}:
            class_counts[cls] += 1
    report.add("By class: " + ", ".join(f"{cls} {pct(class_counts[cls], len(with_final))}" for cls in CONSONANT_CLASSES)
               + " of those languages have 2+ words ending in a consonant of the class.", "")

    report.add("### 5.4 Sonority at the edges", "")
    for scale_name, scale in SCALES.items():
        rows = []
        for attr, label, coda in (("initial", "Word-initial", False), ("final", "Word-final", True)):
            per_lang = []
            fall_langs = 0
            for lang in langs:
                statuses = Counter(sonority_profile([segment_class(s) for s in c], scale, coda)
                                   for c in attested(getattr(lang, attr)))
                known = sum(statuses.values())
                if not known:
                    continue
                per_lang.append({k: statuses[k] / known for k in ("rise", "plateau", "fall")})
                if statuses["fall"]:
                    fall_langs += 1
            mean = {k: sum(d[k] for d in per_lang) / len(per_lang) for k in ("rise", "plateau", "fall")}
            rows.append([label, len(per_lang), pct(mean["rise"], 1), pct(mean["plateau"], 1), pct(mean["fall"], 1),
                         f"{fall_langs} ({pct(fall_langs, len(per_lang))})"])
        report.add(f"{scale_name} scale (each language counts once):", "")
        report.table(["Clusters", "Languages with clusters", "Rise", "Plateau", "Fall", "Languages with any fall"],
                     rows)
    for attr, label, coda in (("initial", "word-initial", False), ("final", "word-final", True)):
        pattern_counts = Counter()
        cluster_counts = Counter()
        holders = 0
        for lang in langs:
            falls = [c for c in attested(getattr(lang, attr))
                     if sonority_profile([segment_class(s) for s in c], FINE, coda) == "fall"]
            if not falls:
                continue
            holders += 1
            for key in {class_pattern([segment_class(s) for s in c], [is_sibilant(s) for s in c]) for c in falls}:
                pattern_counts[key] += 1
            for key in {cluster_key(c) for c in falls}:
                cluster_counts[key] += 1
        explained = 0
        for lang in langs:
            falls = [c for c in attested(getattr(lang, attr))
                     if sonority_profile([segment_class(s) for s in c], FINE, coda) == "fall"]
            if falls and all(common_fall([segment_class(s) for s in c], [is_sibilant(s) for s in c], coda)
                             for c in falls):
                explained += 1
        what = ("stop + sibilant at the end" if coda else "a nasal before an obstruent, or sibilant + stop, at the start")
        report.add(f"Falling {label} clusters on the fine scale ({holders} languages with any; in {explained} of them "
                   f"({pct(explained, holders)}) every fall has {what}), by pattern and the commonest clusters:", "")
        report.table(["Pattern", "Languages"],
                     [[k, n] for k, n in sorted(pattern_counts.items(), key=lambda kv: (-kv[1], kv[0]))[:10]])
        report.table(["Cluster", "Languages"],
                     [[k, n] for k, n in sorted(cluster_counts.items(), key=lambda kv: (-kv[1], kv[0]))[:15]])

    report.add("### 5.5 Rebuilt WALS 12A categories against WALS", "")
    cats = Counter(lang.category for lang in langs)
    report.add("Categories rebuilt from the wordlists (initial clusters, final consonants and clusters, and medial "
               "clusters, each in 2+ words): "
               + ", ".join(f"{WALS_12A_NAMES[v]} {cats[v]} ({pct(cats[v], len(langs))})" for v in WALS_12A_NAMES)
               + "; family mean "
               + ", ".join(pct(family_mean(langs, family, lambda l, v=v: l.category == v), 1) for v in WALS_12A_NAMES)
               + ".", "")
    wals_by_unit = {}
    for w in wals:
        if w.unit:
            wals_by_unit.setdefault(w.unit, w)
    pairs = [(wals_by_unit[lang.unit].value, lang.category) for lang in langs if lang.unit in wals_by_unit]
    agree = sum(1 for a, b in pairs if a == b)
    report.add(f"Shared languages: {len(pairs)}; same category in {agree} ({pct(agree, len(pairs))}).", "")
    report.table(["WALS \\ wordlists"] + list(WALS_12A_NAMES.values()),
                 [[WALS_12A_NAMES[a]] + [sum(1 for x, y in pairs if x == a and y == b) for b in WALS_12A_NAMES]
                  for a in WALS_12A_NAMES])
    feature = {}
    for row in load_csv(data_dir / "lexibank" / "phonology-values.csv"):
        if row["Parameter_ID"] == "SyllableStructure" and row["Language_ID"] in chosen:
            feature[row["Language_ID"]] = row["Value"]
    pairs = [(wals_by_unit[lang.unit].value, feature[lang.variety]) for lang in langs
             if lang.unit in wals_by_unit and lang.variety in feature]
    agree = sum(1 for a, b in pairs if a == b)
    report.add(f"Lexibank's own SyllableStructure feature (computed by its authors from the same wordlists) against "
               f"WALS on {len(pairs)} shared languages: same category in {agree} ({pct(agree, len(pairs))}).", "")
    report.table(["WALS \\ Lexibank feature"] + list(WALS_12A_NAMES.values()),
                 [[WALS_12A_NAMES[a]] + [sum(1 for x, y in pairs if x == a and y == b) for b in WALS_12A_NAMES]
                  for a in WALS_12A_NAMES])

    report.add("### 5.6 Wordlists against Phonotacticon", "")
    by_unit = {lang.unit: lang for lang in langs}
    shared = []
    seen = set()
    for p in profiles:
        if p.category is not None and p.lect.unit in by_unit and p.lect.unit not in seen:
            seen.add(p.lect.unit)
            shared.append((p, by_unit[p.lect.unit]))
    coda_agree = sum(1 for p, lang in shared if p.no_coda == (share_final(lang) < NEAR_ZERO_FINAL))
    onset_agree = sum(1 for p, lang in shared if (p.max_onset >= 2) == (max_attested(lang.initial) >= 2))
    longer = sum(1 for p, lang in shared if max_attested(lang.initial) > p.max_onset)
    shorter = sum(1 for p, lang in shared if 2 <= max_attested(lang.initial) < p.max_onset
                  or (max_attested(lang.initial) == 0 and p.max_onset >= 2))
    report.add(f"Languages in both: {len(shared)}. \"No codas\" in Phonotacticon against under 2% consonant-final words: "
               f"same answer in {coda_agree} ({pct(coda_agree, len(shared))}). Onset clusters allowed against "
               f"word-initial clusters in 2+ words: same answer in {onset_agree} ({pct(onset_agree, len(shared))}). "
               f"The wordlist's longest initial cluster exceeds Phonotacticon's longest onset in {longer} languages and "
               f"falls short of it in {shorter}.", "")
    return langs


# ---------------------------------------------------------------- map data

def map_data(wals: list[WalsLanguage], profiles: list[LectProfile], langs: list[WordlistLanguage]) -> dict:
    return {
        "source": "WALS Online v2020.6 feature 12A (Maddieson 2013), CC BY 4.0; Phonotacticon 1.0 (Joo & Hsu 2024), "
                  "CC BY 4.0; Lexibank 2 v2.2 (Blum et al. 2026), CC BY 4.0 datasets only. Derived counts.",
        "wals12a": {"fields": ["name", "lat", "lon", "category"],
                    "categories": WALS_12A_NAMES,
                    "rows": [[w.name, round(w.latitude, 2), round(w.longitude, 2), int(w.value)] for w in wals]},
        "phonotacticon": {"fields": ["name", "lat", "lon", "longest_onset", "longest_coda"],
                          "rows": [[p.lect.name, round(p.lect.latitude, 2), round(p.lect.longitude, 2), p.max_onset,
                                    p.max_coda] for p in profiles
                                   if p.max_onset is not None or p.max_coda is not None]},
        "lexibank": {"fields": ["name", "lat", "lon", "consonant_final_percent"],
                     "rows": [[lang.name, round(lang.latitude, 2), round(lang.longitude, 2),
                               round(100 * lang.final_consonant_words / lang.word_count)]
                              for lang in langs if lang.latitude is not None and lang.longitude is not None]},
        "onset_grids": onset_grids(profiles),
    }


# ---------------------------------------------------------------- main

def main() -> None:
    if len(sys.argv) not in (3, 4):
        sys.exit(__doc__)
    data_dir = Path(sys.argv[1])
    out_md = Path(sys.argv[2])
    out_json = Path(sys.argv[3]) if len(sys.argv) == 4 else None
    inputs = ["phoible/phoible.csv", "glottolog/languages.csv", "wals/values.csv", "wals/languages.csv",
              "wals/codes.csv", "phonotacticon/Phonotacticon1_0.csv", "phonotacticon/sequences.csv",
              "phonotacticon/languages.csv",
              "lexibank/forms.csv.zip", "lexibank/languages.csv", "lexibank/phonology-values.csv"]

    glottolog = Glottolog(load_csv(data_dir / "glottolog" / "languages.csv"))
    wals, consonant_bands = load_wals(data_dir / "wals", glottolog)
    drawn = drawn_inventories(glottolog, load_phoible_consonants(data_dir / "phoible" / "phoible.csv"))
    lects = load_phonotacticon(data_dir / "phonotacticon" / "Phonotacticon1_0.csv", glottolog)
    cldf_rows = load_csv(data_dir / "phonotacticon" / "sequences.csv")
    cldf_names = {row["ID"]: row["Name"] for row in load_csv(data_dir / "phonotacticon" / "languages.csv")}

    report = Report()
    report.add("# Syllable structure and consonant clusters: counts", "",
               "Generated by `syllable_counts.py`, whose docstrings describe the method; do not edit by hand.", "")
    report.add("## 1. Inputs", "")
    report.table(["File", "SHA-256"], [[name, f"`{sha256_file(data_dir / name)}`"] for name in inputs])

    wals_section(report, wals)
    consonant_section(report, wals, consonant_bands, drawn, glottolog)
    profiles = phonotacticon_section(report, lects, cldf_rows, cldf_names, wals)
    langs = lexibank_section(report, data_dir, glottolog, wals, profiles)

    report.add("## 6. Map data", "")
    if out_json is not None:
        payload = json.dumps(map_data(wals, profiles, langs), ensure_ascii=False, separators=(",", ":"),
                             sort_keys=True).encode("utf-8")
        payload += b"\n"
        out_json.write_bytes(payload)
        report.add(f"`{out_json.name}`: {len(payload)} bytes, SHA-256 `{hashlib.sha256(payload).hexdigest()}`. "
                   "Points for three world maps: WALS 12A category, Phonotacticon longest onset and coda, Lexibank "
                   "share of consonant-final words.", "")
    else:
        report.add("Not written in this run (no third argument).", "")
    out_md.write_text(report.text(), encoding="utf-8")


if __name__ == "__main__":
    main()
