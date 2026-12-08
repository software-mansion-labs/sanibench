"""How a tool section is set up, once for every reader: what its map, tier and rules make of it
(`resolve`), the sections a config derives from its tools (`derived`), the tool a section runs
(`build_tool`) and whether a profile scores it (`belongs`). `REFERENCES` are rows, not tools."""

import importlib
from collections.abc import Collection
from dataclasses import dataclass

from sanibench.dataset.profiles import Profile, default_profile, presets, profile_of
from sanibench.tools.tool_maps import KINDS, TIERS, ToolMap, classes_on, settings, tool_map

ADAPTERS = {
    "passthrough": "sanibench.tools.adapters.references:PassthroughTool",
    "velonos": "sanibench.tools.adapters.velonos:VelonosTool",
    "presidio": "sanibench.tools.adapters.presidio:PresidioTool",
    "command": "sanibench.tools.adapters.command:CommandTool",
    "folder": "sanibench.tools.adapters.folder:FolderTool",
    "patterns": "sanibench.tools.adapters.references:PatternsTool",
}
REFERENCES = ("passthrough", "patterns")
COMMON = frozenset({"adapter", "tier", "map", "rules", "kind", "publish", "every_class", "source"})


class ToolUnavailable(RuntimeError):
    """A tool that cannot run, with the reason."""


@dataclass(frozen=True)
class Setup:
    """A section as set up: SaniBench sets nothing of a tool without a map, so its tier is
    `default`, it has no classes (None) and no settings. The kind of a reference is `reference`."""

    options: dict
    reference: bool
    map: ToolMap | None
    tier: str
    profile: Profile
    classes: frozenset[str] | None
    settings: dict[str, object]
    kind: str
    publish: bool

    @property
    def known(self) -> Collection[str] | None:
        """The labels its map lets a tool answer with; None for a tool without a map."""
        return self.map.classes if self.map else None


def adapter_of(name: str, options: dict) -> str:
    """The adapter of a section: the one it names, `command` with a command, else its own name."""
    return options.get("adapter") or ("command" if "command" in options else name)


def resolve(name: str, options: dict) -> Setup:
    """The section `options` of tool `name` as set up, or why it cannot be: a value out of range,
    a map that is not there, rules for a tool that SaniBench sets nothing of."""
    tier = options.get("tier", "default")
    if tier not in TIERS:
        raise ToolUnavailable(f"tools.{name}.tier must be one of {', '.join(TIERS)}")
    reference = adapter_of(name, options) in REFERENCES
    if not reference and options.get("kind", KINDS[0]) not in KINDS:
        raise ToolUnavailable(f"tools.{name}.kind must be one of {', '.join(KINDS)}")
    for key in ("publish", "every_class"):
        if not isinstance(options.get(key, True), bool):
            raise ToolUnavailable(f"tools.{name}.{key} must be true or false")
    found = _map_of(name, options)
    if found is None and "map" in options:
        raise ToolUnavailable(f"tools.{name}: no map {options['map']!r} in sanibench/tools/maps")
    try:
        profile = profile_of(options)
    except ValueError as exc:
        raise ToolUnavailable(f"tools.{name}: {exc}") from None
    if "rules" in options and (found is None or tier != "task"):
        raise ToolUnavailable(f"tools.{name}: rules set the classes of a map in the tier task")
    if found is None and tier != "default":
        raise ToolUnavailable(
            f"tools.{name}: tier {tier} is set from a map in sanibench/tools/maps and "
            "the tool has none; without one it runs in default"
        )
    kind = "reference" if reference else options.get("kind") or (found.kind if found else "")
    return Setup(
        options=options,
        reference=reference,
        map=found,
        tier=tier,
        profile=profile,
        classes=classes_on(found, tier, profile) if found else None,
        settings=settings(found, tier) if found else {},
        kind=kind,
        publish=options.get("publish", True),
    )


def build_tool(name: str, config, adapters: dict[str, str] = ADAPTERS):
    """The tool of section `name`, of the class its adapter names in `adapters`."""
    adapter = adapter_of(name, config.tool(name))
    if adapter not in adapters:
        raise ToolUnavailable(f"unknown adapter {adapter!r}; known: {', '.join(adapters)}")
    module, _, cls = adapters[adapter].partition(":")
    return getattr(importlib.import_module(module), cls)(name, config)


def tool_names(config) -> list[str]:
    """The built-in adapters (not `command` or `folder`, which run a section), then the tools
    config.toml names."""
    built_in = [name for name in ADAPTERS if name not in ("command", "folder")]
    return list(dict.fromkeys([*built_in, *config.tools]))


def derived(tools: dict[str, dict]) -> dict[str, dict]:
    """`tools` with, after each tool that has a map, its `<tool>-default` section and a
    `<tool>-<preset>` for each preset that moves its `task` classes; an `every_class` tool's
    are rescores of its one run (`source`)."""
    official = default_profile()
    found = {}

    def add(name: str, section: dict) -> None:
        if name in tools:
            raise ValueError(f"tools.{name} is a section derived from its tool: rename it")
        found[name] = section

    for name, options in tools.items():
        found[name] = options
        mapped = _map_of(name, options)
        if mapped is None:
            continue
        if options.get("every_class"):
            own = {key: options[key] for key in ("publish", "kind") if key in options}
            own["source"] = name
        else:
            own = {"adapter": adapter_of(name, options), **options}
        own["map"] = mapped.name
        add(f"{name}-default", {**own, "tier": "default"})
        for preset, profile in presets().items():
            if classes_on(mapped, "task", profile) != classes_on(mapped, "task", official):
                add(f"{name}-{preset}", {**own, "tier": "task", "rules": preset})
    return found


def belongs(setup: Setup, profile: Profile) -> bool:
    """Whether a section is scored under `profile`: under the preset of its `rules` alone, and a
    `task` section only if the profile leaves its classes as they were."""
    if setup.options.get("rules", profile.name) != profile.name:
        return False
    return setup.tier != "task" or setup.map is None or not moved(setup, profile)


def moved(setup: Setup, profile: Profile) -> frozenset[str]:
    """The classes of the tool `profile` would turn on or off against the section's set-up."""
    return classes_on(setup.map, "task", profile) ^ classes_on(setup.map, "task", setup.profile)


def _map_of(name: str, options: dict) -> ToolMap | None:
    return tool_map(options.get("map", name))
