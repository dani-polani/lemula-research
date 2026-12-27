#!/usr/bin/env python3
"""Count the WALS morphology chapters and the Grambank features that bear on them, test whether the morphological
parameters vary independently of each other, and recompute Grambank's fusion score (Skirgård et al. 2023).

Usage:
    python3 -I morphology_counts.py <wals_cldf_dir> <grambank_cldf_dir> <fusion_score_tsv> <out_wals_md> <out_grambank_md>

<wals_cldf_dir> holds values.csv, codes.csv, languages.csv and parameters.csv of WALS CLDF v2020.6
(https://github.com/cldf-datasets/wals/tree/v2020.6/cldf). <grambank_cldf_dir> holds values.csv, languages.csv and
parameters.csv of Grambank v1.0.3 (https://github.com/grambank/grambank/tree/v1.0.3/cldf). <fusion_score_tsv> is
R_grambank/output/fusion_score/fusion_score.tsv of grambank-analysed; it is read only to check the recomputed scores.
fetch.sh downloads all of them and checks their SHA-256 sums. Standard library only.
"""
import csv
import statistics
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from fractions import Fraction
from math import comb, erfc, sqrt
from pathlib import Path
from typing import Callable, Optional

MACROAREAS = ["Africa", "Eurasia", "Papunesia", "Australia", "North America", "South America"]
# WALS files these under one pseudo-genus each although they share no ancestry.
UNGROUPED_GENERA = {"genus-creolesandpidgins", "genus-signlanguages"}
# A compared group smaller than this, or fewer positive languages than this in a comparison, is too small to read.
SMALL_GROUP = 10
FEW_POSITIVES = 5
# Cells of a full cross-table with this many languages or fewer have their languages listed.
RARE_CELL = 3
# Longer language lists are summarised by family.
LIST_LIMIT = 40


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


@dataclass
class Trait:
    """A yes/no property of a language; classify returns None when the language is not coded for it."""
    label: str
    classify: Callable[[Language], Optional[bool]]
    describe: Callable[[Language], str]


GENERA = Units("genus", "genera")
FAMILIES = Units("family", "families")


def read_csv(path: Path, delimiter: str = ",") -> list[dict]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle, delimiter=delimiter))


def grouped_axis(title: str, values: dict, groups: list[tuple[str, set]], left_out: frozenset = frozenset()) -> Axis:
    """Axis over coded values; every value that occurs must belong to one group or be left out on purpose."""
    lookup = {value: label for label, members in groups for value in members}
    unknown = set(values.values()) - set(lookup) - left_out
    if unknown:
        raise ValueError(f"{title}: values {sorted(unknown)} missing from groups")
    return Axis(title, [label for label, _ in groups], lambda language_id: lookup.get(values.get(language_id)))


def language_note(language: Language) -> str:
    return f"{language.name} ({language.family}, {language.macroarea})"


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


def fmt_r(value: Optional[float]) -> str:
    if value is None:
        return "n/a"
    text = f"{value:.2f}"
    return "0.00" if text == "-0.00" else text


def fmt_score(value: Fraction) -> str:
    return f"{float(value):.3f}"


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


def unit_weights(languages: list[Language]) -> dict[str, float]:
    """Weight per language so that the languages of each unit add up to 1."""
    sizes = Counter(language.unit for language in languages)
    return {language.id: 1 / sizes[language.unit] for language in languages}


def cramers_v(cells: dict[tuple[str, str], float]) -> Optional[float]:
    rows = sorted({row for row, _ in cells})
    cols = sorted({col for _, col in cells})
    if len(rows) < 2 or len(cols) < 2:
        return None
    total = sum(cells.values())
    row_sums = {row: sum(weight for (r, _), weight in cells.items() if r == row) for row in rows}
    col_sums = {col: sum(weight for (_, c), weight in cells.items() if c == col) for col in cols}
    chi2 = 0.0
    for row in rows:
        for col in cols:
            expected = row_sums[row] * col_sums[col] / total
            chi2 += (cells.get((row, col), 0.0) - expected) ** 2 / expected
    return sqrt(chi2 / (total * (min(len(rows), len(cols)) - 1)))


def weighted_spearman(points: list[tuple[int, int, float]]) -> Optional[float]:
    """Spearman's rho for (x, y, weight) points: weighted Pearson correlation of weighted mid-ranks."""
    def midranks(pairs: list[tuple[int, float]]) -> dict[int, float]:
        totals: dict[int, float] = defaultdict(float)
        for value, weight in pairs:
            totals[value] += weight
        ranks, below = {}, 0.0
        for value in sorted(totals):
            ranks[value] = below + totals[value] / 2
            below += totals[value]
        return ranks

    x_ranks = midranks([(x, weight) for x, _, weight in points])
    y_ranks = midranks([(y, weight) for _, y, weight in points])
    total = sum(weight for _, _, weight in points)
    x_mean = sum(x_ranks[x] * weight for x, _, weight in points) / total
    y_mean = sum(y_ranks[y] * weight for _, y, weight in points) / total
    covariance = sum(weight * (x_ranks[x] - x_mean) * (y_ranks[y] - y_mean) for x, y, weight in points)
    x_variance = sum(weight * (x_ranks[x] - x_mean) ** 2 for x, _, weight in points)
    y_variance = sum(weight * (y_ranks[y] - y_mean) ** 2 for _, y, weight in points)
    if x_variance == 0 or y_variance == 0:
        return None
    return covariance / sqrt(x_variance * y_variance)


def normal_p(rho: float, n: int) -> float:
    """Two-sided p for Spearman's rho from the large-sample normal approximation z = rho * sqrt(n - 1)."""
    return erfc(abs(rho) * sqrt(n - 1) / sqrt(2))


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
    out += ["", "By macroarea, languages (share of the macroarea's languages):", ""]
    area_rows = []
    for area in MACROAREAS:
        in_area = [language for language in coded if language.macroarea == area]
        cells = []
        for value in axis.categories:
            count = sum(1 for language in in_area if axis.classify(language.id) == value)
            cells.append(f"{count} ({pct(count, len(in_area))})")
        area_rows.append([area] + cells + [f"{len(in_area)} ({len({language.unit for language in in_area})} "
                                           f"{units.plural})"])
    out += table(["Macroarea"] + axis.categories + ["All"], area_rows)
    return out


def cross_tables(languages: dict[str, Language], rows: Axis, cols: Axis, units: Units, list_cells: bool) -> list[str]:
    pairs = coded_pairs(languages, rows, cols)
    if not pairs:
        return ["No language is coded for both."]
    row_categories = [r for r in rows.categories if any(row == r for _, row, _ in pairs)]
    col_categories = [c for c in cols.categories if any(col == c for _, _, col in pairs)]
    all_units = {language.unit for language, _, _ in pairs}
    families = {language.family for language, _, _ in pairs}
    header = [f"{rows.title} \\ {cols.title}"] + col_categories + ["All"]

    language_rows = []
    for r in row_categories:
        in_row = [col for _, row, col in pairs if row == r]
        language_rows.append([r] + [f"{in_row.count(c)} ({pct(in_row.count(c), len(in_row))})" for c in col_categories]
                             + [str(len(in_row))])
    all_cols = [col for _, _, col in pairs]
    language_rows.append(["All"] + [f"{all_cols.count(c)} ({pct(all_cols.count(c), len(pairs))})"
                                    for c in col_categories] + [str(len(pairs))])

    unit_rows = []
    for r in row_categories + [None]:
        in_row = [(language.unit, col) for language, row, col in pairs if r is None or row == r]
        cells = [str(len({unit for unit, col in in_row if col == c})) for c in col_categories]
        unit_rows.append([r or "All"] + cells + [str(len({unit for unit, _ in in_row}))])

    family_note = "" if units is FAMILIES else f" and {len(families)} families"
    out = [
        f"Languages coded for both: {len(pairs)}, in {len(all_units)} {units.plural}{family_note}.",
        "",
        "Languages (share of the row):",
        "",
        *table(header, language_rows),
        "",
        f"{units.plural.capitalize()} (a {units.singular} counts in every cell where it has a language):",
        "",
        *table(header, unit_rows),
    ]
    if not list_cells:
        return out

    cells: dict[tuple[str, str], list[Language]] = defaultdict(list)
    for language, row, col in pairs:
        cells[(row, col)].append(language)
    row_totals = Counter(row for _, row, _ in pairs)
    col_totals = Counter(col for _, _, col in pairs)
    empty, rare = [], []
    for r in row_categories:
        for c in col_categories:
            members = cells[(r, c)]
            expected = row_totals[r] * col_totals[c] / len(pairs)
            if not members and expected >= 1:
                empty.append(f"{r} × {c} (expected {expected:.1f})")
            elif 0 < len(members) <= RARE_CELL:
                names = ", ".join(language_note(language) for language in sorted(members, key=lambda x: x.name))
                rare.append(f"- {r} × {c} ({len(members)}; expected {expected:.1f}): {names}.")
    empty_cells = sum(1 for r in row_categories for c in col_categories if not cells[(r, c)])
    out += [
        "",
        f"Empty cells: {empty_cells} of {len(row_categories) * len(col_categories)}. "
        f"Empty although at least one language is expected from the margins: "
        f"{'; '.join(empty) if empty else 'none'}.",
        "",
        f"Cells with 1 to {RARE_CELL} languages:",
        "",
        *(rare if rare else ["- none"]),
    ]
    return out


def association_lines(languages: dict[str, Language], rows: Axis, cols: Axis, units: Units) -> list[str]:
    """Observed / expected ratio per cell and Cramér's V, by language and with each unit weighted to 1."""
    pairs = coded_pairs(languages, rows, cols)
    row_categories = [r for r in rows.categories if any(row == r for _, row, _ in pairs)]
    col_categories = [c for c in cols.categories if any(col == c for _, _, col in pairs)]
    observed = Counter((row, col) for _, row, col in pairs)
    row_totals = Counter(row for _, row, _ in pairs)
    col_totals = Counter(col for _, _, col in pairs)
    ratio_rows = []
    for r in row_categories:
        ratio_rows.append([r] + [f"{observed[(r, c)] / (row_totals[r] * col_totals[c] / len(pairs)):.2f}"
                                 for c in col_categories])
    weights = unit_weights([language for language, _, _ in pairs])
    weighted: dict[tuple[str, str], float] = defaultdict(float)
    for language, row, col in pairs:
        weighted[(row, col)] += weights[language.id]
    unit_count = len({language.unit for language, _, _ in pairs})
    return [
        "Observed / expected languages per cell (1.00 = as many as the margins predict if the two features were "
        "independent):",
        "",
        *table([f"{rows.title} \\ {cols.title}"] + col_categories, ratio_rows),
        "",
        f"Cramér's V on this table: {fmt_r(cramers_v({key: float(value) for key, value in observed.items()}))} by "
        f"language (n = {len(pairs)}); {fmt_r(cramers_v(dict(weighted)))} with each {units.singular} weighted to 1 "
        f"(n = {unit_count} {units.plural}). 0 = independent, 1 = one feature fixes the other.",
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
        ["Row", f"Languages: {yes_label}", "Share", f"{units.plural.capitalize()}, majority", "Share",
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
                    f"together have fewer than {FEW_POSITIVES} with the value {yes_label!r}."]

    area_rows, holding, defined, ties = [], 0, 0, 0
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
            verdict = "yes" if shares[0] > shares[1] else ("tie" if shares[0] == shares[1] else "no")
            holding += verdict == "yes"
            ties += verdict == "tie"
        area_rows.append([area] + cells + [verdict])
    out += [
        "",
        f"By macroarea, {units.plural} by majority with the value {yes_label!r} / all:",
        "",
        *table(["Macroarea", compared[0], compared[1], f"Share higher in {compared[0]}"], area_rows),
        "",
        f"Share higher in {compared[0]} in {holding} of {defined} macroareas with data in both groups"
        f"{f' ({ties} tied)' if ties else ''}.",
    ]
    return out


def family_listing(languages: list[Language]) -> str:
    families = Counter(language.family for language in languages)
    return ", ".join(f"{family} {count}" for family, count in sorted(families.items(), key=lambda x: (-x[1], x[0])))


def yes_no(value: Optional[bool]) -> str:
    return "not coded" if value is None else ("yes" if value else "no")


def language_list(languages: list[Language], traits: list[Trait], units: Units) -> list[str]:
    ordered = sorted(languages, key=lambda x: (x.macroarea, x.family, x.name))
    if len(ordered) > LIST_LIMIT:
        return [f"{len(ordered)} languages, listed by family: {family_listing(ordered)}."]
    header = ["Language"] + ([units.singular.capitalize()] if units is GENERA else []) + ["Family", "Macroarea"]
    rows = []
    for language in ordered:
        rows.append([language.name] + ([language.unit_name] if units is GENERA else [])
                    + [language.family, language.macroarea] + [trait.describe(language) for trait in traits])
    return table(header + [trait.label for trait in traits], rows)


def combination_lines(languages: dict[str, Language], traits: list[Trait], units: Units) -> list[str]:
    """How many languages have two of the traits and all three, with the samples coded for them and the count
    expected if the traits were independent (product of the shares within the same sample)."""
    values = {language.id: [trait.classify(language) for trait in traits] for language in languages.values()}
    with_families = units is not FAMILIES

    def counts_row(label: str, coded: list[Language], indices: list[int], third: str) -> list[str]:
        hits = [language for language in coded if all(values[language.id][i] for i in indices)]
        expected = len(coded)
        for i in indices:
            expected *= sum(1 for language in coded if values[language.id][i]) / len(coded) if coded else 0
        return ([label, str(len(coded)), str(len(hits)), pct(len(hits), len(coded)), f"{expected:.1f}",
                 str(len({language.unit for language in hits}))]
                + ([str(len({language.family for language in hits}))] if with_families else []) + [third])

    base_rows = []
    for index, trait in enumerate(traits):
        coded = [language for language in languages.values() if values[language.id][index] is not None]
        yes = sum(1 for language in coded if values[language.id][index])
        base_rows.append([trait.label, f"{yes} / {len(coded)}", pct(yes, len(coded))])
    out = table(["Trait", "Languages with it / coded", "Share"], base_rows) + [""]
    summary, pair_lists = [], []
    for i in range(len(traits)):
        for j in range(i + 1, len(traits)):
            k = 3 - i - j
            coded = [language for language in languages.values()
                     if values[language.id][i] is not None and values[language.id][j] is not None]
            hits = [language for language in coded if values[language.id][i] and values[language.id][j]]
            third = Counter(yes_no(values[language.id][k]) for language in hits)
            label = f"{traits[i].label} + {traits[j].label}"
            summary.append(counts_row(label, coded, [i, j], f"{third['yes']} / {third['no']} / {third['not coded']}"))
            pair_lists.append((label, hits))
    coded_all = [language for language in languages.values() if None not in values[language.id]]
    hits_all = [language for language in coded_all if all(values[language.id])]
    summary.append(counts_row("All three", coded_all, [0, 1, 2], ""))
    out += table(["Combination", "Sample (coded for these)", "Languages with it", "Share", "Expected if independent",
                  units.plural.capitalize()] + (["Families"] if with_families else [])
                 + ["Third trait: yes / no / not coded"], summary)
    for title, hits in pair_lists:
        out += ["", f"{title}: {len(hits)} languages.", ""] + (language_list(hits, traits, units) if hits else [])
    out += ["", f"All three: {len(hits_all)} languages.", ""] + (language_list(hits_all, traits, units) if hits_all else [])
    return out


# ---------------------------------------------------------------- WALS


WALS_CHAPTERS = ["20A", "21A", "21B", "22A", "23A", "24A", "25A", "25B", "26A", "27A", "29A", "49A", "51A", "30A",
                 "31A", "32A", "102A"]
CHAPTER_AUTHORS = {
    "20A": "Bickel and Nichols", "21A": "Bickel and Nichols", "21B": "Bickel and Nichols", "22A": "Bickel and Nichols",
    "23A": "Nichols and Bickel", "24A": "Nichols and Bickel", "25A": "Nichols and Bickel", "25B": "Nichols and Bickel",
    "26A": "Dryer", "27A": "Rubino", "29A": "Cysouw", "49A": "Iggesen", "51A": "Dryer", "30A": "Corbett",
    "31A": "Corbett", "32A": "Corbett", "102A": "Siewierska",
}
WELL_KNOWN_WALS = [
    ("Mandarin", "mnd"), ("Vietnamese", "vie"), ("Japanese", "jpn"), ("Turkish", "tur"), ("Welsh", "wel"),
    ("Irish", "iri"), ("Russian", "rus"), ("West Greenlandic", "grw"), ("Mohawk", "moh"), ("Swahili", "swa"),
    ("Arabic (Egyptian)", "aeg"), ("Arabic (Modern Standard)", "ams"), ("English", "eng"), ("Lezgian", "lez"),
    ("Hindi", "hin"),
]
LATIN_GLOTTOCODE = "lati1261"

SYNTHESIS_3 = [("0-3 categories", {1, 2}), ("4-5 categories", {3}), ("6 or more categories", {4, 5, 6, 7})]
CASES_3 = [("No case", {1}), ("2-5 cases", {2, 3, 4, 5}), ("6 or more cases", {6, 7, 8})]
BORDERLINE_CASE = frozenset({9})
GENDER_2 = [("Gender", {2, 3, 4, 5}), ("No gender", {1})]
GENDER_3 = [("No gender", {1}), ("2 genders", {2}), ("3 or more genders", {3, 4, 5})]
FUSION_3 = [("Concatenative only", {1}), ("Concatenative and other", {5, 6, 7}), ("Isolating or tonal only", {2, 3, 4})]
CASE_EXPONENCE_3 = [("Monoexponential case", {1}), ("Cumulative case", {2, 3, 4}), ("No case", {5})]
TAM_EXPONENCE_3 = [("Monoexponential TAM", {1}), ("Cumulative TAM", {2, 3, 4, 5}), ("No TAM", {6})]
AFFIXING_4 = [("Little affixation", {1}), ("Suffixing", {2, 3}), ("Equal", {4}), ("Prefixing", {5, 6})]
ASSIGNMENT_3 = [("No gender", {1}), ("Semantic", {2}), ("Semantic and formal", {3})]

# Profiles for the combination question (22A, 49A, 30A codes).
ANALYTIC_VERB = {1, 2}  # 0-3 inflectional categories on the maximally inflected verb
ANALYTIC_VERB_STRICT = {1}  # 0-1 categories
SYNTHETIC_VERB = {4, 5, 6, 7}  # 6 or more categories
RICH_CASE = {6, 7, 8}  # 6 or more cases
RICH_CASE_STRICT = {7, 8}  # 8 or more cases
NO_CASE = {1}
GENDER = {2, 3, 4, 5}
NO_GENDER = {1}


@dataclass
class BinaryTest:
    rows: list[tuple[str, set]]
    compared: tuple[str, str]
    cols: list[tuple[str, set]]
    row_left_out: frozenset = frozenset()
    col_left_out: frozenset = frozenset()


@dataclass
class PairSpec:
    title: str
    row: str
    col: str
    note: str
    row_groups: list[tuple[str, set]]
    col_groups: list[tuple[str, set]]
    row_group_left_out: frozenset = frozenset()
    col_group_left_out: frozenset = frozenset()
    # Codes that form an ordered scale on each axis, for Spearman's rho.
    ordinal: Optional[tuple[frozenset, frozenset]] = None
    tests: list[BinaryTest] = field(default_factory=list)


PAIRS = [
    PairSpec(
        "20A fusion × 21A exponence of case", "20A", "21A",
        "Both chapters code the same sampled case formative (20A also the TAM formative). Exponence counts the "
        "categories one formative expresses; fusion says whether it is a free word, an affix or a stem change.",
        FUSION_3, CASE_EXPONENCE_3,
        tests=[BinaryTest(FUSION_3, ("Concatenative only", "Isolating or tonal only"),
                          [("Cumulative case", {2, 3, 4}), ("Monoexponential case", {1})], col_left_out=frozenset({5}))],
    ),
    PairSpec(
        "20A fusion × 21B exponence of tense-aspect-mood", "20A", "21B",
        "21B codes the sampled TAM formative: alone, or fused with agreement, voice, construct state or polarity.",
        FUSION_3, TAM_EXPONENCE_3,
        tests=[BinaryTest(FUSION_3, ("Concatenative only", "Isolating or tonal only"),
                          [("Cumulative TAM", {2, 3, 4, 5}), ("Monoexponential TAM", {1})], col_left_out=frozenset({6}))],
    ),
    PairSpec(
        "20A fusion × 22A verbal synthesis", "20A", "22A",
        "Bickel and Nichols (WALS chapter 22): 'Synthesis is independent of phonological (or prosodic) fusion'. A "
        "phonologically free particle can still belong to the verb word (Hakha Lai future làay), and a clitic can "
        "stay a separate syntactic word (English 'll).",
        FUSION_3, SYNTHESIS_3,
        tests=[BinaryTest(FUSION_3, ("Concatenative only", "Isolating or tonal only"),
                          [("6 or more categories", SYNTHETIC_VERB), ("0-5 categories", {1, 2, 3})])],
    ),
    PairSpec(
        "21A exponence of case × 21B exponence of tense-aspect-mood", "21A", "21B",
        "Whether cumulation is a property of the whole language or of each category separately.",
        CASE_EXPONENCE_3, TAM_EXPONENCE_3,
        tests=[BinaryTest(CASE_EXPONENCE_3, ("Cumulative case", "Monoexponential case"),
                          [("Cumulative TAM", {2, 3, 4, 5}), ("Monoexponential TAM", {1})],
                          row_left_out=frozenset({5}), col_left_out=frozenset({6}))],
    ),
    PairSpec(
        "22A verbal synthesis × 49A number of cases", "22A", "49A",
        "Inflection on the verb against inflection on the noun. 49A 'Exclusively borderline case-marking' has no "
        "place on the scale and is left out of the grouped table, the tests and Spearman's rho.",
        SYNTHESIS_3, CASES_3, col_group_left_out=BORDERLINE_CASE,
        ordinal=(frozenset(range(1, 8)), frozenset(range(1, 9))),
        tests=[
            BinaryTest(SYNTHESIS_3, ("6 or more categories", "0-3 categories"),
                       [("Case", {2, 3, 4, 5, 6, 7, 8}), ("No case", {1})], col_left_out=BORDERLINE_CASE),
            BinaryTest(SYNTHESIS_3, ("6 or more categories", "0-3 categories"),
                       [("6 or more cases", RICH_CASE), ("0-5 cases", {1, 2, 3, 4, 5})], col_left_out=BORDERLINE_CASE),
        ],
    ),
    PairSpec(
        "22A verbal synthesis × 30A number of genders", "22A", "30A",
        "30A counts a language as having gender if any agreement shows it, including agreement of free pronouns "
        "only (Corbett, WALS chapter 30).",
        SYNTHESIS_3, GENDER_3, ordinal=(frozenset(range(1, 8)), frozenset(range(1, 6))),
        tests=[BinaryTest(SYNTHESIS_3, ("6 or more categories", "0-3 categories"), GENDER_2)],
    ),
    PairSpec(
        "22A verbal synthesis × 32A gender assignment", "22A", "32A",
        "Among gender languages, whether the form of a noun (and not only its meaning) decides its gender.",
        SYNTHESIS_3, ASSIGNMENT_3,
        tests=[BinaryTest(SYNTHESIS_3, ("6 or more categories", "0-3 categories"),
                          [("Semantic and formal assignment", {3}), ("Semantic assignment only", {2})],
                          col_left_out=frozenset({1}))],
    ),
    PairSpec(
        "49A number of cases × 30A number of genders", "49A", "30A",
        "Two kinds of noun inflection: case on the noun and gender shown by agreement.",
        CASES_3, GENDER_3, row_group_left_out=BORDERLINE_CASE,
        ordinal=(frozenset(range(1, 9)), frozenset(range(1, 6))),
        tests=[
            BinaryTest(CASES_3, ("6 or more cases", "No case"), GENDER_2, row_left_out=BORDERLINE_CASE),
            BinaryTest(CASES_3, ("2-5 cases", "No case"), GENDER_2, row_left_out=BORDERLINE_CASE),
        ],
    ),
    PairSpec(
        "26A prefixing vs suffixing × 20A fusion", "26A", "20A",
        "Partly the same thing by definition: 26A 'Little affixation' and 20A 'isolating' both describe languages "
        "with few bound formatives. The independent question is whether the direction of affixation (prefixes or "
        "suffixes) goes with the fusion type.",
        AFFIXING_4, FUSION_3,
        tests=[BinaryTest(AFFIXING_4, ("Suffixing", "Prefixing"),
                          [("Concatenative only", {1}), ("Some isolating, tonal or ablaut", {2, 3, 4, 5, 6, 7})])],
    ),
    PairSpec(
        "26A prefixing vs suffixing × 22A verbal synthesis", "26A", "22A",
        "Again partly the same thing: a language with little affixation cannot have a highly synthetic verb. The "
        "independent question is whether prefixing and suffixing languages differ in synthesis.",
        AFFIXING_4, SYNTHESIS_3,
        tests=[BinaryTest(AFFIXING_4, ("Prefixing", "Suffixing"),
                          [("6 or more categories", SYNTHETIC_VERB), ("0-5 categories", {1, 2, 3})])],
    ),
]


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
        missing = [chapter for chapter in WALS_CHAPTERS if chapter not in self.parameter_names]
        if missing:
            raise ValueError(f"chapters missing from parameters.csv: {missing}")

    def numbers(self, parameter: str) -> list[int]:
        return sorted(number for (param, number) in self.code_names if param == parameter)

    def axis(self, parameter: str) -> Axis:
        groups = [(self.code_names[(parameter, n)], {n}) for n in self.numbers(parameter)]
        return grouped_axis(parameter, self.values[parameter], groups)

    def grouped(self, parameter: str, groups: list[tuple[str, set]], left_out: frozenset = frozenset()) -> Axis:
        return grouped_axis(parameter, self.values[parameter], groups, left_out)

    def label(self, parameter: str, language_id: str) -> str:
        value = self.values[parameter].get(language_id)
        return "" if value is None else self.code_names[(parameter, value)]

    def in_set(self, parameter: str, codes: set) -> Callable[[Language], Optional[bool]]:
        def classify(language: Language) -> Optional[bool]:
            value = self.values[parameter].get(language.id)
            return None if value is None else value in codes
        return classify

    def describer(self, parameter: str) -> Callable[[Language], str]:
        return lambda language: self.label(parameter, language.id) or "not coded"


def wals_report(w: "Wals", g: "Grambank") -> str:
    out = [WALS_INTRO.strip(), ""]
    out += chapters_section(w)
    out += ["", "## Distributions", "", DISTRIBUTION_LEGEND.strip()]
    for chapter in WALS_CHAPTERS:
        out += ["", f"### {chapter} {w.parameter_names[chapter]} ({CHAPTER_AUTHORS[chapter]})", ""]
        out += feature_counts(w.languages, w.axis(chapter), GENERA)
    out += ["", "## Are the parameters independent?", "", INDEPENDENCE_LEGEND.strip()]
    for spec in PAIRS:
        out += [""] + pair_section(w, spec)
    out += ["", "## Analytic verb, rich case and gender in one language", "", COMBINATION_LEGEND.strip(), ""]
    out += combination_section(w, g)
    out += ["", "## Well-known languages across the chapters", ""]
    out += well_known_section(w)
    return "\n".join(out)


def chapters_section(w: "Wals") -> list[str]:
    rows = []
    for chapter in WALS_CHAPTERS:
        coded = [w.languages[language_id] for language_id in w.values[chapter]]
        rows.append([chapter, w.parameter_names[chapter], CHAPTER_AUTHORS[chapter], str(len(coded)),
                     str(len({language.unit for language in coded})), str(len({language.family for language in coded}))])
    latin = [language.name for language in w.languages.values() if language.glottocode == LATIN_GLOTTOCODE]
    overlap = []
    for a in WALS_CHAPTERS:
        overlap.append([a] + [str(len(set(w.values[a]) & set(w.values[b]))) for b in WALS_CHAPTERS])
    return [
        "## Chapters and samples",
        "",
        *table(["Chapter", "Name", "Author(s)", "Languages", "Genera", "Families"], rows),
        "",
        "All requested chapters exist in parameters.csv. "
        + (f"Latin ({LATIN_GLOTTOCODE}) is in WALS as {', '.join(latin)}." if latin
           else f"No WALS language has the Glottocode of Latin ({LATIN_GLOTTOCODE}): Latin is not in WALS."),
        "",
        "Languages coded for both chapters:",
        "",
        *table(["Chapter"] + WALS_CHAPTERS, overlap),
        "",
        *consistency_checks(w),
    ]


def consistency_checks(w: "Wals") -> list[str]:
    """Recount two tests of the universals study (../universals) that use these chapters, to keep the two in step."""
    affixing, adpositions = w.values["26A"], w.values["85A"]
    follows = sum(1 for language in affixing if (affixing[language], adpositions.get(language)) in ((2, 1), (6, 2)))
    exceptions = sum(1 for language in affixing if (affixing[language], adpositions.get(language)) in ((2, 2), (6, 1)))
    person, tense = w.values["102A"], w.values["69A"]
    marked = [language for language in person if person[language] != 1 and language in tense]
    with_tense = sum(1 for language in marked if tense[language] != 5)
    return [
        "Checks against the universals study (universals/results/wals-counts.md):",
        "",
        f"- Universal 27, strongly suffixing (26A) with postpositions (85A) or strong prefixing with prepositions: "
        f"{follows} of {follows + exceptions} ({pct(follows, follows + exceptions)}).",
        f"- Universal 30, any verbal person marking (102A) with tense-aspect inflection (69A): {with_tense} of "
        f"{len(marked)} ({pct(with_tense, len(marked))}).",
    ]


def pair_section(w: "Wals", spec: PairSpec) -> list[str]:
    out = [f"### {spec.title}", "", spec.note, "", "#### All values", ""]
    out += cross_tables(w.languages, w.axis(spec.row), w.axis(spec.col), GENERA, list_cells=True)
    if spec.ordinal:
        out += ["", *ordinal_lines(w, spec.row, spec.col, *spec.ordinal)]
    rows = w.grouped(spec.row, spec.row_groups, spec.row_group_left_out)
    cols = w.grouped(spec.col, spec.col_groups, spec.col_group_left_out)
    out += ["", "#### Grouped values", ""] + cross_tables(w.languages, rows, cols, GENERA, list_cells=False)
    out += ["", *association_lines(w.languages, rows, cols, GENERA)]
    for test in spec.tests:
        test_rows = w.grouped(spec.row, test.rows, test.row_left_out)
        test_cols = w.grouped(spec.col, test.cols, test.col_left_out)
        out += ["", f"#### Test: {test_cols.categories[0]}, {test.compared[0]} against {test.compared[1]}", ""]
        out += binary_summary(w.languages, test_rows, test.compared, test_cols, GENERA)
    return out


def ordinal_lines(w: "Wals", row: str, col: str, row_codes: frozenset, col_codes: frozenset) -> list[str]:
    coded = [language for language in w.languages.values()
             if w.values[row].get(language.id) in row_codes and w.values[col].get(language.id) in col_codes]
    weights = unit_weights(coded)
    by_language = [(w.values[row][language.id], w.values[col][language.id], 1.0) for language in coded]
    by_unit = [(w.values[row][language.id], w.values[col][language.id], weights[language.id]) for language in coded]
    rho_languages, rho_units = weighted_spearman(by_language), weighted_spearman(by_unit)
    unit_count = len({language.unit for language in coded})
    p_languages = "" if rho_languages is None else f", {fmt_p(normal_p(rho_languages, len(coded)))}"
    p_units = "" if rho_units is None else f", {fmt_p(normal_p(rho_units, unit_count))}"
    return [
        f"Spearman's rho with the codes of {row} and {col} as ranks: {fmt_r(rho_languages)} by language "
        f"(n = {len(coded)}{p_languages}); {fmt_r(rho_units)} with each genus weighted to 1 "
        f"(n = {unit_count} genera{p_units}). p from the normal approximation, a rough guide only.",
    ]


def combination_section(w: "Wals", g: "Grambank") -> list[str]:
    analytic = Trait("Analytic verb (22A 0-3)", w.in_set("22A", ANALYTIC_VERB), w.describer("22A"))
    analytic_strict = Trait("Analytic verb (22A 0-1)", w.in_set("22A", ANALYTIC_VERB_STRICT), w.describer("22A"))
    rich = Trait("Rich case (49A 6+)", w.in_set("49A", RICH_CASE), w.describer("49A"))
    rich_strict = Trait("Rich case (49A 8+)", w.in_set("49A", RICH_CASE_STRICT), w.describer("49A"))
    gender = Trait("Gender (30A)", w.in_set("30A", GENDER), w.describer("30A"))
    synthetic = Trait("Synthetic verb (22A 6+)", w.in_set("22A", SYNTHETIC_VERB), w.describer("22A"))
    no_case = Trait("No case (49A)", w.in_set("49A", NO_CASE), w.describer("49A"))
    no_gender = Trait("No gender (30A)", w.in_set("30A", NO_GENDER), w.describer("30A"))
    agreement = g.trait_by_glottocode(GENDER_AGREEMENT)
    gender_or_agreement = Trait(
        "Gender (30A, else Grambank agreement)",
        lambda language: gender.classify(language) if gender.classify(language) is not None else agreement(language),
        lambda language: (w.label("30A", language.id) if language.id in w.values["30A"]
                          else f"Grambank: {yes_no(agreement(language))}"),
    )
    agreement_only = Trait("Grambank gender agreement", agreement, lambda language: yes_no(agreement(language)))
    out = ["### Analytic verb, rich case, gender", ""]
    out += combination_lines(w.languages, [analytic, rich, gender], GENERA)
    out += ["", "### The same with the strict thresholds (22A 0-1 categories, 49A 8 or more cases)", ""]
    out += combination_lines(w.languages, [analytic_strict, rich_strict, gender], GENERA)
    out += ["", "### The same with gender from Grambank where 30A has no code", "", EXTENDED_LEGEND.strip(), ""]
    out += combination_lines(w.languages, [analytic, rich, gender_or_agreement], GENERA)
    out += ["", "### The same with Grambank adnominal gender agreement instead of 30A", ""]
    out += combination_lines(w.languages, [analytic, rich, agreement_only], GENERA)
    out += ["", "### The opposite profile: synthetic verb, no case, no gender", ""]
    out += combination_lines(w.languages, [synthetic, no_case, no_gender], GENERA)
    out += ["", "### All profiles: verb × case × gender", ""]
    out += three_way_table(w)
    return out


def three_way_table(w: "Wals") -> list[str]:
    synthesis = w.grouped("22A", SYNTHESIS_3)
    cases = w.grouped("49A", CASES_3, BORDERLINE_CASE)
    gender = w.grouped("30A", GENDER_2)
    coded = [language for language in w.languages.values()
             if None not in (synthesis.classify(language.id), cases.classify(language.id), gender.classify(language.id))]
    rows = []
    for verb in synthesis.categories:
        for case in cases.categories:
            group = [language for language in coded
                     if synthesis.classify(language.id) == verb and cases.classify(language.id) == case]
            cells = []
            for value in gender.categories:
                members = [language for language in group if gender.classify(language.id) == value]
                cells.append(f"{len(members)} ({len({language.unit for language in members})})")
            rows.append([verb, case] + cells + [str(len(group))])
    return [
        f"Languages coded for 22A, 49A (borderline case left out) and 30A: {len(coded)}, in "
        f"{len({language.unit for language in coded})} genera. Cells: languages (genera).",
        "",
        *table(["22A", "49A"] + gender.categories + ["All"], rows),
    ]


def well_known_section(w: "Wals") -> list[str]:
    missing = [name for name, language_id in WELL_KNOWN_WALS if language_id not in w.languages]
    if missing:
        raise ValueError(f"well-known languages missing from WALS: {missing}")
    out = [WELL_KNOWN_LEGEND.strip(), ""]
    for start in range(0, len(WELL_KNOWN_WALS), 8):
        chunk = WELL_KNOWN_WALS[start:start + 8]
        rows = [["Genus, macroarea"] + [f"{w.languages[i].unit_name}, {w.languages[i].macroarea}" for _, i in chunk]]
        for chapter in WALS_CHAPTERS:
            rows.append([f"{chapter} {w.parameter_names[chapter]}"] + [w.label(chapter, i) or "–" for _, i in chunk])
        out += table(["Chapter"] + [name for name, _ in chunk], rows) + [""]
    return out[:-1]


WALS_INTRO = """
# Morphological parameters in WALS: counts

Generated by `morphology_counts.py` from WALS Online, CLDF dataset v2020.6 (Dryer and Haspelmath, eds.; CC BY 4.0),
https://github.com/cldf-datasets/wals/tree/v2020.6, with Grambank v1.0.3 (CC BY 4.0) for gender agreement where
named. Do not edit by hand; rerun the script.

- A language counts for a chapter when WALS codes it. Every chapter has its own sample, so a cross-tabulation covers
  only the languages coded for both chapters.
- Genealogical control uses WALS genera (groups about as old as Germanic or Romance). Creoles, pidgins and sign
  languages, which WALS files under one pseudo-genus each, count one genus per language.
- Macroareas are those of WALS.
- Shares are whole percents, with one decimal below 1% and above 99%.
"""

DISTRIBUTION_LEGEND = """
"Genera with it" counts genera with at least one language with the value (a genus split between values counts for
each). "Genera, plurality" puts each genus in the value most of its languages have, with tied values sharing it.
"""

INDEPENDENCE_LEGEND = """
For each pair: the full table with every value (languages and genera per cell), the empty cells and the languages in
the rare cells; then a grouped table with the observed / expected ratio and Cramér's V; then yes/no tests with
Fisher's exact test, genus majority and macroarea checks, as in the voice study. Expected counts come from the
row and column totals, as if the two features were independent. Cramér's V and Spearman's rho are given by language
and with each genus weighted to 1 (each language weighs 1 / number of languages of its genus in the table). Fisher
p-values and the normal approximation for rho treat languages and genera as independent, which they are not; read
them as a rough guide.
"""

COMBINATION_LEGEND = """
The question: can one language have an analytic verb, a rich case system and gender agreement at once?
Definitions: analytic verb = 22A 0-3 inflectional categories on the maximally inflected verb (strict: 0-1); rich
case = 49A 6 or more cases (strict: 8 or more); gender = 30A two or more genders. 49A 'Exclusively borderline
case-marking' counts as neither rich case nor no case. The opposite profile: synthetic verb = 22A 6 or more
categories, no case = 49A no morphological case, no gender = 30A none. Each row counts the languages coded for the
traits it names; "Third trait" gives the value of the remaining trait for the languages in the row.
"""

EXTENDED_LEGEND = """
30A counts gender shown only on free pronouns (English is coded 'Three'). Grambank's adnominal agreement (GB170,
GB171, GB172, GB198: an adjective, demonstrative, article or numeral agrees with the noun in gender or noun class) is
closer to "noun agreement". Here a language with no 30A code takes its Grambank value, matched by Glottocode: yes if
any of the four features is 1, no if all four are 0.
"""

WELL_KNOWN_LEGEND = """
WALS value labels for the well-known languages; "–" means not coded. Latin is not in WALS. Arabic appears twice:
Egyptian Arabic is coded for most chapters, Modern Standard Arabic for few.
"""


# ---------------------------------------------------------------- Grambank


STRICT_VALUES = {"0", "1", "2", "3", "4"}  # answers make_wide.R keeps; "?" and gaps are missing
FUSION_POINTS = {"1": Fraction(1), "0.5": Fraction(1, 2)}
BOUND_TAM = ["GB082", "GB083", "GB084", "GB086", "GB312"]
FREE_TAM = ["GB119", "GB120", "GB121", "GB519", "GB520", "GB521"]
PERSON_INDEXING = ["GB089", "GB090", "GB091", "GB092", "GB093", "GB094"]
VERB_AFFIXES = ["GB079", "GB080"]
NOUN_CASE = ["GB070", "GB072"]
BOUND_NUMBER = ["GB042", "GB043", "GB044", "GB165", "GB166"]
FREE_NUMBER = ["GB316", "GB317", "GB318", "GB319", "GB320"]
GENDER_AGREEMENT = ["GB170", "GB171", "GB172", "GB198"]
GENDER_ANYWHERE = ["GB030", "GB170", "GB171", "GB172", "GB198"]
REDUPLICATION = ["GB158", "GB159"]

GRAMBANK_GROUPS = [
    ("Tense, aspect, mood on the verb", "20A, 22A", BOUND_TAM),
    ("Tense, aspect, mood by a free word", "20A, 22A", FREE_TAM),
    ("Verbal affixes", "22A, 26A", ["GB079", "GB080", "GB081"]),
    ("Other verbal morphology", "22A", ["GB107", "GB108", "GB113", "GB155"]),
    ("Person indexing on the verb", "23A, 25A, 26A, 102A", PERSON_INDEXING),
    ("Case and adpositions", "21A, 23A, 49A, 51A", ["GB070", "GB071", "GB072", "GB073", "GB074", "GB075"]),
    ("Possession marking", "24A, 26A", ["GB430", "GB431", "GB432", "GB433"]),
    ("Number on nouns", "20A", BOUND_NUMBER + FREE_NUMBER),
    ("Gender or noun class", "30A, 31A, 32A", ["GB030", "GB051", "GB052", "GB053", "GB054", "GB192", "GB321"]),
    ("Gender agreement", "30A", GENDER_AGREEMENT),
    ("Number agreement", "", ["GB184", "GB185", "GB186"]),
    ("Incorporation, classificatory verbs", "22A", ["GB124", "GB116"]),
    ("Reduplication", "27A", ["GB158", "GB159", "GB160"]),
    ("Allomorphy and inflection classes", "", ["GB039", "GB041", "GB110", "GB111"]),
]
DERIVED = [
    ("Bound TAM on the verb", BOUND_TAM),
    ("Free TAM word (auxiliary or particle)", FREE_TAM),
    ("Person indexing on the verb", PERSON_INDEXING),
    ("Verbal prefixes or suffixes other than person markers", VERB_AFFIXES),
    ("Case on nouns, core or oblique", NOUN_CASE),
    ("Bound number on nouns", BOUND_NUMBER),
    ("Free number word in the noun phrase", FREE_NUMBER),
    ("Adnominal gender agreement", GENDER_AGREEMENT),
    ("Gender in agreement or 3rd person pronouns", GENDER_ANYWHERE),
    ("Reduplication of verbs or nouns", REDUPLICATION),
]
WELL_KNOWN_GRAMBANK = [
    ("Mandarin", "mand1415"), ("Vietnamese", "viet1252"), ("Japanese", "nucl1643"), ("Turkish", "nucl1301"),
    ("Welsh", "wels1247"), ("Irish", "iris1253"), ("Russian", "russ1263"), ("Latin", "lati1261"),
    ("West Greenlandic", "kala1399"), ("Mohawk", "moha1258"), ("Swahili", "swah1253"),
    ("Arabic (Egyptian)", "egyp1253"), ("Arabic (Standard)", "stan1318"), ("English", "stan1293"),
    ("Lezgian", "lezg1247"), ("Hindi", "hind1269"),
]


@dataclass(frozen=True)
class FusionScore:
    row_id: str  # the language or dialect row whose answers were used
    missing: int  # answers missing or "?" among all features
    features: int  # fusion features answered
    score: Fraction
    scored: bool  # passes the published cut-off: at most 25% of all answers missing


class Grambank:
    def __init__(self, directory: Path):
        self.rows = {row["ID"]: row for row in read_csv(directory / "languages.csv")}
        self.languages: dict[str, Language] = {}
        self.dialects = sum(1 for row in self.rows.values() if row["level"] == "dialect")
        for row in self.rows.values():
            if row["level"] == "language":
                self.languages[row["ID"]] = self.language_from_row(row, row["ID"], row["Name"])
        # Languages present only through a dialect row; the counts leave them out, the fusion score keeps them.
        self.dialect_only = sorted({row["Language_level_ID"] for row in self.rows.values() if row["level"] == "dialect"}
                                   - set(self.languages))
        self.parameters = read_csv(directory / "parameters.csv")
        self.parameter_names = {row["ID"]: row["Name"] for row in self.parameters}
        wanted = {feature for _, _, features in GRAMBANK_GROUPS for feature in features}
        wanted |= {feature for _, features in DERIVED for feature in features}
        missing = wanted - set(self.parameter_names)
        if missing:
            raise ValueError(f"features missing from parameters.csv: {sorted(missing)}")
        self.answers: dict[str, dict[str, str]] = defaultdict(dict)  # row ID -> feature -> value, all levels
        for row in read_csv(directory / "values.csv"):
            if row["Language_ID"] not in self.rows:
                raise ValueError(f"value for unknown language {row['Language_ID']}")
            if row["Parameter_ID"] in wanted and row["Value"] not in ("0", "1", "?"):
                raise ValueError(f"unexpected value {row['Value']!r} in {row['ID']}")
            self.answers[row["Language_ID"]][row["Parameter_ID"]] = row["Value"]

    @staticmethod
    def language_from_row(row: dict, language_id: str, name: str) -> Language:
        if row["Macroarea"] not in MACROAREAS:
            raise ValueError(f"unknown macroarea {row['Macroarea']!r} for {row['ID']}")
        if row["Family_level_ID"]:
            unit, family = row["Family_level_ID"], row["Family_name"]
        else:
            unit, family = f"isolate:{row['ID']}", f"Isolate ({row['Name']})"
        return Language(language_id, name, family, unit, family, row["Macroarea"], row["Glottocode"])

    def fusion_language(self, language_id: str, row_id: str) -> Language:
        """The language a fusion score belongs to; a dialect row stands for a language with no row of its own."""
        if language_id in self.languages:
            return self.languages[language_id]
        row = self.rows[row_id]
        return self.language_from_row(row, language_id, f"{row['Name']} (dialect row)")

    def answer(self, language_id: str, feature: str) -> Optional[str]:
        return self.answers.get(language_id, {}).get(feature)

    def any_of(self, language_id: str, features: list[str]) -> Optional[bool]:
        """Yes if any feature is 1, no if all are 0, unknown otherwise."""
        answers = [self.answer(language_id, feature) for feature in features]
        if "1" in answers:
            return True
        if all(answer == "0" for answer in answers):
            return False
        return None

    def binary(self, feature: str, yes_label: str, no_label: str) -> Axis:
        lookup = {"1": yes_label, "0": no_label}
        return Axis(feature, [yes_label, no_label], lambda language_id: lookup.get(self.answer(language_id, feature)))

    def any_axis(self, title: str, features: list[str], yes_label: str, no_label: str) -> Axis:
        def classify(language_id: str) -> Optional[str]:
            value = self.any_of(language_id, features)
            return None if value is None else (yes_label if value else no_label)
        return Axis(title, [yes_label, no_label], classify)

    def analytic_axis(self) -> Axis:
        labels = {True: "No bound TAM or person marking", False: "Bound TAM or person marking"}
        return Axis("Verb", list(labels.values()),
                    lambda language_id: (None if analytic_verb(self, language_id) is None
                                         else labels[analytic_verb(self, language_id)]))

    def trait_by_glottocode(self, features: list[str]) -> Callable[[Language], Optional[bool]]:
        """For a WALS language: any_of over the Grambank language with the same Glottocode, None if there is none."""
        return lambda language: (self.any_of(language.glottocode, features)
                                 if language.glottocode in self.languages else None)


def analytic_verb(g: "Grambank", language_id: str) -> Optional[bool]:
    """No bound TAM and no person indexing on the verb; False as soon as either is present."""
    tam, person = g.any_of(language_id, BOUND_TAM), g.any_of(language_id, PERSON_INDEXING)
    if tam or person:
        return False
    if tam is False and person is False:
        return True
    return None


def synthetic_verb(g: "Grambank", language_id: str) -> Optional[bool]:
    """Bound TAM and person indexing on the verb; False as soon as either is absent."""
    tam, person = g.any_of(language_id, BOUND_TAM), g.any_of(language_id, PERSON_INDEXING)
    if tam is False or person is False:
        return False
    if tam and person:
        return True
    return None


def case_both(g: "Grambank", language_id: str) -> Optional[bool]:
    """Case on core and on oblique nouns (GB070 and GB072)."""
    core, oblique = g.answer(language_id, "GB070"), g.answer(language_id, "GB072")
    if core == "0" or oblique == "0":
        return False
    if core == "1" and oblique == "1":
        return True
    return None


def fusion_scores(g: "Grambank") -> dict[str, FusionScore]:
    """Fusion score as published: make_wide.R (dialect reduction) and make_theo_score_fusion.R of grambank-analysed.

    Per language the row (language or dialect) with the fewest missing answers is kept, ties going to the smaller ID.
    A language is scored if at most 25% of its answers to all features are missing. The score is the mean over the
    answered features whose Boundness is 1 or 0.5, a 1 on a 0.5 feature counting 0.5; Boundness 0 features are left
    out.
    """
    parameter_ids = [row["ID"] for row in g.parameters]
    unknown = {row["Boundness"] for row in g.parameters} - {"", "0", "0.5", "1"}
    if unknown:
        raise ValueError(f"unexpected Boundness values {sorted(unknown)}")
    points = {row["ID"]: FUSION_POINTS[row["Boundness"]] for row in g.parameters if row["Boundness"] in FUSION_POINTS}
    missing = {row_id: sum(1 for p in parameter_ids if answers.get(p) not in STRICT_VALUES)
               for row_id, answers in g.answers.items()}
    kept: dict[str, str] = {}
    for row_id in sorted(g.answers, key=lambda r: (missing[r], r)):
        kept.setdefault(g.rows[row_id]["Language_level_ID"], row_id)
    scores = {}
    for language_id, row_id in kept.items():
        answered = [(feature, g.answers[row_id][feature]) for feature in points
                    if g.answers[row_id].get(feature) in STRICT_VALUES]
        if not answered:
            continue
        weighted = [points[feature] if value == "1" else Fraction(int(value)) for feature, value in answered]
        scores[language_id] = FusionScore(row_id, missing[row_id], len(answered), sum(weighted) / len(weighted),
                                          4 * missing[row_id] <= len(parameter_ids))
    return scores


def grambank_report(g: "Grambank", w: "Wals", fusion: dict[str, FusionScore], published: dict[str, str]) -> str:
    out = [GRAMBANK_INTRO.strip().format(languages=len(g.languages), dialects=g.dialects,
                                         dialect_only=len(g.dialect_only)), ""]
    out += ["## Features that bear on the WALS chapters", "", FEATURE_LEGEND.strip(), ""]
    out += feature_table(g)
    out += ["", "## Combined features", "", DERIVED_LEGEND.strip(), ""]
    out += derived_table(g)
    out += ["", "## Bound and free marking in one language", "", BOUND_FREE_LEGEND.strip()]
    for title, rows, cols in [
        ("Tense, aspect, mood: bound against free", g.any_axis("Bound TAM", BOUND_TAM, "Bound TAM", "No bound TAM"),
         g.any_axis("Free TAM", FREE_TAM, "Free TAM word", "No free TAM word")),
        ("Number on nouns: bound against free",
         g.any_axis("Bound number", BOUND_NUMBER, "Bound number", "No bound number"),
         g.any_axis("Free number", FREE_NUMBER, "Free number word", "No free number word")),
        ("Verbal prefixes (GB079) against verbal suffixes (GB080)", g.binary("GB079", "Prefixes", "No prefixes"),
         g.binary("GB080", "Suffixes", "No suffixes")),
    ]:
        out += ["", f"### {title}", ""] + cross_tables(g.languages, rows, cols, FAMILIES, list_cells=False)
    out += ["", "## Are the parameters independent? Grambank", "", GRAMBANK_INDEPENDENCE_LEGEND.strip()]
    tam = g.any_axis("Bound TAM", BOUND_TAM, "Bound TAM", "No bound TAM")
    person = g.any_axis("Person indexing", PERSON_INDEXING, "Person indexing", "No person indexing")
    case = g.any_axis("Case on nouns", NOUN_CASE, "Case on nouns", "No case on nouns")
    agreement = g.any_axis("Gender agreement", GENDER_AGREEMENT, "Gender agreement", "No gender agreement")
    analytic = g.analytic_axis()
    case_core_oblique = Axis("Case on core and oblique nouns", ["Core and oblique case", "Not both"],
                             lambda i: None if case_both(g, i) is None else
                             ("Core and oblique case" if case_both(g, i) else "Not both"))
    for title, rows, cols in [
        ("No bound TAM or person marking × case on nouns", analytic, case),
        ("No bound TAM or person marking × case on core and oblique nouns", analytic, case_core_oblique),
        ("No bound TAM or person marking × adnominal gender agreement", analytic, agreement),
        ("Bound TAM × case on nouns", tam, case),
        ("Bound TAM × adnominal gender agreement", tam, agreement),
        ("Case on nouns × adnominal gender agreement", case, agreement),
        ("Person indexing on the verb × case on nouns", person, case),
    ]:
        out += ["", f"### {title}", ""] + cross_tables(g.languages, rows, cols, FAMILIES, list_cells=False)
        out += ["", *association_lines(g.languages, rows, cols, FAMILIES), ""]
        out += binary_summary(g.languages, rows, (rows.categories[0], rows.categories[1]), cols, FAMILIES)
    out += ["", "## Analytic verb, case and gender agreement in Grambank", "", GRAMBANK_COMBINATION_LEGEND.strip(), ""]
    out += grambank_combination(g)
    out += ["", "## Fusion score (Skirgård et al. 2023)", "", FUSION_LEGEND.strip(), ""]
    out += fusion_section(g, w, fusion, published)
    out += ["", "## Grambank against WALS on the same languages", "", COMPARISON_LEGEND.strip(), ""]
    out += comparison_section(g, w)
    return "\n".join(out)


def feature_table(g: "Grambank") -> list[str]:
    rows = []
    for group, chapters, features in GRAMBANK_GROUPS:
        for feature in features:
            answers = {language_id: g.answer(language_id, feature) for language_id in g.languages}
            coded = [g.languages[language_id] for language_id, value in answers.items() if value in ("0", "1")]
            yes = sum(1 for language in coded if answers[language.id] == "1")
            majority, units, _, _ = unit_majority(coded, lambda language: answers[language.id] == "1")
            rows.append([group, chapters, feature, g.parameter_names[feature], f"{yes} / {len(coded)}",
                         pct(yes, len(coded)), pct(majority, units)])
    return table(["Group", "WALS chapters", "Feature", "Question", "Yes / answered", "Share", "Families, majority"],
                 rows)


def derived_table(g: "Grambank") -> list[str]:
    rows = []
    for label, features in DERIVED:
        values = {language_id: g.any_of(language_id, features) for language_id in g.languages}
        coded = [g.languages[language_id] for language_id, value in values.items() if value is not None]
        yes = sum(1 for language in coded if values[language.id])
        majority, units, _, _ = unit_majority(coded, lambda language: values[language.id])
        area_cells = []
        for area in MACROAREAS:
            in_area = [language for language in coded if language.macroarea == area]
            area_cells.append(pct(sum(1 for language in in_area if values[language.id]), len(in_area)))
        rows.append([label, ", ".join(features), f"{yes} / {len(coded)}", pct(yes, len(coded)),
                     f"{num(majority)} / {units}", pct(majority, units)] + area_cells)
    return table(["Combined feature", "Features", "Yes / coded", "Share", "Families, majority", "Share"]
                 + MACROAREAS, rows)


def grambank_combination(g: "Grambank") -> list[str]:
    def trait(label: str, classify: Callable[[str], Optional[bool]]) -> Trait:
        return Trait(label, lambda language: classify(language.id), lambda language: yes_no(classify(language.id)))

    analytic = trait("No bound TAM or person marking", lambda i: analytic_verb(g, i))
    case = trait("Case on core and oblique nouns", lambda i: case_both(g, i))
    agreement = trait("Adnominal gender agreement", lambda i: g.any_of(i, GENDER_AGREEMENT))
    synthetic = trait("Bound TAM and person marking", lambda i: synthetic_verb(g, i))
    no_case = trait("No case on nouns", lambda i: None if g.any_of(i, NOUN_CASE) is None else not g.any_of(i, NOUN_CASE))
    no_agreement = trait("No gender agreement",
                         lambda i: None if g.any_of(i, GENDER_AGREEMENT) is None else not g.any_of(i, GENDER_AGREEMENT))
    analytic_languages = [language for language in g.languages.values() if analytic_verb(g, language.id)]
    return [
        f"The {len(analytic_languages)} languages with no bound TAM or person marking, by family: "
        f"{family_listing(analytic_languages)}.",
        "",
        *combination_lines(g.languages, [analytic, case, agreement], FAMILIES),
        "",
        "### The opposite profile: bound TAM and person marking, no case, no gender agreement",
        "",
        *combination_lines(g.languages, [synthetic, no_case, no_agreement], FAMILIES),
    ]


def summary_line(values: list[Fraction]) -> list[str]:
    q1, median, q3 = (values[0],) * 3 if len(values) == 1 else statistics.quantiles(values, n=4, method="inclusive")
    return [str(len(values)), fmt_score(min(values)), fmt_score(q1), fmt_score(median), fmt_score(q3),
            fmt_score(max(values)), fmt_score(sum(values) / len(values))]


def fusion_section(g: "Grambank", w: "Wals", fusion: dict[str, FusionScore], published: dict[str, str]) -> list[str]:
    scored = {language_id: score for language_id, score in fusion.items() if score.scored}
    if set(scored) != set(published):
        raise ValueError(f"recomputed and published fusion scores cover different languages: "
                         f"{sorted(set(scored) ^ set(published))[:10]}")
    differences = [abs(float(scored[language_id].score) - float(published[language_id])) for language_id in published]
    identical = sum(1 for language_id in published if float(scored[language_id].score) == float(published[language_id]))
    if max(differences) > 1e-12:
        raise ValueError(f"recomputed fusion scores differ from the published ones by up to {max(differences)}")
    unexpected = sorted(set(scored) - set(g.languages) - set(g.dialect_only))
    if unexpected:
        raise ValueError(f"scored rows that are neither languages nor languages known by a dialect: {unexpected}")
    languages = {language_id: g.fusion_language(language_id, score.row_id) for language_id, score in scored.items()}
    by_dialect = sorted(language_id for language_id in scored if language_id not in g.languages)
    from_dialect = sum(1 for language_id, score in scored.items()
                       if language_id in g.languages and score.row_id != language_id)
    values = [scored[language_id].score for language_id in languages]

    out = [
        f"Check against the published file: {len(scored)} languages scored here, {len(published)} in "
        f"fusion_score.tsv, the same set. Largest difference {max(differences):.1e} (floating-point rounding); "
        f"{identical} values identical to the last digit.",
        "",
        f"Of the {len(scored)}, {len(by_dialect)} are languages Grambank has only as a dialect row (named here after "
        f"that row: {', '.join(languages[language_id].name for language_id in by_dialect)}), and {from_dialect} "
        f"languages take the answers of a dialect with fewer gaps than the language row.",
        "",
        "### Distribution",
        "",
        *table(["Languages", "Min", "Q1", "Median", "Q3", "Max", "Mean"], [summary_line(values)]),
        "",
    ]
    bins = Counter(min(int(value * 20), 19) for value in values)
    out += table(["Score", "Languages", "Share"],
                 [[f"{b / 20:.2f}-{(b + 1) / 20:.2f}", str(bins[b]), pct(bins[b], len(values))]
                  for b in range(0, max(bins) + 1)])
    out += ["", "Each bin includes its lower bound and excludes its upper bound.", "", "### By macroarea", ""]
    area_rows = []
    for area in MACROAREAS:
        members = [language for language in languages.values() if language.macroarea == area]
        family_medians = []
        for unit in sorted({language.unit for language in members}):
            family_medians.append(statistics.median([scored[language.id].score for language in members
                                                     if language.unit == unit]))
        area_rows.append([area] + summary_line([scored[language.id].score for language in members])
                         + [str(len(family_medians)), fmt_score(statistics.median(family_medians))])
    out += table(["Macroarea", "Languages", "Min", "Q1", "Median", "Q3", "Max", "Mean", "Families",
                  "Median of family medians"], area_rows)
    out += ["", "### Largest families (20 or more languages scored)", ""]
    by_family: dict[str, list[Language]] = defaultdict(list)
    for language in languages.values():
        by_family[language.family].append(language)
    family_rows = []
    for family, members in sorted(by_family.items(), key=lambda item: (-len(item[1]), item[0])):
        if len(members) >= 20:
            family_rows.append([family] + summary_line([scored[language.id].score for language in members]))
    out += table(["Family", "Languages", "Min", "Q1", "Median", "Q3", "Max", "Mean"], family_rows)
    ranked = sorted(languages.values(), key=lambda language: (-scored[language.id].score, language.name))
    lowest = sorted(languages.values(), key=lambda language: (scored[language.id].score, language.name))
    at_zero = sum(1 for value in values if value == 0)
    out += ["", "### Highest and lowest", ""]
    out += table(["Highest", "Family", "Macroarea", "Score"],
                 [[language.name, language.family, language.macroarea, fmt_score(scored[language.id].score)]
                  for language in ranked[:10]])
    out += [""] + table(["Lowest", "Family", "Macroarea", "Score"],
                        [[language.name, language.family, language.macroarea, fmt_score(scored[language.id].score)]
                         for language in lowest[:10]])
    out += ["", f"Languages with a score of exactly 0: {at_zero}.", "", "### Well-known languages", ""]
    out += well_known_grambank(g, fusion)
    out += ["", "### Fusion score against WALS chapters", "", FUSION_WALS_LEGEND.strip(), ""]
    out += fusion_against_wals(w, scored)
    return out


def well_known_grambank(g: "Grambank", fusion: dict[str, FusionScore]) -> list[str]:
    missing = [name for name, language_id in WELL_KNOWN_GRAMBANK if language_id not in g.languages]
    if missing:
        raise ValueError(f"well-known languages missing from Grambank: {missing}")
    total = len(g.parameters)
    rows = []
    for name, language_id in WELL_KNOWN_GRAMBANK:
        score = fusion[language_id]
        published = fmt_score(score.score) if score.scored else "not scored"
        unfiltered = "" if score.scored else f"{fmt_score(score.score)} (unofficial, same formula)"
        rows.append([
            name, g.languages[language_id].family, published, unfiltered, str(score.features),
            f"{score.missing} ({pct(score.missing, total)})",
            yes_no(g.any_of(language_id, BOUND_TAM)), yes_no(g.any_of(language_id, FREE_TAM)),
            yes_no(g.any_of(language_id, PERSON_INDEXING)), yes_no(case_both(g, language_id)),
            yes_no(g.any_of(language_id, NOUN_CASE)), yes_no(g.any_of(language_id, GENDER_AGREEMENT)),
        ])
    return [WELL_KNOWN_GRAMBANK_LEGEND.strip().format(total=total), ""] + table(
        ["Language", "Family", "Fusion", "Without the 25% cut-off", "Fusion features answered",
         f"Answers missing of {total}", "Bound TAM", "Free TAM word", "Person indexing", "Case core and oblique",
         "Case core or oblique", "Gender agreement"],
        rows,
    )


def fusion_against_wals(w: "Wals", scored: dict[str, FusionScore]) -> list[str]:
    matched = [language for language in w.languages.values() if language.glottocode in scored]
    out = []
    for chapter, groups in [("20A", FUSION_3), ("21A", CASE_EXPONENCE_3), ("21B", TAM_EXPONENCE_3),
                            ("22A", None), ("26A", AFFIXING_4)]:
        axis = w.axis(chapter) if groups is None else w.grouped(chapter, groups)
        rows = []
        for category in axis.categories:
            members = [language for language in matched if axis.classify(language.id) == category]
            if members:
                rows.append([category] + summary_line([scored[language.glottocode].score for language in members]))
        out += [f"{chapter} {w.parameter_names[chapter]}:", ""]
        out += table(["Value", "Languages", "Min", "Q1", "Median", "Q3", "Max", "Mean"], rows) + [""]
    coded = [language for language in matched if language.id in w.values["22A"]]
    weights = unit_weights(coded)
    rho_languages = weighted_spearman([(w.values["22A"][language.id], scored[language.glottocode].score, 1.0)
                                       for language in coded])
    rho_genera = weighted_spearman([(w.values["22A"][language.id], scored[language.glottocode].score,
                                     weights[language.id]) for language in coded])
    genera = len({language.unit for language in coded})
    out += [
        f"Spearman's rho, 22A code against fusion score: {fmt_r(rho_languages)} by language (n = {len(coded)}, "
        f"{fmt_p(normal_p(rho_languages, len(coded)))}); {fmt_r(rho_genera)} with each genus weighted to 1 "
        f"(n = {genera} genera, {fmt_p(normal_p(rho_genera, genera))}).",
    ]
    return out


def comparison_section(g: "Grambank", w: "Wals") -> list[str]:
    case = g.trait_by_glottocode(NOUN_CASE)
    agreement = g.trait_by_glottocode(GENDER_AGREEMENT)
    out = []
    for title, wals_classify, grambank_classify in [
        ("WALS 49A case (2 or more cases) against Grambank case on nouns (GB070 or GB072)",
         lambda language: (None if w.values["49A"].get(language.id) in (None, 9)
                           else w.values["49A"][language.id] != 1), case),
        ("WALS 30A gender against Grambank adnominal gender agreement",
         lambda language: (None if language.id not in w.values["30A"] else w.values["30A"][language.id] != 1),
         agreement),
        ("WALS 22A analytic verb (0-3 categories) against Grambank 'no bound TAM or person marking'",
         lambda language: (None if language.id not in w.values["22A"]
                           else w.values["22A"][language.id] in ANALYTIC_VERB),
         lambda language: analytic_verb(g, language.glottocode) if language.glottocode in g.languages else None),
    ]:
        pairs = [(language, wals_classify(language), grambank_classify(language)) for language in w.languages.values()]
        pairs = [(language, a, b) for language, a, b in pairs if a is not None and b is not None]
        cells = Counter((a, b) for _, a, b in pairs)
        agree = cells[(True, True)] + cells[(False, False)]
        rows = [[f"WALS {yes_no(a)}"] + [str(cells[(a, b)]) for b in (True, False)] for a in (True, False)]
        out += [f"### {title}", ""] + table(["WALS \\ Grambank", "Grambank yes", "Grambank no"], rows)
        out += ["", f"Languages in both: {len(pairs)}; agreement {agree} ({pct(agree, len(pairs))})."]
        for a, b in [(True, False), (False, True)]:
            names = sorted(language.name for language, x, y in pairs if (x, y) == (a, b))
            out += [f"WALS {yes_no(a)}, Grambank {yes_no(b)}: {', '.join(names) if names else 'none'}."]
        out += [""]
    return out[:-1]


GRAMBANK_INTRO = """
# Morphological parameters in Grambank: counts and the fusion score

Generated by `morphology_counts.py` from Grambank v1.0.3 (Skirgård et al. 2023; CC BY 4.0),
https://github.com/grambank/grambank/tree/v1.0.3, with WALS CLDF v2020.6 for the comparisons. Do not edit by hand;
rerun the script.

- {languages} languages. The {dialects} dialects ({dialect_only} of them the only row for their language) and the 4
  proto-language rows are left out of the counts; the fusion score uses dialects as published (see there).
- Every feature used here is a yes/no question; "?" means the coders could not decide. Shares are of languages
  answered yes or no.
- Grambank has no genera. The genealogical control is the Glottolog family (each isolate its own family), much
  coarser than a WALS genus.
- Macroareas are Glottolog's, the same six names as in WALS (West Greenlandic is North America here, Eurasia in WALS).
"""

FEATURE_LEGEND = """
Grambank asks yes/no questions; none of them measures exponence (cumulation) or counts categories per verb, so WALS
21A, 21B and 22A have no direct Grambank counterpart. Skirgård et al. (2023, Materials and Methods) say so for
exponence: "The nature of the questions in the Grambank questionnaire prevents us from exploring other typological
concepts like Bickel and Nichols' 'exponence'". "Families, majority" puts each family in the answer most of its
languages give, half and half on a tie.
"""

DERIVED_LEGEND = """
A combined feature is yes if any of its features is 1 and no if all are 0; a language with a "?" and no 1 is left
out.
"""

BOUND_FREE_LEGEND = """
Bound and free marking are separate questions in Grambank, so one language can have both. The cells show how often
it does: an analytic and a synthetic way to mark the same category side by side.
"""

GRAMBANK_INDEPENDENCE_LEGEND = """
Large-sample versions of the WALS crosses with the combined features. Fisher p and the family majority test as in
the WALS file; the family is the control unit.
"""

GRAMBANK_COMBINATION_LEGEND = """
Grambank has no count of cases and no count of verbal categories, so this is a proxy for the WALS question:
"analytic verb" = no bound TAM (GB082, GB083, GB084, GB086, GB312 all 0) and no person indexing on the verb
(GB089-GB094 all 0); "case" = case on core and on oblique nouns (GB070 and GB072 both 1), which says nothing about
how many cases; "gender agreement" = any of GB170, GB171, GB172, GB198. The opposite profile: bound TAM and person
indexing both present; no case on nouns (GB070 and GB072 both 0); no gender agreement (all four 0).
"""

FUSION_LEGEND = """
Definition, from Skirgård et al. 2023 (Science Advances 9: eadg6175, CC BY 4.0), Materials and Methods: fusion is
the "degree to which a language encodes meanings and functions with bound morphology as opposed to phonologically
free-standing markers". Each Grambank feature carries a fusion value in the Boundness column of parameters.csv: 1
(the feature asks about bound marking: 55 features), 0.5 ("consistent with the typological pattern of expressing
information through phonologically bound morphs but which do not necessarily indicate that grammatical information is
expressed by phonologically fused elements": 6 features, GB047, GB048, GB049, GB071, GB073, GB146) or 0 (free
marking: 16 features). The score is computed by R_grambank/make_theo_score_fusion.R of grambank-analysed (Zenodo
10.5281/zenodo.7740822, v1.0, CC BY 4.0): Boundness 0 features are dropped (the line that would reverse them is
commented out), a 1 on a 0.5 feature counts 0.5, and the score is the mean over the answered features, so a
language with every feature at 1 scores (55 + 3) / 61 = 0.95, not 1. Languages with more than 25% of all 195
answers missing are not scored; dialects are reduced first to the row with the fewest missing answers
(make_wide.R). The published scores were computed on Grambank v1.0; values.csv, languages.csv and parameters.csv are
byte-identical in v1.0.3, so the recomputation here reproduces them.

Shcherbakova et al. 2023 (Science Advances 9: eadf7704, CC BY-NC) use a different fusion metric: their own feature
list (derivation features GB047-GB049, GB146 and pronoun case GB071, GB073 excluded), 1291 languages; they give
Turkish 0.44 and Tariana 0.7 on it. Its values are not recomputed here.
"""

WELL_KNOWN_GRAMBANK_LEGEND = """
"not scored" = more than 25% of the {total} answers missing, so the language is not in the published set. The
"Without the 25% cut-off" column applies the same formula anyway; it is not a published value.
"""

FUSION_WALS_LEGEND = """
WALS languages matched to scored Grambank languages by Glottocode (two WALS languages can share one Grambank
language).
"""

COMPARISON_LEGEND = """
WALS languages matched by Glottocode; a WALS language whose Glottocode has no Grambank language, or with no answer,
is left out.
"""


# ---------------------------------------------------------------- main


def main(argv: list[str]) -> None:
    if len(argv) != 6:
        sys.exit(__doc__)
    wals_dir, grambank_dir, fusion_path, wals_out, grambank_out = (Path(arg) for arg in argv[1:])
    w = Wals(wals_dir)
    g = Grambank(grambank_dir)
    published = {row["Language_ID"]: row["mean_morph"] for row in read_csv(fusion_path, delimiter="\t")}
    fusion = fusion_scores(g)
    wals_out.write_text(wals_report(w, g) + "\n", encoding="utf-8")
    grambank_out.write_text(grambank_report(g, w, fusion, published) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv)
