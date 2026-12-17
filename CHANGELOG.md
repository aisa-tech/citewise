# Changelog

One entry per tag, newest first. Say what changed and which number it moved,
so a reviewer can see how the system grew. Copy the v0.1 block for each new tag.

## v0.2 · 2026-12-17

### Added

- Extractor CLI `warmups/extract.py`: text or stdin in, schema-validated
  contact record out (JSON on stdout, summary on stderr); `--prompt v3/v4/v5`,
  `--fill-company`.
- Two read-only tools in `warmups/tools.py`: `lookup_company(domain)`,
  `find_person(name)` (first and last name, whole words). Tool loop capped at
  4 calls; tool errors go back to the model as `is_error`.
- Prompt files `prompts/extract_v4.yaml` (one tool), `extract_v5.yaml` (two).
- Call log rows carry `run_id` and `tool_calls`.
- 20 hand-labeled inputs `eval/extract_cases.jsonl` and
  `warmups/eval_extract.py` (field-level accuracy, misses listed).
- Capstone corpus: 489 Kubernetes docs in `data/corpus/k8s/` (CC BY 4.0),
  described in `data/README.md`; 44 docs (9%) marked `acl: ["admin"]`.

### Measured

- Field accuracy, n = 20: name, email, phone, company, title all 20/20
  (first run 19, 18, 20, 19, 20; two misses fixed: comparison case, and
  `find_person("Bob")` matching "Bob Stone"). Regression set, not unseen text.
- Tool vs workflow for the company field, n = 5: both 5/5; workflow 2.7×
  cheaper ($0.000098 vs $0.000268 per text).
- Tests: 36 offline.

### Known issues

- 20/20 is on the inputs the fixes were made against; no held-out set yet.
- Editing a tool description changes what the model reads without changing
  the prompt version; results don't record a fingerprint yet.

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
