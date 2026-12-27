"""Counts Grambank languages by the alignments of flagging they show anywhere (GB408, GB409, GB410).

Usage: python3 -I grambank_flagging.py <grambank cldf dir>
Reads values.csv and languages.csv of Grambank v1.0.3 and prints Markdown tables.
"""

import csv
import sys
from collections import Counter
from pathlib import Path

FEATURES = {'GB408': 'accusative', 'GB409': 'ergative', 'GB410': 'neutral'}


def main(cldf: Path) -> None:
    levels = {row['ID']: row['level'] for row in csv.DictReader(open(cldf / 'languages.csv', encoding='utf-8'))}
    answers: dict[str, dict[str, str]] = {}
    for row in csv.DictReader(open(cldf / 'values.csv', encoding='utf-8')):
        if row['Parameter_ID'] in FEATURES:
            answers.setdefault(row['Language_ID'], {})[row['Parameter_ID']] = row['Value']

    for scope in ('language', 'all varieties'):
        coded = {
            language: values
            for language, values in answers.items()
            if (scope == 'all varieties' or levels[language] == 'language')
            and all(values.get(feature) in ('0', '1') for feature in FEATURES)
        }
        print(f'## {scope}: {len(coded)} coded on all three features\n')
        print('| Feature | Yes | No |\n| --- | ---: | ---: |')
        for feature, name in FEATURES.items():
            yes = sum(values[feature] == '1' for values in coded.values())
            print(f'| {feature} any {name} flagging | {yes} | {len(coded) - yes} |')
        combinations = Counter(
            ' + '.join(name for feature, name in FEATURES.items() if values[feature] == '1') or 'none'
            for values in coded.values()
        )
        print('\n| Combination | Languages |\n| --- | ---: |')
        for combination, count in combinations.most_common():
            print(f'| {combination} | {count} |')
        print()


if __name__ == '__main__':
    main(Path(sys.argv[1]))
