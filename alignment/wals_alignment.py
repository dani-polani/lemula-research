"""Counts the WALS alignment features and crosses alignment of case on nouns with other features.

Usage: python3 -I wals_alignment.py <wals cldf dir>
Reads values.csv and codes.csv of the WALS CLDF dataset (v2020.6) and prints Markdown tables.
"""

import csv
import sys
from collections import Counter
from pathlib import Path

COUNTED = ('98A', '99A', '100A', '105A', '107A', '108A')
# Alignment of case on nouns against: pronouns, word order, passive, antipassive.
CROSSED = (('98A', '99A'), ('98A', '81A'), ('98A', '107A'), ('98A', '108A'))


def main(cldf: Path) -> None:
    codes = {row['ID']: row['Name'] for row in csv.DictReader(open(cldf / 'codes.csv', encoding='utf-8'))}
    order = {row['ID']: int(row['Number']) for row in csv.DictReader(open(cldf / 'codes.csv', encoding='utf-8'))}
    values: dict[str, dict[str, str]] = {}
    for row in csv.DictReader(open(cldf / 'values.csv', encoding='utf-8')):
        values.setdefault(row['Parameter_ID'], {})[row['Language_ID']] = row['Code_ID']

    for feature in COUNTED:
        counts = Counter(values[feature].values())
        print(f'## {feature}: {sum(counts.values())} languages\n')
        print('| Value | Languages |\n| --- | ---: |')
        for code in sorted(counts, key=order.get):
            print(f'| {codes[code]} | {counts[code]} |')
        print()

    for rows, columns in CROSSED:
        cross(values, codes, order, rows, columns)


def cross(values: dict[str, dict[str, str]], codes: dict[str, str], order: dict[str, int], rows: str, columns: str) -> None:
    shared = values[rows].keys() & values[columns].keys()
    column_codes = sorted({values[columns][language] for language in shared}, key=order.get)
    print(f'## {rows} by {columns}: {len(shared)} languages\n')
    print(f'| {rows} \\ {columns} | ' + ' | '.join(codes[code] for code in column_codes) + ' |')
    print('| --- |' + ' ---: |' * len(column_codes))
    for row_code in sorted({values[rows][language] for language in shared}, key=order.get):
        cells = [
            sum(values[rows][language] == row_code and values[columns][language] == code for language in shared)
            for code in column_codes
        ]
        print(f'| {codes[row_code]} | ' + ' | '.join(map(str, cells)) + ' |')
    print()


if __name__ == '__main__':
    main(Path(sys.argv[1]))
