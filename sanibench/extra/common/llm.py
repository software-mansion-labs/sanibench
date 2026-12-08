"""The model's side of a conversation: one turn to Claude through external_tools/llm/ask.py, run as
a subprocess, so the package holds no LLM code. A reply is frozen: kept under a key of its
content in the caller's store and never asked again. A reply line keeps its own `_KEPT` keys; the
rest goes under `Reply.llm`."""

import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from sanibench.extra.common.roundtrip import Reply
from sanibench.files import read_lines, write_lines

ASK = Path(__file__).parents[3] / "external_tools" / "llm" / "ask.py"
MODEL = "claude-sonnet-5-5"
EFFORT = "high"
REPLIES = "replies.jsonl"
_KEPT = ("key", "text", "status", "error")


def chat(store: Path):
    """`answer` for `converse`: the user turns as they were sent, asked in one call."""
    return lambda sent: ask([{"role": "user", "content": text} for text in sent], store=store)


def content_key(model: str, effort: str, messages: list[dict]) -> str:
    content = json.dumps([model, effort, messages], ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(content.encode()).hexdigest()


def recorded(
    messages: list[dict], *, store: Path, model: str = MODEL, effort: str = EFFORT
) -> Reply | None:
    """The reply frozen in `store/replies.jsonl` for `messages`; None when there is none, or only
    an error."""
    found = _frozen(store / REPLIES, content_key(model, effort, messages))
    return None if found is None or found["status"] == "error" else _reply(found)


def ask(messages: list[dict], *, store: Path, model: str = MODEL, effort: str = EFFORT) -> Reply:
    """The reply to `messages`, from `store/replies.jsonl` when one is frozen there (an error is
    not), else from one call of ask.py, which appends its answer line to that file."""
    if (reply := recorded(messages, store=store, model=model, effort=effort)) is not None:
        return reply
    key = content_key(model, effort, messages)
    answers = store / REPLIES
    store.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=store) as folder:
        prompts = Path(folder, "prompts.jsonl")
        write_lines(prompts, [{"key": key, "messages": messages}])
        run = subprocess.run(
            [sys.executable, str(ASK), str(prompts), str(answers)]
            + ["--model", model, "--effort", effort],
            capture_output=True,
            text=True,
        )
    if run.returncode:
        return Reply("", "error", (run.stderr.strip().splitlines() or ["ask.py failed"])[-1])
    return _reply(_frozen(answers, key))


def _reply(found: dict) -> Reply:
    return Reply(
        found.get("text", ""),
        found["status"],
        found.get("error", ""),
        {name: value for name, value in found.items() if name not in _KEPT},
    )


def _frozen(answers: Path, key: str) -> dict | None:
    if not answers.exists():
        return None
    return next((line for line in reversed(read_lines(answers)) if line["key"] == key), None)
