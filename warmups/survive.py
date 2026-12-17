"""Day 12: what timeouts, retries and a 400 look like through llm/client.call().

Run from the repo root:  uv run python -m warmups.survive
"""

import time

import anthropic

from llm.client import call, cost_usd

MESSAGES = [{"role": "user", "content": "In one sentence, what is a retry?"}]

CASES = {
    "normal": {},
    "400 (never retried)": {"extra_body": {"temperature": 0.2}},
    "timeout 0.2s, 2 retries": {"timeout": 0.2, "max_retries": 2},
}

for name, options in CASES.items():
    start = time.perf_counter()
    try:
        r = call(f"d12 {name}", max_tokens=1000, messages=MESSAGES, **options)
        cost = cost_usd(r.model, r.usage.input_tokens, r.usage.output_tokens)
        outcome = f"ok, {r.usage.input_tokens} in / {r.usage.output_tokens} out, ${cost:.6f}"
    except anthropic.BadRequestError as exc:
        outcome = f"BadRequestError {exc.status_code}: {exc.body['error']['message']}"
    except anthropic.APITimeoutError:
        outcome = "APITimeoutError after all retries"
    print(f"{name:24} {time.perf_counter() - start:5.2f}s  {outcome}")
