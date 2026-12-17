# Changelog

One entry per tag, newest first. Say what changed and which number it moved,
so a reviewer can see how the system grew. Copy the v0.1 block for each new tag.

## v0.1.1 · 2026-12-16

Fixes from the v0.1 review.

### Fixed

- `ask()` and `chat()` return text through `claude_text()`, so a cut-off,
  refused or empty reply raises `NoText` instead of returning `""`.
- `warmups/hello_llm.py`: one result line per run; the 40-token run prints
  `No answer: the reply was max_tokens` instead of a blank line.
- `warmups/experiment.py`: each run has an expected outcome; the 40-token run
  counts as expected `max_tokens`, not "Success".
- `scripts/block_types.py` goes through `call()`, so every model call is logged.
  One call site left: `llm/client.py`.
- README: "Run it" section (clone, `uv sync`, key, `hello_llm`).

### Also in this tag (Days 8–12)

- Prompt files (`prompts/`), structured extraction (`warmups/extract.py`),
  one-tool round trip (`warmups/one_tool.py`), timeouts, retries and cost in
  the call log.

### Measured

- `experiment.py` rerun: 8 runs, 0 unexpected outcomes (EXPERIMENTS.md).
- Tests: 22 offline, no key.

## v0.1 · YYYY-MM-DD

### Added

- What now runs that didn't before.

### Measured

- The numbers this release produced, each with its n.

### Known issues

- What's still broken or untested.
