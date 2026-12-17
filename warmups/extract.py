"""Extractor CLI: messy text in, one validated contact record out.

    uv run python -m warmups.extract "John Snow | john.snow@northOfTheWall.com"
    uv run python -m warmups.extract --prompt v3 --fill-company "..."
    pbpaste | uv run python -m warmups.extract -

stdout: one JSON object (the record, tool calls, calls, tokens, cost).
stderr: a one-line summary for humans; errors exit with code 1.
Every model call is logged by llm.client.call() under one run_id.
"""

import argparse
import json
import sys
import uuid
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Literal

import anthropic
import yaml
from pydantic import BaseModel, ConfigDict

from llm.client import call, cost_usd
from llm.text import NoText, claude_text
from warmups.tools import definitions, email_domain, lookup_company, run_tool

PROMPTS = Path(__file__).resolve().parents[1] / "prompts"
DEFAULT_PROMPT = PROMPTS / "extract_v5.yaml"
MAX_MODEL_CALLS = 4  # per text: up to 3 tool rounds + the answer; more means a loop


class PromptConfig(BaseModel):
    """A prompt file: the system prompt and the settings it was tested with."""

    model_config = ConfigDict(extra="forbid")  # a typo in the YAML fails at load time

    version: str
    system: str
    max_tokens: int
    effort: Literal["low", "medium", "high", "xhigh", "max"]
    tools: list[Literal["lookup_company", "find_person"]] = []


class Contact(BaseModel):
    """One contact record. A field the text does not state is None, never a guess."""

    model_config = ConfigDict(extra="forbid")  # adds additionalProperties: false to the schema

    name: str | None
    email: str | None
    phone: str | None
    company: str | None
    title: str | None


@dataclass
class Extraction:
    """A record plus what it took to get it."""

    contact: Contact | None
    prompt_version: str
    run_id: str
    calls: int = 0
    tool_calls: list[dict] = field(default_factory=list)
    filled_by_code: list[str] = field(default_factory=list)
    input_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float = 0.0


class ToolLoopError(RuntimeError):
    """The model was still asking for tools after MAX_MODEL_CALLS calls."""


def load_prompt(path_or_version: str | Path) -> PromptConfig:
    """Read and validate a prompt file. "v4" is short for prompts/extract_v4.yaml."""
    path = Path(path_or_version)
    if not path.suffix:
        path = PROMPTS / f"extract_{path_or_version}.yaml"
    return PromptConfig(**yaml.safe_load(path.read_text()))


def settings(cfg: PromptConfig) -> dict:
    """What every call sends besides the messages: prompt, tools and the reply's shape."""
    shape = {"type": "json_schema", "schema": Contact.model_json_schema()}
    request = {
        "max_tokens": cfg.max_tokens,
        "system": cfg.system,
        "output_config": {"effort": cfg.effort, "format": shape},
    }
    if cfg.tools:
        request["tools"] = definitions(cfg.tools)
    return request


def extract(cfg: PromptConfig, text: str) -> Extraction:
    """One text in, one validated Contact out, with its cost.

    If the prompt offers tools, the model may ask for them; our code runs each
    request and sends the result back, at most MAX_MODEL_CALLS calls in all.

    Raises NoText if a reply was cut off or refused, ToolLoopError if the
    model keeps asking for tools.
    """
    result = Extraction(contact=None, prompt_version=cfg.version, run_id=uuid.uuid4().hex[:8])
    messages = [{"role": "user", "content": f"<text>\n{text}\n</text>"}]
    request = settings(cfg)

    for _ in range(MAX_MODEL_CALLS):
        response = call(
            f"extract {cfg.version}", run_id=result.run_id, messages=messages, **request
        )
        _add_usage(result, response)
        if response.stop_reason != "tool_use":
            break

        tool_results = []
        for block in response.content:
            if block.type != "tool_use":
                continue
            output, is_error = run_tool(block.name, block.input)
            result.tool_calls.append({"name": block.name, "input": block.input, "result": output})
            tool_result = {"type": "tool_result", "tool_use_id": block.id, "content": output}
            if is_error:
                tool_result["is_error"] = True
            tool_results.append(tool_result)
        messages.append({"role": "assistant", "content": response.content})
        messages.append({"role": "user", "content": tool_results})
    else:
        raise ToolLoopError(f"still asking for tools after {MAX_MODEL_CALLS} calls")

    result.contact = Contact.model_validate_json(claude_text(response))
    return result


def fill_company(result: Extraction) -> Extraction:
    """Workflow rule, no model decision: no company + known email domain -> look it up."""
    contact = result.contact
    if contact.company is None and (domain := email_domain(contact.email)):
        if company := lookup_company(domain):
            contact.company = company
            result.filled_by_code.append("company")
    return result


def _add_usage(result: Extraction, response) -> None:
    usage = response.usage
    result.calls += 1
    result.input_tokens += usage.input_tokens
    result.output_tokens += usage.output_tokens
    result.cost_usd += cost_usd(response.model, usage.input_tokens, usage.output_tokens) or 0.0


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Extract a contact record from messy text.")
    parser.add_argument("text", help='the text, or "-" to read it from stdin')
    parser.add_argument(
        "--prompt", default=DEFAULT_PROMPT, help="prompt file or version (v3, v4, v5)"
    )
    parser.add_argument(
        "--fill-company",
        action="store_true",
        help="after the model, fill a missing company from the email domain in code",
    )
    args = parser.parse_args(argv)

    text = sys.stdin.read() if args.text == "-" else args.text
    if not text.strip():
        parser.error("the text is empty")

    try:
        result = extract(load_prompt(args.prompt), text)
    except (NoText, ToolLoopError, anthropic.APIError) as exc:
        sys.exit(f"extract failed: {type(exc).__name__}: {exc}")
    if args.fill_company:
        fill_company(result)

    out = asdict(result) | {"contact": result.contact.model_dump()}
    print(json.dumps(out, ensure_ascii=False, indent=2))
    tools = ", ".join(t["name"] for t in result.tool_calls) or "none"
    print(
        f"[{result.prompt_version} {result.run_id}] {result.calls} call(s) · tools: {tools} · "
        f"{result.input_tokens} in / {result.output_tokens} out · ${result.cost_usd:.6f}",
        file=sys.stderr,
    )


if __name__ == "__main__":
    main()
