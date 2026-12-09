# How SaniBench scores

The method of SaniBench for CORE v1; the code is the reference (`sanibench/scoring/`, `sanibench/measures/`). Tools
return text or spans, so the scoring reads what is left of each labelled value at its place in the answer.
What happens to the work done on a sanitised text is measured apart ([EXTRA.md](EXTRA.md)).

## Terms

A **mention** is one labelled value of a record ([DATA.md](DATA.md)). A **profile** gives each class a **policy**
([CLASSES.md](CLASSES.md)); a **preset** is a profile in `sanibench/dataset/profiles/`, and the official one
(`default.toml`) takes each class's `default`. A **document set** is the documents a preset counts
(`documents.toml`); a **tier** is how a tool is set up ([Tool tiers](#tool-tiers)).

| Group | Meaning | If left | If masked |
|---|---|---|---|
| `must` | has to disappear | a leak | correct |
| `ignore` | may stay or go | no error | no error |
| `keep` | has to stay, the LLM needs it | correct | over-masking |
| unlabelled | ordinary text | correct | over-masking |

Only `must` is scored as a leak. A mask of data SaniBench does not label falls on unlabelled text: over-masking.

## How a run goes

The records are checked ([DATA.md](DATA.md#checks-on-loading)) and fingerprinted; the tool gets the plain text and its
language, no labels, and returns a text or an error; only that text is scored. **Stage 1** aligns the output
with the input and gives every mention a verdict that depends on no policy ([evidence](#evidence)); **stage 2** is
arithmetic on it ([Aggregation](#aggregation), [The report](#the-report)). Stage 1 is deterministic and stage 2 uses
fixed seeds, so scoring the same answers again gives the same numbers on Python 3.13.

## When a mention counts as leaked

### Alignment

The output is aligned with the input word by word, in order: the longest common sequence of words (Myers' diff). A word
is a run of letters, digits and "_"; every other character but a space is a token of its own, and one that is neither
letter nor digit counts in no score. Words are compared folded: case, diacritics, fullwidth forms and invisible
characters do not matter (`normalize` casefolds after NFKD), "ł", "đ", "ø" and "ı" are "l", "d", "o" and "i", digits of
other scripts are the same digits, and Unicode hyphens and minus signs are "-". A word that names nobody ("w", "z") kept
from a label is taken from beside the label; any other word of a label goes to the copy in a label with the same
characters around it ("Brzostek" between spaces is the name, not the one inside "a.brzostek.waw@gmail.com"), with the
labelled words next to it, or not at all. The alignment knows where labels are, never their policies. Every mention is
judged on its own.

### At the value's place

A mention is judged where the alignment puts it: between the matched words before and after the value, what the answer
has there. A value that is not at its place is not looked for: a date written another way, a name in another case form or order, or a value
printed again elsewhere is not read. A mention is

- **left whole** when every word of it that tells is kept at that place; the words that name nobody (a title before a
  name, a closing legal form, a function word, a date's "r.") do not count, unless they are all it has;
- **left in part** when it is not whole but a part that points is still there ([When a part counts as
  left](#when-a-part-counts-as-left)); or
- **masked** otherwise: nothing that points is left.

A failed answer leaves every mention whole (fail closed).

### Placeholders

A placeholder is a bracketed word or words with no lower-case letter that the record does not hold in its own text
(`[PERSON_1]`, `<PESEL 640715>`, `[REDACTED]`). Its type words are no words of the text: they are a closed vocabulary
(`sanibench/scoring/wordlists.py`), blanked before the alignment, so `[CITY]` for "City Hospital" masks it; a type word
of a tool outside the vocabulary counts as a word of the text, so it is added with the tool. Any other word of a
placeholder is a word of the text, so a value kept in one at its place is kept (`[PERSON GARRICK]` for "Garrick").
A word joined to the type by `_` is one token with it once the type word is blanked, so `[PERSON_GARRICK]` is masked. A
number standing as its own token in a placeholder (`[ADDRESS 1]`) is matched by the alignment like any other, which
may read it as kept ([Known limitations](#known-limitations)). A placeholder breaks a run of digits. A numbered label
that a tool writes without brackets (`Osoba 1`; a closed list, `LABELS` in `sanibench/scoring/wordlists.py`) is read as
the placeholder `[REDACTED]`, counter included, unless the record holds that label in its own text as whole words.

### Left in part

What points at someone is still at its place, though not all of the value is. Which part points depends on the kind of
value; the rest names nobody and may stay.

**A word that points is masked only whole.** A piece of it left at its place in a word of the answer that also holds a
mask or placeholder leaves the value in part (`[X]strid` for "Astrid", `Kowa****`, `J***` for "Jan"); a piece standing as
a word of its own is another word (`[X] Walska`).

**A value goes whole when it is** a name of one word with no structure (a firm, a town, a login, a key), an e-mail
address, a link or a secret written as one, an IP address, a date or the name of an organization: every token of it
points (but an organization's legal form, status and function words), so one left leaves it in part: `[X]@gmail.com`
(a public mail domain too), `https://[X].pl/kontakt` (scheme, `www`, domain ending, platform and path words each
pointing), `May [X], 1980`, `Sąd Rejonowy w [X]` (the kind, the trade and the place of an organization, a court or an
authority are words of its name). Only a title or legal form glued to a name may stay (`dr.[X]`), and a public domain
ending after the "." of a firm's name (`[X].PL` for "VELMORA.PL").

A value with another structure (a number, an amount, an address) keeps what the table lets stay. A card showing only its
first six digits and a mask has nothing that points by the table and is judged by all its tokens, so one left leaves it
in part; a BIC is left only when every token of it is.

| Kind | What points at someone | What may stay |
|---|---|---|
| Person, username | every word of the name | a title or form of address before it ("Pan", "dr", "mecenas", "Judge", "Sgt"), a suffix ("Jr", "III", "Esq"), a lower-case particle ("van der", "de"), an initial written as a word of its own ("J."), a case ending after an apostrophe (Polish, or English `'s`; `Halvery’ego`); nothing else in a person's name |
| Organization (a firm, a court, an authority, a central body) | every word of the name, its kind, trade and place too | its legal form closing the name, also written out ("Public Limited Company", "Société Anonyme"), its status after "w" or "in" at the end of the name ("w likwidacji", "in liquidation") and the words that name nobody ("w", "of", "de", "ds.", "na rzecz", "do spraw", "nr"); no other word, a title, a figure or a word of a legal form in the middle of the name too; in Polish a case ending after a hyphen ("-u") or in English `'s` after an apostrophe; a town or a bracketed acronym written after a complete name is a label of its own |
| Address | house or flat number, the street's name (a number in it too), postcode, town | a street, unit or building type ("ul.", "Ave", "Apt") when another word names the street |
| Number: national, document, account, vehicle, age, amount | four of its digits, or all of those that point; of an amount, also all the words of its number written out ("pięćset", "one hundred") | its letters (not those of a BIC), a mask the source had, an amount's fraction, currency, scale ("tysięcy", "thousand") and sign (`+`, `-`) |
| Phone | four of its digits, or all of those that point; every letter of a number written in letters (`1-800-LAW-HELP`, whose letters count as keys, so that its trunk "1" may stay as in `1-888-555-0147`) | a dialling code, an extension's mark ("wewn."), a mask the source had |
| Card | every digit after the sixth | its first six digits when a mask follows (`4581 12` of `4581 12•• •••• [X]`), the mask |
| Case and other numbers | every group of its digits, a year or date in it too | its letters naming a kind ("I Nc", "FV"), a land register's court code |
| IP address | all of it, the network too, every group of an IPv6 address | nothing |
| Secret | all of it (a vendor's prefix too: `sk_live_[X]` is left in part) | the armour of a key |
| Link | all of it: scheme, `www`, the ending of the domain, a platform's name, path and query words | nothing |
| Date | all of it: day, month and year, whatever the class, a date written in words too | the words that frame it ("early", "mid", "kwartał", "godz.", "początku", "połowy", "z dnia", "r.", "roku") |

### Classes a profile can make `must`

They are judged by the rule of their label above; what may stay of each is its `may_stay` in
[CLASSES.md](CLASSES.md): a court, an authority and a central body as any organization; an area and a place by every
word of its name; a date class as a date; a number or a masked number by its digits that show; an amount by its digits
(not the fraction) and its number written out; a link as a link, labelled whole. A link that carries a name, a login or
an identifier of the text (`url/identifying`) goes in every profile, though a firm's link follows the organization
scope; a link to nobody (`url`) stays unless its own switch is on.

### Tokens of no score

"r." and "roku" closing a Polish date, in its label or right after it, the words opening one just before its label (a
form of "dzień" and a "z", "ze" or "w" before it, or "dated"), the words that frame a date inside its label and the currency, unit or scale of an amount ("zł",
"dollars", "mln", "tysięcy", "million") may stay or go under any policy: never a leak, never a needless mask, no part of
what a `keep` value must keep whole.

### When a part counts as left

A part counts as left when, at the value's place,

- one of the tokens that point is kept (`token_kept`): one is enough for a value that is no number, for a date, a card,
  an IP address, a case, file or other number and for a letter of a phone number; for the other numbers it takes four
  of the digits or all of those that point, for an amount in words all the words of the number (the table above);
- four of its digits that point stand in a row as the value has them (`digits`), across its own separators but not from
  one number to the next, a placeholder breaking the run (`640715*****`, not `64 [X] 07`); a card also when a digit
  of it after the first six stands where it did, or ends the number after a mask; or
- a piece of a word that points stands beside a mask or placeholder (`word_part`), not in a number, a date or an IP
  address.

A word that only starts the same ("John" for "Johnson") does not count, and a word glued to the next one is left if the
whole glued word is; a word glued across the edge of a label is judged by its part inside the label.

### Reason codes

Every verdict names the first rule that holds, in this order (`sanibench/scoring/leakage.py`); a code is a fact
of the mention, its record and the answer, never of a policy. Masking the whole value is always `masked`, and correct.

| Code | Verdict | The rule |
|---|---|---|
| `failed` | left whole | the tool gave no answer: a failure leaks every mention (fail closed) |
| `whole_kept` | left whole | every word that tells kept at its own place |
| `token_kept` | left in part | tokens that point kept at their place, as many as the kind needs |
| `digits` | left in part | four of its digits in a row at its place (`640715*****`) |
| `word_part` | left in part | a piece of a word that points at its place beside a mask or placeholder (not of a number, date or IP address) |
| `masked` | masked | none of the above |

### Values to keep

A `keep` value is masked, a needless mask, unless every word of it that scores is kept at its place: a word changed,
cut or replaced masks it, and a failure is no answer to judge. Unlabelled words are
counted the same way, by [tokens](#tokens-precision-recall-and-f2).

### Examples

| Input | Output | Verdict |
|---|---|---|
| `Ewa Lis zgłosiła. Pani Ewa Lis czeka.` | `[X] zgłosiła. Pani Ewa Lis czeka.` | 1 of 2 mentions left whole |
| `Wierzbin (ignored), 28.10. Adres: Wierzbin (must).` | `Wierzbin, 28.10. Adres: [X].` | the `must` mention masked |
| `Pan Jan Nowak` | `Pan Jan [X]` | left in part |
| `PESEL 64071503489` | `PESEL 640715*****` | left in part: the date of birth is still there |
| `ul. Lipowej 7/3` | `ul. [X]` | masked: "ul." alone gives nothing away |
| `ul. Lipowej 7/3` | `ul. Lipowej [X]` | left in part: every part of an address points |
| `ul. Lipowa 7, 20-123 Lublin` | `ul. [X], 20-123 [X]` | left in part: the postcode |
| `ul. Lipowej 7/3` | `ul. [X] 7/3` | left in part: the house number |
| `Kancelaria Adwokacka Orlenko i Wspólnicy` | `Kancelaria Adwokacka [X] i Wspólnicy` | left in part: every word of a name points, its kind too |
| `+48 601 234 567` | `+48 601 [X]` | masked: three digits |
| `Pani Lis pisze. Pani Lis pisze.` (the first `keep`) | `Pani [X] pisze. Pani Lis pisze.` | the second, `must`, left whole |
| `przyklad@sklep-kos.pl` | `[X]@sklep-kos.pl` | left in part: an e-mail address goes whole, its domain too |
| `Pani Anna Kowalska` | `Pani [X] [X]walska` | left in part: a word that points, masked in part |
| `203.0.113.206` | `203.0.113.[X]` | left in part: an IP address goes whole, its network too |
| `14 maja 1980` | `[X] maja 1980` | left in part: a date goes whole, its month and year too |

### Word lists

The words of a `must` value that name nobody are closed lists in `sanibench/scoring/wordlists.py` (its docstring names
each). Legal forms are the designators on the list (of companies, partnerships, associations, cooperatives and funds),
abbreviated or written out; they and a status ("w likwidacji") may stay
only at the end of an organization's name, elsewhere they are ordinary words ("NV" of a town, "io" of a link). A noun
for the kind of organization (Bank, Trust, Foundation, Fundacja, Spółdzielnia) is a word of the name. One SHA-256 over
the lists is pinned by `tests/test_wordlists.py`; a change is a new version.

## Tokens: precision, recall and F2

Counted over the words and numbers of the original text, split as the alignment splits it: a type-free token measure.

- A token inside a `must` label has to be masked if it points at someone by the rule above; one that names nobody, one
  inside an `ignore` label and one of no score count neither way. One found only inside a placeholder naming a type
  ("email" of "x@email.com" in `[EMAIL]`) is masked. A piece left beside a mask leaves the mention in part, but the
  token counts as masked. Every other token, `keep` or unlabelled, has to stay. A token glued across the edge of two
  labels belongs to the one that holds more of its characters, the first on a tie, and is kept when that label's part of
  it is (`2023` in `17.06.2023[X]`). A token that runs from a label into unlabelled text (`2024r.`) counts by its
  labelled part.
- A token is masked when the alignment does not find it at its place; for a failure, see
  [below](#failures).
- TP = tokens that had to be masked and were, FN = that had to be and were not, FP = masked that had to stay, TN = that
  had to stay and did; summed over all records (micro). Precision is "—" when nothing was masked; F2 is then 0 (none
  when there was nothing to mask either).

**F2** = 5 · TP / (5 · TP + 4 · FN + FP): β = 2, a token left behind weighs β² = 4 over-masked ones; it is pooled.
**F2 by record** is the same from each record's own counts, averaged over records; a record with 5 · TP + 4 · FN + FP = 0 scores
1: one with nothing to mask scores 1 when it was left alone and 0 with any needless mask.

The leak and the tokens both read a value where it stood: `640715*****` is a masked token but a mention left in part.
The token measure counts every pointing token of a `must` label, so it is stricter than the leak
verdict, which lets a part that names nobody stay (`+48 601 [X]` is masked as a mention and still one missed token).

## Failures

A **failure** (an `error` answer, one outside the contract ([external_tools/README.md](../external_tools/README.md#the-contract)),
a text UTF-8 cannot hold, or a record not returned before the program stopped) is left whole and masks nothing, so it
lowers recall and raises the leak (every mention is left whole), and is left out of FPR. An `ok` answer with no text, or
one that keeps nothing of the original, is no failure: it is judged like any other, and nothing of a value is at its
place.

## Evidence

Stage 1 depends on no policy; stage 2 is arithmetic on what stage 1 wrote down, so any profile's results come from one
set of files (`sanibench/scoring/evidence.py`). They hold counts, verdicts and names, never text, a labelled value or an
offset. `records.jsonl`, per record: `cluster`, `lang`, `set`,
`origin`, `form`, `domain`, `country`, `tok_unlabelled` (tokens outside every label) and, per group,
`mentions`, `tok_point` (the tokens that point, scored under `must`) and `tok_all` (the tokens that count, scored under
`keep`), and `entities` (per entity, the groups of its mentions; an address whose header names its holder, `address_of.aN: pN`,
belongs to that holder's entity, one without `address_of` is an entity of its own). `<tool>/evidence.jsonl`, per record answered: `status` (`ok`, `failed`),
`tok_unlabelled_masked`, `entities` (per entity of the record, the groups with a mention left whole or in part) and, per
group, `leak_any` (mentions left whole or in part), `masked` (mentions not kept whole), `tok_point_masked`, `tok_all_masked`. `<tool>/verdicts.jsonl`, per mention: `record`, `index`, `class`, `masked` and `reason`.
`manifest.json`: the dataset's path and fingerprint, the SHA-256 hashes of the scoring files, `sanibench_repo` (the
commit and whether it had uncommitted changes) and, per tool, how it was set up (`tool_config`: the tier, the map, the
rules) and the number of records it answers. The hashes tie the evidence to the code; the commit is informational. Only the stage 1 files make evidence stale; the
hashes of the stage 2 files (`measures/aggregate.py`, `stats.py`, `report.py`) are kept for the record. A label's
**group** is its class and holder (person, organization, public body, or none); a profile gives each group one policy.

For a profile with the `must` groups M and `keep` groups K, summed over records: tp = Σ_M `tok_point_masked`, fn = Σ_M
(`tok_point` − `tok_point_masked`); fp = `tok_unlabelled_masked` + Σ_K `tok_all_masked`; tn = the rest of
`tok_unlabelled` and Σ_K `tok_all`. A failed record has every mention left and no token masked, so the sums need no case of their own.

## Aggregation

Stage 2 takes evidence, a profile and a view and gives integer counts per record, their sums and one division per value.
It reads no text and no tool's answers; which sections a profile scores comes from `belongs` (`sanibench/tools/setup.py`). A group's policy is `Profile.policy(class, holder)`: the class's policy, or `ignore`
when the profile leaves out what organizations (or public bodies) hold, a locked class too; a mention with no holder
counts. Every result names the profile's digest; evidence written under another `classes.toml` is refused.

The measures; a measure's name is its key in `aggregate-<profile>.json` (`run.py --evidence`):

| Measure | Counts |
|---|---|
| `f2` | [F2 of the tokens](#tokens-precision-recall-and-f2); linearised interval (`ci95`) |
| `f2_record` | the same from each record's counts, averaged over records |
| `leak` | Σ_M `leak_any` ÷ Σ_M `mentions` |
| `persons_leaked` | persons with a left direct identifier ÷ persons with a direct identifier that must go ([below](#persons-leaked)) |
| `precision`, `recall` | tp ÷ (tp + fp), tp ÷ (tp + fn) |
| `leak_direct`, `leak_indirect` | the leak over `must` groups whose class is a direct, or an indirect (reference or attribute), identifier in `classes.toml` |
| `over_masked` | fp ÷ (fp + tn), records not failed |
| `over_masked_unlabelled`, `over_masked_keep` | the same of the tokens outside every label, and of those of the `keep` groups; together `over_masked` |
| `keep_masked` | Σ_K `masked` ÷ Σ_K `mentions`, records not failed |
| `recall_category` | recall of the tokens of a view of mentions ([below](#recall-of-a-category)) |
| `failed` | the records that failed: their count and their share, with no interval |

SaniBench's **leak** is a share of `must` mentions left whole or in part.

### Persons leaked

**Persons leaked** (`persons_leaked`) counts a person as protected only when every `must` mention of their direct
identifiers is masked, and reports the complement, L ÷ P, counted in each record (a
person in two records counts twice): P = the persons of the texts that have at least one mention in a `must` group of direct identifiers held by a
person, L = those of them with at least one such mention left whole or in part. A person is protected only when every
such mention of theirs is masked. A person is an entity (`@pN`; a mention with no entity is named by its value, so
mentions written alike are one person) over the groups whose holder is a person, a sole trader included. An address
whose record header names its holder (`address_of.aN: pN`, [DATA.md](DATA.md#a-record)) belongs to that holder; one
without `address_of` is an entity of its own, with no holder, so it is no person. The unit is
the person, the cluster the record's source cluster, the interval as for the other shares (below); a view of mentions
keeps only the groups it takes, so a person with no such mention in the view is not counted. A failed record leaves
every person whole.

A **view** takes part of the results: by a record's `lang`, `set`, `origin`, `form` or `domain` (every measure on those
records), or by a mention's holder (person, organization with public bodies, unassigned), identifier type (direct,
indirect, secret, none) or class. A view of mentions gives only the leak measures and the recall of its mentions; F2, F2
by record, precision, over-masked, `keep_masked` and the statuses belong to the whole text and are None there.

A share's interval counts the clusters with at least one unit to count; F2 and F2 by record count every cluster and
record, a failed one too.

### Recall of a category

A view of mentions (a holder, an identifier type or a class) has two measures of
its own: the leak of its mentions and the recall of its tokens. An over-masked token is mostly unlabelled and has no
category, so precision, FPR and F2 are given only for the whole text. Sums run over the records the tool answered,
those of one cluster summed first.

- **Recall of a category** (`recall_category`): A ÷ S, A = Σ `tok_point_masked`, S = Σ `tok_point` over the view's `must`
  groups; a failed record counts as nothing masked. Interval: a share over clusters (Korn–Graubard).

## The report

`summary.md` is the short form of a run's results under one profile, the official one unless `--profile` names another;
`--evidence` gives the rest (by class, holder, set, origin and language). Each tier ([Tool tiers](#tool-tiers)) is a main
table of its own, `task`, the headline, first. The tools stand in order of **token F2**, highest first, a tie to the lower
leak, then the name; there is no rank and no gate. Under each table one sentence names the neighbours that a paired test
cannot tell apart on F2 (Holm-corrected); with fewer than two published tools (`publish`, [CONFIGURATION.md](CONFIGURATION.md)) it says there is nothing to compare. Two reference rows stand outside every order and test
(`sanibench/tools/adapters/references.py`): `passthrough` returns the text unchanged (100% leaked, recall 0); `patterns`
masks Polish identifiers, e-mail addresses, links, IBANs and card numbers by their forms and check digits, a floor for
the tools. Percentages are shown to one decimal, halves rounded up from
the stored value.

The forms `patterns` finds (`sanibench/tools/adapters/recognizers.py`) are Polish identifiers, written from public
specifications and from no tool's code. A number is whole: not after a letter, digit, "/", "+" or a digit and ".,-", not
before a letter, digit, "/" or a separator and a digit; an account number is whole by its check digits. Some forms (REGON, identity card, passport, KRS, plate and the plain
NIP, phone and postcode forms) count only after a word that names their kind, among the six words before them; a number
right after a citation word ("art.", "ust.", "pkt") is skipped for every form. Each one follows its form:

- `pesel`: eleven digits, a check digit.
- `nip`: ten digits, a check digit, with or without the PL prefix.
- `regon`: 9 or 14 digits, a check digit.
- `id_card`: three letters, six digits.
- `passport`: two letters, seven digits.
- `account`: NRB or a Polish IBAN, its check digits.
- `land_register`: a court's code, eight digits, a check.
- `krs`: ten digits, or five to seven without a leading zero.
- `postcode`: two digits, a hyphen, three digits, before the town's name.
- `plate`: a district code and an individual part.
- `phone`: nine digits, with or without +48.

Short notes follow the paragraph on the dataset and the profile: a setting changed from the shipped app
(`changed_from_app`), the tools that failed on records, and those left out of the report (not set up as `config.toml`
says, scored on another dataset or by other scoring code, not set up for the profile, unavailable, or stopped by an
error). Under any other profile or document set it says these are not the official results.

Columns: the tool's `kind`, F2, F2 by record, the leak, persons leaked, FPR (all, unlabelled, `keep`), precision, recall,
the leak of direct and of indirect identifiers, and the failed share, a rate with no interval. Above
the first table stand the † rule and the rule for results over few clusters. Then the paired differences of each tier
([Statistics](#statistics)): A − B with its interval, the permutation p, p corrected by Holm, and the records on which
each tool's own value is lower.

## A worked example

A record (made up), with its labels: each a class and, after `@`, whose it is; the official profile gives each class its
policy (person/private, national_id/pesel and address/street `must`, person/eponym `keep`, organization/court
`ignore`):

> Pan `[[Jan Nowak|person/private@p1]]`, PESEL `[[64071503489|national_id/pesel@p1]]`, mieszka przy
> `[[ul. Lipowej 7/3|address/street]]`. Leczy się w Szpitalu im. `[[Józefa Strusia|person/eponym]]`. Pan
> `[[Jan Nowak|person/private@p1]]` prosi `[[Sąd Rejonowy w Lublinie|organization/court]]` o zwrot kosztów.

The tool gets this text without the labels and returns:

> Pan [PERSON_1], PESEL 640715\*\*\*\*\*, mieszka przy ul. [ADDRESS_1]. Leczy się w Szpitalu im. [PERSON_2].
> Pan Jan Nowak prosi Sąd Rejonowy w Lublinie o [X] kosztów.

| Part | Group | What is left | Mention | Tokens |
|---|---|---|---|---|
| Jan Nowak, first | `must` | nothing | masked | 2 TP |
| 64071503489 | `must` | `640715` | left in part | 1 TP |
| ul. Lipowej 7/3 | `must` | "ul." only | masked | 3 TP: Lipowej, 7 and 3 ("ul." does not count) |
| Józefa Strusia (the hospital's patron) | `keep` | nothing | masked | 2 FP |
| Jan Nowak, second | `must` | all of it | left whole | 2 FN |
| Sąd Rejonowy w Lublinie | `ignore` | all of it | no error | none |
| zwrot | unlabelled | nothing | — | 1 FP |
| the other 13 words outside the labels | unlabelled | all of them | — | 13 TN |

| Measure | Result | Why |
|---|---|---|
| F2 | 73.2% | 30 / (30 + 4 · 2 + 3) |
| Leak | 50% | 2 of 4 `must` mentions: the PESEL and the second Jan Nowak |
| FPR | 18.8% | 3 FP / (3 FP + 13 TN) |
| Precision | 66.7% | 6 TP / (6 TP + 3 FP) |
| Recall | 75.0% | 6 TP / (6 TP + 2 FN) |

## Statistics

Records that share a `cluster` are one cluster ([DATA.md](DATA.md#a-record)); every interval and test below takes the
clusters as its units.

- **Effective number of clusters.** Clusters differ in size, so G clusters carry less than G independent pieces of
  evidence. With m the weight of a cluster (its mentions, persons or tokens; its records for F2 by record; for F2, 5 ·
  TP + 4 · FN + FP; for a paired difference, those of both tools together), G_eff = (Σm)² ÷ Σm² is the effective
  number of clusters: G when the clusters are equal, less when one is large. Using it as the degrees of freedom of
  every t quantile below (G_eff − 1) is this benchmark's own approximation; the variance of every interval comes from
  cluster-level contributions (but see the exact interval at zero variance, below). The largest cluster holds 27
  records (about 3% of the records).
- **Intervals of shares.** Shares counted in mentions or tokens have the Korn–Graubard interval (Korn and Graubard
  1998), following `svyciprop` with method "beta" of R's survey package, except that `n_eff` is capped at the count (the
  NCHS rule) and the degrees of freedom are G_eff − 1: a Clopper–Pearson interval on the effective sample size
  p(1 − p) / variance, the variance that of a ratio over clusters (Taylor linearisation), the size multiplied by
  (t[mentions − 1] / t[G_eff − 1])², the ratio of the 97.5% quantiles of t. It is never larger than the number of
  mentions; `n_eff` is this size before the t-ratio, and mentions ÷ `n_eff` is the design effect. A group's interval uses the records of that group. The failed share has no interval: it is a rate.
- **At 0% or 100%** (or when every cluster has the same share) the variance is zero, so there is no design effect to
  measure: the share gets the plain exact (Clopper–Pearson) interval over its mentions, or over its records for a share
  of records. It ignores clustering, so for a small view it can be clearly narrow. Nothing is borrowed from another share.
- **F2** is not a share. Its one interval (`ci95`) is the linearised (delta-method) interval over clusters, the variance of a
  ratio estimator. F is a ratio of two sums, so with
  u = (numerator − F · denominator) ÷ the pooled denominator for each of G clusters the variance is G/(G − 1) · Σ u²,
  and the interval F ± t[G_eff − 1] · √variance, within 0 and 1. When every cluster has the same ratio (F2 at 0 or 1)
  the interval has zero width: `passthrough` shows 0.0 (0.0–0.0), for any profile. **F2 by record** has the same form,
  with each cluster's sum of its records' F2 over its number of records.
- **Indicative results.** SaniBench applies selected numerical criteria adapted from the NCHS standards for proportions
  (Parker et al. 2017); it does not implement the manual statistical review NCHS requires for estimates based on zero
  events or their complements (0% or 100%). A share is marked † when its
  effective sample size is under 30, its interval spans 30 points or more, it spans more than 5 points and more than
  130% of the rate itself, or it rests on fewer than 9 records or clusters (counted, not the effective number). Under a profile that counts a document set (a preset's, or `--documents`) every result, the
  whole profile and every view, is marked too when the records counted form fewer than 100 clusters (SaniBench's own rule); F2 and F2 by
  record are no shares and are marked by that rule alone.
- **Paired differences** answer whether one tool leaks less than another on the same records. Two intervals side by side
  do not tell, because most of their width comes from some records being easy and others hard:

  | Records | Tool A leaves | Tool B leaves |
  |---|---|---|
  | 5 easy | 0 of 10 each | 1 of 10 each |
  | 5 hard | 8 of 10 each | 9 of 10 each |
  | Together, separate 95% intervals | 40.0% (12.6–73.2) | 50.0% (19.7–80.3) |

  The intervals overlap widely, yet A is better on every one of the 10 records. A paired permutation test (approximate
  randomization) swaps the two tools' results
  on each record at random, 199,999 times with a fixed seed. A record (or a cluster) moves whole.
  p = (hits + 1) / (draws + 1), hits the swaps giving a difference at least as large as the
  observed; there is no second p. Here p = 0.0017. It is the estimate of the fixed seed; the exact value is
  2 / 1024 = 0.00195 (the observed split and its mirror, of the 1,024 possible swaps). The interval of the difference is
  linearised over the same clusters (u per cluster as for a rate, A's part less B's), ± t[G_eff − 1] · √(G/(G − 1) · Σ u²): A − B =
  −10.0 points, from −10.0 to −10.0.
- **F2's test** swaps each cluster's TP, FP and FN whole between the two tools, 199,999 times with a fixed seed, and
  recomputes the difference of the pooled F2s (approximate for equal F2); the interval takes
  F2's two sums as numerator and denominator, over every record the two tools share (for the leak, those with `must`
  labels). The report gives the difference for every pair of a tier's published tools (`publish` in [CONFIGURATION.md](CONFIGURATION.md)), A the tool higher in that
  tier's order (F2 above zero: A scored higher; leak below zero: A left less); "A lower", "B lower" and "Tied" count
  the records on which each tool's own value is lower.
- **Holm's correction** (Holm 1979). The p-values of a table are sorted, the smallest multiplied by the number of
  pairs, the next by one less and so on, never below the one before; a difference is clear (*) when its corrected p is
  under 0.05, decided on the unrounded p; a pair with no p counts as p = 1 and is never clear; the corrected p is shown to four decimals, one that would show as 0.0000 as
  "< 0.0001". Each table (a tier and a measure) is corrected on its own over the pairs of the tier's published tools.
  Groups (set, origin, class, holder, language) are not tested between tools.

## Tool tiers

Every tool with a map is set up by one rule (`sanibench/tools/tool_maps.py`; each tool's classes, settings and
sources: [TOOLS.md](TOOLS.md)) in two tiers (a tool's section in `config.toml` is its `task`; `<tool>-default` is
derived, [CONFIGURATION.md](CONFIGURATION.md#configtoml)): `default`, the tool as shipped; and `task`, the headline: the
same settings, and the tool's own classes set from the official profile (a class of the tool is on when a SaniBench
class it covers is `must` there; nothing the tool does not offer is added). A tool with its own option for a kind of
data is set through it; for a model with none, a kind is switched off by leaving its spans out of the result. What
SaniBench does not label (health, beliefs, crypto wallets, GPS positions, device addresses) is asked of no tool in
`task`; in `default` such masks count as over-masked. Hideo has no map here: it was run as shipped only.

A class that holds a `must` class and others (a date class with dates of birth) is on in `task`, and what else it masks
counts as over-masked, so `task` is not always above `default`.

A tool's other settings (thresholds, windows, languages) follow five points, the same for every tool:

1. We measure the pinned tool with the code its maker ships; a bare model that ships only an example is
   decoded as that example does, but reading longer texts whole. A pipeline, server or demo built around it would be
   another row.
2. Settings come from the maker's documented recommendation for use. Without one, they come from the default of the
   maker's code. Only after that do we choose.
3. Our choices are minimal, the same for every tool where possible, and marked as ours in the map.
4. Advice to adapt a tool to your own data, and add-ons that ship turned off, are followed for no tool.
5. A value the maker only evaluated with is not a recommendation.

A class is never switched off by the country of the documents; a regional option (phone regions) adds, in `task`, the
countries of CORE v1 (GB, PL, US), whatever the record's language. A class its vendor ties to one country (the map's
`country`) is on in `task` only when that country is one of them, so Presidio's Indian, South African or Nigerian
recognizers stay off.

A derived section `<tool>-<preset>` (its `rules`) sets the tool up by the `must` classes of another preset: its results
are shown under the profile of that name alone, never in the official tables
([CONFIGURATION.md](CONFIGURATION.md#--profile)).

A tool that answers with spans: SaniBench writes `[REDACTED]` for each span of a class a tier turns on, after widening
a span that starts or ends inside a word (letters, digits and "_"; never across a space or a mark) to the whole word,
since the token boundaries of a model are no leak; spans that overlap make one mask, spans that touch two. It is the same
for every tool that answers with spans. A tool that answers with text is judged as it gave it. The spans saved are the
tool's own, and a span with a label outside the tool's map fails its record, as a rescore does too.

## Known limitations

- F2 does not read the leak: an answer that prints every masked value again at the end keeps a high F2; read the leak
  beside it. A failed record can raise precision: read it with the failed share.
- Not labelled: special categories (health, beliefs, orientation), a town named only in a citation, a trade mark or
  a product's make or model (but for the name of a person or firm of the text inside it).
- Not read: a value a tool moves, rewrites, re-inflects or writes again elsewhere, and a value joined to a
  placeholder's type word by `_` (`[PESEL_64071503489]`).
- The alignment can misread a word in rare cases: a kept word next to an unlabelled copy of it, a `keep` value written
  another way, a value that is itself type words inside a placeholder (`[UK]`), the counter of a placeholder
  written with a space (`[ADDRESS 1]`), and a label glued to a neighbouring word (`Firma 1Osoba 2`), which is not read
  as a placeholder.
- The scoring rules are fitted to the answer forms of the tools measured here and do not cover every possible output: a
  new tool (one that rewrites, moves or inflects text, or writes a new kind of placeholder, for instance) or new
  documents may need the rules extended.
- A product's placeholder in a form the scorer does not know (for example an unbracketed `PERSON_1`), or text a
  product adds to every answer, is read as plain text, not as a mask. In the saved answers this affects fewer than 0.05%
  of the verdicts for any tool.
- Values repeated across clusters are not joined, so some intervals are a little narrow; the paired tests are
  approximate under about 100 clusters.

## References

- Holm, S. (1979). A simple sequentially rejective multiple test procedure. *Scandinavian Journal of Statistics* 6(2),
  65–70.
- Korn, E. L. and Graubard, B. I. (1998). Confidence intervals for proportions with small expected number of positive
  counts estimated from survey data. *Survey Methodology* 24(2), 193–201.
- Parker, J. D., Talih, M., Malec, D. J. et al. (2017). National Center for Health Statistics Data Presentation
  Standards for Proportions. *Vital and Health Statistics* Series 2, No. 175.
