"""Velonos run from a local checkout through a bridge file."""

import hashlib
import importlib.util
import os
from pathlib import Path

from sanibench.config import LOCAL
from sanibench.provenance import shown, tracked_changes
from sanibench.tools.base import BaseTool, Sanitized, ToolUnavailable

_ENV = {"repo": "VELONOS_REPO", "bridge": "VELONOS_BRIDGE"}
_BRIDGE = "velonos_bridge.local.py"


class VelonosTool(BaseTool):
    needs_map = True

    def __init__(self, name, config):
        """The bridge refuses with ToolUnavailable; any other error is a crash, as for any tool."""
        super().__init__(name, config)
        local = _local(name, self.map.name, config.local)
        self._repo = _place(name, "repo", local, config.root)
        if not self._repo.is_dir():
            raise ToolUnavailable(f"the Velonos checkout {shown(self._repo)} is not a folder")
        self._bridge = _place(name, "bridge", local, config.root, default=_BRIDGE)
        self._disabled = sorted(set(self.map.classes) - self.classes)
        opened = getattr(load_bridge(self._bridge), "open", None)
        if opened is None:
            raise ToolUnavailable("the Velonos bridge has no open(repo, threshold, disabled_types)")
        try:
            self._velonos = opened(self._repo, self.settings["threshold"], self._disabled)
        except ToolUnavailable as exc:
            raise ToolUnavailable(f"Velonos cannot run: {exc}") from None
        self._found = found = self._velonos.describe()
        self._check_described(found)

    def _check_described(self, found: dict) -> None:
        """The app that runs must be the one the map, the tier and the section describe."""
        types, mapped = set(found.get("types") or ()), set(self.map.classes)
        if types != mapped:
            raise ToolUnavailable(
                "the app's types differ from maps/velonos.toml: "
                f"not mapped {sorted(types - mapped)}, not in the app {sorted(mapped - types)}"
            )
        checks = [
            (
                "starts off",
                found.get("off_by_default"),
                [n for n in mapped if not self.map.classes[n].shipped],
            ),
            ("runs with the types off", found.get("disabled_types"), self._disabled),
            ("runs with the language packs", found.get("packs"), self.settings["packs"]),
        ]
        for what, given, expected in checks:
            if sorted(given or ()) != sorted(expected):
                raise ToolUnavailable(
                    f"the app {what} {sorted(given or ())}, maps/velonos.toml and its tier "
                    f"{sorted(expected)}"
                )
        if (shipped := found.get("threshold")) != self.settings["threshold"]:
            raise ToolUnavailable(
                f"the shipped apps set the threshold {shipped}, maps/velonos.toml "
                f"{self.settings['threshold']}"
            )

    def sanitize(self, text: str, lang: str) -> Sanitized:
        """An error of Velonos goes up as a failure (the product would block)."""
        return Sanitized(self._velonos.redact(text, lang))

    def info(self) -> dict:
        """What ran."""
        found = self._found
        shipped = {name for name, one in self.map.classes.items() if one.shipped}
        changed = {"on": sorted(self.classes - shipped), "off": sorted(shipped - self.classes)}
        return {
            "app_version": found.get("app_version"),
            "model_date": found.get("model_date"),
            "commit_date": found.get("commit_date"),
            "dirty": tracked_changes(self._repo),
            "backend": found.get("backend"),
            "bridge": hashlib.sha256(self._bridge.read_bytes()).hexdigest(),
            "threshold": self.settings["threshold"],
            "disabled_types": found.get("disabled_types"),
            **({"changed_from_app": changed} if changed["on"] or changed["off"] else {}),
        }


def _local(name: str, mapped: str, tools: dict) -> dict:
    """[tools.<name>] of config.local.toml, else its map's (one checkout serves every tier)."""
    section = tools.get(name if name in tools else mapped, {})
    if unknown := sorted(set(section) - set(_ENV)):
        raise ToolUnavailable(f"{LOCAL}: tools.{name}: unknown key {', '.join(unknown)}")
    return section


def _place(name: str, key: str, local: dict, root: Path, default: str = "") -> Path:
    """A path from its variable, config.local.toml or the default, relative to config.toml."""
    value = os.environ.get(_ENV[key], "").strip() or str(local.get(key, "")).strip() or default
    if not value:
        raise ToolUnavailable(
            f"the Velonos {key} is not set: set {_ENV[key]}, or {key} in [tools.{name}] of "
            f"{LOCAL} beside config.toml"
        )
    return (root / Path(value).expanduser()).resolve()


def load_bridge(path: Path):
    spec = (
        importlib.util.spec_from_file_location("velonos_bridge", path) if path.is_file() else None
    )
    if spec is None:
        raise ToolUnavailable(f"the Velonos bridge {shown(path)} is missing or no Python file")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
