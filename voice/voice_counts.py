#!/usr/bin/env python3
"""Count voice and valency constructions in WALS (chapters 106-111) and Grambank, and cross them with alignment.

Usage:
    python3 -I voice_counts.py <wals_cldf_dir> <grambank_cldf_dir> <out_wals_md> <out_grambank_md>

<wals_cldf_dir> holds values.csv, codes.csv, languages.csv and parameters.csv of WALS CLDF v2020.6
(https://github.com/cldf-datasets/wals/tree/v2020.6/cldf). <grambank_cldf_dir> holds values.csv, languages.csv
and parameters.csv of Grambank v1.0.3 (https://github.com/grambank/grambank/tree/v1.0.3/cldf). fetch.sh downloads
both and checks their SHA-256 sums. Standard library only.
"""
import csv
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from math import comb
from pathlib import Path
from typing import Callable, Optional

MACROAREAS = ["Africa", "Eurasia", "Papunesia", "Australia", "North America", "South America"]
# WALS files these under one pseudo-genus each although they share no ancestry.
UNGROUPED_GENERA = {"genus-creolesandpidgins", "genus-signlanguages"}
# A compared group smaller than this, or fewer positive languages than this in a comparison, is too small to read.
SMALL_GROUP = 10
FEW_POSITIVES = 5


# ---------------------------------------------------------------- shared model


@dataclass(frozen=True)
class Language:
    id: str
    name: str
    family: str
    unit: str  # unit of the genealogical control: genus in WALS, family in Grambank
    unit_name: str
    macroarea: str
    glottocode: str


@dataclass(frozen=True)
class Units:
    singular: str
    plural: str


@dataclass
class Axis:
    title: str
    categories: list[str]
    classify: Callable[[str], Optional[str]]


def read_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def grouped_axis(title: str, values: dict, groups: list[tuple[str, set]], left_out: frozenset = frozenset()) -> Axis:
    """Axis over coded values; every value that occurs must belong to one group or be left out on purpose."""
    lookup = {value: label for label, members in groups for value in members}
    unknown = set(values.values()) - set(lookup) - left_out
    if unknown:
        raise ValueError(f"{title}: values {sorted(unknown)} missing from groups")
    return Axis(title, [label for label, _ in groups], lambda language_id: lookup.get(values.get(language_id)))


# ---------------------------------------------------------------- formatting and statistics


def pct(part: float, whole: float) -> str:
    return "n/a" if whole == 0 else f"{100 * part / whole:.0f}%"


def num(value: float) -> str:
    return f"{round(value, 1):g}"


def fmt_p(p: float) -> str:
    return "p < 0.001" if p < 0.001 else f"p = {p:.3f}"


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


# ---------------------------------------------------------------- counting


def coded_pairs(languages: dict[str, Language], rows: Axis, cols: Axis) -> list[tuple[Language, str, str]]:
    pairs = []
    for language in languages.values():
        row, col = rows.classify(language.id), cols.classify(language.id)
        if row is not None and col is not None:
            pairs.append((language, row, col))
    return pairs


def unit_majority(languages: list[Language], is_yes: Callable[[Language], bool]) -> tuple[float, int, int, int]:
    """Per unit, the outcome most of its languages have. Returns (yes with ties as half, units, clear yes, clear no)."""
    per_unit: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    for language in languages:
        per_unit[language.unit][0 if is_yes(language) else 1] += 1
    clear_yes = sum(1 for yes, no in per_unit.values() if yes > no)
    clear_no = sum(1 for yes, no in per_unit.values() if no > yes)
    ties = len(per_unit) - clear_yes - clear_no
    return clear_yes + ties / 2, len(per_unit), clear_yes, clear_no


def unit_plurality(languages: list[Language], axis: Axis) -> Counter:
    """Each unit counts once, for the value most of its languages have; tied values share the unit."""
    per_unit: dict[str, Counter] = defaultdict(Counter)
    for language in languages:
        per_unit[language.unit][axis.classify(language.id)] += 1
    shares: Counter = Counter()
    for counts in per_unit.values():
        top = max(counts.values())
        winners = [value for value, count in counts.items() if count == top]
        for value in winners:
            shares[value] += 1 / len(winners)
    return shares


def feature_counts(languages: dict[str, Language], axis: Axis, units: Units) -> list[str]:
    by_value: dict[str, list[Language]] = defaultdict(list)
    for language in languages.values():
        value = axis.classify(language.id)
        if value is not None:
            by_value[value].append(language)
    coded = [language for value in axis.categories for language in by_value[value]]
    all_units = {language.unit for language in coded}
    families = {language.family for language in coded}
    plurality = unit_plurality(coded, axis)
    per_unit_values: dict[str, set] = defaultdict(set)
    for language in coded:
        per_unit_values[language.unit].add(axis.classify(language.id))
    split = sum(1 for values in per_unit_values.values() if len(values) > 1)
    out = [
        f"Sample: {len(coded)} languages, {len(all_units)} {units.plural}, {len(families)} families. "
        f"{units.plural.capitalize()} split between values: {split}.",
        "",
    ]
    rows = []
    for value in axis.categories:
        group = by_value[value]
        group_units = {language.unit for language in group}
        rows.append([
            value, str(len(group)), pct(len(group), len(coded)),
            str(len(group_units)), pct(len(group_units), len(all_units)),
            num(plurality[value]), pct(plurality[value], len(all_units)),
            str(len({language.family for language in group})),
        ])
    out += table(
        ["Value", "Languages", "Share", f"{units.plural.capitalize()} with it", "Share",
         f"{units.plural.capitalize()}, plurality", "Share", "Families with it"],
        rows,
    )
    out += ["", f"By macroarea, languages ({units.plural} with the value):", ""]
    area_rows = []
    for area in MACROAREAS:
        in_area = [language for language in coded if language.macroarea == area]
        cells = []
        for value in axis.categories:
            group = [language for language in in_area if axis.classify(language.id) == value]
            cells.append(f"{len(group)} ({len({language.unit for language in group})})")
        area_rows.append([area] + cells + [f"{len(in_area)} ({len({language.unit for language in in_area})})"])
    out += table(["Macroarea"] + axis.categories + ["All"], area_rows)
    return out


def presence_by_area(languages: dict[str, Language], axis: Axis, units: Units) -> list[str]:
    """For a two-valued axis (present, absent): share present overall and per macroarea."""
    yes_label = axis.categories[0]
    coded = [language for language in languages.values() if axis.classify(language.id) is not None]
    is_yes = lambda language: axis.classify(language.id) == yes_label
    rows = []
    for area in MACROAREAS + ["All"]:
        group = [language for language in coded if area == "All" or language.macroarea == area]
        yes = sum(1 for language in group if is_yes(language))
        majority, unit_count, _, _ = unit_majority(group, is_yes)
        any_units = len({language.unit for language in group if is_yes(language)})
        rows.append([
            area, f"{yes} / {len(group)}", pct(yes, len(group)),
            f"{num(majority)} / {unit_count}", pct(majority, unit_count), f"{any_units} / {unit_count}",
        ])
    return [f"{yes_label}: share by macroarea ({units.plural}: a {units.singular} spanning two areas counts in each).", ""] + table(
        ["Macroarea", "Languages", "Share", f"{units.plural.capitalize()}, majority", "Share",
         f"{units.plural.capitalize()} with any language"],
        rows,
    )


def cross_tables(languages: dict[str, Language], rows: Axis, cols: Axis, units: Units) -> list[str]:
    pairs = coded_pairs(languages, rows, cols)
    if not pairs:
        return ["No language is coded for both."]
    row_categories = [r for r in rows.categories if any(row == r for _, row, _ in pairs)]
    col_categories = [c for c in cols.categories if any(col == c for _, _, col in pairs)]
    all_units = {language.unit for language, _, _ in pairs}
    header = [f"{rows.title} \\ {cols.title}"] + col_categories + ["All"]

    language_rows = []
    for r in row_categories:
        in_row = [col for _, row, col in pairs if row == r]
        language_rows.append([r] + [f"{in_row.count(c)} ({pct(in_row.count(c), len(in_row))})" for c in col_categories]
                             + [str(len(in_row))])
    all_cols = [col for _, _, col in pairs]
    language_rows.append(["All (base rate)"] + [f"{all_cols.count(c)} ({pct(all_cols.count(c), len(pairs))})"
                                                for c in col_categories] + [str(len(pairs))])

    unit_rows = []
    for r in row_categories + [None]:
        in_row = [(language.unit, col) for language, row, col in pairs if r is None or row == r]
        row_units = {unit for unit, _ in in_row}
        cells = []
        for c in col_categories:
            count = len({unit for unit, col in in_row if col == c})
            cells.append(f"{count} ({pct(count, len(row_units))})")
        unit_rows.append([r or "All (base rate)"] + cells + [str(len(row_units))])

    return [
        f"Languages coded for both: {len(pairs)}, in {len(all_units)} {units.plural}.",
        "",
        "Languages (share of the row):",
        "",
        *table(header, language_rows),
        "",
        f"{units.plural.capitalize()} (a {units.singular} counts in every cell where it has a language; share of the "
        f"row's {units.plural}, so a row can add up to more than 100%):",
        "",
        *table(header, unit_rows),
    ]


def binary_summary(languages: dict[str, Language], rows: Axis, compared: tuple[str, str], cols: Axis,
                   units: Units) -> list[str]:
    """Share of the first column value per row group; tests the first compared group against the second."""
    yes_label = cols.categories[0]
    pairs = coded_pairs(languages, rows, cols)
    is_yes = lambda language: cols.classify(language.id) == yes_label

    def stats(row: Optional[str]) -> dict:
        group = [language for language, r, _ in pairs if row is None or r == row]
        majority, unit_count, clear_yes, clear_no = unit_majority(group, is_yes)
        return {
            "n": len(group), "yes": sum(1 for language in group if is_yes(language)),
            "majority": majority, "units": unit_count, "clear_yes": clear_yes, "clear_no": clear_no,
            "any": len({language.unit for language in group if is_yes(language)}),
        }

    present_rows = [r for r in rows.categories if any(row == r for _, row, _ in pairs)]
    body = []
    for r in present_rows + [None]:
        s = stats(r)
        body.append([
            r or "All (base rate)", f"{s['yes']} / {s['n']}", pct(s["yes"], s["n"]),
            f"{num(s['majority'])} / {s['units']}", pct(s["majority"], s["units"]), f"{s['any']} / {s['units']}",
        ])
    out = [f"{yes_label} by {rows.title}:", ""] + table(
        ["Row", f"Languages with {yes_label.lower()}", "Share", f"{units.plural.capitalize()}, majority", "Share",
         f"{units.plural.capitalize()} with any such language"],
        body,
    )

    first, second = (stats(group) for group in compared)
    language_p = fisher_two_sided(first["yes"], first["n"] - first["yes"], second["yes"], second["n"] - second["yes"])
    unit_p = fisher_two_sided(first["clear_yes"], first["clear_no"], second["clear_yes"], second["clear_no"])
    out += [
        "",
        f"{compared[0]} against {compared[1]}: {pct(first['yes'], first['n'])} against {pct(second['yes'], second['n'])} "
        f"of languages (Fisher's exact test, two-sided, {fmt_p(language_p)}); "
        f"{pct(first['majority'], first['units'])} against {pct(second['majority'], second['units'])} of {units.plural} "
        f"by majority ({fmt_p(unit_p)}, {units.plural} with a tie left out).",
    ]
    if min(first["n"], second["n"]) < SMALL_GROUP or first["yes"] + second["yes"] < FEW_POSITIVES:
        out += ["", f"Too small to say anything: a compared group has fewer than {SMALL_GROUP} languages, or both "
                    f"together have fewer than {FEW_POSITIVES} with {yes_label.lower()}."]

    area_rows, holding, defined = [], 0, 0
    for area in MACROAREAS:
        cells, shares = [], []
        for group in compared:
            members = [language for language, r, _ in pairs if r == group and language.macroarea == area]
            majority, unit_count, _, _ = unit_majority(members, is_yes)
            cells.append(f"{num(majority)} / {unit_count}")
            shares.append(None if unit_count == 0 else majority / unit_count)
        if None in shares:
            verdict = "n/a"
        else:
            defined += 1
            verdict = "yes" if shares[0] > shares[1] else "no"
            holding += verdict == "yes"
        area_rows.append([area] + cells + [verdict])
    out += [
        "",
        f"By macroarea, {units.plural} by majority with {yes_label.lower()} / all:",
        "",
        *table(["Macroarea", compared[0], compared[1], f"Share higher in {compared[0]}"], area_rows),
        "",
        f"Share higher in {compared[0]} in {holding} of {defined} macroareas with data in both groups.",
    ]
    return out


def overlap_matrix(languages: dict[str, Language], values: dict[str, dict], features: list[str]) -> list[str]:
    rows = []
    for a in features:
        rows.append([a] + [str(sum(1 for language in values[a] if language in values[b] and language in languages))
                           for b in features])
    return table(["Feature"] + features, rows)


def family_listing(languages: list[Language]) -> str:
    families = Counter(language.family for language in languages)
    return ", ".join(f"{family} {count}" for family, count in sorted(families.items(), key=lambda x: (-x[1], x[0])))


# ---------------------------------------------------------------- WALS


GENERA = Units("genus", "genera")
CHAPTER_AUTHORS = {
    "106A": "Maslova and Nedjalkov", "107A": "Siewierska", "108A": "Polinsky", "108B": "Polinsky",
    "109A": "Polinsky", "109B": "Polinsky", "110A": "Song", "111A": "Song",
}
# Present / absent groupings of each feature's values.
WALS_PRESENCE: dict[str, list[tuple[str, set, str, set]]] = {
    "106A": [("Reciprocal construction", {2, 3, 4}, "No reciprocal construction", {1})],
    "107A": [("Passive", {1}, "No passive", {2})],
    "108A": [("Antipassive", {1, 2}, "No antipassive", {3}),
             ("Oblique-patient antipassive", {2}, "No oblique-patient antipassive", {1, 3}),
             ("Implicit-patient antipassive", {1}, "No implicit-patient antipassive", {2, 3})],
    "108B": [("Productive antipassive", {1}, "Partly or not productive", {2, 3})],
    "109A": [("Applicative", set(range(1, 8)), "No applicative", {8})],
    "109B": [("Applied object other than benefactive", {1, 2, 3}, "Benefactive only", {4})],
    "110A": [],
    "111A": [("Morphological causative", {2, 4}, "No morphological causative", {1, 3}),
             ("Nonperiphrastic causative of either type", {2, 3, 4}, "Neither", {1})],
}
# Table 1 of WALS chapter 108 (Polinsky): every antipassive language of the sample under the case marking she gives
# it, as WALS language IDs.
POLINSKY_TABLE_1 = {
    "Accusative": {"aco", "cah", "cnl", "cha", "cct", "cmn", "cre", "kio", "kse", "kro", "lan", "lav", "nez", "oji",
                   "pai", "snm", "tho"},
    "Ergative": {"arc", "bsq", "bez", "cak", "chc", "chk", "diy", "djr", "dyi", "eml", "god", "goo", "hli", "hzb", "jak",
                 "kab", "kpm", "lai", "lak", "mam", "myi", "par", "tsz", "tzu", "wrd", "wgu", "grw", "yid", "yuk", "ypk",
                 "zqc"},
}
# Values that say the construction is absent altogether, left out of the presence groupings above.
WALS_LEFT_OUT = {"108B": frozenset({4}), "109B": frozenset({5})}
CASE_GROUPS = [("Accusative", {2, 3}), ("Ergative", {4}), ("Neutral", {1}), ("Tripartite or active", {5, 6})]
VERB_GROUPS = [("Accusative", {2}), ("Ergative", {3}), ("Neutral", {1}), ("Active, hierarchical or split", {4, 5, 6})]


class Wals:
    def __init__(self, directory: Path):
        self.languages: dict[str, Language] = {}
        for row in read_csv(directory / "languages.csv"):
            if not row["Genus"]:
                continue
            if row["Macroarea"] not in MACROAREAS:
                raise ValueError(f"unknown macroarea {row['Macroarea']!r} for {row['ID']}")
            genus_id = row["Parent_ID"]
            unit = f"lang:{row['ID']}" if genus_id in UNGROUPED_GENERA else genus_id
            self.languages[row["ID"]] = Language(
                row["ID"], row["Name"], row["Family"], unit, row["Genus"], row["Macroarea"], row["Glottocode"]
            )
        self.values: dict[str, dict[str, int]] = defaultdict(dict)
        for row in read_csv(directory / "values.csv"):
            if row["Language_ID"] not in self.languages:
                raise ValueError(f"value for unknown language {row['Language_ID']}")
            self.values[row["Parameter_ID"]][row["Language_ID"]] = int(row["Value"])
        self.code_names = {
            (row["Parameter_ID"], int(row["Number"])): row["Name"] for row in read_csv(directory / "codes.csv")
        }
        self.parameter_names = {row["ID"]: row["Name"] for row in read_csv(directory / "parameters.csv")}

    def numbers(self, parameter: str) -> list[int]:
        return sorted(number for (param, number) in self.code_names if param == parameter)

    def axis(self, parameter: str) -> Axis:
        groups = [(self.code_names[(parameter, n)], {n}) for n in self.numbers(parameter)]
        return grouped_axis(parameter, self.values[parameter], groups)

    def grouped(self, parameter: str, groups: list[tuple[str, set]]) -> Axis:
        return grouped_axis(parameter, self.values[parameter], groups, WALS_LEFT_OUT.get(parameter, frozenset()))

    def presence(self, parameter: str, index: int = 0) -> Axis:
        yes_label, yes, no_label, no = WALS_PRESENCE[parameter][index]
        return self.grouped(parameter, [(yes_label, yes), (no_label, no)])

    def label(self, parameter: str, language_id: str) -> str:
        value = self.values[parameter].get(language_id)
        return "" if value is None else self.code_names[(parameter, value)]

    def any_alignment_axis(self) -> Axis:
        """Ergative if case on nouns (98A) or verbal person marking (100A) is ergative; accusative if either is
        accusative and neither is ergative."""
        def classify(language_id: str) -> Optional[str]:
            case, verb = self.values["98A"].get(language_id), self.values["100A"].get(language_id)
            if case is None and verb is None:
                return None
            if case == 4 or verb == 3:
                return "Ergative"
            if case in (2, 3) or verb == 2:
                return "Accusative"
            return "Other"
        return Axis("98A or 100A", ["Accusative", "Ergative", "Other"], classify)


def wals_report(w: Wals) -> str:
    out = [WALS_INTRO.strip(), ""]
    features = ["98A", "100A", "106A", "107A", "108A", "108B", "109A", "109B", "110A", "111A"]
    out += ["## Sample overlap", "", "Languages coded for both features:", ""]
    out += overlap_matrix(w.languages, w.values, features) + [""]

    out += ["## Feature counts", ""]
    for parameter in ["106A", "107A", "108A", "108B", "109A", "109B", "110A", "111A"]:
        out += [f"### {parameter} {w.parameter_names[parameter]} ({CHAPTER_AUTHORS[parameter]})", ""]
        out += feature_counts(w.languages, w.axis(parameter), GENERA) + [""]
        for index in range(len(WALS_PRESENCE[parameter])):
            out += presence_by_area(w.languages, w.presence(parameter, index), GENERA) + [""]
        if parameter in ("107A", "109A"):
            axis = w.presence(parameter)
            present = [l for l in w.languages.values() if axis.classify(l.id) == axis.categories[0]]
            out += [f"Families with {axis.categories[0].lower()} (languages): {family_listing(present)}.", ""]
        if parameter == "108A":
            out += antipassive_listing(w) + [""]
    out += ["### 108A by 108B: the two antipassive features agree", ""]
    out += cross_tables(w.languages, w.axis("108A"), w.axis("108B"), GENERA) + [""]
    out += ["### 109A by 109B", ""]
    out += cross_tables(w.languages, w.presence("109A"), w.axis("109B"), GENERA) + [""]

    out += ["## Cross-tabulations", "", WALS_CROSS_LEGEND.strip(), ""]
    case, verb, either = w.grouped("98A", CASE_GROUPS), w.grouped("100A", VERB_GROUPS), w.any_alignment_axis()
    crosses = [
        ("Antipassive (108A) by case alignment of full noun phrases (98A)", w.axis("98A"), case, "108A",
         ("Ergative", "Accusative")),
        ("Antipassive (108A) by alignment of verbal person marking (100A)", w.axis("100A"), verb, "108A",
         ("Ergative", "Accusative")),
        ("Antipassive (108A) by ergative anywhere (98A or 100A)", None, either, "108A", ("Ergative", "Accusative")),
        ("Passive (107A) by case alignment of full noun phrases (98A)", w.axis("98A"), case, "107A",
         ("Accusative", "Ergative")),
        ("Passive (107A) by alignment of verbal person marking (100A)", w.axis("100A"), verb, "107A",
         ("Accusative", "Ergative")),
        ("Passive (107A) by ergative anywhere (98A or 100A)", None, either, "107A", ("Accusative", "Ergative")),
        ("Antipassive (108A) by passive (107A)", None, w.presence("107A"), "108A", ("Passive", "No passive")),
        ("Antipassive (108A) by applicative (109A)", None, w.presence("109A"), "108A",
         ("Applicative", "No applicative")),
    ]
    for title, detailed_rows, grouped_rows, column, compared in crosses:
        out += [f"### {title}", ""]
        out += cross_tables(w.languages, detailed_rows or grouped_rows, w.axis(column), GENERA) + [""]
        out += binary_summary(w.languages, grouped_rows, compared, w.presence(column), GENERA) + [""]
    out += polinsky_table(w, either)
    for rows in (case, either):
        for index in (1, 2):
            column = w.presence("108A", index)
            out += [f"### {column.categories[0]} (108A) by {rows.title}", ""]
            out += binary_summary(w.languages, rows, ("Ergative", "Accusative"), column, GENERA) + [""]
    return "\n".join(out)


def polinsky_table(w: Wals, either: Axis) -> list[str]:
    """Polinsky's own split of the antipassive languages, against the antipassive type and the WALS alignment codes."""
    column = {language: label for label, languages in POLINSKY_TABLE_1.items() for language in languages}
    antipassive = w.presence("108A")
    coded = {l for l in w.languages if antipassive.classify(l) == "Antipassive"}
    if set(column) != coded:
        raise ValueError(f"Table 1 and 108A disagree: {sorted(set(column) ^ coded)}")
    table_axis = Axis("Polinsky's Table 1", list(POLINSKY_TABLE_1), column.get)
    return [
        "### Polinsky's Table 1 against the antipassive type and the WALS alignment codes", "",
        "Table 1 of chapter 108 puts each of the 48 antipassive languages under \"Accusative\" or \"Ergative\" case "
        "marking. Its \"Accusative\" column takes in languages that WALS codes as neutral, active or hierarchical.", "",
        *cross_tables(w.languages, table_axis, w.axis("108A"), GENERA), "",
        *cross_tables(w.languages, table_axis, either, GENERA), "",
    ]


def antipassive_listing(w: Wals) -> list[str]:
    axis = w.presence("108A")
    present = sorted(
        (l for l in w.languages.values() if axis.classify(l.id) == "Antipassive"),
        key=lambda l: (MACROAREAS.index(l.macroarea), l.family, l.name),
    )
    rows = [[l.name, l.family, l.unit_name, l.macroarea, w.label("108A", l.id), w.label("108B", l.id),
             w.label("98A", l.id), w.label("100A", l.id)] for l in present]
    return [f"Languages with an antipassive ({len(present)}):", ""] + table(
        ["Language", "Family", "Genus", "Macroarea", "108A", "108B", "98A case", "100A verb"], rows
    )


WALS_INTRO = """
# Voice and valency in WALS: counts

Generated by `voice_counts.py` from the WALS Online CLDF dataset v2020.6 (Dryer and Haspelmath, eds.; CC BY 4.0),
https://github.com/cldf-datasets/wals/tree/v2020.6. Do not edit by hand; rerun the script.

- A language counts for a feature when WALS codes it for that feature. Each chapter has its own sample.
- Genus control. A genus counts in every value or cell where at least one of its languages is ("with it", "with any
  language"), so a genus split between values counts in each. "Plurality" and "majority" put each genus in the value
  most of its languages have, sharing it on a tie. The creoles and pidgins and the sign languages, which WALS files
  under one pseudo-genus each, count as one genus per language.
- Macroareas are the six of WALS. A genus with languages in two areas counts in each.
"""

WALS_CROSS_LEGEND = """
Each cross first shows the full values, then a summary with the alignment grouped: accusative = 98A
nominative-accusative (standard or marked nominative) or 100A accusative; ergative = 98A ergative-absolutive or
100A ergative. "Ergative anywhere" puts a language in Ergative if either 98A or 100A is ergative, in Accusative if
either is accusative and neither is ergative, and in Other otherwise (100A "split" is Other). The test compares the
first named group with the second. Fisher's exact test is run on languages, and on genera by majority with tied
genera left out; it ignores that languages and genera are not independent samples, so read p as a rough guide.
"""


# ---------------------------------------------------------------- Grambank


FAMILIES = Units("family", "families")
GRAMBANK_GROUPS = [
    ("Passive", ["GB147", "GB302", "GB304"]),
    ("Antipassive", ["GB148", "GB303"]),
    ("Reflexive and reciprocal", ["GB114", "GB305", "GB115", "GB306"]),
    ("Causative and other valency increase", ["GB155", "GB156", "GB113"]),
    ("Applicative", ["GB103", "GB104"]),
    ("Anticausative alternation without marking", ["GB401"]),
    ("Inverse", ["GB149"]),
    ("Noun incorporation", ["GB124"]),
]
GRAMBANK_EITHER = [
    ("passive", "Passive, bound or free", ("GB147", "GB302")),
    ("antipassive", "Antipassive, bound or free", ("GB148", "GB303")),
    ("reflexive", "Reflexive, bound or free", ("GB114", "GB305")),
    ("reciprocal", "Reciprocal, bound or free", ("GB115", "GB306")),
    ("applicative", "Applicative, benefactive or instrumental", ("GB103", "GB104")),
]
FLAGGING = ("GB408", "GB409")


class Grambank:
    def __init__(self, directory: Path):
        self.languages: dict[str, Language] = {}
        self.dialects = 0
        for row in read_csv(directory / "languages.csv"):
            if row["level"] != "language":
                self.dialects += row["level"] == "dialect"
                continue
            if row["Macroarea"] not in MACROAREAS:
                raise ValueError(f"unknown macroarea {row['Macroarea']!r} for {row['ID']}")
            if row["Family_level_ID"]:
                unit, family = row["Family_level_ID"], row["Family_name"]
            else:
                unit, family = f"isolate:{row['ID']}", f"Isolate ({row['Name']})"
            self.languages[row["ID"]] = Language(
                row["ID"], row["Name"], family, unit, family, row["Macroarea"], row["Glottocode"]
            )
        self.parameter_names = {row["ID"]: row["Name"] for row in read_csv(directory / "parameters.csv")}
        wanted = {feature for _, features in GRAMBANK_GROUPS for feature in features} | set(FLAGGING)
        missing = wanted - set(self.parameter_names)
        if missing:
            raise ValueError(f"features missing from parameters.csv: {sorted(missing)}")
        self.answers: dict[str, dict[str, str]] = defaultdict(dict)
        for row in read_csv(directory / "values.csv"):
            if row["Parameter_ID"] in wanted and row["Language_ID"] in self.languages:
                if row["Value"] not in ("0", "1", "?"):
                    raise ValueError(f"unexpected value {row['Value']!r} in {row['ID']}")
                self.answers[row["Parameter_ID"]][row["Language_ID"]] = row["Value"]

    def binary(self, feature: str, yes_label: str, no_label: str) -> Axis:
        answers = self.answers[feature]
        lookup = {"1": yes_label, "0": no_label}
        return Axis(feature, [yes_label, no_label], lambda language_id: lookup.get(answers.get(language_id)))

    def either(self, key: str) -> Axis:
        """Yes if any of the features is 1, no if all are 0, unknown otherwise."""
        _, label, features = next(entry for entry in GRAMBANK_EITHER if entry[0] == key)

        def classify(language_id: str) -> Optional[str]:
            answers = [self.answers[feature].get(language_id) for feature in features]
            if "1" in answers:
                return label
            if all(answer == "0" for answer in answers):
                return "No"
            return None
        return Axis(" or ".join(features), [label, "No"], classify)

    def flagging_axis(self, merge_both: bool) -> Axis:
        accusative, ergative = (self.answers[feature] for feature in FLAGGING)
        names = {("1", "0"): "Accusative only", ("0", "1"): "Ergative only", ("1", "1"): "Both", ("0", "0"): "Neither"}
        if merge_both:
            names |= {("0", "1"): "Any ergative", ("1", "1"): "Any ergative", ("1", "0"): "Accusative, no ergative"}
        categories = list(dict.fromkeys(names.values()))
        return Axis("GB408 accusative / GB409 ergative flagging", categories,
                    lambda language_id: names.get((accusative.get(language_id), ergative.get(language_id))))


def grambank_report(g: Grambank, w: Wals) -> str:
    out = [GRAMBANK_INTRO.strip().format(languages=len(g.languages), dialects=g.dialects), ""]
    out += ["## Feature counts", "", GRAMBANK_COUNT_LEGEND.strip(), ""]
    rows = []
    for group, features in GRAMBANK_GROUPS:
        for feature in features:
            rows.append(grambank_row(g, group, feature, g.parameter_names[feature], g.binary(feature, "1", "0")))
    for key, label, features in GRAMBANK_EITHER:
        rows.append(grambank_row(g, "Combined", " or ".join(features), label, g.either(key)))
    out += table(
        ["Group", "Feature", "Question", "Yes", "No", "?", "Not coded", "Sample", "Share yes",
         "Families with yes / in sample", "Families, majority share"],
        rows,
    ) + [""]

    out += ["## Where they occur", ""]
    for key in ("passive", "antipassive", "applicative"):
        out += presence_by_area(g.languages, g.either(key), FAMILIES) + [""]
    for feature, label in (("GB155", "Causative affix or clitic"), ("GB149", "Inverse"), ("GB124", "Noun incorporation")):
        out += presence_by_area(g.languages, g.binary(feature, label, "No"), FAMILIES) + [""]
    antipassive = g.either("antipassive")
    present = [l for l in g.languages.values() if antipassive.classify(l.id) == antipassive.categories[0]]
    out += [f"Families with an antipassive (languages): {family_listing(present)}.", ""]

    out += ["## Cross-tabulations with flagging", "", GRAMBANK_CROSS_LEGEND.strip(), ""]
    four, merged = g.flagging_axis(merge_both=False), g.flagging_axis(merge_both=True)
    for key, compared in (("antipassive", ("Ergative only", "Accusative only")),
                          ("passive", ("Accusative only", "Ergative only"))):
        axis = g.either(key)
        out += [f"### {axis.categories[0]} ({axis.title}) by flagging", ""]
        out += cross_tables(g.languages, four, axis, FAMILIES) + [""]
        out += binary_summary(g.languages, four, compared, axis, FAMILIES) + [""]
        merged_compared = ("Any ergative", "Accusative, no ergative")
        if key == "passive":
            merged_compared = merged_compared[::-1]
        out += binary_summary(g.languages, merged, merged_compared, axis, FAMILIES) + [""]
    out += ["### Bound markers only (GB148, GB147) by flagging", "", BOUND_ONLY_NOTE.strip(), ""]
    out += binary_summary(g.languages, four, ("Ergative only", "Accusative only"),
                          g.binary("GB148", "Bound antipassive", "No"), FAMILIES) + [""]
    out += binary_summary(g.languages, four, ("Accusative only", "Ergative only"),
                          g.binary("GB147", "Bound passive", "No"), FAMILIES) + [""]
    passive, antipassive = g.either("passive"), g.either("antipassive")
    out += ["### Agent phrase in passives (GB304)", "", AGENT_NOTE.strip(), ""]
    out += cross_tables(g.languages, passive, g.binary("GB304", "Agent can be expressed", "No"), FAMILIES) + [""]
    out += ["### Antipassive by passive", ""]
    out += cross_tables(g.languages, passive, antipassive, FAMILIES) + [""]
    out += binary_summary(g.languages, passive, (passive.categories[0], "No"), antipassive, FAMILIES) + [""]
    out += ["### Antipassive by applicative", ""]
    applicative = g.either("applicative")
    out += binary_summary(g.languages, applicative, (applicative.categories[0], "No"), antipassive, FAMILIES) + [""]

    out += ["## Grambank against WALS on the same languages", "", COMPARISON_LEGEND.strip(), ""]
    for wals_axis, grambank_axis, list_disagreements in (
        (w.presence("107A"), g.either("passive"), True),
        (w.presence("108A"), g.either("antipassive"), True),
        (w.presence("109A"), g.either("applicative"), False),
        (w.presence("111A", 0), g.binary("GB155", "Causative affix or clitic", "No"), False),
    ):
        out += agreement(w, g, wals_axis, grambank_axis, list_disagreements) + [""]
    return "\n".join(out)


def grambank_row(g: Grambank, group: str, feature: str, question: str, axis: Axis) -> list[str]:
    yes_label = axis.categories[0]
    coded = [l for l in g.languages.values() if axis.classify(l.id) is not None]
    yes = [l for l in coded if axis.classify(l.id) == yes_label]
    coded_ids = {l.id for l in coded}
    unknown = sum(1 for l in g.languages if l not in coded_ids
                  and any(g.answers[f].get(l) == "?" for f in feature.split(" or ")))
    majority, families, _, _ = unit_majority(coded, lambda l: axis.classify(l.id) == yes_label)
    any_families = len({l.unit for l in yes})
    return [
        group, feature, question, str(len(yes)), str(len(coded) - len(yes)), str(unknown),
        str(len(g.languages) - len(coded) - unknown), str(len(coded)), pct(len(yes), len(coded)),
        f"{any_families} / {families} ({pct(any_families, families)})", pct(majority, families),
    ]


def agreement(w: Wals, g: Grambank, wals_axis: Axis, grambank_axis: Axis, list_disagreements: bool) -> list[str]:
    pairs, disagreeing = [], defaultdict(list)
    for language in w.languages.values():
        wals_value = wals_axis.classify(language.id)
        grambank_value = grambank_axis.classify(language.glottocode) if language.glottocode in g.languages else None
        if wals_value is not None and grambank_value is not None:
            pairs.append((wals_value, grambank_value))
            if wals_axis.categories.index(wals_value) != grambank_axis.categories.index(grambank_value):
                disagreeing[(wals_value, grambank_value)].append(f"{language.name} ({language.family})")
    cells = Counter(pairs)
    rows = [[w_value] + [str(cells[(w_value, g_value)]) for g_value in grambank_axis.categories]
            for w_value in wals_axis.categories]
    agreeing = cells[(wals_axis.categories[0], grambank_axis.categories[0])] + \
        cells[(wals_axis.categories[1], grambank_axis.categories[1])]
    wals_yes = sum(1 for wv, _ in pairs if wv == wals_axis.categories[0])
    grambank_yes = sum(1 for _, gv in pairs if gv == grambank_axis.categories[0])
    return [
        f"### WALS {wals_axis.title} against Grambank {grambank_axis.title}", "",
        *table([f"WALS \\ Grambank"] + grambank_axis.categories, rows), "",
        f"Shared languages: {len(pairs)}. Same answer: {agreeing} ({pct(agreeing, len(pairs))}). "
        f"Present in WALS: {wals_yes} ({pct(wals_yes, len(pairs))}); in Grambank: {grambank_yes} "
        f"({pct(grambank_yes, len(pairs))}).",
    ] + ([""] + [f"WALS {w_value.lower()}, Grambank {g_value.lower()}: {', '.join(sorted(names))}."
                 for (w_value, g_value), names in sorted(disagreeing.items())] if list_disagreements else [])


GRAMBANK_INTRO = """
# Voice and valency in Grambank: counts

Generated by `voice_counts.py` from Grambank v1.0.3 (Skirgård et al. 2023; CC BY 4.0),
https://github.com/grambank/grambank/tree/v1.0.3. Do not edit by hand; rerun the script.

- {languages} languages; the {dialects} dialects in the dataset are left out.
- Every feature is a yes/no question; "?" means the coders could not decide. Shares are of languages answered yes or
  no.
- Grambank has no genera. The genealogical control here is the Glottolog family (each isolate is its own family),
  which is much coarser than a WALS genus: a family counts once however many branches it has.
- Macroareas are Glottolog's, the same six names as in WALS.
"""

GRAMBANK_COUNT_LEGEND = """
"Combined" rows read two features together: yes if either is yes, no only if both are no, left out otherwise.
"Families with yes" counts families with at least one yes language; "majority share" puts each family in the answer
most of its languages give, half and half on a tie.
"""

GRAMBANK_CROSS_LEGEND = """
Flagging is case or adposition marking on the noun phrase (GB408: is P flagged differently from S anywhere; GB409:
is A flagged differently from S anywhere). A language with both is split; "Neither" has neutral flagging only.
Fisher's exact test is run on languages, and on families by majority with tied families left out; it ignores that
languages are not independent samples, so read p as a rough guide.
"""

BOUND_ONLY_NOTE = """
The combined features above need both questions answered, so a language with no bound marker and "?" for the free
one drops out. Read alone, GB148 and GB147 keep those languages.
"""

AGENT_NOTE = """
GB304 is coded 0 for languages without a passive, so its share is read here among languages with one.
"""

COMPARISON_LEGEND = """
WALS languages are matched to Grambank languages by Glottocode. A Grambank language can match more than one WALS
language. The features do not ask the same question: WALS 107A counts passives of any form, Grambank only
morphological (GB147) and particle or auxiliary (GB302) passives; WALS 109A counts applicatives of any role,
Grambank only benefactive (GB103) and instrumental (GB104) markers; WALS 111A counts morphological causatives,
Grambank GB155 causative affixes or clitics.
"""


# ---------------------------------------------------------------- main


def main(argv: list[str]) -> None:
    if len(argv) != 5:
        sys.exit(__doc__)
    wals_dir, grambank_dir, wals_out, grambank_out = (Path(arg) for arg in argv[1:])
    w = Wals(wals_dir)
    g = Grambank(grambank_dir)
    wals_out.write_text(wals_report(w) + "\n", encoding="utf-8")
    grambank_out.write_text(grambank_report(g, w) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv)
