#!/usr/bin/env python3
"""Count kinds of sound change in the Index Diachronica, using chridd's machine-readable conversion.

Usage:
    python3 -I sound_change_counts.py <data-dir> <out_md>

<data-dir> is the directory fetch.sh fills (it pins both files and checks their SHA-256):
    diachronica/diachronica-data  html/diachronica-data of the repository chridd/diachronica
    diachronica/data.txt          data.txt of the same repository, read only for each section's attribution line
both at commit 0d8a9790d102ea7ed753f37eeaabaf5bc034397b (Index Diachronica v.10.2, CC BY-NC-SA 3.0). Standard library
only. The output holds counts, segment pairs and section numbers with titles. It quotes no change line of the Index:
the data is CC BY-NC-SA, so counts are cited with attribution and evidence points to sections.

Unit of counting. A change line holds one or more segment pairs (from -> to) that chridd's converter split out. A
pair is counted once per section (one section = one historical stage, e.g. "Latin to French"), however many lines
of that section repeat it under different conditions. Three measures are reported for every row:
    sections  - sections that list the pair (inflated by shared changes copied into sibling sections);
    sources   - distinct source stages ("Latin" in "Latin to French"), so sibling sections count once;
    groups    - top-level groups of the Index (Indo-European, Austronesian...), a lower bound on independent events.
"""
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

# Sections 1-5 are front matter; 46 cross-lists vowel shifts given elsewhere; 47 is a list of changes conlangers
# asked about ("Most-Wanted Sound Changes"), not a historical record of one language.
EXCLUDED_GROUPS = {"1", "2", "3", "4", "5", "46", "47"}
RARE_GROUP_LIMIT = 2  # rows attested in this many groups or fewer are listed with their sections
# Reverse rows of the asymmetries the article asks about: always listed in full.
ALWAYS_LISTED = ["tʃ > k", "f > p", "h > s", "voiced > voiceless obstruent between vowels",
                 "voiceless > voiced obstruent word-finally"]
EXAMPLE_LIMIT = 8

# ---------------------------------------------------------------- segments

PLACES_PALATAL = {"postalveolar", "alveolopalatal", "palatal"}
PLACES_LABIAL = {"bilabial", "labiodental"}

# symbol: (place, manner, voiced)
CONSONANTS = {
    "p": ("bilabial", "stop", False), "b": ("bilabial", "stop", True),
    "t": ("alveolar", "stop", False), "d": ("alveolar", "stop", True),
    "ʈ": ("retroflex", "stop", False), "ɖ": ("retroflex", "stop", True),
    "c": ("palatal", "stop", False), "ɟ": ("palatal", "stop", True),
    "k": ("velar", "stop", False), "ɡ": ("velar", "stop", True), "g": ("velar", "stop", True),
    "q": ("uvular", "stop", False), "ɢ": ("uvular", "stop", True),
    "ʔ": ("glottal", "stop", False),
    "ɓ": ("bilabial", "implosive", True), "ɗ": ("alveolar", "implosive", True),
    "ʄ": ("palatal", "implosive", True), "ɠ": ("velar", "implosive", True),
    "m": ("bilabial", "nasal", True), "ɱ": ("labiodental", "nasal", True), "n": ("alveolar", "nasal", True),
    "ɳ": ("retroflex", "nasal", True), "ɲ": ("palatal", "nasal", True), "ŋ": ("velar", "nasal", True),
    "ɴ": ("uvular", "nasal", True),
    "ʙ": ("bilabial", "trill", True), "r": ("alveolar", "trill", True), "ʀ": ("uvular", "trill", True),
    "ɾ": ("alveolar", "tap", True), "ɽ": ("retroflex", "tap", True), "ⱱ": ("labiodental", "tap", True),
    "ɸ": ("bilabial", "fricative", False), "β": ("bilabial", "fricative", True),
    "f": ("labiodental", "fricative", False), "v": ("labiodental", "fricative", True),
    "θ": ("dental", "fricative", False), "ð": ("dental", "fricative", True),
    "s": ("alveolar", "fricative", False), "z": ("alveolar", "fricative", True),
    "ʃ": ("postalveolar", "fricative", False), "ʒ": ("postalveolar", "fricative", True),
    "ʂ": ("retroflex", "fricative", False), "ʐ": ("retroflex", "fricative", True),
    "ɕ": ("alveolopalatal", "fricative", False), "ʑ": ("alveolopalatal", "fricative", True),
    "ç": ("palatal", "fricative", False), "ʝ": ("palatal", "fricative", True),
    "x": ("velar", "fricative", False), "ɣ": ("velar", "fricative", True),
    "χ": ("uvular", "fricative", False), "ʁ": ("uvular", "fricative", True),
    "ħ": ("pharyngeal", "fricative", False), "ʕ": ("pharyngeal", "fricative", True),
    "h": ("glottal", "fricative", False), "ɦ": ("glottal", "fricative", True),
    "ɬ": ("alveolar", "lateral fricative", False), "ɮ": ("alveolar", "lateral fricative", True),
    "ʋ": ("labiodental", "approximant", True), "ɹ": ("alveolar", "approximant", True),
    "ɻ": ("retroflex", "approximant", True), "j": ("palatal", "approximant", True),
    "ɰ": ("velar", "approximant", True), "w": ("labiovelar", "approximant", True),
    "ʍ": ("labiovelar", "approximant", False), "ɥ": ("palatal", "approximant", True),
    "l": ("alveolar", "lateral", True), "ɫ": ("alveolar", "lateral", True), "ɭ": ("retroflex", "lateral", True),
    "ʎ": ("palatal", "lateral", True), "ʟ": ("velar", "lateral", True),
}
# Second letters that make an affricate with the stop before them.
AFFRICATE_TAILS = {
    "t": {"s", "ʃ", "ɕ", "θ", "ɬ"}, "d": {"z", "ʒ", "ʑ", "ð", "ɮ"}, "ʈ": {"ʂ"}, "ɖ": {"ʐ"},
    "p": {"f", "ɸ"}, "b": {"v", "β"}, "k": {"x"}, "ɡ": {"ɣ"}, "q": {"χ"}, "c": {"ç"}, "ɟ": {"ʝ"},
}
# symbol: (height 0 open .. 6 close, backness 0 front .. 2 back, rounded)
VOWELS = {
    "i": (6, 0, False), "y": (6, 0, True), "ɨ": (6, 1, False), "ʉ": (6, 1, True), "ɯ": (6, 2, False),
    "u": (6, 2, True), "ı": (6, 0, False),
    "ɪ": (5, 0, False), "ʏ": (5, 0, True), "ʊ": (5, 2, True),
    "e": (4, 0, False), "ø": (4, 0, True), "ɘ": (4, 1, False), "ɵ": (4, 1, True), "ɤ": (4, 2, False),
    "o": (4, 2, True),
    "ə": (3, 1, False),
    "ɛ": (2, 0, False), "œ": (2, 0, True), "ɜ": (2, 1, False), "ɞ": (2, 1, True), "ʌ": (2, 2, False),
    "ɔ": (2, 2, True),
    "æ": (1, 0, False), "ɐ": (1, 1, False),
    "a": (0, 0, False), "ɶ": (0, 0, True), "ɑ": (0, 2, False), "ɒ": (0, 2, True),
}
# Class letters from the Index's key to abbreviations: kind, place, manner, voiced.
CLASSES = {
    "V": ("V", None, None, None), "E": ("V", "front", None, None), "B": ("V", "back", None, None),
    "C": ("C", None, None, None), "N": ("C", None, "nasal", True), "S": ("C", None, "stop", None),
    "T": ("C", None, "stop", False), "D": ("C", None, "stop", True), "F": ("C", None, "fricative", None),
    "A": ("C", None, "affricate", None), "K": ("C", "velar", None, None), "P": ("C", "bilabial", None, None),
    "Q": ("C", "uvular", None, None), "L": ("C", None, "liquid", True), "R": ("C", None, "sonorant", True),
    "O": ("C", None, "obstruent", None), "H": ("C", "glottal", None, None), "W": ("C", None, "approximant", True),
    "J": ("C", None, "approximant", True),
}
SPACING_MODIFIERS = {
    "ʷ": "labialized", "ʲ": "palatalized", "ʰ": "aspirated", "ʱ": "breathy", "ʼ": "ejective", "ː": "long",
    "ˑ": "half-long", "ˤ": "pharyngealized", "ˠ": "velarized", "ˀ": "glottalized",
}
PRENASAL = {"ⁿ", "ᵐ", "ᵑ", "ᶮ"}
COMBINING = {
    "\u0303": "nasal", "\u0325": "voiceless", "\u030a": "voiceless", "\u032c": "voiced", "\u0329": "syllabic",
    "\u030d": "syllabic", "\u032a": "dental", "\u032f": "nonsyllabic", "\u0324": "breathy", "\u0330": "creaky",
    "\u0301": "acute", "\u0300": "tone", "\u0302": "tone", "\u030c": "tone", "\u0304": "tone", "\u030b": "tone",
    "\u030f": "tone", "\u0306": "short", "\u0308": "centralized", "\u031e": "lowered", "\u031d": "raised",
    "\u031f": "advanced", "\u0320": "retracted", "\u031a": "unreleased", "\u0323": "emphatic", "\u0361": "tie",
    "\u035c": "tie", "\u0331": "tone", "\u0307": "dot",
}
STRESS_MARKS = {"\u201d", "ˈ", "ˌ", '"'}


@dataclass(frozen=True)
class Seg:
    kind: str  # "C" or "V"
    base: str
    place: Optional[str] = None
    manner: Optional[str] = None
    voiced: Optional[bool] = None
    mods: frozenset = frozenset()
    height: Optional[int] = None
    back: Optional[int] = None
    rounded: Optional[bool] = None
    is_class: bool = False

    @property
    def long(self) -> bool:
        return "long" in self.mods

    @property
    def nasal(self) -> bool:
        return "nasal" in self.mods


def nfd(text: str) -> str:
    """Decompose diacritics so they read as modifiers, but keep ç whole: its cedilla is part of the letter."""
    return unicodedata.normalize("NFD", text).replace("c\u0327", "ç")


def strip_tone(token: str) -> tuple[str, bool]:
    tone = False
    if "<sup>" in token:
        new = re.sub(r"<sup>[0-9]+</sup>", "", token)
        tone = new != token
        token = new
    return token, tone


def parse_token(token: str) -> Optional[list[Seg]]:
    """Return the segments of one token, [] for zero, or None when the token is not plain IPA or a class."""
    token = token.strip()
    if token == "∅":
        return []
    token, _ = strip_tone(token)
    if "<" in token or "~" in token or not token:
        return None
    token = nfd(token)
    token = "".join(ch for ch in token if ch not in STRESS_MARKS)
    if token.startswith("*"):
        token = token[1:]
    features = None
    match = re.fullmatch(r"(.*?)\[([^\]]*)\]", token)
    if match:
        token, features = match.group(1), match.group(2)
    segs: list[dict] = []
    pending_prenasal = False
    i = 0
    while i < len(token):
        ch = token[i]
        if ch in PRENASAL:
            pending_prenasal = True
            i += 1
            continue
        if ch in SPACING_MODIFIERS or ch in COMBINING:
            if not segs:
                return None
            name = SPACING_MODIFIERS.get(ch) or COMBINING[ch]
            if name == "tie":
                segs[-1]["tie"] = True
            else:
                segs[-1]["mods"].add(name)
            i += 1
            continue
        if ch in CONSONANTS or ch in VOWELS or ch in CLASSES:
            prev = segs[-1] if segs else None
            if (prev is not None and prev["kind"] == "C" and not prev["is_class"] and not prev["affricate"]
                    and (prev.get("tie") or ch in AFFRICATE_TAILS.get(prev["base"], set()))
                    and not prev["mods"]):
                place, _, voiced = CONSONANTS[ch]
                prev["affricate"] = True
                prev["base"] += ch
                prev["place"] = place
                prev["manner"] = "affricate"
                prev["tie"] = False
                i += 1
                continue
            if ch in CLASSES:
                kind, place, manner, voiced = CLASSES[ch]
                seg = dict(kind=kind, base=ch, place=place, manner=manner, voiced=voiced, mods=set(),
                           is_class=True, affricate=False)
            elif ch in CONSONANTS:
                place, manner, voiced = CONSONANTS[ch]
                seg = dict(kind="C", base=ch, place=place, manner=manner, voiced=voiced, mods=set(),
                           is_class=False, affricate=False)
            else:
                height, back, rounded = VOWELS[ch]
                seg = dict(kind="V", base=ch, height=height, back=back, rounded=rounded, mods=set(),
                           is_class=False, affricate=False)
            if pending_prenasal:
                seg["mods"].add("prenasalized")
                pending_prenasal = False
            segs.append(seg)
            i += 1
            continue
        return None  # clicks, letters outside the table, prose
    if pending_prenasal or not segs:
        return None
    if features is not None:
        if len(segs) != 1:
            return None
        for feat in re.split(r"[,\s\u00a0]+", features):
            feat = feat.replace("\u00a0", "")
            if not feat:
                continue
            sign, name = feat[0], feat[1:]
            if sign not in "+-":
                return None
            if name in ("voice", "voiced"):
                segs[0]["voiced"] = sign == "+"
            elif name in ("nas", "nasal") and sign == "+":
                segs[0]["mods"].add("nasal")
            elif name == "long":
                if sign == "+":
                    segs[0]["mods"].add("long")
            elif name.endswith("tone") or name in ("stress", "stressed", "sibilant", "front", "back", "high",
                                                   "low", "round", "syllabic"):
                segs[0]["mods"].add(f"{sign}{name}")
            else:
                return None
    result = []
    for s in segs:
        mods = set(s["mods"])
        voiced = s.get("voiced")
        if s["kind"] == "C" and "voiceless" in mods:
            voiced = False
            mods.discard("voiceless")
        if s["kind"] == "C" and "voiced" in mods:
            voiced = True
            mods.discard("voiced")
        place = s.get("place")
        base = s["base"]
        if s["kind"] == "C" and base in ("k", "ɡ", "g") and "acute" in mods:
            place = "palatal"  # PIE palatovelars ḱ ɡ́
            base += "\u0301"
            mods.discard("acute")
        if s["kind"] == "C" and "dental" in mods and place == "alveolar":
            place = "dental"
        mods.discard("dental")
        if s["kind"] == "V" and s["is_class"]:
            result.append(Seg("V", s["base"], place=place, mods=frozenset(mods), is_class=True))
        elif s["kind"] == "V":
            result.append(Seg("V", s["base"], mods=frozenset(mods), height=s["height"], back=s["back"],
                              rounded=s["rounded"]))
        else:
            result.append(Seg("C", base, place=place, manner=s.get("manner"), voiced=voiced,
                              mods=frozenset(mods), is_class=s["is_class"]))
    return result


def is_glide(seg: Seg) -> bool:
    return seg.kind == "C" and seg.base in ("j", "w", "ɥ", "ɰ") and "long" not in seg.mods


def is_diphthong(segs: list[Seg]) -> bool:
    if len(segs) != 2:
        return False
    first, second = segs
    if first.kind == "V" and (second.kind == "V" or is_glide(second)):
        return not (first.is_class and second.is_class) and first.base != second.base
    return False


def obstruent(seg: Seg) -> bool:
    return seg.manner in ("stop", "affricate", "fricative", "lateral fricative", "obstruent", "implosive")


def sonorant(seg: Seg) -> bool:
    return seg.manner in ("nasal", "trill", "tap", "lateral", "approximant", "liquid", "sonorant")


def sibilant(seg: Seg) -> bool:
    return seg.base in ("s", "z", "ʃ", "ʒ", "ʂ", "ʐ", "ɕ", "ʑ") or (
        seg.manner == "affricate" and seg.base[-1] in ("s", "z", "ʃ", "ʒ", "ʂ", "ʐ", "ɕ", "ʑ"))


PLACE_GROUPS = {
    "bilabial": "labial", "labiodental": "labial", "dental": "coronal", "alveolar": "coronal",
    "retroflex": "retroflex", "postalveolar": "palatal region", "alveolopalatal": "palatal region",
    "palatal": "palatal region", "velar": "velar", "uvular": "uvular", "pharyngeal": "pharyngeal",
    "glottal": "glottal", "labiovelar": "labial-velar",
    "front": "front", "back": "back",
}


def same_place_group(a: str, b: str) -> bool:
    ga, gb = PLACE_GROUPS[a], PLACE_GROUPS[b]
    if "labial-velar" in (ga, gb):
        return {ga, gb} <= {"labial", "velar", "labial-velar"}
    return ga == gb


def palatal_region(seg: Seg) -> bool:
    return seg.place in PLACES_PALATAL or "palatalized" in seg.mods


# ---------------------------------------------------------------- contexts


@dataclass(frozen=True)
class Context:
    left: str
    right: str


def clean_context(alt: str) -> Optional[Context]:
    alt = alt.strip()
    if not alt:
        return None
    alt = alt.split(" ")[0].rstrip(",;.:)")
    if "_" not in alt:
        return None
    left, right = alt.split("_", 1)
    return Context(nfd(left), nfd(right))


def first_unit(text: str) -> Optional[str]:
    """First segment-sized unit of a context string read left to right (boundaries kept as themselves)."""
    text = "".join(ch for ch in text if ch not in STRESS_MARKS and ch not in "()")
    if not text:
        return None
    ch = text[0]
    if ch in "#$%":
        return ch
    if ch in "{":
        return None
    unit = ch
    for nxt in text[1:]:
        if nxt in SPACING_MODIFIERS or nxt in COMBINING:
            unit += nxt
        else:
            break
    return unit


def last_unit(text: str) -> Optional[str]:
    text = "".join(ch for ch in text if ch not in STRESS_MARKS and ch not in "()")
    if not text:
        return None
    i = len(text) - 1
    while i > 0 and (text[i] in SPACING_MODIFIERS or text[i] in COMBINING):
        i -= 1
    unit = text[i:]
    if unit[0] in "#$%":
        return unit[0]
    if unit[0] == "}":
        return None
    return unit


def unit_kind(unit: Optional[str]) -> Optional[str]:
    if unit is None:
        return None
    if unit in ("#", "$", "%"):
        return unit
    base = unit[0]
    if base in VOWELS or base in ("V", "E", "B", "M"):
        return "V"
    if base in CONSONANTS or base in CLASSES:
        return "C"
    return None


def positions(contexts: list[Context]) -> set[str]:
    """Positions named by the positive contexts of a line; 'unconditioned' when it has none."""
    if not contexts:
        return {"unconditioned"}
    result = set()
    for ctx in contexts:
        right_first, left_last = first_unit(ctx.right), last_unit(ctx.left)
        rk, lk = unit_kind(right_first), unit_kind(left_last)
        if rk == "#":
            result.add("word-final")
        if lk == "#":
            result.add("word-initial")
        if lk == "V" and rk == "V":
            result.add("intervocalic")
        if rk == "C" or rk == "%":
            result.add("before a consonant or in a coda")
        if lk == "C" and rk not in ("#",):
            result.add("after a consonant")
        if lk not in ("#", None) and rk not in ("#", None):
            result.add("word-medial")
        if not result:
            result.add("other context")
    return result


TRIGGER_CLASSES = [
    ("i, ɪ (close front)", lambda u: u[0] in "iɪı"),
    ("e, ɛ (mid front)", lambda u: u[0] in "eɛ"),
    ("æ (near-open front)", lambda u: u[0] == "æ"),
    ("y, ø, œ (front rounded)", lambda u: u[0] in "yøœʏ"),
    ("E (any front vowel)", lambda u: u[0] == "E"),
    ("j, ɥ (palatal glide)", lambda u: u[0] in "jɥ"),
    ("a, ɑ (open)", lambda u: u[0] in "aɑɐ"),
    ("back vowels", lambda u: u[0] in "uoɔʊɯɤʌɒ" or u[0] == "B"),
    ("central vowels", lambda u: u[0] in "əɨʉɘɜ"),
    ("V (any vowel)", lambda u: u[0] == "V"),
    ("consonant", lambda u: u[0] in CONSONANTS or u[0] in CLASSES),
    ("boundary", lambda u: u[0] in "#$%"),
]


def trigger_class(unit: Optional[str]) -> Optional[str]:
    if unit is None:
        return None
    for name, test in TRIGGER_CLASSES:
        if test(unit):
            return name
    return "other"


# ---------------------------------------------------------------- data


@dataclass
class Section:
    number: str
    title: str
    group: str
    source: str


@dataclass
class Pair:
    section: Section
    source: str  # token before the arrow
    target: str  # token after the arrow
    display: str
    contexts: list[Context]


@dataclass
class Data:
    groups: dict[str, str] = field(default_factory=dict)
    sections: list[Section] = field(default_factory=list)
    lines_by_group: Counter = field(default_factory=Counter)
    excluded_lines: Counter = field(default_factory=Counter)
    most_wanted: list[tuple[str, str]] = field(default_factory=list)
    attributions: dict[str, str] = field(default_factory=dict)
    pairs: list[Pair] = field(default_factory=list)
    chains: list[tuple[Section, list[str], str]] = field(default_factory=list)


def section_source(title: str) -> str:
    if " to " in title:
        return title.split(" to ", 1)[0].strip()
    return title.strip()


def pair_alternatives(src: str, dst: str) -> list[tuple[str, str]]:
    sa, da = src.split("\x03"), dst.split("\x03")
    if len(sa) == len(da):
        return list(zip(sa, da))
    return [(s, d) for s in sa for d in da]


def load(path: Path) -> Data:
    data = Data()
    current: Optional[Section] = None
    for raw in path.read_text(encoding="utf-8").split("\n"):
        if raw.startswith("s "):
            _, numbered = raw[2:].split("\x01")
            number, title = numbered.split(" ", 1)
            group = number.split(".")[0]
            if "." not in number:
                data.groups[group] = title
            current = Section(number, title, group, section_source(title))
            data.sections.append(current)
        elif raw.startswith("c "):
            fields = raw[2:].split("\x01")
            if len(fields) != 5:
                raise ValueError(f"change line with {len(fields)} fields: {raw[:80]!r}")
            assert current is not None
            if current.group in EXCLUDED_GROUPS:
                data.excluded_lines[current.group] += 1
                if current.group == "47":
                    data.most_wanted.append((current.title, fields[1]))
                continue
            data.lines_by_group[current.group] += 1
            _, display, src_field, dst_field, ctx_field = fields
            positive = ctx_field.split("\x02")[0]
            contexts = [c for c in (clean_context(a) for a in positive.split("\x03")) if c is not None]
            srcs, dsts = src_field.split("\x02"), dst_field.split("\x02")
            if len(srcs) != len(dsts):
                raise ValueError(f"unaligned change line: {display!r}")
            for src, dst in zip(srcs, dsts):
                for s, d in pair_alternatives(src, dst):
                    data.pairs.append(Pair(current, s.strip(), d.strip(), display, contexts))
            if display.count("→") >= 2 and len(srcs) >= 2:
                data.chains.append((current, list(zip(srcs, dsts)), display))
        elif raw and raw[0] not in "#STR<>":
            raise ValueError(f"unknown line type: {raw[:40]!r}")
    return data


# ---------------------------------------------------------------- classification


def consonant_tags(a: Seg, b: Seg) -> set[str]:
    tags = set()
    am, bm = a.manner, b.manner
    if a.voiced is not None and b.voiced is not None and a.voiced != b.voiced:
        if "glottal" in (a.place, b.place):
            pass  # h and ʔ have no voiced partner in most systems; the place change carries the information
        elif not (sonorant(a) or sonorant(b)):
            tags.add("voicing" if b.voiced else "devoicing")
        elif sonorant(a) and sonorant(b) and am == bm:
            tags.add("sonorant voicing" if b.voiced else "sonorant devoicing")
    if am and bm and am != bm:
        if am in ("stop", "implosive") and bm == "fricative":
            tags.add("stop > fricative")
        elif am in ("stop", "implosive") and bm == "affricate":
            tags.add("stop > affricate")
        elif am == "affricate" and bm == "fricative":
            tags.add("affricate > fricative")
        elif am == "affricate" and bm == "stop":
            tags.add("affricate > stop")
        elif am in ("fricative", "lateral fricative") and bm == "stop":
            tags.add("fricative > stop")
        elif am == "fricative" and bm == "affricate":
            tags.add("fricative > affricate")
        elif obstruent(a) and sonorant(b) and bm != "nasal":
            tags.add("obstruent > approximant, tap or liquid")
        elif sonorant(a) and am != "nasal" and obstruent(b):
            tags.add("approximant or liquid > obstruent")
        elif am == "nasal" and obstruent(b):
            tags.add("nasal > oral consonant")
        elif obstruent(a) and bm == "nasal":
            tags.add("oral consonant > nasal")
        elif {am, bm} <= {"trill", "tap", "lateral", "approximant", "liquid", "nasal"}:
            if am in ("trill", "tap") and bm == "lateral" or am == "lateral" and bm in ("trill", "tap"):
                tags.add("r and l interchange")
            elif bm == "approximant" and am != "nasal":
                tags.add("liquid > glide")
            else:
                tags.add("other sonorant change")
        else:
            tags.add("other manner change")
    if a.base in ("θ", "ð") and b.base in ("s", "z"):
        tags.add("θ, ð > s, z")
    elif a.base in ("s", "z") and b.base in ("θ", "ð"):
        tags.add("s, z > θ, ð")
    if a.base in ("s", "z") and b.base in ("r", "ɾ", "ɹ"):
        tags.add("rhotacism (s, z > r)")
    if b.place == "glottal" and a.place not in (None, "glottal"):
        tags.add("debuccalization (> h, ɦ, ʔ)")
    if a.place == "glottal" and b.place not in (None, "glottal"):
        tags.add("glottal > oral consonant")
    if not palatal_region(a) and palatal_region(b) and a.place is not None:
        tags.add("palatalization")
    elif a.place in ("velar",) and b.place in ("alveolar", "dental") and sibilant(b) and "palatalized" not in a.mods:
        tags.add("palatalization")  # velar > ts, s: the coronal outcome of velar palatalization
    if palatal_region(a) and not palatal_region(b) and b.place is not None:
        tags.add("depalatalization")
    if (a.place and b.place and not same_place_group(a.place, b.place)
            and not palatal_region(a) and not palatal_region(b)
            and not (tags & {"palatalization", "depalatalization", "debuccalization (> h, ɦ, ʔ)",
                             "glottal > oral consonant"})):
        tags.add("other place change")
    for mod, gain, loss in (("long", "gemination", "degemination"),
                            ("labialized", "labialization", "delabialization"),
                            ("aspirated", "aspiration", "deaspiration"),
                            ("breathy", "breathy voice gained", "breathy voice lost"),
                            ("ejective", "ejective gained", "ejective lost"),
                            ("pharyngealized", "pharyngealization gained", "pharyngealization lost"),
                            ("prenasalized", "prenasalization gained", "prenasalization lost")):
        if mod in b.mods and mod not in a.mods:
            tags.add(gain)
        elif mod in a.mods and mod not in b.mods:
            tags.add(loss)
    return tags


def vowel_tags(a: Seg, b: Seg) -> set[str]:
    tags = set()
    if a.is_class or b.is_class:
        if a.base == b.base:
            pass
        else:
            return {"other vowel change"}
    else:
        if b.base == "ə" and a.base != "ə":
            tags.add("reduction to ə")
        if b.height > a.height:
            tags.add("raising")
        elif b.height < a.height:
            tags.add("lowering")
        if b.back < a.back:
            tags.add("fronting")
        elif b.back > a.back:
            tags.add("backing")
        if b.rounded and not a.rounded:
            tags.add("rounding")
        elif a.rounded and not b.rounded:
            tags.add("unrounding")
    if b.long and not a.long:
        tags.add("lengthening")
    elif a.long and not b.long:
        tags.add("shortening")
    if b.nasal and not a.nasal:
        tags.add("vowel nasalization")
    elif a.nasal and not b.nasal:
        tags.add("vowel denasalization")
    return tags


def classify(pair: Pair) -> tuple[set[str], set[str]]:
    """Return (kinds, positions) for one pair; kinds is empty when the pair cannot be read."""
    a, b = parse_token(pair.source), parse_token(pair.target)
    if a is None or b is None:
        return set(), set()
    pos = positions(pair.contexts)
    if a == b:
        return set(), pos
    if len(a) == 1 and not b:
        return ({"vowel loss"} if a[0].kind == "V" else {"consonant loss"}), pos
    if not a and len(b) == 1:
        return ({"vowel insertion"} if b[0].kind == "V" else {"consonant insertion"}), pos
    if len(a) == 1 and len(b) == 1:
        x, y = a[0], b[0]
        if x.kind == "C" and y.kind == "C":
            return consonant_tags(x, y), pos
        if x.kind == "V" and y.kind == "V":
            return vowel_tags(x, y), pos
        if x.kind == "C" and y.kind == "V":
            return {"consonant > vowel (vocalization)"}, pos
        return {"vowel > consonant (glide formation)"}, pos
    if is_diphthong(a) and len(b) == 1 and b[0].kind == "V":
        return {"monophthongization"}, pos
    if len(a) == 1 and a[0].kind == "V" and is_diphthong(b):
        return {"diphthongization"}, pos
    if is_diphthong(a) and is_diphthong(b):
        return {"diphthong > other diphthong"}, pos
    if len(a) >= 2 and len(b) == len(a) and sorted(map(repr, a)) == sorted(map(repr, b)):
        return {"metathesis"}, pos
    if len(a) >= 2 and all(s.kind == "C" for s in a):
        if len(b) == 1 and b[0].long and any(s.base == b[0].base for s in a):
            return {"cluster > geminate (assimilation)"}, pos
        if len(b) == 1 and any(repr(s) == repr(b[0]) for s in a):
            return {"cluster reduction"}, pos
        if len(b) == len(a) and sum(repr(x) != repr(y) for x, y in zip(a, b)) == 1:
            return {"change inside a cluster"}, pos
        return {"other cluster change"}, pos
    return {"other sequence change"}, pos


# ---------------------------------------------------------------- tallies


class Tally:
    """Counts a key once per section, once per source stage and once per group."""

    def __init__(self):
        self.sections = defaultdict(set)
        self.sources = defaultdict(set)
        self.groups = defaultdict(set)

    def add(self, key, section: Section):
        self.sections[key].add(section.number)
        self.sources[key].add((section.group, section.source))
        self.groups[key].add(section.group)

    def row(self, key) -> tuple[int, int, int]:
        return len(self.sections.get(key, ())), len(self.sources.get(key, ())), len(self.groups.get(key, ()))

    def keys(self):
        return self.sections.keys()


def pct(n: int, total: int) -> str:
    return f"{100 * n / total:.1f}%" if total else "-"


def md_table(header: list[str], rows: list[list]) -> str:
    out = ["| " + " | ".join(header) + " |", "| " + " | ".join("---" for _ in header) + " |"]
    for r in rows:
        out.append("| " + " | ".join(str(c) for c in r) + " |")
    return "\n".join(out)


def esc(text: str) -> str:
    text = re.sub(r"<[^>]+>", "", text)
    return text.replace("|", "\\|").replace("\n", " ")


@dataclass
class Classified:
    pair: Pair
    kinds: set[str]
    pos: set[str]
    src: Optional[list[Seg]]
    dst: Optional[list[Seg]]


def single(segs: Optional[list[Seg]]) -> Optional[Seg]:
    return segs[0] if segs is not None and len(segs) == 1 else None


# Exact pairs and their reverses shown in the asymmetry table: (label, test for the forward direction).
def base_is(seg: Optional[Seg], bases: set[str], allow: set[str] = frozenset()) -> bool:
    return seg is not None and not seg.is_class and seg.base in bases and set(seg.mods) <= set(allow)


PLAIN = frozenset()


def directional_tests():
    """(label forward, label reverse, forward test, reverse test); each test takes (src seg, dst seg, item)."""
    def pair_test(srcs, dsts, mods=PLAIN):
        return lambda s, d, c: base_is(s, srcs, mods) and base_is(d, dsts, mods) and (
            s.mods == d.mods if mods is PLAIN else True)

    def rev(test_maker, srcs, dsts, mods=PLAIN):
        return test_maker(dsts, srcs, mods)

    def voicing_in(position, to_voiced):
        def test(s, d, c):
            return (s is not None and d is not None and s.kind == d.kind == "C" and obstruent(s) and obstruent(d)
                    and "prenasalized" not in s.mods | d.mods and s.voiced is (not to_voiced) and d.voiced is to_voiced and s.manner == d.manner
                    and (s.place == d.place or s.place is None or d.place is None) and position in c.pos)
        return test

    rows = []
    specs = [
        ("k > tʃ", "tʃ > k", {"k"}, {"tʃ"}),
        ("ɡ > dʒ", "dʒ > ɡ", {"ɡ", "g"}, {"dʒ"}),
        ("k > ts", "ts > k", {"k"}, {"ts"}),
        ("t > tʃ", "tʃ > t", {"t"}, {"tʃ"}),
        ("t > ts", "ts > t", {"t"}, {"ts"}),
        ("k > c", "c > k", {"k"}, {"c"}),
        ("p > f", "f > p", {"p"}, {"f"}),
        ("p > ɸ", "ɸ > p", {"p"}, {"ɸ"}),
        ("b > v", "v > b", {"b"}, {"v"}),
        ("b > β", "β > b", {"b"}, {"β"}),
        ("t > θ", "θ > t", {"t"}, {"θ"}),
        ("d > ð", "ð > d", {"d"}, {"ð"}),
        ("k > x", "x > k", {"k"}, {"x"}),
        ("ɡ > ɣ", "ɣ > ɡ", {"ɡ", "g"}, {"ɣ"}),
        ("s > h", "h > s", {"s"}, {"h"}),
        ("f > h", "h > f", {"f"}, {"h"}),
        ("ɸ > h", "h > ɸ", {"ɸ"}, {"h"}),
        ("θ > h", "h > θ", {"θ"}, {"h"}),
        ("x > h", "h > x", {"x"}, {"h"}),
        ("θ > f", "f > θ", {"θ"}, {"f"}),
        ("θ > s", "s > θ", {"θ"}, {"s"}),
        ("x > f", "f > x", {"x"}, {"f"}),
        ("s > ʃ", "ʃ > s", {"s"}, {"ʃ"}),
        ("tʃ > ʃ", "ʃ > tʃ", {"tʃ"}, {"ʃ"}),
        ("ts > s", "s > ts", {"ts"}, {"s"}),
        ("dʒ > ʒ", "ʒ > dʒ", {"dʒ"}, {"ʒ"}),
        ("j > dʒ", "dʒ > j", {"j"}, {"dʒ"}),
        ("w > v", "v > w", {"w"}, {"v"}),
        ("w > ɡʷ", "ɡʷ > w", {"w"}, set()),
        ("kʷ > p", "p > kʷ", set(), {"p"}),
        ("l > r", "r > l", {"l"}, {"r", "ɾ"}),
        ("s > r", "r > s", {"s"}, {"r", "ɾ"}),
        ("n > ŋ", "ŋ > n", {"n"}, {"ŋ"}),
        ("m > n", "n > m", {"m"}, {"n"}),
        ("d > l", "l > d", {"d"}, {"l"}),
        ("d > ɾ", "ɾ > d", {"d"}, {"ɾ"}),
        ("q > ʔ", "ʔ > q", {"q"}, {"ʔ"}),
        ("k > ʔ", "ʔ > k", {"k"}, {"ʔ"}),
        ("t > ʔ", "ʔ > t", {"t"}, {"ʔ"}),
    ]
    for fwd, back, srcs, dsts in specs:
        if fwd == "w > ɡʷ":
            f = lambda s, d, c: base_is(s, {"w"}) and d is not None and d.base in ("ɡ", "g") and \
                d.mods == frozenset({"labialized"})
            r = lambda s, d, c: base_is(d, {"w"}) and s is not None and s.base in ("ɡ", "g") and \
                s.mods == frozenset({"labialized"})
        elif fwd == "kʷ > p":
            f = lambda s, d, c: s is not None and s.base == "k" and s.mods == frozenset({"labialized"}) and \
                base_is(d, {"p"})
            r = lambda s, d, c: d is not None and d.base == "k" and d.mods == frozenset({"labialized"}) and \
                base_is(s, {"p"})
        else:
            f = pair_test(srcs, dsts)
            r = rev(pair_test, srcs, dsts)
        rows.append((fwd, back, f, r))
    def class_test(src_ok, dst_ok):
        return lambda s, d, c: s is not None and d is not None and not s.is_class and not d.is_class \
            and src_ok(s) and dst_ok(d)

    velar_stop = lambda x: x.place == "velar" and x.manner == "stop"
    coronal_stop = lambda x: x.place in ("dental", "alveolar") and x.manner == "stop"
    palatal_af = lambda x: x.place in PLACES_PALATAL and x.manner in ("affricate", "fricative")
    labial_stop = lambda x: x.place in PLACES_LABIAL and x.manner == "stop"
    labial_fric = lambda x: x.place in PLACES_LABIAL and x.manner == "fricative"
    alveolar_sib = lambda x: x.base in ("s", "z")
    glottal_fric = lambda x: x.base in ("h", "ɦ")
    rows.append(("any velar stop > palatal-region affricate or fricative",
                 "any palatal-region affricate or fricative > velar stop",
                 class_test(velar_stop, palatal_af), class_test(palatal_af, velar_stop)))
    rows.append(("any dental/alveolar stop > palatal-region affricate or fricative",
                 "any palatal-region affricate or fricative > dental/alveolar stop",
                 class_test(coronal_stop, palatal_af), class_test(palatal_af, coronal_stop)))
    rows.append(("any labial stop > labial fricative", "any labial fricative > labial stop",
                 class_test(labial_stop, labial_fric), class_test(labial_fric, labial_stop)))
    rows.append(("s, z (any marks) > h, ɦ", "h, ɦ > s, z (any marks)",
                 class_test(alveolar_sib, glottal_fric), class_test(glottal_fric, alveolar_sib)))
    rows.append(("voiceless > voiced obstruent between vowels", "voiced > voiceless obstruent between vowels",
                 voicing_in("intervocalic", True), voicing_in("intervocalic", False)))
    rows.append(("voiced > voiceless obstruent word-finally", "voiceless > voiced obstruent word-finally",
                 voicing_in("word-final", False), voicing_in("word-final", True)))
    rows.append(("voiceless > voiced obstruent, any context", "voiced > voiceless obstruent, any context",
                 lambda s, d, c: "voicing" in c.kinds, lambda s, d, c: "devoicing" in c.kinds))
    rows.append(("consonant loss", "consonant insertion",
                 lambda s, d, c: "consonant loss" in c.kinds, lambda s, d, c: "consonant insertion" in c.kinds))
    rows.append(("vowel loss", "vowel insertion",
                 lambda s, d, c: "vowel loss" in c.kinds, lambda s, d, c: "vowel insertion" in c.kinds))
    rows.append(("h > ∅", "∅ > h", lambda s, d, c: base_is(s, {"h"}) and c.dst == [],
                 lambda s, d, c: c.src == [] and base_is(d, {"h"})))
    rows.append(("ʔ > ∅", "∅ > ʔ", lambda s, d, c: base_is(s, {"ʔ"}) and c.dst == [],
                 lambda s, d, c: c.src == [] and base_is(d, {"ʔ"})))
    for fwd, back in (("stop > fricative", "fricative > stop"), ("affricate > fricative", "fricative > affricate"),
                      ("degemination", "gemination"), ("deaspiration", "aspiration"),
                      ("delabialization", "labialization"), ("ejective lost", "ejective gained"),
                      ("monophthongization", "diphthongization"), ("raising", "lowering"),
                      ("fronting", "backing"), ("shortening", "lengthening"), ("unrounding", "rounding"),
                      ("vowel nasalization", "vowel denasalization"), ("palatalization", "depalatalization"),
                      ("debuccalization (> h, ɦ, ʔ)", "glottal > oral consonant"),
                      ("obstruent > approximant, tap or liquid", "approximant or liquid > obstruent")):
        rows.append((fwd, back, (lambda k: lambda s, d, c: k in c.kinds)(fwd),
                     (lambda k: lambda s, d, c: k in c.kinds)(back)))
    return rows


def build(data: Data) -> str:
    items = []
    for p in data.pairs:
        kinds, pos = classify(p)
        items.append(Classified(p, kinds, pos, parse_token(p.source), parse_token(p.target)))

    out: list[str] = []
    w = out.append
    w("# Index Diachronica v.10.2: counts of sound changes by kind")
    w("")
    w("Generated by `sound_change_counts.py` from chridd's machine-readable conversion (`html/diachronica-data`, "
      "Bitbucket chridd/diachronica, commit 0d8a9790d102ea7ed753f37eeaabaf5bc034397b). Index Diachronica is "
      "licensed CC BY-NC-SA 3.0 (its section 2). Do not edit by hand; rerun the script.")
    w("")
    w("Unit: a segment pair (from > to) counted once per section. *sections* = sections listing it; *sources* = "
      "distinct source stages (sibling sections such as \"Proto-X to A\" and \"Proto-X to B\" count once); "
      "*groups* = top-level groups of the Index (a lower bound on independent events; some groups are disputed "
      "macro-families such as Altaic or Macro-Pama-Nyungan). Sections 1-5 (front matter), 46 (vowel shifts "
      "cross-listed from other sections) and 47 (\"Most-Wanted Sound Changes\", a list of curiosities) are "
      "left out.")
    w("")

    # ---- dataset summary
    counted_sections = {s.number for s in data.sections if s.group not in EXCLUDED_GROUPS}
    sections_with_changes = {c.pair.section.number for c in items}
    unique_items = {}
    for c in items:
        unique_items.setdefault((c.pair.section.number, c.pair.source, c.pair.target), c)
    readable = [c for c in unique_items.values() if c.src is not None and c.dst is not None]
    classified = [c for c in unique_items.values() if c.kinds]
    w("## 1. Dataset")
    w("")
    total_lines = sum(data.lines_by_group.values())
    w(f"- Change lines counted: {total_lines:,}; left out: "
      + ", ".join(f"group {g} {data.groups.get(g, '')}: {n}" for g, n in sorted(data.excluded_lines.items(),
                                                                                key=lambda x: int(x[0])))
      + ".")
    w(f"- Sections in the counted groups: {len(counted_sections):,}; with at least one change line: "
      f"{len(sections_with_changes):,}. Groups: {len({c.pair.section.group for c in items})}.")
    w(f"- Segment pairs, once per section: {len(unique_items):,}. Both sides readable as IPA or a class letter: "
      f"{len(readable):,} ({pct(len(readable), len(unique_items))}); given a kind below: {len(classified):,} "
      f"({pct(len(classified), len(unique_items))}). The rest hold indexed reconstructions (s₁, h₂), variants "
      f"with ~, tone numbers on consonants, clicks or prose.")
    w("")
    wiki = sorted(n for n in sections_with_changes if "wikipedia" in data.attributions.get(n, "").lower())
    bare = sorted(n for n in sections_with_changes
                  if not re.search(r"\b(from|citing|cites|cited|source)\b", data.attributions.get(n, ""), re.I))
    w(f"- Provenance (each section's attribution line in data.txt): {len(wiki)} of {len(sections_with_changes)} "
      f"sections ({pct(len(wiki), len(sections_with_changes))}) cite Wikipedia among their sources; "
      f"{len(bare)} name only a contributor and no source ("
      + ", ".join(bare) + ").")
    w("")
    w("Change lines and sections by group (the Index's own top-level grouping):")
    w("")
    sec_by_group = Counter(s.group for s in data.sections if s.group not in EXCLUDED_GROUPS
                           and s.number in sections_with_changes)
    pairs_by_group = Counter(k[0].split(".")[0] for k in unique_items)
    rows = []
    for g in sorted(data.lines_by_group, key=lambda g: (-data.lines_by_group[g], int(g))):
        rows.append([data.groups[g], sec_by_group[g], data.lines_by_group[g], pct(data.lines_by_group[g], total_lines),
                     pairs_by_group[g], pct(pairs_by_group[g], len(unique_items))])
    w(md_table(["Group", "Sections", "Change lines", "Share of lines", "Pairs", "Share of pairs"], rows))
    w("")

    # ---- kinds overall
    kinds_tally = Tally()
    kind_examples = defaultdict(list)
    for c in classified:
        for k in c.kinds:
            kinds_tally.add(k, c.pair.section)
            if len(kind_examples[k]) < 3:
                kind_examples[k].append(f"{c.pair.source} > {c.pair.target if c.pair.target else '∅'}")
    w("## 2. Kinds of change")
    w("")
    w("A pair can carry several kinds (k > ɣ is both stop > fricative and voicing), so the column does not add up. "
      "Share = share of the "
      f"{len(sections_with_changes):,} sections with change lines that list the kind at least once.")
    w("")
    rows = []
    for k in sorted(kinds_tally.keys(), key=lambda k: (-kinds_tally.row(k)[0], k)):
        s, src, g = kinds_tally.row(k)
        rows.append([k, s, pct(s, len(sections_with_changes)), src, g, esc("; ".join(kind_examples[k]))])
    w(md_table(["Kind", "Sections", "Share of sections", "Sources", "Groups", "First examples"], rows))
    w("")

    # ---- lenition / fortition cover
    lenition = {"stop > fricative", "affricate > fricative", "obstruent > approximant, tap or liquid",
                "debuccalization (> h, ɦ, ʔ)", "degemination", "consonant loss", "voicing"}
    fortition = {"fricative > stop", "fricative > affricate", "approximant or liquid > obstruent",
                 "glottal > oral consonant", "gemination", "consonant insertion", "devoicing"}
    w("Cover terms (a section counts once if it lists any member):")
    w("")
    cover = Tally()
    for c in classified:
        if c.kinds & lenition:
            cover.add("lenition", c.pair.section)
        if c.kinds & fortition:
            cover.add("fortition", c.pair.section)
        if c.kinds & (lenition - {"voicing", "consonant loss"}):
            cover.add("lenition without voicing and loss", c.pair.section)
        if c.kinds & (fortition - {"devoicing", "consonant insertion"}):
            cover.add("fortition without devoicing and insertion", c.pair.section)
    rows = []
    for k, members in (("lenition", lenition), ("fortition", fortition),
                       ("lenition without voicing and loss", lenition - {"voicing", "consonant loss"}),
                       ("fortition without devoicing and insertion", fortition - {"devoicing", "consonant insertion"})):
        s, src, g = cover.row(k)
        rows.append([k, ", ".join(sorted(members)), s, pct(s, len(sections_with_changes)), src, g])
    w(md_table(["Cover", "Members", "Sections", "Share", "Sources", "Groups"], rows))
    w("")

    # ---- directional asymmetries
    w("## 3. A change and its reverse")
    w("")
    w("Exact pairs ignore length, labialization and other marks unless named: \"k > tʃ\" is plain k to plain tʃ. "
      "Voicing rows need the same manner on both sides and a context naming the position (any of the line's "
      "contexts). Ratio = forward sections / reverse sections.")
    w("")
    tests = directional_tests()
    dir_tally = Tally()
    dir_examples = defaultdict(list)
    for c in readable:
        s, d = single(c.src), single(c.dst)
        for fwd, back, f, r in tests:
            for label, test in ((fwd, f), (back, r)):
                if test(s, d, c):
                    dir_tally.add(label, c.pair.section)
                    dir_examples[label].append(c)
    rows = []
    rare_rows = []
    for fwd, back, _, _ in tests:
        fs, fsrc, fg = dir_tally.row(fwd)
        bs, bsrc, bg = dir_tally.row(back)
        ratio = f"{fs / bs:.1f}" if bs else ("-" if not fs else "no reverse")
        rows.append([fwd, fs, fsrc, fg, back, bs, bsrc, bg, ratio])
        for label in (fwd, back):
            if 0 < dir_tally.row(label)[2] <= RARE_GROUP_LIMIT or label in ALWAYS_LISTED:
                rare_rows.append(label)
    w(md_table(["Change", "Sections", "Sources", "Groups", "Reverse", "Sections", "Sources", "Groups",
                "Ratio (sections)"], rows))
    w("")
    w("Groups behind the asymmetries the article asks about (sections in parentheses):")
    w("")
    for fwd, back in (("k > tʃ", "tʃ > k"), ("any velar stop > palatal-region affricate or fricative",
                                             "any palatal-region affricate or fricative > velar stop"),
                      ("p > f", "f > p"), ("any labial stop > labial fricative", "any labial fricative > labial stop"),
                      ("voiceless > voiced obstruent between vowels", "voiced > voiceless obstruent between vowels"),
                      ("voiced > voiceless obstruent word-finally", "voiceless > voiced obstruent word-finally"),
                      ("s > h", "h > s"), ("s, z (any marks) > h, ɦ", "h, ɦ > s, z (any marks)")):
        for label in (fwd, back):
            per_group = Counter(data.groups[c.pair.section.group] for c in
                                {(c.pair.section.number): c for c in dir_examples[label]}.values())
            listed = ", ".join(f"{g} ({n})" for g, n in sorted(per_group.items(), key=lambda x: (-x[1], x[0])))
            w(f"- {label}: {listed if listed else 'none'}")
    w("")
    w(f"Every attestation of the rows above that occur in {RARE_GROUP_LIMIT} groups or fewer, and of "
      + ", ".join(ALWAYS_LISTED) + " (sections):")
    w("")
    for label in rare_rows:
        seen = set()
        lines = []
        for c in dir_examples[label]:
            if c.pair.section.number in seen:
                continue
            seen.add(c.pair.section.number)
            lines.append(f"{c.pair.section.number} {esc(c.pair.section.title)}")
        limit = len(lines) if label in ALWAYS_LISTED else EXAMPLE_LIMIT
        w(f"- **{label}**: " + " · ".join(lines[:limit]) + (" · …" if len(lines) > limit else ""))
    w("")

    # ---- palatalization
    w("## 4. Palatalization")
    w("")
    w("Broad tag: a non-palatal consonant becomes postalveolar, alveolo-palatal or palatal, gains ʲ, or a velar "
      "becomes an alveolar sibilant (k > ts, s). This includes unconditioned shifts such as s > ʃ and l > j. "
      "Narrow tag (the sense of the typological surveys): the broad tag plus a front vowel or palatal glide "
      "right before or after the sound in one of the line's contexts. PIE palatovelars (ḱ, ɡ́) count as palatal, "
      "so satem ḱ > s is in neither.")
    w("")
    pal = [c for c in classified if "palatalization" in c.kinds]
    front_triggers = ["i, ɪ (close front)", "e, ɛ (mid front)", "æ (near-open front)", "y, ø, œ (front rounded)",
                      "E (any front vowel)", "j, ɥ (palatal glide)"]

    def place_group(seg: Seg) -> str:
        if seg.place is None:
            return "class letter"
        return {"labial": "labial", "coronal": "dental/alveolar", "labial-velar": "labial-velar (w)"}.get(
            PLACE_GROUPS[seg.place], PLACE_GROUPS[seg.place])

    def outcome_of(d: Seg) -> str:
        if d.place in PLACES_PALATAL:
            return f"{d.manner} in the palatal region"
        if "palatalized" in d.mods:
            return "secondary palatalization (Cʲ)"
        return f"alveolar sibilant {d.manner}"

    narrow = []
    sides = Tally()
    for c in pal:
        right = {trigger_class(first_unit(ctx.right)) for ctx in c.pair.contexts}
        left = {trigger_class(last_unit(ctx.left)) for ctx in c.pair.contexts}
        r_front, l_front = bool(right & set(front_triggers)), bool(left & set(front_triggers))
        if r_front or l_front:
            narrow.append((c, right & set(front_triggers), left & set(front_triggers)))
            sides.add("front vocoid after the sound" if r_front and not l_front else
                      "front vocoid before the sound" if l_front and not r_front else "both sides",
                      c.pair.section)
    broad_sections = {c.pair.section.number for c in pal}
    narrow_sections = {c.pair.section.number for c, _, _ in narrow}
    w(md_table(["Measure", "Sections", "Share of sections", "Groups"], [
        ["broad", len(broad_sections), pct(len(broad_sections), len(sections_with_changes)),
         len({c.pair.section.group for c in pal})],
        ["narrow (front vowel or glide in the context)", len(narrow_sections),
         pct(len(narrow_sections), len(sections_with_changes)), len({c.pair.section.group for c, _, _ in narrow})],
    ]))
    w("")
    w("Narrow palatalization: which consonants undergo it (share of the narrow sections):")
    w("")
    by_place = Tally()
    by_manner = Tally()
    outcome = Tally()
    for c, _, _ in narrow:
        sgl, dst = single(c.src), single(c.dst)
        by_place.add(place_group(sgl), c.pair.section)
        by_manner.add(sgl.manner or "class letter", c.pair.section)
        outcome.add(outcome_of(dst), c.pair.section)
    for title, tally in (("Place", by_place), ("Manner", by_manner), ("Outcome", outcome)):
        rows = [[k, *tally.row(k), pct(tally.row(k)[0], len(narrow_sections))]
                for k in sorted(tally.keys(), key=lambda k: (-tally.row(k)[0], k))]
        w(md_table([title, "Sections", "Sources", "Groups", "Share of narrow sections"], rows))
        w("")
    w("Narrow palatalization: place of the consonant against the front vocoid in the context (sections; a "
      "section counts in every cell its lines name):")
    w("")
    cross = Tally()
    for c, rf, lf in narrow:
        pg = place_group(single(c.src))
        for t in rf | lf:
            cross.add((pg, t), c.pair.section)
    place_rows = sorted({k[0] for k in cross.keys()}, key=lambda g: (-by_place.row(g)[0], g))
    rows = [[pg] + [cross.row((pg, t))[0] for t in front_triggers] for pg in place_rows]
    w(md_table(["Place"] + front_triggers, rows))
    w("")
    rows = [[k, *sides.row(k)] for k in sorted(sides.keys(), key=lambda k: (-sides.row(k)[0], k))]
    w(md_table(["Side of the front vocoid", "Sections", "Sources", "Groups"], rows))
    w("")
    w("Broad palatalization of velar stops (k, ɡ with any marks), by outcome and by the following sound "
      "(\"none given\" = unconditioned or conditioned in prose):")
    w("")
    vel_out = Tally()
    vel = Tally()
    vel_sections = set()
    for c in pal:
        sgl, dst = single(c.src), single(c.dst)
        if sgl.place == "velar" and sgl.manner == "stop":
            vel_sections.add(c.pair.section.number)
            vel_out.add(outcome_of(dst), c.pair.section)
            if not c.pair.contexts:
                vel.add("none given", c.pair.section)
            for ctx in c.pair.contexts:
                r = trigger_class(first_unit(ctx.right))
                vel.add(r if r else "none given", c.pair.section)
    for title, tally in (("Outcome", vel_out), ("Following sound", vel)):
        rows = [[k, *tally.row(k), pct(tally.row(k)[0], len(vel_sections))]
                for k in sorted(tally.keys(), key=lambda k: (-tally.row(k)[0], k))]
        w(md_table([title, "Sections", "Sources", "Groups", f"Share of {len(vel_sections)} sections"], rows))
        w("")
    w("Velar palatalizations whose only named contexts are open or back vowels (sections, with the pair):")
    w("")
    seen = set()
    for c in pal:
        sgl = single(c.src)
        if not (sgl.place == "velar" and sgl.manner == "stop") or not c.pair.contexts:
            continue
        right = {trigger_class(first_unit(ctx.right)) for ctx in c.pair.contexts}
        if right and right <= {"a, ɑ (open)", "back vowels", "central vowels"}:
            target = c.pair.target if c.pair.target else "∅"
            key = (c.pair.section.number, c.pair.source, target)
            if key not in seen:
                seen.add(key)
                w(f"- {c.pair.section.number} {esc(c.pair.section.title)}: {esc(c.pair.source)} > {esc(target)}")
    w("")
    w("Other place changes (not palatal, glottal or within one place group), by direction:")
    w("")
    place_moves = Tally()
    for c in classified:
        if "other place change" in c.kinds:
            sgl, dst = single(c.src), single(c.dst)
            place_moves.add(f"{place_group(sgl)} > {place_group(dst)}", c.pair.section)
    rows = [[k, *place_moves.row(k)] for k in sorted(place_moves.keys(), key=lambda k: (-place_moves.row(k)[0], k))]
    w(md_table(["Direction", "Sections", "Sources", "Groups"], rows[:20]))
    w("")

    # ---- lenition paths
    w("## 5. Lenition paths")
    w("")
    steps = [
        ("p > f or ɸ", lambda s, d, c: base_is(s, {"p"}) and base_is(d, {"f", "ɸ"})),
        ("f or ɸ > h", lambda s, d, c: base_is(s, {"f", "ɸ"}) and base_is(d, {"h", "ɦ"})),
        ("h > ∅", lambda s, d, c: base_is(s, {"h", "ɦ"}) and c.dst == []),
        ("t > θ", lambda s, d, c: base_is(s, {"t"}) and base_is(d, {"θ"})),
        ("θ > h", lambda s, d, c: base_is(s, {"θ"}) and base_is(d, {"h", "ɦ"})),
        ("s > h", lambda s, d, c: base_is(s, {"s"}) and base_is(d, {"h", "ɦ"})),
        ("k > x", lambda s, d, c: base_is(s, {"k"}) and base_is(d, {"x"})),
        ("x > h", lambda s, d, c: base_is(s, {"x"}) and base_is(d, {"h", "ɦ"})),
        ("stop > fricative between vowels",
         lambda s, d, c: "stop > fricative" in c.kinds and "intervocalic" in c.pos),
        ("fricative > ∅ between vowels",
         lambda s, d, c: s is not None and s.manner == "fricative" and c.dst == [] and "intervocalic" in c.pos),
        ("stop > ∅ between vowels",
         lambda s, d, c: s is not None and s.manner == "stop" and s.place != "glottal" and c.dst == []
         and "intervocalic" in c.pos),
        ("voiced stop > fricative or approximant between vowels",
         lambda s, d, c: s is not None and d is not None and s.manner == "stop" and s.voiced is True
         and (d.manner in ("fricative", "approximant")) and "intervocalic" in c.pos),
    ]
    step_tally = Tally()
    step_sections = defaultdict(set)
    for c in classified:
        s, d = single(c.src), single(c.dst)
        for label, test in steps:
            if test(s, d, c):
                step_tally.add(label, c.pair.section)
                step_sections[label].add(c.pair.section.number)
    rows = [[label, *step_tally.row(label)] for label, _ in steps]
    w("Single steps:")
    w("")
    w(md_table(["Step", "Sections", "Sources", "Groups"], rows))
    w("")
    w("Two steps listed in the same section (the Index lists a stage's changes in order, so both steps belong to "
      "one stage of one language):")
    w("")
    rows = []
    for a_label, b_label in (("p > f or ɸ", "f or ɸ > h"), ("f or ɸ > h", "h > ∅"), ("t > θ", "θ > h"),
                             ("s > h", "h > ∅"), ("k > x", "x > h"),
                             ("stop > fricative between vowels", "fricative > ∅ between vowels")):
        both = step_sections[a_label] & step_sections[b_label]
        titles = sorted({s.title for s in data.sections if s.number in both})
        rows.append([f"{a_label}, then {b_label}", len(both), esc("; ".join(titles[:EXAMPLE_LIMIT]))
                     + (" …" if len(titles) > EXAMPLE_LIMIT else "")])
    w(md_table(["Steps", "Sections", "Sections (titles)"], rows))
    w("")
    w("Chains written on one line with two or more arrows (a > b > c), by the sounds involved. Only chains whose "
      "every link is a single readable segment or ∅:")
    w("")
    chain_tally = Tally()
    chain_texts = defaultdict(list)
    for section, links, display in data.chains:
        for i, j in ((i, j) for i in range(len(links)) for j in range(i + 1, len(links))):
            (s1, d1), (s2, d2) = links[i], links[j]
            for a1, b1 in pair_alternatives(s1, d1):
                for a2, b2 in pair_alternatives(s2, d2):
                    if b1.strip() != a2.strip():
                        continue
                    toks = [a1.strip(), b1.strip(), b2.strip()]
                    parsed = [parse_token(t) for t in toks]
                    if any(p is None or len(p) > 1 for p in parsed):
                        continue
                    if any(p == [] for p in parsed[:2]):
                        continue
                    key = " > ".join(t if t else "∅" for t in toks)
                    chain_tally.add(key, section)
                    chain_texts[key].append(f"{section.number} {esc(section.title)}")
    lenition_chain = re.compile(r"^(p|b|t|d|k|ɡ|s|f|ɸ|θ|x|β|ð|ɣ) > .*(h|∅|ɦ|ʔ|w|j|β|ð|ɣ|v|f|ɸ|θ|x)$")
    rows = []
    for key in sorted(chain_tally.keys(), key=lambda k: (-chain_tally.row(k)[0], k)):
        if not lenition_chain.match(key):
            continue
        s_, src, g = chain_tally.row(key)
        rows.append([key, s_, g, esc("; ".join(sorted(set(chain_texts[key]))[:4]))])
    w(md_table(["Chain (consonant to fricative, h, glide or zero)", "Sections", "Groups", "Sections (first four)"],
               rows[:60]))
    w("")
    w(f"All three-sound chains found: {len(chain_tally.keys())} distinct, in "
      f"{len({n for k in chain_tally.keys() for n in chain_tally.sections[k]})} sections.")
    w("")

    # ---- loss and insertion by position
    w("## 6. Loss and insertion by position")
    w("")
    w("Positions come from the line's contexts; a pair with contexts in two positions counts in both. "
      "\"Word-medial\" = something on both sides and no word boundary next to the sound.")
    w("")
    pos_names = ["unconditioned", "word-final", "word-initial", "intervocalic", "before a consonant or in a coda",
                 "after a consonant", "word-medial", "other context"]
    for kind in ("vowel loss", "consonant loss", "vowel insertion", "consonant insertion"):
        t = Tally()
        for c in classified:
            if kind in c.kinds:
                for p in c.pos:
                    t.add(p, c.pair.section)
                t.add("all", c.pair.section)
        total = t.row("all")[0]
        rows = [[p, *t.row(p), pct(t.row(p)[0], total)] for p in ["all"] + pos_names if t.row(p)[0]]
        w(f"{kind.capitalize()}:")
        w("")
        w(md_table(["Position", "Sections", "Sources", "Groups", "Share of sections with this kind"], rows))
        w("")
    w("Vowel loss by vowel quality (word-final = apocope, word-medial = syncope):")
    w("")
    vq = Tally()
    for c in classified:
        if "vowel loss" in c.kinds:
            s = single(c.src)
            quality = s.base + ("ː" if s.long else "")
            for p in ("word-final", "word-medial"):
                if p in c.pos:
                    vq.add((p, quality), c.pair.section)
    rows = []
    for p in ("word-final", "word-medial"):
        keys = sorted([k for k in vq.keys() if k[0] == p], key=lambda k: (-vq.row(k)[0], k[1]))
        rows.append([p, ", ".join(f"{k[1]} {vq.row(k)[0]}" for k in keys[:14])])
    w(md_table(["Position", "Vowel: sections"], rows))
    w("")

    # ---- most frequent exact pairs
    w("## 7. The most frequent exact pairs")
    w("")
    w("Exact tokens as written (after chridd's conversion), with the reverse pair beside each.")
    w("")
    exact = Tally()
    for c in unique_items.values():
        if c.src is None or c.dst is None:
            continue
        if any(s.is_class for s in c.src + c.dst):
            continue
        exact.add((c.pair.source, c.pair.target), c.pair.section)
    rows = []
    for k in sorted(exact.keys(), key=lambda k: (-exact.row(k)[0], k))[:60]:
        s_, src, g = exact.row(k)
        rs, rsrc, rg = exact.row((k[1], k[0]))
        rows.append([f"{k[0] or '∅'} > {k[1] or '∅'}", s_, src, g, rs, rg])
    w(md_table(["Pair", "Sections", "Sources", "Groups", "Reverse: sections", "Reverse: groups"], rows))
    w("")

    # ---- vowel changes
    w("## 8. Vowel changes")
    w("")
    vt = Tally()
    for c in classified:
        for k in c.kinds & {"raising", "lowering", "fronting", "backing", "rounding", "unrounding", "lengthening",
                            "shortening", "vowel nasalization", "vowel denasalization", "reduction to ə",
                            "monophthongization", "diphthongization", "diphthong > other diphthong"}:
            vt.add(k, c.pair.section)
    rows = [[k, *vt.row(k)] for k in sorted(vt.keys(), key=lambda k: (-vt.row(k)[0], k))]
    w(md_table(["Kind", "Sections", "Sources", "Groups"], rows))
    w("")
    mono = Tally()
    for c in classified:
        if "monophthongization" in c.kinds:
            mono.add(f"{c.pair.source} > {c.pair.target}", c.pair.section)
    w("Most frequent monophthongizations: " + ", ".join(
        f"{k} ({mono.row(k)[0]})" for k in sorted(mono.keys(), key=lambda k: (-mono.row(k)[0], k))[:15]) + ".")
    w("")

    # ---- metathesis
    w("## 9. Metathesis")
    w("")
    meta = [c for c in classified if "metathesis" in c.kinds]
    mt = Tally()
    for c in meta:
        mt.add(f"{c.pair.source} > {c.pair.target}", c.pair.section)
    msec = {c.pair.section.number for c in meta}
    w(f"Pairs whose two sides hold the same segments in a different order: {len(msec)} sections "
      f"({pct(len(msec), len(sections_with_changes))}), {len({c.pair.section.group for c in meta})} groups. "
      "Metathesis written with class letters or prose (\"CV > VC\", \"metathesis of...\") is missed.")
    w("")
    rows = [[k, *mt.row(k)] for k in sorted(mt.keys(), key=lambda k: (-mt.row(k)[0], k))[:25]]
    w(md_table(["Pair", "Sections", "Sources", "Groups"], rows))
    w("")
    w("## 10. Changes the Index itself lists as curiosities")
    w("")
    w("Section 47 (\"Most-Wanted Sound Changes\", copied from the KneeQuickie wiki) lists changes conlangers asked "
      f"about because they look unlikely: {len(data.most_wanted)} lines under "
      f"{len({title for title, _ in data.most_wanted})} headings. Left out of every count above and not quoted here.")
    w("")
    return "\n".join(out) + "\n"


def load_attributions(path: Path) -> dict[str, str]:
    """First text line of each section in data.txt: who contributed the list and from which sources."""
    result: dict[str, str] = {}
    current = None
    for raw in path.read_text(encoding="utf-8").split("\n"):
        if raw.startswith("S "):
            current = raw[2:].split(" ", 1)[0]
        elif raw.startswith("T ") and current is not None and current not in result:
            result[current] = raw[2:]
    return result


def main() -> None:
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    folder = Path(sys.argv[1]) / "diachronica"
    data = load(folder / "diachronica-data")
    data.attributions = load_attributions(folder / "data.txt")
    Path(sys.argv[2]).write_text(build(data), encoding="utf-8")


if __name__ == "__main__":
    main()
