"""Velonos sessions, which keep their placeholders across the turns of an Extra conversation."""

from pathlib import Path

from sanibench.config import Config, load_config
from sanibench.tools.adapters.velonos import VelonosTool, load_bridge
from sanibench.tools.setup import ADAPTERS, ToolUnavailable, build_tool

ROOT = Path(__file__).parents[3]
SESSION = "velonos_session.py"
SESSION_ADAPTERS = {**ADAPTERS, "velonos": "sanibench.extra.common.sessions:VelonosSessions"}


class VelonosSessions(VelonosTool):
    def __init__(self, name, config):
        super().__init__(name, config)
        self.session_file = self._bridge.with_name(SESSION)
        self._opens = load_bridge(self.session_file).session

    def session(self):
        return self._opens(self._velonos)


def config_of(args) -> Config:
    """The config files the command line names, config.toml by default."""
    return load_config(*(args.config or [ROOT / "config.toml"]))


def open_sessions(args) -> VelonosSessions:
    tool = build_tool(args.benchmark, config_of(args), SESSION_ADAPTERS)
    if not hasattr(tool, "session"):
        raise ToolUnavailable(f"{args.benchmark} keeps no table across turns: only a session does")
    return tool
