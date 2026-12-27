#!/usr/bin/env python3
"""Count grammatical case in WALS, Grambank and Universal Dependencies treebanks.

Usage:
    python3 -I case_counts.py <data-dir> <out_md>

<data-dir> is the directory fetch.sh fills (it pins every file and checks its SHA-256):
    wals/{values,codes,languages,parameters}.csv      WALS Online CLDF v2020.6
    grambank/{values,codes,languages,parameters}.csv  Grambank v1.0.3
    ud/*.conllu                                       Universal Dependencies 2.19, the treebanks in UD_TREEBANKS
Standard library only, no random numbers. A rerun on the same inputs writes the same file byte for byte.

Genealogical control:
    WALS       each genus, and separately each family, counts once, for the value most of its languages have;
               tied values share the vote. Creoles, pidgins and sign languages, which WALS files under one
               pseudo-genus and the pseudo-family "other", count one unit per language.
    Grambank   each Glottolog family counts once in the same way; every isolate is its own family.
"""
import csv
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional

MACROAREAS = ["Africa", "Eurasia", "Papunesia", "Australia", "North America", "South America"]
UNGROUPED_GENERA = {"genus-creolesandpidgins", "genus-signlanguages"}
INDO_EUROPEAN = "Indo-European"

WALS_CHAPTERS = ["21A", "28A", "49A", "50A", "51A", "52A", "81A", "85A", "98A", "99A", "117A", "121A"]

# A WALS or Grambank family with at least this many coded languages gets its own row.
LARGE_FAMILY_WALS = 5
LARGE_FAMILY_GRAMBANK = 25

# Languages readers are likely to know, as WALS names them.
WALS_WELL_KNOWN = [
    "English", "German", "Icelandic", "Swedish", "French", "Spanish", "Italian", "Romanian", "Irish", "Welsh",
    "Russian", "Polish", "Lithuanian", "Greek (Modern)", "Armenian (Eastern)", "Persian", "Finnish", "Estonian",
    "Hungarian", "Saami (Northern)", "Turkish", "Khalkha", "Evenki", "Japanese", "Korean", "Mandarin", "Basque",
    "Georgian", "Lezgian", "Ingush", "Malayalam", "Kannada", "Arabic (Egyptian)", "Hebrew (Modern)", "Swahili",
    "Hausa", "Tagalog", "Indonesian", "Maori", "Navajo", "Quechua (Imbabura)", "Dyirbal", "Kayardild",
    "Martuthunira",
]

# Languages readers are likely to know, as Grambank names them. German, Spanish and Romanian are not in Grambank 1.0.3.
GRAMBANK_WELL_KNOWN = [
    "English", "Dutch", "Icelandic", "Swedish", "Old English (ca. 450-1100)", "Latin", "French", "Italian",
    "Portuguese", "Catalan", "Russian", "Polish", "Czech", "Lithuanian", "Ancient Greek", "Modern Greek",
    "Macedonian", "Eastern Armenian", "Western Farsi", "Hindi", "Irish", "Welsh", "Finnish", "Hungarian", "Turkish",
    "Japanese", "Korean", "Mandarin Chinese", "Basque", "Georgian", "Standard Arabic", "Modern Hebrew", "Swahili",
    "Tagalog", "Indonesian", "Navajo",
]

# (group, Grambank feature) for every Grambank feature that asks about case or about what case competes with.
GRAMBANK_CASE_FEATURES = [
    ("Case on nouns and pronouns", "GB070"),
    ("Case on nouns and pronouns", "GB071"),
    ("Case on nouns and pronouns", "GB072"),
    ("Case on nouns and pronouns", "GB073"),
    ("Adpositions", "GB074"),
    ("Adpositions", "GB075"),
    ("Alignment of flagging (case or adposition) of S, A and P", "GB408"),
    ("Alignment of flagging (case or adposition) of S, A and P", "GB409"),
    ("Alignment of flagging (case or adposition) of S, A and P", "GB410"),
    ("Splits in marking core arguments (flagging or indexing)", "GB095"),
    ("Splits in marking core arguments (flagging or indexing)", "GB096"),
    ("Splits in marking core arguments (flagging or indexing)", "GB098"),
    ("Functions a case or adposition can carry", "GB105"),
    ("Functions a case or adposition can carry", "GB252"),
    ("Functions a case or adposition can carry", "GB253"),
    ("Functions a case or adposition can carry", "GB256"),
    ("Functions a case or adposition can carry", "GB027"),
]
NOUN_CASE = ["GB070", "GB072"]
PRONOUN_CASE = ["GB071", "GB073"]
ADPOSITIONS = ["GB074", "GB075"]

# (language, UD repository, file prefix, splits present, WALS language ID or None, genres as the README lists them).
UD_RELEASE = "2.19"
ALL_SPLITS = ("train", "dev", "test")
UD_TREEBANKS = [
    ("Finnish", "UD_Finnish-TDT", "fi_tdt", ALL_SPLITS, "fin", "news wiki blog legal fiction grammar-examples"),
    ("North Saami", "UD_North_Sami-Giella", "sme_giella", ("train", "test"), "sno", "nonfiction news"),
    ("Turkish", "UD_Turkish-BOUN", "tr_boun", ALL_SPLITS, "tur", "nonfiction news"),
    ("Georgian", "UD_Georgian-GLC", "ka_glc", ALL_SPLITS, "geo", "fiction nonfiction"),
    ("Armenian (Eastern)", "UD_Armenian-ArmTDP", "hy_armtdp", ALL_SPLITS, "arm",
     "academic blog fiction government grammar-examples legal medical news nonfiction reviews social"),
    ("Sanskrit (Vedic)", "UD_Sanskrit-Vedic", "sa_vedic", ALL_SPLITS, None, "nonfiction"),
    ("Latin (Seneca, Tacitus)", "UD_Latin-CIRCSE", "la_circse", ALL_SPLITS, None, "fiction poetry"),
    ("Latin (charters, 774-897)", "UD_Latin-LLCT", "la_llct", ALL_SPLITS, None, "legal"),
    ("Lithuanian", "UD_Lithuanian-ALKSNIS", "lt_alksnis", ALL_SPLITS, "lit", "news nonfiction legal fiction"),
    ("Russian", "UD_Russian-GSD", "ru_gsd", ALL_SPLITS, "rus", "wiki"),
    ("Croatian", "UD_Croatian-SET", "hr_set", ALL_SPLITS, "scr", "news web wiki"),
    ("Icelandic", "UD_Icelandic-Modern", "is_modern", ALL_SPLITS, "ice", "nonfiction news"),
    ("German", "UD_German-GSD", "de_gsd", ALL_SPLITS, "ger", "news reviews wiki"),
    ("Romanian", "UD_Romanian-RRT", "ro_rrt", ALL_SPLITS, "rom",
     "wiki legal news fiction medical nonfiction academic"),
]
# Case values of the UD feature inventory (https://universaldependencies.org/u/feat/Case.html).
UD_CASE_NAMES = {
    "Abs": "absolutive", "Acc": "accusative", "Erg": "ergative", "Nom": "nominative", "Abe": "abessive",
    "Ben": "benefactive", "Cau": "causative", "Cmp": "comparative", "Cns": "considerative", "Com": "comitative",
    "Dat": "dative", "Dis": "distributive", "Equ": "equative", "Gen": "genitive", "Ins": "instrumental",
    "Par": "partitive", "Tem": "temporal", "Tra": "translative", "Voc": "vocative", "Abl": "ablative",
    "Add": "additive", "Ade": "adessive", "All": "allative", "Del": "delative", "Ela": "elative", "Ess": "essive",
    "Ill": "illative", "Ine": "inessive", "Lat": "lative", "Loc": "locative", "Per": "perlative",
    "Sbe": "subelative", "Sbl": "sublative", "Spl": "superlative", "Sub": "subessive", "Sup": "superessive",
    "Ter": "terminative",
}
UD_COVERAGE = (0.8, 0.9)
# Names a treebank's documentation gives to a value where the general UD name would mislead.
UD_NAME_OVERRIDES = {
    "UD_Finnish-TDT": {"Ins": "instructive"},
    "UD_Georgian-GLC": {"Ess": "adverbial"},
    "UD_Armenian-ArmTDP": {"Dat": "dative (the genitive-dative form)"},
}
# Named groups of case values summed under a treebank's table.
UD_GROUPS = {
    "UD_Finnish-TDT": [
        ("Grammatical cases (nominative, genitive, partitive, accusative)", {"Nom", "Gen", "Par", "Acc"}),
        ("Six local cases (inessive, elative, illative, adessive, ablative, allative)",
         {"Ine", "Ela", "Ill", "Ade", "Abl", "All"}),
        ("Essive and translative", {"Ess", "Tra"}),
        ("Instructive, comitative and abessive", {"Ins", "Com", "Abe"}),
    ],
}

INTRO = """\
# Grammatical case in WALS, Grambank and Universal Dependencies: counts

Generated by `case_counts.py` from WALS Online CLDF v2020.6 (Dryer and Haspelmath, eds.; CC BY 4.0), Grambank
v1.0.3 (Skirgård et al. 2023; CC BY 4.0) and Universal Dependencies {ud} (treebank licences in §6). Do not edit by
hand; rerun the script.

- A language counts for a WALS chapter or a Grambank feature when it is coded for it. Every WALS chapter has its own
  sample, so a cross-table covers only the languages coded for both chapters.
- WALS genealogical control: "genera" and "families" count each genus or family once, for the value most of its
  languages have; tied values share the vote. Creoles, pidgins and sign languages count one unit per language.
  Grambank: each Glottolog family counts once in the same way, every isolate its own family.
- Macroareas are those of each dataset (WALS and Glottolog use the same six names).
- Shares are whole percents, with one decimal below 1% and above 99%. Vote counts keep one decimal.
"""


# ---------------------------------------------------------------- model and formatting


@dataclass(frozen=True)
class Language:
    id: str
    name: str
    family: str
    genus: str
    macroarea: str
    glottocode: str
    genus_unit: str
    family_unit: str


@dataclass
class Axis:
    title: str
    categories: list[str]
    classify: Callable[[str], Optional[str]]


def read_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def pct(part: float, whole: float) -> str:
    """Whole percent, with one decimal near 0% and 100% so that a share never rounds to 0% or 100%."""
    if whole == 0:
        return "n/a"
    share = 100 * part / whole
    if 0 < share < 0.1:
        return "<0.1%"
    if 99.9 < share < 100:
        return ">99.9%"
    if 0 < share < 1 or 99 < share < 100:
        return f"{share:.1f}%"
    return f"{share:.0f}%"


def num(value: float) -> str:
    return f"{round(value, 1):g}"


def table(header: list[str], rows: list[list[str]]) -> list[str]:
    lines = ["| " + " | ".join(header) + " |", "|" + " --- |" * len(header)]
    return lines + ["| " + " | ".join(row) + " |" for row in rows]


def plurality(languages: list[Language], classify: Callable[[str], Optional[str]],
              unit_of: Callable[[Language], str]) -> Counter:
    """Each unit counts once, for the value most of its languages have; tied values share the unit."""
    per_unit: dict[str, Counter] = defaultdict(Counter)
    for language in languages:
        value = classify(language.id)
        if value is not None:
            per_unit[unit_of(language)][value] += 1
    votes: Counter = Counter()
    for counts in per_unit.values():
        top = max(counts.values())
        winners = [value for value, count in counts.items() if count == top]
        for value in winners:
            votes[value] += 1 / len(winners)
    return votes


def genus_of(language: Language) -> str:
    return language.genus_unit


def family_of(language: Language) -> str:
    return language.family_unit


def coded(languages: list[Language], axis: Axis) -> list[Language]:
    return [language for language in languages if axis.classify(language.id) is not None]


def unit_count(languages: list[Language], unit_of: Callable[[Language], str]) -> int:
    return len({unit_of(language) for language in languages})


def name_list(languages: list[Language]) -> str:
    return ", ".join(sorted(language.name for language in languages))


def by_family_listing(languages: list[Language]) -> str:
    """'Family (n): names; ...', families ordered by size, then name."""
    groups: dict[str, list[Language]] = defaultdict(list)
    for language in languages:
        groups[language.family].append(language)
    ordered = sorted(groups.items(), key=lambda item: (-len(item[1]), item[0]))
    return "; ".join(f"{family} ({len(members)}): {name_list(members)}" for family, members in ordered)


# ---------------------------------------------------------------- generic sections


def distribution(languages: list[Language], axis: Axis, units: list[tuple[str, Callable[[Language], str]]],
                 extra: Optional[tuple[str, Callable[[Language], bool]]] = None) -> list[str]:
    """Value counts by language and by plurality vote of each unit; `extra` adds a column for a subset."""
    sample = coded(languages, axis)
    counts = Counter(axis.classify(language.id) for language in sample)
    votes = [(label, plurality(sample, axis.classify, unit_of), unit_count(sample, unit_of))
             for label, unit_of in units]
    header = ["Value", "Languages", "Share"]
    for label, _, _ in votes:
        header += [label.capitalize(), "Share"]
    subset: list[Language] = []
    if extra:
        subset = [language for language in sample if extra[1](language)]
        header += [extra[0], "Share"]
    sizes = ", ".join(f"{total} {label}" for label, _, total in votes)
    out = [f"Coded: {len(sample)} languages, {sizes}.", ""]
    rows = []
    for value in axis.categories:
        row = [value, str(counts[value]), pct(counts[value], len(sample))]
        for _, vote, total in votes:
            row += [num(vote[value]), pct(vote[value], total)]
        if extra:
            in_subset = sum(1 for language in subset if axis.classify(language.id) == value)
            row += [str(in_subset), pct(in_subset, len(subset))]
        rows.append(row)
    return out + table(header, rows)


def macroarea_table(languages: list[Language], axis: Axis, unit_label: str,
                    unit_of: Callable[[Language], str]) -> list[str]:
    sample = coded(languages, axis)
    rows = []
    for area in MACROAREAS:
        in_area = [language for language in sample if language.macroarea == area]
        votes = plurality(in_area, axis.classify, unit_of)
        units = unit_count(in_area, unit_of)
        cells = []
        for value in axis.categories:
            count = sum(1 for language in in_area if axis.classify(language.id) == value)
            cells.append(f"{count} ({pct(count, len(in_area))}; {pct(votes[value], units)})")
        rows.append([area, f"{len(in_area)} / {units}"] + cells)
    note = (f"Cells: languages (share of the macroarea's languages; share of its {unit_label} by plurality). "
            f"Second column: languages / {unit_label}.")
    return [note, ""] + table(["Macroarea", f"Languages / {unit_label}"] + axis.categories, rows)


def family_rows(languages: list[Language], axis: Axis, minimum: int) -> list[str]:
    sample = coded(languages, axis)
    groups: dict[str, list[Language]] = defaultdict(list)
    for language in sample:
        groups[language.family].append(language)
    large = sorted((family for family, members in groups.items() if len(members) >= minimum),
                   key=lambda family: (-len(groups[family]), family))
    rows = []
    for family in large:
        members = groups[family]
        cells = []
        for value in axis.categories:
            count = sum(1 for language in members if axis.classify(language.id) == value)
            cells.append(f"{count} ({pct(count, len(members))})")
        rows.append([family, str(len(members))] + cells)
    rest = [language for family, members in groups.items() if family not in large for language in members]
    cells = []
    for value in axis.categories:
        count = sum(1 for language in rest if axis.classify(language.id) == value)
        cells.append(f"{count} ({pct(count, len(rest))})")
    rows.append([f"All other families ({len(groups) - len(large)})", str(len(rest))] + cells)
    return table(["Family", "Languages"] + axis.categories, rows)


def cross(languages: list[Language], rows: Axis, cols: Axis, unit_label: str,
          unit_of: Callable[[Language], str]) -> list[str]:
    """Languages per cell with row shares, then the same with each unit voting once within each row."""
    sample = [language for language in languages
              if rows.classify(language.id) is not None and cols.classify(language.id) is not None]
    out = [f"Languages coded for both: {len(sample)} ({unit_count(sample, unit_of)} {unit_label}). "
           "Cells: languages (share of the row).", ""]
    body = []
    for row in rows.categories:
        members = [language for language in sample if rows.classify(language.id) == row]
        cells = []
        for col in cols.categories:
            count = sum(1 for language in members if cols.classify(language.id) == col)
            cells.append(f"{count} ({pct(count, len(members))})")
        body.append([row] + cells + [str(len(members))])
    out += table([f"{rows.title} \\ {cols.title}"] + cols.categories + ["All"], body)
    out += ["", f"The same by {unit_label}: within each row, each unit counts once for its plurality value.", ""]
    body = []
    for row in rows.categories:
        members = [language for language in sample if rows.classify(language.id) == row]
        votes = plurality(members, cols.classify, unit_of)
        units = unit_count(members, unit_of)
        body.append([row] + [f"{num(votes[col])} ({pct(votes[col], units)})" for col in cols.categories]
                    + [str(units)])
    out += table([f"{rows.title} \\ {cols.title}"] + cols.categories + ["All"], body)
    return out


# ---------------------------------------------------------------- WALS


class Wals:
    def __init__(self, directory: Path):
        self.languages: dict[str, Language] = {}
        for row in read_csv(directory / "languages.csv"):
            if not row["Genus"]:
                continue  # rows for genera and families
            if row["Macroarea"] not in MACROAREAS:
                raise ValueError(f"unknown macroarea {row['Macroarea']!r} for {row['ID']}")
            ungrouped = row["Parent_ID"] in UNGROUPED_GENERA
            self.languages[row["ID"]] = Language(
                id=row["ID"], name=row["Name"], family=row["Family"], genus=row["Genus"],
                macroarea=row["Macroarea"], glottocode=row["Glottocode"],
                genus_unit=f"language:{row['ID']}" if ungrouped else row["Parent_ID"],
                family_unit=f"language:{row['ID']}" if ungrouped else f"family:{row['Family']}",
            )
        self.by_name = {language.name: language for language in self.languages.values()}
        self.values: dict[str, dict[str, int]] = defaultdict(dict)
        for row in read_csv(directory / "values.csv"):
            if row["Language_ID"] not in self.languages:
                raise ValueError(f"value for unknown language {row['Language_ID']}")
            self.values[row["Parameter_ID"]][row["Language_ID"]] = int(row["Value"])
        self.code_names = {(row["Parameter_ID"], int(row["Number"])): row["Name"]
                           for row in read_csv(directory / "codes.csv")}
        parameters = {row["ID"]: row["Name"] for row in read_csv(directory / "parameters.csv")}
        missing = [chapter for chapter in WALS_CHAPTERS if chapter not in parameters]
        if missing:
            raise ValueError(f"chapters missing from parameters.csv: {missing}")
        self.parameter_names = parameters
        for chapter in WALS_CHAPTERS:
            unknown = {value for value in self.values[chapter].values() if (chapter, value) not in self.code_names}
            if unknown:
                raise ValueError(f"{chapter}: values without a code name: {sorted(unknown)}")

    def all(self) -> list[Language]:
        return sorted(self.languages.values(), key=lambda language: language.id)

    def named(self, name: str) -> Language:
        if name not in self.by_name:
            raise ValueError(f"no WALS language named {name!r}")
        return self.by_name[name]

    def label(self, chapter: str, language_id: str) -> str:
        value = self.values[chapter].get(language_id)
        return "" if value is None else self.code_names[(chapter, value)]

    def axis(self, chapter: str) -> Axis:
        numbers = sorted(number for (param, number) in self.code_names if param == chapter)
        return self.grouped(chapter, chapter, [(self.code_names[(chapter, n)], {n}) for n in numbers])

    def grouped(self, chapter: str, title: str, groups: list[tuple[str, set]]) -> Axis:
        """Axis over coded values; every value that occurs must belong to exactly one group."""
        lookup: dict[int, str] = {}
        for label, members in groups:
            for value in members:
                if value in lookup:
                    raise ValueError(f"{chapter}: value {value} in two groups")
                lookup[value] = label
        unknown = set(self.values[chapter].values()) - set(lookup)
        if unknown:
            raise ValueError(f"{chapter}: values {sorted(unknown)} missing from groups")
        values = self.values[chapter]
        return Axis(title, [label for label, _ in groups], lambda language_id: lookup.get(values.get(language_id)))


def cases_grouped(w: Wals) -> Axis:
    return w.grouped("49A", "Cases (49A)", [
        ("No case", {1}), ("2-5 cases", {2, 3, 4, 5}), ("6 or more cases", {6, 7, 8}), ("Borderline only", {9}),
    ])


def wals_section(w: Wals) -> list[str]:
    languages = w.all()
    units = [("genera", genus_of), ("families", family_of)]
    out = ["## 2. WALS 49A Number of Cases (Iggesen)", ""]
    out += ["### 2.1 Distribution", ""]
    out += ["Iggesen counts the productive cases of full nouns; clitic case markers count when bound to the noun. "
            "The last two columns leave out the Indo-European languages.", ""]
    axis49 = w.axis("49A")
    out += distribution(languages, axis49, units,
                        extra=("Without Indo-European", lambda language: language.family != INDO_EUROPEAN))
    sample = coded(languages, axis49)
    indo_european = [language for language in sample if language.family == INDO_EUROPEAN]
    out += ["", f"Indo-European languages in the sample: {len(indo_european)} of {len(sample)} "
                f"({pct(len(indo_european), len(sample))}), in "
                f"{unit_count(indo_european, genus_of)} genera; one family of "
                f"{unit_count(sample, family_of)}.", ""]

    out += ["### 2.2 Thresholds", ""]
    thresholds = [("Any case (2 or more)", {2, 3, 4, 5, 6, 7, 8}), ("6 or more cases", {6, 7, 8}),
                  ("8 or more cases", {7, 8}), ("10 or more cases", {8}),
                  ("Any case or borderline case", {2, 3, 4, 5, 6, 7, 8, 9})]
    rows = []
    for label, codes in thresholds:
        def classify(language_id: str, codes=codes) -> Optional[str]:
            value = w.values["49A"].get(language_id)
            return None if value is None else ("yes" if value in codes else "no")
        yes = sum(1 for language in sample if classify(language.id) == "yes")
        cells = [label, f"{yes} ({pct(yes, len(sample))})"]
        for _, unit_of in units:
            votes = plurality(sample, classify, unit_of)
            cells.append(f"{num(votes['yes'])} ({pct(votes['yes'], unit_count(sample, unit_of))})")
        not_ie = [language for language in sample if language.family != INDO_EUROPEAN]
        yes_not_ie = sum(1 for language in not_ie if classify(language.id) == "yes")
        cells.append(f"{yes_not_ie} ({pct(yes_not_ie, len(not_ie))})")
        rows.append(cells)
    out += table(["Threshold", "Languages", "Genera, plurality", "Families, plurality", "Without Indo-European"],
                 rows)
    out += ["", "Here each genus or family votes yes or no, so a vote can differ from the sum of the values in 2.1."]

    grouped49 = cases_grouped(w)
    out += ["", "### 2.3 By macroarea", ""]
    out += macroarea_table(languages, grouped49, "families", family_of)
    out += ["", "### 2.4 By family", "",
            f"Families with {LARGE_FAMILY_WALS} or more languages in the 49A sample.", ""]
    out += family_rows(languages, grouped49, LARGE_FAMILY_WALS)

    out += ["", "### 2.5 Languages with many cases", ""]
    for code in (8, 7):
        members = [language for language in sample if w.values["49A"][language.id] == code]
        out += [f"{w.code_names[('49A', code)]}: {len(members)} languages, {unit_count(members, genus_of)} genera, "
                f"{unit_count(members, family_of)} families.", ""]
        rows = [[language.name, language.genus, language.family, language.macroarea]
                for language in sorted(members, key=lambda language: (language.macroarea, language.family,
                                                                       language.name))]
        out += table(["Language", "Genus", "Family", "Macroarea"], rows) + [""]
    members = [language for language in sample if w.values["49A"][language.id] == 6]
    out += [f"6-7 cases: {len(members)} languages. {by_family_listing(members)}.", ""]
    for code in (2, 3, 4, 5):
        members = [language for language in sample if w.values["49A"][language.id] == code]
        out += [f"{w.code_names[('49A', code)]}: {len(members)} languages. {by_family_listing(members)}.", ""]
    members = [language for language in sample if w.values["49A"][language.id] == 9]
    out += [f"Exclusively borderline case-marking: {len(members)} languages. {by_family_listing(members)}.", ""]
    return out


def other_wals_section(w: Wals) -> list[str]:
    languages = w.all()
    units = [("genera", genus_of), ("families", family_of)]
    out = ["## 3. Other WALS chapters on case", ""]
    chapters = [
        ("50A", "Iggesen. Same 261 languages as 49A; asymmetry = some class of nominals (most often personal "
                "pronouns) has more or fewer cases than nouns."),
        ("28A", "Baerman and Brown. Syncretism in the case forms of nouns, pronouns and adjectives; 'no case' "
                "includes paradigms of at most two forms."),
        ("21A", "Bickel and Nichols. Whether the case marker also expresses another category."),
        ("51A", "Dryer. Position of case affixes and adpositional clitics on nouns."),
        ("52A", "Stolz, Stroh and Urdze. Whether 'with' of company and 'with' of instrument have one marker "
                "(case or adposition)."),
        ("121A", "Stassen. 'Locational' = the standard of comparison takes a locative, ablative or allative "
                 "marker (case or adposition)."),
        ("117A", "Stassen. 'Locational' and 'Genitive' possessives mark the possessor with a case or adposition."),
    ]
    for number, (chapter, note) in enumerate(chapters, start=1):
        out += [f"### 3.{number} {chapter} {w.parameter_names[chapter]}", "", note, ""]
        out += distribution(languages, w.axis(chapter), units,
                            extra=("Without Indo-European", lambda language: language.family != INDO_EUROPEAN))
        out += [""]
    out += ["### 3.8 By macroarea", ""]
    for chapter in ("50A", "28A"):
        out += [f"{chapter}:", ""] + macroarea_table(languages, w.axis(chapter), "families", family_of) + [""]
    syncretism = w.axis("28A")
    out += ["28A by family:", ""] + family_rows(languages, syncretism, LARGE_FAMILY_WALS) + [""]
    return out


def wals_cross_section(w: Wals) -> list[str]:
    languages = w.all()
    grouped49 = cases_grouped(w)
    cases_fine = w.grouped("49A", "Cases (49A)", [
        ("No case", {1}), ("2-3 cases", {2, 3}), ("4-5 cases", {4, 5}), ("6-7 cases", {6}), ("8-9 cases", {7}),
        ("10 or more cases", {8}), ("Borderline only", {9}),
    ])
    position = w.grouped("51A", "Position (51A)", [
        ("Suffixes", {1}), ("Prefixes", {2}), ("Tone, stem change or mixed", {3, 4, 5}),
        ("Postpositional clitics", {6}), ("Prepositional or inpositional clitics", {7, 8}), ("None", {9}),
    ])
    order = w.grouped("81A", "Order (81A)", [
        ("SOV or OSV", {1, 6}), ("SVO", {2}), ("VSO or VOS", {3, 4}), ("OVS", {5}), ("No dominant order", {7}),
    ])
    adpositions = w.grouped("85A", "Adpositions (85A)", [
        ("Postpositions", {1}), ("Prepositions", {2}), ("Inpositions", {3}), ("No dominant type", {4}),
        ("No adpositions", {5}),
    ])
    alignment = w.grouped("98A", "Alignment (98A)", [
        ("Neutral", {1}), ("Nominative-accusative", {2}), ("Marked nominative", {3}), ("Ergative", {4}),
        ("Tripartite or active", {5, 6}),
    ])
    crosses = [
        ("Number of cases and asymmetry", cases_fine, w.axis("50A")),
        ("Number of cases and position of case affixes", cases_fine, position),
        ("Number of cases and syncretism", cases_fine, w.axis("28A")),
        ("Syncretism and cumulation of case with other categories", w.axis("28A"), w.axis("21A")),
        ("Word order and number of cases", order, grouped49),
        ("Adpositions and number of cases", adpositions, grouped49),
        ("Alignment of case on nouns and number of cases", alignment, grouped49),
        ("Number of cases and comitative = instrumental", grouped49, w.axis("52A")),
        ("Number of cases and comparative constructions", grouped49, w.axis("121A")),
    ]
    out = ["## 4. WALS cross-tables", ""]
    for number, (title, rows, cols) in enumerate(crosses, start=1):
        out += [f"### 4.{number} {title}", ""] + cross(languages, rows, cols, "genera", genus_of) + [""]

    no_case_pronoun = [language for language in languages
                       if w.values["49A"].get(language.id) == 1 and w.values["50A"].get(language.id) == 3]
    out += [f"### 4.{len(crosses) + 1} Case on pronouns only in WALS", "",
            f"No case on nouns in 49A but additive asymmetry in 50A (pronouns have case): {len(no_case_pronoun)} "
            f"languages. {by_family_listing(no_case_pronoun)}.", ""]
    neutral_nouns = [language for language in languages
                     if w.values["98A"].get(language.id) == 1 and w.values["99A"].get(language.id) in {2, 3, 4, 5, 6}]
    out += [f"Neutral alignment of nouns (98A) but pronouns marked for core case (99A): {len(neutral_nouns)} "
            f"languages. {by_family_listing(neutral_nouns)}.", ""]
    return out


def well_known_wals(w: Wals) -> list[str]:
    chapters = ["49A", "50A", "51A", "28A", "21A", "98A", "99A"]
    rows = []
    for name in WALS_WELL_KNOWN:
        language = w.named(name)
        rows.append([name, language.family] + [w.label(chapter, language.id) or "-" for chapter in chapters])
    return ["### 2.6 Well-known languages", "", "'-' = not coded.", ""] + table(["Language", "Family"] + chapters,
                                                                               rows) + [""]


# ---------------------------------------------------------------- Grambank


class Grambank:
    def __init__(self, directory: Path):
        self.languages: dict[str, Language] = {}
        for row in read_csv(directory / "languages.csv"):
            if row["level"] != "language":
                continue  # dialects and proto-languages
            if row["Macroarea"] not in MACROAREAS:
                raise ValueError(f"unknown macroarea {row['Macroarea']!r} for {row['ID']}")
            family = row["Family_name"] or f"Isolate ({row['Name']})"
            unit = f"family:{row['Family_level_ID']}" if row["Family_level_ID"] else f"isolate:{row['ID']}"
            self.languages[row["ID"]] = Language(
                id=row["ID"], name=row["Name"], family=family, genus="", macroarea=row["Macroarea"],
                glottocode=row["Glottocode"], genus_unit=unit, family_unit=unit,
            )
        self.by_name = {language.name: language for language in self.languages.values()}
        self.parameter_names = {row["ID"]: row["Name"] for row in read_csv(directory / "parameters.csv")}
        wanted = {feature for _, feature in GRAMBANK_CASE_FEATURES}
        missing = wanted - set(self.parameter_names)
        if missing:
            raise ValueError(f"features missing from parameters.csv: {sorted(missing)}")
        self.answers: dict[str, dict[str, str]] = defaultdict(dict)
        for row in read_csv(directory / "values.csv"):
            if row["Parameter_ID"] not in wanted or row["Language_ID"] not in self.languages:
                continue
            if row["Value"] not in ("0", "1", "?"):
                raise ValueError(f"unexpected value {row['Value']!r} in {row['ID']}")
            self.answers[row["Language_ID"]][row["Parameter_ID"]] = row["Value"]

    def all(self) -> list[Language]:
        return sorted(self.languages.values(), key=lambda language: language.id)

    def named(self, name: str) -> Language:
        if name not in self.by_name:
            raise ValueError(f"no Grambank language named {name!r}")
        return self.by_name[name]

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

    def feature_axis(self, feature: str) -> Axis:
        lookup = {"1": "yes", "0": "no"}
        return Axis(feature, ["yes", "no"], lambda language_id: lookup.get(self.answer(language_id, feature)))

    def pair_axis(self, title: str, first: list[str], second: list[str], labels: list[str]) -> Axis:
        """Four values from two any-of traits: both, first only, second only, neither."""
        def classify(language_id: str) -> Optional[str]:
            a, b = self.any_of(language_id, first), self.any_of(language_id, second)
            if a is None or b is None:
                return None
            return labels[0] if a and b else labels[1] if a else labels[2] if b else labels[3]
        return Axis(title, labels, classify)


NOUN_PRONOUN_LABELS = ["Nouns and pronouns", "Nouns only", "Pronouns only", "Neither"]


def grambank_section(g: Grambank) -> list[str]:
    languages = g.all()
    family_units = [("families", family_of)]
    out = ["## 5. Grambank", ""]
    out += ["### 5.1 Features on case", "",
            "Every Grambank feature whose question is about case marking, adpositions or the functions they "
            "carry. Grambank counts clitics as morphological case (GB070 description). 'Families, majority' puts "
            "each family in the answer most of its languages give, half and half on a tie.", ""]
    rows = []
    for group, feature in GRAMBANK_CASE_FEATURES:
        axis = g.feature_axis(feature)
        sample = coded(languages, axis)
        yes = sum(1 for language in sample if axis.classify(language.id) == "yes")
        votes = plurality(sample, axis.classify, family_of)
        families = unit_count(sample, family_of)
        rows.append([group, feature, g.parameter_names[feature], f"{yes} / {len(sample)}", pct(yes, len(sample)),
                     f"{num(votes['yes'])} / {families}", pct(votes["yes"], families)])
    out += table(["Group", "Feature", "Question", "Yes / answered", "Share", "Families, majority", "Share"], rows)

    any_case = g.pair_axis("Case (any)", NOUN_CASE, PRONOUN_CASE, NOUN_PRONOUN_LABELS)
    core = g.pair_axis("Core case", ["GB070"], ["GB071"], NOUN_PRONOUN_LABELS)
    oblique = g.pair_axis("Oblique case", ["GB072"], ["GB073"], NOUN_PRONOUN_LABELS)
    out += ["", "### 5.2 Case on nouns, on pronouns, on both, on neither", "",
            "Nouns: GB070 or GB072 (core or oblique case on nouns). Pronouns: GB071 or GB073 (core or oblique case "
            "on free personal pronouns). A language counts when both traits are known.", ""]
    for axis in (any_case, core, oblique):
        out += [f"{axis.title}:", ""] + distribution(languages, axis, family_units,
                                                    extra=("Without Indo-European",
                                                           lambda language: language.family != INDO_EUROPEAN))
        out += [""]
    out += ["By macroarea (any case):", ""] + macroarea_table(languages, any_case, "families", family_of) + [""]
    out += [f"By family (any case), families with {LARGE_FAMILY_GRAMBANK} or more languages coded:", ""]
    out += family_rows(languages, any_case, LARGE_FAMILY_GRAMBANK) + [""]

    sample = coded(languages, any_case)
    pronoun_only = [language for language in sample if any_case.classify(language.id) == "Pronouns only"]
    nouns_only = [language for language in sample if any_case.classify(language.id) == "Nouns only"]
    out += ["### 5.3 Who has case on pronouns only, or on nouns only", ""]
    for label, members in (("Pronouns only", pronoun_only), ("Nouns only", nouns_only)):
        families = Counter(language.family for language in members)
        top = ", ".join(f"{family} {count}" for family, count in
                        sorted(families.items(), key=lambda item: (-item[1], item[0]))[:12])
        out += [f"{label}: {len(members)} languages in {unit_count(members, family_of)} families. "
                f"Largest families: {top}.", ""]
        indo_european = [language for language in members if language.family == INDO_EUROPEAN]
        out += [f"Indo-European languages with {label.lower()}: {len(indo_european)}: "
                f"{name_list(indo_european) or 'none'}.", ""]
    indo_european = [language for language in sample if language.family == INDO_EUROPEAN]
    out += ["Indo-European languages by pattern: " + "; ".join(
        f"{label} ({len(members)}): {name_list(members) or 'none'}" for label in NOUN_PRONOUN_LABELS
        for members in [[language for language in indo_european if any_case.classify(language.id) == label]])
        + ".", ""]

    out += ["### 5.4 Core and oblique case on nouns", ""]
    core_oblique = g.pair_axis("Case on nouns", ["GB070"], ["GB072"],
                               ["Core and oblique", "Core only", "Oblique only", "Neither"])
    out += distribution(languages, core_oblique, family_units) + [""]
    out += macroarea_table(languages, core_oblique, "families", family_of) + [""]
    members = [language for language in coded(languages, core_oblique)
               if core_oblique.classify(language.id) == "Core only"]
    out += [f"Core only: {by_family_listing(members)}.", ""]

    out += ["### 5.5 Case on nouns and adpositions", ""]
    case_adpositions = g.pair_axis("Case and adpositions", NOUN_CASE, ADPOSITIONS,
                                   ["Case and adpositions", "Case only", "Adpositions only", "Neither"])
    out += distribution(languages, case_adpositions, family_units) + [""]
    out += macroarea_table(languages, case_adpositions, "families", family_of) + [""]
    members = [language for language in coded(languages, case_adpositions)
               if case_adpositions.classify(language.id) == "Neither"]
    out += [f"Neither case on nouns nor adpositions: {len(members)} languages. {by_family_listing(members)}.", ""]

    out += ["### 5.6 Splits in core marking among languages with core case on nouns", "",
            "GB095, GB096 and GB098 cover flagging and indexing together; restricted here to languages with "
            "core case on nouns (GB070 yes) and against those without.", ""]
    rows = []
    for feature in ("GB095", "GB096", "GB098", "GB105"):
        cells = [feature, g.parameter_names[feature]]
        for has_core in ("1", "0"):
            subset = [language for language in languages if g.answer(language.id, "GB070") == has_core
                      and g.answer(language.id, feature) in ("0", "1")]
            yes = sum(1 for language in subset if g.answer(language.id, feature) == "1")
            cells.append(f"{yes} / {len(subset)} ({pct(yes, len(subset))})")
        rows.append(cells)
    out += table(["Feature", "Question", "Core case on nouns", "No core case on nouns"], rows) + [""]

    out += ["### 5.7 Well-known languages", "", "1 = yes, 0 = no, ? = undecided, - = not coded.", ""]
    features = ["GB070", "GB071", "GB072", "GB073", "GB074", "GB075", "GB408", "GB409"]
    rows = []
    for name in GRAMBANK_WELL_KNOWN:
        language = g.named(name)
        rows.append([name, language.family] + [g.answer(language.id, feature) or "-" for feature in features]
                    + [any_case.classify(language.id) or "-"])
    out += table(["Language", "Family"] + features + ["Pattern"], rows) + [""]
    return out


def comparison_section(g: Grambank, w: Wals) -> list[str]:
    out = ["### 5.8 Grambank against WALS on the same languages", "",
           "WALS languages matched by Glottocode to a Grambank language; a WALS language without a match or "
           "without an answer is left out.", ""]
    by_glottocode = {language.glottocode: language for language in g.all()}
    matched = [(wl, by_glottocode[wl.glottocode]) for wl in w.all() if wl.glottocode in by_glottocode]

    def compare(title: str, wals_class: Callable[[str], Optional[str]], gb_class: Callable[[str], Optional[str]],
                wals_values: list[str], gb_values: list[str], disagreements: list[tuple[str, str]]) -> list[str]:
        pairs = [(wl, gl, wals_class(wl.id), gb_class(gl.id)) for wl, gl in matched]
        pairs = [pair for pair in pairs if pair[2] is not None and pair[3] is not None]
        body = []
        for wv in wals_values:
            body.append([wv] + [str(sum(1 for pair in pairs if pair[2] == wv and pair[3] == gv))
                                for gv in gb_values])
        lines = [f"#### {title}", "", f"Languages in both: {len(pairs)}.", ""]
        lines += table(["WALS \\ Grambank"] + gb_values, body) + [""]
        for wv, gv in disagreements:
            names = sorted(wl.name for wl, _, a, b in pairs if a == wv and b == gv)
            lines += [f"WALS {wv}, Grambank {gv}: {len(names)}: {', '.join(names) or 'none'}.", ""]
        return lines

    def wals_binary(chapter: str, no_codes: set, left_out: set = frozenset()) -> Callable[[str], Optional[str]]:
        def classify(language_id: str) -> Optional[str]:
            value = w.values[chapter].get(language_id)
            if value is None or value in left_out:
                return None
            return "no case" if value in no_codes else "case"
        return classify

    def gb_binary(features: list[str]) -> Callable[[str], Optional[str]]:
        def classify(language_id: str) -> Optional[str]:
            value = g.any_of(language_id, features)
            return None if value is None else ("case" if value else "no case")
        return classify

    out += compare("98A case on full nouns (not neutral) against GB070 core case on nouns",
                   wals_binary("98A", {1}), gb_binary(["GB070"]), ["case", "no case"], ["case", "no case"],
                   [("case", "no case"), ("no case", "case")])
    out += compare("99A case on pronouns (not neutral) against GB071 core case on pronouns",
                   wals_binary("99A", {1}, {7}), gb_binary(["GB071"]), ["case", "no case"], ["case", "no case"],
                   [("case", "no case"), ("no case", "case")])
    grouped49 = cases_grouped(w)
    core_oblique = g.pair_axis("Case on nouns", ["GB070"], ["GB072"],
                               ["Core and oblique", "Core only", "Oblique only", "Neither"])
    out += compare("49A number of cases against Grambank case on nouns (GB070, GB072)", grouped49.classify,
                   core_oblique.classify, grouped49.categories, core_oblique.categories,
                   [("6 or more cases", "Neither"), ("No case", "Core and oblique")])
    any_case = g.pair_axis("Case (any)", NOUN_CASE, PRONOUN_CASE, NOUN_PRONOUN_LABELS)
    out += compare("50A asymmetry against the Grambank noun/pronoun pattern", w.axis("50A").classify,
                   any_case.classify, w.axis("50A").categories, any_case.categories,
                   [("Additive-quantitatively asymmetrical", "Nouns and pronouns"),
                    ("No case-marking", "Pronouns only")])
    return out


# ---------------------------------------------------------------- Universal Dependencies


@dataclass
class TreebankCounts:
    words: int
    noun_cases: Counter
    pronoun_cases: Counter


def read_treebank(directory: Path, prefix: str, splits: tuple[str, ...]) -> TreebankCounts:
    counts = TreebankCounts(0, Counter(), Counter())
    for split in splits:
        path = directory / f"{prefix}-ud-{split}.conllu"
        with path.open(encoding="utf-8") as handle:
            for line in handle:
                if line.startswith("#") or not line.strip():
                    continue
                columns = line.rstrip("\n").split("\t")
                if len(columns) != 10:
                    raise ValueError(f"{path.name}: line with {len(columns)} columns")
                if "-" in columns[0] or "." in columns[0]:
                    continue  # multiword token ranges and empty nodes
                counts.words += 1
                upos, feats = columns[3], columns[5]
                if upos not in ("NOUN", "PRON"):
                    continue
                case = "none"
                if feats != "_":
                    for pair in feats.split("|"):
                        if pair.startswith("Case="):
                            case = pair[len("Case="):]
                            for part in case.split(","):
                                if part not in UD_CASE_NAMES:
                                    raise ValueError(f"{path.name}: unknown case value {part!r}")
                target = counts.noun_cases if upos == "NOUN" else counts.pronoun_cases
                target[case] += 1
    return counts


def case_label(value: str, repo: str) -> str:
    if value == "none":
        return "no Case feature"
    overrides = UD_NAME_OVERRIDES.get(repo, {})
    parts = value.split(",")
    if len(parts) == 1:
        return overrides.get(value, UD_CASE_NAMES[value])
    return " or ".join(overrides.get(part, UD_CASE_NAMES[part]) for part in parts) + " (one form)"


def coverage(cases: Counter, share: float) -> int:
    total = sum(count for value, count in cases.items() if value != "none")
    running = 0
    for rank, (_, count) in enumerate(sorted(((v, c) for v, c in cases.items() if v != "none"),
                                             key=lambda item: (-item[1], item[0])), start=1):
        running += count
        if running >= share * total:
            return rank
    return 0


def ud_section(directory: Path, w: Wals) -> list[str]:
    counts = {repo: read_treebank(directory, prefix, splits) for _, repo, prefix, splits, _, _ in UD_TREEBANKS}
    out = ["## 6. Universal Dependencies: which cases running text uses", "",
           f"UD release {UD_RELEASE}, all splits of each treebank (train, dev, test) together. Counted: syntactic "
           "words tagged NOUN (common nouns) and PRON (pronouns), by their Case feature. Proper nouns, adjectives "
           "and determiners are left out. Shares are of the nouns that carry a Case feature. A value such as "
           "'Acc,Nom' is one form the treebank leaves ambiguous between two cases.", ""]
    rows = []
    for language, repo, _, _, wals_id, genres in UD_TREEBANKS:
        tb = counts[repo]
        with_case = sum(count for value, count in tb.noun_cases.items() if value != "none")
        values = sorted(value for value in tb.noun_cases if value != "none")
        wals_value = w.label("49A", wals_id) if wals_id else "not in WALS"
        rows.append([language, repo, genres, str(tb.words), str(sum(tb.noun_cases.values())), str(with_case),
                     str(len(values)), wals_value or "not coded"])
    out += ["### 6.1 Treebanks", "", "All CC BY-SA 4.0. Genres as each treebank's README lists them.", ""]
    out += table(["Language", "Treebank", "Genres", "Words", "Nouns", "Nouns with Case", "Case values on nouns",
                  "WALS 49A"], rows) + [""]

    out += ["### 6.2 Summary", "",
            "Cases ranked by their share of the nouns with a Case feature.", ""]
    rows = []
    for language, repo, _, _, _, _ in UD_TREEBANKS:
        cases = counts[repo].noun_cases
        total = sum(count for value, count in cases.items() if value != "none")
        ranked = sorted(((v, c) for v, c in cases.items() if v != "none"), key=lambda item: (-item[1], item[0]))
        top = "; ".join(f"{value} {pct(count, total)}" for value, count in ranked[:3])
        rarest = "; ".join(f"{value} {count}" for value, count in ranked[-2:]) if len(ranked) > 4 else "-"
        rows.append([language, str(len(ranked)), top, pct(sum(c for _, c in ranked[:3]), total),
                     str(coverage(cases, UD_COVERAGE[0])), str(coverage(cases, UD_COVERAGE[1])), rarest])
    out += table(["Language", "Case values", "Top three", "Top three together", "Values for 80%", "Values for 90%",
                  "Two rarest (nouns), if more than four"], rows) + [""]

    out += ["### 6.3 Per language", ""]
    for language, repo, _, _, _, _ in UD_TREEBANKS:
        tb = counts[repo]
        nouns = tb.noun_cases
        pronouns = tb.pronoun_cases
        total_nouns = sum(count for value, count in nouns.items() if value != "none")
        total_pronouns = sum(count for value, count in pronouns.items() if value != "none")
        values = sorted(set(nouns) | set(pronouns), key=lambda value: (value == "none", -nouns[value],
                                                                        -pronouns[value], value))
        rows = []
        running = 0
        for value in values:
            if value != "none":
                running += nouns[value]
            rows.append([value, case_label(value, repo), str(nouns[value]),
                         pct(nouns[value], total_nouns) if value != "none" else "",
                         pct(running, total_nouns) if value != "none" and nouns[value] else "",
                         str(pronouns[value]),
                         pct(pronouns[value], total_pronouns) if value != "none" else ""])
        out += [f"#### {language} ({repo})", ""]
        out += table(["Case", "Name", "Nouns", "Share", "Cumulative", "Pronouns", "Share"], rows) + [""]
        for label, members in UD_GROUPS.get(repo, []):
            unknown = members - set(UD_CASE_NAMES)
            if unknown:
                raise ValueError(f"{repo}: unknown case values in group {label!r}: {sorted(unknown)}")
            in_group = sum(nouns[value] for value in members)
            out += [f"- {label}: {in_group} nouns ({pct(in_group, total_nouns)})."]
        if repo in UD_GROUPS:
            out += [""]
    return out


# ---------------------------------------------------------------- main


def inputs_section(w: Wals, g: Grambank) -> list[str]:
    return ["## 1. Inputs", ""] + table(
        ["Source", "Version", "Licence", "Used for"],
        [["WALS Online (Dryer and Haspelmath, eds.)", "CLDF v2020.6", "CC BY 4.0",
          f"{len(WALS_CHAPTERS)} chapters, {len(w.languages)} languages"],
         ["Grambank (Skirgård et al. 2023)", "v1.0.3", "CC BY 4.0",
          f"{len(GRAMBANK_CASE_FEATURES)} features, {len(g.languages)} languages (dialects and proto-languages "
          "left out)"],
         ["Universal Dependencies", UD_RELEASE, "per treebank, CC BY-SA 4.0 for all used",
          f"{len(UD_TREEBANKS)} treebanks"]],
    ) + [""]


def main(argv: list[str]) -> None:
    if len(argv) != 3:
        raise SystemExit(__doc__)
    data, out_path = Path(argv[1]), Path(argv[2])
    w = Wals(data / "wals")
    g = Grambank(data / "grambank")
    lines = [INTRO.format(ud=UD_RELEASE)]
    lines += inputs_section(w, g)
    lines += wals_section(w)
    lines += well_known_wals(w)
    lines += other_wals_section(w)
    lines += wals_cross_section(w)
    lines += grambank_section(g)
    lines += comparison_section(g, w)
    lines += ud_section(data / "ud", w)
    text = "\n".join(lines).rstrip("\n") + "\n"
    out_path.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv)
