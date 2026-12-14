import anthropic

from llm.client import MODEL, ask

Q = " In two sentences, what is a context window?"

RUNS = {
    "baseline": {},
    "baseline again": {},
    "max_tokens": {"max_tokens": 40},
    "max_tokens 2000": {"max_tokens": 2000},
    "system prompt": {"system": "Explain it to a ten year old"},
    "effort low": {"output_config": {"effort": "low"}},
    "effort high": {"output_config": {"effort": "high"}},
    "temperature 0.2": {"extra_body": {"temperature": 0.2}},
}


for name, change in RUNS.items():
    print(f"Run: {name:<17}", end="", flush=True)
    try:
        ask(Q, **change)
    except anthropic.BadRequestError as exc:
        print(f"Bad request (400): {exc.body['error']['message']}")
    except anthropic.NotFoundError:
        print(f"Model not found (404): LLM_MODEL is {MODEL!r}. Use a current model ID.")
    except Exception as exc:
        print(f"Unexpected error: {exc}")
    else:
        print("Success")
    print("--------------------------------")
