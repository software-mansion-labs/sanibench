"""The label classes of classes.toml: loaded, checked, and given a policy by a profile."""

import tomllib
from dataclasses import dataclass
from functools import cache
from pathlib import Path

TABLE = Path(__file__).with_name("classes.toml")

POLICIES = ("must", "keep", "ignore")
_LEVEL_DEFAULTS = {
    "locked": ("must",),
    "standard": ("must",),
    "contested": POLICIES,
    "context": ("keep",),
}
_IDENTIFIERS = ("direct", "indirect_reference", "indirect_attribute", "secret", "none")
_HOLDERS = ("person", "organization", "public_body", "by_entity", "none")
_BENCHMARKS = ("tab", "i2b2", "hipaa", "meddocan", "plpiibench")
_PUBLICATION_RULES = ("ms2025", "nsa2022")
STANDARDS = (*_BENCHMARKS, *_PUBLICATION_RULES)


@dataclass(frozen=True)
class LabelClass:
    id: str
    covers: str
    level: str
    identifier: str
    holder: str
    default: str
    basis: str
    standards: dict[str, str]
    rules: tuple[str, ...]
    hint: dict

    @property
    def label(self) -> str:
        return self.id.partition("/")[0]


@cache
def classes() -> dict[str, LabelClass]:
    """The class table of the package, by class id, in the order of the file."""
    return load_classes(TABLE)


def load_classes(path: Path) -> dict[str, LabelClass]:
    """The classes of a table, checked; an error names the class and the fault."""
    with path.open("rb") as file:
        content = tomllib.load(file)
    entries = content.get("class")
    if set(content) - {"class"} or not isinstance(entries, list) or not entries:
        raise ValueError(f"{path.name}: a table holds [[class]] entries and nothing else")
    table: dict[str, LabelClass] = {}
    for entry in entries:
        one = _class(entry)
        if one.id in table:
            raise ValueError(f"class {one.id}: listed twice")
        table[one.id] = one
    return table


def _class(entry: dict) -> LabelClass:
    one = LabelClass(**entry | {"rules": tuple(entry["rules"])})
    levels = tuple(_LEVEL_DEFAULTS)
    for key, allowed in (("level", levels), ("identifier", _IDENTIFIERS), ("holder", _HOLDERS)):
        if getattr(one, key) not in allowed:
            raise ValueError(
                f"class {one.id}: {key} {getattr(one, key)!r} is not one of {', '.join(allowed)}"
            )
    if one.default not in _LEVEL_DEFAULTS[one.level]:
        raise ValueError(
            f"class {one.id}: the default of a {one.level} class is "
            f"{' or '.join(_LEVEL_DEFAULTS[one.level])}, not {one.default!r}"
        )
    if one.level == "locked" and (reason := _not_lockable(one)):
        raise ValueError(f"class {one.id}: cannot be locked, {reason}")
    return one


def _not_lockable(one: LabelClass) -> str:
    """Why a class fails lock criteria 1 to 3 (docs/CLASSES.md), or ""; the fourth is a judgment."""
    secret = one.identifier == "secret"
    if not secret and (one.holder not in ("person", "by_entity") or one.identifier == "none"):
        return "it is not about a natural person and is no secret"
    stances = [one.standards[source] for source in _BENCHMARKS]
    if "keep" in stances:
        return "a benchmark or HIPAA leaves such a value"
    if not secret and stances.count("mask") < 2:
        return "fewer than two of the benchmarks and HIPAA mask it"
    if "keep" in (one.standards[rule] for rule in _PUBLICATION_RULES):
        return "a publication rule keeps it public"
    return ""
