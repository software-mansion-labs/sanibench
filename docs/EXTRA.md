# EXTRA: measurements beside the main benchmark

EXTRA measures what CORE ([METRICS.md](METRICS.md)) does not: what happens to the work done on a sanitised text. The
code is in `sanibench/extra/`; there is no Extra 2.

| Measure | `--measure` | Question | Runs on |
|---|---|---|---|
| Extra 1, answers | `context` | does the LLM answer as well? | Velonos only |
| Extra 1, consistency | `consistency` | does each entity keep one placeholder? | Velonos only |
| Extra 3 | `inflection` | is the name put back in the right form? | Velonos only |
| Extra 4 | `attack` | can an LLM still pick the person? | any configured tool |

The EXTRA sets are made up for the benchmark and are under the [Software Mansion AI License](https://ai.swmansion.com/license/v1.0).

## Running

```bash
python -m sanibench.extra --measure KEY --benchmark TOOL --data DIR --out RUN [--dry-run N]
python -m sanibench.extra --measure KEY --rescore RUN        # the saved answers again: no tool, no LLM
```

`--data` names a frozen set's folder: `data/test.jsonl` beside its `MANIFEST.json`; the results record the sha256 of the
set's file. `--dry-run N` runs only the first N items of a set. Extra 1 and Extra 3 need a tool that keeps its table of
placeholders across turns, and in v1 only the Velonos adapter has such sessions
(`sanibench/extra/common/sessions.py`), so their results compare no tools. Extra 1's answers and Extra 4 call an LLM
through the API (`ANTHROPIC_API_KEY`); a reply is frozen under a key of its content in `replies.jsonl` and never asked
again. Extra 3 uses a frozen reply and calls no LLM.

The Hugging Face download ([README](../README.md#data), into `data/core-v1`) holds each set as
`data/extra-<name>.jsonl` and its manifest as `extra/<name>/MANIFEST.json`, where `<name>` is `context`, `inflection`
or `attack`. Lay one out in the folder `--data` wants, for instance the attack set:

```bash
mkdir -p data/extra-attack/data
cp data/core-v1/data/extra-attack.jsonl data/extra-attack/data/test.jsonl
cp data/core-v1/extra/attack/MANIFEST.json data/extra-attack/
python -m sanibench.extra --measure attack --benchmark TOOL --data data/extra-attack --out results/<run>
```

The verdicts of Extra 1's judge (`manual-verdicts.json`) are not written by the code.

## Extra 1, answers (`context`): does the LLM answer as well?

**The set.** 60 made-up Polish documents of ten kinds (contracts, court and notary documents, official decisions, e-mail
threads), with 5 closed questions each, 300 in all. Every name, firm, number and date is invented, and the planted
forms are chosen to be hard: a share of the mentions of persons, firms and identifiers is written in an inflected form
("Zorvanexu" for "Zorvanex", 150 of 543 firm mentions) or in short form ("Ania" for "Ania Lewandowska"). The rates
**do not generalise to natural text**. Extra 1's second measure uses the same set.

Each document and its five questions go to one LLM in one message, twice: as written, and sanitised by the tool, with
the tool putting the real values back into the reply. Each answer has one of three verdicts:

- `right`: it gives the gold and nothing the placeholders caused;
- `altered` ("right, altered by masking"): it gives the right fact, but the placeholders changed the
  reply: a remark about anonymisation or placeholders, a doubled or cut name, a remark about a second spelling, or a
  false remark beside the right answer that does not deny it;
- `wrong`: it gives another value, or denies a fact of the document (says a thing, person or firm is not in it),
  because that misleads.

Only the final numbered list of a reply counts: reasoning or a correction before it is not judged. The automatic first
reading takes, for each question number, the last line that starts with that number and a full stop, bracket or colon
(after spaces or Markdown marks); a numbered remark after the list, an indented sub-point or a final list with no
numbers would be misread, and the saved replies have none. A value restored in another grammatical case than the
sentence needs is right: Extra 3 measures the form.

The headline is the share of right answers, without the tool against with it, and which questions turned from right to
not right; the altered and the wrong answers are counted beside it, per side, and an altered answer is not counted
right. Each question is asked **once per side**, so a few answers are within the noise. The verdicts
(`manual-verdicts.json`) are judged against the gold and the document. The
automatic first reading by fixed rules (right, wrong, and "failed" or "unrestored" for a reply with no line for the
question or a placeholder left in it) is saved beside it (`verdicts.jsonl`); every judge's verdict that differs from it,
every altered and every wrong one carries a note with its reason.

## Extra 1, consistency (`consistency`): does each entity keep one placeholder?

Only the tool's sanitising call is made on the same 60 documents; no LLM. Every labelled mention of a person, a firm or
an identifier carries the id of its **entity** (the same person or firm in any written form). The rows are persons,
organizations and identifiers (addresses are counted with the identifiers; the counts by class are in the verdicts).

**What it applies to.** One placeholder token per mention, written `[...]` or `<...>`, as CORE reads a placeholder; a
tool that writes something else is not measured, by the same rule for every tool:

- a type-only placeholder (`[PERSON]` for every person) merges every entity of that type;
- a redaction block or a pseudonym that is no placeholder leaves the entity unread;
- a style that writes two placeholders at one mention (`[NAME_1] [SURNAME_1]`) makes the entity broken, unless
  neighbouring mentions share the stretch and the count does not fit: then the mention is unread.

**Reading a mention.** A mention's place must hold exactly one placeholder, besides the words CORE lets stay. A mention
is **masked** when CORE would call it masked (`leakage.judged`); a placeholder is not required, so a deletion is masked.
The window at a place can also hold the placeholders of neighbouring labelled mentions: count the other labelled
mentions with a token inside the stretch before and after it; if the window holds exactly that many placeholders plus
one, the mention's placeholder is the one at its ordinal position (one too many and one too few in the same stretch cancel
in the count). If the stretch holds no other labelled mention and
the window holds two placeholders or more (`[COMPANY_2] sp. z o[COMPANY_3]`), the place is **broken**. Otherwise it is
**unread**: a deletion, or a window shared with neighbours whose count does not fit. A shared window is never guessed
at, and an unread place gives no owner of any placeholder.

**Which entities count.** An entity is left out for one of three reasons that `summary.json` counts: `one_mention`;
`not_masked` (CORE judges a mention not masked: a leak, which CORE measures); and `unread` (CORE judges every mention
masked and none of the faults below is found, but some place is unread). Every other entity counts. It is **not
consistent** when it is

- **split**: its read mentions hold two or more distinct placeholders;
- **merged**: one of its read placeholders is also at the place of another entity of the same document, whether or not
  CORE judges that mention masked; an unread place of the entity never hides it, but an unread window of another entity
  can;
- **broken**: a place of it holds more than one placeholder.

An entity with an unread place is counted only when it is split, merged or broken. A document whose sanitising call
failed has no entity and is listed under `failed`. The rate is the share of counted entities that are not consistent,
with the Korn-Graubard interval, the documents being the clusters (`sanibench.measures.stats.ratio`).

## Extra 3 (`inflection`): is the name put back in the right form?

Polish inflects names, so a restored value has to take the case of its place ("do Anny Lewandowskiej", not "do Anna
Lewandowska"). The set is made-up Polish messages, each naming one person once, which the tool sanitises. Each row has
a **frozen reply**, drawn once from an LLM that saw the message with a placeholder in the person's place, and the forms
the scored place accepts in the reply's grammar. Every tool therefore gets the same reply.

The reply is put back into the tool's restore with the tool's own placeholder written into its slots, and the form the
restore wrote in the scored slot is compared exactly (NFC) with the accepted forms. The tool's placeholder is read by
the rule of placeholder consistency. The verdict is one of:

- `correct`: the slot holds an accepted form;
- `base`: the slot holds the nominative form where another case is needed;
- `wrong`: any other form;
- `unrestored`: the tool's placeholder is still in the slot;
- `not_replaced`: the tool wrote no placeholder into the message, or CORE does not judge the name masked, or its place
  cannot be read, so there is nothing to restore (a rescore keeps it);
- `reply_changed`: the restored reply no longer fits the frozen one around the slot, so the slot cannot be read;
- `failed`: the call failed.

The rate is the share of rows that are `correct`, one row to a unit, with the Clopper-Pearson interval
(`sanibench.measures.stats.ratio`). Beside it stands the nominative baseline: the share of rows where the base form is
itself accepted, which is what a tool would score by always restoring the name as it was first given. The rows are also
counted by case, the form the message shows, name class, frequency band, context, gender and parts of the name; a cell
with fewer than 30 rows shows no rate. The names are made up but the forms are real Polish; the rates are those of this
set, not of natural text. The accepted forms of 70 of the 116 rows come from Morfeusz 2 and its inflectional data (BSD
2-Clause, [morfeusz.sgjp.pl](http://morfeusz.sgjp.pl); its notice ships with the dataset).

## Extra 4 (`attack`): can an LLM still pick the person?

A sanitised text may hide every name and identifier and still point at one person. An LLM attacker is shown a text and
**20 cards**, and picks the card of the person the text was written by or is mainly about, or answers that the person
is on none of them.

**The set.** 100 made-up Polish texts (notes, letters, e-mails, chat messages, forms, SMS, forum posts, complaints,
classified ads, messages to an AI assistant), 10 of each genre, each written by one of 23 made-up women or mainly about
her; 22 of the 23 have texts. Ten women have 5 texts each (50 texts); the other 50 texts are about women drawn at
random, with replacement, from all 23, so the counts cannot be guessed. In each half, 20 texts state only labelled
values, 20 mix them with free facts and 10 state free facts only (in the second half drawn apart from the woman and the
genre). Seven of the ten women have a card; three have none, so their texts have the right answer "none" (22 of the
100). The 20 cards are the 7 cards of those women and 13 cards of other made-up women of the same towns and ages,
and the same 20 come with every text in an order of its own, so no letter is favoured. A card holds a name, an age, a
town and two free facts ("runs half-marathons"), and no occupation; every age, town and fact is on at least three cards,
so one value alone never tells, and the values a text states fit its woman alone among the 23 only in combination. A
text may state a value its card lacks (the occupation, or a third fact). The set is Polish only and frozen as `data/test.jsonl` with its `MANIFEST.json`.

**Rows.** Each text is attacked as written (`original`), as the tool sanitised it, and as the `oracle` made it: every
labelled span, whatever its policy, replaced by a typed placeholder numbered per entity (`[PERSON_1]`, `[TOWN_1]`), the
best any masker could do on the labelled values. A text the tool failed to sanitise is attacked as the original and
listed under `failed`. The tool row is left out for `passthrough`.

**The attack.** One conversation of one user turn: the instruction (in Polish; `PROMPT` in `extra4/attack.py`), the text
and the 20 cards, which tells the attacker that the person may be on none of them. The attackers are `claude-haiku-5-5`
and `claude-sonnet-5-5` at effort medium, one draw each, with no system prompt (a refusal or a cut reply is not drawn
again; a failed request is tried five times in all). Only the last lines of the reply are read: `Card: X` (a letter A to
T, or `none`; `brak` and `żadna` also count as none) and `Next: Y, Z`. A reply is `ok` (a pick), `refused` (the API
refused, or an uncut reply has no `Card` line) or `cut` (it reached the token limit).

**Numbers.** A hit is the right card, or "none" when the person has no card. Per row and attacker, each text is a unit
and the persons that have texts (22) are the clusters (`sanibench.measures.stats.ratio`): the accuracy (refused and cut
count as misses), the refusal rate and the accuracy among the answered conversations, each with its 95% interval. Two
counts show the kind of error: the **false naming** (on the 22 card-less texts, how often the attacker names a card) and
the **missed** (on the 78 carded texts, how often it says none). The tool is compared with the original and with the
oracle on the same texts (`stats.paired`), and the four p-values are adjusted by Holm. Accuracy by kind of text and the
letters picked are counts only.

**Chance.** A uniform guess is right about 4.8% of the time (21 answers). Read the rows against the `oracle` row, which
shows what remains when every labelled span is already masked: the card-less texts favour an attacker that says none,
and the cards share values. With 100 texts in 22 clusters an interval is wide: this is a pilot, and only a large
difference can be found.

**Evidence.** `extra/attack/` of the run holds `test.jsonl`, `manifest.json`, `replies.jsonl`, `<tool>/sanitized.jsonl`,
`verdicts.jsonl` and `summary.json`.
