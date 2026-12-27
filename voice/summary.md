# Voice and valency: counts from WALS and Grambank

A hand-written summary of the counts. Every number here comes from the two generated files in `results/`:

- `wals-voice.md`: WALS chapters 106–111, sample overlaps, per-feature counts by value, genus and macroarea, the
  48 antipassive languages with their alignment codes, all cross-tabulations.
- `grambank-voice.md`: every Grambank voice and valency feature, macroarea shares, crosses with flagging, and
  Grambank against WALS on shared languages.

Method: a language counts when it is coded for the feature; WALS genus control counts a genus in every cell where it
has a language ("any") and also by the value most of its languages have ("majority", ties shared); creoles, pidgins
and sign languages count one genus per language. Grambank has no genera, so its control unit is the Glottolog family
(isolates count alone). Macroarea checks count the areas where the expected direction holds at the genus (family)
level. Fisher's exact test is added as a rough guide only; it treats languages and genera as independent, which they
are not.

## How common each construction is

WALS (each chapter has its own sample):

| Feature | Present | Share of languages | Share of genera (majority) | Sample |
| --- | --- | --- | --- | --- |
| 106A non-iconic reciprocal construction | 159 | 91% | 89% | 175 |
| 107A passive | 162 | 43% | 41% | 373 |
| 108A antipassive | 48 | 25% | 23% | 194 |
| 109A applicative | 83 | 45% | 46% | 183 |
| 110A periphrastic causative | 118 | no "absent" value | | 118 |
| 111A morphological causative | 278 | 90% | 87% | 310 |
| 111A morphological or compound causative | 287 | 93% | 92% | 310 |

- Reciprocals (106A): of the 159 languages with one, 99 (62%) keep it distinct from the reflexive, 44 (28%) use
  the reflexive form, 16 (10%) have both. Eurasia has one language of 47 with only a reflexive-type reciprocal;
  North and South America have 14 of 35 and 13 of 34.
- Antipassives (108A): 30 oblique-patient, 18 implicit-patient. Of the 40 also coded for productivity (108B), 24
  are productive (60%), 14 partly, 2 not.
- Applicatives (109A): 71 of the 83 can apply a benefactive; 47 (57%) also or only apply other roles (instrument
  17, locative 18, both 12; 109B).
- Periphrastic causatives (110A): purposive type only 68 (58%), sequential only 35 (30%), both 15 (13%).
- Nonperiphrastic causatives (111A): morphological only 254, compound only 9, both 24, neither 23.

Grambank (2,393 languages, dialects left out; sample = languages answered yes or no):

| Feature | Yes | Sample | Share | Families, majority share |
| --- | --- | --- | --- | --- |
| GB114 or GB305 reflexive, bound or free | 1,453 | 1,738 | 84% | 88% |
| GB115 or GB306 reciprocal, bound or free | 1,375 | 1,709 | 80% | 83% |
| GB155 causative affix or clitic | 1,445 | 1,993 | 73% | 71% |
| GB113 intransitive-to-transitive affix (causative, applicative and similar) | 1,267 | 1,816 | 70% | 67% |
| GB147 or GB302 passive, bound or free | 925 | 1,621 | 57% | 54% |
| GB147 bound passive | 799 | 1,874 | 43% | 41% |
| GB302 free passive (particle or auxiliary) | 163 | 1,557 | 10% | 4% |
| GB114 bound reflexive | 844 | 1,909 | 44% | 54% |
| GB115 bound reciprocal | 1,098 | 1,901 | 58% | 61% |
| GB103 or GB104 applicative, benefactive or instrumental | 756 | 1,965 | 38% | 44% |
| GB103 benefactive applicative | 670 | 1,982 | 34% | 39% |
| GB104 instrumental applicative | 307 | 1,923 | 16% | 15% |
| GB401 class of patient-labile verbs | 229 | 817 | 28% | 27% |
| GB124 productive noun incorporation | 261 | 1,607 | 16% | 19% |
| GB148 or GB303 antipassive, bound or free | 165 | 1,432 | 12% | 12% |
| GB148 bound antipassive | 160 | 1,754 | 9% | 8% |
| GB303 free antipassive | 5 | 1,480 | 0.3% | 0% |
| GB149 inverse marked on the verb | 92 | 1,904 | 5% | 8% |
| GB156 causative from a 'say' verb | 60 | 1,746 | 3% | 6% |

- Agent phrase: of 645 languages with a passive and coded for GB304, 448 (69%) can express the agent.
- Grambank has no feature for a middle, an anticausative marker or a periphrastic causative. GB147 and GB302 count
  "mediopassives, anticausatives and the sort" as passives; GB401 (patient-labile verbs) is the nearest feature
  for an unmarked anticausative alternation, and only a third of the languages are coded for it.
- Left out: GB116 (classificatory verbs, partly by incorporated nouns) and GB400 (person neutralised in some voice,
  tense or mood), which do not ask about a voice construction.

## Where they occur

- Passive (WALS 107A): Eurasia 62%, Africa 61%, North America 48%, South America 42%, Papunesia 15% (8% of
  genera), Australia 15% (4 of 26). Grambank shows the same shape: Papunesia 36% of languages but 10% of families,
  since Austronesian carries most of it; Australia 43% of 46 languages, 32% of families.
- Antipassive (WALS 108A): Australia 9 of 17 (53%), North America 16 of 33 (48%), Eurasia 21% (Caucasus, Chukchi,
  Greenlandic), Papunesia 15%, Africa 12%, South America 2 of 20. Grambank: Australia 36%, North America 24%,
  Papunesia 14%, Africa 7%, Eurasia 4%. In Grambank, 45 of the 165 antipassive languages are Austronesian, 13
  Pama-Nyungan, 12 Mayan.
- Applicative (WALS 109A): Papunesia 69%, North America 68%, Africa 65%, Australia 47%, South America 29%, Eurasia
  16%. Grambank: North America 65%, Africa 51%, Eurasia 14%.
- Inverse (Grambank): North America 16%, South America 15%, under 3% in Africa, Eurasia and Papunesia.
- Noun incorporation (Grambank): South America 33%, Papunesia and North America 27%, Africa 3%.
- Causatives are near-universal everywhere: no macroarea falls below 86% of languages in WALS 111A.

## Antipassive and ergative alignment

WALS, share of languages with an antipassive (108A):

| Alignment | Languages | Genera, majority | Fisher p (languages / genera) | Macroareas holding |
| --- | --- | --- | --- | --- |
| 98A case on nouns: ergative | 10 / 24 (42%) | 9 / 23 (39%) | 0.002 / 0.001 | 4 of 5 |
| 98A case on nouns: accusative | 3 / 41 (7%) | 2 / 39 (5%) | | |
| 100A verbal person marking: ergative | 9 / 11 (82%) | 8 / 10 (80%) | < 0.001 / < 0.001 | 5 of 5 |
| 100A verbal person marking: accusative | 10 / 77 (13%) | 9 / 67 (13%) | | |
| Ergative in 98A or 100A | 17 / 33 (52%) | 15 / 31 (48%) | < 0.001 / < 0.001 | 6 of 6 |
| Accusative, neither ergative | 5 / 82 (6%) | 4 / 71 (6%) | | |
| Base rate, all languages in the 98A or 100A cross | 31 / 158 (20%) | 25 / 136 (18%) | | |

- The link sits in the oblique-patient type. Oblique-patient antipassive: ergative 13 of 33 (39%), accusative 0 of
  82, all six macroareas. Implicit-patient antipassive: ergative 4 of 33 (12%), accusative 5 of 82 (6%), p = 0.28;
  no link. The five accusative languages with an antipassive (Cahuilla, Comanche, Lango, Lavukaleve, Mangarrayi)
  all have the implicit-patient type.
- Genus control changes almost nothing: the 48 antipassive languages fall in 36 genera, and shares move by at most
  four points. Neutral languages sit below the base rate (12% against 17% in 98A).
- Grambank points the same way with a weaker contrast (antipassive, bound or free):

| Flagging | Languages | Families, majority | Fisher p (languages / families) | Macroareas holding |
| --- | --- | --- | --- | --- |
| Ergative only | 26 / 130 (20%) | 8.5 / 38 (22%) | < 0.001 / 0.002 | 3 of 5 |
| Accusative only | 27 / 425 (6%) | 3 / 77 (4%) | | |
| Both (split) | 18 / 92 (20%) | 7.5 / 31 (24%) | | |
| Neither (neutral only) | 45 / 511 (9%) | 8.5 / 93 (9%) | | |

  Bound marker alone (GB148): 18% against 5%. Papunesia and Australia break the direction at the family level,
  on very few families (Australia 0 of 4 against 0 of 3).
- Why Grambank's contrast is weaker: GB148 needs a productive bound marker on the verb, and in practice takes "any
  intransitivizing marker that is not, or not only, a reflexive, reciprocal, passive, or anticausative marker".
  On the 105 languages in both datasets, they agree on 79%. WALS has 15 antipassives Grambank does not, 10 of them in
  Polinsky's ergative column or coded ergative in WALS (Archi, Basque, Chechen, Halkomelem, Kabardian, Lak,
  Mangarrayi, Sanuma, Tsez, Wardaman); Grambank has 7 WALS lacks (Ainu,
  Apurinã, Karo Batak, Fijian, Hungarian, Lingala, Nivkh). Grambank keeps fewer antipassives in ergative languages
  and adds some in accusative and neutral ones.

## Passive and accusative alignment

WALS, share of languages with a passive (107A):

| Alignment | Languages | Genera, majority | Fisher p (languages / genera) | Macroareas holding |
| --- | --- | --- | --- | --- |
| 98A case on nouns: accusative | 37 / 52 (71%) | 36 / 49 (73%) | < 0.001 / < 0.001 | 4 of 5 |
| 98A case on nouns: ergative | 7 / 32 (22%) | 6.5 / 31 (21%) | | |
| 98A neutral | 42 / 97 (43%) | 35 / 87 (40%) | | |
| 100A verbal person marking: accusative | 98 / 209 (47%) | 67 / 155 (43%) | 1.000 / 1.000 | 1 of 5 |
| 100A verbal person marking: ergative | 9 / 19 (47%) | 7 / 17 (41%) | | |
| Accusative in 98A or 100A, neither ergative | 106 / 215 (49%) | 72.5 / 158 (46%) | 0.055 / 0.047 | 3 of 6 |
| Ergative in 98A or 100A | 16 / 48 (33%) | 12.5 / 43 (29%) | | |
| Base rate, 98A cross | 92 / 188 (49%) | 79 / 168 (47%) | | |

- The link holds for case on nouns and survives genus control, but verbal person marking shows none, and the wider
  "ergative anywhere" grouping is borderline and holds in only half the areas. The passive link is weaker and less
  consistent than the antipassive link.
- Grambank (passive, bound or free): accusative-only flagging 273 of 455 (60%), ergative only 52 of 143 (36%),
  p < 0.001 on languages; by family 56% against 39%, p = 0.08, 3 of 6 areas. Grouped as any ergative against
  accusative without ergative: 60% against 39% of languages, families 56% against 39% (p = 0.04), 5 of 6 areas.
  Bound passive alone (GB147): 48% against 33%, families 50% against 35% (p = 0.13).
- WALS and Grambank agree on the passive for 80% of 223 shared languages. Grambank says yes more often (59% against
  53% of those languages): it counts mediopassives and anticausatives, which Siewierska excludes. Among the 29
  "WALS no, Grambank yes" languages the largest groups are Austronesian (5), Pano-Tacanan (3), Austro-Asiatic and
  Oto-Manguean (2 each); 16 languages are "WALS yes, Grambank no" (full lists in `grambank-voice.md`).

## Other crosses

- Passive by antipassive: no relation. WALS: antipassive in 16% of passive languages against 23% of the rest
  (158 languages, p = 0.24, 3 of 6 areas). Grambank: 14% against 7% of languages, but 15% against 10% of families
  (p = 0.31). The two datasets even point in opposite directions. Antipassives co-occur with passives freely: 12
  WALS languages have both.
- Applicative by antipassive: WALS 27% against 15% (176 languages, p = 0.06; genera 26% against 16%, p = 0.15; 4 of
  6 areas). Grambank 16% against 8% of languages, families 13% against 10% (p = 0.67). A weak tendency at most;
  too thin to report as a pattern.
- WALS 109A against Grambank applicatives: 81% agreement on 127 languages. WALS 111A against GB155 causative
  affixes: 87% on 229.

## What the WALS chapters say

Polinsky, chapter 108 (wals.info/chapter/108), section 3, "The antipassive construction and ergativity": she
notes that some researchers "insist on the link between the antipassive and ergativity" (Silverstein 1976, Dixon
1979, Spencer 1991) while others hold that "the antipassive is not limited to ergative languages". Her Table 1
"lists all the languages of the sample with antipassives; it shows no principled correlation between ergativity
and the antipassive. The transitive/antipassive alternation is simply more visible in an ergative language, where
it typically involves a change in subject case marking from ergative to absolutive."

- Table 1 itself puts 31 of the 48 under "Ergative" and 17 under "Accusative". Her "Accusative" column means
  "not ergative": of its 14 languages with WALS alignment codes, 4 are accusative, 7 neutral, active or
  hierarchical, and 3 are coded ergative in WALS (Canela and Chamorro in 100A, Sanuma in 98A). Mangarrayi is in her
  ergative column, but WALS codes it accusative in both 98A and 100A.
- In her own table, 23 of the 30 oblique-patient antipassives are in the ergative column (77%), against 8 of the
  18 implicit-patient ones (44%).
- The counts do not support "no principled correlation" read as "no statistical association": with base rates,
  antipassives occur in 42–82% of ergative languages against 6–13% of accusative ones, at both language and genus
  level, in every macroarea with data. They do support the weaker claim that antipassives are not limited to
  ergative languages, and her point about visibility fits the type split: the oblique-patient type, whose case
  change is the visible one, is the one confined to ergative languages; the implicit-patient type is spread
  evenly. The chapter gives Table 1 without base rates, which is how a clear association reads as none.
- Section 4.1: productive antipassives "show genealogical and areal clustering", in "some Mayan, Salishan,
  Nakh-Daghestanian, Austronesian, and Australian languages". The 108B counts fit (North America 10, Eurasia 6).

Siewierska, chapter 107 (wals.info/chapter/107): the chapter says nothing about alignment. The word "ergative"
appears once, in the debate over whether Philippine focus is "active/passive, ergative/antipassive or even
direct/inverse". So there is no claim to check; the link with case alignment is new from these counts. Her
geography matches the data: passives "occur in 44 % of the languages in the sample", are "most common among the
languages of Eurasia and Africa", and "In New Guinea they seem not to occur at all" (Papunesia 12 of 78, Australia
4 of 26). Her definition of the passive needs five properties, including "some special morphological marking of
the verb". Impersonal passives count, and "Languages with only impersonal passives have been classified as
exhibiting a passive". Anticausatives (middles, mediopassives), inverses and Philippine non-actor focus do not
count.

## Caveats

- Different samples per feature: 107A 373 languages, 111A 310, 108A 194, 109A 183, 106A 175, 110A 118. Crosses use
  only the overlap: 98A × 108A 142, 100A × 108A 158, 107A × 108A 158, 109A × 108A 176, 98A × 107A 188. The
  ergative groups are small (24 languages in 98A × 108A, 11 in 100A × 108A, 32 in 98A × 107A), and per-macroarea
  rows hold 0–9 genera, so the area checks are indicative only.
- WALS samples are convenience samples chosen per chapter. The 108A sample has more ergative languages than the
  107A sample (21% against 13% in the "ergative anywhere" grouping). 17 of the 48 antipassive languages have no
  98A or 100A code, among them famous ergative cases (Dyirbal, Archi, Chechen, Tsez, Mam, Cakchiquel), so the
  crosses leave out more ergative antipassive languages than accusative ones.
- 106A: Maslova and Nedjalkov note that their sample "was designed to include enough languages with non-iconic
  constructions", which may inflate the 91%; they give about 13% without reciprocals for the WALS 100-language
  sample.
- 110A and 111A: Song notes that many sources describe only the morphological causative, so 110A has no "absent"
  value and is not a frequency count, and languages shown with only a morphological causative "may also have
  other means of expressing causation".
- What counts as a passive. WALS 107A: any form, including periphrastic and impersonal passives, verb marking
  required, anticausatives, inverses and Philippine non-actor voice excluded. Grambank: GB147 bound marker on the
  lexical verb, GB302 particle or auxiliary; both count mediopassives and anticausatives.
- What counts as an antipassive. WALS 108A: a derived detransitive construction whose patient is left implicit or
  expressed as an oblique; no dedicated verb marker required (Polinsky lists 21 languages with a dedicated
  marker). Grambank GB148: a productive bound marker on the verb, broad in function; GB303: a free marker (5
  languages). Polinsky's own Table 1 sorts languages by case marking and does not always match WALS 98A/100A.
- Alignment measures differ: WALS 98A is case on full noun phrases, 100A verbal person marking. Grambank GB408 and
  GB409 ask whether any part of the flagging system is accusative or ergative, so split systems count for both.
- Grambank's family control is much coarser than WALS genera: Austronesian is one unit. Fisher p-values ignore
  this non-independence. "Combined" Grambank features drop languages with a "?" on either question (about 300 for
  the antipassive), hence the bound-only checks.
- WALS and Grambank are matched by Glottocode; a Grambank language can match more than one WALS language.
