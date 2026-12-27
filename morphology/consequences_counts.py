#!/usr/bin/env python3
"""Count what tends to go with morphological properties in WALS and Grambank: tone, word order, locus of marking,
pronominal subjects, free word order, inflection classes and suppletion, numeral classifiers, syllable structure.

Usage:
    python3 -I consequences_counts.py <wals_cldf_dir> <grambank_cldf_dir> <out_md>

<wals_cldf_dir> holds values.csv, codes.csv, languages.csv and parameters.csv of WALS CLDF v2020.6
(https://github.com/cldf-datasets/wals/tree/v2020.6/cldf). <grambank_cldf_dir> holds values.csv, languages.csv and
parameters.csv of Grambank v1.0.3 (https://github.com/grambank/grambank/tree/v1.0.3/cldf). fetch.sh downloads them
and checks their SHA-256 sums. Standard library only; the counting conventions follow morphology_counts.py.
"""
import csv
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from math import comb, sqrt
from pathlib import Path
from typing import Callable, Optional

MACROAREAS = ["Africa", "Eurasia", "Papunesia", "Australia", "North America", "South America"]
# WALS files these under one pseudo-genus each although they share no ancestry.
UNGROUPED_GENERA = {"genus-creolesandpidgins", "genus-signlanguages"}
# A compared group smaller than this, or fewer positive languages than this in a comparison, is too small to read.
SMALL_GROUP = 10
FEW_POSITIVES = 5
# Longer language lists are summarised by family.
LIST_LIMIT = 30
# Second compared group meaning "every other row of the table".
REST = "All other rows"
BOUND_TAM = ["GB082", "GB083", "GB084", "GB086", "GB312"]


# ---------------------------------------------------------------- model


@dataclass(frozen=True)
class Language:
    id: str
    name: str
    family: str
    unit: str  # unit of the genealogical control: genus in WALS, family in Grambank
    macroarea: str
    glottocode: str


@dataclass(frozen=True)
class Units:
    singular: str
    plural: str


GENERA = Units("genus", "genera")
FAMILIES = Units("family", "families")


@dataclass
class Grouping:
    title: str
    categories: list[str]
    classify: Callable[[str], Optional[str]]  # language id -> category, None when not coded or left out


@dataclass
class Comparison:
    key: str
    question: str
    rows: Grouping
    outcome: Grouping
    yes: str  # the outcome category whose share is compared
    compared: tuple[str, str]  # two row categories, the second may be REST
    list_yes_in: Optional[str] = None  # list the languages of this row that have the outcome
    list_no_in: Optional[str] = None  # list the languages of this row that lack it


def read_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


# ---------------------------------------------------------------- data


class Wals:
    def __init__(self, directory: Path):
        self.languages: dict[str, Language] = {}
        for row in read_csv(directory / "languages.csv"):
            if not row["Genus"]:
                continue  # family, subfamily and genus rows
            if row["Macroarea"] not in MACROAREAS:
                raise ValueError(f"unknown macroarea {row['Macroarea']!r} for {row['ID']}")
            genus_id = row["Parent_ID"]
            unit = f"lang:{row['ID']}" if genus_id in UNGROUPED_GENERA else genus_id
            self.languages[row["ID"]] = Language(row["ID"], row["Name"], row["Family"], unit, row["Macroarea"],
                                                 row["Glottocode"])
        self.values: dict[str, dict[str, int]] = defaultdict(dict)
        for row in read_csv(directory / "values.csv"):
            if row["Language_ID"] not in self.languages:
                raise ValueError(f"value for unknown language {row['Language_ID']}")
            self.values[row["Parameter_ID"]][row["Language_ID"]] = int(row["Value"])
        self.code_names = {(row["Parameter_ID"], int(row["Number"])): row["Name"]
                           for row in read_csv(directory / "codes.csv")}
        self.parameter_names = {row["ID"]: row["Name"] for row in read_csv(directory / "parameters.csv")}

    def grouping(self, parameter: str, groups: list[tuple[str, set]], left_out: frozenset = frozenset(),
                 title: Optional[str] = None) -> Grouping:
        """Every code of the parameter must belong to one group or be left out on purpose."""
        if parameter not in self.parameter_names:
            raise ValueError(f"WALS has no parameter {parameter}")
        codes = {number for (param, number) in self.code_names if param == parameter}
        lookup = {code: label for label, members in groups for code in members}
        unknown = codes - set(lookup) - left_out
        stray = (set(lookup) | left_out) - codes
        if unknown or stray:
            raise ValueError(f"{parameter}: codes {sorted(unknown)} not grouped, {sorted(stray)} do not exist")
        values = self.values[parameter]
        return Grouping(title or f"{parameter} {self.parameter_names[parameter]}", [label for label, _ in groups],
                        lambda language_id: lookup.get(values.get(language_id)))


class Grambank:
    def __init__(self, directory: Path):
        self.languages: dict[str, Language] = {}
        for row in read_csv(directory / "languages.csv"):
            if row["level"] != "language":
                continue  # dialect rows; morphology_counts.py leaves them out of the counts as well
            if row["Macroarea"] not in MACROAREAS:
                raise ValueError(f"unknown macroarea {row['Macroarea']!r} for {row['ID']}")
            if row["Family_level_ID"]:
                unit, family = row["Family_level_ID"], row["Family_name"]
            else:
                unit, family = f"isolate:{row['ID']}", f"Isolate ({row['Name']})"
            self.languages[row["ID"]] = Language(row["ID"], row["Name"], family, unit, row["Macroarea"],
                                                 row["Glottocode"])
        self.parameter_names = {row["ID"]: row["Name"] for row in read_csv(directory / "parameters.csv")}
        self.answers: dict[str, dict[str, str]] = defaultdict(dict)
        for row in read_csv(directory / "values.csv"):
            self.answers[row["Language_ID"]][row["Parameter_ID"]] = row["Value"]

    def answer(self, language_id: str, feature: str) -> Optional[str]:
        if feature not in self.parameter_names:
            raise ValueError(f"Grambank has no feature {feature}")
        value = self.answers.get(language_id, {}).get(feature)
        if value not in (None, "0", "1", "?"):
            raise ValueError(f"unexpected value {value!r} of binary feature {feature} for {language_id}")
        return value

    def any_of(self, language_id: str, features: list[str]) -> Optional[bool]:
        """Yes if any feature is 1, no if all are 0, unknown otherwise."""
        answers = [self.answer(language_id, feature) for feature in features]
        if "1" in answers:
            return True
        if all(answer == "0" for answer in answers):
            return False
        return None

    def binary(self, title: str, features: list[str], yes_label: str, no_label: str) -> Grouping:
        def classify(language_id: str) -> Optional[str]:
            value = self.any_of(language_id, features)
            return None if value is None else (yes_label if value else no_label)
        return Grouping(title, [yes_label, no_label], classify)


def joined(wals: Wals, grambank: Grambank, grouping: Grouping) -> Grouping:
    """A Grambank grouping read for a WALS language through the Grambank language with the same Glottocode."""
    def classify(language_id: str) -> Optional[str]:
        glottocode = wals.languages[language_id].glottocode
        return grouping.classify(glottocode) if glottocode in grambank.languages else None
    return Grouping(f"{grouping.title} (Grambank, matched by Glottocode)", grouping.categories, classify)


# ---------------------------------------------------------------- formatting and statistics


def pct(part: float, whole: float) -> str:
    """Whole percent, with one decimal near 0% and 100% so that a share never rounds to 0% or 100%."""
    if whole == 0:
        return "n/a"
    share = 100 * part / whole
    if 0 < share < 1 or 99 < share < 100:
        return f"{share:.1f}%"
    return f"{share:.0f}%"


def num(value: float) -> str:
    return f"{round(value, 1):g}"


def fmt_p(p: float) -> str:
    return "p < 0.001" if p < 0.001 else f"p = {p:.3f}"


def fmt_v(value: Optional[float]) -> str:
    return "n/a" if value is None else f"{value:.2f}"


def table(header: list[str], rows: list[list[str]]) -> list[str]:
    lines = ["| " + " | ".join(header) + " |", "|" + " --- |" * len(header)]
    return lines + ["| " + " | ".join(row) + " |" for row in rows]


def fisher_two_sided(a: int, b: int, c: int, d: int) -> float:
    """Two-sided Fisher's exact test for the 2x2 table [[a, b], [c, d]]."""
    row1, row2, col1 = a + b, c + d, a + c
    denominator = comb(row1 + row2, col1)

    def probability(x: int) -> float:
        return comb(row1, x) * comb(row2, col1 - x) / denominator

    observed = probability(a)
    low, high = max(0, col1 - row2), min(row1, col1)
    return min(1.0, sum(p for x in range(low, high + 1) if (p := probability(x)) <= observed * (1 + 1e-9)))


def cramers_v(cells: dict[tuple[str, str], float]) -> Optional[float]:
    rows = sorted({row for row, _ in cells})
    cols = sorted({col for _, col in cells})
    if len(rows) < 2 or len(cols) < 2:
        return None
    total = sum(cells.values())
    row_sums = {row: sum(weight for (r, _), weight in sorted(cells.items()) if r == row) for row in rows}
    col_sums = {col: sum(weight for (_, c), weight in sorted(cells.items()) if c == col) for col in cols}
    chi2 = 0.0
    for row in rows:
        for col in cols:
            expected = row_sums[row] * col_sums[col] / total
            chi2 += (cells.get((row, col), 0.0) - expected) ** 2 / expected
    return sqrt(chi2 / (total * (min(len(rows), len(cols)) - 1)))


def unit_majority(languages: list[Language], is_yes: Callable[[Language], bool]) -> tuple[float, int, int, int]:
    """Per unit, the outcome most of its languages have. Returns (yes with ties as half, units, clear yes, clear no)."""
    per_unit: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    for language in languages:
        per_unit[language.unit][0 if is_yes(language) else 1] += 1
    clear_yes = sum(1 for yes, no in per_unit.values() if yes > no)
    clear_no = sum(1 for yes, no in per_unit.values() if no > yes)
    ties = len(per_unit) - clear_yes - clear_no
    return clear_yes + ties / 2, len(per_unit), clear_yes, clear_no


def family_listing(languages: list[Language]) -> str:
    families = Counter(language.family for language in languages)
    return ", ".join(f"{family} {count}" for family, count in sorted(families.items(), key=lambda x: (-x[1], x[0])))


def language_listing(languages: list[Language]) -> str:
    ordered = sorted(languages, key=lambda x: (x.macroarea, x.family, x.name))
    if len(ordered) > LIST_LIMIT:
        return f"{len(ordered)} languages, by family: {family_listing(ordered)}."
    return "; ".join(f"{language.name} ({language.family}, {language.macroarea})" for language in ordered) + "."


# ---------------------------------------------------------------- one comparison


@dataclass
class Result:
    key: str
    question: str
    first: str
    second: str
    first_share: str
    second_share: str
    first_units: str
    second_units: str
    language_p: float
    unit_p: float
    areas: str
    small: bool


def comparison_section(languages: dict[str, Language], spec: Comparison, units: Units) -> tuple[list[str], Result]:
    pairs = []
    for language in languages.values():
        row, outcome = spec.rows.classify(language.id), spec.outcome.classify(language.id)
        if row is not None and outcome is not None:
            pairs.append((language, row, outcome))
    if spec.yes not in spec.outcome.categories:
        raise ValueError(f"{spec.key}: {spec.yes!r} is not an outcome category")
    row_categories = [r for r in spec.rows.categories if any(row == r for _, row, _ in pairs)]
    col_categories = [c for c in spec.outcome.categories if any(col == c for _, _, col in pairs)]
    first, second = spec.compared
    for label in (first, second):
        if label != REST and label not in spec.rows.categories:
            raise ValueError(f"{spec.key}: {label!r} is not a row category")
    is_yes = lambda language: spec.outcome.classify(language.id) == spec.yes

    def members(row: Optional[str], area: Optional[str] = None) -> list[Language]:
        if row == REST:
            chosen = [language for language, r, _ in pairs if r != first]
        else:
            chosen = [language for language, r, _ in pairs if row is None or r == row]
        return [language for language in chosen if area is None or language.macroarea == area]

    all_units = {language.unit for language, _, _ in pairs}
    family_note = "" if units is FAMILIES else f", {len({language.family for language, _, _ in pairs})} families"
    out = [f"### {spec.key}. {spec.question}", "",
           f"Rows: {spec.rows.title}. Columns: {spec.outcome.title}.", "",
           f"Languages coded for both: {len(pairs)} ({len(all_units)} {units.plural}{family_note}).", ""]

    cross_rows = []
    for r in row_categories + [None]:
        group = members(r)
        cells = [f"{sum(1 for x in group if spec.outcome.classify(x.id) == c)} "
                 f"({pct(sum(1 for x in group if spec.outcome.classify(x.id) == c), len(group))})"
                 for c in col_categories]
        cross_rows.append([r or "All"] + cells + [str(len(group))])
    out += ["Languages (share of the row):", ""]
    out += table([f"{spec.rows.title} \\ {spec.outcome.title}"] + col_categories + ["All"], cross_rows)

    unit_rows = []
    for r in row_categories + [None]:
        group = members(r)
        majority, unit_count, _, _ = unit_majority(group, is_yes)
        unit_rows.append([r or "All (base rate)", f"{sum(1 for x in group if is_yes(x))} / {len(group)}",
                          pct(sum(1 for x in group if is_yes(x)), len(group)),
                          f"{num(majority)} / {unit_count}", pct(majority, unit_count)])
    out += ["", f"{spec.yes} by row, by language and by {units.singular} (each {units.singular} counts once, for "
                f"the value most of its languages have; a tie counts half):", ""]
    out += table(["Row", f"Languages: {spec.yes}", "Share", f"{units.plural.capitalize()}: {spec.yes}", "Share"],
                 unit_rows)

    observed = Counter((row, col) for _, row, col in pairs)
    sizes = Counter(language.unit for language, _, _ in pairs)
    weighted: dict[tuple[str, str], float] = defaultdict(float)
    for language, row, col in pairs:
        weighted[(row, col)] += 1 / sizes[language.unit]
    out += ["", f"Cramér's V on the whole table: {fmt_v(cramers_v({k: float(v) for k, v in observed.items()}))} by "
                f"language; {fmt_v(cramers_v(dict(weighted)))} with each {units.singular} weighted to 1. "
                f"0 = independent, 1 = one feature fixes the other."]

    group_a, group_b = members(first), members(second)
    yes_a, yes_b = sum(1 for x in group_a if is_yes(x)), sum(1 for x in group_b if is_yes(x))
    maj_a, units_a, clear_yes_a, clear_no_a = unit_majority(group_a, is_yes)
    maj_b, units_b, clear_yes_b, clear_no_b = unit_majority(group_b, is_yes)
    language_p = fisher_two_sided(yes_a, len(group_a) - yes_a, yes_b, len(group_b) - yes_b)
    unit_p = fisher_two_sided(clear_yes_a, clear_no_a, clear_yes_b, clear_no_b)
    difference = (100 * yes_a / len(group_a) - 100 * yes_b / len(group_b)) if group_a and group_b else 0.0
    ratio = (f"{(yes_a / len(group_a)) / (yes_b / len(group_b)):.1f} times"
             if group_a and group_b and yes_b else "n/a")
    out += ["", f"{first} against {second.lower() if second == REST else second}: {spec.yes} in {yes_a} of "
                f"{len(group_a)} ({pct(yes_a, len(group_a))}) against {yes_b} of {len(group_b)} "
                f"({pct(yes_b, len(group_b))}), a difference of {difference:+.0f} points ({ratio}); Fisher's exact "
                f"test, two-sided, {fmt_p(language_p)}. By {units.singular}: {pct(maj_a, units_a)} of {units_a} "
                f"against {pct(maj_b, units_b)} of {units_b} ({fmt_p(unit_p)}, ties left out)."]
    small = min(len(group_a), len(group_b)) < SMALL_GROUP or yes_a + yes_b < FEW_POSITIVES
    if small:
        out += ["", f"Too small to read: a compared group has fewer than {SMALL_GROUP} languages, or both together "
                    f"have fewer than {FEW_POSITIVES} with {spec.yes!r}."]

    overall = (maj_a / units_a if units_a else 0) - (maj_b / units_b if units_b else 0)
    area_rows, holding, defined, ties = [], 0, 0, 0
    for area in MACROAREAS:
        cells, shares = [], []
        for group in (first, second):
            chosen = members(group, area)
            majority, unit_count, _, _ = unit_majority(chosen, is_yes)
            yes_count = sum(1 for x in chosen if is_yes(x))
            cells.append(f"{yes_count} / {len(chosen)} lg; {num(majority)} / {unit_count} {units.plural}")
            shares.append(None if unit_count == 0 else majority / unit_count)
        if None in shares:
            verdict = "n/a"
        else:
            defined += 1
            verdict = "higher" if shares[0] > shares[1] else ("tie" if shares[0] == shares[1] else "lower")
            holding += (verdict == "higher" and overall > 0) or (verdict == "lower" and overall < 0)
            ties += verdict == "tie"
        area_rows.append([area] + cells + [verdict])
    out += ["", f"By macroarea, {spec.yes} in each compared group (languages; {units.plural} by majority):", ""]
    out += table(["Macroarea", first, second, f"{first}, by {units.singular}"], area_rows)
    direction = "higher" if overall > 0 else ("lower" if overall < 0 else "equal")
    areas = f"{holding} of {defined}" + (f" ({ties} tied)" if ties else "")
    out += ["", f"By {units.singular}, the share is {direction} in {first} over the whole sample; the same direction "
                f"holds in {areas} macroareas with data in both groups."]

    if spec.list_yes_in:
        chosen = [x for x in members(spec.list_yes_in) if is_yes(x)]
        out += ["", f"{spec.list_yes_in} with {spec.yes}: {language_listing(chosen) if chosen else 'none.'}"]
    if spec.list_no_in:
        chosen = [x for x in members(spec.list_no_in) if not is_yes(x)]
        out += ["", f"{spec.list_no_in} without {spec.yes}: {language_listing(chosen) if chosen else 'none.'}"]

    result = Result(spec.key, spec.question, first, second, f"{yes_a}/{len(group_a)} ({pct(yes_a, len(group_a))})",
                    f"{yes_b}/{len(group_b)} ({pct(yes_b, len(group_b))})",
                    f"{pct(maj_a, units_a)} of {units_a}", f"{pct(maj_b, units_b)} of {units_b}",
                    language_p, unit_p, areas, small)
    return out, result


# ---------------------------------------------------------------- the comparisons


def wals_groupings(w: Wals) -> dict[str, Grouping]:
    return {
        "tone": w.grouping("13A", [("Tone", {2, 3}), ("No tone", {1})]),
        "affixation": w.grouping("26A", [("Little affixation", {1}), ("Suffixing", {2, 3}), ("Equal", {4}),
                                         ("Prefixing", {5, 6})]),
        "affixing": w.grouping("26A", [("Little affixation", {1}), ("Affixing", {2, 3, 4, 5, 6})]),
        "suffixing": w.grouping("26A", [("Suffixing", {2, 3}), ("Equal", {4}), ("Prefixing", {5, 6}),
                                        ("Little affixation", {1})]),
        "ta_inflection": w.grouping("69A", [("No tense-aspect inflection", {5}),
                                            ("Tense-aspect affixes", {1, 2, 4})], left_out=frozenset({3}),
                                    title="69A Position of Tense-Aspect Affixes (tense-aspect tone left out)"),
        "synthesis": w.grouping("22A", [("0-3 categories", {1, 2}), ("4-5 categories", {3}),
                                        ("6 or more categories", {4, 5, 6, 7})]),
        "synthesis_high": w.grouping("22A", [("6 or more categories", {4, 5, 6, 7}), ("4-5 categories", {3}),
                                             ("0-3 categories", {1, 2})]),
        "fusion": w.grouping("20A", [("Some isolating formative", {2, 7}), ("Concatenative only", {1, 6})],
                             left_out=frozenset({3, 4, 5}),
                             title="20A Fusion (values with tonal formatives left out)"),
        "fusion_classes": w.grouping("20A", [("Concatenative only", {1, 6}),
                                             ("Some isolating or tonal formative", {2, 3, 4, 5, 7})]),
        "order": w.grouping("81A", [("SOV", {1}), ("SVO", {2}), ("Verb-initial", {3, 4}),
                                    ("Object-initial", {5, 6}), ("No dominant order", {7})]),
        "free_order": w.grouping("81A", [("No dominant order", {7}), ("SOV", {1}), ("SVO", {2}),
                                         ("Verb-initial", {3, 4}), ("Object-initial", {5, 6})]),
        "ov": w.grouping("83A", [("OV", {1}), ("VO", {2}), ("No dominant order", {3})]),
        "case": w.grouping("49A", [("Case", {2, 3, 4, 5, 6, 7, 8}), ("No case", {1})], left_out=frozenset({9}),
                           title="49A Number of Cases (borderline case-marking left out)"),
        "locus_clause": w.grouping("23A", [("Head marking", {1}), ("Dependent marking", {2}),
                                           ("Double marking", {3}), ("No marking", {4})], left_out=frozenset({5})),
        "locus_whole": w.grouping("25A", [("Head-marking", {1}), ("Dependent-marking", {2}),
                                          ("Double-marking", {3}), ("Zero-marking", {4}),
                                          ("Inconsistent or other", {5})]),
        "subjects": w.grouping("101A", [("Subject affixes or clitics", {2, 3}), ("Obligatory pronouns", {1}),
                                        ("Optional pronouns", {5}), ("Pronouns in a different position", {4}),
                                        ("Mixed", {6})]),
        "subjects_obligatory": w.grouping("101A", [("Obligatory pronouns", {1}),
                                                   ("Subject affixes or clitics", {2, 3}),
                                                   ("Optional pronouns", {5}),
                                                   ("Pronouns in a different position", {4}), ("Mixed", {6})]),
        "person": w.grouping("102A", [("No person marking", {1}), ("One argument", {2, 3, 4}),
                                      ("Both A and P", {5})]),
        "classifiers": w.grouping("55A", [("Numeral classifiers", {2, 3}), ("No classifiers", {1})]),
        "plural": w.grouping("33A", [("Plural affix or stem change", {1, 2, 3, 4, 5, 6}),
                                     ("Plural word or clitic", {7, 8}), ("No plural", {9})]),
        "syllables": w.grouping("12A", [("Simple", {1}), ("Moderately complex", {2}), ("Complex", {3})]),
        "suppletion": w.grouping("79A", [("Suppletion", {1, 2, 3}), ("None", {4})]),
    }


def wals_comparisons(w: Wals, g: Grambank) -> list[Comparison]:
    x = wals_groupings(w)
    conjugation = joined(w, g, g.binary("GB111 conjugation classes", ["GB111"], "Conjugation classes",
                                        "No conjugation classes"))
    number_allomorphy = joined(w, g, g.binary("GB039 nonphonological allomorphy of noun number markers", ["GB039"],
                                              "Number allomorphy", "No number allomorphy"))
    cumulation = w.grouping("21A", [("Case with another category", {2, 3, 4}), ("Monoexponential case", {1}),
                                    ("No case", {5})])
    return [
        Comparison("W1", "Is tone more common where there is little affixation?", x["affixation"], x["tone"],
                   "Tone", ("Little affixation", REST), list_yes_in="Little affixation",
                   list_no_in="Little affixation"),
        Comparison("W2", "Is tone more common without tense-aspect inflection?", x["ta_inflection"], x["tone"],
                   "Tone", ("No tense-aspect inflection", "Tense-aspect affixes")),
        Comparison("W3", "Is tone more common with few categories in the verb?", x["synthesis"], x["tone"], "Tone",
                   ("0-3 categories", REST)),
        Comparison("W4", "Is tone more common where inflection uses free markers?", x["fusion"], x["tone"], "Tone",
                   ("Some isolating formative", "Concatenative only")),
        Comparison("W5", "Does suffixing go with OV order?", x["ov"], x["suffixing"], "Suffixing", ("OV", "VO")),
        Comparison("W6", "Does little affixation go with SVO order?", x["order"], x["affixation"],
                   "Little affixation", ("SVO", REST)),
        Comparison("W7", "Do languages with no dominant order have more categories in the verb?", x["order"],
                   x["synthesis_high"], "6 or more categories", ("No dominant order", REST)),
        Comparison("W8", "Does case go with verb-final order?", x["order"], x["case"], "Case", ("SOV", "SVO")),
        Comparison("W9", "Does case go with no dominant order?", x["order"], x["case"], "Case",
                   ("No dominant order", "SVO")),
        Comparison("W10", "Does head marking in the clause go with verb-initial order?", x["order"],
                   x["locus_clause"], "Head marking", ("Verb-initial", REST)),
        Comparison("W10b", "Do head-marking languages put the verb first more often?", x["locus_whole"],
                   x["order"], "Verb-initial", ("Head-marking", "Dependent-marking")),
        Comparison("W10c", "Do dependent-marking languages put the verb last more often?", x["locus_whole"],
                   x["order"], "SOV", ("Dependent-marking", "Head-marking")),
        Comparison("W11", "Does head marking go with no dominant order?", x["locus_clause"], x["free_order"],
                   "No dominant order", ("Head marking", "Dependent marking"), list_yes_in="Head marking"),
        Comparison("W12", "Does whole-language head marking go with no dominant order?", x["locus_whole"],
                   x["free_order"], "No dominant order", ("Head-marking", "Dependent-marking")),
        Comparison("W13", "Does marking both A and P on the verb go with no dominant order?", x["person"],
                   x["free_order"], "No dominant order", ("Both A and P", "No person marking")),
        Comparison("W14", "Does case go with no dominant order (case as rows)?", x["case"], x["free_order"],
                   "No dominant order", ("Case", "No case")),
        Comparison("W15", "Do head-marking languages put subject markers on the verb?", x["locus_clause"],
                   x["subjects"], "Subject affixes or clitics", ("Head marking", "Dependent marking")),
        Comparison("W16", "Do languages with little affixation need overt subject pronouns?", x["affixing"],
                   x["subjects_obligatory"], "Obligatory pronouns", ("Little affixation", "Affixing"),
                   list_yes_in="Little affixation"),
        Comparison("W17", "Do numeral classifiers go with little affixation?", x["affixing"], x["classifiers"],
                   "Numeral classifiers", ("Little affixation", "Affixing")),
        Comparison("W18", "Do numeral classifiers go with no plural or a plural word?", x["plural"],
                   x["classifiers"], "Numeral classifiers", ("No plural", "Plural affix or stem change")),
        Comparison("W19", "Do numeral classifiers go with tone?", x["tone"], x["classifiers"], "Numeral classifiers",
                   ("Tone", "No tone")),
        Comparison("W20", "Does syllable structure go with little affixation?", x["syllables"], x["affixation"],
                   "Little affixation", ("Complex", REST)),
        Comparison("W21", "Does syllable structure go with tone?", x["syllables"], x["tone"], "Tone",
                   ("Simple", REST)),
        Comparison("W22", "Does syllable structure go with the number of categories in the verb?", x["syllables"],
                   x["synthesis_high"], "6 or more categories", ("Simple", REST)),
        Comparison("W23", "Does suppletion by tense or aspect go with suffixing?", x["affixation"], x["suppletion"],
                   "Suppletion", ("Suffixing", REST)),
        Comparison("W24", "Does suppletion by tense or aspect go with few categories in the verb?", x["synthesis"],
                   x["suppletion"], "Suppletion", ("0-3 categories", REST)),
        Comparison("W25", "Do concatenative-only languages have conjugation classes more often?",
                   x["fusion_classes"], conjugation, "Conjugation classes",
                   ("Concatenative only", "Some isolating or tonal formative")),
        Comparison("W26", "Does cumulative case go with allomorphy of number markers?", cumulation,
                   number_allomorphy, "Number allomorphy", ("Case with another category", "Monoexponential case"),
                   list_yes_in="Case with another category"),
        Comparison("W27", "Does cumulative case go with conjugation classes?", cumulation, conjugation,
                   "Conjugation classes", ("Case with another category", "Monoexponential case")),
        Comparison("W28", "Do more categories in the verb go with conjugation classes?", x["synthesis"], conjugation,
                   "Conjugation classes", ("6 or more categories", "0-3 categories")),
    ]


def grambank_comparisons(g: Grambank) -> list[Comparison]:
    order = g.binary("GB136 order of core arguments fixed", ["GB136"], "Fixed order", "Free order")
    free_first = Grouping(order.title, ["Free order", "Fixed order"], order.classify)
    case = g.binary("GB070 case on core nouns", ["GB070"], "Case on core nouns", "No case on core nouns")

    def indexes(features: list[str]) -> Callable[[str], Optional[bool]]:
        return lambda language_id: g.any_of(language_id, features)

    a_indexed, p_indexed = indexes(["GB091", "GB092"]), indexes(["GB093", "GB094"])

    def indexing(language_id: str) -> Optional[str]:
        a, p = a_indexed(language_id), p_indexed(language_id)
        if a and p:
            return "A and P indexed"
        if a is False and p is False:
            return "Neither indexed"
        if (a and p is False) or (p and a is False):
            return "One of them indexed"
        return None

    def strategy(language_id: str) -> Optional[str]:
        c, i = case.classify(language_id), indexing(language_id)
        if c is None or i is None or i == "One of them indexed":
            return None
        has_case, has_both = c == "Case on core nouns", i == "A and P indexed"
        return {(True, True): "Case and A+P indexing", (True, False): "Case only",
                (False, True): "A+P indexing only", (False, False): "Neither"}[(has_case, has_both)]

    indexing_rows = Grouping("A and P indexing on the verb (GB091-GB094)",
                             ["A and P indexed", "One of them indexed", "Neither indexed"], indexing)
    strategy_rows = Grouping("Case on core nouns (GB070) and A+P indexing (GB091-GB094); one-argument indexing "
                             "left out", ["Case and A+P indexing", "Case only", "A+P indexing only", "Neither"],
                             strategy)
    subject_indexing = g.binary("S or A indexed on the verb (GB089-GB092)", ["GB089", "GB090", "GB091", "GB092"],
                                "S or A indexed", "No S or A indexing")
    pro_drop = g.binary("GB522 S or A can be omitted (pro-drop)", ["GB522"], "Pro-drop", "No pro-drop")
    bound_tam = g.binary("Bound TAM on the verb (GB082-GB084, GB086, GB312)", BOUND_TAM, "Bound TAM", "No bound TAM")
    conjugation = g.binary("GB111 conjugation classes", ["GB111"], "Conjugation classes", "No conjugation classes")
    verb_affixes = Grouping("Verb affixes other than person markers (GB079 prefixes, GB080 suffixes)",
                            ["Suffixes only", "Prefixes and suffixes", "Prefixes only", "Neither"],
                            lambda language_id: {(False, True): "Suffixes only", (True, True): "Prefixes and suffixes",
                                                 (True, False): "Prefixes only", (False, False): "Neither"}.get(
                                (g.any_of(language_id, ["GB079"]), g.any_of(language_id, ["GB080"]))))
    tam_suppletion = g.binary("GB110 verb suppletion for tense or aspect", ["GB110"], "TAM suppletion",
                              "No TAM suppletion")
    number_allomorphy = g.binary("GB039 nonphonological allomorphy of noun number markers", ["GB039"],
                                 "Number allomorphy", "No number allomorphy")
    number_suppletion = g.binary("GB041 more than three nouns suppletive for number", ["GB041"],
                                 "Suppletive nouns", "No suppletive nouns")
    plural = g.binary("GB044 productive morphological plural on nouns", ["GB044"], "Morphological plural",
                      "No morphological plural")
    classifiers = g.binary("GB057 numeral classifiers", ["GB057"], "Numeral classifiers", "No numeral classifiers")
    serial_verbs = g.binary("GB118 serial verb constructions", ["GB118"], "Serial verbs", "No serial verbs")
    person_indexing = ["GB089", "GB090", "GB091", "GB092", "GB093", "GB094"]

    def analytic(language_id: str) -> Optional[str]:
        """No bound TAM and no person indexing on the verb, as analytic_verb in morphology_counts.py."""
        tam, person = g.any_of(language_id, BOUND_TAM), g.any_of(language_id, person_indexing)
        if tam or person:
            return "Bound TAM or person marking"
        if tam is False and person is False:
            return "No bound TAM or person marking"
        return None

    analytic_rows = Grouping("Verb (bound TAM GB082-GB084, GB086, GB312; person indexing GB089-GB094)",
                             ["No bound TAM or person marking", "Bound TAM or person marking"], analytic)
    return [
        Comparison("G1", "Is the order of core arguments free more often with case on core nouns?", case, free_first,
                   "Free order", ("Case on core nouns", "No case on core nouns")),
        Comparison("G2", "Is the order free more often when the verb indexes both A and P?", indexing_rows,
                   free_first, "Free order", ("A and P indexed", "Neither indexed")),
        Comparison("G3", "Free order by strategy: case, indexing, both, neither", strategy_rows, free_first,
                   "Free order", ("Neither", REST), list_yes_in="Neither"),
        Comparison("G4", "Do languages without S or A indexing still drop subjects?", subject_indexing, pro_drop,
                   "Pro-drop", ("No S or A indexing", "S or A indexed")),
        Comparison("G4b", "Can a verb that indexes both A and P stand without overt arguments?", indexing_rows,
                   pro_drop, "Pro-drop", ("A and P indexed", "Neither indexed")),
        Comparison("G5", "Do conjugation classes go with suffixing verbs (verbs with bound TAM only)?",
                   Grouping(verb_affixes.title + "; only verbs with bound TAM", verb_affixes.categories,
                            lambda language_id: verb_affixes.classify(language_id)
                            if bound_tam.classify(language_id) == "Bound TAM" else None),
                   conjugation, "Conjugation classes", ("Suffixes only", "Prefixes only")),
        Comparison("G6", "Does suppletion by tense or aspect go with conjugation classes?", conjugation,
                   tam_suppletion, "TAM suppletion", ("Conjugation classes", "No conjugation classes")),
        Comparison("G7", "Do suppletive nouns go with allomorphy of number markers?", number_allomorphy,
                   number_suppletion, "Suppletive nouns", ("Number allomorphy", "No number allomorphy")),
        Comparison("G8", "Do conjugation classes go with allomorphy of number markers?", number_allomorphy,
                   conjugation, "Conjugation classes", ("Number allomorphy", "No number allomorphy")),
        Comparison("G9", "Do numeral classifiers go with no morphological plural?", plural, classifiers,
                   "Numeral classifiers", ("No morphological plural", "Morphological plural")),
        Comparison("G10", "Do numeral classifiers go with an analytic verb?", analytic_rows, classifiers,
                   "Numeral classifiers", ("No bound TAM or person marking", "Bound TAM or person marking")),
        Comparison("G11", "Do serial verb constructions go with an analytic verb?", analytic_rows, serial_verbs,
                   "Serial verbs", ("No bound TAM or person marking", "Bound TAM or person marking")),
    ]


# ---------------------------------------------------------------- report


INTRO = """# What goes with morphological properties: counts from WALS and Grambank

Generated by `consequences_counts.py`; do not edit by hand. Data: WALS CLDF v2020.6 (Dryer & Haspelmath,
eds.) and Grambank v1.0.3 (Skirgård et al. 2023), both CC BY 4.0, the files and SHA-256 sums of `fetch.sh`.

Each comparison asks whether a property (the column value named in the heading) is more common in one group of
languages (a row) than in another. Read it in this order: the share in the two compared groups, the same shares by
{wals_unit} (WALS) or family (Grambank), and the number of macroareas where the difference has the same direction.
A difference that holds by language but not by {wals_unit}, or in only one or two macroareas, belongs to a few
families or one region rather than to the structure of languages.

Conventions, as in `morphology_counts.py`: a language counts only when it is coded for both features; WALS genera
are the unit of genealogical control, Grambank families (coarser: Austronesian is one unit); each unit counts once,
for the value most of its languages have, with ties counted half; Fisher's exact test (two-sided) treats languages
and units as independent samples, which they are not quite, so p-values only rank the comparisons; Cramér's V is
given for the whole table by language and with each unit weighted to 1. Grambank answers "?" count as not coded;
a feature built from several questions is yes when any is yes and no only when all are no. Dialect rows of Grambank
are left out. WALS languages are matched to Grambank by Glottocode where a comparison mixes the two.

Not counted here: 26A against 85A (prefixing and suffixing against adpositions), which the universals study counts
as Greenberg's Universal 27; vowel harmony and word length, which neither dataset codes.
"""


def summary_table(results: list[Result], units: Units) -> list[str]:
    rows = []
    for r in results:
        second = "rest" if r.second == REST else r.second
        rows.append([r.key, r.question, f"{r.first}: {r.first_share}", f"{second}: {r.second_share}",
                     f"{r.first_units} / {r.second_units}", fmt_p(r.language_p), fmt_p(r.unit_p), r.areas,
                     "too small" if r.small else ""])
    return table(["Key", "Question", "First group", "Second group", f"{units.plural.capitalize()} (first / second)",
                  "p, languages", f"p, {units.plural}", "Macroareas with the same direction", "Note"], rows)


def report(w: Wals, g: Grambank) -> str:
    out = [INTRO.format(wals_unit="genus").rstrip(), ""]
    wals_sections, wals_results = [], []
    for spec in wals_comparisons(w, g):
        lines, result = comparison_section(w.languages, spec, GENERA)
        wals_sections += lines + [""]
        wals_results.append(result)
    grambank_sections, grambank_results = [], []
    for spec in grambank_comparisons(g):
        lines, result = comparison_section(g.languages, spec, FAMILIES)
        grambank_sections += lines + [""]
        grambank_results.append(result)
    out += ["## Summary", "", "WALS (genera):", ""] + summary_table(wals_results, GENERA)
    out += ["", "Grambank (families):", ""] + summary_table(grambank_results, FAMILIES)
    out += ["", "## WALS", ""] + wals_sections + ["## Grambank", ""] + grambank_sections
    out += ["## Rerun", "",
            "`./fetch.sh data && python3 -I consequences_counts.py data/wals data/grambank results/consequences-counts.md`"]
    return "\n".join(out).rstrip() + "\n"


def main(argv: list[str]) -> None:
    if len(argv) != 4:
        sys.exit(__doc__)
    wals_dir, grambank_dir, out_path = (Path(arg) for arg in argv[1:])
    out_path.write_text(report(Wals(wals_dir), Grambank(grambank_dir)), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv)
