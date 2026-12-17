"""Day 7: change one setting at a time and record what happens.

Run from the repo root:  uv run python -m warmups.experiment
Every run is logged by llm.client.call(), including the cut-off one, so the
numbers for EXPERIMENTS.md come from logs/calls.jsonl.
"""

import sys

import anthropic

from llm.client import MODEL, ask
from llm.text import NoText

Q = "In two sentences, what is a context window?"

# name -> (settings, expected outcome). "answer" means text should come back.
RUNS = {
    "baseline": ({}, "answer"),
    "baseline again": ({}, "answer"),
    "max_tokens 40": ({"max_tokens": 40}, "max_tokens"),  # cut off on purpose
    "max_tokens 2000": ({"max_tokens": 2000}, "answer"),
    "system prompt": ({"system": "Explain it to a ten year old"}, "answer"),
    "effort low": ({"output_config": {"effort": "low"}}, "answer"),
    "effort high": ({"output_config": {"effort": "high"}}, "answer"),
    "temperature 0.2": ({"extra_body": {"temperature": 0.2}}, "400"),
}


def run_one(settings: dict) -> str:
    """Make one call and name its outcome: answer, max_tokens, refusal, empty or 400."""
    try:
        ask(Q, **settings)
    except NoText as exc:
        return str(exc)
    except anthropic.BadRequestError:
        return "400"
    return "answer"


def main() -> None:
    surprises = 0
    for name, (settings, expected) in RUNS.items():
        print(f"Run: {name:<17}", end="", flush=True)
        try:
            outcome = run_one(settings)
        except anthropic.NotFoundError:
            sys.exit(f"Model not found (404): LLM_MODEL is {MODEL!r}. Use a current model ID.")
        if outcome == expected:
            print(f"as expected: {outcome}")
        else:
            surprises += 1
            print(f"UNEXPECTED: got {outcome}, expected {expected}")
    print(f"{len(RUNS)} runs, {surprises} unexpected. Numbers are in logs/calls.jsonl.")


if __name__ == "__main__":
    main()
