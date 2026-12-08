# External tools

Tools with heavy dependencies run as programs of their own, each in its own environment, through
`sanibench/tools/adapters/command.py`. `llm/ask.py` is not a tool: it asks Claude for the EXTRA measures.

## Setup

Each Python model gets an environment in `.venvs/<tool>` from its `requirements.lock`, the one of the v1 run
(Python 3.13):

```
python3 -m venv .venvs/opf && .venvs/opf/bin/pip install -r external_tools/openai_privacy_filter/requirements.lock
python3 -m venv .venvs/gliner && .venvs/gliner/bin/pip install -r external_tools/gliner_pii/requirements.lock
python3 -m venv .venvs/bardsai-v3 && .venvs/bardsai-v3/bin/pip install -r external_tools/bardsai_eu_pii_v3/requirements.lock
python3 -m venv .venvs/lexedit && .venvs/lexedit/bin/pip install -r external_tools/lexedit_legal_ner/requirements.lock
git clone --depth 1 --branch v0.50.0 https://github.com/karolpolikarp/parawan .venvs/parawan/source
git -C .venvs/parawan/source checkout --detach 8241f2ff1db79254450219abcdf13fad6768be80
(cd .venvs/parawan/source && npm ci && npm run build -w anonimizator)   # Node 18 or newer
```

A model is downloaded at its pinned revision on the first run. Try a tool on the example records first:
`python run.py --benchmark opf --data tests/fixtures --out results/dry`.

## The contract

The program gets an input and an output path. It reads lines `{"id", "text", "lang"}` and writes for each
`{"id", "spans"}`, `{"id", "text"}` or `{"id", "status": "error", "error"}`. A span is `[start, end, label, score]`
(offsets into the text, `score` a number or null); SaniBench writes `[REDACTED]` for each span of a class the tier
turns on. A `text` is scored as it is. An error must not hold record text.

A tool with a map also gets `--classes` (its classes the tier turns on, comma-separated) and, if it needs them,
`--settings` (its map's settings as JSON). With `--info` it prints its versions and settings as one JSON object.

An answer outside this contract, a span outside the text or with a label not in the map fails the record, and a failed
record counts as leaked.

## Adding a tool

1. Write `external_tools/<tool>/sanitize.py` that passes `load` and `info` to `jsonl_tool.run`, as the others do.
2. Add `requirements.txt` and, from the environment that answered, `requirements.lock`.
3. Write its map, `sanibench/tools/maps/<tool>.toml`, and a section in `config.toml`
   ([docs/CONFIGURATION.md](../docs/CONFIGURATION.md)).
4. Run `python -m sanibench.docs_generators.tools_doc` and add a row to `tests/cases/tools-adapters.toml`.
