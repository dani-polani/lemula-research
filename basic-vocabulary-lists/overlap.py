#!/usr/bin/env python3
"""Count which meanings the basic vocabulary lists share, by the concept sets Concepticon links their items to.

Usage:
    python3 -I overlap.py <data-dir> <out_md>

<data-dir> is the directory fetch.sh fills: concepticon/<list>.tsv, sixteen concept lists of Concepticon 3.4.0
(commit 918bc44). Standard library only, no random numbers. A rerun on the same inputs writes the same file byte for
byte.

Units:
    meaning   a Concepticon concept set, after SAME_MEANING joins sets of different width for one basic meaning.
              An item counts by the set Concepticon links it to; an item with no link is left out, and an item linked
              to several sets counts each. CORRECTIONS fixes two links.
    size      the number of meanings a list comes to, which can differ from its number of items.
"""
import csv
import re
import sys

if len(sys.argv) != 3:
    sys.exit(__doc__)
conceptlists = f'{sys.argv[1]}/concepticon'
out = open(sys.argv[2], 'w', encoding='utf-8', newline='\n')


def emit(text):
    print(text, file=out)


# The lists compared with each other: (key, Concepticon list, name in the tables).
BASIC = [
    ('S100', 'Swadesh-1955-100', 'Swadesh 100'),
    ('S207', 'Wiktionary-2003-207', 'Swadesh 207'),
    ('D15', 'Dolgopolsky-1964-15', 'Dolgopolsky 15'),
    ('Y35', 'Yakhontov-1956-35', 'Yakhontov 35'),
    ('G110', 'Kassian-2010-116', 'GLD 110'),
    ('G50', 'Starostin-2010-50', 'GLD 50'),
    ('A40', 'Holman-2008-40', 'ASJP 40'),
    ('LJ', 'Tadmor-2009-100', 'Leipzig–Jakarta'),
    ('U23', 'Pagel-2013-23', 'Ultraconserved 23'),
    ('B210', 'Blust-2008-210', 'ABVD 210'),
    ('CAL', 'Matisoff-1978-200', 'CALMSEA'),
    ('NSM', 'Goddard-2011-63', 'NSM primes'),
]
# The large lists each basic list is checked against. Concepticon links Buck's list and SILCAWL only in
# part (see MAPPING), so they would show meanings as missing that they have.
LARGE = [
    ('IDS', 'Key-2016-1310'),
    ('WOLD', 'Haspelmath-2009-1460'),
]
# Every Concepticon list the article names, for the table of how many items Concepticon links.
MAPPING = [name for _, name, _ in BASIC] + [
    'Buck-1949-1110', 'Key-2016-1310', 'Haspelmath-2009-1460', 'Snider-2004-1700',
]
# The lists that count for the meanings most lists share and the meanings one list alone has. NSM's
# primes answer another question.
COMPARATIVE = ['S100', 'S207', 'D15', 'Y35', 'G110', 'G50', 'A40', 'LJ', 'U23', 'B210', 'CAL']
UNIQUE = COMPARATIVE + ['NSM']
MOST_SHARED = 9

# Concepticon links some items to a narrower or a broader concept set than other lists link the same
# basic meaning to. Each such set counts here as the set on the right.
SAME_MEANING = {
    '310': '1392',  # HEAD LOUSE: louse
    '2648': '1040',  # HAIR (HEAD): hair
    '1896': '1258',  # FINGERNAIL OR TOENAIL: fingernail
    '2128': '1258',  # CLAW OR NAIL: fingernail
    '72': '1258',  # CLAW, Swadesh's item that later lists name "nail" or "fingernail": fingernail
    '1253': '658',  # RAIN (RAINING): rain
    '2108': '658',  # RAINING OR RAIN: rain
    '2125': '857',  # STONE OR ROCK: stone
    '2615': '634',  # FLESH OR MEAT: meat
    '2259': '634',  # FLESH: meat
    '2096': '634',  # ANIMAL OR MEAT, CALMSEA's "meat/animal": meat
    '2121': '1277',  # ARM OR HAND: hand
    '2098': '1301',  # FOOT OR LEG: foot
    '3626': '1410',  # KNOW: know (something)
    '141': '2102',  # BURN (SOMETHING): burn
    '1428': '2102',  # BURNING: burn
    '2613': '763',  # SKIN (HUMAN): skin
    '2127': '763',  # BARK OR SKIN, CALMSEA's "skin/bark": skin
    '1554': '2106',  # MAN: male person
    '2105': '962',  # FEMALE PERSON: woman
    '2099': '1304',  # CHILD, without a sense given: child (young human)
    '1131': '1212',  # WE (INCLUSIVE): we
    '1130': '1212',  # WE (EXCLUSIVE): we
    '2304': '1215',  # THEE (OBLIQUE CASE OF YOU): thou
    '2301': '1209',  # ME: I
    '2303': '1395',  # SPHERICAL (ROUND IN THREE DIMENSIONS): round
    '2302': '1395',  # CIRCULAR (ROUND IN TWO DIMENSIONS): round
    '2305': '2308',  # THIN (OF HAIR AND THREAD): thin
    '2306': '2308',  # THIN (OF LEAF AND CLOTH): thin
    '2249': '2308',  # THIN (OF SHAPE OF OBJECT): thin
    '2483': '1287',  # COLD (OF WEATHER): cold
    '2110': '1232',  # WARM (OF WEATHER): warm
    '2272': '1232',  # HOT OR WARM, Swadesh's "warm (hot)": warm
    '2124': '1586',  # SMELL: smell (perceive)
    '1588': '1444',  # TURN: turn around
    '353': '1433',  # STRIKE: hit
    '2133': '1433',  # STRIKE OR BEAT: hit
    '1094': '1917',  # FASTEN: tie
    '2252': '667',  # PATH, ASJP's name for Swadesh's "road": road
    '2457': '667',  # PATH OR ROAD: road
    '2118': '639',  # MOUNTAIN OR HILL: mountain
    '1625': '1494',  # DEAD, Dolgopolsky's item: die
    '2101': '1494',  # BE DEAD OR DIE: die
    '1269': '1240',  # NO, Dolgopolsky's verbal negation: not
    '2279': '1240',  # NO OR NOT: not
    '2147': '1235',  # WHO OR WHAT, one item in Dolgopolsky's list: who
    '2642': '1211',  # HE OR SHE: he
    '262': '1211',  # HE OR SHE OR IT: he
    '2182': '244',  # LEFT HAND: left
    '2183': '1019',  # RIGHT HAND: right
    '2129': '1402',  # BREAST OR MILK: breast
    '2126': '1247',  # EAR OR HEAR, CALMSEA's "ear/hear": ear
    '2140': '1343',  # DAY OR SUN, CALMSEA's "sun/day": sun
    '2141': '906',  # TREE OR WOOD, CALMSEA's "tree/wood": tree
    '2143': '1203',  # LONG OR TALL: long
    '2109': '1419',  # FEAR OR FRIGHTEN: fear
    '705': '1102',  # GO UP (ASCEND): climb
    '2142': '1519',  # RUN AWAY, CALMSEA's "run/flee": run
    '602': '2486',  # HIDE (CONCEAL): hide
    '1606': '1460',  # INSIDE: in
    '2103': '1847',  # PAINFUL OR SICK: sick
    '3805': '1894',  # SHY OR ASHAMED: ashamed
    '3764': '1292',  # BAD OR EVIL: bad
    '3889': '1432',  # CUT OR HACK: cut
    '3184': '1422',  # BE ALIVE OR LIFE: be alive
    '1282': '323',  # FAT (FROM ANIMALS): fat
    '215': '1411',  # LIE DOWN: lie (rest)
    '2575': '813',  # DO OR MAKE: do
    '2282': '1474',  # SEA OR OCEAN: sea
    '2281': '1086',  # WORKING OR WORK: work
    '2139': '1490',  # MUROID (MOUSE OR RAT), CALMSEA's "rat/rodent": rat
    '1334': '1991',  # GUTS: intestines
    '3223': '1531',  # BRANCH OR TWIG, in IDS and WOLD: branch
    '3311': '666',  # FLOWING BODY OF WATER, IDS and WOLD's "river, stream": river
    '1415': '2271',  # THINK (REFLECT), in IDS and WOLD: think
    '3183': '1407',  # BREATH OR BREATHE, IDS's "breathe, breath": breathe
}

# Items Concepticon links wrongly or only in part, by list and item number.
CORRECTIONS = {
    # The chart's first row holds I and YOU; Concepticon links it to I alone.
    ('Goddard-2011-63', '1'): ['1209', '1215'],
    # "palm" sits among the body parts, between "finger/toe" and "penis"; Concepticon links PALM TREE.
    ('Matisoff-1978-200', '28'): ['1183'],
}

# Names in the tables where Concepticon's gloss would mislead.
LABEL = {
    '1258': 'nail, claw',
    '189': 'body hair',
    '1504': 'fly (insect)',
    '471': 'thigh',
    '1651': 'tear (of the eye)',
    '1801': 'child (kin)',
    '1304': 'child',
    '1991': 'guts, intestines',
    '634': 'meat, flesh',
    '2106': 'man',
    '1209': 'I',
    '1215': 'you (singular)',
    '1494': 'die, dead',
    '667': 'road, path',
    '1411': 'lie (down)',
    '2486': 'hide',
}


glosses = {}


def read(name):
    rows = list(csv.DictReader(open(f'{conceptlists}/{name}.tsv', encoding='utf-8'), delimiter='\t'))
    for row in rows:
        if row['CONCEPTICON_ID']:
            glosses[row['CONCEPTICON_ID']] = row['CONCEPTICON_GLOSS']
    return rows


def concepts(name):
    """The meanings of a Concepticon list, in list order, each once."""
    result = []
    for row in read(name):
        ids = CORRECTIONS.get((name, row['NUMBER']))
        if ids is None:
            ids = [row['CONCEPTICON_ID']] if row['CONCEPTICON_ID'] else []
        for concept_id in ids:
            meaning = SAME_MEANING.get(concept_id, concept_id)
            if meaning not in result:
                result.append(meaning)
    return result


def label(meaning):
    if meaning in LABEL:
        return LABEL[meaning]
    return re.sub(r' \(.*\)$', '', glosses[meaning]).lower()


lists = {}
for key, name, _ in BASIC:
    lists[key] = concepts(name)
for key, name in LARGE:
    lists[key] = concepts(name)
sets = {key: set(meanings) for key, meanings in lists.items()}
names = {key: title for key, _, title in BASIC}

emit('# Basic vocabulary lists: overlap\n')
emit('Generated by `overlap.py` from the Concepticon lists `fetch.sh` downloads; do not edit by hand. '
     'Units and counting rules are described at the top of the script.\n')
emit('## Shared concepts, list by list\n')
emit('| | ' + ' | '.join(title for _, _, title in BASIC) + ' |')
emit('| --- |' + ' --- |' * len(BASIC))
for row_key, _, title in BASIC:
    cells = [f'**{len(sets[row_key])}**' if row_key == key else str(len(sets[row_key] & sets[key])) for key, _, _ in BASIC]
    emit(f'| {title} | ' + ' | '.join(cells) + ' |')

emit('\n## Basic lists in the large lists\n')
emit('| | Concepts | ' + ' | '.join(key for key, _ in LARGE) + ' |')
emit('| --- | ---: |' + ' ---: |' * len(LARGE))
for row_key, _, title in BASIC:
    cells = [str(len(sets[row_key] & sets[key])) for key, _ in LARGE]
    emit(f'| {title} | {len(sets[row_key])} | ' + ' | '.join(cells) + ' |')

emit('\n## Concepts most lists share\n')
counts = {}
for key in COMPARATIVE:
    for meaning in lists[key]:
        counts[meaning] = counts.get(meaning, 0) + 1
order = {}
for key in COMPARATIVE:
    for meaning in lists[key]:
        order.setdefault(meaning, len(order))
emit('| Concept | Lists | Missing from |')
emit('| --- | ---: | --- |')
for meaning in sorted((m for m in counts if counts[m] >= MOST_SHARED), key=lambda m: (-counts[m], label(m))):
    missing = ', '.join(names[key] for key in COMPARATIVE if meaning not in sets[key])
    emit(f'| {label(meaning)} | {counts[meaning]} | {missing or "none"} |')

emit('\n## Concepts one list alone has\n')
emit('| List | Concepts | Examples |')
emit('| --- | ---: | --- |')
for key in UNIQUE:
    others = set().union(*(sets[other] for other in UNIQUE if other != key))
    alone = [meaning for meaning in lists[key] if meaning not in others]
    emit(f'| {names[key]} | {len(alone)} | {", ".join(label(m) for m in alone[:12])}{", …" if len(alone) > 12 else ""} |')

emit('\n## Items Concepticon links\n')
emit('| Concepticon list | Concepts | Linked | Concept sets counted |')
emit('| --- | ---: | ---: | ---: |')
for name in MAPPING:
    rows = read(name)
    linked = sum(1 for row in rows if row['CONCEPTICON_ID'])
    emit(f'| {name} | {len(rows)} | {linked} | {len(concepts(name))} |')
out.close()
