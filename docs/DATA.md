# The record format

A dataset is a folder of plain-text records; where to get CORE v1: [README](../README.md#data). Example records are in
`tests/fixtures/`.

## Layout

```
data/<dataset>/records/<origin>/<country>/<id>.txt
```

- `<origin>`: `human` (written by people: public texts with their personal data replaced, texts written for the
  benchmark, and official forms filled in), `generated` (written by an LLM) or `mixed` (written by both: a human text
  reworked by an LLM, or an LLM's draft rewritten by a person). The results show filled-in forms (`source: template`)
  apart from other human texts.
- `<country>`: `pl` (Polish), `en-us` or `en-gb` (English), the countries of CORE v1 (the loader also knows `en-au`); it refuses any other origin or country folder.

Origin and country come from the folders; a header does not give them. A `.txt` file at any other depth of `records/`
stops the load, so no record is quietly left out. `--data` points `run.py` at a dataset.

## A record

A header between two `---` lines, then the text with its labels (the values below are made up):

```
---
id: pl-com-001
form: message
domain: com
source: team
date: 2026-10
address_of.a1: p1
---
Dzień dobry, piszę w sprawie [[Teodora Wróblewicza|person/private@p1]], PESEL [[64071503489|national_id/pesel@p1]],
zamieszkałego przy [[ul. Jarzębinowej 4/2|address/street@a1]] w [[Zwoleniu|address/city@a1]].
```

A label is `[[value|class@entity]]`:

- `class` is a class of [CLASSES.md](CLASSES.md), written `label/subtype`: `national_id/pesel`, `address/street`; its
  labelling rules there say what it covers and where its label begins and ends;
- `@entity` links the mentions of one person (`@p1`), organization (`@o1`) or address (`@a1`), and so gives each
  mention its holder; `address_of.a1: p1` in the header says that the address `a1` is the person `p1`'s. An `@aN`
  without `address_of` groups the parts of one address but has no holder.

A label writes no policy: each class takes its policy from a profile.

Header keys:

| Key | What it holds |
|---|---|
| `id` | the record's id (the file name if absent) |
| `domain` | `com`, `fin`, `gov`, `hr`, `leg`, `med` or `tech` |
| `form` | `message` or `document` |
| `set` | the set the record belongs to, as the [dataset card](https://huggingface.co/datasets/software-mansion/sanibench) lists them |
| `cluster` | the cluster the record shares with others (below); absent, the record is its own |
| `address_of.aN` | the person `pN` or organization `oN` of the record who holds the address `aN` |
| `type`, `kind`, `source`, `source_url`, `licence`, `date` | descriptive |

**Clusters.** Records that are not independent share a `cluster`: a document in two languages, a record and its
rewrites (all the records made from one source document), records filled into one generator scaffold, a composite and
the source document it is rewritten from, records about one made-up identity. A cluster is one unit in every interval
and permutation test; the rates are those of the records. In CORE v1 the 842 records form 593 clusters, 502 of them of
one record; the largest holds 27 records, the next 23, and ten clusters (all of the plpiibench set) hold 12 or more.

**Holders.** A mention's holder is its entity; each class says how it finds it ([CLASSES.md](CLASSES.md#how-to-read-a-class)).
A public body's town, address and phone are the public body's too. An address shared by several persons of the text is
held by the first of them named. A number of a party's own matter (an office's file number, for instance) carries that
party's entity where the text says whose matter it is; a court docket or file number (case_ref/court, a bailiff's or
police file included) carries none. The text says who holds a contact ("my email"), not a name inside it. A mention
whose holder cannot be told counts in every measure but those of persons and organizations.

## Checks on loading

The load stops at the first error and names the record.

- Every label a class of `sanibench/dataset/classes.toml`, with no policy written on it.
- A label has a value that is not blank and has no space around it and an entity of a letter and digits (`p1`). A header
  opens on the first line, is closed, gives no key twice and has no line without `:`; a dataset holds a record.
- No `[[` or `]]` left in the text, no two records with one id.
- No invisible characters (soft hyphen, zero-width space) and no decomposed letters; a byte order mark is fine.

`run.py --benchmark passthrough --data <dataset>` loads a dataset with all of these checks.
