"""Offline tests for warmups/extract.py and warmups/tools.py: no API calls, no key."""

import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from llm.text import NoText
from warmups import extract as ex
from warmups import tools

NO_COMPANY = '{"name": "John Snow", "email": "john.snow@northofthewall.com", "phone": null, "company": null, "title": null}'  # noqa: E501
WITH_COMPANY = NO_COMPANY.replace('"company": null', '"company": "Night\'s Watch Ltd"')


def message(*blocks, stop_reason="end_turn"):
    """Mimic the parts of an Anthropic Message that extract() reads."""
    return SimpleNamespace(
        model="claude-haiku-5-5",
        stop_reason=stop_reason,
        usage=SimpleNamespace(input_tokens=1_000, output_tokens=100),
        content=[SimpleNamespace(type="thinking", thinking=""), *blocks],
    )


def text(t):
    return SimpleNamespace(type="text", text=t)


def tool_use(name, **args):
    return SimpleNamespace(type="tool_use", id=f"toolu_{name}", name=name, input=args)


def fake_api(monkeypatch, *replies):
    """call() returns the replies in order and records the messages it was sent."""
    sent, queue = [], list(replies)

    def call(purpose, *, run_id=None, messages, **kwargs):
        sent.append(json.loads(json.dumps(messages, default=vars)))
        return queue.pop(0)

    monkeypatch.setattr(ex, "call", call)
    return sent


# --- prompt files -----------------------------------------------------------


@pytest.mark.parametrize("version", ["v3", "v4", "v5"])
def test_prompt_files_load(version):
    cfg = ex.load_prompt(version)
    assert cfg.version == version
    assert "Never guess" in cfg.system


def test_unknown_key_in_prompt_file_is_rejected(tmp_path: Path):
    bad = tmp_path / "bad.yaml"
    bad.write_text("version: v9\nsystem: hi\nmax_tokens: 100\neffort: low\nmax_token: 5\n")
    with pytest.raises(ValidationError):
        ex.load_prompt(bad)


def test_unknown_tool_in_prompt_file_is_rejected(tmp_path: Path):
    bad = tmp_path / "bad.yaml"
    bad.write_text("version: v9\nsystem: hi\nmax_tokens: 100\neffort: low\ntools: [send_email]\n")
    with pytest.raises(ValidationError):
        ex.load_prompt(bad)


def test_schema_forbids_extra_fields():
    shape = ex.settings(ex.load_prompt("v3"))["output_config"]["format"]
    assert shape["schema"]["additionalProperties"] is False


def test_tools_are_sent_only_when_the_prompt_lists_them():
    assert "tools" not in ex.settings(ex.load_prompt("v3"))
    sent = [t["name"] for t in ex.settings(ex.load_prompt("v5"))["tools"]]
    assert sent == ["lookup_company", "find_person"]


# --- the tool loop ----------------------------------------------------------


def test_company_in_text_means_one_call_and_no_tool(monkeypatch):
    sent = fake_api(monkeypatch, message(text(WITH_COMPANY)))
    result = ex.extract(ex.load_prompt("v4"), "John Snow | Night's Watch Ltd | john.snow@...")
    assert len(sent) == 1
    assert result.calls == 1
    assert result.tool_calls == []


def test_tool_round_trip(monkeypatch):
    sent = fake_api(
        monkeypatch,
        message(tool_use("lookup_company", domain="northofthewall.com"), stop_reason="tool_use"),
        message(text(WITH_COMPANY)),
    )
    result = ex.extract(ex.load_prompt("v4"), "John Snow | john.snow@northOfTheWall.com")

    assert result.contact.company == "Night's Watch Ltd"
    assert result.calls == 2
    assert result.cost_usd == pytest.approx(2 * (1_000 * 0.10 + 100 * 0.50) / 1e6)
    # second request = user text, assistant tool_use, user tool_result with the same id
    second = sent[1]
    assert [m["role"] for m in second] == ["user", "assistant", "user"]
    tool_result = second[2]["content"][0]
    assert tool_result["tool_use_id"] == "toolu_lookup_company"
    assert json.loads(tool_result["content"]) == {"company": "Night's Watch Ltd"}


def test_unknown_tool_goes_back_as_an_error(monkeypatch):
    sent = fake_api(
        monkeypatch,
        message(tool_use("send_email", to="x"), stop_reason="tool_use"),
        message(text(NO_COMPANY)),
    )
    ex.extract(ex.load_prompt("v4"), "John Snow | john.snow@northOfTheWall.com")
    assert sent[1][2]["content"][0]["is_error"] is True


def test_endless_tool_requests_are_stopped(monkeypatch):
    ask_again = message(tool_use("lookup_company", domain="x.io"), stop_reason="tool_use")
    fake_api(monkeypatch, *[ask_again] * ex.MAX_MODEL_CALLS)
    with pytest.raises(ex.ToolLoopError):
        ex.extract(ex.load_prompt("v4"), "John | john@x.io")


def test_missing_fields_come_back_as_none(monkeypatch):
    reply = '{"name": "Bob", "email": null, "phone": null, "company": null, "title": null}'
    fake_api(monkeypatch, message(text(reply)))
    result = ex.extract(ex.load_prompt("v3"), "Cheers, Bob")
    assert result.contact.name == "Bob"
    assert result.contact.company is None


def test_cut_off_reply_raises(monkeypatch):
    fake_api(monkeypatch, message(text('{"name": "Bo'), stop_reason="max_tokens"))
    with pytest.raises(NoText):
        ex.extract(ex.load_prompt("v3"), "Cheers, Bob")


# --- the workflow rule (code decides) --------------------------------------


def test_fill_company_from_known_domain(monkeypatch):
    fake_api(monkeypatch, message(text(NO_COMPANY)))
    result = ex.fill_company(ex.extract(ex.load_prompt("v3"), "..."))
    assert result.contact.company == "Night's Watch Ltd"
    assert result.filled_by_code == ["company"]


def test_fill_company_leaves_unknown_domain_null(monkeypatch):
    reply = NO_COMPANY.replace("northofthewall.com", "unknown.dev")
    fake_api(monkeypatch, message(text(reply)))
    result = ex.fill_company(ex.extract(ex.load_prompt("v3"), "..."))
    assert result.contact.company is None
    assert result.filled_by_code == []


# --- the tools themselves ---------------------------------------------------


def test_lookup_company_ignores_case_and_returns_none_when_unknown():
    assert tools.lookup_company("NorthOfTheWall.com") == "Night's Watch Ltd"
    assert tools.lookup_company("unknown.dev") is None


def test_find_person_needs_first_and_last_name():
    assert [p["email"] for p in tools.find_person("bob stone")] == ["bob.stone@acme.io"]
    assert tools.find_person("Bob") == []  # first name alone: not enough
    assert tools.find_person("Sam Tarly") == []  # whole words only, not "Samwell"
    assert tools.find_person("Nobody Here") == []
    assert tools.find_person("  ") == []


def test_email_domain():
    assert tools.email_domain("Jane@Acme.IO") == "acme.io"
    assert tools.email_domain("no-at-sign") is None
    assert tools.email_domain(None) is None


def test_run_tool_never_raises():
    assert tools.run_tool("lookup_company", {"domain": "acme.io"}) == (
        '{"company": "Acme Inc"}',
        False,
    )
    assert tools.run_tool("nope", {})[1] is True
    assert tools.run_tool("lookup_company", {})[1] is True  # missing input -> error result
