"""Loading a dataset folder and the checks of it; `CORE_COUNTRIES` are those of CORE v1."""

from pathlib import Path

from sanibench.dataset.classes import classes
from sanibench.dataset.markup import parse_document, parse_marked
from sanibench.dataset.records import Dataset, Record, Span
from sanibench.text import canonical

SETS = frozenset(
    "core legal-gen nsa multileg spy gretel-finance med-gen plpiibench "
    "cfpb us-bankruptcy uk-tribunal wikinews nik aci-bench "
    "uk-aac uk-form uk-insolvency".split()
)
CORE_COUNTRIES = ("pl", "en-us", "en-gb")
_COUNTRIES = frozenset({*CORE_COUNTRIES, "en-au"})
_ORIGINS = frozenset({"human", "generated", "mixed"})


def load_dataset(root: Path) -> Dataset:
    """The records in <root>/records/<origin>/<country>/*.txt, checked; one elsewhere fails."""
    directory = root / "records"
    records = []
    for path in sorted(directory.rglob("*.txt")):
        parts = path.relative_to(directory).parts
        if len(parts) != 3:
            raise ValueError(f"{path}: a record lies in records/<origin>/<country>/")
        origin, country, _ = parts
        if origin not in _ORIGINS or country not in _COUNTRIES:
            raise ValueError(
                f"{path}: the origin is one of {', '.join(sorted(_ORIGINS))} and the country one "
                f"of {', '.join(sorted(_COUNTRIES))}"
            )
        records.append(_record(path, origin, country))
    if not records:
        raise ValueError(f"no records in {directory}/<origin>/<country>/*.txt")
    check_records(records)
    return Dataset(records)


def check_records(records: list[Record]) -> None:
    """Outputs are compared in canonical() form, so the record must already be in it."""
    seen: set[str] = set()
    for record in records:
        if record.id in seen:
            raise ValueError(f"duplicate record id {record.id!r}")
        seen.add(record.id)
        if "[[" in record.text or "]]" in record.text:
            raise ValueError(
                f"{record.id}: [[ or ]] left in the text: a label is not closed, has no "
                "category or has too many fields"
            )
        if record.text != canonical(record.text):
            raise ValueError(f"{record.id}: invisible or decomposed characters in the text")
        for span in record.spans:
            _check_span(record.id, span)


def _record(path: Path, origin: str, country: str) -> Record:
    """The record of a file, whose origin and country are its folders'."""
    try:
        meta, body = parse_document(path.read_text(encoding="utf-8-sig"))
        text, spans = parse_marked(body)
    except ValueError as exc:
        raise ValueError(f"{path.name}: {exc}") from exc
    meta |= {"origin": origin, "country": country}
    return Record(meta.pop("id", path.stem), text, spans, meta)


def _check_span(owner: str, span: Span) -> None:
    if (name := span.class_id) not in classes():
        raise ValueError(f"{owner}: {name} is no class of sanibench/dataset/classes.toml")
