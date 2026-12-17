"""Offline tests for llm/client.py: no API calls, no key needed."""

import json
from types import SimpleNamespace

import anthropic
import httpx2
import pytest

from llm import client as llm
from llm.text import NoText


def fake_message(stop_reason="end_turn", text="hi"):
    return SimpleNamespace(
        model="claude-haiku-5-5",
        stop_reason=stop_reason,
        usage=SimpleNamespace(input_tokens=1_000, output_tokens=200),
        content=[SimpleNamespace(type="text", text=text)] if text else [],
    )


@pytest.fixture
def log_file(tmp_path, monkeypatch):
    path = tmp_path / "calls.jsonl"
    monkeypatch.setattr(llm, "LOG", path)
    return path


def use_fake_api(monkeypatch, create):
    """Make client.with_options(...).messages.with_raw_response.create call `create`."""
    api = SimpleNamespace(
        messages=SimpleNamespace(with_raw_response=SimpleNamespace(create=create))
    )
    monkeypatch.setattr(llm.client, "with_options", lambda **kw: api)


def test_cost_for_known_model():
    # 1,000 in × $0.10/M + 200 out × $0.50/M = $0.0001 + $0.0001
    assert llm.cost_usd("claude-haiku-5-5", 1_000, 200) == pytest.approx(0.0002)


def test_cost_for_unknown_model_is_none():
    assert llm.cost_usd("some-other-model", 1_000, 200) is None


def test_successful_call_is_logged_with_cost_and_retries(log_file, monkeypatch):
    raw = SimpleNamespace(parse=fake_message, retries_taken=2)
    use_fake_api(monkeypatch, lambda **kw: raw)

    llm.call("test", max_tokens=10, messages=[{"role": "user", "content": "x"}])

    row = json.loads(log_file.read_text())
    assert row["purpose"] == "test"
    assert row["retries"] == 2
    assert row["cost_usd"] == pytest.approx(0.0002)
    assert "messages" not in row["settings"]


def test_failed_call_is_logged_and_raised(log_file, monkeypatch):
    def timeout(**kw):
        raise anthropic.APITimeoutError(request=httpx2.Request("POST", "https://api.anthropic.com"))

    use_fake_api(monkeypatch, timeout)

    with pytest.raises(anthropic.APITimeoutError):
        llm.call("test", max_tokens=10, messages=[{"role": "user", "content": "x"}])

    row = json.loads(log_file.read_text())
    assert row["error"] == "APITimeoutError"
    assert row["status_code"] is None


def test_ask_returns_the_text(log_file, monkeypatch):
    raw = SimpleNamespace(parse=fake_message, retries_taken=0)
    use_fake_api(monkeypatch, lambda **kw: raw)

    assert llm.ask("x") == "hi"


def test_ask_raises_on_cut_off_reply_but_still_logs_it(log_file, monkeypatch):
    # max_tokens=40 case: thinking used the budget, no text came back
    raw = SimpleNamespace(parse=lambda: fake_message("max_tokens", text=""), retries_taken=0)
    use_fake_api(monkeypatch, lambda **kw: raw)

    with pytest.raises(NoText, match="max_tokens"):
        llm.ask("x", max_tokens=40)

    row = json.loads(log_file.read_text())
    assert row["stop_reason"] == "max_tokens"
