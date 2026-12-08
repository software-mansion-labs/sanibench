"""Driving a session over the user turn of an item."""

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Protocol

from sanibench.tools.answers import readable_error


class Session(Protocol):
    def send(self, messages: list[str]) -> list[str]: ...
    def restore(self, reply: str) -> str: ...


@dataclass
class Reply:
    """A status other than ok (a refusal, a cut reply) stops the step; `llm` is what the model's
    answer adds: stop reason, usage, ..."""

    text: str
    status: str = "ok"
    error: str = ""
    llm: dict = field(default_factory=dict)


def converse(session: Session, turn: str, answer: Callable[[list[str]], Reply]) -> dict:
    """One user turn through a session: `session.send([turn])`, `answer(sent)` and
    `session.restore(text)`, in that order: a restore records the forms it wrote.

    The step has `stage` (the last of send, answer and restore it reached), `status`, `error`,
    `sent`, `reply`, `restored` and `llm`. A status other than "ok" (a refusal, a cut reply, a step
    that raised) stops it before the restore. Every error is cut to one short line, with the home
    path shortened, whoever wrote it; a value of the record that it quotes is not looked for."""
    step = {
        "stage": "send",
        "status": "ok",
        "error": "",
        "sent": [],
        "reply": "",
        "restored": "",
        "llm": {},
    }
    error: str | Exception = ""
    try:
        step["sent"] = session.send([turn])
        step["stage"] = "answer"
        reply = answer(step["sent"])
        error = reply.error
        step.update(status=reply.status, reply=reply.text, llm=reply.llm)
        if reply.status == "ok":
            step["stage"] = "restore"
            step["restored"] = session.restore(reply.text)
    except Exception as exc:
        step["status"], error = "error", exc
    step["error"] = readable_error(error)
    return step


def stop_if_llm_failed(item_id: str, step: dict) -> dict:
    if step["stage"] == "answer" and step["status"] == "error":
        raise SystemExit(
            f"{item_id}: the LLM failed: {step['error']}; rerun, frozen replies are not asked again"
        )
    return step
