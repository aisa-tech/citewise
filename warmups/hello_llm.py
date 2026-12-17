"""Day 6 warm-up: the same question with different settings, one logged call each.

Run from the repo root:  uv run python -m warmups.hello_llm
Needs ANTHROPIC_API_KEY; LLM_MODEL picks the model (see .env.example).
"""

import sys

import anthropic

from llm.client import MODEL, ask
from llm.text import NoText

Q = "In two sentences, what is a context window?"

RUNS = {
    "default": {},
    "max_tokens=40": {"max_tokens": 40},  # too small: the answer gets cut off
    "effort low": {"output_config": {"effort": "low"}},
    "temperature 0.2": {"extra_body": {"temperature": 0.2}},  # a 400 on the latest models
}


def main() -> None:
    for name, options in RUNS.items():
        print(f"--- {name}")
        try:
            print(ask(Q, **options))
        except NoText as exc:
            print(f"No answer: the reply was {exc} (see logs/calls.jsonl)")
        except anthropic.BadRequestError as exc:
            print(f"Bad request (400): {exc.body['error']['message']}")
        except anthropic.NotFoundError:
            sys.exit(f"Model not found (404): LLM_MODEL is {MODEL!r}. Use a current model ID.")
        except anthropic.AuthenticationError:
            sys.exit("Key rejected (401): check ANTHROPIC_API_KEY.")


if __name__ == "__main__":
    main()
