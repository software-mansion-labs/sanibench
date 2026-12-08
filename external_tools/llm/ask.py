"""Puts the prompts of a JSONL file to Claude, one answer line each; standard library only.

ANTHROPIC_API_KEY=... python ask.py prompts.jsonl answers.jsonl [--model M] [--effort E]
"""

import argparse
import http.client
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

URL = "https://api.anthropic.com/v1/messages"
API_VERSION = "2026-10-21"
MODELS = ("claude-sonnet-5-5", "claude-haiku-5-5")
EFFORTS = ("low", "medium", "high", "xhigh", "max")
STATUS = {
    "end_turn": "ok",
    "max_tokens": "cut",
    "model_context_window_exceeded": "cut",
    "refusal": "refused",
}
TRANSIENT = {408, 409, 429, 500, 502, 503, 504, 529}
STOPS = {401, 402, 403, 404, 429}
MAX_TOKENS = 16000
ATTEMPTS = 5
TIMEOUT = 600
FAILURES = (OSError, http.client.HTTPException, ValueError, KeyError)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("prompts", type=Path, help="JSONL with key and messages")
    parser.add_argument("answers", type=Path, help="JSONL the answers are appended to")
    parser.add_argument("--model", choices=MODELS, default=MODELS[0])
    parser.add_argument("--effort", choices=EFFORTS, default="high")
    args = parser.parse_args(argv)
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        sys.exit("ANTHROPIC_API_KEY is not set")
    requests = [(prompt["key"], _body(prompt, args)) for prompt in _read(args.prompts)]
    with args.answers.open("a", encoding="utf-8") as out:
        for key, body in requests:
            line = {"key": key, **_ask(body, api_key)}
            out.write(json.dumps(line, ensure_ascii=False))
            out.write("\n")
            out.flush()
            if line.get("http") in STOPS:
                sys.exit(f"stopped at {key}: {line['error']}")


def _read(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text("utf-8").split("\n") if line.strip()]


def _body(prompt: dict, args: argparse.Namespace) -> dict:
    return {
        "model": args.model,
        "max_tokens": MAX_TOKENS,
        "thinking": {"type": "adaptive"},
        "output_config": {"effort": args.effort},
        "messages": prompt["messages"],
    }


def _ask(body: dict, api_key: str) -> dict:
    """The answer line but its key; a failure is a status, so the file says what happened."""
    try:
        reply, request_id = _post_retrying(body, api_key)
        found = _answer(reply, request_id)
    except urllib.error.HTTPError as exc:
        found = {
            "status": "error",
            "error": _described(exc),
            "http": exc.code,
            "request_id": _request_id(exc),
        }
    except FAILURES as exc:
        found = {"status": "error", "error": f"{type(exc).__name__}: {exc}"}
    return {**found, "api_version": API_VERSION}


def _answer(reply: dict, request_id: str | None) -> dict:
    reason = reply["stop_reason"]
    found = {
        "status": STATUS.get(reason, "error"),
        "text": "".join(block["text"] for block in reply["content"] if block["type"] == "text"),
        "stop_reason": reason,
        "stop_details": reply.get("stop_details"),
        "model": reply["model"],
        "request_id": request_id,
        "usage": reply["usage"],
    }
    return found if reason in STATUS else {**found, "error": f"unexpected stop_reason {reason!r}"}


def _post_retrying(body: dict, api_key: str) -> tuple[dict, str | None]:
    headers = {
        "content-type": "application/json",
        "x-api-key": api_key,
        "anthropic-version": API_VERSION,
    }
    request = urllib.request.Request(URL, json.dumps(body).encode(), headers)
    for attempt in range(1, ATTEMPTS):
        wait = ""
        try:
            return _post_once(request)
        except urllib.error.HTTPError as exc:
            if exc.code not in TRANSIENT:
                raise
            wait = exc.headers.get("retry-after", "")
        except (OSError, http.client.HTTPException):
            pass
        time.sleep(float(wait) if wait.isdigit() else 2.0**attempt)
    return _post_once(request)


def _post_once(request: urllib.request.Request) -> tuple[dict, str | None]:
    with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
        return json.load(response), _request_id(response)


def _request_id(response) -> str | None:
    return response.headers.get("request-id")


def _described(exc: urllib.error.HTTPError) -> str:
    try:
        found = json.load(exc)["error"]
        return f"HTTP {exc.code} {found['type']}: {found['message']}"
    except FAILURES:
        return f"HTTP {exc.code}"


if __name__ == "__main__":
    main()
