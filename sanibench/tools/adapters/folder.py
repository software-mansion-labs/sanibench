"""A product run by hand in its own window: its answer to a record is the file the app wrote for it,
named by the map's `output_name`, in the section's folder of config.local.toml."""

from pathlib import Path

from sanibench.config import LOCAL
from sanibench.tools.base import BaseTool, Item, Sanitized, ToolUnavailable, failed


class FolderTool(BaseTool):
    def __init__(self, name, config):
        """Each section has a folder of its own: the app's switches differ between sections."""
        super().__init__(name, config)
        folder = config.local.get(name, {}).get("folder")
        if not folder:
            raise ToolUnavailable(
                f"no folder of its answers: set folder in [tools.{name}] of {LOCAL}"
            )
        self._folder = config.root / Path(folder).expanduser()

    def sanitize_batch(self, items: list[Item]) -> dict[str, Sanitized]:
        """The app's file for each record, line ends as written; an empty file fails its record,
        as no answer would score as all masked."""
        answers = {}
        for key, _, _ in items:
            path = self._folder / self.settings["output_name"].format(id=key)
            try:
                answer = path.read_bytes().decode()
            except OSError as exc:
                answers[key] = failed(
                    f"{type(exc).__name__}: the answer {path.name} cannot be read"
                )
                continue
            empty = not answer.strip()
            answers[key] = (
                failed(f"the answer {path.name} is empty") if empty else Sanitized(answer)
            )
        return answers
