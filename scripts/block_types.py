"""Chapter 00 checkpoint: see why you read blocks by type, never by position.

Run from the repo root:  uv run python -m scripts.block_types
Makes one real call (needs ANTHROPIC_API_KEY). It goes through call(), so it is logged.
"""

from llm.client import call
from llm.text import claude_text

resp = call(
    "block types",
    max_tokens=2048,
    messages=[{"role": "user", "content": "Name three prime numbers."}],
)
print([block.type for block in resp.content])  # may start with "thinking"
print(claude_text(resp))
