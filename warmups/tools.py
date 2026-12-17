"""Tools the extractor can offer the model, and the code that runs them.

The model never runs a tool. It returns a tool_use request; run_tool() checks
the name, runs the Python function and returns its result as a JSON string.
"""

import csv
import json
from collections.abc import Callable
from dataclasses import dataclass
from functools import cache
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"
COMPANIES = DATA / "companies.csv"
PEOPLE = DATA / "people.csv"
MAX_MATCHES = 5  # a tool result is input tokens: never send a whole table back


# --- the functions: plain Python, testable without a model -----------------


@cache
def _companies() -> dict[str, str]:
    """domain -> company, read once per process."""
    with COMPANIES.open() as f:
        return {row["domain"].strip().lower(): row["company"] for row in csv.DictReader(f)}


@cache
def _people() -> tuple[dict[str, str], ...]:
    with PEOPLE.open() as f:
        return tuple(csv.DictReader(f))


def lookup_company(domain: str) -> str | None:
    """The company for an email domain, or None if it is not in our list."""
    return _companies().get(domain.strip().lower())


def find_person(name: str) -> list[dict[str, str]]:
    """People whose name contains every word of `name`; needs first and last name."""
    words = name.lower().split()
    if len(words) < 2:
        return []  # a first name alone ("Bob") can't identify a person
    return [p for p in _people() if set(words) <= set(p["name"].lower().split())][:MAX_MATCHES]


def email_domain(email: str | None) -> str | None:
    """'jane@Acme.io' -> 'acme.io'; None if there is no usable domain."""
    if not email or "@" not in email:
        return None
    return email.rsplit("@", 1)[1].strip().lower() or None


# --- what the model sees: name, when to use it, input schema ----------------


@dataclass(frozen=True)
class Tool:
    definition: dict  # sent to the API in `tools`
    run: Callable[[dict], dict]  # tool input -> JSON-able result


def _schema(name: str, description: str) -> dict:
    """Input schema with one required string field."""
    return {
        "type": "object",
        "properties": {name: {"type": "string", "description": description}},
        "required": [name],
        "additionalProperties": False,
    }


TOOLS: dict[str, Tool] = {
    "lookup_company": Tool(
        definition={
            "name": "lookup_company",
            "description": (
                "Look up the company name for an email domain in our company list. "
                "Use it only when the text has an email address but no company name. "
                "Returns the company name, or null if the domain is unknown."
            ),
            "strict": True,
            "input_schema": _schema("domain", "Email domain, e.g. acme.io"),
        },
        run=lambda args: {"company": lookup_company(args["domain"])},
    ),
    "find_person": Tool(
        definition={
            "name": "find_person",
            "description": (
                "Search our staff directory by name. Use it only when the text has a "
                "person's full name (first and last) but no email address. A single "
                "name returns no matches. Returns up to 5 matches, each with "
                "name, email and company. Zero matches or several matches mean the "
                "person cannot be identified."
            ),
            "strict": True,
            "input_schema": _schema("name", "The person's name as written, e.g. Bob Stone"),
        },
        run=lambda args: {"matches": find_person(args["name"])},
    ),
}


def definitions(names: list[str]) -> list[dict]:
    """The `tools` list for an API request."""
    return [TOOLS[name].definition for name in names]


def run_tool(name: str, args: dict) -> tuple[str, bool]:
    """Run one tool request. Returns (JSON result, is_error); never raises.

    An error goes back to the model as a tool_result with is_error=True, so it
    can answer without the tool instead of the whole extraction crashing.
    """
    tool = TOOLS.get(name)
    if tool is None:
        return json.dumps({"error": f"unknown tool: {name}"}), True
    try:
        return json.dumps(tool.run(args), ensure_ascii=False), False
    except (KeyError, TypeError, ValueError) as exc:
        return json.dumps({"error": f"{type(exc).__name__}: {exc}"}), True
