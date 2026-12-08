"""A tool run as a program of its own on JSONL files (external_tools/README.md)."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Collection
from pathlib import Path
from string import Formatter

from sanibench.tools.base import BaseTool, Item, Sanitized, ToolUnavailable, failed, masked

_PLACEHOLDERS = frozenset({"python", "input", "output", "classes", "settings"})
_WRITTEN = (
    "names {python}, {input}, {output}, {classes} or {settings}, and writes a brace as {{ or }}"
)


class CommandTool(BaseTool):
    """A tool run as its own program on JSONL files, by the contract of external_tools/README.md."""

    keys = frozenset({"command", "venv"})

    def __init__(self, name, config):
        """The command is checked here, so that filling it in can never fail a batch or the run.
        A tool with a map is set up by its tier alone: it must get the classes, and only it can."""
        super().__init__(name, config)
        command = self._command = self.options.get("command")
        where = f"tools.{name}.command"
        if not (isinstance(command, list) and command and all(isinstance(p, str) for p in command)):
            raise ToolUnavailable(f"{where} must be a list of arguments (docs/CONFIGURATION.md)")
        if (named := _named(command)) is None:
            raise ToolUnavailable(f"{where} {_WRITTEN}")
        if not {"input", "output"} <= named:
            raise ToolUnavailable(f"{where} must name both {{input}} and {{output}}")
        if (self.map is not None) != ("classes" in named):
            raise ToolUnavailable(f"{where} names {{classes}} if and only if the tool has a map")
        venv = self.options.get("venv")
        self._python = str(config.root / venv / "bin" / "python") if venv else sys.executable
        program = command[0].replace("{python}", self._python)
        if not (shutil.which(program) or (config.root / program).is_file()):
            raise ToolUnavailable(f"{program} is not installed (external_tools/README.md)")

    def sanitize_batch(self, items: list[Item]) -> dict[str, Sanitized]:
        """The batch holds records: it lies beside the git-ignored results, not in the system's
        temp folder, where a run killed half-way would leave it."""
        scratch = self.config.results_dir / self.name
        scratch.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix=f".batch-{os.getpid()}-", dir=scratch) as tmp:
            source, target = Path(tmp, "in.jsonl"), Path(tmp, "out.jsonl")
            lines = (
                json.dumps({"id": str(i), "text": text, "lang": lang}, ensure_ascii=False)
                for i, (_, text, lang) in enumerate(items)
            )
            source.write_text("\n".join(lines) + "\n", encoding="utf-8")
            failure = ""
            try:
                self._run(self._command, source, target)
            except (OSError, subprocess.CalledProcessError) as exc:
                failure = _failure(exc)
            by_id = {}
            for line in target.read_bytes().split(b"\n") if target.exists() else []:
                try:
                    row = json.loads(line)
                except ValueError:
                    continue
                if isinstance(row, dict) and "id" in row:
                    by_id[str(row["id"])] = row
        return {
            key: _parsed(by_id.get(str(i)), text, self.classes, failure, self.known)
            for i, (key, text, _) in enumerate(items)
        }

    def info(self) -> dict:
        """The command and what it prints for --info, or why it printed none."""
        details: dict = {"command": self._command}
        own = [part for part in self._command if not {"input", "output"} & _named([part])]
        try:
            reply = self._run([*own, "--info"], capture_output=True, text=True, encoding="utf-8")
            given = json.loads(reply.stdout)
            if not isinstance(given, dict):
                raise ValueError(f"{type(given).__name__}, not an object")
            details.update(given)
        except (OSError, subprocess.CalledProcessError) as exc:
            details["info_error"] = _failure(exc)
        except ValueError as exc:
            details["info_error"] = f"--info printed no JSON object: {exc}"
        return details

    def _run(self, template: list[str], source="", target="", **options):
        given = {
            "classes": ",".join(sorted(self.classes or ())),
            "settings": json.dumps(self.settings),
        }
        argv = [
            part.format(python=self._python, input=source, output=target, **given)
            for part in template
        ]
        env = {**os.environ, "PYTHONUTF8": "1"}
        return subprocess.run(argv, check=True, cwd=self.config.root, env=env, **options)


def _failure(exc: OSError | subprocess.CalledProcessError) -> str:
    """What went wrong, without a path: the command line holds the interpreter's and the batch's."""
    if isinstance(exc, subprocess.CalledProcessError):
        return f"the command exited with status {exc.returncode}"
    return f"the command did not start: {exc.strerror or type(exc).__name__}"


def _named(parts: list[str]) -> set[str] | None:
    """The placeholders the parts name, or None where a brace is not one of _PLACEHOLDERS."""
    try:
        named = {
            field
            for part in parts
            for _, field, _, _ in Formatter().parse(part)
            if field is not None
        }
    except ValueError:
        return None
    return named if named <= _PLACEHOLDERS else None


def _parsed(
    row: dict | None,
    asked: str,
    classes: frozenset[str] | None,
    failure: str,
    known: Collection[str] | None,
) -> Sanitized:
    """A row as the contract says, else an error: a broken program never passes for a safe one. Both
    spans and a text is refused: which one would be scored is not for the tool to leave open."""
    if row is None:
        return failed(failure or "missing from the tool's output")
    status = row.get("status", "ok")
    if status not in ("ok", "error"):
        return failed(f"unknown status {status!r}")
    if status == "ok" and "spans" in row:
        if "text" in row:
            return failed("both spans and a text in the tool's output")
        return masked(asked, row["spans"], classes, known)
    if status == "ok" and not isinstance(row.get("text"), str):
        return failed("no text in the tool's output")
    text = row.get("text") if isinstance(row.get("text"), str) else ""
    error = str(row.get("error", ""))
    return Sanitized(text, status=status, error=error)
