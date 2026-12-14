import json
import os
import time
from datetime import UTC, datetime
from pathlib import Path

import anthropic
from dotenv import load_dotenv

load_dotenv()
MODEL = os.getenv("LLM_MODEL", "claude-haiku-5-5")
LOG = Path("logs/calls.jsonl")
client = anthropic.Anthropic()


def call(purpose: str, **kwargs):
    """One log Claude call, Returns full the full object"""
    kwargs.setdefault("model", MODEL)
    start = time.perf_counter()
    response = client.messages.create(**kwargs)
    settings = {k: v for k, v in kwargs.items() if k != "messages"}
    log_call(purpose, response, time.perf_counter() - start, settings)
    return response


def ask(prompt: str, max_tokens: int = 400, **options) -> str:
    start = time.perf_counter()
    response = client.messages.create(
        model=MODEL,
        max_tokens=max_tokens,
        messages=[{"role": "user", "content": prompt}],
        **options,
    )
    settings = {"max_tokens": max_tokens, **options}
    log_call(prompt, response, time.perf_counter() - start, settings)
    u = response.usage
    print(f"[{response.stop_reason}] in={u.input_tokens} out={u.output_tokens}")
    return "".join(b.text for b in response.content if b.type == "text")


def log_call(prompt: str, response, seconds: float, settings: dict) -> None:
    row = {
        "ts": datetime.now(UTC).isoformat(timespec="seconds"),
        "model": response.model,
        "stop_reason": response.stop_reason,
        "input_tokens": response.usage.input_tokens,
        "output_tokens": response.usage.output_tokens,
        "latency_s": round(seconds, 2),
        "prompt": prompt,
        "response": "".join(b.text for b in response.content if b.type == "text"),
        "settings": settings,  # what this request asked for,so a row explain itself
    }

    LOG.parent.mkdir(exist_ok=True)
    with LOG.open("a") as f:
        f.write(json.dumps(row) + "\n")


def chat(messages: list[dict], max_tokens: int = 400, **options) -> str:
    """Sends a whole conversation: every run so far, oldest first"""
    start = time.perf_counter()
    response = client.messages.create(
        model=MODEL, max_tokens=max_tokens, messages=messages, **options
    )
    settings = {"max_tokens": max_tokens, **options}
    log_call(messages, response, time.perf_counter() - start, settings)
    u = response.usage
    print(f"[{response.stop_reason}] in={u.input_tokens} out={u.output_tokens}")
    return "".join(b.text for b in response.content if b.type == "text")
