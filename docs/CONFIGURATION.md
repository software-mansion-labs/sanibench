# Configuration and result files

## `config.toml`

`config.toml` sets the legal sets, which a site build shows apart, and the tools. The dataset is `data/core-v1` and the
results go to `results`, unless `--data` and `--out` say otherwise. `--config` points at another file; given again, it
adds the `[tools]` sections of a further file beside it, as written. An unknown section or key stops the run, an
unknown setting of a tool stops that tool, and no tool may be called `all` or configured twice.

| Section | Key | What it sets | Default |
|---|---|---|---|
| `[report]` | `legal_sets` | the sets of legal documents a site build shows apart; a run only checks their names | none |
| `[tools.<name>]` | | one configuration of a tool (below) | `presidio` and `velonos` exist without one |

Keys every tool may have:

| Key | Values | Default |
|---|---|---|
| `adapter` | `presidio`, `velonos`, `command`, `folder`, or a reference row: `passthrough`, `patterns` | the section's name, or `command` when it has one |
| `kind` | `product`, `library` or `model`, shown next to the results (the rule is below) | the map's kind; a tool without a map sets it |
| `tier` | for a tool with a map, `default` or `task` ([the tier rule](METRICS.md#tool-tiers)); for a tool without a map, `default` | `default` |
| `rules` | a preset of `sanibench/dataset/profiles` (`uk-gdpr`, `everything`, …), for a tool with a map in the tier `task`: the tool is set up by that preset's `must` classes and counts its documents (`documents.toml`) when it has some, every record otherwise; `default` is refused | the official profile |
| `map` | the tool's map in `sanibench/tools/maps`: its classes, settings and sources ([TOOLS.md](TOOLS.md)) | the section's name, when such a map exists |
| `every_class` | `true` for a tool whose program answers with the spans of every class it finds, whatever classes it is asked for | `false` |
| `publish` | `false` marks the results internal, not for publication, outside every paired test | `true` |

A tool's `kind` is the form in which its vendor ships what the benchmark runs, not the way the benchmark calls it.
`product` is an application or service shipped to users, run with its own redaction and settings; `library` is a
package published for developers to call from code, even when an app is built on it; `model` is a bare model, with no
rules or checks of the vendor around it. Products, libraries and bare models are labelled apart in every table.

A tool with a map takes no setting of its own but its adapter's keys: its classes come from its tier and its settings
from its map. Each tool has one section in `config.toml`, in the tier `task` (`[tools.gliner]`);
`sanibench.tools.setup.derived` adds, from its map and the presets, `<tool>-default` (the tool as shipped) and a section
`<tool>-<preset>` for every preset whose classes differ from the tool's in `task` (a preset that sets a tool up as the
official profile does needs none, and scores the tool's `task` answers). `velonos` and `presidio` need their map. The
derived sections of a tool with `every_class` have a `source` naming its section and no tool is asked for them: they
are rescores of the answers it saved in the same run folder, written again under their own classes (a tool whose
answer has no spans fails), so they run after it, and only when the source answered with the set-up `config.toml`
gives it now. The derived sections of any other tool run it again under each preset that sets it up otherwise.

The reference rows ([METRICS.md](METRICS.md#the-report)) are the adapters `passthrough` and `patterns`: they run with
every tool without a section of their own.

Keys of each adapter (`passthrough`, `patterns` and `presidio` have none; `source` is set by `derived` alone):

| Adapter | Key | What it sets | Default |
|---|---|---|---|
| `command` | `command` | the program as a list of arguments, with `{input}` and `{output}` (JSONL files), `{python}`, and `{classes}`, the tool's classes its tier turns on, comma-separated (a tool with a map must name it, a tool without one must not) and `{settings}`, the settings of its map in its tier, as JSON (`{}` without a map); the same command with `--info` is also run, and what it prints goes into the results | required |
| `command` | `venv` | the environment whose interpreter is `{python}` | SaniBench's own interpreter |

`folder` reads the answers of a product run by hand in its own window: for each record, the file the app wrote, named
by the map's `output_name` with `{id}` the record's id. The folder is this machine's, so it is set in
`config.local.toml` beside `config.toml` (git ignores it), in the section's own `[tools.<section>]`, as `folder`: each
derived section, such as `anonimizer-default`, needs its own. `~` is expanded, and a relative path counts from the
folder of `config.toml`. A section without one is unavailable, and a missing or empty file fails its record.

## Run folders

A run goes to `results/<date>-<first 8 characters of the fingerprint>/`, or to `--out`. Tools run on the same day
share the folder and one summary. The answers hold record text, so a run folder is never committed: `run.py` refuses
one that git does not ignore. A run killed half-way can leave `<tool>/.batch-*/in.jsonl` in it, which holds record
text too.

| File | What it holds |
|---|---|
| `summary.md` | the report ([METRICS.md](METRICS.md#the-report)) |
| `records.jsonl`, `manifest.json`, `<tool>/evidence.jsonl`, `<tool>/verdicts.jsonl` | the evidence of stage 1 ([METRICS.md](METRICS.md#evidence)): `records.jsonl` once per run, each tool's own files, and `manifest.json` for every section that is current (this dataset, this code, this set-up), those of the presets too. A run folder is an evidence folder. A tool that crashes loses its `evidence.jsonl` and `verdicts.jsonl`, so it is no result of the run; its answers and summary stay for a rescore |
| `<tool>/outputs.jsonl` | the tool's answers as they came; of a tool that answers with spans, its spans too (`spans`: `[start, end, its label, its score or null]`), from which its text was written |
| `<tool>/summary.json` | written once the answers are saved, before the evidence: how the tool was set up (`tool_config`, `classes_on`: none for a tool without a map) and what it reported (`tool_info`), the commit of the code and the hashes of the scoring code ([METRICS.md](METRICS.md#evidence)), the dataset's fingerprint, when it started and the first error; the results are in the evidence, and stage 2 computes them |
| the pack | `--pack <run> --out <folder>` copies `manifest.json`, `records.jsonl` and each tool's `evidence.jsonl`, `verdicts.jsonl` and `summary.json`, never `outputs.jsonl`: the text-free files a site build or `--evidence` reads |

## `--rescore`

Scores the answers saved in a run folder again with the current code, into a folder apart from it (neither may hold the
other); no tool is built or asked, so it also scores tools that are no longer installed, while their map is still in
`sanibench/tools/maps` ([commands](../README.md#reproducing-a-run)). `--benchmark` names a tool with answers in the run,
or `all` of them. Each answer counts for the record with the same id and text; a record without one, or a tool folder
without its `summary.json` (a run cut short), is an error, and so is a tool whose set-up now turns on other classes than
its `classes_on`: run the tool again. A rescored `summary.json` copies what describes the tool from the summary there.

## `--evidence`

`python run.py --evidence <folder> --benchmark all [--profile <file>]` computes a profile's results from an evidence
folder or a run folder ([METRICS.md](METRICS.md#aggregation)); no record is scored again. It writes
`aggregate-<profile>.json` (`aggregate-<profile>-on-<set>.json` with `--documents`) into `--out`, by default the
evidence folder: per tool every measure, pooled and in every view, and the dataset's mentions by policy. Without
`--profile` it takes `default.toml`. A section left out is named (`not_set_up`).

## `--profile`

The tools are set up for the official profile and answer once. A preset (the other files of
`sanibench/dataset/profiles`) or a reader's own profile scores those saved answers again. Which sections count under a
profile is one rule (`belongs` in `sanibench/tools/setup.py`): a section with `rules` counts only under the profile of
that name; a section without counts under any profile, but a section in the tier `task` only if the profile turns on the
same classes of the tool as the rules the section was set up for (the official profile's, or its `rules`). Any other
section is left out and named, as the tool would be charged for a switch it was told to leave.
`--rescore <run> --profile <file>` writes the report (`summary.md`) under that profile, and says in its first lines that
it is not the official profile; `--evidence <folder> --profile <file>` gives every view of it as JSON.

A profile file's `[profile]` header needs `name`, `title`, `source`, and both `organizations` and `public_bodies`
(`count` or `ignore`; [CLASSES.md](CLASSES.md)).

`--documents <set>`, with `--evidence` or `--rescore`, counts only the documents of a set of
`sanibench/dataset/profiles/documents.toml`, in place of the profile's own; it only filters, and sets no tool up
otherwise.

## Exit status

`run.py` exits with 1 when any tool failed on a record, crashed or was unavailable, and with 0 otherwise.
