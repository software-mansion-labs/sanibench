# SaniBench

A benchmark of tools that remove personal data from Polish and English texts before they reach an LLM.

**Built by the Velonos team at Software Mansion. Velonos ([velonos.ai](https://velonos.ai)) is one of the tools it
measures.**

[Results](https://huggingface.co/spaces/software-mansion/sanibench) · [Dataset](https://huggingface.co/datasets/software-mansion/sanibench) · [Method](docs/METRICS.md) ·
[Classes](docs/CLASSES.md) · [Tools](docs/TOOLS.md)

- **842 labelled records** in CORE v1, mostly legal and official documents: 569 Polish and 273 English, in 17 sets
  and 593 clusters (records of one source document, one generator scaffold or one made-up identity count as one in
  every interval and test).
- **Each tool gets the plain text of a record.** Its answer is scored by what is left of every labelled value.
- **Results under a profile**, with intervals and paired tests between tools.

## Getting started

Needs Python 3.12 or newer; it does not install on Python 3.15 yet (a pinned dependency has no build for it).

### Install

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.lock && pip install -e . --no-deps
python run.py --benchmark passthrough --data tests/fixtures --out results/dry    # checks the install
```

The models and Parawan have their own setup: [external_tools/README.md](external_tools/README.md#setup).

### Data

The data is not in this repository. CORE v1 is a public dataset on Hugging Face. Its
[card](https://huggingface.co/datasets/software-mansion/sanibench) describes the sets and their licences, and
[ATTRIBUTION.md](https://huggingface.co/datasets/software-mansion/sanibench/blob/main/ATTRIBUTION.md) credits every source.

```bash
pip install huggingface_hub && hf auth login
hf download software-mansion/sanibench --repo-type dataset --local-dir data/core-v1
python run.py --benchmark passthrough --data data/core-v1    # loads it with every check
```

### Reproducing a run

```bash
python run.py --benchmark presidio --data data/core-v1 --out results/<run>   # one tool
python run.py --benchmark all --data data/core-v1 --out results/<run>        # every tool
```

With `all`, Anonimizer and Beznazwisk are listed too: a section of theirs runs only with a folder of the app's answers
([docs/CONFIGURATION.md](docs/CONFIGURATION.md)), else it reports as unavailable.

Scoring saved answers again under another profile, packing the evidence and reading it back:
[docs/CONFIGURATION.md](docs/CONFIGURATION.md).

## Tools

Velonos, Parawan, Presidio, bards.ai EU PII v3, NVIDIA GLiNER-PII, lexedit HerBERT and OpenAI Privacy Filter run
from config.toml. Anonimizer and Beznazwisk were run by hand in their own app windows, with their switches set as their
maps say. Hideo was run as shipped only, with its factory settings, through its desktop application, in the version available on 7.12.2026.

- Each tool's classes, settings and sources: [docs/TOOLS.md](docs/TOOLS.md).
- Adding a tool: [external_tools/README.md](external_tools/README.md#adding-a-tool).

## Profiles

A profile says which classes have to go. The official one is default.toml; the other profiles in
[sanibench/dataset/profiles](sanibench/dataset/profiles/) are presets, each naming its source. They are readings for
measurement, not legal advice ([docs/CONFIGURATION.md](docs/CONFIGURATION.md#--profile)).

## Documentation

| Document | What it covers |
|:---|:---|
| [Metrics](docs/METRICS.md) | how a mention is judged, the measures, the statistics, the known limitations |
| [Classes](docs/CLASSES.md) | every class, its labelling rules and its default |
| [Data](docs/DATA.md) | the record format and the checks on loading |
| [Tools](docs/TOOLS.md) | each tool's classes, settings and sources |
| [Configuration](docs/CONFIGURATION.md) | config.toml, the flags and the run folders |
| [Extra](docs/EXTRA.md) | the EXTRA measures |
| [External tools](external_tools/README.md) | the setup of the tools run as programs of their own |
| [Site](page/) | the built results site (results, methodology, rules), made from the saved evidence of the release |

## Licence

- Code: [Apache-2.0](LICENSE)
- Dataset: [Software Mansion AI License](https://ai.swmansion.com/license/v1.0) for our texts, labels and the EXTRA
  sets; every other text keeps its source's licence ([card](https://huggingface.co/datasets/software-mansion/sanibench))
