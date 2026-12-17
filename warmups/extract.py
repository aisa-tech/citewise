"""Extract a contact record from messy text, with structured outputs.

Run from the repo root:  uv run python -m warmups.extract
"""

import json
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict

from llm.client import call
from llm.text import claude_text

PROMPT = Path("prompts/extract_v3.yaml")

SAMPLES = {
    "no company": "Thanks!\n--\nJohn Snow | Senior Data Scientist | john.snow@northOfTheWall.com",
    "full": "Best, Jane Doe, CTO | Acme Inc | jane@acme.io | +1 555 0100",
    "name only": "Cheers, Bob",
}


class PromptConfig(BaseModel):
    """A prompt file: the system prompt and the settings it was tested with."""

    model_config = ConfigDict(extra="forbid")  # a typo in the YAML fails at load time

    version: str
    system: str
    max_tokens: int
    effort: Literal["low", "medium", "high", "xhigh", "max"]


class Contact(BaseModel):
    """One contact record. A field the text does not state is None, never a guess."""

    model_config = ConfigDict(extra="forbid")  # adds additionalProperties: false to the schema

    name: str | None
    email: str | None
    phone: str | None
    company: str | None
    title: str | None


def load_prompt(path: Path) -> PromptConfig:
    """Read and validate a prompt file."""
    return PromptConfig(**yaml.safe_load(path.read_text()))


def settings(cfg: PromptConfig) -> dict:
    """What every call sends besides the messages: the prompt file and the reply's shape."""
    shape = {"type": "json_schema", "schema": Contact.model_json_schema()}
    return {
        "max_tokens": cfg.max_tokens,
        "system": cfg.system,
        "output_config": {"effort": cfg.effort, "format": shape},
    }


def extract(cfg: PromptConfig, text: str) -> Contact:
    """One text in, one validated Contact out.

    Raises NoText if the reply was cut off (max_tokens) or refused.
    """
    response = call(
        f"extract {cfg.version}",
        messages=[{"role": "user", "content": f"<text>\n{text}\n</text>"}],
        **settings(cfg),
    )
    return Contact.model_validate_json(claude_text(response))


def main() -> None:
    cfg = load_prompt(PROMPT)
    for name, text in SAMPLES.items():
        contact = extract(cfg, text)
        print(f"{name}: {json.dumps(contact.model_dump(), ensure_ascii=False)}")


if __name__ == "__main__":
    main()
