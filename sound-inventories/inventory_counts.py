#!/usr/bin/env python3
"""Count sounds and sound inventories in PHOIBLE and compare the counts with WALS and published figures.

Usage:
    python3 -I inventory_counts.py <phoible.csv> <glottolog-languages.csv> <wals-dir> <out_md> [<out_json>]

Inputs (fetch.sh downloads them and checks their SHA-256):
    phoible.csv     github.com/phoible/dev data/phoible.csv, commit 614c823 (PHOIBLE 2.0 with fixes to 2026-09-08).
    languages.csv   github.com/glottolog/glottolog-cldf cldf/languages.csv, tag v5.3 (Glottolog 5.3).
    wals-dir        github.com/cldf-datasets/wals cldf/{values,languages,codes}.csv, v2020.6.
<out_json>, if given, receives the data of the inventory checker (counts.md §8 lists the same data and its size
either way). Standard library only. A rerun on the same inputs writes the same files byte for byte.

Units of counting:
    inventory  one PHOIBLE inventory (one description of one lect); 3,020 in all.
    language   one inventory per Glottolog language: dialect Glottocodes are merged into their language, and of the
               inventories of a language the one with the lowest SHA-256 of "<glottocode>:<InventoryID>" is kept.
               This is a fixed pseudo-random draw, the deterministic form of the random sampling the PHOIBLE FAQ
               recommends, and it favours no source.
    family     Glottolog top-level family; isolates and members of Glottolog's non-genealogical groups (Bookkeeping,
               Unclassifiable, Pidgin, Speech register...) count as families of one. A "family mean" averages the
               share within each family, so every family weighs the same.

Symbols (sound_key, root_key and vowel_quality below):
    - Unicode NFD; tie bars dropped (PHOIBLE writes none); PHOIBLE's "n̪|n" (dental or alveolar) read as n.
    - Phonemes PHOIBLE flags as marginal (loans, doubtful) are left out. PHOIBLE gives NA in that column for sources
      that never listed marginal phonemes, so dropping the flagged ones puts every source on the same footing.
    - Inventory sizes count PHOIBLE's segments as listed. "Has sound X" uses a sound key that merges place
      details (dental, apical, laminal, advanced, retracted: t̪ = t, t̠ʃ = tʃ) and, for vowels, quality details
      (lowered, raised, centralized, ATR, more or less rounded: e̞ = e, ä = a). "X in any form" (the root) also
      drops length, aspiration, ejection, secondary articulation, breathy or creaky voice and nasalization, so kʰ,
      kʼ, kʷ, kː count as k, and ĩ, iː as i. Voicelessness marks stay (b̥ is not b).
    - Vowel qualities count monophthongs after dropping length, nasalization and phonation, keeping quality details,
      so a language with e and e̞ keeps both.
"""
import csv
import gzip
import hashlib
import json
import statistics
import sys
import unicodedata
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Optional

# ---------------------------------------------------------------- symbols

TIE_BARS = {"͡", "͜"}
CONSONANT_PLACE_DETAIL = {"̪", "̺", "̻", "̟", "̠"}
VOWEL_QUALITY_DETAIL = {"̞", "̝", "̟", "̠", "̈", "̽", "̹", "̜", "̘",
                        "̙"}
LENGTH = {"ː", "ˑ", "̆"}
NASALIZED = "̃"
PHONATION = {"̤", "̰"}  # breathy, creaky
VOICELESS_MARKS = {"̥", "̊"}
SECONDARY_MODIFIERS = {"ʰ", "ʱ", "ʼ", "ʷ", "ʲ", "ᶣ", "ˠ", "ˤ", "ˀ", "͈", "͉", "̩", "̯", "ⁿ", "ˡ",
                       "ᵊ", "ᴱ", "˞", "̚"}
EJECTIVE = "ʼ"
ASPIRATED = "ʰ"
GLOTTALIZED = "ˀ"
FORTIS = "͈"
CREAKY = "̰"
NON_SYLLABIC = "̯"
RAISED = "̝"
LOWERED = "̞"
FRICTIONALIZED = "͓"

CLICK_LETTERS = set("ʘǀǁǃǂ‼")
VOWEL_LETTERS = set("iyɨʉɯuɪʏʊeøɘɵɤoəɛœɜɞʌɔæɐaɶɑɒɚ")
FRONT_ROUNDED_HIGH = {"y", "ʏ"}
FRONT_ROUNDED_MID = {"ø", "œ", "ɶ"}
CENTRAL_VOWELS = set("ɨʉəɘɵɜɞɐ")
RETROFLEX = set("ʈɖɳʂʐɭɻɽᶑ")
UVULAR_STOPS = set("qɢʛ")
UVULAR_CONTINUANTS = set("χʁɴʀ")
PHARYNGEAL = set("ħʕʡʜʢ")
IMPLOSIVE = set("ɓɗʄɠʛᶑ")
NASAL_LETTERS = set("mɱnɳɲŋɴȵN")
LATERAL_LETTERS = set("lɭʎʟɫɬɮȴɺ")
LATERAL_OBSTRUENT_LETTERS = set("ɬɮ")
RHOTIC_LETTERS = set("rɾɹɻɽʀRɺᴅ")  # R, ᴅ: UPSID rhotic and coronal tap of unspecified type
GLIDE_LETTERS = set("jwʋɰɥʍ")
SONORANT_LETTERS = NASAL_LETTERS | (LATERAL_LETTERS - LATERAL_OBSTRUENT_LETTERS) | RHOTIC_LETTERS | GLIDE_LETTERS
FRICATIVE_LETTERS = set("ɸβfvθðszʃʒʂʐɕʑçʝxɣχʁħʕɬɮʆʓɧʜʢ")  # h and ɦ are not fricatives here, as in WALS 18A
PLOSIVE_LETTERS = set("pbtdʈɖcɟkɡqɢʔ")
VOICED_OBSTRUENT_LETTERS = set("bdɖɟɡɢβvðzʒʐʑʝɣʁʕɮɦʓ")
BILABIAL_LETTERS = set("pbmɸβʙɓʘ")
STOP_VOICING_PAIRS = [("p", "b"), ("t", "d"), ("ʈ", "ɖ"), ("c", "ɟ"), ("k", "ɡ"), ("q", "ɢ")]
FRICATIVE_VOICING_PAIRS = [("ɸ", "β"), ("f", "v"), ("θ", "ð"), ("s", "z"), ("ʃ", "ʒ"), ("ʂ", "ʐ"), ("ɕ", "ʑ"),
                           ("ç", "ʝ"), ("x", "ɣ"), ("χ", "ʁ"), ("ħ", "ʕ"), ("ɬ", "ɮ")]
TONE_SOURCES = {"spa", "aa", "ph", "ra"}  # sources that list tones; upsid, saphon, ea and er list none
TONE_LETTERS = set("˥˦˧˨˩")
# Glottolog top-level groups that are not genealogical families: each member counts as a family of its own.
NON_GENEALOGICAL = {"book1242", "uncl1493", "pidg1258", "spee1234", "mixe1287", "arti1236", "sign1238", "unat1236"}
MACROAREAS = ["Africa", "Eurasia", "Papunesia", "Australia", "North America", "South America"]


def drop(text: str, chars) -> str:
    return "".join(ch for ch in text if ch not in chars)


def normalize_symbol(phoneme: str) -> str:
    """NFD, PHOIBLE's dental-or-alveolar 'n̪|n' read as its plain alternative, tie bars dropped."""
    text = unicodedata.normalize("NFD", phoneme).replace("ç", "ç")
    if "|" in text:
        alternatives = text.split("|")
        if len({drop(alt, CONSONANT_PLACE_DETAIL) for alt in alternatives}) != 1:
            raise ValueError(f"alternatives differ in more than place detail: {phoneme!r}")
        text = alternatives[-1]
    return drop(text, TIE_BARS)


def sound_key(symbol: str, segment_class: str) -> str:
    if segment_class == "consonant":
        return drop(symbol, CONSONANT_PLACE_DETAIL)
    if segment_class == "vowel":
        return drop(symbol, VOWEL_QUALITY_DETAIL)
    return symbol


def root_key(key: str, segment_class: str) -> str:
    stripped = drop(key, LENGTH | {NASALIZED} | PHONATION | SECONDARY_MODIFIERS)
    return drop(stripped, VOICELESS_MARKS) if segment_class == "vowel" else stripped


def vowel_quality(symbol: str) -> str:
    return drop(symbol, LENGTH | {NASALIZED} | PHONATION | VOICELESS_MARKS | SECONDARY_MODIFIERS)


def letters(key: str) -> list[str]:
    return [ch for ch in key if ch in CLICK_LETTERS or unicodedata.category(ch) in ("Ll", "Lu", "Lo")]


def is_monophthong(symbol: str) -> bool:
    return sum(ch in VOWEL_LETTERS for ch in symbol) == 1 and NON_SYLLABIC not in symbol


def display(key: str) -> str:
    return unicodedata.normalize("NFC", key)


# ---------------------------------------------------------------- consonant classes (on sound keys)

def is_click(key: str) -> bool:
    return any(ch in CLICK_LETTERS for ch in key)


def is_voiced_obstruent(key: str) -> bool:
    found = letters(key)
    return bool(found) and found[-1] in VOICED_OBSTRUENT_LETTERS and not VOICELESS_MARKS & set(key)


def is_sonorant(key: str) -> bool:
    found = letters(key)
    return bool(found) and all(ch in SONORANT_LETTERS for ch in found)


def single_letter(key: str, allowed: set[str]) -> bool:
    found = letters(key)
    return len(found) == 1 and found[0] in allowed


def is_fricative(key: str) -> bool:
    return single_letter(key, FRICATIVE_LETTERS) and LOWERED not in key


def is_nasal(key: str) -> bool:
    return single_letter(key, NASAL_LETTERS)


def is_lateral(key: str) -> bool:
    return not is_click(key) and any(ch in LATERAL_LETTERS for ch in letters(key))


def is_lateral_obstruent(key: str) -> bool:
    found = letters(key)
    if is_click(key) or not any(ch in LATERAL_LETTERS for ch in found):
        return False
    return any(ch in LATERAL_OBSTRUENT_LETTERS for ch in found) or RAISED in key or FRICTIONALIZED in key


def is_rhotic(key: str) -> bool:
    return single_letter(key, RHOTIC_LETTERS)


def is_retroflex(key: str) -> bool:
    return not is_click(key) and any(ch in RETROFLEX for ch in letters(key))


def is_uvular_stop(key: str) -> bool:
    return not is_click(key) and any(ch in UVULAR_STOPS for ch in letters(key))


def is_uvular_continuant(key: str) -> bool:
    return not is_click(key) and not is_uvular_stop(key) and any(ch in UVULAR_CONTINUANTS for ch in letters(key))


def is_pharyngeal(key: str) -> bool:
    return any(ch in PHARYNGEAL for ch in letters(key))


def is_implosive(key: str) -> bool:
    return any(ch in IMPLOSIVE for ch in letters(key))


def is_ejective(key: str) -> bool:
    return EJECTIVE in key and not is_sonorant(key)


def is_labial_velar(key: str) -> bool:
    joined = "".join(letters(key))
    return not is_click(key) and any(pair in joined for pair in ("kp", "ɡb", "ŋm"))


def is_th_sound(key: str) -> bool:
    return single_letter(key, {"θ", "ð"}) or (single_letter(key, {"s", "z"}) and "͇" in key)


def is_voiced_plosive(key: str) -> bool:
    return single_letter(key, PLOSIVE_LETTERS) and is_voiced_obstruent(key)


# WALS 7A groups glottalized stops without larynx raising and Korean fortis stops with ejectives, and pre-glottalized
# voiced stops with implosives (chapter 7, section 1).
def wals_ejective_class(key: str) -> bool:
    if is_sonorant(key) or is_click(key):
        return False
    return EJECTIVE in key or ((GLOTTALIZED in key or FORTIS in key) and not is_voiced_obstruent(key))


def wals_implosive_class(key: str) -> bool:
    if is_implosive(key):
        return True
    return is_voiced_obstruent(key) and (GLOTTALIZED in key or CREAKY in key) and not is_click(key)


def wals_glottalized_resonant(key: str) -> bool:
    return is_sonorant(key) and any(mark in key for mark in (GLOTTALIZED, CREAKY, EJECTIVE))


# ---------------------------------------------------------------- data

@dataclass
class Inventory:
    id: int
    glottocode: str
    name: str
    source: str
    raw: dict[str, set[str]] = field(default_factory=lambda: defaultdict(set))  # class -> raw phonemes
    marginal_count: int = 0

    def finish(self) -> None:
        consonants = [normalize_symbol(p) for p in sorted(self.raw["consonant"])]
        vowels = [normalize_symbol(p) for p in sorted(self.raw["vowel"])]
        self.consonant_count = len(self.raw["consonant"])
        self.vowel_count = len(self.raw["vowel"])
        self.tone_count = len(self.raw["tone"])
        self.consonants_without_length = len({drop(c, LENGTH) for c in consonants})
        self.has_long_consonants = any(LENGTH & set(c) for c in consonants)
        monophthongs = [v for v in vowels if is_monophthong(v)]
        self.qualities = {vowel_quality(v) for v in monophthongs}
        self.oral_qualities = {vowel_quality(v) for v in monophthongs if NASALIZED not in v}
        self.nasal_qualities = {vowel_quality(v) for v in monophthongs if NASALIZED in v}
        tone_letters = [sum(ch in TONE_LETTERS for ch in t) for t in self.raw["tone"]]
        self.level_tones = sum(1 for n in tone_letters if n == 1)
        self.contour_tones = sum(1 for n in tone_letters if n > 1)
        self.vowel_set = frozenset(root_key(sound_key(v, "vowel"), "vowel") for v in monophthongs)
        self.has_nasal_vowels = any(NASALIZED in v for v in vowels)
        self.has_long_vowels = any(LENGTH & set(v) for v in vowels)
        self.has_diphthongs = any(not is_monophthong(v) for v in vowels)
        self.consonant_keys = {sound_key(c, "consonant") for c in consonants}
        self.vowel_keys = {sound_key(v, "vowel") for v in vowels}
        self.keys = self.consonant_keys | self.vowel_keys
        self.roots = {root_key(k, "consonant") for k in self.consonant_keys} | {root_key(k, "vowel")
                                                                                for k in self.vowel_keys}

    @property
    def size(self) -> int:
        return self.consonant_count + self.vowel_count + self.tone_count

    @property
    def quality_count(self) -> int:
        return len(self.qualities)


@dataclass
class Language:
    unit: str
    name: str
    family: str
    family_name: str
    macroarea: str
    inv: Inventory


def load_phoible(path: Path, include_marginal: bool) -> dict[int, Inventory]:
    inventories: dict[int, Inventory] = {}
    with path.open(encoding="utf-8") as source:
        for row in csv.DictReader(source):
            if row["Marginal"] not in ("TRUE", "FALSE", "NA"):
                raise ValueError(f"unexpected Marginal value {row['Marginal']!r}")
            if row["SegmentClass"] not in ("consonant", "vowel", "tone"):
                raise ValueError(f"unexpected SegmentClass {row['SegmentClass']!r}")
            inv_id = int(row["InventoryID"])
            inv = inventories.get(inv_id)
            if inv is None:
                inv = inventories[inv_id] = Inventory(inv_id, row["Glottocode"], row["LanguageName"], row["Source"])
            if row["Marginal"] == "TRUE":
                inv.marginal_count += 1
                if not include_marginal:
                    continue
            inv.raw[row["SegmentClass"]].add(row["Phoneme"])
    for inv in inventories.values():
        inv.finish()
    return inventories


def load_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8") as source:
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


def draw_key(unit: str, inv: Inventory) -> str:
    return hashlib.sha256(f"{unit}:{inv.id}".encode()).hexdigest()


def make_language(glottolog: Glottolog, unit: str, inv: Inventory) -> Language:
    family = glottolog.family(unit)
    return Language(unit, glottolog.name(unit), family, glottolog.name(family), glottolog.macroarea(unit), inv)


def group_by_unit(glottolog: Glottolog, inventories: dict[int, Inventory]) -> tuple[dict[str, list[Inventory]],
                                                                                    list[Inventory]]:
    units: dict[str, list[Inventory]] = defaultdict(list)
    unmatched = []
    for inv in sorted(inventories.values(), key=lambda i: i.id):
        unit = glottolog.unit(inv.glottocode)
        if unit is None:
            unmatched.append(inv)
        else:
            units[unit].append(inv)
    return units, unmatched


def select(glottolog: Glottolog, units: dict[str, list[Inventory]],
           choose: Callable[[str, list[Inventory]], Inventory]) -> list[Language]:
    return [make_language(glottolog, unit, choose(unit, units[unit])) for unit in sorted(units)]


def choose_drawn(unit: str, invs: list[Inventory]) -> Inventory:
    return min(invs, key=lambda inv: draw_key(unit, inv))


def choose_largest(unit: str, invs: list[Inventory]) -> Inventory:
    return min(invs, key=lambda inv: (-inv.size, draw_key(unit, inv)))


def choose_smallest(unit: str, invs: list[Inventory]) -> Inventory:
    return min(invs, key=lambda inv: (inv.size, draw_key(unit, inv)))


# ---------------------------------------------------------------- statistics helpers

def pct(n: float, total: float) -> str:
    return f"{100 * n / total:.1f}%" if total else "–"


def num(value: float) -> str:
    return str(int(value)) if float(value).is_integer() else f"{value:.1f}"


def quartiles(values: list[float]) -> tuple[float, float, float]:
    q1, q2, q3 = statistics.quantiles(values, n=4, method="inclusive")
    return q1, q2, q3


def family_mean(langs: list[Language], pred: Callable[[Language], bool]) -> float:
    by_family: dict[str, list[Language]] = defaultdict(list)
    for lang in langs:
        by_family[lang.family].append(lang)
    shares = [sum(1 for lang in members if pred(lang)) / len(members) for members in by_family.values()]
    return sum(shares) / len(shares)


def family_weighted_median(langs: list[Language], value: Callable[[Language], float]) -> float:
    sizes = Counter(lang.family for lang in langs)
    weighted = sorted((value(lang), 1 / sizes[lang.family]) for lang in langs)
    half = sum(w for _, w in weighted) / 2
    running = 0.0
    for v, w in weighted:
        running += w
        if running >= half - 1e-12:
            return v
    raise ValueError("empty sample")


def md_table(header: list[str], rows: list[list]) -> str:
    lines = ["| " + " | ".join(esc(h) for h in header) + " |", "| " + " | ".join("---" for _ in header) + " |"]
    lines += ["| " + " | ".join(esc(str(cell)) for cell in row) + " |" for row in rows]
    return "\n".join(lines)


def esc(text: str) -> str:
    return text.replace("|", "\\|")


def lang_label(lang: Language) -> str:
    return f"{lang.name} ({lang.inv.source.upper()} {lang.inv.id})"


def has_root(root: str) -> Callable[[Language], bool]:
    return lambda lang: root in lang.inv.roots


def has_key(pred: Callable[[str], bool]) -> Callable[[Language], bool]:
    return lambda lang: any(pred(k) for k in lang.inv.consonant_keys)


def has_series(letter: str, mark: str) -> Callable[[Language], bool]:
    return lambda lang: any(letters(k) == [letter] and mark in k for k in lang.inv.consonant_keys)


def has_vowel(roots: set[str]) -> Callable[[Language], bool]:
    return lambda lang: bool(lang.inv.vowel_set & roots)


def all_of(*preds: Callable[[Language], bool]) -> Callable[[Language], bool]:
    return lambda lang: all(p(lang) for p in preds)


def any_of(*preds: Callable[[Language], bool]) -> Callable[[Language], bool]:
    return lambda lang: any(p(lang) for p in preds)


def lacks(pred: Callable[[Language], bool]) -> Callable[[Language], bool]:
    return lambda lang: not pred(lang)


# ---------------------------------------------------------------- WALS features computed from an inventory

def wals_1a(inv: Inventory, count: Optional[int] = None) -> int:
    c = inv.consonant_count if count is None else count
    return 1 if c <= 14 else 2 if c <= 18 else 3 if c <= 25 else 4 if c <= 33 else 5


def wals_2a(inv: Inventory) -> int:
    q = inv.quality_count
    return 1 if q <= 4 else 2 if q <= 6 else 3


def wals_3a(inv: Inventory) -> Optional[int]:
    if inv.quality_count == 0:
        return None
    ratio = inv.consonant_count / inv.quality_count
    return 1 if ratio <= 2.0 else 2 if ratio < 2.75 else 3 if ratio < 4.5 else 4 if ratio < 6.5 else 5


def wals_4a(inv: Inventory) -> int:
    plosive = any(a in inv.roots and b in inv.roots for a, b in STOP_VOICING_PAIRS)
    fricative = any(a in inv.roots and b in inv.roots for a, b in FRICATIVE_VOICING_PAIRS)
    return 4 if plosive and fricative else 2 if plosive else 3 if fricative else 1


def wals_5a(inv: Inventory) -> int:
    present = {s for s in ("p", "t", "k", "b", "d", "ɡ") if s in inv.roots}
    if present == {"p", "t", "k", "b", "d", "ɡ"}:
        return 2
    if present == {"t", "k", "b", "d", "ɡ"}:
        return 3
    if present == {"p", "t", "k", "b", "d"}:
        return 4
    if present == {"t", "k", "b", "d"}:
        return 5
    return 1


def wals_6a(inv: Inventory) -> int:
    stops = any(is_uvular_stop(k) for k in inv.consonant_keys)
    continuants = any(is_uvular_continuant(k) for k in inv.consonant_keys)
    return 4 if stops and continuants else 2 if stops else 3 if continuants else 1


def wals_7a(inv: Inventory) -> int:
    ej = any(wals_ejective_class(k) for k in inv.consonant_keys)
    im = any(wals_implosive_class(k) for k in inv.consonant_keys)
    gr = any(wals_glottalized_resonant(k) for k in inv.consonant_keys)
    return {(False, False, False): 1, (True, False, False): 2, (False, True, False): 3, (False, False, True): 4,
            (True, True, False): 5, (True, False, True): 6, (False, True, True): 7, (True, True, True): 8}[(ej, im, gr)]


def wals_8a(inv: Inventory) -> int:
    lateral = any(is_lateral(k) for k in inv.consonant_keys)
    plain_l = "l" in inv.roots or "ɫ" in inv.roots
    obstruent = any(is_lateral_obstruent(k) for k in inv.consonant_keys)
    if not lateral:
        return 1
    if plain_l:
        return 4 if obstruent else 2
    return 5 if obstruent else 3


def wals_9a_presence(inv: Inventory) -> str:
    return "velar nasal" if "ŋ" in inv.roots else "no velar nasal"


def wals_10a(inv: Inventory) -> int:
    return 1 if inv.has_nasal_vowels else 2


def wals_11a(inv: Inventory) -> int:
    high = bool(inv.vowel_set & FRONT_ROUNDED_HIGH)
    mid = bool(inv.vowel_set & FRONT_ROUNDED_MID)
    return 2 if high and mid else 3 if high else 4 if mid else 1


def wals_13a(inv: Inventory) -> Optional[int]:
    """Simple = a two-way level contrast with at most its two contours (H, L, HL, LH); PHOIBLE lists contours as
    tone segments of their own."""
    if inv.source not in TONE_SOURCES:
        return None
    if inv.tone_count == 0:
        return 1
    return 2 if inv.level_tones <= 2 and inv.contour_tones <= 2 else 3


def wals_13a_by_total(inv: Inventory) -> Optional[int]:
    if inv.source not in TONE_SOURCES:
        return None
    return 1 if inv.tone_count == 0 else 2 if inv.tone_count <= 2 else 3


def wals_18a(inv: Inventory) -> Optional[int]:
    bilabial = any(set(letters(k)) & BILABIAL_LETTERS for k in inv.consonant_keys)
    fricative = any(is_fricative(k) for k in inv.consonant_keys)
    nasal = any(is_nasal(k) for k in inv.consonant_keys)
    return {(True, True, True): 1, (False, True, True): 2, (True, False, True): 3, (True, True, False): 4,
            (False, True, False): 5, (True, False, False): 6}.get((bilabial, fricative, nasal))


def wals_19a(inv: Inventory) -> Optional[int]:
    found = (any(is_click(k) for k in inv.consonant_keys), any(is_labial_velar(k) for k in inv.consonant_keys),
             any(is_pharyngeal(k) for k in inv.consonant_keys), any(is_th_sound(k) for k in inv.consonant_keys))
    return {(False, False, False, False): 1, (True, False, False, False): 2, (False, True, False, False): 3,
            (False, False, True, False): 4, (False, False, False, True): 5, (True, False, True, True): 6,
            (False, False, True, True): 7}.get(found)


WALS_FEATURES: list[tuple[str, Callable[[Inventory], Optional[int]], str]] = [
    ("1A", wals_1a, "consonants as listed; 6-14, 15-18, 19-25, 26-33, 34+"),
    ("2A", wals_2a, "vowel qualities; 2-4, 5-6, 7+"),
    ("3A", wals_3a, "consonants / vowel qualities; ≤2, <2.75, <4.5, <6.5, ≥6.5"),
    ("4A", wals_4a, "a voiced/voiceless pair at one place (p b, t d... ; f v, s z...), any form"),
    ("5A", wals_5a, "p t k b d ɡ in any form"),
    ("6A", wals_6a, "uvular stops (q ɢ, affricates, ejectives) and continuants (χ ʁ ɴ ʀ)"),
    ("7A", wals_7a, "ejectives (with voiceless glottalized and fortis stops), implosives (with glottalized voiced "
                    "stops), glottalized sonorants"),
    ("8A", wals_8a, "/l/ = l or ɫ in any voiced form; lateral obstruents ɬ ɮ and lateral affricates"),
    ("10A", wals_10a, "any nasalized vowel listed"),
    ("11A", wals_11a, "high y ʏ, mid ø œ ɶ"),
    ("13A", wals_13a, "no tone; simple = at most 2 level and 2 contour tones; complex = more; only sources that "
                      "list tones (SPA, AA, PH, RA)"),
    ("18A", wals_18a, "bilabials (p b m ɸ β ʙ ɓ), fricatives (h, ɦ excluded), nasals"),
    ("19A", wals_19a, "clicks, labial-velars, pharyngeals, θ ð"),
]


# ---------------------------------------------------------------- report

class Report:
    def __init__(self) -> None:
        self.lines: list[str] = []

    def w(self, text: str = "") -> None:
        self.lines.append(text)

    def text(self) -> str:
        return "\n".join(self.lines) + "\n"


def size_stats(values: list[int]) -> list[str]:
    q1, q2, q3 = quartiles(values)
    return [str(len(values)), num(statistics.mean(values)), num(q2), f"{num(q1)}–{num(q3)}", str(min(values)),
            str(max(values))]


def extremes(langs: list[Language], value: Callable[[Language], int], limit: int) -> tuple[str, str]:
    ordered = sorted(langs, key=lambda lang: (value(lang), lang.name, lang.unit))
    low = ", ".join(f"{lang_label(lang)} {value(lang)}" for lang in ordered[:limit])
    high = ", ".join(f"{lang_label(lang)} {value(lang)}" for lang in reversed(ordered[-limit:]))
    return low, high


def section_dataset(r: Report, invs: dict[int, Inventory], units: dict[str, list[Inventory]],
                    unmatched: list[Inventory], langs: list[Language], glottolog: Glottolog,
                    with_marginal: dict[int, Inventory]) -> None:
    r.w("## 1. Dataset and units")
    r.w()
    marginal_rows = sum(inv.marginal_count for inv in invs.values())
    marginal_invs = sum(1 for inv in invs.values() if inv.marginal_count)
    dialect_merged = sum(1 for unit, members in units.items()
                         if any(inv.glottocode != unit for inv in members))
    r.w(f"- Inventories: {len(invs)}; distinct Glottocodes: {len({inv.glottocode for inv in invs.values()})}. "
        f"Phonemes flagged marginal and left out: {marginal_rows} in {marginal_invs} inventories.")
    r.w(f"- Not in Glottolog 5.3, left out of the language and family views: "
        + ", ".join(f"{inv.name} ({inv.source.upper()} {inv.id}, Glottocode {inv.glottocode})" for inv in unmatched)
        + ".")
    r.w(f"- Languages (Glottolog language level; dialect Glottocodes merged into {dialect_merged} languages): "
        f"{len(langs)}. Languages with more than one inventory: {sum(1 for m in units.values() if len(m) > 1)}; "
        f"the most: " + ", ".join(f"{glottolog.name(u)} {len(m)}" for u, m in
                                  sorted(units.items(), key=lambda kv: (-len(kv[1]), kv[0]))[:5]) + ".")
    families = Counter(lang.family for lang in langs)
    r.w(f"- Families: {len(families)}, of which {sum(1 for n in families.values() if n == 1)} have a single language "
        "in the sample (isolates, small families, unclassified).")
    r.w()
    r.w("Inventories by source, all 3,020 inventories (PHOIBLE's Source column; GM and UZ are filed under PH in this "
        "commit):")
    r.w()
    by_source: dict[str, list[Inventory]] = defaultdict(list)
    for inv in invs.values():
        by_source[inv.source].append(inv)
    chosen = Counter(lang.inv.source for lang in langs)
    rows = []
    for source, members in sorted(by_source.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        rows.append([source.upper(), len(members), chosen[source],
                     num(statistics.median(m.consonant_count for m in members)),
                     num(statistics.median(m.consonants_without_length for m in members)),
                     num(statistics.median(m.quality_count for m in members)),
                     num(statistics.median(m.vowel_count for m in members)),
                     pct(sum(1 for m in members if m.tone_count), len(members)),
                     pct(sum(1 for m in members if m.has_long_consonants), len(members)),
                     pct(sum(1 for m in members if with_marginal[m.id].marginal_count), len(members))])
    r.w(md_table(["Source", "Inventories", "Kept in language sample", "Median consonants",
                  "Median consonants, length merged", "Median vowel qualities", "Median vowels as listed",
                  "List tones", "List long consonants", "Flag marginal phonemes"], rows))
    r.w()
    r.w("Languages by Glottolog macroarea (first macroarea where Glottolog gives two):")
    r.w()
    areas = Counter(lang.macroarea for lang in langs)
    r.w(md_table(["Macroarea", "Languages", "Share", "Families"],
                 [[a, areas[a], pct(areas[a], len(langs)), len({l.family for l in langs if l.macroarea == a})]
                  for a in MACROAREAS]))
    r.w()
    r.w("Largest families in the language sample:")
    r.w()
    r.w(md_table(["Family", "Languages", "Share"],
                 [[glottolog.name(f), n, pct(n, len(langs))]
                  for f, n in sorted(families.items(), key=lambda kv: (-kv[1], kv[0]))[:12]]))
    r.w()


def headline_metrics(langs: list[Language], weighted: bool) -> list[str]:
    def share(pred: Callable[[Language], bool]) -> str:
        if weighted:
            return f"{100 * family_mean(langs, pred):.1f}%"
        return pct(sum(1 for lang in langs if pred(lang)), len(langs))

    def median(value: Callable[[Language], float]) -> str:
        if weighted:
            return num(family_weighted_median(langs, value))
        return num(statistics.median(value(lang) for lang in langs))

    five = [lang for lang in langs if lang.inv.quality_count == 5]
    exact = sum(1 for lang in five if lang.inv.vowel_set == frozenset("ieaou"))
    if weighted:
        five_share = f"{100 * family_mean(five, lambda l: l.inv.vowel_set == frozenset('ieaou')):.1f}%"
    else:
        five_share = pct(exact, len(five))
    return [str(len(langs)), median(lambda l: l.inv.consonant_count), median(lambda l: l.inv.quality_count),
            share(has_root("p")), share(has_root("ɡ")), share(has_root("ŋ")), share(has_root("ʔ")),
            share(has_key(is_ejective)), share(has_key(is_click)), share(has_vowel(FRONT_ROUNDED_HIGH |
                                                                                  FRONT_ROUNDED_MID)),
            share(lambda l: l.inv.has_nasal_vowels), five_share]


def section_sensitivity(r: Report, samples: list[tuple[str, list[Language], bool]]) -> None:
    r.w("### Sensitivity to the unit and the selection rule")
    r.w()
    r.w("The same headline numbers on other samples. *Family mean* weighs every family the same (medians weighted "
        "1/family size). Any form: p includes pʰ, pʼ, pː...")
    r.w()
    header = ["Sample", "n", "Median C", "Median VQ", "p", "ɡ", "ŋ", "ʔ", "Ejectives", "Clicks",
              "Front rounded V", "Nasal V", "5-VQ systems = i e a o u"]
    r.w(md_table(header, [[label, *headline_metrics(langs, weighted)] for label, langs, weighted in samples]))
    r.w()


def sound_rows(langs: list[Language], roots: list[str], segment_class: str) -> list[list]:
    rows = []
    n = len(langs)
    for root in roots:
        count = sum(1 for lang in langs if root in lang.inv.roots)
        plain = sum(1 for lang in langs if root in (lang.inv.consonant_keys if segment_class == "consonant"
                                                     else lang.inv.vowel_keys))
        fam = family_mean(langs, has_root(root))
        rows.append([display(root), count, pct(count, n), pct(plain, n), f"{100 * fam:.1f}%"])
    return rows


def root_counts(langs: list[Language], segment_class: str) -> Counter:
    counts: Counter = Counter()
    for lang in langs:
        keys = lang.inv.consonant_keys if segment_class == "consonant" else lang.inv.vowel_keys
        for root in {root_key(k, segment_class) for k in keys}:
            counts[root] += 1
    return counts


def key_counts(langs: list[Language]) -> Counter:
    counts: Counter = Counter()
    for lang in langs:
        counts.update(lang.inv.keys)
    return counts


def ranked(counts: Counter, limit: int) -> list[str]:
    return [k for k, _ in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:limit]]


def section_sounds(r: Report, langs: list[Language]) -> None:
    n = len(langs)
    r.w("## 2. How common each sound is")
    r.w()
    r.w(f"Unit: the {n} languages. *Any form* counts the sound with any length, aspiration, ejection, secondary "
        "articulation, phonation or nasalization (kʰ, kʼ, kʷ, kː count as k; ĩ, iː as i); *plain* counts the bare "
        "symbol (place details merged: t̪ = t). *Family mean*: the share within each family, averaged over families.")
    r.w()
    r.w("### 2.1 The 50 most common consonants (any form)")
    r.w()
    consonants = root_counts(langs, "consonant")
    r.w(md_table(["Consonant", "Languages", "Any form", "Plain", "Family mean"],
                 sound_rows(langs, ranked(consonants, 50), "consonant")))
    r.w()
    r.w("### 2.2 The 25 most common vowels (monophthongs, any form)")
    r.w()
    vowels = root_counts(langs, "vowel")
    monophthongs = Counter({v: c for v, c in vowels.items() if is_monophthong(v)})
    diphthongs = Counter({v: c for v, c in vowels.items() if not is_monophthong(v)})
    r.w(md_table(["Vowel", "Languages", "Any form", "Plain", "Family mean"],
                 sound_rows(langs, ranked(monophthongs, 25), "vowel")))
    r.w()
    with_diphthongs = sum(1 for l in langs if l.inv.has_diphthongs)
    r.w(f"Languages whose inventory lists diphthongs as phonemes: {with_diphthongs} ({pct(with_diphthongs, n)}); "
        "most common: " + ", ".join(f"{display(v)} {diphthongs[v]}" for v in ranked(diphthongs, 8)) + ". Many "
        "sources treat diphthongs as vowel sequences and list none, so this share says more about sources than "
        "about languages.")
    r.w()
    r.w("### 2.3 The 30 most common modified sounds (exact form, place details merged)")
    r.w()
    modified: Counter = Counter()
    for lang in langs:
        modified.update(k for k in lang.inv.consonant_keys if k != root_key(k, "consonant"))
        modified.update(k for k in lang.inv.vowel_keys if k != root_key(k, "vowel"))
    r.w(md_table(["Sound", "Languages", "Share"],
                 [[display(k), modified[k], pct(modified[k], n)] for k in ranked(modified, 30)]))
    r.w()
    r.w("### 2.4 Sounds language builders ask about")
    r.w()
    asked_consonants = ["θ", "ð", "x", "ɣ", "χ", "ʁ", "q", "ʔ", "ɬ", "ʎ", "ɲ", "ŋ", "ʃ", "ʒ", "ts", "tʃ", "dʒ",
                        "r", "ʙ", "ʀ", "ɾ", "h", "f", "v", "z", "ɸ", "β", "c", "ɟ"]
    rows = sound_rows(langs, asked_consonants, "consonant")
    rows += sound_rows(langs, ["y", "ø", "œ", "ɨ", "ə", "ɯ", "æ", "ɑ"], "vowel")
    r.w(md_table(["Sound", "Languages", "Any form", "Plain", "Family mean"], rows))
    r.w()
    r.w("Classes of sounds, share of languages with at least one, overall and by macroarea:")
    r.w()
    classes: list[tuple[str, Callable[[Language], bool]]] = [
        ("Retroflex consonants (ʈ ɖ ɳ ʂ ʐ ɭ ɻ ɽ)", has_key(is_retroflex)),
        ("Uvular consonants (q ɢ χ ʁ ɴ ʀ)", has_key(lambda k: is_uvular_stop(k) or is_uvular_continuant(k))),
        ("Pharyngeal or epiglottal (ħ ʕ ʡ ʜ ʢ)", has_key(is_pharyngeal)),
        ("Ejectives (any consonant with ʼ)", has_key(is_ejective)),
        ("Implosives (ɓ ɗ ʄ ɠ ʛ)", has_key(is_implosive)),
        ("Clicks", has_key(is_click)),
        ("Labial-velars (kp ɡb ŋm)", has_key(is_labial_velar)),
        ("Aspirated stops or affricates (ʰ)", has_key(lambda k: ASPIRATED in k and not is_sonorant(k))),
        ("Lateral fricatives or affricates (ɬ ɮ tɬ)", has_key(is_lateral_obstruent)),
        ("Prenasalized stops (mb nd ŋɡ)", has_key(lambda k: len(letters(k)) >= 2 and letters(k)[0] in NASAL_LETTERS
                                                 and letters(k)[1] in PLOSIVE_LETTERS | set("ʃʒsz"))),
        ("Front rounded vowels (y ʏ ø œ ɶ)", has_vowel(FRONT_ROUNDED_HIGH | FRONT_ROUNDED_MID)),
        ("Central vowels (ɨ ʉ ə ɘ ɵ ɜ ɞ ɐ)", has_vowel(CENTRAL_VOWELS)),
        ("Nasal vowels", lambda l: l.inv.has_nasal_vowels),
        ("Long vowels", lambda l: l.inv.has_long_vowels),
        ("Diphthongs listed as phonemes", lambda l: l.inv.has_diphthongs),
        ("Long consonants", lambda l: l.inv.has_long_consonants),
        ("Trill r or ʀ or ʙ (any form)", any_of(has_root("r"), has_root("ʀ"), has_root("ʙ"))),
    ]
    area_langs = {a: [l for l in langs if l.macroarea == a] for a in MACROAREAS}
    rows = []
    for label, pred in classes:
        count = sum(1 for l in langs if pred(l))
        rows.append([label, count, pct(count, n), f"{100 * family_mean(langs, pred):.1f}%",
                     *[pct(sum(1 for l in area_langs[a] if pred(l)), len(area_langs[a])) for a in MACROAREAS]])
    r.w(md_table(["Class", "Languages", "Share", "Family mean", *MACROAREAS], rows))
    r.w()
    r.w("### 2.5 Common sounds that many languages lack")
    r.w()
    missing: list[tuple[str, Callable[[Language], bool]]] = [
        ("p (any form)", has_root("p")), ("ɡ", has_root("ɡ")), ("d", has_root("d")), ("t", has_root("t")),
        ("k", has_root("k")), ("b", has_root("b")), ("m", has_root("m")), ("n", has_root("n")),
        ("l", has_root("l")), ("r", has_root("r")), ("s", has_root("s")), ("ŋ", has_root("ŋ")),
        ("h", has_root("h")), ("j", has_root("j")), ("w", has_root("w")), ("i", has_vowel({"i"})),
        ("a", has_vowel({"a"})), ("u", has_vowel({"u"})),
        ("any fricative (h, ɦ excluded)", has_key(is_fricative)), ("any nasal consonant", has_key(is_nasal)),
        ("any lateral", has_key(is_lateral)), ("any rhotic (r ɾ ɹ ɻ ɽ ʀ)", has_key(is_rhotic)),
        ("any liquid (lateral or rhotic)", has_key(lambda k: is_lateral(k) or is_rhotic(k))),
        ("any voiced plosive (b d ɖ ɟ ɡ ɢ)", has_key(is_voiced_plosive)),
        ("any bilabial (p b m ɸ β ʙ ɓ)", has_key(lambda k: bool(set(letters(k)) & BILABIAL_LETTERS))),
    ]
    rows = []
    for label, pred in missing:
        absent = sum(1 for l in langs if not pred(l))
        top_area = max(MACROAREAS, key=lambda a: (sum(1 for l in area_langs[a] if not pred(l)) / len(area_langs[a]),
                                                  a))
        rows.append([label, absent, pct(absent, n), f"{100 * family_mean(langs, lacks(pred)):.1f}%",
                     f"{top_area} {pct(sum(1 for l in area_langs[top_area] if not pred(l)), len(area_langs[top_area]))}"])
    r.w(md_table(["Lacking", "Languages", "Share", "Family mean", "Macroarea where most lack it"], rows))
    r.w()


NAMED_LANGUAGES = [("roto1249", "Rotokas"), ("pira1253", "Pirahã"), ("hawa1245", "Hawaiian"),
                   ("huaa1248", "East Taa (!Xóõ)"), ("juho1239", "Ju|'hoan (!Xũ)"), ("ubyk1235", "Ubykh"),
                   ("abkh1244", "Abkhaz"), ("stan1293", "English"), ("stan1295", "German")]


def every(inv: Inventory) -> bool:
    return True


def lists_tones(inv: Inventory) -> bool:
    return inv.source in TONE_SOURCES


def lists_some_tone(inv: Inventory) -> bool:
    return inv.source in TONE_SOURCES and inv.tone_count > 0


SIZE_MEASURES: list[tuple[str, Callable[[Inventory], bool], Callable[[Inventory], int]]] = [
    ("Consonants as listed", every, lambda inv: inv.consonant_count),
    ("Consonants, long and short merged", every, lambda inv: inv.consonants_without_length),
    ("Vowel qualities", every, lambda inv: inv.quality_count),
    ("Vowels as listed (length, nasality, diphthongs separate)", every, lambda inv: inv.vowel_count),
    ("Tones (tone-listing sources)", lists_tones, lambda inv: inv.tone_count),
    ("Tones, tonal languages only", lists_some_tone, lambda inv: inv.tone_count),
    ("All segments (consonants + vowels + tones)", every, lambda inv: inv.size),
]


def size_rows(sample: list[Inventory]) -> list[list]:
    return [[label, *size_stats([value(inv) for inv in sample if keep(inv)])]
            for label, keep, value in SIZE_MEASURES]


def section_sizes(r: Report, langs: list[Language], units: dict[str, list[Inventory]], invs: dict[int, Inventory],
                  chosen_ids: set[int]) -> None:
    r.w("## 3. Inventory sizes")
    r.w()
    r.w(f"Unit: the {len(langs)} languages, then all inventories. Tones only for inventories from sources that list "
        "tones (SPA, AA, PH, RA); UPSID, SAPHON, EA and ER list none, so their zeros mean \"not recorded\".")
    r.w()
    header = ["Measure", "n", "Mean", "Median", "Quartiles", "Min", "Max"]
    r.w(md_table(header, size_rows([l.inv for l in langs])))
    r.w()
    r.w("The same over all 3,020 inventories:")
    r.w()
    r.w(md_table(header, size_rows(sorted(invs.values(), key=lambda i: i.id))))
    r.w()
    r.w("Smallest and largest in the language sample:")
    r.w()
    for label, value in [("Consonants", lambda l: l.inv.consonant_count),
                         ("Vowel qualities", lambda l: l.inv.quality_count),
                         ("All segments", lambda l: l.inv.size)]:
        low, high = extremes(langs, value, 8)
        r.w(f"- {label}, fewest: {low}.")
        r.w(f"- {label}, most: {high}.")
    r.w()
    r.w("Distribution of consonant counts in WALS 1A bands and of vowel qualities (languages):")
    r.w()
    bands = Counter(wals_1a(l.inv) for l in langs)
    names = {1: "6-14", 2: "15-18", 3: "19-25", 4: "26-33", 5: "34+"}
    r.w(md_table(["Consonants", *[names[b] for b in range(1, 6)]],
                 [["Languages", *[f"{bands[b]} ({pct(bands[b], len(langs))})" for b in range(1, 6)]]]))
    r.w()
    vq = Counter(l.inv.quality_count for l in langs)
    r.w(md_table(["Vowel qualities", *[str(k) for k in sorted(vq)]],
                 [["Languages", *[str(vq[k]) for k in sorted(vq)]],
                  ["Share", *[pct(vq[k], len(langs)) for k in sorted(vq)]]]))
    r.w()
    cs = [l.inv.consonant_count for l in langs]
    qs = [l.inv.quality_count for l in langs]
    r.w(f"Correlation of consonant count and vowel-quality count across languages: Pearson r = "
        f"{statistics.correlation(cs, qs):.2f}.")
    r.w()
    r.w("### Named languages, every PHOIBLE inventory")
    r.w()
    r.w("The inventory kept in the language sample is marked *. C = consonants, CL = consonants with length merged, "
        "VQ = vowel qualities, V = vowels as listed, T = tones.")
    r.w()
    rows = []
    for code, label in NAMED_LANGUAGES:
        members = units.get(code, [])
        if not members:
            rows.append([label, code, "not in PHOIBLE", "", "", "", "", "", "", ""])
        for inv in members:
            rows.append([label, code, f"{inv.source.upper()} {inv.id}{' *' if inv.id in chosen_ids else ''}",
                         inv.name, inv.consonant_count, inv.consonants_without_length, inv.quality_count,
                         inv.vowel_count, inv.tone_count, inv.size])
    r.w(md_table(["Language", "Glottocode", "Inventory", "Name in source", "C", "CL", "VQ", "V", "T", "Total"],
                 rows))
    r.w()


def section_vowels(r: Report, langs: list[Language]) -> None:
    n = len(langs)
    r.w("## 4. Vowel systems")
    r.w()
    r.w("Vowel sets: the qualities of a language's monophthongs with quality details merged (e̞ = e, ä = a), long and "
        "nasal vowels folded into their oral short partner. Share = share of all languages.")
    r.w()
    sets = Counter(l.inv.vowel_set for l in langs)
    rows = [[" ".join(display(v) for v in sort_vowels(s)), len(s), c, pct(c, n)]
            for s, c in sorted(sets.items(), key=lambda kv: (-kv[1], sort_vowels(kv[0])))[:25]]
    r.w(md_table(["Vowel set", "Size", "Languages", "Share"], rows))
    r.w()
    r.w("How often a system of a given size is the textbook one (size = vowel-quality count):")
    r.w()
    rows = []
    for size, target in [(3, "iau"), (4, "ieao"), (5, "ieaou"), (6, "ieaouə"), (6, "ieaouɨ"), (7, "ieɛaɔou")]:
        same_size = [l for l in langs if l.inv.quality_count == size]
        exact = sum(1 for l in same_size if l.inv.vowel_set == frozenset(target))
        rows.append([size, " ".join(sort_vowels(frozenset(target))), len(same_size), exact, pct(exact, len(same_size)),
                     f"{100 * family_mean(same_size, lambda l, t=frozenset(target): l.inv.vowel_set == t):.1f}%"
                     if same_size else "–"])
    r.w(md_table(["Qualities", "Set", "Languages with that many", "Exactly this set", "Share", "Family mean"], rows))
    r.w()
    five = [l for l in langs if l.inv.quality_count == 5]
    five_sets = Counter(l.inv.vowel_set for l in five)
    r.w("The ten most common five-quality systems: " + "; ".join(
        f"{' '.join(display(v) for v in sort_vowels(s))} ({c})"
        for s, c in sorted(five_sets.items(), key=lambda kv: (-kv[1], sort_vowels(kv[0])))[:10]) + ".")
    r.w()
    has_i_a_u = sum(1 for l in langs if {"i", "a", "u"} <= l.inv.vowel_set)
    r.w(f"Languages whose vowels include i, a and u (any form, quality details merged): {has_i_a_u} "
        f"({pct(has_i_a_u, n)}). Lacking u: {sum(1 for l in langs if 'u' not in l.inv.vowel_set)}; lacking i: "
        f"{sum(1 for l in langs if 'i' not in l.inv.vowel_set)}; lacking a: "
        f"{sum(1 for l in langs if 'a' not in l.inv.vowel_set)} (many of these have ɑ, ɐ or æ instead).")
    r.w()


# Display order: front vowels top down, central, back vowels bottom up (i e ɛ a ɔ o u).
VOWEL_ORDER = "iyɪʏeøɛœæɶɨʉɘɵəɚɜɞɐaɑɒʌɔɤoʊɯu"


def sort_vowels(vowel_set: frozenset) -> list[str]:
    return sorted(vowel_set, key=lambda v: ([VOWEL_ORDER.find(ch) for ch in v if ch in VOWEL_LETTERS], v))


PAIR_TESTS: list[tuple[str, str, Callable[[Language], bool], Callable[[Language], bool]]] = [
    ("Voiced stop → voiceless partner", "b → p", has_root("b"), has_root("p")),
    ("", "d → t", has_root("d"), has_root("t")),
    ("", "ɡ → k", has_root("ɡ"), has_root("k")),
    ("", "p → b (reverse)", has_root("p"), has_root("b")),
    ("", "k → ɡ (reverse)", has_root("k"), has_root("ɡ")),
    ("Crystal's chain", "p → k", has_root("p"), has_root("k")),
    ("", "k → t", has_root("k"), has_root("t")),
    ("", "ɡ → d", has_root("ɡ"), has_root("d")),
    ("", "d → b", has_root("d"), has_root("b")),
    ("", "m → n", has_root("m"), has_root("n")),
    ("Voiced fricative → voiceless partner", "v → f", has_root("v"), has_root("f")),
    ("", "z → s", has_root("z"), has_root("s")),
    ("", "ʒ → ʃ", has_root("ʒ"), has_root("ʃ")),
    ("", "ð → θ", has_root("ð"), has_root("θ")),
    ("", "ɣ → x", has_root("ɣ"), has_root("x")),
    ("", "β → ɸ", has_root("β"), has_root("ɸ")),
    ("", "ʁ → χ", has_root("ʁ"), has_root("χ")),
    ("", "ʑ → ɕ", has_root("ʑ"), has_root("ɕ")),
    ("", "ɮ → ɬ", has_root("ɮ"), has_root("ɬ")),
    ("", "ʕ → ħ", has_root("ʕ"), has_root("ħ")),
    ("", "ɦ → h", has_root("ɦ"), has_root("h")),
    ("", "s → z (reverse)", has_root("s"), has_root("z")),
    ("", "dʒ → tʃ", has_root("dʒ"), has_root("tʃ")),
    ("", "dz → ts", has_root("dz"), has_root("ts")),
    ("Affricate or fricative → plainer sound at the place", "tʃ → ʃ", has_root("tʃ"), has_root("ʃ")),
    ("", "ts → s", has_root("ts"), has_root("s")),
    ("", "ʃ → s", has_root("ʃ"), has_root("s")),
    ("", "θ → s", has_root("θ"), has_root("s")),
    ("", "x → k", has_root("x"), has_root("k")),
    ("Nasals", "ŋ → m", has_root("ŋ"), has_root("m")),
    ("", "ŋ → n", has_root("ŋ"), has_root("n")),
    ("", "ŋ → m and n", has_root("ŋ"), all_of(has_root("m"), has_root("n"))),
    ("", "ŋ → k", has_root("ŋ"), has_root("k")),
    ("", "ɲ → n", has_root("ɲ"), has_root("n")),
    ("Liquids", "ʎ → l", has_root("ʎ"), has_root("l")),
    ("", "r → l", has_root("r"), has_root("l")),
    ("Uvular → velar", "q → k", has_root("q"), has_root("k")),
    ("", "ɢ → ɡ", has_root("ɢ"), has_root("ɡ")),
    ("", "χ → x", has_root("χ"), has_root("x")),
    ("", "ʁ → ɣ", has_root("ʁ"), has_root("ɣ")),
    ("", "any uvular → any velar stop", has_key(lambda k: is_uvular_stop(k) or is_uvular_continuant(k)),
     any_of(has_root("k"), has_root("ɡ"))),
    ("Ejective series", "kʼ → pʼ", has_series("k", EJECTIVE), has_series("p", EJECTIVE)),
    ("", "kʼ → tʼ", has_series("k", EJECTIVE), has_series("t", EJECTIVE)),
    ("", "pʼ → kʼ", has_series("p", EJECTIVE), has_series("k", EJECTIVE)),
    ("", "tʼ → kʼ", has_series("t", EJECTIVE), has_series("k", EJECTIVE)),
    ("", "any ejective stop → pʼ tʼ kʼ all", has_key(lambda k: single_letter(k, PLOSIVE_LETTERS) and EJECTIVE in k),
     all_of(has_series("p", EJECTIVE), has_series("t", EJECTIVE), has_series("k", EJECTIVE))),
    ("Aspirated series", "kʰ → pʰ", has_series("k", ASPIRATED), has_series("p", ASPIRATED)),
    ("", "pʰ → kʰ", has_series("p", ASPIRATED), has_series("k", ASPIRATED)),
    ("", "any aspirated stop → pʰ tʰ kʰ all",
     has_key(lambda k: single_letter(k, PLOSIVE_LETTERS) and ASPIRATED in k),
     all_of(has_series("p", ASPIRATED), has_series("t", ASPIRATED), has_series("k", ASPIRATED))),
    ("Implosives", "ɗ → ɓ", has_root("ɗ"), has_root("ɓ")),
    ("", "ɓ → ɗ", has_root("ɓ"), has_root("ɗ")),
    ("", "ɠ → ɓ", has_root("ɠ"), has_root("ɓ")),
    ("Front rounded → front unrounded", "y → i", has_vowel({"y"}), has_vowel({"i"})),
    ("", "ø → e", has_vowel({"ø"}), has_vowel({"e"})),
    ("", "œ → ɛ", has_vowel({"œ"}), has_vowel({"ɛ"})),
    ("", "y → u", has_vowel({"y"}), has_vowel({"u"})),
    ("", "ø → y", has_vowel({"ø"}), has_vowel({"y"})),
    ("Mid → high", "e → i", has_vowel({"e"}), has_vowel({"i"})),
    ("", "o → u", has_vowel({"o"}), has_vowel({"u"})),
    ("", "ɛ → e", has_vowel({"ɛ"}), has_vowel({"e"})),
    ("", "ɔ → o", has_vowel({"ɔ"}), has_vowel({"o"})),
    ("", "o → e", has_vowel({"o"}), has_vowel({"e"})),
    ("Nasal vowels (Ferguson)", "nasal vowels → no more nasal than oral qualities",
     lambda l: bool(l.inv.nasal_qualities), lambda l: len(l.inv.nasal_qualities) <= len(l.inv.oral_qualities)),
    ("", "nasal vowels → fewer nasal than oral qualities", lambda l: bool(l.inv.nasal_qualities),
     lambda l: len(l.inv.nasal_qualities) < len(l.inv.oral_qualities)),
    ("", "nasal vowel → its oral partner", lambda l: bool(l.inv.nasal_qualities),
     lambda l: l.inv.nasal_qualities <= l.inv.oral_qualities),
]


def pair_row(langs: list[Language], group: str, label: str, x: Callable[[Language], bool],
             y: Callable[[Language], bool], exception_limit: int) -> list:
    with_x = [l for l in langs if x(l)]
    both = [l for l in with_x if y(l)]
    exceptions = [l for l in with_x if not y(l)]
    base = sum(1 for l in langs if y(l))
    fam = f"{100 * family_mean(with_x, y):.1f}%" if with_x else "–"
    shown = ", ".join(lang_label(l) for l in sorted(exceptions, key=lambda l: (l.name, l.unit))[:exception_limit])
    more = f" and {len(exceptions) - exception_limit} more" if len(exceptions) > exception_limit else ""
    return [group, label, len(with_x), len(both), pct(len(both), len(with_x)), pct(base, len(langs)), fam,
            len(exceptions), shown + more]


def section_pairs(r: Report, langs: list[Language]) -> None:
    r.w("## 5. Sounds that come together")
    r.w()
    r.w("X → Y: of the languages with X, how many also have Y; P(Y) is the share of all languages with Y. Sounds in "
        "any form unless the row names a series (pʼ = a p with ʼ, in any other form). *Family mean* = P(Y | X) "
        "averaged over the families that have X. Exceptions are languages with X and without Y.")
    r.w()
    rows = [pair_row(langs, group, label, x, y, 6) for group, label, x, y in PAIR_TESTS]
    r.w(md_table(["Group", "X → Y", "With X", "With X and Y", "P(Y | X)", "P(Y)", "Family mean", "Exceptions",
                  "First exceptions"], rows))
    r.w()
    r.w("### Which members of a series occur together")
    r.w()
    r.w("Languages with at least one member of the series, by which of the three places they fill:")
    r.w()
    series = [
        ("Ejective stops", [has_series(c, EJECTIVE) for c in "ptk"], ["pʼ", "tʼ", "kʼ"]),
        ("Aspirated stops", [has_series(c, ASPIRATED) for c in "ptk"], ["pʰ", "tʰ", "kʰ"]),
        ("Implosives", [has_root(c) for c in "ɓɗɠ"], ["ɓ", "ɗ", "ɠ"]),
        ("Voiced stops (any form)", [has_root(c) for c in "bdɡ"], ["b", "d", "ɡ"]),
        ("Voiceless stops (any form)", [has_root(c) for c in "ptk"], ["p", "t", "k"]),
    ]
    rows = []
    for label, preds, names in series:
        patterns: Counter = Counter()
        for l in langs:
            found = tuple(p(l) for p in preds)
            if any(found):
                patterns[found] += 1
        total = sum(patterns.values())
        ordered = sorted(patterns.items(), key=lambda kv: (-kv[1], kv[0]))
        rows.append([label, total, "; ".join(
            f"{' '.join(nm if f else '–' for nm, f in zip(names, found))} {c} ({pct(c, total)})"
            for found, c in ordered)])
    r.w(md_table(["Series", "Languages with any", "Patterns (– = missing)"], rows))
    r.w()


def wals_values(wals_dir: Path, glottolog: Glottolog) -> tuple[dict[str, list[tuple[str, int]]],
                                                               dict[tuple[str, int], str]]:
    languages = {row["ID"]: row for row in load_csv(wals_dir / "languages.csv")}
    codes = {(row["Parameter_ID"], int(row["Number"])): row["Name"] for row in load_csv(wals_dir / "codes.csv")}
    wanted = {f for f, _, _ in WALS_FEATURES} | {"9A"}
    values: dict[str, list[tuple[str, int]]] = defaultdict(list)
    for row in load_csv(wals_dir / "values.csv"):
        if row["Parameter_ID"] not in wanted:
            continue
        glottocode = languages[row["Language_ID"]]["Glottocode"]
        unit = glottolog.unit(glottocode) if glottocode else None
        values[row["Parameter_ID"]].append((unit or "", int(row["Value"])))
    return values, codes


def section_wals(r: Report, langs: list[Language], wals_dir: Path, glottolog: Glottolog) -> None:
    r.w("## 6. Comparison with WALS (Maddieson, Anderson, Hajek; chapters 1-19)")
    r.w()
    r.w("For each WALS feature that an inventory can answer, the categories computed from PHOIBLE by the WALS "
        "definitions (chapter texts), against the WALS values. *Overlap*: WALS languages whose Glottocode maps to a "
        "language in our sample (dialects merged into their language); *agree* = same category for the same "
        "language. WALS counts come from the CLDF values; chapter texts give slightly different totals.")
    r.w()
    values, codes = wals_values(wals_dir, glottolog)
    by_unit = {l.unit: l for l in langs}
    wals_langs = {row["ID"]: row for row in load_csv(wals_dir / "languages.csv")}
    wals_1a_ids = {row["Language_ID"] for row in load_csv(wals_dir / "values.csv") if row["Parameter_ID"] == "1A"}
    wals_areas = Counter(wals_langs[i]["Macroarea"] for i in wals_1a_ids)
    ours_areas = Counter(l.macroarea for l in langs)
    r.w("The two samples by macroarea (WALS: the 563 languages of 1A; PHOIBLE: the language sample):")
    r.w()
    r.w(md_table(["Macroarea", "WALS 1A", "Share", "PHOIBLE", "Share"],
                 [[a, wals_areas[a], pct(wals_areas[a], len(wals_1a_ids)), ours_areas[a], pct(ours_areas[a], len(langs))]
                  for a in MACROAREAS]))
    r.w()
    summary = []
    for feature, compute, definition in WALS_FEATURES:
        ours_all = Counter(compute(l.inv) for l in langs)
        pairs = [(v, compute(by_unit[u].inv)) for u, v in values[feature] if u in by_unit]
        pairs = [(v, o) for v, o in pairs if o is not None]
        wals_counts = Counter(v for _, v in values[feature])
        overlap_wals = Counter(v for v, _ in pairs)
        overlap_ours = Counter(o for _, o in pairs)
        agree = sum(1 for v, o in pairs if v == o)
        r.w(f"### {feature}. Rule here: {definition}")
        r.w()
        numbers = sorted({k for k in wals_counts} | {k for k in ours_all if k is not None})
        total_ours = sum(c for k, c in ours_all.items() if k is not None)
        classified = [l for l in langs if compute(l.inv) is not None]
        rows = []
        for k in numbers:
            fam = family_mean(classified, lambda l, k=k: compute(l.inv) == k)
            rows.append([codes.get((feature, k), "–"), wals_counts[k], pct(wals_counts[k], len(values[feature])),
                         ours_all[k], pct(ours_all[k], total_ours), f"{100 * fam:.1f}%", overlap_wals[k],
                         overlap_ours[k]])
        unclassified = ours_all.get(None, 0)
        if unclassified:
            label = ("source lists no tones" if feature == "13A" else "combination WALS has no code for")
            rows.append([f"({label})", "", "", unclassified, "", "", "", ""])
        r.w(md_table(["Category", "WALS", "WALS share", "PHOIBLE languages", "PHOIBLE share", "PHOIBLE family mean",
                      "Overlap: WALS", "Overlap: PHOIBLE"], rows))
        r.w()
        r.w(f"Overlap: {len(pairs)} languages; agree {agree} ({pct(agree, len(pairs))}).")
        if feature == "1A":
            alt = [(v, wals_1a(by_unit[u].inv, by_unit[u].inv.consonants_without_length))
                   for u, v in values[feature] if u in by_unit]
            alt_agree = sum(1 for v, o in alt if v == o)
            higher = sum(1 for v, o in pairs if o > v)
            lower = sum(1 for v, o in pairs if o < v)
            r.w(f" PHOIBLE's band is higher in {higher} and lower in {lower}. With long and short consonants "
                f"merged: agree {alt_agree} ({pct(alt_agree, len(alt))}).")
        if feature == "2A":
            higher = sum(1 for v, o in pairs if o > v)
            lower = sum(1 for v, o in pairs if o < v)
            r.w(f" PHOIBLE's band is higher in {higher} and lower in {lower}.")
        if feature == "13A":
            alt = [(v, wals_13a_by_total(by_unit[u].inv)) for u, v in values[feature] if u in by_unit]
            alt = [(v, o) for v, o in alt if o is not None]
            alt_agree = sum(1 for v, o in alt if v == o)
            toneless = sum(1 for v, o in pairs if v > 1 and o == 1)
            r.w(f" With the plain count of tone segments (0, 1-2, 3+): agree {alt_agree} ({pct(alt_agree, len(alt))}). "
                f"WALS tonal, PHOIBLE source lists no tone: {toneless}.")
        r.w()
        summary.append([feature, len(values[feature]), len(pairs), pct(agree, len(pairs))])
    nine = [(v, wals_9a_presence(by_unit[u].inv)) for u, v in values["9A"] if u in by_unit]
    wals_has = Counter("velar nasal" if v in (1, 2) else "no velar nasal" for _, v in values["9A"])
    agree9 = sum(1 for v, o in nine if ("velar nasal" if v in (1, 2) else "no velar nasal") == o)
    ours9 = Counter(wals_9a_presence(l.inv) for l in langs)
    r.w("### 9A. Rule here: ŋ in any form (WALS also splits by word-initial ŋ, which inventories cannot show)")
    r.w()
    r.w(md_table(["Category", "WALS", "WALS share", "PHOIBLE languages", "PHOIBLE share", "PHOIBLE family mean"],
                 [[k, wals_has[k], pct(wals_has[k], len(values["9A"])), ours9[k], pct(ours9[k], len(langs)),
                   f"{100 * family_mean(langs, lambda l, k=k: wals_9a_presence(l.inv) == k):.1f}%"]
                  for k in ("velar nasal", "no velar nasal")]))
    r.w()
    r.w(f"Overlap: {len(nine)} languages; agree {agree9} ({pct(agree9, len(nine))}).")
    r.w()
    summary.append(["9A", len(values["9A"]), len(nine), pct(agree9, len(nine))])
    r.w("### Summary")
    r.w()
    r.w(md_table(["Feature", "WALS languages", "Overlap with PHOIBLE sample", "Agree"], summary))
    r.w()


MADDIESON_SEGMENTS = [("m", 299), ("k", 283), ("j", 271), ("p", 263), ("w", 238), ("ɡ", 175), ("ŋ", 167)]


def section_upsid(r: Report, invs: dict[int, Inventory]) -> None:
    upsid = [inv for inv in invs.values() if inv.source == "upsid"]
    n = len(upsid)
    r.w("## 7. PHOIBLE's UPSID inventories against Maddieson 1984")
    r.w()
    r.w(f"PHOIBLE's UPSID source holds {n} inventories (UPSID-451, Maddieson & Precoda 1990); Maddieson 1984 "
        "reports UPSID-317. Same counting as above: marginal phonemes left out, sizes as listed.")
    r.w()
    seg = [inv.size for inv in upsid]
    con = [inv.consonant_count for inv in upsid]
    vow = [inv.vowel_count for inv in upsid]
    vq = [inv.quality_count for inv in upsid]
    q = quartiles(seg)
    in_band = sum(1 for s in seg if 20 <= s <= 37)
    r.w(md_table(["Measure", "PHOIBLE UPSID", "Maddieson 1984 (see inventory-data.md)"], [
        ["Segments: range", f"{min(seg)}–{max(seg)}", "11–141"],
        ["Segments: mean, median", f"{num(statistics.mean(seg))}, {num(q[1])}", "a little over 31; 28–29"],
        ["Segments: share with 20–37", pct(in_band, n), "70%"],
        ["Consonants: range, mean", f"{min(con)}–{max(con)}, {num(statistics.mean(con))}", "6–95, 22.8"],
        ["Vowels as listed: range, mean", f"{min(vow)}–{max(vow)}, {num(statistics.mean(vow))}", "3–46, 8.7"],
        ["Vowel qualities: range, mode", f"{min(vq)}–{max(vq)}, {Counter(vq).most_common(1)[0][0]}",
         "3–24, 5 (\"phonemic vowels\")"],
    ]))
    r.w()
    r.w("Plain segments (place details merged), share of the UPSID inventories against the counts in Maddieson's "
        "segment index (of 317):")
    r.w()
    rows = []
    for symbol, count in MADDIESON_SEGMENTS:
        ours = sum(1 for inv in upsid if symbol in inv.keys)
        rows.append([symbol, ours, pct(ours, n), count, pct(count, 317)])
    r.w(md_table(["Segment", "PHOIBLE UPSID", "Share", "Maddieson 1984", "Share"], rows))
    r.w()


# ---------------------------------------------------------------- widget data

@dataclass(frozen=True)
class ChartSound:
    """A sound on the interactive chart. `symbol` is standard IPA with tie bars, as readers type it; `base` is the
    sound key it stands for (NFD, no tie bars). A language has the sound when it has `base` in any form and, if
    `modifier` is set, in a form with that modifier (pʰ: any aspirated p). A click stands for every click of its
    place, whatever its accompaniment (kǃ, ŋǃ, ǃʰ...)."""
    symbol: str
    base: str
    modifier: Optional[str] = None

    @property
    def is_vowel(self) -> bool:
        return any(ch in VOWEL_LETTERS for ch in self.base)


def chart_sound(symbol: str, base: Optional[str] = None, modifier: Optional[str] = None) -> ChartSound:
    return ChartSound(unicodedata.normalize("NFC", symbol), normalize_symbol(base if base is not None else symbol),
                      modifier)


def plain_sounds(symbols: str) -> list[ChartSound]:
    return [chart_sound(symbol) for symbol in symbols.split()]


# The pulmonic consonants and the vowels of the IPA chart, then the sounds the chart leaves out that inventories
# often have: the sounds of the inventory checker in the article on lemula.app.
CHART_SOUNDS: list[ChartSound] = [
    *plain_sounds("p b t d ʈ ɖ c ɟ k ɡ q ɢ ʔ m ɱ n ɳ ɲ ŋ ɴ ʙ r ʀ ⱱ ɾ ɽ"),
    *plain_sounds("ɸ β f v θ ð s z ʃ ʒ ʂ ʐ ç ʝ x ɣ χ ʁ ħ ʕ h ɦ ɬ ɮ ʋ ɹ ɻ j ɰ l ɭ ʎ ʟ"),
    *[chart_sound(f"{stop}͡{fricative}", stop + fricative)
      for stop, fricative in [("t", "s"), ("d", "z"), ("t", "ʃ"), ("d", "ʒ"), ("t", "ɕ"), ("d", "ʑ"), ("ʈ", "ʂ"),
                              ("ɖ", "ʐ"), ("c", "ç"), ("ɟ", "ʝ"), ("p", "f"), ("t", "ɬ")]],
    *plain_sounds("w ʍ ɥ"),
    chart_sound("k͡p", "kp"),
    chart_sound("ɡ͡b", "ɡb"),
    *plain_sounds("ɓ ɗ ʄ ɠ ʘ ǀ ǃ ǂ ǁ"),
    *[chart_sound(f"{base}ʰ", base.replace("͡", ""), ASPIRATED) for base in ["p", "t", "k", "t͡s", "t͡ʃ"]],
    *[chart_sound(f"{base}ʼ", base.replace("͡", ""), EJECTIVE) for base in ["p", "t", "k", "q", "t͡s", "t͡ʃ"]],
    *[chart_sound(f"{base}ˤ", base, "ˤ") for base in ["t", "d", "s", "ð"]],
    *plain_sounds("i y ɨ ʉ ɯ u ɪ ʏ ʊ e ø ɘ ɵ ɤ o ə ɛ œ ɜ ɞ ʌ ɔ æ ɐ a ɶ ɑ ɒ"),
    *[chart_sound(f"{vowel}̃", vowel, NASALIZED) for vowel in ["i", "e", "ɛ", "a", "ɔ", "o", "u", "ɨ"]],
]

# A partner is a sound that languages with the first sound almost always have, more often than languages of the
# same size do: large inventories have more of every sound, so a rare sound would otherwise "need" s, b and d.
PARTNER_SHARE = 0.9
PARTNER_OVER_SIZE = 1.1
PARTNER_MIN_LANGUAGES = 30
SIZE_BINS = 10


def has_chart_sound(inv: Inventory, sound: ChartSound) -> bool:
    if any(ch in CLICK_LETTERS for ch in sound.base):
        return any(sound.base in key for key in inv.consonant_keys)
    if sound.modifier is None:
        return sound.base in inv.roots
    return any(root_key(key, segment_class) == sound.base and sound.modifier in key
               for segment_class, keys in (("consonant", inv.consonant_keys), ("vowel", inv.vowel_keys))
               for key in keys)


def size_bin_of(langs: list[Language]) -> list[int]:
    """Each language's tenth of inventory size (consonants plus vowel qualities), ties kept in one bin."""
    sizes = sorted(l.inv.consonant_count + l.inv.quality_count for l in langs)
    edges = [sizes[len(sizes) * k // SIZE_BINS] for k in range(1, SIZE_BINS)]
    return [sum(l.inv.consonant_count + l.inv.quality_count >= edge for edge in edges) for l in langs]


def widget_data(langs: list[Language]) -> dict:
    n = len(langs)
    holders = {sound.symbol: {i for i, l in enumerate(langs) if has_chart_sound(l.inv, sound)}
               for sound in CHART_SOUNDS}
    is_vowel = {sound.symbol: sound.is_vowel for sound in CHART_SOUNDS}
    bins = size_bin_of(langs)
    bin_sizes = Counter(bins)
    partners: dict[str, list] = {}
    for x, with_x in holders.items():
        if len(with_x) < PARTNER_MIN_LANGUAGES:
            continue
        x_per_bin = Counter(bins[i] for i in with_x)
        found = []
        for y, with_y in holders.items():
            both = len(with_x & with_y)
            y_per_bin = Counter(bins[i] for i in with_y)
            expected = sum(x_count * y_per_bin[b] / bin_sizes[b] for b, x_count in x_per_bin.items())
            if (y != x and is_vowel[y] == is_vowel[x] and both / len(with_x) >= PARTNER_SHARE
                    and both >= PARTNER_OVER_SIZE * expected):
                found.append([y, both])
        if found:
            partners[x] = found
    return {
        "source": "Adapted from PHOIBLE 2.0 (Moran & McCloy 2019, phoible/dev 614c823, CC BY-SA 3.0), one inventory "
                  "per Glottolog 5.3 language. Licence: CC BY-SA 4.0.",
        "languages": n,
        "sounds": {symbol: len(with_sound) for symbol, with_sound in holders.items()},
        "partners": partners,
        "consonants": sorted(Counter(l.inv.consonant_count for l in langs).items()),
        "vowelQualities": sorted(Counter(l.inv.quality_count for l in langs).items()),
    }


def compact(obj) -> bytes:
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def gz_size(data: bytes) -> int:
    return len(gzip.compress(data, compresslevel=9, mtime=0))


def section_widget(r: Report, data: dict) -> None:
    r.w("## 8. Data for an interactive chart")
    r.w()
    r.w("A compact JSON (no spaces, UTF-8) the script writes when given a fifth argument. Sizes in bytes; gzip at "
        "level 9.")
    r.w()
    rows = []
    for part in ("sounds", "partners", "consonants", "vowelQualities"):
        blob = compact(data[part])
        entries = len(data[part]) if part != "partners" else sum(len(v) for v in data[part].values())
        rows.append([part, entries, len(blob), gz_size(blob)])
    whole = compact(data)
    rows.append(["whole file", "", len(whole), gz_size(whole)])
    r.w(md_table(["Part", "Entries", "Bytes", "Gzip bytes"], rows))
    r.w()
    r.w(f"SHA-256 of the whole file: `{hashlib.sha256(whole).hexdigest()}`.")
    r.w()
    r.w(f"sounds = the {len(CHART_SOUNDS)} sounds of the chart with the number of languages that have each (any form; "
        "pʰ = any aspirated p, ĩ = any nasal i, a click = any click of that place); partners = for each sound in at "
        f"least {PARTNER_MIN_LANGUAGES} languages, the sounds Y of the same kind (consonant or vowel) with P(Y | X) ≥ {PARTNER_SHARE:.0%} that come with X "
        f"at least {PARTNER_OVER_SIZE} times as often as within the same tenth of inventory sizes, with the number of "
        "languages that have both; consonants and "
        "vowelQualities = [count, languages] over the language sample.")
    r.w()
    n = data["languages"]
    rows = []
    for symbol, count in data["sounds"].items():
        found = data["partners"].get(symbol, [])
        rows.append([symbol, count, pct(count, n), ", ".join(f"{y} {pct(both, count)}" for y, both in found)])
    r.w(md_table(["Sound", "Languages", "Share", "Partners"], rows))
    r.w()


# ---------------------------------------------------------------- main

def inventory_as_language(glottolog: Glottolog, inv: Inventory) -> Language:
    """An inventory standing alone, for the all-inventories sample; one without a Glottolog unit is its own family."""
    unit = glottolog.unit(inv.glottocode)
    family = glottolog.family(unit) if unit else f"inventory {inv.id}"
    return Language(f"inventory {inv.id}", inv.name, family, "", "", inv)


def build(phoible: Path, glottolog_path: Path, wals_dir: Path) -> tuple[str, dict]:
    invs = load_phoible(phoible, include_marginal=False)
    with_marginal = load_phoible(phoible, include_marginal=True)
    glottolog = Glottolog(load_csv(glottolog_path))
    units, unmatched = group_by_unit(glottolog, invs)
    langs = select(glottolog, units, choose_drawn)
    chosen_ids = {l.inv.id for l in langs}
    units_m, _ = group_by_unit(glottolog, with_marginal)

    r = Report()
    r.w("# PHOIBLE sound inventories: counts")
    r.w()
    r.w("Generated by `inventory_counts.py`; do not edit by hand, rerun the script. Data: PHOIBLE 2.0 "
        "(github.com/phoible/dev, commit 614c823cdf76127550fb2180bdf27a051c2972d5, data/phoible.csv; phoible.org "
        "states CC BY-SA 3.0), Glottolog 5.3 (glottolog-cldf v5.3, CC BY 4.0), WALS Online v2020.6 (cldf-datasets/"
        "wals, CC BY 4.0). Method and caveats: `inventory-data.md` and the script's docstring.")
    r.w()
    r.w("Main unit: one inventory per Glottolog language, drawn by the lowest SHA-256 of \"<glottocode>:<InventoryID>\""
        " (a fixed pseudo-random draw that favours no source). Marginal phonemes left out.")
    r.w()
    section_dataset(r, invs, units, unmatched, langs, glottolog, with_marginal)
    all_inventories = [inventory_as_language(glottolog, inv) for inv in sorted(invs.values(), key=lambda i: i.id)]
    samples = [
        ("All inventories", all_inventories, False),
        ("Languages, drawn (main)", langs, False),
        ("Languages, drawn, family mean", langs, True),
        ("Languages, largest inventory", select(glottolog, units, choose_largest), False),
        ("Languages, smallest inventory", select(glottolog, units, choose_smallest), False),
        ("Languages, drawn, marginal phonemes kept", select(glottolog, units_m, choose_drawn), False),
        ("UPSID inventories only", [l for l in all_inventories if l.inv.source == "upsid"], False),
    ]
    section_sensitivity(r, samples)
    section_sounds(r, langs)
    section_sizes(r, langs, units, invs, chosen_ids)
    section_vowels(r, langs)
    section_pairs(r, langs)
    section_wals(r, langs, wals_dir, glottolog)
    section_upsid(r, invs)
    data = widget_data(langs)
    section_widget(r, data)
    return r.text(), data


def main() -> None:
    if len(sys.argv) not in (5, 6):
        sys.exit(__doc__)
    text, data = build(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]))
    Path(sys.argv[4]).write_text(text, encoding="utf-8")
    if len(sys.argv) == 6:
        Path(sys.argv[5]).write_bytes(compact(data))


if __name__ == "__main__":
    main()
