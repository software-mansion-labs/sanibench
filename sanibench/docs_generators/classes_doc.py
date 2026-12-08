"""Writes docs/CLASSES.md from the class table, so the two cannot drift; a test compares them."""

from pathlib import Path

from sanibench.dataset.classes import STANDARDS, LabelClass, classes
from sanibench.dataset.markup import parse_marked

DOCUMENT = Path(__file__).resolve().parents[2] / "docs" / "CLASSES.md"

_SECTIONS = {
    "person": "Persons",
    "organization": "Organizations",
    "national_id": "National, tax and register numbers",
    "document_id": "Identity documents",
    "other_id": "Other numbers of persons, firms, matters and documents",
    "case_ref": "Case and file numbers",
    "vehicle": "Vehicles",
    "email": "E-mail addresses",
    "phone": "Phone numbers",
    "online_id": "Logins and IP addresses",
    "url": "Links",
    "secret": "Secrets",
    "account": "Bank accounts",
    "card": "Payment cards",
    "amount": "Amounts",
    "address": "Addresses",
    "location": "Places outside an address",
    "date_of_birth": "Dates of birth",
    "date": "Other dates",
    "age": "Ages",
    "occupation": "Occupations and titles",
}
_LEVELS = {
    "locked": "`must` in every profile; a profile cannot switch it. It meets the four criteria "
    "below.",
    "standard": "`must` by default. Most sources mask it, but there are sound exceptions, or the "
    "value belongs to an organization.",
    "contested": "The sources disagree, Polish rules say otherwise than the benchmarks, or the "
    "question is open. The default is our choice, given with its reason in the "
    "basis; it may be `ignore`, not counted either way.",
    "context": "`keep` by default. It usually points at nobody; the label shows where needless "
    "masking comes from.",
}
_IDENTIFIERS = {
    "direct": "one value points at one person or organization: a name, a lasting number or address "
    "of the holder that many parties use to reach or recognise them (a national number, an "
    "account, a phone), or a number that a public register turns into the name",
    "indirect_reference": "the number of one matter or one document: it leads to the holder only "
    "for someone with access to the issuer's files",
    "indirect_attribute": "a feature many share: it points at someone only together with others",
    "secret": "it points at nobody but gives access",
    "none": "it is no identifier",
}
_HOLDERS = {
    "person": "always a natural person",
    "organization": "always an organization",
    "public_body": "always a public body, a court or an authority named with its seat",
    "by_entity": "the person or the organization the mention is linked to (`@p1`, `@o2`; for an "
    "address `@a1`, its holder named in the record's header); an organization whose name is "
    "labelled as a court, an authority or a central body is a public body, and one named only "
    "as a sole trader is the person who runs it",
    "none": "nobody",
}
_STANDARDS = {
    "tab": "TAB",
    "i2b2": "i2b2 2014",
    "hipaa": "HIPAA",
    "meddocan": "MEDDOCAN",
    "plpiibench": "pl-pii-bench",
    "ms2025": "MS 2025",
    "nsa2022": "NSA 30/2022",
}

_INTRO = """\
# Label classes

<!-- Generated from sanibench/dataset/classes.toml by
`python -m sanibench.docs_generators.classes_doc`. Do not edit. -->

A label in a SaniBench record states two facts: what the value is (its **class**, written
`label/subtype`) and whose it is (its **holder**), as in `[[Jan Nowak|person/private@p1]]`. The
label does not say what a tool should do with the value: a **profile**, a small file, gives every
class one of three policies, `must` (has to go; "Mask" in the hints), `keep` (has to stay) or
`ignore` (not counted). What each does to the result is in [METRICS.md](METRICS.md#terms).

A profile also sets two scope switches, each `count` or `ignore`: what organizations hold
(`organizations`), and only what public bodies hold (courts, authorities and central bodies), such
as their address or phone (`public_bodies`). It may name a set of documents that it counts
(`documents`). The official profile is the main result; where a default departs from the sources,
the basis of the class says so. Every example below is invented.

Each class lists its labelling rules: the tests, in order, that put a mention into the class and
not into a neighbour. A value takes the class of its role in each mention, so a town written in an
address and again on its own is two mentions of two classes; a person's name keeps one class in a
record, that of the person's role in it (initials keep person/initials).

## How to read a class
"""

_SOURCES = """\
**Standards**: what each outside source does with such a value: `mask`, `keep`, `depends` (it
decides case by case) or `silent` (it has no such value or no rule).

- TAB: the Text Anonymization Benchmark, guidelines and paper. It decides every
  mention relative to one protected person, so it reads `depends` where other sources have a rule.
- i2b2 2014: the i2b2/UTHealth 2014 de-identification track. It annotates more than HIPAA lists.
- HIPAA: the Safe Harbor list, 45 CFR 164.514(b)(2)(i)(A) to (R). It covers identifiers of the
  individual and of the individual's relatives, employers and household members.
- MEDDOCAN: its annotation guidelines.
- pl-pii-bench: the annotation guidelines and corpus of pl-pii-bench, version 1.0.0
  (https://github.com/pl-pii-bench/pl-pii-bench). Its corpus has parts called lanes (core,
  address, negative); a decoy is a value of the negative lane that looks like an identifier, and
  masking one is an error. A kind it declares out of scope, ignoring predictions, reads `silent`.
- MS 2025: the Ministry of Justice's rules for anonymising rulings of common courts, "Reguły
  anonimizacji orzeczeń sądowych" (2025).
- NSA 30/2022: order 30/2022 of the President of the Supreme Administrative Court, annex 2.

A source that reaches a value only through a general clause ("any other unique identifying
number") counts as `mask`. A class that merges several kinds
takes, for each source, the stance its kinds share; where they differ, the stance of the kinds
the source has a rule for, or `depends` where those differ too.
"""

_CRITERIA = """\
A class is locked only if it meets all four criteria:

1. it is an identifier and is about a natural person, or it is a secret;
2. of TAB, i2b2 2014, HIPAA, MEDDOCAN and pl-pii-bench none leaves such a value and at
   least two mask it (a source that decides case by case, or has no such value, is no objection; a
   secret needs no mask count);
3. no publication rule (MS 2025, NSA 30/2022) keeps it public;
4. the task a text is sent for does not need the literal value.

Criteria 1 to 3 are checked whenever the table is loaded; criterion 4 is a judgment, and the
basis of each class that meets the first three and is not locked says why ("not locked: ...").
Where the holder is "by entity", the lock holds for what a person holds: the scope switch of a
profile may still leave out what organizations hold.
"""


def render() -> str:
    """The text of docs/CLASSES.md."""
    table = list(classes().values())
    if missing := sorted({one.label for one in table} - set(_SECTIONS)):
        raise ValueError(f"no section title for {', '.join(missing)}")
    parts = [_INTRO]
    for title, values in (("Level", _LEVELS), ("Identifier type", _IDENTIFIERS)):
        parts.append(f"**{title}**\n\n{_definitions(values)}")
    parts.append(f"**Holder**: whose the value is.\n\n{_definitions(_HOLDERS)}")
    parts.append(_SOURCES)
    locked = [f"`{one.id}`" for one in table if one.level == "locked"]
    parts.append(f"## Locked classes ({len(locked)})\n\n{_CRITERIA}\n{', '.join(locked)}.\n")
    parts.append(f"## All classes ({len(table)})\n")
    for label, title in _SECTIONS.items():
        if members := [one for one in table if one.label == label]:
            details = "\n".join(_details(one) for one in members)
            parts.append(f"### {title}\n\n{_overview(members)}\n{details}")
    return "\n".join(parts)


def _definitions(values: dict[str, str]) -> str:
    return "".join(f"- `{name}`: {text}\n" for name, text in values.items())


def _overview(members: list[LabelClass]) -> str:
    rows = [
        "| Class | What it covers | Holder | Identifier | Level | Default |",
        "|---|---|---|---|---|---|",
    ]
    rows += [
        f"| `{one.id}` | {one.covers} | {one.holder} | {one.identifier} | {one.level} | "
        f"`{one.default}` |"
        for one in members
    ]
    return "\n".join(rows) + "\n"


def _details(one: LabelClass) -> str:
    """An ignored class's hint is not counted: it shows what Mask (`must`) would ask."""
    standards = "; ".join(f"{_STANDARDS[source]} {one.standards[source]}" for source in STANDARDS)
    hint = one.hint
    plain = parse_marked(hint["example"])[0]
    if one.default == "keep":
        good, bad = "Left, as it should be", "Masked needlessly"
    else:
        good, bad = "Sanitised well", "Not sanitised" if hint["bad"] == plain else "A part left"
    if one.default == "ignore":
        good += ", under Mask"
        bad += ", under Mask"
    rules = "".join(f"\n  {number}. {rule}" for number, rule in enumerate(one.rules, 1))
    lines = [
        f"#### `{one.id}`\n",
        f"- Basis: {one.basis}",
        f"- Standards: {standards}.",
        f"- Labelling rules, in order:{rules}",
        f"- Example: `{hint['example']}`",
        f"- {good}: `{hint['good']}`",
        f"- {bad}: `{hint['bad']}`",
        f"- What may stay: {hint['may_stay']}",
    ]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    DOCUMENT.write_text(render(), encoding="utf-8")
