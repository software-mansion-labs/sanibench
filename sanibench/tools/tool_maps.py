"""How every tool is set up from its map in `maps/`: one rule for two tiers (docs/TOOLS.md).
The regions are the ISO 3166 codes of the countries of CORE v1."""

import tomllib
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from sanibench.dataset.classes import classes
from sanibench.dataset.data import CORE_COUNTRIES
from sanibench.dataset.profiles import Profile

MAPS = Path(__file__).with_name("maps")
TIERS = ("default", "task")
KINDS = ("product", "library", "model")
_REGIONS = tuple(sorted(country.split("-")[-1].upper() for country in CORE_COUNTRIES))
ABOUT = {
    "model": "Model",
    "version": "Version",
    "languages": "Languages",
    "switch": "How its classes are switched",
    "long_texts": "Long texts",
}
_CLASS = frozenset(
    {"covers", "source", "note", "shipped", "recognizers", "country", "country_source"}
)
_SETTING = frozenset({"value", "source", "note", "regional"})


@dataclass(frozen=True)
class ToolClass:
    covers: tuple[str, ...]
    source: str
    shipped: bool = True
    note: str = ""
    recognizers: tuple[str, ...] = ()
    country: str = ""
    country_source: str = ""

    @property
    def in_core(self) -> bool:
        """Whether the class is not tied to a country, or to one of CORE v1."""
        return self.country in ("", *_REGIONS)


@dataclass(frozen=True)
class Setting:
    value: object
    source: str
    note: str = ""
    regional: bool = False


@dataclass(frozen=True)
class ToolMap:
    name: str
    title: str
    kind: str
    about: dict[str, str]
    sources: dict[str, dict[str, str]]
    settings: dict[str, Setting]
    classes: dict[str, ToolClass]


def classes_on(tool: ToolMap, tier: str, profile: Profile) -> frozenset[str]:
    """The tool's classes on in a tier: as shipped, else each covering a `must` of `profile`,
    unless its vendor ties it to a country outside CORE v1."""
    if tier == "default":
        return frozenset(name for name, one in tool.classes.items() if one.shipped)
    return frozenset(
        name
        for name, one in tool.classes.items()
        if any(profile.policies[covered] == "must" for covered in one.covers) and one.in_core
    )


def settings(tool: ToolMap, tier: str) -> dict[str, object]:
    """The tool's settings in a tier; outside `default`, extended by the regions of CORE v1."""
    found = {}
    for name, one in tool.settings.items():
        value = one.value
        if tier != "default" and one.regional:
            value = [*value, *(code for code in _REGIONS if code not in value)]
        found[name] = value
    return found


@cache
def tool_maps() -> dict[str, ToolMap]:
    return {
        path.stem: _load_map(path) for path in sorted(MAPS.glob("*.toml"), key=lambda p: p.stem)
    }


def tool_map(name: str) -> ToolMap | None:
    return tool_maps().get(name)


def _load_map(path: Path) -> ToolMap:
    """A map, checked against the class table; an error names the file and the fault."""
    with path.open("rb") as file:
        content = tomllib.load(file)
    where = path.name
    if set(content) != {"tool", "source", "setting", "class"}:
        raise ValueError(f"{where}: a map has [tool], [source.*], [setting.*] and [class.*]")
    head = dict(content["tool"])
    title, kind = head.pop("title", ""), head.pop("kind", "")
    if kind not in KINDS or not title:
        raise ValueError(f"{where}: tool.title is a text, tool.kind one of {', '.join(KINDS)}")
    if set(head) != set(ABOUT) or not all(isinstance(v, str) and v for v in head.values()):
        raise ValueError(f"{where}: tool has title, kind and the texts {', '.join(ABOUT)}")
    sources = content["source"]
    for key, source in sources.items():
        if set(source) != {"what", "where", "read"}:
            raise ValueError(f"{where}: source.{key} has what, where and read")
    found = {k: _tool_class(where, k, v, sources) for k, v in content["class"].items()}
    given = {k: _setting(where, k, v, sources) for k, v in content["setting"].items()}
    return ToolMap(
        name=path.stem,
        title=title,
        kind=kind,
        about=head,
        sources=sources,
        settings=given,
        classes=found,
    )


def _tool_class(where: str, name: str, entry: dict, sources: dict) -> ToolClass:
    if unknown := sorted(set(entry) - _CLASS):
        raise ValueError(f"{where}: class {name}: unknown keys {', '.join(unknown)}")
    covers = entry.get("covers")
    if not isinstance(covers, list):
        raise ValueError(f"{where}: class {name}: covers is a list of SaniBench classes")
    if unknown := sorted(set(covers) - set(classes())):
        raise ValueError(f"{where}: class {name}: covers lists SaniBench classes ({unknown})")
    recognizers = entry.get("recognizers", [])
    if not isinstance(recognizers, list) or not all(isinstance(r, str) for r in recognizers):
        raise ValueError(f"{where}: class {name}: recognizers is a list of texts")
    if entry.get("source") not in sources:
        raise ValueError(f"{where}: class {name}: its source is none of [source.*]")
    if not covers and not entry.get("note"):
        raise ValueError(f"{where}: class {name}: covers nothing, and the note must say why")
    if not isinstance(entry.get("shipped", True), bool):
        raise ValueError(f"{where}: class {name}: shipped is true or false")
    country, country_source = entry.get("country", ""), entry.get("country_source", "")
    if bool(country) != bool(country_source) or country_source not in {"", *sources}:
        raise ValueError(f"{where}: class {name}: country comes with its country_source")
    return ToolClass(**{**entry, "covers": tuple(covers), "recognizers": tuple(recognizers)})


def _setting(where: str, name: str, entry: dict, sources: dict) -> Setting:
    if not {"value", "source"} <= set(entry) <= _SETTING:
        known = ", ".join(sorted(_SETTING))
        raise ValueError(f"{where}: setting {name}: value and source, of {known}")
    if entry["source"] not in sources:
        raise ValueError(f"{where}: setting {name}: its source is none of [source.*]")
    regional = entry.get("regional", False)
    if not isinstance(regional, bool) or regional and not isinstance(entry["value"], list):
        raise ValueError(f"{where}: setting {name}: regional (true or false) marks a list")
    return Setting(**entry)
