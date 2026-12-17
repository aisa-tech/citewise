"""Offline tests for warmups/extract.py: no API calls, no key needed."""

from pathlib import Path
from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from llm.text import NoText
from warmups import extract as ex


def fake_response(text: str, stop_reason: str = "end_turn"):
    """Mimic the parts of an Anthropic Message that extract() reads."""
    return SimpleNamespace(
        stop_reason=stop_reason,
        content=[
            SimpleNamespace(type="thinking", thinking=""),
            SimpleNamespace(type="text", text=text),
        ],
    )


def test_prompt_file_loads():
    cfg = ex.load_prompt(ex.PROMPT)
    assert cfg.version == "v3"
    assert "Never guess" in cfg.system


def test_unknown_key_in_prompt_file_is_rejected(tmp_path: Path):
    bad = tmp_path / "bad.yaml"
    bad.write_text("version: v9\nsystem: hi\nmax_tokens: 100\neffort: low\nmax_token: 5\n")
    with pytest.raises(ValidationError):
        ex.load_prompt(bad)


def test_schema_forbids_extra_fields():
    shape = ex.settings(ex.load_prompt(ex.PROMPT))["output_config"]["format"]
    assert shape["schema"]["additionalProperties"] is False


def test_missing_fields_come_back_as_none(monkeypatch):
    reply = '{"name": "Bob", "email": null, "phone": null, "company": null, "title": null}'
    monkeypatch.setattr(ex, "call", lambda *a, **k: fake_response(reply))
    contact = ex.extract(ex.load_prompt(ex.PROMPT), "Cheers, Bob")
    assert contact.name == "Bob"
    assert contact.company is None


def test_cut_off_reply_raises(monkeypatch):
    monkeypatch.setattr(ex, "call", lambda *a, **k: fake_response('{"name": "Bo', "max_tokens"))
    with pytest.raises(NoText):
        ex.extract(ex.load_prompt(ex.PROMPT), "Cheers, Bob")
