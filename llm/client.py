"""The one way this project calls Claude: timeouts, retries, cost and a JSONL log.

Every model call goes through call(). ask() and chat() are small helpers on top
of it for the warm-up scripts.
"""

import json
import os
import time
from datetime import UTC, datetime
from pathlib import Path

import anthropic
from dotenv import load_dotenv

from llm.text import claude_text

load_dotenv()

MODEL = os.getenv("LLM_MODEL", "claude-haiku-5-5")
LOG = Path("logs/calls.jsonl")

# The SDK retries 408, 409, 429, 5xx, connection errors and timeouts with
# exponential backoff (0.5 s, 1 s, 2 s … max 8 s, with jitter) and honors the
# retry-after header. It never retries other 4xx errors such as 400.
TIMEOUT_S = 60.0
MAX_RETRIES = 3

# USD per 1M tokens: (input, output). Check before relying on it:
# https://platform.claude.com/docs/en/about-claude/pricing
# Haiku 5.5's price is for prompts up to 100K tokens ($0.50 / $2.50 above).
PRICES = {
    "claude-haiku-5-5": (0.10, 0.50),
    "claude-sonnet-5-5": (2.00, 10.00),
    "claude-opus-5-5": (4.00, 20.00),
}

client = anthropic.Anthropic(timeout=TIMEOUT_S, max_retries=MAX_RETRIES)


def cost_usd(model: str, input_tokens: int, output_tokens: int) -> float | None:
    """Estimated cost of one call, or None if the model has no price entry."""
    price = PRICES.get(model)
    if price is None:
        return None
    return (input_tokens * price[0] + output_tokens * price[1]) / 1_000_000


def call(
    purpose: str,
    *,
    run_id: str | None = None,
    timeout: float | None = None,
    max_retries: int | None = None,
    **kwargs,
):
    """Make one Claude call, log it, and return the full Message.

    purpose: a short label for the log ("extract v3", "d11 step 1").
    run_id: groups the calls of one task (e.g. one extraction with tool steps).
    timeout, max_retries: per-call overrides of the client defaults.
    kwargs: passed to messages.create (messages, max_tokens, system, tools, ...).
    Failed calls are logged too, then the error is raised again.
    """
    kwargs.setdefault("model", MODEL)
    settings = {k: v for k, v in kwargs.items() if k != "messages"}
    overrides = {"timeout": timeout, "max_retries": max_retries}
    api = client.with_options(**{k: v for k, v in overrides.items() if v is not None})

    start = time.perf_counter()
    try:
        raw = api.messages.with_raw_response.create(**kwargs)
    except anthropic.APIError as exc:
        _write(
            {
                "purpose": purpose,
                "run_id": run_id,
                "model": kwargs["model"],
                "error": type(exc).__name__,
                "status_code": getattr(exc, "status_code", None),
                "message": str(exc)[:500],
                "latency_s": round(time.perf_counter() - start, 2),
                "settings": settings,
            }
        )
        raise
    response = raw.parse()
    log_call(purpose, response, time.perf_counter() - start, settings, raw.retries_taken, run_id)
    return response


def log_call(
    purpose,
    response,
    seconds: float,
    settings: dict,
    retries: int = 0,
    run_id: str | None = None,
) -> None:
    """Append one row per successful call to logs/calls.jsonl."""
    usage = response.usage
    _write(
        {
            "purpose": purpose,
            "run_id": run_id,
            "model": response.model,
            "stop_reason": response.stop_reason,
            "input_tokens": usage.input_tokens,
            "output_tokens": usage.output_tokens,
            "cost_usd": cost_usd(response.model, usage.input_tokens, usage.output_tokens),
            "latency_s": round(seconds, 2),
            "retries": retries,
            "response": "".join(b.text for b in response.content if b.type == "text"),
            "tool_calls": [  # what the model asked our code to run
                {"name": b.name, "input": b.input} for b in response.content if b.type == "tool_use"
            ],
            "settings": settings,  # what this request asked for, so a row explains itself
        }
    )


def _write(row: dict) -> None:
    row = {"ts": datetime.now(UTC).isoformat(timespec="seconds"), **row}
    LOG.parent.mkdir(exist_ok=True)
    with LOG.open("a") as f:
        f.write(json.dumps(row, default=str) + "\n")


def _print_usage(response) -> None:
    u = response.usage
    cost = cost_usd(response.model, u.input_tokens, u.output_tokens)
    cost_text = f" ${cost:.6f}" if cost is not None else ""
    print(f"[{response.stop_reason}] in={u.input_tokens} out={u.output_tokens}{cost_text}")


def ask(prompt: str, max_tokens: int = 400, **options) -> str:
    """Warm-up helper: one user message in, the reply's text out.

    Raises llm.text.NoText if the reply was cut off (max_tokens), refused or
    empty. The call is already logged by then, so the row still shows why.
    """
    response = call(
        prompt,
        max_tokens=max_tokens,
        messages=[{"role": "user", "content": prompt}],
        **options,
    )
    _print_usage(response)
    return claude_text(response)


def chat(messages: list[dict], max_tokens: int = 400, **options) -> str:
    """Warm-up helper: send a whole conversation, oldest message first.

    Raises llm.text.NoText like ask().
    """
    response = call(messages, max_tokens=max_tokens, messages=messages, **options)
    _print_usage(response)
    return claude_text(response)
