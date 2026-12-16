#!/usr/bin/env python3
"""Count shared words, loans, sound correspondences, chance look-alikes and language families.

Usage:
    python3 -I family_counts.py <data-dir> <out_md>

<data-dir> is the directory fetch.sh fills (it pins every file by commit and checks its SHA-256):
    iecor/*.csv                  IE-CoR v1.2.1 (Heggarty, Anderson & Scarborough 2024)
    lexibank/forms.csv.zip, languages.csv, concepts.csv   Lexibank 2, release v2.2
    glottolog/languages.csv      Glottolog 5.3
    glottolog-5.4/languages.csv  Glottolog 5.4, only to show what changed
Standard library only, no random numbers. A rerun on the same inputs writes the same file byte for byte.

Units:
    meaning      one of IE-CoR's 170 reference meanings. A variety has one main word for each, rarely two.
    cognate set  IE-CoR's group of words for one meaning whose main root goes back to one word by inheritance.
                 Words for different meanings are never in the same set.
    loan set     a cognate set that starts with a borrowing (loans.csv). Languages that inherited the borrowed word
                 share the set. In a "parallel" loan set each language borrowed the word for itself.
    share        meanings where two varieties share a cognate set / meanings for which both have a word.

Five ways of counting a pair (COUNTS):
    cognate       a shared set counts unless it is a parallel loan set. The main count of this report.
    raw           every shared set counts, parallel loan sets too.
    no loan sets  a shared set counts only if it is no loan set; the number of meanings stays the same.
    loans out     meanings where either variety's word is in a loan set are dropped.
    loans joined  a loan set counts as the set its source word belongs to, so a loan matches its source.

Look-alikes follow Dolgopolsky's idea as Turchin, Peiros & Gell-Mann (2010) apply it: two words of the same meaning
look alike if their first two consonants fall into the same two classes. The classes are LingPy's "dolgo" model, which
Lexibank ships for every form (P, T, S, K, M, N, R, W, J, H; H covers h and the glottal stop). A word that starts with
a vowel or an H consonant has "no consonant" in first place, and a word without a second consonant has none in second
place. Two words without any consonant never count as alike.
"""
import csv
import hashlib
import io
import itertools
import statistics
import sys
import unicodedata
import zipfile
from collections import Counter, defaultdict
from dataclasses import dataclass
from math import comb
from pathlib import Path
from typing import Iterable, Optional

csv.field_size_limit(10 ** 9)

NON_GENEALOGICAL = {"Artificial Language", "Bookkeeping", "Mixed Language", "Pidgin", "Sign Language",
                    "Speech Register", "Unattested", "Unclassifiable"}

# Lexibank source datasets whose licence bars commercial use or derivatives.
LEXIBANK_EXCLUDED_DATASETS = {"grollemundbantu", "luangthongkumkaren", "papuanvoices", "sawkatokaleya",
                              "vanuatuvoices", "wheelerutoaztecan"}
CONCEPT_LIST = "Swadesh-1955-100"
MIN_CONCEPTS = 80
MIN_SHARED_CONCEPTS = 60
ONE_SOURCE = "northeuralex"

COUNTS = ("cognate", "raw", "no loan sets", "loans out", "loans joined")

PAIRS = [
    ("Spanish", "Portuguese"), ("Spanish", "Catalan"), ("Spanish", "Italian"), ("Spanish", "French"),
    ("Spanish", "Romanian"), ("French", "Italian"), ("Italian", "Romanian"), ("French", "Romanian"),
    ("English", "Dutch"), ("English", "German"), ("English", "Frisian"), ("English", "Danish"),
    ("English", "Swedish"), ("German", "Dutch"), ("Swedish", "Danish"), ("Swedish", "Icelandic"),
    ("Russian", "Ukrainian"), ("Russian", "Polish"), ("Russian", "Bulgarian"), ("Polish", "Czech"),
    ("Lithuanian", "Latvian"), ("Russian", "Lithuanian"), ("Gaelic: Irish", "Gaelic: Scottish"),
    ("Gaelic: Irish", "Welsh: North"), ("Hindi", "Urdu"), ("Hindi", "Punjabi"), ("Hindi", "Nepali"),
    ("Hindi", "Bengali"), ("Hindi", "Persian: Tehran"), ("English", "French"), ("English", "Spanish"),
    ("English", "Russian"), ("English", "Welsh: North"), ("English", "Greek: Modern Std"),
    ("English", "Persian: Tehran"), ("English", "Hindi"), ("Spanish", "Russian"), ("Spanish", "Hindi"),
    ("Russian", "Hindi"), ("Albanian: Standard", "Italian"), ("Albanian: Standard", "Armenian: Eastern"),
    ("Armenian: Eastern", "Persian: Tehran"), ("Armenian: Classical", "Parthian"), ("Welsh: North", "Latin"),
    ("Albanian: Standard", "Latin"),
    ("Latin", "Greek: Ancient"), ("Latin", "Vedic: Early"), ("Greek: Ancient", "Vedic: Early"),
    ("Latin", "Gothic"), ("Latin", "Old Irish"), ("Latin", "Hittite"),
]

MATRIX = ("Spanish", "Portuguese", "French", "Italian", "Romanian", "English", "German", "Swedish", "Icelandic", "Russian",
          "Polish", "Lithuanian", "Gaelic: Irish", "Welsh: North", "Greek: Modern Std", "Albanian: Standard",
          "Armenian: Eastern", "Persian: Tehran", "Hindi", "Bengali")

# Number of meanings in which two varieties differ, as the authors state it (Anderson et al. 2025, "Language sample").
PUBLISHED_DIFFERENCES = [("Norwegian: Bokmål", "Norwegian: Nynorsk", 2), ("Portuguese", "Portuguese: Brazilian", 6)]

# The oldest variety of a branch with words for at least 120 meanings, and the group its modern relatives come from.
OLD_VARIETIES = [("Latin", "Roman"), ("Greek: Ancient", "Hellenic"), ("Vedic: Early", "Indic"),
                 ("Avestan: Younger", "Iranic"), ("Old Irish", "Goidelic"), ("Gothic", "Germanic"),
                 ("Old Church Slavonic", "Slavic"), ("Armenian: Classical", "Armenian")]

# Earlier and later stages of (roughly) one language.
STAGES = [
    ("Vedic: Early", "Pali"), ("Vedic: Early", "Hindi"), ("Greek: Ancient", "Greek: New Testament"),
    ("Greek: Ancient", "Greek: Modern Std"), ("Latin", "Italian"), ("Latin", "Spanish"), ("Latin", "French"),
    ("Latin", "Romanian"), ("Middle Persian", "Persian: Tehran"), ("Armenian: Classical", "Armenian: Eastern"),
    ("Old Irish", "Gaelic: Irish"), ("Old High German", "German"), ("Old English", "English"),
    ("Old Church Slavonic", "Bulgarian"), ("Old French", "French"), ("Old Icelandic", "Icelandic"),
    ("Old Icelandic", "Danish"), ("Middle Dutch", "Dutch"), ("Old Spanish", "Spanish"),
    ("Middle High German", "German"), ("Old Swedish", "Swedish"), ("Old Czech", "Czech"), ("Old Polish", "Polish"),
]

FIVE_ROMANCE = ("Portuguese", "Spanish", "French", "Italian", "Romanian")
NORDIC = ("Danish", "Swedish", "Norwegian: Bokmål", "Norwegian: Nynorsk", "Faroese", "Icelandic")

LOAN_LANGUAGES = ("English", "German", "Dutch", "Swedish", "Icelandic", "Spanish", "Portuguese", "Italian", "French",
                  "Romanian", "Russian", "Polish", "Lithuanian", "Gaelic: Irish", "Welsh: North", "Greek: Modern Std",
                  "Albanian: Standard", "Armenian: Eastern", "Hindi", "Urdu", "Bengali", "Persian: Tehran")

LOOKALIKE_PAIRS = [
    ("Spanish", "Portuguese"), ("Spanish", "Italian"), ("Spanish", "Romanian"), ("English", "Dutch"),
    ("English", "German"), ("English", "Swedish"), ("Russian", "Lithuanian"), ("Irish", "Welsh"),
    ("Hindi", "Western Farsi"), ("English", "Latin"), ("English", "Russian"), ("English", "Western Farsi"),
    ("English", "Spanish"), ("English", "Welsh"), ("English", "Hindi"), ("German", "Hindi"), ("Spanish", "Hindi"),
    ("Finnish", "Estonian"), ("Finnish", "Hungarian"), ("Hungarian", "Northern Mansi"), ("Turkish", "Kazakh"),
    ("Turkish", "Sakha"), ("Standard Arabic", "Modern Hebrew"), ("Tamil", "Telugu"),
    ("English", "Finnish"), ("English", "Turkish"), ("English", "Japanese"), ("English", "Mandarin Chinese"),
    ("English", "Standard Arabic"), ("Spanish", "Basque"), ("Spanish", "Turkish"), ("Spanish", "Japanese"),
    ("Hindi", "Tamil"), ("Turkish", "Japanese"), ("Turkish", "Hungarian"), ("Turkish", "Standard Arabic"),
    ("Japanese", "Korean"), ("Japanese", "Mandarin Chinese"),
]
LOOKALIKE_EXAMPLES = [("English", "Japanese"), ("English", "Hindi"), ("English", "Latin"), ("Spanish", "Basque"),
                      ("English", "Finnish"), ("Turkish", "Japanese"), ("Turkish", "Hungarian"), ("Spanish", "Hindi")]
EXPERT_PAIRS = [("Spanish", "Portuguese"), ("Spanish", "Italian"), ("Spanish", "Romanian"), ("English", "German"),
                ("English", "Dutch"), ("Russian", "Polish"), ("Hindi", "Bengali"), ("Russian", "Lithuanian"),
                ("English", "Latin"), ("English", "Spanish"), ("English", "Russian"), ("Latin", "Greek: Ancient"),
                ("English", "Hindi"), ("Spanish", "Hindi")]


# ---------------------------------------------------------------- helpers

def read_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def percent(part: float, whole: float) -> str:
    return f"{100 * part / whole:.1f}%"


def table(header: Iterable[str], rows: Iterable[Iterable]) -> list[str]:
    header = list(header)
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    for row in rows:
        cells = [str(cell).replace("|", "\\|") for cell in row]
        if len(cells) != len(header):
            raise ValueError(f"row of {len(cells)} cells under a header of {len(header)}: {cells}")
        lines.append("| " + " | ".join(cells) + " |")
    return lines + [""]


def quantile(values: list[float], q: float) -> float:
    """The value at rank floor(q * n) of the sorted values."""
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(q * len(ordered)))]


# ---------------------------------------------------------------- IE-CoR

@dataclass(frozen=True)
class Word:
    form_id: str
    form: str
    segments: tuple[str, ...]
    sets: frozenset[str]


class IeCor:
    def __init__(self, folder: Path):
        self.languages = {row["ID"]: row for row in read_csv(folder / "languages.csv")}
        self.id_of = {row["Name"]: row["ID"] for row in self.languages.values()}
        self.meanings = {row["ID"]: row["Name"] for row in read_csv(folder / "parameters.csv")}
        self.cognate_sets = {row["ID"]: row for row in read_csv(folder / "cognatesets.csv")}
        self.loans = {row["Cognateset_ID"]: row for row in read_csv(folder / "loans.csv")}
        self.parallel = {key for key, row in self.loans.items() if row["Parallel_loan_event"] == "true"}
        self.forms = read_csv(folder / "forms.csv")
        judgements = read_csv(folder / "cognates.csv")
        self.judgement_count = len(judgements)
        sets_of_form = defaultdict(set)
        for row in judgements:
            sets_of_form[row["Form_ID"]].add(row["Cognateset_ID"])
        self.words: dict[str, dict[str, list[Word]]] = defaultdict(lambda: defaultdict(list))
        for row in self.forms:
            segments = row["Phonemic_Segments"] or row["Segments"]
            self.words[row["Language_ID"]][row["Parameter_ID"]].append(
                Word(row["ID"], row["Form"], tuple(segments.split()), frozenset(sets_of_form[row["ID"]])))

    def clade(self, name: str) -> tuple[str, ...]:
        return tuple(self.languages[self.id_of[name]]["Clade"].split(";"))

    def modern(self, clade: Optional[str] = None) -> list[str]:
        """Names of the present-day varieties, all or those of one clade, in file order."""
        return [row["Name"] for row in self.languages.values()
                if row["historical"] == "false" and (clade is None or clade in row["Clade"].split(";"))]

    def sets(self, name: str, meaning: str) -> frozenset[str]:
        words = self.words[self.id_of[name]].get(meaning, [])
        return frozenset().union(*(word.sets for word in words)) if words else frozenset()

    def form(self, name: str, meaning: str) -> str:
        return "/".join(dict.fromkeys(word.form for word in self.words[self.id_of[name]].get(meaning, []))) or "–"

    def source_set(self, set_id: str) -> str:
        """The set a chain of loans starts from, as far as IE-CoR records it."""
        seen = set()
        while set_id in self.loans and self.loans[set_id]["SourceCognateset_ID"] and set_id not in seen:
            seen.add(set_id)
            set_id = self.loans[set_id]["SourceCognateset_ID"]
        return set_id

    def recorded(self, a: str, b: str) -> list[str]:
        """The meanings for which both varieties have a word."""
        return [meaning for meaning in self.meanings if self.sets(a, meaning) and self.sets(b, meaning)]

    def share(self, a: str, b: str, how: str = "cognate", meanings: Optional[list[str]] = None) -> tuple[int, int]:
        """(meanings with a shared set, meanings compared), of all meanings or of the given ones."""
        shared = compared = 0
        for meaning in self.meanings if meanings is None else meanings:
            x, y = self.sets(a, meaning), self.sets(b, meaning)
            if not x or not y:
                continue
            if how == "loans out" and any(s in self.loans for s in x | y):
                continue
            compared += 1
            if how == "cognate":
                shared += bool((x & y) - self.parallel)
            elif how in ("raw", "loans out"):
                shared += bool(x & y)
            elif how == "no loan sets":
                shared += any(s not in self.loans for s in x & y)
            elif how == "loans joined":
                shared += bool({self.source_set(s) for s in x} & {self.source_set(s) for s in y})
            else:
                raise ValueError(f"unknown count: {how}")
        return shared, compared

    def first_word_share(self, a: str, b: str) -> tuple[int, int]:
        """The main count with only the first listed word of each meaning."""
        shared = compared = 0
        for meaning in self.meanings:
            x, y = self.words[self.id_of[a]].get(meaning), self.words[self.id_of[b]].get(meaning)
            if x and y:
                compared += 1
                shared += bool((x[0].sets & y[0].sets) - self.parallel)
        return shared, compared

    def any_meaning_share(self, a: str, b: str) -> tuple[int, int]:
        """Meanings of a whose word has a relative among b's words for any of the 170 meanings (cognate supersets)."""
        def roots(name: str, meaning: str) -> set[str]:
            found = set()
            for set_id in self.sets(name, meaning) - self.parallel:
                superset = self.cognate_sets[set_id]["supersetid"]
                found.add(f"superset {superset}" if superset else f"set {set_id}")
            return found

        everywhere = set().union(*(roots(b, meaning) for meaning in self.meanings))
        shared = compared = 0
        for meaning in self.meanings:
            if self.sets(a, meaning) and self.sets(b, meaning):
                compared += 1
                shared += bool(roots(a, meaning) & everywhere)
        return shared, compared


def iecor_overview(iecor: IeCor) -> list[str]:
    modern = iecor.modern()
    slots = Counter(len(words) for by_meaning in iecor.words.values() for words in by_meaning.values())
    covered = {name: len(iecor.words[iecor.id_of[name]]) for name in iecor.id_of}
    used = {s for by_meaning in iecor.words.values() for words in by_meaning.values() for w in words for s in w.sets}
    incomplete = sorted((count, name) for name, count in covered.items() if count < 120)
    sets_per_meaning = {m: {s for name in iecor.id_of for s in iecor.sets(name, m)} for m in iecor.meanings}
    ranked = sorted(iecor.meanings, key=lambda m: (len(sets_per_meaning[m]), iecor.meanings[m]))
    lines = ["## 2. Shared words in Indo-European (IE-CoR)", "", "### 2.1 The data", ""]
    lines += table(("What", "Count"), [
        ("Varieties", len(iecor.languages)), ("– present-day", len(modern)),
        ("– historical", len(iecor.languages) - len(modern)), ("Meanings", len(iecor.meanings)),
        ("Words", f"{len(iecor.forms):,}"), ("Words assigned to cognate sets (judgements)", f"{iecor.judgement_count:,}"),
        ("Cognate sets", f"{len(used):,}"), ("– that start with a loan", f"{len(used & set(iecor.loans)):,}"),
        ("– of these, parallel loans", len(used & iecor.parallel)),
        ("Filled slots (variety × meaning)", f"{sum(slots.values()):,}"),
        ("– with two or three words", sum(n for k, n in slots.items() if k > 1)),
        ("Varieties with words for fewer than 120 meanings",
         f"{len(incomplete)}: " + ", ".join(f"{name} {count}" for count, name in incomplete)),
    ])
    lines += ["Meanings by number of cognate sets across all varieties, fewest first: "
              + ", ".join(f"{iecor.meanings[m]} {len(sets_per_meaning[m])}" for m in ranked[:15]) + ".", "",
              "Most: " + ", ".join(f"{iecor.meanings[m]} {len(sets_per_meaning[m])}" for m in reversed(ranked[-15:]))
              + ".", ""]
    return lines


def pair_tables(iecor: IeCor) -> list[str]:
    lines = ["### 2.2 Pairs of languages, five ways of counting", "",
             "Each cell: shared meanings / meanings compared, share. The counts are defined at the top of the script; "
             "*cognate* is the main one. \"First word\": the main count with only the first listed word per meaning. "
             "\"Any meaning\": meanings of the first language whose word has a relative among the second language's "
             "words for any of the 170 meanings.", ""]
    rows = []
    for a, b in PAIRS:
        row = [f"{a} – {b}"]
        for shared, compared in [iecor.share(a, b, how) for how in COUNTS] + [iecor.first_word_share(a, b),
                                                                             iecor.any_meaning_share(a, b)]:
            row.append(f"{shared}/{compared} {percent(shared, compared)}")
        rows.append(row)
    lines += table(("Pair", *COUNTS, "first word", "any meaning"), rows)
    lines += ["Twenty present-day languages, main count, percent of 170 meanings:", ""]
    lines += table(("", *MATRIX), [(a, *("–" if a == b else f"{100 * s / c:.0f}" for b in MATRIX
                                         for s, c in [iecor.share(a, b)])) for a in MATRIX])
    lines += ["Check against the authors' own numbers (Anderson et al. 2025, \"Language sample\"): meanings in which two "
              "varieties differ.", ""]
    rows = []
    for a, b, published in PUBLISHED_DIFFERENCES:
        differences = [compared - shared for shared, compared in (iecor.share(a, b, "cognate"), iecor.share(a, b, "raw"))]
        rows.append((f"{a} – {b}", published, *differences))
    return lines + table(("Pair", "Published", "cognate", "raw"), rows)


def common_clade(a: tuple[str, ...], b: tuple[str, ...]) -> tuple[str, ...]:
    shared = []
    for x, y in zip(a, b):
        if x != y:
            break
        shared.append(x)
    return tuple(shared)


def distance_table(iecor: IeCor) -> list[str]:
    modern = iecor.modern()
    groups = defaultdict(list)
    for a, b in itertools.combinations(modern, 2):
        shared, compared = iecor.share(a, b)
        groups[common_clade(iecor.clade(a), iecor.clade(b))].append((shared / compared, a, b))
    lines = ["### 2.3 Shares by closeness on the family tree", "",
             f"All {comb(len(modern), 2):,} pairs of the {len(modern)} present-day varieties, main count, grouped by the "
             "smallest group of IE-CoR's clade table that holds both.", ""]
    rows = []
    for key, pairs in sorted(groups.items(), key=lambda item: (item[0][:1], len(item[0]), item[0])):
        values = [p[0] for p in pairs]
        low, high = min(pairs), max(pairs)
        rows.append((" > ".join(key) or "different branches", len(pairs), f"{100 * statistics.median(values):.1f}%",
                     f"{100 * quantile(values, .25):.1f}–{100 * quantile(values, .75):.1f}%",
                     f"{100 * low[0]:.1f}% {low[1]} – {low[2]}", f"{100 * high[0]:.1f}% {high[1]} – {high[2]}"))
    lines += table(("Smallest shared group", "Pairs", "Median", "Middle half", "Lowest", "Highest"), rows)

    outside = [p[0] for p in groups[()]]
    inside = {key[0]: [p[0] for other, pairs in groups.items() if other[:1] == key[:1] for p in pairs]
              for key in groups if key}
    lines += [f"Different branches never share more than {100 * max(outside):.1f}%. Pairs inside one branch at or below that "
              "line: " + "; ".join(f"{branch} {sum(v <= max(outside) for v in values)} of {len(values):,}"
                                   for branch, values in inside.items()) + ".", ""]
    return lines


def old_and_modern(iecor: IeCor) -> list[str]:
    lines = ["### 2.4 Old stages against modern ones", "",
             "Main count. For each two branches: the share between their oldest well-covered varieties, and the mean "
             "share over all pairs of their present-day varieties, of all meanings and of those the old pair has words "
             "for.", ""]
    rows, higher = [], 0
    old_shares, modern_shares, same_shares = [], [], []
    for (a, group_a), (b, group_b) in itertools.combinations(OLD_VARIETIES, 2):
        shared, compared = iecor.share(a, b)
        modern = [s / c for x in iecor.modern(group_a) for y in iecor.modern(group_b) for s, c in [iecor.share(x, y)]]
        mean = statistics.mean(modern)
        recorded = iecor.recorded(a, b)
        same = statistics.mean(s / c for x in iecor.modern(group_a) for y in iecor.modern(group_b)
                               for s, c in [iecor.share(x, y, meanings=recorded)])
        higher += shared / compared > max(mean, same)
        old_shares.append(shared / compared)
        modern_shares.append(mean)
        same_shares.append(same)
        rows.append((f"{a} – {b}", f"{shared}/{compared}", percent(shared, compared), f"{group_a} – {group_b}",
                     len(modern), f"{100 * mean:.1f}%", f"{100 * max(modern):.1f}%", f"{100 * same:.1f}%"))
    lines += table(("Old varieties", "Shared", "Share", "Modern groups", "Modern pairs", "Mean share", "Highest",
                    "Mean share, same meanings"), rows)
    lines += [f"The old pair shares more than both modern means in {higher} of {len(rows)} cases. Mean over the cases: "
              f"{100 * statistics.mean(old_shares):.1f}% old, {100 * statistics.mean(modern_shares):.1f}% modern, "
              f"{100 * statistics.mean(same_shares):.1f}% modern on the same meanings.", ""]

    lines += ["Earlier and later stages of one language or close to it, main count. The date is the centre of IE-CoR's "
              "calibration for the earlier variety, in years before 2000 CE (empty where IE-CoR gives another kind of "
              "distribution).", ""]
    rows = []
    for old, new in STAGES:
        shared, compared = iecor.share(old, new)
        rows.append((f"{old} → {new}", iecor.languages[iecor.id_of[old]]["normalMean"] or "–",
                     iecor.languages[iecor.id_of[new]]["normalMean"] or "present", f"{shared}/{compared}",
                     percent(shared, compared)))
    return lines + table(("Stages", "Earlier, years ago", "Later, years ago", "Shared", "Share"), rows)


def romance_and_latin(iecor: IeCor) -> list[str]:
    romance = iecor.modern("Roman")
    lines = ["### 2.5 What the Romance languages keep of Latin", "",
             "Meanings for which the main word continues the root of the main Classical Latin word for the same meaning. "
             "The rest of the main words either belong to loan sets, of any age, or were inherited or made some other "
             "way (other sets).", ""]
    rows = []
    varieties = romance + ["Old Spanish", "Old French", "Old Occitan", "Old Catalan", "Anglo-Norman",
                           "Dalmatian: Vegliote"]
    for name in sorted(varieties, key=lambda n: (-iecor.share("Latin", n)[0] / iecor.share("Latin", n)[1], n)):
        shared, compared = iecor.share("Latin", name)
        rest = Counter()
        for meaning in iecor.meanings:
            own, latin = iecor.sets(name, meaning), iecor.sets("Latin", meaning)
            if own and latin and not (own & latin) - iecor.parallel:
                rest["loan" if own <= set(iecor.loans) else "other"] += 1
        status = "historical" if iecor.languages[iecor.id_of[name]]["historical"] == "true" else "present-day"
        rows.append((name, status, f"{shared}/{compared}", percent(shared, compared), rest["loan"], rest["other"]))
    lines += table(("Variety", "", "Shared", "Share", "Rest: loan sets", "Rest: other sets"), rows)

    survivors = {m: sum(bool(iecor.sets(n, m) & iecor.sets("Latin", m)) for n in romance) for m in iecor.meanings}
    total = len(iecor.meanings)
    kept = [m for m, v in survivors.items() if v == len(romance)]
    everywhere = len(kept)
    nowhere = [m for m, v in survivors.items() if v == 0]
    lines += [f"Of the {total} Latin main words, {everywhere} ({percent(everywhere, total)}) still are the main word in "
              f"all {len(romance)} present-day Romance varieties, {total - len(nowhere)} ({percent(total - len(nowhere), total)}) in at "
              f"least one, and {len(nowhere)} ({percent(len(nowhere), total)}) in none: "
              + "; ".join(f"{iecor.meanings[m]} {iecor.form('Latin', m)} (Spanish {iecor.form('Spanish', m)}, Italian "
                          f"{iecor.form('Italian', m)}, French {iecor.form('French', m)})" for m in nowhere) + ".", "",
              "Kept in all: " + ", ".join(f"{iecor.meanings[m]} *{iecor.form('Latin', m)}*" for m in kept) + ".", ""]
    return lines


def agreement_test(iecor: IeCor) -> list[str]:
    """If all daughters agree on a word, was it the ancestor's word? Tested where the ancestor is attested."""
    lines = ["### 2.6 Do the daughters agree on the ancestor's word?", "",
             "For each meaning, the cognate set found in most daughters (parallel loan sets left out; ties go to the "
             "lower set number), by the number of daughters that have it, and whether it is also the main word of the "
             "attested ancestor.", ""]
    tests = [("Latin", FIVE_ROMANCE), ("Latin", tuple(iecor.modern("Roman"))), ("Old Icelandic", NORDIC)]
    for ancestor, daughters in tests:
        by_count = defaultdict(list)
        for meaning in iecor.meanings:
            votes = Counter(s for name in daughters for s in iecor.sets(name, meaning) if s not in iecor.parallel)
            if not votes or not iecor.sets(ancestor, meaning):
                continue
            top, count = min(votes.items(), key=lambda item: (-item[1], int(item[0])))
            by_count[count].append((meaning, top in iecor.sets(ancestor, meaning)))
        lines += [f"**{ancestor}** from " + (", ".join(daughters) if len(daughters) < 10 else
                                            f"all {len(daughters)} present-day Romance varieties") + ":", ""]
        lines += table(("Daughters that agree", "Meanings", "Same as the ancestor's word", "Share"),
                       [(count, len(found), sum(ok for _, ok in found), percent(sum(ok for _, ok in found), len(found)))
                        for count, found in sorted(by_count.items(), reverse=True)])
        misses = [m for m, ok in by_count[len(daughters)] if not ok]
        shown = daughters if len(daughters) < 10 else FIVE_ROMANCE
        lines += ["All agree, but the ancestor's main word is another: "
                  + "; ".join(f"**{iecor.meanings[m]}** {ancestor} *{iecor.form(ancestor, m)}*, daughters "
                              + ", ".join(f"*{iecor.form(n, m)}*" for n in shown) for m in misses) + ".", ""]
    return lines


# ---------------------------------------------------------------- loans

def loan_tables(iecor: IeCor) -> list[str]:
    def loan_meanings(name: str) -> list[tuple[str, str]]:
        """(meaning, set) for each meaning whose first loan-set word the variety uses."""
        found = []
        for meaning in iecor.meanings:
            loans = sorted((s for s in iecor.sets(name, meaning) if s in iecor.loans), key=int)
            if loans:
                found.append((meaning, loans[0]))
        return found

    def filled(name: str) -> int:
        return len(iecor.words[iecor.id_of[name]])

    modern = iecor.modern()
    ranked = sorted(modern, key=lambda n: (-len(loan_meanings(n)) / filled(n), n))
    shares = [len(loan_meanings(n)) / filled(n) for n in modern]
    lines = ["## 3. Loans in IE-CoR", "",
             "A meaning counts as a loan if a word for it belongs to a loan set. The borrowing can be old: Spanish "
             "*piedra* counts because Latin took *petra* from Greek. IE-CoR left out meanings that languages borrow "
             "often, so these shares are lower than for a whole vocabulary.", "",
             f"Present-day varieties: {len(modern)}, median share {100 * statistics.median(shares):.1f}%, middle half "
             f"{100 * quantile(shares, .25):.1f}–{100 * quantile(shares, .75):.1f}%.", "",
             "Highest: " + ", ".join(f"{n} {percent(len(loan_meanings(n)), filled(n))}" for n in ranked[:12]) + ".", "",
             "Lowest: " + ", ".join(f"{n} {percent(len(loan_meanings(n)), filled(n))}" for n in reversed(ranked[-12:]))
             + ".", "", "### 3.1 Selected languages", ""]
    rows = []
    for name in LOAN_LANGUAGES:
        loans = loan_meanings(name)
        sources = Counter(iecor.loans[s]["Source_languoid"] or "not stated" for _, s in loans)
        rows.append((name, f"{len(loans)}/{filled(name)}", percent(len(loans), filled(name)),
                     sum(s in iecor.parallel for _, s in loans),
                     ", ".join(f"{source} {count}" for source, count in
                               sorted(sources.items(), key=lambda item: (-item[1], item[0]))[:6])))
    lines += table(("Language", "Loan meanings", "Share", "Of these parallel", "Sources as IE-CoR names them"), rows)

    lines += ["### 3.2 Every loan in English, Spanish and German", ""]
    for name in ("English", "Spanish", "German"):
        lines += [f"**{name}**: " + "; ".join(
            f"{iecor.meanings[m]} *{iecor.form(name, m)}* ({iecor.loans[s]['Source_languoid'] or 'not stated'}"
            f"{', parallel' if s in iecor.parallel else ''})" for m, s in loan_meanings(name)) + ".", ""]

    per_meaning = Counter(m for n in modern for m, _ in loan_meanings(n))
    order = sorted(iecor.meanings, key=lambda m: (-per_meaning[m], iecor.meanings[m]))
    lines += ["### 3.3 Meanings with most and fewest loans", "",
              f"Number of the {len(modern)} present-day varieties whose word is in a loan set. Most: "
              + ", ".join(f"{iecor.meanings[m]} {per_meaning[m]}" for m in order[:15]) + ".", "",
              "None: " + ", ".join(iecor.meanings[m] for m in order if per_meaning[m] == 0) + ".", ""]
    return lines


# ---------------------------------------------------------------- sound classes

VOWEL = "V"
CLASS_LETTERS = set("PTSKMNRWJHV")
NASAL_VOWEL_MARK = "◌̃"
SONORANT_CLASSES = set("MNRWJ")


def strip_marks(segment: str) -> str:
    """The base letters of a segment: no length, tie bars, aspiration or diacritics below and above."""
    letters = unicodedata.normalize("NFD", segment)
    return "".join(c for c in letters if c.isalpha() and not unicodedata.combining(c) and c not in "ʰʱʲʷˠˤˡⁿᵐᵑːˑʼ")


class SoundClasses:
    """Segment -> Dolgopolsky class, read off Lexibank's own segment and class strings."""

    def __init__(self):
        self.of_segment: dict[str, str] = {}
        self.fallback: set[str] = set()

    def learn(self, segments: list[str], classes: str) -> None:
        if len(segments) != len(classes):
            raise ValueError(f"segments and classes differ in length: {segments} {classes}")
        for segment, sound_class in zip(segments, classes):
            known = self.of_segment.setdefault(segment, sound_class)
            if known != sound_class:
                raise ValueError(f"two classes for {segment}: {known}, {sound_class}")

    def get(self, segment: str) -> str:
        segment = segment.replace("ɡ", "g")  # Lexibank writes the IPA letter as a plain g
        if segment in self.of_segment:
            return self.of_segment[segment]
        for candidate in (unicodedata.normalize("NFC", segment), strip_marks(segment), strip_marks(segment)[:1]):
            if candidate in self.of_segment:
                self.fallback.add(f"{segment} as {candidate}")
                return self.of_segment[candidate]
        raise ValueError(f"no sound class for {segment!r}")


def first_two(classes: Iterable[str]) -> Optional[str]:
    """The classes of a word's first two consonants, H where there is none; None for an empty word."""
    classes = [c for c in classes if c in CLASS_LETTERS]
    if not classes:
        return None
    consonants = [c for c in classes if c not in (VOWEL, "H")]
    if classes[0] in (VOWEL, "H"):
        return "H" + (consonants[0] if consonants else "H")
    return classes[0] + (consonants[1] if len(consonants) > 1 else "H")


# ---------------------------------------------------------------- alignment and sound correspondences

# Vowel pairs kept together as one unit, so that Spanish ie and ue can answer one vowel of a sister language.
DIPHTHONG_LANGUAGES = {"Spanish", "Italian"}
DIPHTHONGS = {("j", "e"), ("j", "ɛ"), ("w", "e"), ("w", "ɛ"), ("w", "ɔ"), ("w", "o")}
GAP = "∅"
SAME, SAME_CLASS, SAME_KIND, OTHER_KIND = 6, 4, 2, -1
GAP_COST, VOWEL_SAME, VOWEL_VOWEL, GLIDE_VOWEL, CONSONANT_VOWEL = -1, 3, 2, -1, -8


def units(segments: tuple[str, ...], classes: SoundClasses, join_diphthongs: bool) -> list[tuple[str, str]]:
    """(sound, class) units for aligning: double consonants and rising diphthongs joined, nasal vowels split."""
    joined: list[str] = []
    for segment in segments:
        previous = joined[-1] if joined else ""
        if previous and classes.get(segment) != VOWEL and (
                previous == segment or (previous in ("t", "d", "tː", "dː") and segment in ("tʃ", "dʒ", "ʃ", "ʒ"))):
            base = {"t": "tʃ", "d": "dʒ"}[previous[0]] if previous[0] in "td" and segment[-1] in "ʃʒ" else segment
            joined[-1] = base + "ː"
        elif join_diphthongs and (previous, segment) in DIPHTHONGS:
            joined[-1] = previous + segment
        elif join_diphthongs and previous == "kʷ" and ("w", segment) in DIPHTHONGS:
            joined[-1:] = ["k", "w" + segment]
        else:
            joined.append(segment)
    result = []
    for segment in joined:
        if len(segment) > 1 and segment[0] in "jw" and classes.get(segment[1:]) == VOWEL:
            result.append((segment, VOWEL))
            continue
        sound_class = classes.get(segment)
        decomposed = unicodedata.normalize("NFD", segment)
        if sound_class == VOWEL and "̃" in decomposed:
            result.append((unicodedata.normalize("NFC", decomposed.replace("̃", "")), VOWEL))
            result.append((NASAL_VOWEL_MARK, "N"))
        else:
            result.append((segment, sound_class))
    return result


def is_sonorant(unit: tuple[str, str]) -> bool:
    """LingPy puts v in one class with w; for the alignment it is an obstruent."""
    return unit[1] in SONORANT_CLASSES and strip_marks(unit[0])[:1] != "v"


def match_score(x: tuple[str, str], y: tuple[str, str]) -> int:
    vowels = (x[1] == VOWEL) + (y[1] == VOWEL)
    if vowels == 2:
        return VOWEL_SAME if x[0] == y[0] else VOWEL_VOWEL
    if vowels == 1:
        return GLIDE_VOWEL if (x[1] if y[1] == VOWEL else y[1]) in "WJ" else CONSONANT_VOWEL
    if x[0] == y[0]:
        return SAME
    if x[1] == y[1] or strip_marks(x[0])[:1] == strip_marks(y[0])[:1] != "":
        return SAME_CLASS  # the second test pairs a stop with an affricate that starts with it, as t with ts
    return SAME_KIND if is_sonorant(x) == is_sonorant(y) else OTHER_KIND


def align(a: list[tuple[str, str]], b: list[tuple[str, str]]) -> list[tuple[str, str]]:
    """Needleman-Wunsch global alignment; on a tie a match beats a gap, and a gap in b beats a gap in a."""
    score = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
    for i in range(1, len(a) + 1):
        score[i][0] = i * GAP_COST
    for j in range(1, len(b) + 1):
        score[0][j] = j * GAP_COST
    for i, j in itertools.product(range(1, len(a) + 1), range(1, len(b) + 1)):
        score[i][j] = max(score[i - 1][j - 1] + match_score(a[i - 1], b[j - 1]), score[i - 1][j] + GAP_COST,
                          score[i][j - 1] + GAP_COST)
    aligned = []
    i, j = len(a), len(b)
    while i or j:
        if i and j and score[i][j] == score[i - 1][j - 1] + match_score(a[i - 1], b[j - 1]):
            aligned.append((a[i - 1][0], b[j - 1][0]))
            i, j = i - 1, j - 1
        elif i and score[i][j] == score[i - 1][j] + GAP_COST:
            aligned.append((a[i - 1][0], GAP))
            i -= 1
        else:
            aligned.append((GAP, b[j - 1][0]))
            j -= 1
    return aligned[::-1]


@dataclass(frozen=True)
class CognatePair:
    meaning: str
    a: Word
    b: Word
    aligned: tuple[tuple[str, str], ...]


def cognate_pairs(iecor: IeCor, classes: SoundClasses, a: str, b: str) -> tuple[list[CognatePair], dict[str, int]]:
    """Cognate words of a and b, each pair of forms once. Parallel loans and phrases of several words are left out."""
    pairs, seen = [], set()
    skipped = Counter()
    for meaning, name in iecor.meanings.items():
        for x in iecor.words[iecor.id_of[a]].get(meaning, []):
            for y in iecor.words[iecor.id_of[b]].get(meaning, []):
                if not (x.sets & y.sets) - iecor.parallel:
                    continue
                if "+" in x.segments or "+" in y.segments:
                    skipped["phrases"] += 1
                elif (x.form, y.form) in seen:
                    skipped["repeated"] += 1
                elif not x.segments or not y.segments:
                    skipped["no transcription"] += 1
                else:
                    seen.add((x.form, y.form))
                    aligned = align(units(x.segments, classes, a in DIPHTHONG_LANGUAGES),
                                    units(y.segments, classes, b in DIPHTHONG_LANGUAGES))
                    pairs.append(CognatePair(name, x, y, tuple(aligned)))
    return pairs, dict(skipped)


def examples(words: list[CognatePair], limit: int = 12) -> str:
    shown = ", ".join(f"{p.a.form}–{p.b.form}" for p in words[:limit])
    return shown + (f" and {len(words) - limit} more" if len(words) > limit else "")


def is_vowel(unit: str, classes: SoundClasses) -> bool:
    if unit in (GAP, NASAL_VOWEL_MARK):
        return False
    return tuple(unit) in DIPHTHONGS or classes.get(unit) == VOWEL


def correspondence_table(iecor: IeCor, classes: SoundClasses, a: str, b: str, extra_units: tuple[str, ...] = ()) \
        -> list[str]:
    """For every consonant of a (and the extra units) what stands in its place in b, with the words."""
    pairs, skipped = cognate_pairs(iecor, classes, a, b)
    where = defaultdict(lambda: defaultdict(list))
    identical = total = 0
    for pair in pairs:
        for x, y in dict.fromkeys(pair.aligned):
            if x in extra_units or (x == GAP and not is_vowel(y, classes)) or (x != GAP and not is_vowel(x, classes)):
                where[x][y].append(pair)
        for x, y in pair.aligned:
            if x != GAP and not is_vowel(x, classes):
                total += 1
                identical += x == y
    lines = [f"#### {a} and {b}", "",
             f"{len(pairs)} cognate pairs aligned" + (f" (left out: {', '.join(f'{k} {v}' for k, v in sorted(skipped.items()))})"
                                                      if skipped else "")
             + f". {a}'s consonants meet the same sound in {identical} of {total} slots ({percent(identical, total)}). "
             f"Rows: {a} sounds that meet some other sound in at least 3 words; cells: number of words.", ""]
    rows = []
    for x in sorted(where, key=lambda s: (s == GAP, s in extra_units, -sum(map(len, where[s].values())), s)):
        answers = sorted(where[x].items(), key=lambda item: (-len(item[1]), item[0]))
        if not any(y != x and len(words) >= 3 for y, words in answers):
            continue
        strong = [(y, words) for y, words in answers if len(words) >= 3 or y == x]
        weak = [(y, words) for y, words in answers if (y, words) not in strong]
        rows.append((x, "; ".join(f"**{y}** {len(words)}" + (f" ({examples(words)})" if y != x else "")
                                  for y, words in strong),
                     "; ".join(f"{y} {len(words)} ({examples(words)})" for y, words in weak) or "–"))
    return lines + table((a, f"{b}, 3 words or more", "fewer than 3 words"), rows)


def initial_table(iecor: IeCor, classes: SoundClasses, a: str, b: str) -> list[str]:
    """First sounds of cognates: no alignment needed."""
    pairs, _ = cognate_pairs(iecor, classes, a, b)
    found = defaultdict(list)
    for pair in pairs:
        first = ["vowel" if classes.get(w.segments[0]) == VOWEL else strip_marks(w.segments[0])
                 for w in (pair.a, pair.b)]
        found[tuple(first)].append(pair)
    lines = [f"#### First sounds: {a} and {b}", "", f"{len(pairs)} cognate pairs.", ""]
    rows = [(x, y, len(words), examples(words, 15)) for (x, y), words in
            sorted(found.items(), key=lambda item: (-len(item[1]), item[0]))]
    return lines + table((a, b, "Words", "Examples"), rows)


def sample_alignments(iecor: IeCor, classes: SoundClasses, a: str, b: str, meanings: Iterable[str]) -> str:
    pairs = {p.meaning: p for p in cognate_pairs(iecor, classes, a, b)[0]}
    return "; ".join(f"{m}: " + " ".join(f"{x}:{y}" for x, y in pairs[m].aligned) for m in meanings)


def correspondences(iecor: IeCor, classes: SoundClasses) -> list[str]:
    lines = ["## 4. Sound correspondences in IE-CoR's cognates", "",
             "Words in the same cognate set (parallel loans left out) are aligned sound by sound with a global alignment "
             "that rewards the same sound, then the same Dolgopolsky class or first letter (t and ts), then any two obstruents or any two "
             "sonorants, and never matches a consonant with a vowel. IE-CoR's phonemic transcription is used. A nasal "
             f"vowel is split into a vowel and {NASAL_VOWEL_MARK}; double consonants and, in Spanish and Italian, the "
             "diphthongs *je, jɛ, we, wɛ, wo, wɔ* are one unit. Only the root of a cognate is sure to be shared, so endings add noise. "
             "∅ means no sound in that place.", "",
             "Sample alignments, Spanish and Portuguese: "
             + sample_alignments(iecor, classes, "Spanish", "Portuguese", ("ear", "tooth", "night", "moon", "ash", "do"))
             + ". English and German: "
             + sample_alignments(iecor, classes, "English", "German", ("water", "tooth", "earth", "night", "day")) + ".", ""]
    lines += correspondence_table(iecor, classes, "Spanish", "Portuguese", ("je", "we"))
    lines += correspondence_table(iecor, classes, "Spanish", "Italian", ("je", "we"))
    lines += correspondence_table(iecor, classes, "English", "German")
    lines += initial_table(iecor, classes, "English", "German")
    lines += initial_table(iecor, classes, "Latin", "English")
    lines += ["Sounds whose class was taken from the bare letter, because Lexibank lacks the exact symbol: "
              + (", ".join(sorted(classes.fallback)) or "none") + ".", ""]
    return lines


# ---------------------------------------------------------------- Lexibank: look-alikes

@dataclass(frozen=True)
class Entry:
    form: str
    first_two: str
    initial: str


class Wordlists:
    def __init__(self, folder: Path, glottolog: "Glottolog", classes: SoundClasses):
        self.languages = {row["ID"]: row for row in read_csv(folder / "languages.csv")}
        self.concepts = {row["ID"]: row["Name"] if row["Name"] == "I" else row["Name"].lower() for row in read_csv(folder / "concepts.csv")
                         if CONCEPT_LIST in row["Core_Concept"].split()}
        self.glottolog = glottolog
        self.entries: dict[str, dict[str, list[Entry]]] = defaultdict(lambda: defaultdict(list))
        with zipfile.ZipFile(folder / "forms.csv.zip") as archive, archive.open("forms.csv") as handle:
            for row in csv.DictReader(io.TextIOWrapper(handle, encoding="utf-8")):
                segments = row["Segments"].split()
                classes.learn(segments, row["Dolgo_Sound_Classes"])
                if row["Parameter_ID"] not in self.concepts or not segments:
                    continue
                if self.languages[row["Language_ID"]]["Dataset"] in LEXIBANK_EXCLUDED_DATASETS:
                    continue
                sounds = [(s, c) for s, c in zip(segments, row["Dolgo_Sound_Classes"]) if c in CLASS_LETTERS]
                key = first_two(c for _, c in sounds)
                if key:
                    initial = "no consonant" if sounds[0][1] == VOWEL else strip_marks(sounds[0][0]) or sounds[0][0]
                    self.entries[row["Language_ID"]][row["Parameter_ID"]].append(Entry(row["Form"], key, initial))

    def one_per_language(self, minimum: int) -> dict[str, str]:
        """Glottolog language -> its wordlist with most concepts, then the lowest SHA-256 of the list's ID."""
        best: dict[str, tuple] = {}
        for list_id, concepts in self.entries.items():
            row = self.languages[list_id]
            language = self.glottolog.language_of(row["Glottocode"])
            if len(concepts) < minimum or language is None or "Proto" in row["Name"]:
                continue
            key = (-len(concepts), hashlib.sha256(list_id.encode()).hexdigest(), list_id)
            if language not in best or key < best[language]:
                best[language] = key
        return {language: key[2] for language, key in best.items()}

    def one_per_family(self, minimum: int) -> dict[str, str]:
        """Glottolog family or isolate -> one wordlist, picked by the same rule."""
        best: dict[str, tuple] = {}
        for language, list_id in self.one_per_language(minimum).items():
            family = self.glottolog.family_of(language)
            key = (-len(self.entries[list_id]), hashlib.sha256(list_id.encode()).hexdigest(), list_id)
            if family not in best or key < best[family]:
                best[family] = key
        return {family: key[2] for family, key in best.items()}

    def named(self, name: str) -> str:
        """The wordlist of one source (ONE_SOURCE) with this name."""
        found = [i for i, row in self.languages.items() if row["Dataset"] == ONE_SOURCE and row["Name"] == name]
        if len(found) != 1:
            raise ValueError(f"{len(found)} wordlists named {name} in {ONE_SOURCE}")
        return found[0]


@dataclass(frozen=True)
class Comparison:
    alike: int
    compared: int
    expected: float

    @property
    def share(self) -> float:
        return self.alike / self.compared


def compare(a: dict[str, list[Entry]], b: dict[str, list[Entry]], rule: str = "base") -> Comparison:
    """Look-alikes in the same meaning, and the mean number if b's words were dealt out to the meanings at random."""
    shared = [c for c in a if c in b]
    alike = 0
    count_a, count_b = Counter(), Counter()
    for concept in shared:
        x, y = a[concept][0].first_two, b[concept][0].first_two
        if rule == "first consonant only":
            x, y = x[0] + "H", y[0] + "H"
        count_a[x] += 1
        count_b[y] += 1
        if rule == "any listed word":
            alike += bool({e.first_two for e in a[concept]} & {e.first_two for e in b[concept]} - {"HH"})
        elif rule in ("base", "first consonant only"):
            alike += x == y != "HH"
        elif rule == "no-consonant words match":
            alike += x == y
        else:
            raise ValueError(f"unknown rule: {rule}")
    allowed = (k for k in count_a if k != "HH" or rule == "no-consonant words match")
    expected = sum(count_a[k] * count_b[k] for k in allowed) / len(shared) if shared else 0
    return Comparison(alike, len(shared), expected)


def recurrence(a: dict[str, list[Entry]], b: dict[str, list[Entry]]) -> float:
    """How often the same two first sounds meet again, against chance.

    Over all meanings: the number of pairs of meanings with the same first sound in a and the same first sound in b,
    divided by its mean if b's words were dealt out to the meanings at random. 1 is chance."""
    together, first_a, first_b = Counter(), Counter(), Counter()
    shared = [c for c in a if c in b]
    for concept in shared:
        x, y = a[concept][0].initial, b[concept][0].initial
        together[x, y] += 1
        first_a[x] += 1
        first_b[y] += 1
    observed = sum(comb(n, 2) for n in together.values())
    expected = sum(comb(n, 2) for n in first_a.values()) * sum(comb(n, 2) for n in first_b.values()) \
        / comb(len(shared), 2)
    return observed / expected


def repeated_meetings(a: dict[str, list[Entry]], b: dict[str, list[Entry]], limit: int = 4) -> str:
    together = Counter((a[c][0].initial, b[c][0].initial) for c in a if c in b)
    top = sorted(together.items(), key=lambda item: (-item[1], item[0]))[:limit]
    return ", ".join(f"{'∅' if x == 'no consonant' else x}:{'∅' if y == 'no consonant' else y} {n}" for (x, y), n in top)


def looser_meanings(a: dict[str, list[Entry]], b: dict[str, list[Entry]], candidates: int) -> float:
    """Expected share of a's words with a look-alike among `candidates` words of b picked at random."""
    words = [b[c][0].first_two for c in b]
    counts = Counter(words)
    total = len(words)
    candidates = min(candidates, total)
    shares = []
    for concept in a:
        key = a[concept][0].first_two
        hits = counts[key] if key != "HH" else 0
        shares.append(1 - comb(total - hits, candidates) / comb(total, candidates))
    return statistics.mean(shares)


def unrelated_comparisons(lists: Wordlists, minimum: int, rule: str = "base") -> list[tuple[Comparison, str, str]]:
    chosen = sorted(lists.one_per_family(minimum).values())
    found = []
    for a, b in itertools.combinations(chosen, 2):
        result = compare(lists.entries[a], lists.entries[b], rule)
        if result.compared >= MIN_SHARED_CONCEPTS:
            found.append((result, a, b))
    return found


def spread(values: list[float]) -> tuple[str, ...]:
    """Mean, median, 95th and 99th percentile and highest value, as percentages."""
    return tuple(f"{100 * v:.1f}%" for v in (statistics.mean(values), statistics.median(values), quantile(values, .95),
                                            quantile(values, .99), max(values)))


def lookalike_sections(lists: Wordlists, iecor: IeCor, classes: SoundClasses) -> list[str]:
    glottolog = lists.glottolog
    families = lists.one_per_family(MIN_CONCEPTS)
    languages = lists.one_per_language(MIN_CONCEPTS)
    unrelated = unrelated_comparisons(lists, MIN_CONCEPTS)
    shares = [result.share for result, _, _ in unrelated]
    datasets = Counter(lists.languages[i]["Dataset"] for i in families.values())
    lines = ["## 5. Look-alikes between unrelated languages (Lexibank)", "", "### 5.1 Selection", "",
             f"Concepts: the {len(lists.concepts)} of Lexibank that stand on Swadesh's list of 1955 (its `Core_Concept` column: "
             f"{CONCEPT_LIST}). The first listed word of a concept is used. Wordlists with at least {MIN_CONCEPTS} of these "
             f"concepts: {len(languages):,} languages of {len(families)} Glottolog families and isolates, of which one "
             f"list per family is kept (most concepts, then the lowest SHA-256 of its ID). That gives "
             f"{len(unrelated):,} pairs of languages from different families that share at least {MIN_SHARED_CONCEPTS} concepts "
             f"(median {statistics.median(r.compared for r, _, _ in unrelated):.0f}). Source datasets of the {len(families)} "
             "lists: " + ", ".join(f"{name} {count}" for name, count in sorted(datasets.items(), key=lambda i: (-i[1], i[0])))
             + ".", "", "### 5.2 Unrelated pairs", ""]
    lines += table(("Words alike", "Pairs", "Share of pairs"),
                   [(count, f"{pairs:,}", percent(pairs, len(unrelated)))
                    for count, pairs in sorted(Counter(r.alike for r, _, _ in unrelated).items())])
    expected = statistics.mean(r.expected / r.compared for r, _, _ in unrelated)
    mean, median, p95, p99, top = spread(shares)
    lines += [f"Share of compared concepts that look alike: mean {mean}, median {median}, 95% of pairs below {p95}, 99% below "
              f"{p99}, highest {top}. If the words of one list were dealt out to the meanings at random, the mean would be "
              f"{100 * expected:.1f}%.", "", "Pairs with most look-alikes:", ""]
    rows = []
    for result, a, b in sorted(unrelated, key=lambda item: (-item[0].share, item[1], item[2]))[:12]:
        rows.append((f"{glottolog.name_of_list(lists, a)} – {glottolog.name_of_list(lists, b)}",
                     f"{result.alike}/{result.compared}", percent(result.alike, result.compared),
                     f"{result.expected:.1f}", shown_lookalikes(lists, a, b, 6)))
    lines += table(("Languages", "Alike", "Share", "Expected at random", "First look-alikes"), rows)

    lines += ["### 5.3 What the rule and the sample change", ""]
    rows = [("base rule", f"{len(unrelated):,}", *spread(shares))]
    for rule in ("first consonant only", "no-consonant words match", "any listed word"):
        values = [r.share for r, _, _ in unrelated_comparisons(lists, MIN_CONCEPTS, rule)]
        rows.append((rule, f"{len(values):,}", *spread(values)))
    for minimum in (70, 90):
        values = [r.share for r, _, _ in unrelated_comparisons(lists, minimum)]
        rows.append((f"lists with at least {minimum} concepts", f"{len(values):,}", *spread(values)))
    for label, same in (("pairs in the same macroarea", True), ("pairs in different macroareas", False)):
        values = [r.share for r, a, b in unrelated
                  if (lists.languages[a]["Macroarea"] == lists.languages[b]["Macroarea"]) == same]
        rows.append((label, f"{len(values):,}", *spread(values)))
    for label, same in (("pairs from one source dataset", True), ("pairs from different source datasets", False)):
        values = [r.share for r, a, b in unrelated
                  if (lists.languages[a]["Dataset"] == lists.languages[b]["Dataset"]) == same]
        rows.append((label, f"{len(values):,}", *spread(values)))
    lines += table(("Variant", "Pairs", "Mean", "Median", "95% below", "99% below", "Highest"), rows)

    lines += ["If the meaning may differ too: mean share of one language's words that find a look-alike among the other "
              "language's words for 1, 5, 10 or all of the list's meanings (meanings picked at random; exact "
              "expectation over the same unrelated pairs).", ""]
    rows = [(("all" if k > 100 else k), f"{100 * statistics.mean(looser_meanings(lists.entries[a], lists.entries[b], k) for _, a, b in unrelated):.1f}%")
            for k in (1, 5, 10, 1000)]
    lines += table(("Meanings allowed", "Words with a look-alike"), rows)

    # related and unrelated pairs from one source
    ordered = sorted(shares)
    recurrences = sorted(recurrence(lists.entries[a], lists.entries[b]) for _, a, b in unrelated)

    def above(values: list[float], value: float) -> str:
        return percent(sum(v >= value for v in values), len(values))

    lines += ["### 5.4 Known pairs, related and not", "",
              "All from one source (NorthEuraLex, 95 of the 100 concepts). \"Rank\": share of the unrelated pairs of 5.2 that "
              "reach at least this value. Recurrence compares the first sounds of the words: how often the same two sounds "
              "meet again, divided by the number expected if the words were dealt out at random (1 = chance). It needs no "
              "similarity: English f with Latin p counts as much as n with n.", "",
              f"Unrelated pairs of 5.2, recurrence: mean {statistics.mean(recurrences):.2f}, median "
              f"{statistics.median(recurrences):.2f}, 95% below {quantile(recurrences, .95):.2f}, 99% below "
              f"{quantile(recurrences, .99):.2f}, highest {recurrences[-1]:.2f}.", ""]
    rows = []
    for a, b in LOOKALIKE_PAIRS:
        x, y = lists.entries[lists.named(a)], lists.entries[lists.named(b)]
        result, repeated = compare(x, y), recurrence(x, y)
        family_a, family_b = (glottolog.family_of(lists.languages[lists.named(n)]["Glottocode"])
                              for n in (a, b))
        rows.append((f"{a} – {b}", glottolog.rows[family_a]["Name"] if family_a == family_b else "different families",
                     f"{result.alike}/{result.compared}", percent(result.alike, result.compared), above(ordered, result.share),
                     f"{repeated:.2f}", above(recurrences, repeated), repeated_meetings(x, y)))
    lines += table(("Pair", "Family", "Alike", "Share", "Rank", "Recurrence", "Rank", "Commonest meetings"), rows)

    lines += all_pairs_of_one_source(lists, quantile(shares, .99), quantile(recurrences, .99))
    lines += ["The look-alikes themselves: " + " ".join(
        f"**{a} – {b}**: {shown_lookalikes(lists, lists.named(a), lists.named(b), 20)}." for a, b in LOOKALIKE_EXAMPLES), ""]
    lines += one_language_against_families(lists, families, "English")
    lines += against_experts(iecor, classes)
    return lines


def shown_lookalikes(lists: Wordlists, a: str, b: str, limit: int) -> str:
    x, y = lists.entries[a], lists.entries[b]
    found = [c for c in sorted(x) if c in y and x[c][0].first_two == y[c][0].first_two != "HH"]
    shown = ", ".join(f"{lists.concepts[c]} *{x[c][0].form.replace('_', ' ')}* – *{y[c][0].form.replace('_', ' ')}*"
                      for c in found[:limit])
    return shown or "none"


def all_pairs_of_one_source(lists: Wordlists, share_limit: float, recurrence_limit: float) -> list[str]:
    glottolog = lists.glottolog
    members = {i: glottolog.family_of(row["Glottocode"]) for i, row in lists.languages.items()
               if row["Dataset"] == ONE_SOURCE}
    groups = defaultdict(list)
    for a, b in itertools.combinations(sorted(members), 2):
        key = glottolog.rows[members[a]]["Name"] if members[a] == members[b] else "different families"
        x, y = lists.entries[a], lists.entries[b]
        groups[key].append((compare(x, y).share, recurrence(x, y)))
    lines = [f"All pairs of the {len(members)} lists of that source. \"Over the 99% line\": pairs above the value that 99% of the "
             f"unrelated pairs of 5.2 stay below ({100 * share_limit:.1f}% alike, recurrence {recurrence_limit:.2f}).", ""]
    rows = []
    for key, pairs in sorted(groups.items(), key=lambda item: (item[0] == "different families", -len(item[1]), item[0])):
        alike, repeated = [p[0] for p in pairs], [p[1] for p in pairs]
        rows.append((key, f"{len(pairs):,}", f"{100 * statistics.median(alike):.1f}%", f"{100 * min(alike):.1f}%",
                     f"{100 * max(alike):.1f}%", percent(sum(v > share_limit for v in alike), len(pairs)),
                     percent(sum(v > recurrence_limit for v in repeated), len(pairs)),
                     percent(sum(v > share_limit or w > recurrence_limit for v, w in pairs), len(pairs))))
    return lines + table(("Pairs within", "Pairs", "Median alike", "Lowest", "Highest", "Alike over the 99% line",
                          "Recurrence over the 99% line", "Either"), rows)


def one_language_against_families(lists: Wordlists, families: dict[str, str], name: str) -> list[str]:
    own = lists.named(name)
    glottolog = lists.glottolog
    own_family = glottolog.family_of(lists.languages[own]["Glottocode"])
    found = sorted(((compare(lists.entries[own], lists.entries[other]), other) for family, other in families.items()
                    if family != own_family), key=lambda item: (-item[0].alike, item[1]))
    counts = [r.alike for r, _ in found]
    lines = [f"{name} against one language of each of the {len(found)} other families and isolates: mean {statistics.mean(counts):.1f} "
             f"look-alikes, at most {max(counts)}, none with {sum(c == 0 for c in counts)}. The highest: "
             + " ".join(f"**{glottolog.name_of_list(lists, other)}** {r.alike}/{r.compared}: {shown_lookalikes(lists, own, other, 10)}."
                        for r, other in found[:4]), ""]
    return lines


def against_experts(iecor: IeCor, classes: SoundClasses) -> list[str]:
    lines = ["### 5.5 The same rule on words experts have judged", "",
             "IE-CoR's 170 meanings, first listed word of each, IE-CoR's phonemic transcription. *Cognate*: the two words share "
             "a cognate set that is no parallel loan set.", ""]
    rows, misses, false_friends = [], {}, {}
    for a, b in EXPERT_PAIRS:
        both, only_cognate, only_alike, compared = [], [], [], 0
        for meaning, name in iecor.meanings.items():
            x, y = (iecor.words[iecor.id_of[n]].get(meaning, [None])[0] for n in (a, b))
            if not x or not y or not x.segments or not y.segments:
                continue
            compared += 1
            keys = [first_two(classes.get(s) for s in w.segments if s != "+") for w in (x, y)]
            alike = keys[0] == keys[1] != "HH"
            cognate = bool((x.sets & y.sets) - iecor.parallel)
            shown = f"{name} {x.form}–{y.form}"
            if alike and cognate:
                both.append(shown)
            elif cognate:
                only_cognate.append(shown)
            elif alike:
                only_alike.append(shown)
        cognates = len(both) + len(only_cognate)
        rows.append((f"{a} – {b}", compared, cognates, len(both) + len(only_alike), len(both),
                     percent(len(both), cognates), len(only_alike)))
        misses[a, b], false_friends[a, b] = only_cognate, only_alike
    lines += table(("Pair", "Meanings", "Cognate", "Alike", "Both", "Cognates that look alike", "Alike, not cognate"), rows)
    for pair in (("English", "Hindi"), ("English", "Spanish"), ("English", "German")):
        lines += [f"{pair[0]} – {pair[1]}, cognate but not alike: " + (", ".join(misses[pair]) or "none")
                  + ". Alike but not cognate: " + (", ".join(false_friends[pair]) or "none") + ".", ""]
    return lines


# ---------------------------------------------------------------- Glottolog

class Glottolog:
    def __init__(self, path: Path):
        self.rows = {row["ID"]: row for row in read_csv(path)}
        self.top = [r for r in self.rows.values() if r["Level"] == "family" and not r["Family_ID"]]
        self.groupings = {r["ID"] for r in self.top if r["Name"] in NON_GENEALOGICAL}
        if len(self.groupings) != len(NON_GENEALOGICAL):
            raise ValueError("Glottolog's non-genealogical groups have changed")
        self.languages = [r for r in self.rows.values() if r["Level"] == "language"]
        self.isolates = [r for r in self.languages if not r["Family_ID"]]
        if any(r["Is_Isolate"] != "true" for r in self.isolates):
            raise ValueError("a language without a family is not marked as an isolate")
        self.sizes = Counter(r["Family_ID"] for r in self.languages
                             if r["Family_ID"] and r["Family_ID"] not in self.groupings)

    def language_of(self, glottocode: str) -> Optional[str]:
        """The genealogically classified language a Glottocode stands for; None for families and other groups."""
        row = self.rows.get(glottocode)
        if row and row["Level"] == "dialect":
            row = self.rows[row["Language_ID"]]
        if not row or row["Level"] != "language" or row["Family_ID"] in self.groupings:
            return None
        return row["ID"]

    def family_of(self, glottocode: str) -> str:
        """Top-level family of a language, dialect or subfamily; an isolate is its own family."""
        row = self.rows[glottocode]
        return row["Family_ID"] or row["Language_ID"] or row["ID"]

    def name_of_list(self, lists: Wordlists, list_id: str) -> str:
        language = self.language_of(lists.languages[list_id]["Glottocode"])
        family = self.family_of(language)
        return f"{self.rows[language]['Name']} ({'isolate' if family == language else self.rows[family]['Name']})"


def glottolog_tables(current: Glottolog, later: Glottolog) -> list[str]:
    total = sum(current.sizes.values()) + len(current.isolates)
    lines = ["## 6. Families of the world (Glottolog)", "", "### 6.1 How many", ""]
    rows = []
    for label, pick in (("Top-level nodes above languages", lambda g: len(g.top)),
                        ("– non-genealogical groups", lambda g: len(g.groupings)),
                        ("– families", lambda g: len(g.sizes)),
                        ("Isolates", lambda g: len(g.isolates)),
                        ("Families and isolates", lambda g: len(g.sizes) + len(g.isolates)),
                        ("Languages in families or isolates", lambda g: sum(g.sizes.values()) + len(g.isolates)),
                        ("Languages in families", lambda g: sum(g.sizes.values())),
                        ("Languages in the five largest families", lambda g: sum(sorted(g.sizes.values())[-5:])),
                        ("Families of five languages or fewer", lambda g: sum(n <= 5 for n in g.sizes.values()))):
        rows.append((label, f"{pick(current):,}", f"{pick(later):,}"))
    lines += table(("", "Glottolog 5.3", "Glottolog 5.4"), rows)
    lines += ["Non-genealogical groups in 5.3: " + ", ".join(
        f"{current.rows[g]['Name']} {sum(r['Family_ID'] == g for r in current.languages)}"
        for g in sorted(current.groupings, key=lambda g: current.rows[g]["Name"])) + ".", "",
              "### 6.2 Sizes (5.3)", ""]
    sizes = sorted(current.sizes.values(), reverse=True)
    everyone = sizes + [1] * len(current.isolates)
    bands = [(1, 1), (2, 2), (3, 5), (6, 10), (11, 20), (21, 50), (51, 100), (101, 500), (501, 10 ** 6)]
    lines += table(("Languages in the family", "Families", "Share of families", "Languages", "Share of languages"),
                   [("1 (isolate)" if high == 1 else f"{low}" if low == high else f"{low}–{high}" if high < 10 ** 6
                     else f"over {low - 1}", len(band), percent(len(band), len(everyone)), f"{sum(band):,}",
                     percent(sum(band), total))
                    for low, high in bands for band in [[s for s in everyone if low <= s <= high]]])
    halves = next(i for i in range(1, len(sizes)) if sum(sizes[:i]) * 2 >= total)
    lines += [f"Median size: {statistics.median(sizes):g} languages among families, {statistics.median(everyone):g} with isolates "
              f"as families of one. The {halves} largest families hold half of all languages "
              f"({percent(sum(sizes[:halves]), total)}); the 10 largest hold {percent(sum(sizes[:10]), total)}.", "",
              "### 6.3 The largest families (5.3)", ""]
    ranked = sorted(current.sizes.items(), key=lambda item: (-item[1], item[0]))
    lines += table(("Family", "Languages", "Share", "Running share"),
                   [(current.rows[f]["Name"], f"{n:,}", percent(n, total), percent(sum(sizes[:i]), total))
                    for i, (f, n) in enumerate(ranked[:15], 1)])
    by_area = defaultdict(Counter)
    for row in current.isolates:
        by_area[row["Macroarea"] or "not stated"]["isolates"] += 1
    home = defaultdict(Counter)
    for row in current.languages:
        if row["Family_ID"] in current.sizes:
            home[row["Family_ID"]][row["Macroarea"]] += 1
    for family, areas in home.items():
        area = min(areas.items(), key=lambda item: (-item[1], item[0]))[0]
        by_area[area]["families"] += 1
    for row in current.languages:
        if row["Family_ID"] in current.sizes or not row["Family_ID"]:
            by_area[row["Macroarea"] or "not stated"]["languages"] += 1
    lines += ["### 6.4 By macroarea (5.3)", "",
              "A family counts in the macroarea where most of its languages are.", ""]
    return lines + table(("Macroarea", "Families", "Isolates", "Languages"),
                         [(area, c["families"], c["isolates"], f"{c['languages']:,}")
                          for area, c in sorted(by_area.items(), key=lambda item: (-item[1]["languages"], item[0]))])


# ---------------------------------------------------------------- report

def input_table(folder: Path) -> list[str]:
    rows = []
    for path in sorted(p for p in folder.rglob("*") if p.is_file()):
        rows.append((path.relative_to(folder).as_posix(), f"{path.stat().st_size:,}",
                     f"`{hashlib.sha256(path.read_bytes()).hexdigest()[:16]}`"))
    return ["## 1. Inputs", ""] + table(("File", "Bytes", "SHA-256, first 16"), rows)


def main() -> None:
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    folder, out = Path(sys.argv[1]), Path(sys.argv[2])
    iecor = IeCor(folder / "iecor")
    glottolog = Glottolog(folder / "glottolog" / "languages.csv")
    later = Glottolog(folder / "glottolog-5.4" / "languages.csv")
    classes = SoundClasses()
    lists = Wordlists(folder / "lexibank", glottolog, classes)

    lines = ["# Related languages in numbers", "",
             "Generated by `family_counts.py` from the files `fetch.sh` downloads; do not edit by hand. Units and counting "
             "rules are described at the top of the script.", ""]
    lines += input_table(folder)
    lines += iecor_overview(iecor)
    lines += pair_tables(iecor)
    lines += distance_table(iecor)
    lines += old_and_modern(iecor)
    lines += romance_and_latin(iecor)
    lines += agreement_test(iecor)
    lines += loan_tables(iecor)
    lines += correspondences(iecor, classes)
    lines += lookalike_sections(lists, iecor, classes)
    lines += glottolog_tables(glottolog, later)
    out.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
