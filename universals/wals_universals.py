#!/usr/bin/env python3
"""Count WALS v2020.6 languages and genera for Greenberg's (1963) universals and Dryer's OV/VO correlations.

Usage:
    python3 -I wals_universals.py <wals_cldf_dir> <out_markdown> <out_exceptions_csv>

<wals_cldf_dir> holds values.csv, codes.csv, languages.csv and parameters.csv from
https://github.com/cldf-datasets/wals/tree/v2020.6/cldf; `./fetch.sh data` puts them in data/wals and checks their
SHA-256 sums. Standard library only. A rerun on the same inputs writes the same files byte for byte.
"""
import csv
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Optional

MACROAREAS = ["Africa", "Eurasia", "Papunesia", "Australia", "North America", "South America"]
# WALS files these under one pseudo-genus each although they share no ancestry.
UNGROUPED_GENERA = {"genus-creolesandpidgins", "genus-signlanguages"}
FOLLOWS, EXCEPTION = "follows", "exception"
HOLDS, FAILS = "q", "not q"
EXCEPTION_LIST_LIMIT = 30


# ---------------------------------------------------------------- data


@dataclass(frozen=True)
class Language:
    id: str
    name: str
    family: str
    genus: str
    genus_id: str
    macroarea: str

    @property
    def genus_unit(self) -> str:
        if self.genus_id in UNGROUPED_GENERA:
            return f"lang:{self.id}"
        return self.genus_id


class Wals:
    def __init__(self, directory: Path):
        self.languages: dict[str, Language] = {}
        for row in read_csv(directory / "languages.csv"):
            if not row["Genus"]:
                continue  # family, subfamily and genus rows
            if row["Macroarea"] not in MACROAREAS:
                raise ValueError(f"unknown macroarea {row['Macroarea']!r} for {row['ID']}")
            self.languages[row["ID"]] = Language(
                row["ID"], row["Name"], row["Family"], row["Genus"], row["Parent_ID"], row["Macroarea"]
            )
        self.values: dict[str, dict[str, int]] = defaultdict(dict)
        for row in read_csv(directory / "values.csv"):
            if row["Language_ID"] not in self.languages:
                raise ValueError(f"value for unknown language {row['Language_ID']}")
            self.values[row["Parameter_ID"]][row["Language_ID"]] = int(row["Value"])
        self.code_names: dict[tuple[str, int], str] = {
            (row["Parameter_ID"], int(row["Number"])): row["Name"] for row in read_csv(directory / "codes.csv")
        }
        self.parameter_names = {row["ID"]: row["Name"] for row in read_csv(directory / "parameters.csv")}

    def value(self, language_id: str, parameter: str) -> Optional[int]:
        return self.values[parameter].get(language_id)

    def name(self, parameter: str, number: int) -> str:
        return self.code_names[(parameter, number)]

    def numbers(self, parameter: str) -> list[int]:
        return sorted(number for (param, number) in self.code_names if param == parameter)


def read_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


# ---------------------------------------------------------------- test definitions


@dataclass
class Axis:
    title: str
    categories: list[str]
    classify: Callable[[str], Optional[str]]


def feature_axis(wals: Wals, parameter: str, title: str, groups: Optional[list[tuple[str, set]]] = None) -> Axis:
    if groups is None:
        groups = [(wals.name(parameter, number), {number}) for number in wals.numbers(parameter)]
    lookup = {number: label for label, numbers in groups for number in numbers}
    unknown = set(wals.numbers(parameter)) - set(lookup)
    if unknown:
        raise ValueError(f"{parameter}: values {sorted(unknown)} missing from groups")

    def classify(language_id: str) -> Optional[str]:
        number = wals.value(language_id, parameter)
        return None if number is None else lookup[number]

    return Axis(title, [label for label, _ in groups], classify)


def combined_axis(title: str, first: Axis, second: Axis, kept: list[str]) -> Axis:
    """Pairs two axes; pairs outside `kept` fall into 'Other combinations'."""
    other = "Other combinations"

    def classify(language_id: str) -> Optional[str]:
        a, b = first.classify(language_id), second.classify(language_id)
        if a is None or b is None:
            return None
        label = f"{a} + {b}"
        return label if label in kept else other

    return Axis(title, kept + [other], classify)


Verdict = Callable[[str, Optional[str]], Optional[str]]


@dataclass
class Test:
    key: str
    section: str
    short: str
    greenberg: Optional[str]
    tested_as: str
    features: list[str]
    rows: Axis
    cols: Optional[Axis]
    verdict: Verdict
    baseline: Optional[Verdict] = None
    baseline_text: str = ""
    condition: Optional[Callable[[str], bool]] = None
    condition_text: str = ""
    pairs: Optional[tuple[tuple[str, str], tuple[str, str]]] = None  # harmonic (row, col) cells of a correlation
    listed_rows: set = field(default_factory=set)  # exception rows listed by name even above the list limit
    notes: list[str] = field(default_factory=list)


def implication(antecedent_rows: set, follows_cols: set, exception_cols: set, contrast_rows: set = frozenset()):
    def verdict(row, col):
        if row not in antecedent_rows:
            return None
        if col in follows_cols:
            return FOLLOWS
        if col in exception_cols:
            return EXCEPTION
        return None

    def baseline(row, col):
        if row not in contrast_rows:
            return None
        if col in follows_cols:
            return HOLDS
        if col in exception_cols:
            return FAILS
        return None

    return verdict, (baseline if contrast_rows else None)


def correlation(first: tuple[str, str], second: tuple[str, str]):
    (row_a, col_a), (row_b, col_b) = first, second

    def verdict(row, col):
        if (row, col) in (first, second):
            return FOLLOWS
        if (row, col) in ((row_a, col_b), (row_b, col_a)):
            return EXCEPTION
        return None

    return verdict


def single_feature(follows_rows: set, exception_rows: set, outcomes: tuple[str, str] = (FOLLOWS, EXCEPTION)):
    def verdict(row, _col):
        if row in follows_rows:
            return outcomes[0]
        if row in exception_rows:
            return outcomes[1]
        return None

    return verdict


def build_tests(w: Wals) -> list[Test]:
    n = w.name
    SOV, SVO, VSO, VOS, OVS, OSV = (n("81A", i) for i in range(1, 7))
    ORDERS = {SOV, SVO, VSO, VOS, OVS, OSV}
    OV, VO = n("83A", 1), n("83A", 2)
    POST, PREP = n("85A", 1), n("85A", 2)
    GEN_N, N_GEN = n("86A", 1), n("86A", 2)
    ADJ_N, N_ADJ = n("87A", 1), n("87A", 2)
    DEM_N, N_DEM = n("88A", 1), n("88A", 2)
    NUM_N, N_NUM = n("89A", 1), n("89A", 2)
    N_REL, REL_N = n("90A", 1), n("90A", 2)
    Q_INITIAL, Q_FINAL, Q_SECOND, Q_NONE = n("92A", 1), n("92A", 2), n("92A", 3), n("92A", 6)
    WH_INITIAL, WH_NOT_INITIAL = n("93A", 1), n("93A", 2)

    order = feature_axis(w, "81A", "Order of S, O, V (81A)")
    ov = feature_axis(w, "83A", "Order of O and V (83A)")
    adposition = feature_axis(w, "85A", "Adposition (85A)")
    genitive = feature_axis(w, "86A", "Genitive (86A)")
    adjective = feature_axis(w, "87A", "Adjective (87A)")
    demonstrative = feature_axis(w, "88A", "Demonstrative (88A)")
    numeral = feature_axis(w, "89A", "Numeral (89A)")
    relative = feature_axis(w, "90A", "Relative clause (90A)")
    q_particle = feature_axis(w, "92A", "Polar question particle (92A)")
    wh = feature_axis(w, "93A", "Interrogative phrase (93A)")
    tests: list[Test] = []

    # ----- Greenberg 1963: word order
    tests.append(Test(
        "U1", "greenberg", "Subject precedes object",
        "In declarative sentences with nominal subject and object, the dominant order is almost always one in which "
        "the subject precedes the object.",
        "Among languages with a dominant order of S, O and V, the share where S comes before O (SOV, SVO, VSO) "
        "against VOS, OVS, OSV. 'No dominant order' is left out.",
        ["81A"], order, None, single_feature({SOV, SVO, VSO}, {VOS, OVS, OSV}),
        listed_rows={OVS, OSV},
    ))
    tests.append(Test(
        "U2", "greenberg", "Prepositions ~ N–Gen, postpositions ~ Gen–N",
        "In languages with prepositions, the genitive almost always follows the governing noun, while in languages "
        "with postpositions it almost always precedes.",
        "Prepositional languages should have Noun–Genitive, postpositional ones Genitive–Noun. Languages with no "
        "dominant order, inpositions or no adpositions are shown but not scored.",
        ["85A", "86A"], adposition, genitive, correlation((PREP, N_GEN), (POST, GEN_N)), pairs=((POST, GEN_N), (PREP, N_GEN)),
    ))
    verdict, baseline = implication({VSO}, {PREP}, {POST}, ORDERS - {VSO})
    tests.append(Test(
        "U3", "greenberg", "VSO → prepositions",
        "Languages with dominant VSO order are always prepositional.",
        "VSO languages with prepositions follow, VSO languages with postpositions are exceptions. Other adposition "
        "values (none, inpositions, no dominant order) are not scored.",
        ["81A", "85A"], order, adposition, verdict, baseline,
        baseline_text="share of prepositions among languages of the other five orders",
    ))
    verdict, baseline = implication({SOV}, {POST}, {PREP}, ORDERS - {SOV})
    tests.append(Test(
        "U4", "greenberg", "SOV → postpositions",
        "With overwhelmingly greater than chance frequency, languages with normal SOV order are postpositional.",
        "SOV languages with postpositions follow, SOV languages with prepositions are exceptions.",
        ["81A", "85A"], order, adposition, verdict, baseline,
        baseline_text="share of postpositions among languages of the other five orders",
    ))
    verdict, baseline = implication({N_GEN}, {N_ADJ}, {ADJ_N}, {GEN_N})
    tests.append(Test(
        "U5", "greenberg", "SOV + N–Gen → N–Adj",
        "If a language has dominant SOV order and the genitive follows the governing noun, then the adjective "
        "likewise follows the noun.",
        "Within SOV languages only: those with Noun–Genitive should have Noun–Adjective.",
        ["81A", "86A", "87A"], genitive, adjective, verdict, baseline,
        baseline_text="share of Noun–Adjective among SOV languages with Genitive–Noun",
        condition=lambda lang: w.value(lang, "81A") == 1, condition_text="81A = SOV",
    ))
    verdict, _ = implication({SOV}, {n("84A", 3), n("84A", 4)}, {n("84A", 5)})
    tests.append(Test(
        "U7", "greenberg", "(Rigid) SOV → obliques before the verb",
        "If in a language with dominant SOV order, there is no alternative basic order, or only OSV as the "
        "alternative, then all adverbial modifiers of the verb likewise precede the verb.",
        "Approximation: among SOV languages, those whose oblique phrase also precedes the verb (XOV, OXV in 84A) "
        "follow; OVX is the exception. WALS does not say which SOV languages are 'rigid', so some OVX languages "
        "may be flexible SOV languages that Greenberg's antecedent excludes.",
        ["81A", "84A"], order, feature_axis(w, "84A", "Order of O, oblique X, V (84A)"), verdict,
    ))
    tests.append(Test(
        "U9", "greenberg", "Initial Q-particle ~ prepositions, final ~ postpositions",
        "With well more than chance frequency, when question particles or affixes are specified in position by "
        "reference to the sentence as a whole, if initial, such elements are found in prepositional languages, "
        "and, if final, in postpositional.",
        "Sentence-initial polar question particles should go with prepositions, sentence-final ones with "
        "postpositions.",
        ["92A", "85A"], q_particle, adposition, correlation((Q_INITIAL, PREP), (Q_FINAL, POST)),
        pairs=((Q_FINAL, POST), (Q_INITIAL, PREP)),
    ))
    particles = {n("92A", i) for i in (1, 2, 4, 5)}
    verdict, baseline = implication({VSO}, particles, {Q_SECOND}, ORDERS - {VSO})
    tests.append(Test(
        "U10", "greenberg", "No second-position Q-particles in VSO",
        "Question particles or affixes, when specified in position by reference to a particular word in the "
        "sentence, almost always follow that word. Such particles do not occur in languages with dominant order VSO.",
        "Approximation of the second sentence: among VSO languages that have a polar question particle, those "
        "with a second-position particle are exceptions. WALS 'second position' (after the first word or "
        "constituent) is the closest match to a particle placed by reference to a word.",
        ["81A", "92A"], order, q_particle, verdict, baseline,
        baseline_text="share of particles not in second position, among languages of the other five orders",
    ))
    inversion = feature_axis(w, "116A", "Polar question marking (116A)")
    verdict, baseline = implication(
        {n("116A", 4)}, {WH_INITIAL}, {WH_NOT_INITIAL}, {n("116A", i) for i in (1, 2, 3, 5, 6, 7)}
    )
    tests.append(Test(
        "U11", "greenberg", "Question inversion → initial wh-phrase",
        "Inversion of statement order so that verb precedes subject occurs only in languages where the question "
        "word or phrase is normally initial. This same inversion occurs in yes-no questions only if it also occurs "
        "in interrogative word questions.",
        "Consequence of the two sentences together: languages that mark polar questions by word order (116A) should "
        "put interrogative phrases first (93A). Approximate, since 116A 'interrogative word order' is not always "
        "verb–subject inversion.",
        ["116A", "93A"], inversion, wh, verdict, baseline,
        baseline_text="share of initial interrogative phrases among languages with other polar question strategies",
    ))
    verdict, baseline = implication({VSO}, {WH_INITIAL}, {WH_NOT_INITIAL}, ORDERS - {VSO})
    tests.append(Test(
        "U12a", "greenberg", "VSO → wh-phrase initial",
        "If a language has dominant order VSO in declarative sentences, it always puts interrogative words or phrases "
        "first in interrogative word questions; if it has dominant order SOV in declarative sentences, there is never "
        "such an invariant rule.",
        "First half: VSO languages should have obligatorily initial interrogative phrases. 'Mixed' (some phrases "
        "obligatorily initial) is not scored.",
        ["81A", "93A"], order, wh, verdict, baseline,
        baseline_text="share of initial interrogative phrases among languages of the other five orders",
    ))
    verdict, baseline = implication({SOV}, {WH_NOT_INITIAL, n("93A", 3)}, {WH_INITIAL}, ORDERS - {SOV})
    tests.append(Test(
        "U12b", "greenberg", "SOV → wh-phrase not obligatorily initial",
        None,
        "Second half of U12: SOV languages with obligatorily initial interrogative phrases are exceptions; 'not "
        "initial' and 'mixed' follow.",
        ["81A", "93A"], order, wh, verdict, baseline,
        baseline_text="share of languages without an obligatorily initial interrogative phrase, other five orders",
    ))
    verdict, baseline = implication({VSO}, {N_ADJ}, {ADJ_N}, ORDERS - {VSO})
    tests.append(Test(
        "U17", "greenberg", "VSO → N–Adj",
        "With overwhelmingly more than chance frequency, languages with dominant order VSO have the adjective after "
        "the noun.",
        "VSO languages with Noun–Adjective follow, those with Adjective–Noun are exceptions.",
        ["81A", "87A"], order, adjective, verdict, baseline,
        baseline_text="share of Noun–Adjective among languages of the other five orders",
    ))
    verdict, baseline = implication({ADJ_N}, {DEM_N}, {N_DEM}, {N_ADJ})
    tests.append(Test(
        "U18a", "greenberg", "Adj–N → Dem–N",
        "When the descriptive adjective precedes the noun, the demonstrative and the numeral, with overwhelmingly "
        "more than chance frequency, do likewise.",
        "Demonstrative half: Adjective–Noun languages should have Demonstrative–Noun. Affixal and mixed "
        "demonstratives (88A values 3–6) are not scored.",
        ["87A", "88A"], adjective, demonstrative, verdict, baseline,
        baseline_text="share of Demonstrative–Noun among Noun–Adjective languages",
    ))
    verdict, baseline = implication({ADJ_N}, {NUM_N}, {N_NUM}, {N_ADJ})
    tests.append(Test(
        "U18b", "greenberg", "Adj–N → Num–N",
        None,
        "Numeral half: Adjective–Noun languages should have Numeral–Noun.",
        ["87A", "89A"], adjective, numeral, verdict, baseline,
        baseline_text="share of Numeral–Noun among Noun–Adjective languages",
    ))
    dem_num_kept = [f"{DEM_N} + {NUM_N}", f"{DEM_N} + {N_NUM}", f"{N_DEM} + {NUM_N}", f"{N_DEM} + {N_NUM}"]
    verdict, baseline = implication({ADJ_N}, {dem_num_kept[0]}, set(dem_num_kept[1:]), {N_ADJ})
    tests.append(Test(
        "U18c", "greenberg", "Adj–N → Dem–N and Num–N",
        None,
        "Strict reading: Adjective–Noun languages should have both Demonstrative–Noun and Numeral–Noun; any other "
        "combination of the two word orders is an exception.",
        ["87A", "88A", "89A"], adjective, combined_axis("Demonstrative + Numeral (88A, 89A)", demonstrative, numeral, dem_num_kept),
        verdict, baseline,
        baseline_text="share of Dem–N + Num–N among Noun–Adjective languages",
    ))
    degree = feature_axis(w, "91A", "Degree word (91A)")
    ov_adj = feature_axis(w, "97A", "O–V and Adj–N combined (97A)")
    verdict, baseline = implication(
        {n("91A", 2)}, {n("97A", 4)}, {n("97A", 1), n("97A", 2), n("97A", 3)}, {n("91A", 1)}
    )
    tests.append(Test(
        "U21", "greenberg", "Adj–Degree → N–Adj and VO",
        "If some or all adverbs follow the adjective they modify, then the language is one in which the qualifying "
        "adjective follows the noun and the verb precedes its nominal object as the dominant order.",
        "Languages with Adjective–Degree word (91A) should be VO with Noun–Adjective (97A value 'VO and NAdj'). "
        "Greenberg's antecedent includes 'some' adverbs; WALS records only the dominant order, so languages with a "
        "minority of postposed degree words are missed.",
        ["91A", "97A"], degree, ov_adj, verdict, baseline,
        baseline_text="share of 'VO and NAdj' among Degree word–Adjective languages",
    ))
    verdict, baseline = implication({n("91A", 2)}, {N_ADJ}, {ADJ_N}, {n("91A", 1)})
    tests.append(Test(
        "U21a", "greenberg", "Adj–Degree → N–Adj",
        None,
        "Adjective half of U21: Adjective–Degree word languages should have Noun–Adjective (87A).",
        ["91A", "87A"], degree, adjective, verdict, baseline,
        baseline_text="share of Noun–Adjective among Degree word–Adjective languages",
    ))
    verdict, baseline = implication({n("91A", 2)}, {VO}, {OV}, {n("91A", 1)})
    tests.append(Test(
        "U21b", "greenberg", "Adj–Degree → VO",
        None,
        "Verb half of U21: Adjective–Degree word languages should be VO (83A).",
        ["91A", "83A"], degree, ov, verdict, baseline,
        baseline_text="share of VO among Degree word–Adjective languages",
    ))
    rel_axis = relative_clause_axis(w)
    adp_adj_kept = [f"{POST} + {ADJ_N}", f"{POST} + {N_ADJ}", f"{PREP} + {ADJ_N}", f"{PREP} + {N_ADJ}"]
    verdict, baseline = implication(
        {rel_axis.categories[0], rel_axis.categories[1]}, set(adp_adj_kept[:3]), {adp_adj_kept[3]}, {rel_axis.categories[2]}
    )
    tests.append(Test(
        "U24", "greenberg", "Rel–N → postpositions or Adj–N",
        "If the relative expression precedes the noun either as the only construction or as an alternate "
        "construction, either the language is postpositional, or the adjective precedes the noun or both.",
        "Languages with prenominal relative clauses, dominant (90A) or as one of two types (90B), should be "
        "postpositional or Adjective–Noun. The exception cell is prepositions + Noun–Adjective. Other "
        "adposition/adjective combinations are not scored.",
        ["90A", "90B", "85A", "87A"], rel_axis,
        combined_axis("Adposition + Adjective (85A, 87A)", adposition, adjective, adp_adj_kept),
        verdict, baseline,
        baseline_text="share of Po or Adj–N among languages with only postnominal relative clauses",
    ))

    # ----- Greenberg 1963: morphology
    affixing = feature_axis(w, "26A", "Prefixing vs suffixing (26A)")
    tests.append(Test(
        "U27", "greenberg", "Suffixing ~ postpositions, prefixing ~ prepositions",
        "If a language is exclusively suffixing, it is postpositional; if it is exclusively prefixing, it is "
        "prepositional.",
        "WALS has no 'exclusively' value; 'strongly suffixing' and 'strong prefixing' are used. Weaker values are "
        "shown but not scored.",
        ["26A", "85A"], affixing, adposition,
        correlation((n("26A", 2), POST), (n("26A", 6), PREP)), pairs=((n("26A", 2), POST), (n("26A", 6), PREP)),
    ))
    person = feature_axis(w, "102A", "Verbal person marking (102A)")
    tense = feature_axis(w, "69A", "Tense-aspect affixes (69A)")
    verdict, baseline = implication(
        {n("102A", i) for i in (2, 3, 4, 5)}, {n("69A", i) for i in (1, 2, 3, 4)}, {n("69A", 5)}, {n("102A", 1)}
    )
    tests.append(Test(
        "U30", "greenberg", "Person marking on the verb → tense inflection",
        "If the verb has categories of person-number or if it has categories of gender, it always has tense-mode "
        "categories.",
        "Approximation: languages with any verbal person marking (102A) should have tense-aspect inflection (69A). "
        "69A counts tense and aspect, not mood, so some 'exceptions' may have mood inflection.",
        ["102A", "69A"], person, tense, verdict, baseline,
        baseline_text="share with tense-aspect inflection among languages without verbal person marking",
    ))
    genders = feature_axis(w, "30A", "Number of genders (30A)")
    plural = feature_axis(w, "33A", "Nominal plural (33A)", [
        ("Plural marked (33A values 1–8)", set(range(1, 9))), (n("33A", 9), {9}),
    ])
    has_gender = {n("30A", i) for i in (2, 3, 4, 5)}
    verdict, baseline = implication(has_gender, {plural.categories[0]}, {plural.categories[1]}, {n("30A", 1)})
    tests.append(Test(
        "U36", "greenberg", "Gender → number",
        "If a language has the category of gender, it always has the category of number.",
        "Languages with two or more genders (30A) should mark nominal plural in some way (33A values 1–8); "
        "'No plural' is the exception.",
        ["30A", "33A"], genders, plural, verdict, baseline,
        baseline_text="share with plural marking among languages without gender",
    ))
    alignment = feature_axis(w, "98A", "Case alignment of full NPs (98A)")
    tests.append(Test(
        "U38", "greenberg", "Only the S case can be zero",
        "Where there is a case system, the only case which ever has only zero allomorphs is the one which includes "
        "among its meanings that of the subject of the intransitive verb.",
        "Approximation: among languages with case marking of full NPs (98A not 'neutral'), the 'marked nominative' "
        "type is the exception: its nominative (which covers S) carries the marker and the accusative is the bare "
        "form. 98A does not record zero marking directly, so marked absolutives inside the ergative type are not "
        "caught.",
        ["98A"], alignment, None,
        single_feature({n("98A", i) for i in (2, 4, 5, 6)}, {n("98A", 3)}),
    ))
    case_51 = feature_axis(w, "51A", "Case marking (51A, grouped)", [
        ("Case affixes (51A 1–5)", {1, 2, 3, 4, 5}),
        ("Case clitics (51A 6–8)", {6, 7, 8}),
        (n("51A", 9), {9}),
    ])
    verb_final = {SOV, OSV}
    verdict, baseline = implication(verb_final, set(case_51.categories[:2]), {case_51.categories[2]}, {SVO, VSO, VOS, OVS})
    tests.append(Test(
        "U41", "greenberg", "SOV → case",
        "If in a language the verb follows both the nominal subject and nominal object as the dominant order, the "
        "language almost always has a case system.",
        "Verb-final languages (SOV, OSV) should have case affixes or case clitics (51A); 'no case affixes or "
        "adpositional clitics' is the exception. 51A is used because it covers about 1,000 languages; a second "
        "run with 49A follows.",
        ["81A", "51A"], order, case_51, verdict, baseline,
        baseline_text="share with case affixes or clitics among SVO, VSO, VOS and OVS languages",
    ))
    case_49 = feature_axis(w, "49A", "Number of cases (49A, grouped)", [
        (n("49A", 1), {1}), ("2 or more cases (49A 2–8)", set(range(2, 9))), (n("49A", 9), {9}),
    ])
    verdict, baseline = implication(verb_final, {case_49.categories[1]}, {case_49.categories[0]}, {SVO, VSO, VOS, OVS})
    tests.append(Test(
        "U41b", "greenberg", "SOV → case (49A)",
        None,
        "Same test with 49A: two or more morphological cases follow, no case marking is the exception, "
        "'exclusively borderline case-marking' is not scored. 49A covers only 261 languages.",
        ["81A", "49A"], order, case_49, verdict, baseline,
        baseline_text="share with 2+ cases among SVO, VSO, VOS and OVS languages",
    ))
    pronoun_gender = feature_axis(w, "44A", "Gender in independent pronouns (44A)")
    verdict, baseline = implication(
        has_gender, {n("44A", i) for i in (1, 2, 3, 4, 5)}, {n("44A", 6)}, {n("30A", 1)}
    )
    tests.append(Test(
        "U43", "greenberg", "Gender in nouns → gender in pronouns",
        "If a language has gender categories in the noun, it has gender categories in the pronoun.",
        "Languages with two or more genders (30A) should distinguish gender in independent personal pronouns (44A). "
        "Greenberg's 'pronoun' may include demonstratives and bound forms, which 44A does not cover.",
        ["30A", "44A"], genders, pronoun_gender, verdict, baseline,
        baseline_text="share with pronoun gender among languages without gender in nouns",
    ))
    tests.append(Test(
        "U45", "greenberg", "Gender in plural pronouns → in singular",
        "If there are any gender distinctions in the plural of the pronoun, there are some gender distinctions in "
        "the singular also.",
        "Among languages whose third-person pronouns distinguish gender in the non-singular (44A values 2 and 5), "
        "those that also do it in the singular follow; '3rd person non-singular only' is the exception. 44A value 1 "
        "does not say which numbers are involved and is left out.",
        ["44A"], pronoun_gender, None, single_feature({n("44A", 2)}, {n("44A", 5)}),
    ))

    # ----- Dryer's correlations with the order of object and verb
    for key, short, axis, ov_col, vo_col, note in [
        ("D1", "OV ~ postpositions, VO ~ prepositions", adposition, POST, PREP, ""),
        ("D2", "OV ~ Gen–N, VO ~ N–Gen", genitive, GEN_N, N_GEN, ""),
        ("D3", "OV ~ Rel–N, VO ~ N–Rel", relative, REL_N, N_REL,
         "Dryer's point: VO languages almost never have Rel–N, while OV languages are split between Rel–N and N–Rel."),
        ("D4", "OV ~ Adj–N, VO ~ N–Adj (expected not to hold)", adjective, ADJ_N, N_ADJ,
         "Dryer (1988) showed that adjective order does not pattern with verb–object order; this test is the control."),
        ("D5", "OV ~ final subordinator, VO ~ initial", feature_axis(w, "94A", "Adverbial subordinator (94A)"),
         n("94A", 2), n("94A", 1), ""),
        ("D6", "OV ~ final Q-particle, VO ~ initial", q_particle, Q_FINAL, Q_INITIAL,
         "Dryer (WALS 92) notes final particles are common in VO languages too; initial particles are what VO adds."),
    ]:
        parameter = axis.title.split("(")[-1].rstrip(")")
        tests.append(Test(
            key, "dryer", short, None,
            f"OV languages should have '{ov_col}', VO languages '{vo_col}'. The share counts harmonic languages among "
            f"those with one of these four combinations.",
            ["83A", parameter], ov, axis, correlation((OV, ov_col), (VO, vo_col)),
            pairs=((OV, ov_col), (VO, vo_col)), notes=[note] if note else [],
        ))

    # ----- Phonology and lexicon
    voicing = feature_axis(w, "4A", "Voicing contrast (4A)")
    tests.append(Test(
        "P1", "phonology", "Voiced fricatives → voiced plosives",
        None,
        "Implicational universal on obstruent voicing (Maddieson, WALS ch. 4): a voicing contrast in fricatives "
        "implies one in plosives. Among languages with a fricative voicing contrast, 'in both' follows and 'in "
        "fricatives alone' is the exception.",
        ["4A"], voicing, None, single_feature({n("4A", 4)}, {n("4A", 3)}),
        baseline=single_feature({n("4A", 2)}, {n("4A", 1)}, outcomes=(HOLDS, FAILS)),
        baseline_text="share with a plosive voicing contrast among languages without a fricative contrast",
    ))
    tests.append(Test(
        "P2", "phonology", "Every language has nasal consonants",
        None,
        "Near-universal (Ferguson 1963, Greenberg 1966): languages lacking nasals (18A values 'No nasals', 'No "
        "bilabials or nasals', 'No fricatives or nasals') are the exceptions.",
        ["18A"], feature_axis(w, "18A", "Absence of common consonants (18A)"), None,
        single_feature({n("18A", i) for i in (1, 2, 3)}, {n("18A", i) for i in (4, 5, 6)}),
    ))
    green_blue = feature_axis(w, "134A", "Green and blue (134A)")
    red_yellow = feature_axis(w, "135A", "Red and yellow (135A)")
    verdict, baseline = implication(
        {n("134A", 1)}, {n("135A", 1)}, {n("135A", i) for i in (2, 3, 4, 5)}, {n("134A", i) for i in range(2, 8)}
    )
    tests.append(Test(
        "P3", "phonology", "Separate 'blue' → separate 'red' and 'yellow'",
        None,
        "Berlin and Kay (1969) colour-term hierarchy: a language with separate terms for green and blue (134A) "
        "should also have separate terms for red and yellow (135A).",
        ["134A", "135A"], green_blue, red_yellow, verdict, baseline,
        baseline_text="share with separate red and yellow among languages without separate green and blue",
    ))
    return tests


def relative_clause_axis(w: Wals) -> Axis:
    categories = [
        "Rel–N dominant (90A)",
        "Rel–N as one of two types (90B 2–5)",
        "N–Rel, no Rel–N (90A)",
        "Other types (90A)",
    ]

    def classify(language_id: str) -> Optional[str]:
        dominant = w.value(language_id, "90A")
        prenominal = w.value(language_id, "90B")
        if prenominal in (2, 3, 4, 5):
            return categories[1]
        if dominant == 2 or prenominal == 1:
            return categories[0]
        if dominant == 1:
            return categories[2]
        if dominant is not None:
            return categories[3]
        return None

    return Axis("Relative clause (90A, 90B)", categories, classify)


# ---------------------------------------------------------------- counting


@dataclass
class Result:
    test: Test
    cells: Counter                      # (row, col) -> languages
    genus_cells: dict                   # (row, col) -> set of genus units
    verdicts: dict                      # language id -> FOLLOWS / EXCEPTION
    baseline: Counter                   # HOLDS / FAILS -> languages
    baseline_genera: dict               # HOLDS / FAILS -> set of genus units
    area_cells: dict                    # (area, row, col) -> set of genus units

    def languages(self, outcome: str) -> list[str]:
        return [lang for lang, verdict in self.verdicts.items() if verdict == outcome]


def run_test(w: Wals, test: Test) -> Result:
    cells: Counter = Counter()
    genus_cells: dict = defaultdict(set)
    area_cells: dict = defaultdict(set)
    verdicts: dict = {}
    baseline: Counter = Counter()
    baseline_genera: dict = defaultdict(set)
    for lang_id, lang in w.languages.items():
        if test.condition and not test.condition(lang_id):
            continue
        row = test.rows.classify(lang_id)
        col = test.cols.classify(lang_id) if test.cols else None
        if row is None or (test.cols and col is None):
            continue
        cells[(row, col)] += 1
        genus_cells[(row, col)].add(lang.genus_unit)
        area_cells[(lang.macroarea, row, col)].add(lang.genus_unit)
        verdict = test.verdict(row, col)
        if verdict:
            verdicts[lang_id] = verdict
        if test.baseline:
            side = test.baseline(row, col)
            if side:
                baseline[side] += 1
                baseline_genera[side].add(lang.genus_unit)
    return Result(test, cells, genus_cells, verdicts, baseline, baseline_genera, area_cells)


@dataclass
class GenusSummary:
    genera: int
    follows: int
    exceptions: int
    split: int
    only_exceptions: int
    majority_follows: float
    majority_exceptions: float


def genus_summary(w: Wals, result: Result) -> GenusSummary:
    per_genus: dict = defaultdict(Counter)
    for lang_id, verdict in result.verdicts.items():
        per_genus[w.languages[lang_id].genus_unit][verdict] += 1
    majority_follows = majority_exceptions = 0.0
    for counts in per_genus.values():
        if counts[FOLLOWS] > counts[EXCEPTION]:
            majority_follows += 1
        elif counts[EXCEPTION] > counts[FOLLOWS]:
            majority_exceptions += 1
        else:
            majority_follows += 0.5
            majority_exceptions += 0.5
    return GenusSummary(
        genera=len(per_genus),
        follows=sum(1 for c in per_genus.values() if c[FOLLOWS]),
        exceptions=sum(1 for c in per_genus.values() if c[EXCEPTION]),
        split=sum(1 for c in per_genus.values() if c[FOLLOWS] and c[EXCEPTION]),
        only_exceptions=sum(1 for c in per_genus.values() if c[EXCEPTION] and not c[FOLLOWS]),
        majority_follows=majority_follows,
        majority_exceptions=majority_exceptions,
    )


def area_outcomes(w: Wals, result: Result) -> dict:
    """Per macroarea: languages and (genus, area) units that follow or are exceptions."""
    table = {area: {"lf": 0, "le": 0, "gf": set(), "ge": set()} for area in MACROAREAS}
    for lang_id, verdict in result.verdicts.items():
        lang = w.languages[lang_id]
        entry = table[lang.macroarea]
        if verdict == FOLLOWS:
            entry["lf"] += 1
            entry["gf"].add(lang.genus_unit)
        else:
            entry["le"] += 1
            entry["ge"].add(lang.genus_unit)
    return table


def areas_holding(table: dict) -> tuple[int, int]:
    with_data = [a for a in MACROAREAS if table[a]["gf"] or table[a]["ge"]]
    holding = [a for a in with_data if len(table[a]["gf"]) > len(table[a]["ge"])]
    return len(holding), len(with_data)


def correlation_by_area(result: Result) -> list[tuple]:
    """Per macroarea genus counts in the four cells; the correlation holds if the first column's share is higher in
    the first row than in the second."""
    (row_a, col_a), (row_b, col_b) = result.test.pairs
    rows = []
    for area in MACROAREAS:
        g = lambda r, c: len(result.area_cells.get((area, r, c), set()))
        aa, ab, ba, bb = g(row_a, col_a), g(row_a, col_b), g(row_b, col_a), g(row_b, col_b)
        if (aa + ab) == 0 or (ba + bb) == 0:
            holds = None
        else:
            holds = aa / (aa + ab) > ba / (ba + bb)
        rows.append((area, aa, ab, ba, bb, holds))
    return rows


# ---------------------------------------------------------------- rendering


def pct(part: float, whole: float) -> str:
    return "n/a" if whole == 0 else f"{100 * part / whole:.0f}%"


def fmt_num(value: float) -> str:
    return f"{value:g}"


def render_table(result: Result, genus_level: bool) -> list[str]:
    test = result.test
    count = (lambda key: len(result.genus_cells.get(key, set()))) if genus_level else (lambda key: result.cells.get(key, 0))
    row_totals = Counter()
    col_totals = Counter()
    for (row, col) in result.cells:
        row_totals[row] += 1
        col_totals[col] += 1
    rows = [r for r in test.rows.categories if row_totals[r]]
    cols = [c for c in test.cols.categories if col_totals[c]] if test.cols else [None]

    def mark(row, col, value):
        verdict = test.verdict(row, col)
        if verdict == EXCEPTION:
            return f"**{value}**"
        if verdict is None:
            return f"_{value}_"
        return str(value)

    unit = "genera" if genus_level else "languages"
    if test.cols:
        header = [f"{test.rows.title} \\ {test.cols.title}"] + cols
    else:
        header = [test.rows.title, unit.capitalize()]
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    for row in rows:
        cells = [mark(row, col, count((row, col))) for col in cols]
        lines.append("| " + " | ".join([row] + cells) + " |")
    return lines


def render_exceptions(w: Wals, result: Result) -> list[str]:
    exceptions = result.languages(EXCEPTION)
    test = result.test
    if not exceptions:
        return ["No exceptions."]
    langs = sorted((w.languages[i] for i in exceptions), key=lambda l: (l.macroarea, l.family, l.name))
    if len(langs) <= EXCEPTION_LIST_LIMIT:
        return language_table(test, langs)
    families = Counter(l.family for l in langs)
    genera = {l.genus_unit for l in langs}
    listing = ", ".join(f"{family} {count}" for family, count in sorted(families.items(), key=lambda x: (-x[1], x[0])))
    lines = [
        f"{len(langs)} exception languages in {len(families)} families and {len(genera)} genera. By family: {listing}."
    ]
    listed = [l for l in langs if test.rows.classify(l.id) in test.listed_rows]
    if listed:
        lines += ["", f"Languages with {', '.join(sorted(test.listed_rows))}:", ""] + language_table(test, listed)
    return lines


def language_table(test: Test, langs: list[Language]) -> list[str]:
    header = ["Language", "Family", "Genus", "Macroarea", test.rows.title]
    if test.cols:
        header.append(test.cols.title)
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    for lang in langs:
        cells = [lang.name, lang.family, lang.genus, lang.macroarea, test.rows.classify(lang.id)]
        if test.cols:
            cells.append(test.cols.classify(lang.id))
        lines.append("| " + " | ".join(cells) + " |")
    return lines


def render_test(w: Wals, result: Result) -> list[str]:
    test = result.test
    follows, exceptions = len(result.languages(FOLLOWS)), len(result.languages(EXCEPTION))
    gs = genus_summary(w, result)
    areas = area_outcomes(w, result)
    held, with_data = areas_holding(areas)
    features = ", ".join(f"{f} {w.parameter_names[f]}" for f in test.features)
    out = [f"### {test.key}. {test.short}", ""]
    if test.greenberg:
        out += [f"> {test.greenberg}", ""]
    out += [f"Tested as: {test.tested_as}", "", f"Features: {features}."]
    if test.condition_text:
        out += ["", f"Restricted to languages with {test.condition_text}."]
    out += [
        "",
        f"Languages coded for all features used: {sum(result.cells.values())}. "
        f"Scored: {follows + exceptions} (follow: {follows}, exceptions: {exceptions}). "
        f"Share following: **{pct(follows, follows + exceptions)}**.",
    ]
    if test.baseline:
        b, bg = result.baseline, result.baseline_genera
        out += [
            "",
            f"Comparison: {test.baseline_text}: {pct(b[HOLDS], b[HOLDS] + b[FAILS])} of languages "
            f"({b[HOLDS]} of {b[HOLDS] + b[FAILS]}), {pct(len(bg[HOLDS]), len(bg[HOLDS]) + len(bg[FAILS]))} of genera "
            f"(any-counting, {len(bg[HOLDS])} vs {len(bg[FAILS])}).",
        ]
    for note in test.notes:
        out += ["", note]
    out += ["", "Languages (plain = follows, **bold** = exception, _italic_ = not scored):", ""]
    out += render_table(result, genus_level=False)
    out += ["", "Exceptions:", ""]
    out += render_exceptions(w, result)
    out += ["", "Genera (a genus counts in every cell where at least one of its languages is):", ""]
    out += render_table(result, genus_level=True)
    out += [
        "",
        f"Genera scored: {gs.genera}. With a language that follows: {gs.follows}; with an exception: {gs.exceptions}; "
        f"split between both: {gs.split}; only exceptions: {gs.only_exceptions}. "
        f"Share following, any-counting: **{pct(gs.follows, gs.follows + gs.exceptions)}**; "
        f"majority-counting: {pct(gs.majority_follows, gs.genera)} "
        f"({fmt_num(gs.majority_follows)} vs {fmt_num(gs.majority_exceptions)}).",
        "",
        "By macroarea:",
        "",
        "| Macroarea | Languages follow | Languages exceptions | Genera follow | Genera exceptions |",
        "|---|---|---|---|---|",
    ]
    for area in MACROAREAS:
        e = areas[area]
        out.append(f"| {area} | {e['lf']} | {e['le']} | {len(e['gf'])} | {len(e['ge'])} |")
    out += ["", f"Genera that follow outnumber genera with exceptions in {held} of {with_data} macroareas with data."]
    if test.pairs:
        (row_a, col_a), (row_b, col_b) = test.pairs
        corr = correlation_by_area(result)
        out += [
            "",
            f"Correlation by macroarea, genera (share of '{col_a}' should be higher in '{row_a}' than in '{row_b}'):",
            "",
            f"| Macroarea | {row_a}: {col_a} / {col_b} | {row_b}: {col_a} / {col_b} | Direction holds |",
            "|---|---|---|---|",
        ]
        for area, aa, ab, ba, bb, holds in corr:
            verdict = "n/a" if holds is None else ("yes" if holds else "no")
            out.append(f"| {area} | {aa} / {ab} | {ba} / {bb} | {verdict} |")
        holding = sum(1 for *_, h in corr if h)
        defined = sum(1 for *_, h in corr if h is not None)
        out += ["", f"Direction holds in {holding} of {defined} macroareas with data."]
    return out + [""]


def summary_row(w: Wals, result: Result) -> str:
    test = result.test
    follows, exceptions = len(result.languages(FOLLOWS)), len(result.languages(EXCEPTION))
    gs = genus_summary(w, result)
    held, with_data = areas_holding(area_outcomes(w, result))
    base = ""
    if test.baseline:
        b = result.baseline
        base = pct(b[HOLDS], b[HOLDS] + b[FAILS])
    corr = ""
    if test.pairs:
        rows = correlation_by_area(result)
        corr = f"{sum(1 for *_, h in rows if h)}/{sum(1 for *_, h in rows if h is not None)}"
    return (
        f"| {test.key} | {test.short} | {follows + exceptions} | {exceptions} | {pct(follows, follows + exceptions)} | "
        f"{base} | {gs.follows}/{gs.exceptions} | {pct(gs.follows, gs.follows + gs.exceptions)} | "
        f"{pct(gs.majority_follows, gs.genera)} | "
        f"{held}/{with_data} | {corr} |"
    )


def combined_feature_check(w: Wals) -> list[str]:
    """Compares WALS's ready-made combination features 95A–97A with crossing 83A and the single features."""
    out = [
        "| WALS combination | Value | Count in the combination feature | Count from crossing 83A with the single feature |",
        "|---|---|---|---|",
    ]
    for combo, single, pairs in [
        ("95A", "85A", [(1, 1), (1, 2), (2, 1), (2, 2)]),
        ("96A", "90A", [(1, 2), (1, 1), (2, 2), (2, 1)]),
        ("97A", "87A", [(1, 1), (1, 2), (2, 1), (2, 2)]),
    ]:
        combo_counts = Counter(w.values[combo].values())
        for number, (ov_value, single_value) in enumerate(pairs, start=1):
            crossed = sum(
                1 for lang, v in w.values["83A"].items()
                if v == ov_value and w.value(lang, single) == single_value
            )
            out.append(f"| {combo} | {w.name(combo, number)} | {combo_counts[number]} | {crossed} |")
        out.append(f"| {combo} | {w.name(combo, 5)} | {combo_counts[5]} | |")
    return out


def write_exceptions_csv(w: Wals, results: list[Result], path: Path) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["test", "language_id", "language", "family", "genus", "macroarea", "row_value", "col_value"])
        for result in results:
            test = result.test
            for lang_id in sorted(result.languages(EXCEPTION), key=lambda i: w.languages[i].name):
                lang = w.languages[lang_id]
                writer.writerow([
                    test.key, lang.id, lang.name, lang.family, lang.genus, lang.macroarea,
                    test.rows.classify(lang_id), test.cols.classify(lang_id) if test.cols else "",
                ])


def main(argv: list[str]) -> None:
    if len(argv) != 4:
        sys.exit(__doc__)
    wals_dir, out_md, out_csv = Path(argv[1]), Path(argv[2]), Path(argv[3])
    w = Wals(wals_dir)
    tests = build_tests(w)
    results = [run_test(w, test) for test in tests]
    by_section = defaultdict(list)
    for result in results:
        by_section[result.test.section].append(result)

    out = [TEXT_INTRO.strip(), "", "## Summary", "", SUMMARY_LEGEND.strip(), ""]
    out += [
        "| Test | Universal | Languages scored | Exceptions | Share following | Consequent elsewhere | "
        "Genera follow/exc. | Genus share (any) | Genus share (majority) | Areas holding | Correlation areas |",
        "|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    out += [summary_row(w, r) for r in results]
    out += ["", TEXT_FINDINGS.strip(), ""]
    out += ["## Greenberg (1963): universals WALS can test", ""]
    for result in by_section["greenberg"]:
        out += render_test(w, result)
    out += [TEXT_UNTESTABLE.strip(), ""]
    out += ["## Dryer: correlations with the order of object and verb", "", TEXT_DRYER.strip(), ""]
    out += combined_feature_check(w) + [""]
    for result in by_section["dryer"]:
        out += render_test(w, result)
    out += ["## Phonology and lexicon", ""]
    for result in by_section["phonology"]:
        out += render_test(w, result)
    out += [TEXT_CAVEATS.strip(), ""]
    out_md.write_text("\n".join(out), encoding="utf-8")
    write_exceptions_csv(w, results, out_csv)


TEXT_INTRO = """
# Greenberg's universals in WALS: counts

Data: WALS Online CLDF dataset v2020.6 (Dryer and Haspelmath, eds.; CC BY 4.0),
https://github.com/cldf-datasets/wals/tree/v2020.6. Files: values.csv, codes.csv, languages.csv, parameters.csv.
Generated by `wals_universals.py`; rerun with
`./fetch.sh data && python3 -I wals_universals.py data/wals results/wals-counts.md results/wals-exceptions.csv`.
Every exception language for every test is in `wals-exceptions.csv`.

Method.

- Each test crosses two WALS features (sometimes a derived combination). A language counts if WALS codes it for
  every feature used. Cells that follow the universal are plain, exception cells are bold, cells the universal says
  nothing about (no dominant order, no adpositions and the like) are italic and left out of the shares.
- Genus control. WALS assigns every language to a genus (a group about as deep as Germanic or Romance, with a
  time depth Dryer puts at no more than 3,500–4,000 years). A genus counts in every cell where at least one of its languages sits, so a genus split across
  cells counts once in each. "Any-counting" share = genera with a following language / (that + genera with an
  exception language); a split genus is in both. "Majority-counting" puts each genus in the outcome most of its
  languages have, half and half on a tie. The 32 creoles and pidgins and the 40 sign languages, which WALS files under
  one pseudo-genus each, count as one genus per language.
- Macroareas. The six WALS macroareas (Africa, Eurasia, Papunesia, Australia, North America, South America). A
  genus with languages in two areas counts in each. Following Dryer (1989, 1992), a tendency is taken as robust when
  following genera outnumber exception genera in every area with data; for a correlation, when the share of the
  harmonic type is higher in the matching row in every area.
"""

SUMMARY_LEGEND = """
Shares are of scored languages (follows + exceptions). "Consequent elsewhere" is the share of the predicted value
among languages outside the antecedent (for example prepositions among non-VSO languages for U3), which shows how
much of the universal is just the overall frequency of the predicted value. "Areas holding" counts macroareas where
following genera outnumber exception genera. "Correlation areas" (two-way tests only) counts macroareas where the
harmonic type is more frequent in the matching row.
"""

TEXT_FINDINGS = """
## Findings

Holding best (few exceptions, far above the base rate, nearly every macroarea):

- U4 SOV → postpositions: 374 of 385 SOV languages (97%) against 11% postpositions elsewhere; 199 genera to 7, all
  six areas. Its mirror, the verb–object correlation D1, is the cleanest pattern in WALS: OV + Po 472, VO + Pr 454,
  against 14 OV + Pr and 41 VO + Po (94%; 90% of genera; direction holds in 6 of 6 areas).
- U1 subject before object: 1,147 of 1,187 languages with a dominant order (97%); 40 exceptions (25 VOS, 11 OVS,
  4 OSV) in 28 genera.
- U24 prenominal relative clause → postpositions or Adj–N: 128 languages, no exception, against 38% for the same
  outcome in languages with only postnominal relatives.
- U2 adposition ~ genitive (92%; fails only in Australia, 6 genera to 8), U18a Adj–N → Dem–N (91% against 28% elsewhere), U21a Adj–Degree → N–Adj (93%
  against 39%). Small samples but no counterexample or one: U5 (24 of 25), U45 (42 of 43), P3 colour terms (30 of 30).

Phonology and lexicon: P2 (nasal consonants) 555 of 567 languages (98%); 7 of the 12 without nasals are in South
America. P1 (voiced fricatives → voiced plosives) 81% against 51% plosive voicing elsewhere, with 38 exceptions
in 30 genera. P3 (separate 'blue' → separate 'red' and 'yellow') 30 of 30, on a 120-language sample.

Holding worst:

- D4, OV ~ Adj–N, is the control and fails as Dryer (1988) showed: 60% harmonic by languages, 48% by genera, the
  direction holds in only 2 of 6 areas. Adjective order is independent of verb–object order.
- U21 in full (Adj–Degree → N–Adj and VO) gets 57%; its VO half alone gets 60% (50% of genera, 2 of 6 areas). Degree
  words follow adjective order, not verb order.
- Question particles: U9 (initial ~ prepositions, final ~ postpositions) 59%, D6 54%. Final particles are common
  in VO languages (154 VO + final against 81 VO + initial), so the "harmonic" share is low, though the direction
  still holds in 5 of 6 areas.
- U7 (SOV → obliques before V) 65%, with 11 of 39 exceptions from Mande (S-O-V-X order). U12a ("always" initial
  wh-phrases in VSO) 71%: 19 exceptions, 8 Eastern Sudanic (Nilotic, Surmic) and 7 Oceanic.
- Strong-looking but empty: U36 gender → number scores 92%, but 91% of languages without gender also mark plural;
  U17 VSO → N–Adj scores 75% against 71% N–Adj in the other orders. U10 even runs backwards: second-position
  question particles are more common in VSO languages (8 of 45, 18%) than elsewhere (6%).

Effect of the genus control:

- Counting genera widens the gap between strong and weak tendencies. Strong ones barely move (any-counting:
  U4 97% → 97%, U2 92% → 91%, U18a 91% → 90%, U38 93% → 93%, U24 100%). Weak ones drop 8 to 12 points, because
  their following languages come from a few large genera while the exceptions are spread out: U17 75% → 66%,
  U21b 60% → 50%, D4 60% → 48%, D3 82% → 73%, U10 82% → 73%. U3 also drops (93% → 85%): its 76 following
  languages fall into 33 genera, its 6 exceptions into 6. U7 rises (65% → 70%) because its 11 Mande exceptions
  sit in two genera.
- Majority-counting gives about the same picture, a few points kinder where genera are split (U41 78%, D2 85%).
- The macroarea split adds more than the genus count. U3 fails in South America (3 VSO + postposition genera
  against 2), U17 ties in North America (8 genera to 8: Salish, Wakashan, Tsimshianic, Mayan and others with
  Adj–N), and Australia breaks the verb–object correlations D2, D3, D5 and U2, where both rows are small and
  word order is free.

Clearest figures:

1. U1: bar chart of the six basic orders (SOV 564, SVO 488, VSO 95, VOS 25, OVS 11, OSV 4; 189 with no dominant
   order).
2. Two 2×2 grids side by side: OV/VO × postpositions/prepositions (472 / 14 / 41 / 454) and OV/VO × Adj–N/N–Adj
   (216 / 332 / 114 / 456). One strong correlation, one with none.
3. Share of the predicted value inside the antecedent against outside it: U3 (93% vs 44%), U4 (97% vs 11%),
   U17 (75% vs 71%), U36 (92% vs 91%). Shows that a high share alone does not make a universal.
"""

TEXT_UNTESTABLE = """
### Greenberg universals WALS cannot test directly

- U6 (VSO has SVO as an alternative order): 81B lists only languages with two dominant orders, not alternatives.
- U8, U13–U16, U19, U23, U25, U26, U28, U29, U31–U35, U37, U39, U40, U42, U44: no WALS feature covers the
  construction (intonation, conditional clauses, auxiliaries, apposition, pronominal objects, derivation, agreement,
  dual and trial, case and number affix order). U44 cannot be read off 44A, whose value 4 lumps gender in the first
  and in the second person.
- U20 (order of demonstrative, numeral and adjective): WALS codes each modifier only against the noun (87A, 88A,
  89A). The relative order of the three when they are on the same side of the noun is not coded. Dryer (2018,
  Language 94) and Cinque (2005) give those counts.
- U22 (comparative order and adpositions): 121A codes the type of comparative construction, not the order of
  adjective, marker and standard.
"""

TEXT_DRYER = """
Dryer (1992, "The Greenbergian word order correlations", Language 68) tests which element pairs pattern with verb
and object, counting genera per macroarea. WALS also gives three of the crossings as ready-made features (95A, 96A,
97A), coded by Dryer himself. The table below compares them with a plain cross of 83A and the single features;
small differences come from languages coded in one but not the other and from Dryer's handling of mixed types
("Other").
"""

TEXT_CAVEATS = """
## Caveats

- Samples differ per feature. 81A covers 1,376 languages, 85A 1,184, 98A only 190 and 30A 257; a test can only use
  languages coded for both features, so joint samples range from about 100 to 1,100. Small joint samples (U38, U41b,
  U36, U43, U45, P3) give rough figures.
- "No dominant order" and similar values (mixed, both orders, no adpositions) are left out of the shares. A
  different choice would lower every share a little. They are visible as italic cells in each table.
- WALS codes the dominant or most frequent order, not every order a language allows. Greenberg often stated
  universals over alternative orders ("as the only construction or as an alternate", "some or all adverbs"). Where
  WALS has a feature for alternatives (90B for relative clauses) it is used; elsewhere the test is stricter or looser
  than Greenberg's wording, as noted per test.
- Several tests are approximations (U7, U10, U11, U30, U38, U43): the WALS feature is close to, not identical with,
  what Greenberg described. Each section says how.
- Sample bias. WALS over-represents well-described languages and some regions (Europe, Papua New Guinea, Australia
  are densely sampled; parts of South America and Africa thinly). Large families (Niger-Congo, Austronesian,
  Indo-European, Trans-New Guinea) contribute many related languages, which is why the genus counts matter. Genus
  counting removes most of the dependence between close relatives but not between neighbouring languages that
  borrowed word order from each other; the macroarea split addresses that only coarsely.
- Greenberg's own 1963 sample had 30 languages. Statements he called "always" are rarely exceptionless in a
  sample of 1,000; the numbers here measure how close each comes.
- The CLDF export is a 2020 snapshot of WALS Online 2013 data; individual codings may have been revised in the
  literature since.
"""


if __name__ == "__main__":
    main(sys.argv)
