# Other counts of sound change

Sources that count sound changes or the processes behind them, and what they found. Page numbers are print pages unless marked. "Secondary" marks a figure not seen in the original: it comes from the work named or from search excerpts.

## Sources that count sound changes

| Source | What it counts | Size | Form and licence | Used here |
|---|---|---|---|---|
| Index Diachronica v.10.2 (31 March 2016), compiled by the forum user Pogostick Man from Zompist Bulletin Board threads (from 2003) and the KneeQuickie wiki | Lists of changes, one section per stage ("Latin to French"), with the contributor and usually a source | 9,201 change lines in 811 sections (whole file) | LaTeX and PDF, CC BY-NC-SA 3.0 (its §2). chridd's Unicode conversion splits out the sound before, the sound after and the context: chridd/diachronica, commit 0d8a979 (2022-01-30), with no licence of its own; chridd "do[es]n't claim copyright on the modified versions" | Code only: `sound_change_counts.py` builds `results/counts.md` from it, and the file is not stored here |
| Index Diachronica Redux (bradrn, GitHub) | The same idea, with sources, in Brassica notation | 3 change files (Austronesian, Bantu, Papuan; 12 KB), 67 languoids; last push 2024-11-14 | BSD-3 | No: too small |
| Kümmel 2007, *Konsonantenwandel* (Reichert, 482 pp.) | A catalogue of consonant changes with languages and conditions | Mostly Indo-European, Semitic and Uralic (secondary) | Book, no database | No. Its frequency judgements are qualitative, such as "seldom" and "very unusual" (secondary, through Honeybone's 2009 review in *Diachronica*); Garrett & Johnson 2013 note that its "coverage is restricted to a few language families" |
| UniDia (Ben Hamed & Flavier 2009, "UNIDIA: A database for deriving diachronic universals", *Historical Linguistics 2007*, CILT 308) | Sound changes, searchable by phonetic criteria and mapped on trees | About 3,750 changes in about 190 languages, mostly Bantu, Sinitic and Daic (secondary, from a search summary) | Web database with a contributor login; not opened | No |
| DiACL (Carling et al. 2018, *PLoS ONE*) | Lexicon and morphosyntax, 500 languages of 18 families | | Open | No: no sound changes |
| BDPROTO (Marsico et al. 2018; Moran, Grossman & Verkerk 2021, *Language Resources and Evaluation* 55) | Phoneme inventories of 257 ancient and reconstructed languages | | Open | No: inventories, not changes |
| Brown, Holman & Wichmann 2013, *Language* 89(1): 4–29 | 692 recurrent sound correspondences in ASJP's 40-item lists for over half the world's languages, 582 of them involving consonants (secondary, from search excerpts) | | Appendix not reached | No: a correspondence has no direction, so it can't tell k > tʃ from tʃ > k |
| List 2019 (*Computational Linguistics* 45) and Lexibank | Correspondence patterns in aligned wordlists | | CLDF, open | No: no direction, one family at a time |
| Mixtec Sound Change Database (Auderset & Campbell 2024, *Journal of Open Humanities Data* 10: 24) | 252 changes (133 vowel, 119 consonant) coded present or absent in 105 Mixtec varieties | One family | TSV, CC BY-SA 4.0, [doi.org/10.5281/zenodo.10630996](https://doi.org/10.5281/zenodo.10630996) | No: one family |
| Metathesis in Language 2.0 (Hume, Ohio State University) | "All reported cases of metathesis" | 117 languages, 27 families | JSON on the site, no licence stated | Counted by hand, below |
| AlloPhon (Bybee & Easterday 2019; Kapatsinski, Easterday & Bybee 2020) | Allophonic processes in a stratified sample | 81 languages, "over 800 processes" | Not public as far as seen | No |

A search of CLDF, Lexibank and Zenodo for another database of sound changes found none with directed data across families.

## Published counts

### Palatalization

Bateman, Nicoleta. 2007. *A crosslinguistic investigation of palatalization.* PhD dissertation, University of California, San Diego. Read in full. It counts present-day alternations, morphological and phonological, not historical changes.

- Sample: 117 languages from 86 genera (App. A1), following Dryer's (1989) sampling by genus; 58 have palatalization and 59 don't (p. 36, Table 2.1). With palatalization by area: Africa 18 of 25, Australia and New Guinea 6 of 16, Eurasia 15 of 34, Austronesia 4 of 19, North America 10 of 13, South America 5 of 10. 56 enter the detailed analysis (p. 39). The sample depends on the grammars available, and South America is thin.
- Full palatalization in 45 languages or dialects (Table 2.3, p. 44; p. 45): coronals only 27 (54%), dorsals only 9 (18%), coronals and dorsals 12 (24%), labials, always with coronals and dorsals, 2 (4%: Moldavian Romanian, Tswana). "Labial consonants never palatalize, fully or secondarily, to the exclusion of coronal and/or dorsal consonants" (p. 86). "coronals are the most common targets of palatalization" (p. 21).
- Secondary palatalization in 32 languages (Table 2.4, p. 50): dorsals only 9, coronals only 7, both 3, labials involved 16, in 10 of them with every place.
- Outcomes (Table 2.5, p. 57; p. 59): t, d and k, ɡ usually give tʃ, dʒ; in purely phonological palatalization k, ɡ more often give c, ɟ.
- Triggers: "50 languages have i, 25 languages have e, 19 languages have j" (p. 66). All but six use i; no language has e as its only trigger; high back vowels trigger it in 4 languages, on coronals only (Table 2.6, p. 68). A lower front vowel that triggers it implies that a higher one does (p. 64).
- Chen's (1973) hierarchy, dorsal before coronal before labial, is contradicted (pp. 21, 48).

Bhat 1978, "A general study of palatalization", *Universals of Human Language* 2 (secondary, through Bateman 2007: 15–18). About 120 languages, with a broader definition. Full palatalization of labials is "very rare" (Bhat p. 70); velars are fronted by any front vowel, apicals and labials raised by high vowels or j (pp. 51–56); velar stops "usually" become affricates (pp. 71–72); rounding doesn't affect triggering (p. 61).

Not read: Bateman 2011 (*Language and Linguistics Compass* 5(8): 588–602), Kochetov 2011 (*Blackwell Companion to Phonology*, ch. 71), Guion 1998 (*Phonetica* 55; experiments, no count), Chang, Plauché & Ohala 2001. None of those seen counts k > tʃ against tʃ > k.

### Debuccalization

O'Brien, Jeremy. 2012. *An experimental approach to debuccalization and supplementary gestures.* PhD dissertation, University of California, Santa Cruz. Read in full. A list of examples rather than a sample, compiled from Lavoie 1996, Gurevich 2004 and de Lacy 2002 (p. 7), with historical and present-day cases mixed. Rows: to h 30 (Tables 1.1–1.2, pp. 8–9; s > h in Proto-Greek, Sanskrit, Spanish, Irish and Japanese; x > h in Navajo, Páez, Babine and Middle Chinese; p > h in Kannada and Japanese), to ɦ 2 (Table 1.3), to ʔ 19, mostly a k or t in the coda (Table 1.4, p. 10); 13 historical cases from Lass 1976 (Table 1.5, p. 12). Lavoie (1996: 290) as quoted on p. 15: "Fricatives usually become [h] … All of the segments that debuccalized to glottal stops were stops to begin with." O'Brien: "voiceless sounds debuccalize much more frequently than voiced sounds".

### Metathesis

Metathesis in Language 2.0 (Hume, Ohio State University; metathesisinlanguage.osu.edu; `languages/languages.json` read on 2026-11-25, SHA-256 beginning `ae5a4cdb`). It claims "all reported cases", "as inclusive as possible", and that "Metathesis is relatively uncommon." A hand count gives 117 languages in 27 families (Indo-European 23, Afro-Asiatic 16, Austronesian 16, Niger-Congo 11); consonant and consonant 69, consonant and vowel 50, mixed 11; present-day 76, historical 37, both or unknown 6. It is a catalogue, so it gives no rate.

Not read: Blevins & Garrett 1998 (*Language* 74: 508–556), Blevins & Garrett 2004 (abstract only: four types, perceptual, compensatory, coarticulatory and auditory; no count), Hume 2004 (*Language* 80).

### Lenition and fortition

Kirchner, Robert. 1998. *An effort-based approach to consonant lenition.* PhD dissertation, UCLA (ROA-276; Routledge 2001). A convenience sample of 272 languages with present-day patterns: 107 from a "partial search" of the UCLA library and 165 from Lavoie's (1996) "exhaustive search" of the UC Irvine library (p. 4). Generalizations (p. 4): stops without affrication never lenite to strident fricatives; geminates don't lenite without degeminating; lenition between vowels is a case of lenition between open segments. No asymmetry by place: "all the logical possibilities are attested" (pp. 6–7, Table 1-1). Lenition at the end of a word, Table 1-2 (14 rows), and in a coda inside a word, Table 1-3 (5 rows), the latter "somewhat less frequent" (p. 8, n. 4). The appendix (pp. 303ff.) lists all 272 languages.

Gurevich, Naomi. 2004. *Lenition and contrast.* Routledge (secondary, through Frigeni's review in LINGUIST List 17.105, 2006): "230 such phonetic processes in 153 languages" (p. 3); "212 of 230 processes are not neutralizing (92%)"; spirantization is "the best-represented weakening process"; all 18 neutralizing cases are Slavic voicing assimilation.

Bybee, Joan & Easterday, Shelece. 2019. Consonant strengthening. *Linguistic Typology* 23(2): 263–302. Abstract only: allophonic processes in "a diverse sample of 81 languages"; weakening is more frequent than strengthening; "strengthening … is largely restricted to palatal and labial glides" and "does not appear to be the simple inverse of weakening."

Kapatsinski, Vsevolod, Easterday, Shelece & Bybee, Joan. 2020. Vowel reduction: a usage-based perspective. *Italian Journal of Linguistics* 32(1): 19–44. Read. AlloPhon has "over 800 processes from 81 languages" (p. 19). Vowel devoicing in 11 languages (p. 28); deletion of unstressed vowels of every quality in 8, of some vowels in 5 more (p. 29); found nowhere: lowering below mid, fronting or backing past central, voicing of voiceless vowels (pp. 26, 31). Earlier samples were "heavily skewed towards Slavic and Romance" (p. 25).

Not read: Lavoie 2001, Honeybone 2008, Foulkes 1997 (*Language and Speech* 40, on p > f > h), Ferguson 1990 ("From esses to aitches"). No count of the paths p > f > h > ∅ or t > θ > h, or of s > h against h > s, was found in print.

### Final devoicing and final voicing

Kiparsky, Paul. 2006. The amphichronic program vs. Evolutionary Phonology. *Theoretical Linguistics* 32(2): 217–236. Preprint read, with its own page numbers. Blevins 2006 offered five systems with voicing at the end of a word or in a coda: Somali, Welsh, Tundra Nenets, Italic *-t > -d and Lezgian (p. 5ff.). Kiparsky reanalyses each without final voicing and calls it "not merely rare but nonexistent in actual languages" (p. 5). He quotes Blevins: final voicing is "predicted to be rare because there is no single documented natural process which would yield" it. No sampled count of final devoicing was found.

Not read: Blevins 2004, Blevins 2006, Yu 2004, Iverson & Salmons 2006 and 2011.

### Direction

Garrett, Andrew & Johnson, Keith. 2013. Phonetic bias in sound change. In Yu, Alan C. L. (ed.), *Origins of sound change*, 51–97. Preprint read, examples (1) and (2). It sets common changes against "nonexistent" ones: "[k] > [tS] before front vowels" against "[tS] > [k] before front vowels"; "intervocalic stop voicing" against "intervocalic stop devoicing"; "[t] > [P] word-finally" against "[P] > [t]". It also lists k > q before front vowels, vowel reduction only in stressed syllables, and metathesis "involving fricatives generally". "[T]he inverse of each of the common changes in (1) is nonexistent." It gives no counts.

### Biases

Kirchner, Lavoie, O'Brien and the metathesis database are convenience samples or catalogues; the metathesis database is 20% Indo-European. Bateman and AlloPhon use balanced samples, and both count present-day processes. The Index Diachronica counts historical changes and is 31% Indo-European.

## Seen only through secondary sources

Bhat 1978; Chen 1973; Lavoie 1996 and 2001; Gurevich 2004; Blevins 2004 and 2006 (as quoted by Kiparsky); Lass 1976 (through O'Brien); Kümmel 2007 (through Honeybone 2009 and Garrett & Johnson 2013); Ben Hamed & Flavier 2009; Brown, Holman & Wichmann 2013.
