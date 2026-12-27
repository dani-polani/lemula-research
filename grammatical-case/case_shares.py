"""Share of each case among the nouns of Universal Dependencies treebanks, case by case.

For the reference page "List of grammatical cases" (each section gives the share of nouns in running text where the
data exist).

Usage:
    python3 -I case_shares.py <ud-dir> <out_md>

<ud-dir> is the ud/ folder fetch.sh fills with the 18 treebanks in TREEBANKS (Universal Dependencies 2.19).
Standard library only. A rerun on the same inputs writes the same file byte for byte.
"""

import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

UD_RELEASE = "2.19"
ALL = ("train", "dev", "test")


@dataclass(frozen=True)
class Treebank:
    language: str
    family: str
    repo: str
    prefix: str
    splits: tuple[str, ...]
    genres: str
    # Values whose general UD name would mislead, after the treebank's documentation: value -> case key.
    renames: tuple[tuple[str, str], ...] = ()


TREEBANKS = [
    Treebank("Finnish", "Uralic", "UD_Finnish-TDT", "fi_tdt", ALL, "news wiki blog legal fiction grammar-examples",
             (("Ins", "instructive"),)),
    Treebank("North Saami", "Uralic", "UD_North_Sami-Giella", "sme_giella", ("train", "test"), "nonfiction news"),
    Treebank("Erzya", "Uralic", "UD_Erzya-JR", "myv_jr", ("train", "test"), "fiction"),
    Treebank("Turkish", "Turkic", "UD_Turkish-BOUN", "tr_boun", ALL, "nonfiction news"),
    Treebank("Uyghur", "Turkic", "UD_Uyghur-UDT", "ug_udt", ALL, "fiction"),
    Treebank("Kazakh", "Turkic", "UD_Kazakh-KTB", "kk_ktb", ("train", "test"), "wiki fiction news"),
    Treebank("Georgian", "Kartvelian", "UD_Georgian-GLC", "ka_glc", ALL, "fiction nonfiction",
             (("Ess", "adverbial"),)),
    Treebank("Armenian (Eastern)", "Indo-European", "UD_Armenian-ArmTDP", "hy_armtdp", ALL,
             "academic blog fiction government grammar-examples legal medical news nonfiction reviews social"),
    Treebank("Kurmanji", "Indo-European", "UD_Kurmanji-MG", "kmr_kurmanji", ("train", "test"), "fiction wiki",
             (("Acc", "oblique"), ("Nom", "direct"), ("Con", "construct"))),
    Treebank("Sanskrit (Vedic)", "Indo-European", "UD_Sanskrit-Vedic", "sa_vedic", ALL, "nonfiction"),
    Treebank("Latin (Seneca, Tacitus)", "Indo-European", "UD_Latin-CIRCSE", "la_circse", ALL, "fiction poetry"),
    Treebank("Latin (charters, 774-897)", "Indo-European", "UD_Latin-LLCT", "la_llct", ALL, "legal"),
    Treebank("Lithuanian", "Indo-European", "UD_Lithuanian-ALKSNIS", "lt_alksnis", ALL,
             "news nonfiction legal fiction"),
    Treebank("Russian", "Indo-European", "UD_Russian-GSD", "ru_gsd", ALL, "wiki"),
    Treebank("Croatian", "Indo-European", "UD_Croatian-SET", "hr_set", ALL, "news web wiki"),
    Treebank("Icelandic", "Indo-European", "UD_Icelandic-Modern", "is_modern", ALL, "nonfiction news"),
    Treebank("German", "Indo-European", "UD_German-GSD", "de_gsd", ALL, "news reviews wiki"),
    Treebank("Romanian", "Indo-European", "UD_Romanian-RRT", "ro_rrt", ALL,
             "wiki legal news fiction medical nonfiction academic"),
]

# UD Case values (https://universaldependencies.org/u/feat/Case.html) and the case key each counts under.
UD_VALUES = {
    "Nom": "nominative", "Acc": "accusative", "Erg": "ergative", "Abs": "absolutive", "Gen": "genitive",
    "Dat": "dative", "Voc": "vocative", "Ins": "instrumental", "Com": "comitative", "Par": "partitive",
    "Ess": "essive", "Tra": "translative", "Abe": "abessive", "Ben": "benefactive", "Equ": "equative",
    "Cau": "causal", "Cmp": "comparative", "Dis": "distributive", "Tem": "temporal", "Loc": "locative",
    "Lat": "lative", "All": "allative", "Abl": "ablative", "Per": "perlative", "Prl": "prolative",
    "Ter": "terminative", "Ine": "inessive", "Ill": "illative", "Ela": "elative", "Sup": "superessive",
    "Sbl": "sublative", "Del": "delative", "Ade": "adessive",
}
# The order of the sections of the reference page, then cases outside its list.
ORDER = [
    "nominative", "accusative", "ergative", "absolutive", "genitive", "dative", "oblique", "direct", "vocative",
    "instrumental", "comitative", "partitive", "essive", "translative", "abessive", "benefactive", "equative",
    "locative", "lative", "allative", "ablative", "prolative", "perlative", "terminative", "inessive", "illative",
    "elative", "superessive", "sublative", "delative", "adessive",
    "instructive", "adverbial", "comparative", "temporal", "causal", "distributive", "construct",
]
SMALL = 3000  # treebanks with fewer nouns carrying Case are marked small


@dataclass
class Counts:
    nouns: int
    cases: Counter  # case key, or "A or B" for one form left ambiguous, -> nouns


def read(directory: Path, bank: Treebank) -> Counts:
    renames = dict(bank.renames)
    counts = Counts(0, Counter())
    for split in bank.splits:
        path = directory / f"{bank.prefix}-ud-{split}.conllu"
        with path.open(encoding="utf-8") as handle:
            for line in handle:
                if line.startswith("#") or not line.strip():
                    continue
                columns = line.rstrip("\n").split("\t")
                if len(columns) != 10:
                    raise ValueError(f"{path.name}: line with {len(columns)} columns")
                if "-" in columns[0] or "." in columns[0] or columns[3] != "NOUN":
                    continue
                counts.nouns += 1
                value = next((pair[5:] for pair in columns[5].split("|") if pair.startswith("Case=")), None)
                if value is None:
                    continue
                keys = []
                for part in value.split(","):
                    if part in renames:
                        keys.append(renames[part])
                    elif part in UD_VALUES:
                        keys.append(UD_VALUES[part])
                    else:
                        raise ValueError(f"{path.name}: unknown case value {part!r}")
                counts.cases[" or ".join(keys)] += 1
    return counts


def pct(part: int, whole: int) -> str:
    share = 100 * part / whole
    if share >= 10:
        return f"{share:.0f}%"
    if share >= 1:
        return f"{share:.1f}%"
    if share >= 0.1:
        return f"{share:.2f}%"
    return "<0.1%"


def main() -> None:
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    directory, out_path = Path(sys.argv[1]), Path(sys.argv[2])
    data = [(bank, read(directory, bank)) for bank in TREEBANKS]

    out = [
        "# Share of each case among the nouns of Universal Dependencies treebanks",
        "",
        f"Generated by `case_shares.py` from Universal Dependencies {UD_RELEASE}; do not edit by hand. Counted:",
        "syntactic words tagged NOUN (common nouns) by their Case feature; proper nouns, pronouns, adjectives and",
        "determiners are left out. A share is of the nouns that carry a Case feature in that treebank. Rank 1 is the",
        "commonest case of the treebank. Treebanks with fewer than"
        f" {SMALL:,} nouns carrying Case are marked *small*: read their rare cases as present, not as rates.",
        "Values renamed after the treebank's documentation: Finnish Ins is the instructive, Georgian Ess the",
        "adverbial, Kurmanji Acc the oblique and Nom the direct case, Kurmanji Con the construct (ezafe).",
        "A form the treebank leaves ambiguous between two cases ('A or B') is listed under both, marked.",
        "",
        "## Treebanks",
        "",
        "| Language | Family | Treebank | Genres | Nouns | Nouns with Case | Case values |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for bank, counts in data:
        with_case = sum(counts.cases.values())
        size = " (small)" if with_case < SMALL else ""
        out.append(f"| {bank.language} | {bank.family} | {bank.repo} | {bank.genres} | {counts.nouns:,} | "
                   f"{with_case:,}{size} | {len(counts.cases)} |")
    out += ["", "All 18 treebanks are CC BY-SA 4.0. Every case value found is listed below.", ""]

    ranks = {}
    for bank, counts in data:
        ordered = sorted(counts.cases.items(), key=lambda item: (-item[1], item[0]))
        ranks[bank.repo] = {key: (rank, len(ordered)) for rank, (key, _) in enumerate(ordered, start=1)}

    seen = {part for _, counts in data for key in counts.cases for part in key.split(" or ")}
    for case in [c for c in ORDER if c in seen] + sorted(seen - set(ORDER)):
        rows = []
        for bank, counts in data:
            with_case = sum(counts.cases.values())
            for key, nouns in counts.cases.items():
                if case not in key.split(" or "):
                    continue
                rank, of = ranks[bank.repo][key]
                note = f"one form for {key}" if " or " in key else ""
                if with_case < SMALL:
                    note = "; ".join(filter(None, [note, "small"]))
                rows.append((nouns / with_case, bank.language, nouns, with_case, rank, of, note))
        rows.sort(key=lambda row: -row[0])
        out += [f"## {case}", "", "| Language | Nouns | Share | Rank | Note |", "| --- | --- | --- | --- | --- |"]
        for _, language, nouns, with_case, rank, of, note in rows:
            out.append(f"| {language} | {nouns:,} | {pct(nouns, with_case)} | {rank} of {of} | {note} |")
        out.append("")
    out_path.write_text("\n".join(out) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
