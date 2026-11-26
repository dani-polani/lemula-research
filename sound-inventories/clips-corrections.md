# CLIPS conlang inventories: corrections

CLIPS lists the inventories of 31 published conlangs in UPSID's ASCII codes ([Ng & Schwendiman Sleight](https://digital.lib.washington.edu/researchworks/handle/1773/50050), data at [SaraBlalockNg/fake-upsid](https://github.com/SaraBlalockNg/fake-upsid)). `inventory_figures.py` converts them to IPA with PHOIBLE's correspondence table. On 2026-11-26 the converted lists were checked against the authors' descriptions and Wikipedia; this file records the result. The script applies it as `CLIPS_CORRECTIONS`, the clear corrections and the variants alike, since PHOIBLE lists phonemes only. One deviation: for Sindarin the script keeps i u iː uː and drops ɪ ʊ ɪː ʊː, which gives the same count in Wikipedia's usual symbols.

The conversion was compared with the raw CLIPS file and is faithful: every error below marked "CLIPS" is already in the raw file. A few symbols come from the conversion itself (Tsolyani `tɬʰ`, Wenedyk `ʈʂ͇`, and the unchecked Syldavian `r͓`, Golic Vulcan `ɛˤ`, Vulcan `ɛ̆`).

Conventions: diphthongs ignored; dental vs alveolar ignored; fine vowel quality ignored unless two qualities are listed as separate phonemes where the source has one. "Variants" are segments the source gives only as allophones, free variants or loan-only sounds. They are not counted as clear errors, but they inflate the counts, so they are listed separately (column "variants" and key `variants` in the JSON).

## Table

| conlang | verdict | add | remove | replace (old→new) | variants (source: allophone / loan only) | source URL(s) | notes |
|---|---|---|---|---|---|---|---|
| atlantean | corrections | u | | | ɪ ɛ ɔ ə | https://en.wikipedia.org/wiki/Atlantean_language | Wikipedia: 5 vowel phonemes, each with a tense (stressed) and lax (unstressed) realization; chart i/ɪ u/ʊ e/ɛ o/ɔ a/ə. CLIPS lists four lax allophones and no u. The five phonemes are not named in prose, so /u/ is read off the chart. Consonants (15) match. |
| aui | not checked | | | | | https://en.wikipedia.org/wiki/AUI_(constructed_language) | Consonants match (19 + Y). Vowels: Wikipedia gives a e i o u, long aː eː iː oː uː, and œ/øː; the 11 nasal vowels are numeral forms outside the 31 elements. CLIPS has lax ɪ ʊ ɛ ɔ instead of long vowels, and its own comment says it coded capital A etc. as centralized vowels, so CLIPS followed a different description. Sources disagree; not picking. |
| barsoomian | not checked | | | | | | No phonology from Burroughs found. The CLIPS list (every segment doubled with a geminate) looks like CLIPS's own construction. |
| brithenig | corrections | l j w u | | | aː ɔː | https://en.wikipedia.org/wiki/Brithenig ; https://www.frathwiki.com/The_Alphabet_in_Brithenig (search snippet only, page blocked) | CLIPS raw has no `l`, `j`, `w`, and has ʊ but no u. Wikipedia's phoneme table lists /l j w/ and /u ʊ/. Length: "stressed vowels are always pronounced long", so aː ɔː are not separate phonemes. ŋ ɬ χ θ ð appear via mutation (Frathwiki gives ll [ɬ], ch [x], th [θ], dd [ð]); I did not count them as errors. CLIPS ʃ is in neither source; not reported. |
| dothraki | corrections | | u | | ħ ɾ ɑ ɛ ɔ | https://en.wikipedia.org/wiki/Dothraki_language | Four vowels /i e o a/; "⟨u⟩ never occurs as a vowel, appearing only after ⟨q⟩, and only in names". h ~ ħ and r ~ ɾ are one phoneme each; ɛ ɔ ɑ are realizations of /e o a/ after /q/. Consonants (22) otherwise match. |
| dni | corrections | o | | | | https://en.wikibooks.org/wiki/D%27ni/Alphabet_and_Phonology | Fan grammar based on Cyan's materials. o is one of the basic vowel letters (letter 16). CLIPS coded it as the diphthong oʊ, so it disappeared when diphthongs were removed. Consonants (24, with ʔ) match. |
| draconic | not checked | | | | | | Could not identify which Draconic CLIPS used. |
| eskayan | corrections | l u dʒ | dz ə | dz→dʒ | | https://en.wikipedia.org/wiki/Eskayan_language ; https://en.wikipedia.org/wiki/Cebuano_language | CLIPS's Eskayan list is a copy of its own `boholano_visayan` list. Wikipedia: Eskayan "shares all the same phonemes as Visayan-Boholano", including Boholano /dʒ/, and has /l/ (clusters /sl/, /lkd/; ⟨ll⟩ = /lj/). Cebuano has /l/ and /u/ (a i u), no schwa. Possibly also /j/ (Cebuano has it; Boholano often turns it into dʒ), not added. CLIPS tʃ (loans) and ɹ for the tap are left alone. |
| esperanto | corrections | dʒ t | dz | dz→dʒ | | https://en.wikipedia.org/wiki/Esperanto_phonology | Confirmed. CLIPS raw has no `t` and no `dZ` (and lists `x` twice). dz appears in Wikipedia's table only in parentheses as a marginal affricate (Wennergren: a d+z sequence); x is parenthesized too. No /w/: ŭ occurs only in diphthongs. |
| furbish | not checked | | | | | | No phonology source. |
| golic_volcan | not checked | | | | | https://www.omniglot.com/conscripts/vulcan.htm (charts are images) | Thin sources. ɛˤ is a conversion of CLIPS `E9`. |
| interlingua | ok | | | | | https://en.wikipedia.org/wiki/Interlingua | Pronunciation is loosely fixed: ts/tʃ for c, ʃ/k/tʃ for ch, (d)ʒ for -age, h may be silent. CLIPS's affricates fit the tolerated variants. Wikipedia writes r as a trill; CLIPS ɾ is a minor symbol choice. |
| ithkuil_revised | corrections | f ʔ iː eː oː uː ɛ | ʔʼ i e o u ɜ | ʔʼ→ʔ, i→iː, e→eː, o→oː, u→uː, ɜ→ɛ | | https://ithkuil.net/01_phonology.html | Source: 45 consonants, 13 vowels. CLIPS raw has no `f`. Glottal stop is coded `?'` (an ejective glottal). The four long vowels î ê ô û [iː eː oː uː] are coded without length, so they look like plain i e o u. ɜ stands for e [ɛ] (symbol only; UPSID `3` used for ɛ). r as ɽ matches the source ("apico-alveolar retroflex flap/trill"). |
| klingon | corrections | tʰ | | | | https://en.wikipedia.org/wiki/Klingon_language | Confirmed. 21 consonants; t is /tʰ/ (as p /pʰ/, q /qʰ/). CLIPS raw has no t. |
| laadan | corrections | ɛ | ɜ | ɜ→ɛ | | https://en.wikipedia.org/wiki/L%C3%A1adan | Symbol only: e is /ɛ/; CLIPS used UPSID `3`. Otherwise all 13 consonants and 5 vowels match. |
| loglan | corrections | | tʃ dʒ e ɔ | | j w | https://en.wikipedia.org/wiki/Loglan | No affricates (C /ʃ/, J /ʒ/). Seven vowels I W(/y/) U E(/ɛ/) Y(/ə/) O(/o/) A; CLIPS lists both e and ɛ, both o and ɔ. j w are I and U before vowels. With these changes the count is 26, Wikipedia's full set. |
| lojban | ok | | | | | https://en.wikipedia.org/wiki/Lojban | 19 consonants including ' /h/ and . /ʔ/ (Wikipedia lists /ʔ/ in the table); 6 vowels with e /ɛ/. |
| navi | corrections | | r | | ʊ | https://en.wikipedia.org/wiki/Na%27vi_language | Single r is a flap [ɾ]. CLIPS's `r` sits among the vowels in the raw list: it is the trilled pseudovowel rr [r̩] (and ll [l̩] merged with l). If you count pseudovowels, add r̩ and l̩ instead of just removing r. Wikipedia gives u as [u] ~ [ʊ]. The raw CLIPS list loses i through a Python bug (`'EI''i'` concatenates); the converted list has i, which is correct. |
| quenya | corrections | r̥ | | | | https://en.wikipedia.org/wiki/Quenya | "The clusters ⟨hl⟩ and ⟨hr⟩ are realised as [ɬ] and [r̥]." CLIPS has ɬ but not r̥. Vowels (10) match. Wikipedia lists x as its own consonant, ç and ʍ as dialectal; CLIPS's choices are consistent with that. |
| sindarin | corrections | aː r̥ | i u ɪː ʊː | | | https://en.wikipedia.org/wiki/Sindarin | CLIPS raw lists `y:` twice and no `a:` (typo). Wikipedia vowels: short ɪ ʏ ʊ ɛ ɔ a, long iː yː uː ɛː ɔː aː. CLIPS lists both i and ɪ, both u and ʊ, plus ɪː ʊː, which the source does not have. Consonants: rh [r̥] missing (lh [ɬ] is present). |
| old_sindarin | not checked | | | | | https://eldamo.org/content/language-pages/lang-os.html (no inventory on page) | CLIPS's list is its Sindarin list plus one vowel (œ), with the same missing aː. It does not look like an independent description. |
| syldavian | not checked | | | | | | No usable source. `r͓` is a conversion of CLIPS `"rF`. |
| talossan | not checked | | | | | https://wiki.talossa.com/Dals_Recomendăs_sür_el_Glheþ_Talossan (blocked by bot protection) | |
| teonaht | not checked | | | | | https://en.wikipedia.org/wiki/Teonaht (no phonology section) | |
| toki_pona | ok | | | | | https://en.wikipedia.org/wiki/Toki_Pona | 9 consonants, 5 vowels. |
| tsolyani | corrections | ʒ ø ə ɔ tɬ | ɯ tɬʰ | tɬʰ→tɬ | | https://en.wikipedia.org/wiki/Tsolyani_language | Vowels: i, y ~ ɯ (ü), u, e, ø ~ ɤ (ö), ə ~ ɜ (ë), o, a, ɔ ~ ɒ (å). CLIPS has y and ɯ (one phoneme) and lacks ö, ë, å. zh /ʒ/ missing. tl is /tɬ/; the ʰ comes from converting CLIPS `thlF`. Wikipedia puts ps ks bz dz dɬ ɡz in parentheses (marginal); CLIPS has all but dɬ, left as is. |
| valyrian | corrections | | χ | | ʒ j w ɾ θ x | https://en.wikipedia.org/wiki/Valyrian_languages | High Valyrian. χ is not in the source. ⟨j⟩ is one phoneme "dʒ ~ ʒ ~ j", CLIPS lists all three. "v ~ w" is one phoneme. ɾ appears only in a sample transcription. "θ ⟨th⟩ and x ⟨kh⟩ are not native … but are present in some loanwords." Remaining 32 match the source. |
| verdurian | corrections | | r | | | https://www.zompist.com/vergram.html | Creator's grammar: r is a flap [ɾ], ř is [ʀ]; there is no trill. CLIPS raw lists `r`, `r[` and `R`. h is silent in the standard dialect (CLIPS omits it, fine). CLIPS œ for ö [ø] is vowel quality, not reported. |
| volapuk | corrections | | θ | | dz dʒ z ʒ ɑ ɔ æ ð ŋ | https://en.wikipedia.org/wiki/Volap%C3%BCk | θ is not in the inventory. Voiced dz dʒ z ʒ are the voiced realizations of z c s j after voiced consonants. a ~ ɑ, o ~ ɔ, ä = ɛ ~ æ (CLIPS lists both ɛ and æ). ð and ŋ come from the extra letters for foreign names. Core inventory: 8 vowels, 19 consonants (w and r are later additions). |
| vulcan | not checked | | | | | https://www.omniglot.com/conscripts/vulcan.htm (charts are images) | Thin sources. ɛ̆ is a conversion of CLIPS `ES`. |
| wenedyk | corrections | ʂ dʑ ʈʂ | ʈʂ͇ | ʈʂ͇→ʈʂ | ŋ ɣ ɣʲ xʲ | https://en.wikipedia.org/wiki/Wenedyk ; https://en.wikipedia.org/wiki/Polish_phonology | "Pronunciation is exactly as in Polish"; the alphabet includes sz and dź. CLIPS has ʐ but no ʂ, tɕ but no dʑ (its second `dz` is probably meant as dź). ʈʂ͇ is a conversion of CLIPS `t.0`; ʈʂ matches the existing ɖʐ. ŋ ɣ ɣʲ xʲ are Polish allophones; kʲ ɡʲ are marginal phonemes in Polish, left as is. |

Totals: 21 checked (3 ok, 18 with corrections), 10 not checked.

## Reliability

CLIPS is usable for rough comparisons but not as a phoneme-accurate dataset: of the 21 conlangs that could
be checked, only Toki Pona, Lojban and Interlingua came out clean. Most errors are clerical, such as dropped core
phonemes (Esperanto t, Klingon tʰ, Ithkuil f, Brithenig l, Sindarin aː), a list copied from the parent
language (Eskayan from Boholano Visayan) and lost vowel length (Ithkuil). Allophones and loan sounds are
also often listed as phonemes (Volapük, Valyrian, Dothraki, Atlantean), which inflates those counts by
4 to 10 segments; after the corrections most totals move by 1 or 2, and Volapük, Valyrian and Dothraki
drop to 27, 32 and 26 once variants are removed.

```json
{
  "atlantean": {"add": ["u"], "remove": [], "variants": ["ɪ", "ɛ", "ɔ", "ə"]},
  "brithenig": {"add": ["l", "j", "w", "u"], "remove": [], "variants": ["aː", "ɔː"]},
  "dothraki": {"add": [], "remove": ["u"], "variants": ["ħ", "ɾ", "ɑ", "ɛ", "ɔ"]},
  "dni": {"add": ["o"], "remove": []},
  "eskayan": {"add": ["l", "u", "dʒ"], "remove": ["dz", "ə"]},
  "esperanto": {"add": ["dʒ", "t"], "remove": ["dz"]},
  "ithkuil_revised": {"add": ["f", "ʔ", "iː", "eː", "oː", "uː", "ɛ"], "remove": ["ʔʼ", "i", "e", "o", "u", "ɜ"]},
  "klingon": {"add": ["tʰ"], "remove": []},
  "laadan": {"add": ["ɛ"], "remove": ["ɜ"]},
  "loglan": {"add": [], "remove": ["tʃ", "dʒ", "e", "ɔ"], "variants": ["j", "w"]},
  "navi": {"add": [], "remove": ["r"], "variants": ["ʊ"]},
  "quenya": {"add": ["r̥"], "remove": []},
  "sindarin": {"add": ["aː", "r̥"], "remove": ["i", "u", "ɪː", "ʊː"]},
  "tsolyani": {"add": ["ʒ", "ø", "ə", "ɔ", "tɬ"], "remove": ["ɯ", "tɬʰ"]},
  "valyrian": {"add": [], "remove": ["χ"], "variants": ["ʒ", "j", "w", "ɾ", "θ", "x"]},
  "verdurian": {"add": [], "remove": ["r"]},
  "volapuk": {"add": [], "remove": ["θ"], "variants": ["dz", "dʒ", "z", "ʒ", "ɑ", "ɔ", "æ", "ð", "ŋ"]},
  "wenedyk": {"add": ["ʂ", "dʑ", "ʈʂ"], "remove": ["ʈʂ͇"], "variants": ["ŋ", "ɣ", "ɣʲ", "xʲ"]}
}
```

`add` and `remove` are the clear corrections (a replacement is a remove plus an add). `variants` lists
segments that stay in the CLIPS list but that the source gives only as allophones, free variants or
loan-only sounds; drop them too if you want strictly phonemic counts.
