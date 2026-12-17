# Experiments

Model: claude-haiku-5-5 · Question: "In two sentences, what is a context window?"

## Day 7: changing one setting at a time

Script: `uv run python -m warmups.experiment`

| Run | Setting | stop_reason | in | out | latency (s) |
|---|---|---|---|---|---|
| baseline | — | end_turn | 21 | 87 | 1.14 |
| baseline again | — | end_turn | 21 | 78 | 0.77 |
| max_tokens 40 | max_tokens=40 | max_tokens | 21 | 40 | 0.54 |
| max_tokens 2000 | max_tokens=2000 | end_turn | 21 | 84 | 0.82 |
| system prompt | "Explain it to a ten year old" | end_turn | 32 | 256 | 1.69 |
| effort low | effort=low | end_turn | 21 | 80 | 0.86 |
| effort high | effort=high | end_turn | 21 | 78 | 0.79 |
| temperature 0.2 | temperature=0.2 | 400 error | — | — | — |

### What I learned
- Same question twice → 87 vs 78 tokens. Answers aren't identical.
- max_tokens=40 → empty answer. Thinking used all 40 tokens before any text.
- max_tokens=2000 didn't make the answer longer. It's a ceiling, not a target.
- The system prompt cost +11 input tokens but tripled the output (256).
- effort low vs high: no real difference on an easy question.
- temperature is rejected (400) on this model.

### Rerun after the v0.1 review (ask() now uses claude_text())

Same script, same question, 2026-12-16. The script now states the expected
outcome of each run and flags anything else.

| Run | stop_reason | in | out | outcome |
|---|---|---|---|---|
| baseline | end_turn | 20 | 79 | answer (expected) |
| baseline again | end_turn | 20 | 87 | answer (expected) |
| max_tokens 40 | max_tokens | 20 | 40 | `NoText("max_tokens")` (expected) |
| max_tokens 2000 | end_turn | 20 | 96 | answer (expected) |
| system prompt | end_turn | 31 | 254 | answer (expected) |
| effort low | end_turn | 20 | 75 | answer (expected) |
| effort high | end_turn | 20 | 80 | answer (expected) |
| temperature 0.2 | — | — | — | 400 (expected) |

- 8 runs, 0 unexpected. Before the fix the 40-token run was reported as
  "Success" with an empty answer.
- The cut-off call is still logged (row written before `NoText` is raised).
- Run-to-run variation again: baseline 79 vs 87, max_tokens 2000 → 96.

## Conversation: the API is stateless

Script: `uv run python -m warmups.conversation`

| Turn | in | out |
|---|---|---|
| 1 | 20 | 80 |
| 2 | 120 | 49 |
| 3 | 187 | 173 |

Input grows every turn because the whole history is sent again.

## Day 8: vague prompt vs structured prompt

Script: `uv run python -m warmups.promptCompare` · max_tokens=500

- **Vague:** one user message, `"Get the contract info from this: …"` (note the typo, "contract").
- **Structured:** `prompts/extract_v1.md` as `system`, the text wrapped in `<text>…</text>` as the user message.

Input: a signature line with name, title, phone and email (`…@northOfTheWall.com`), no company name.

| Run | Prompt | in | out | latency (s) | Result |
|---|---|---|---|---|---|
| 1 | vague | 67 | 232 | 1.60 | Prose + Markdown list: "no contract information" |
| 2 | structured v1 | 305 | 63 | 0.57 | Valid JSON, `company: null` |
| 3 | vague | 67 | 234 | 1.65 | Same as run 1 |
| 4 | structured v1, no `<example>` | 206 | 63 | 0.85 | Identical JSON to run 2 |
| 5 | vague, phone removed | 59 | 271 | 1.77 | Prose, no phone |
| 6 | structured v1, phone removed | 297 | 64 | 0.62 | `phone: null` ✅, **`company: "northOfTheWall"`** ❌ |

### What I learned
- The vague prompt did what was written, not what was meant: the typo "contract" made it answer a different question, in prose that code cannot parse.
- The structured prompt returned the exact 5-field JSON every time.
- Cheaper despite a longer prompt: vague ≈ $0.000123 (67 in / 232 out), structured ≈ $0.000062 (305 in / 63 out). Output tokens cost 5× input on Haiku 5.5.
- The `<example>` cost 99 input tokens per call and changed nothing on this easy input (n = 1).
- Missing phone → `phone: null`, as the rule says.
- **Run 6 broke the "never guess" rule:** the company was derived from the email domain. Run 2, on almost the same input, gave `null`. One run is not evidence; a rule is only as strong as the model's reading of it.
- Fix to test: `prompts/extract_v2.md` with an explicit rule, "Do not derive the company from the email domain."

### v1 vs v2 on the same input (phone removed, no company name)

v2 = v1 + one rule: "Do not derive the company from the email domain. If no company name is written, use null."

| Prompt | in tokens | Runs | `company` invented | `company: null` |
|---|---|---|---|---|
| v1 | 296–297 | 14 (1 earlier + 3 + 10) | 1 (`"northOfTheWall"`) | 13 |
| v2 | 321–322 | 14 (1 earlier + 3 + 10) | 0 | 14 |

- The failure is rare: about 1 in 14 runs on v1. Three runs would have missed it.
- v2's 0/14 vs v1's 1/14 is not proof that v2 is better; at this sample size the
  difference can be chance.
- Decision: keep v2. It costs +25 input tokens per call and states the intended
  behavior explicitly. The real test is Day 14's 20 labeled inputs.

## Day 9: prefill, "think step by step" and effort

Script: `uv run python -m warmups.reasoning` · `thinking={"type": "adaptive", "display": "summarized"}` · max_tokens=4000

Question: "Ali is twice as old as Ayse was when Ali was as old as Ayse is now. Ayse is 24. How old is Ali?" (correct: 32)

**Prefill** (`{"role": "assistant", "content": "{"}` as the last message): `400 This model does not support assistant message prefill.`

Two runs per condition (run A / run B):

| Condition | out tokens | thinking chars | text chars | Answer |
|---|---|---|---|---|
| plain, effort low | 306 / 353 | 0 / 0 | 628 / 742 | 32 / 32 |
| step-by-step, effort low | 438 / 410 | 298 / 344 | 458 / 437 | 32 / 32 |
| plain, effort high | 404 / 388 | 309 / 368 | 377 / 357 | 32 / 32 |
| step-by-step, effort high | 404 / 414 | 331 / 422 | 410 / 398 | 32 / 32 |

### What I learned
- Prefill is gone on Haiku 5.5; format is controlled by the system prompt or structured outputs.
- All 8 answers were correct. On this question neither effort nor "think step by step" changed accuracy.
- At effort low with a plain prompt the model used no thinking block but reasoned in the visible answer (the longest text: 628–742 chars).
- "Think step by step" at low effort added a thinking block and 57–132 output tokens; at high effort it changed almost nothing (≈ +0–26 tokens). On a reasoning model it is mostly redundant.
- Raising effort moved the reasoning from the answer into the thinking block: text shrank (≈ 700 → 370 chars) while total output stayed similar. The user sees a cleaner answer; the bill barely changes.
- Limit: one question that the model solves at every setting. Effort should be compared on harder tasks and more inputs.

## Day 10: structured outputs

Script: `uv run python -m warmups.extract` · `client.messages.parse(..., output_format=Contact)` · max_tokens=500

Input: `"Thanks!\n--\nJohn Snow | Senior Data Scientist | john.snow@northOfTheWall.com"` (no phone, no company name)

| Setup | in tokens | out tokens | Runs | Result |
|---|---|---|---|---|
| Day 8: v2 prompt, JSON asked for in the prompt | ≈ 321 | 57–64 | — | JSON text, parsed by hand |
| v2 prompt + `Contact` schema | 812 | 57 | 4 | `Contact` object, `phone=None`, `company=None` |
| v3 prompt (format rule and `<output_format>` removed) + schema | 741 | 57 | 4 | Same `Contact` every run |
| v3 YAML, effort `low`, via `call()` + `output_config.format`, 3 different inputs | 739–768 | 32–59 | 3 | All fields correct; missing fields `null` |

## Day 11: one tool, one round trip by hand

Script: `uv run python -m warmups.one_tool "<text>"` · tool `lookup_company(domain)` over `data/companies.csv` (3 rows) · `strict: true`

| Input | Call 1 stop_reason | Tool call | Our code returned | Call 2 | Final answer |
|---|---|---|---|---|---|
| A: John Snow, email only (`northOfTheWall.com`) | `tool_use` (484 in / 111 out) | `lookup_company("northOfTheWall.com")` | `"Night's Watch Ltd"` | 617 in / 37 out | Night's Watch Ltd |
| B: Jane Doe, "Acme Inc" written | `end_turn` (483 in / 96 out) | none | — | — | Acme Inc, from the text |
| C: Bob, unknown domain | `tool_use` (476 in / 90 out) | `lookup_company("unknown-startup.dev")` | `None` | 577 in / 104 out | "Not in our list, can't tell"; no guess |

### What I learned
- The model never runs the tool; it returns a `tool_use` request and our code runs it.
- The tool was called only when the text lacked a company name (A, C) and not otherwise (B): the description's "use it only when…" sentence steered it.
- An unknown domain returned `None` and the model said so instead of inventing a company.
- Call 2 is larger than call 1 (+101 to +133 input tokens): it re-sends the question, the assistant's thinking + `tool_use` blocks, and the `tool_result`.
- The model sent `northOfTheWall.com` with capitals; `lookup_company` lowercases before comparing.
- A tool round trip = 2 API calls, so roughly 2× the cost and latency of a plain answer.

### What a tool definition costs

`client.messages.count_tokens` on the same first message, with and without `tools=TOOLS`:

| Request | Input tokens |
|---|---|
| Question + text, no tools | 45 |
| Same + `lookup_company` definition | 474 |
| Difference | **+429** per call |

Tool definitions are sent to the model as prompt text and billed on every call that includes them.

### Why the model called (or didn't call) the tool

Same script with `thinking={"type": "adaptive", "display": "summarized"}`:

| Input | stop_reason | Thinking summary |
|---|---|---|
| John, email only | `tool_use` | "the text only gives me his email address. I'll look up the company using the northOfTheWall.com domain." |
| Jane, "Acme Inc" written | `end_turn` | "the tool is only for cases where there's an email but no company name. That condition isn't met here" |

- Jane's thinking repeats the description's "only when … no company name" condition almost word for word: the description drove the decision.
- `if r1.stop_reason != "tool_use"` in our code only reads a decision the model already made.

## Day 12: calls that survive

Script: `uv run python -m warmups.survive` · client defaults: `timeout=60 s`, `max_retries=3`

| Case | Wall time | Outcome | Log row |
|---|---|---|---|
| normal | 0.82 s | 20 in / 50 out, $0.000027 | `retries: 0`, `cost_usd: 2.7e-05` |
| `temperature=0.2` (400) | 0.17 s | `BadRequestError 400: temperature: Extra inputs are not permitted` | `error: BadRequestError`, `status_code: 400` |
| `timeout=0.2 s`, `max_retries=2` | 2.01 s | `APITimeoutError` after all retries | `error: APITimeoutError`, `status_code: null` |

### What I learned
- The 400 failed in 0.17 s with no retry: a bad request fails the same way every time.
- The timeout case made 3 attempts (1 + 2 retries): 3 × 0.2 s of waiting plus backoff of ≈ 0.5 s and ≈ 1 s (with jitter) ≈ 2 s.
- With `timeout × (retries + 1)` plus backoff, the worst-case wait of one call is much longer than its timeout. Defaults here: 60 s × 4 attempts + backoff ≈ 4 min.
- Failed calls now appear in the log; before Day 12 a 400 left no row.
- A plain one-sentence answer on Haiku 5.5 costs ≈ $0.00003.

### Spend so far (from `logs/calls.jsonl`)

| | Value |
|---|---|
| Rows in the log | 158 (28 in the Day 12 format with `purpose`, `cost_usd`) |
| Estimated spend, all rows (Haiku 5.5 prices) | ≈ $0.016 |
| Errors logged since Day 12 | 3 `BadRequestError`, 2 `APITimeoutError` |
| Cost by purpose (Day 12-format rows) | d11 $0.00126 · "what…" $0.00039 · extract $0.00030 · d13 $0.00030 · d12 $0.00005 |

Two weeks of experiments cost under 2 cents on Haiku 5.5.

### What I learned
- The schema adds ≈ 490 input tokens per call: the SDK turns `Contact` into a JSON schema and the API adds it to the prompt. Billed, not visible.
- With the schema enforced by the API, the prompt's format rule and `<output_format>` block are redundant. Removing them (v3) saved 71 tokens per call with identical results.
- Rules about meaning (never guess, null, not from the email domain) and the example stay in the prompt: the schema guarantees shape, not truth.
- Input tokens are identical across runs because the request is identical. Output tokens were also identical (57): a fixed format with values copied from the text leaves little room for variation. Not guaranteed: different values or a thinking block would change the count.

## Day 13: extractor CLI, two tools, tool vs workflow

Model: claude-haiku-5-5 · effort low · prompts in `prompts/extract_v3..v5.yaml`

### When does the model call a tool? (prompt v5, both tools)

Script: `uv run python -m warmups.extract "<text>"`

| Text | Tool called | Calls | in / out | Cost | Company / email |
|---|---|---|---|---|---|
| `Jane Doe, CTO \| Acme Inc \| jane@acme.io` | none | 1 | 1439 / 59 | $0.000173 | Acme Inc (from text) |
| `John Snow \| … \| john.snow@northOfTheWall.com` | `lookup_company("northOfTheWall.com")` | 2 | 2998 / 163 | $0.000381 | Night's Watch Ltd |
| `Cheers, Bob Stone` | `find_person("Bob Stone")` → 1 match | 2 | 2958 / 129 | $0.000360 | bob.stone@acme.io, Acme Inc |
| `Regards, Stark (Winterfell office)` | `find_person("Stark")` → 2 matches | 2 | 3097 / 192 | $0.000406 | all null (ambiguous) |
| `Mia Wong \| mia@unknown.dev` | `lookup_company("unknown.dev")` → null | 2 | 2951 / 134 | $0.000362 | company null |

- The tool was called only when the text lacked the field (5/5), and never when the company was written.
- Ambiguous lookup (2 matches) → email stayed null, as the prompt says. But the model also dropped the name "Stark", which is in the text: a candidate failure for the Day 14 labeled set.
- Tool definitions (two tools) put the first call at ≈1,440 input tokens vs ≈750 for v3 without tools.
- A tool round trip doubles the calls and roughly doubles the cost of that text.

### A tool (model decides) vs B workflow (code decides)

Script: `uv run python -m warmups.tool_vs_workflow` · 5 texts, 1 run each

| | Company correct | Calls | Input tokens | Cost total | Cost per text |
|---|---|---|---|---|---|
| A: tool (v4) | 5/5 | 8 | 10,102 | $0.001340 | $0.000268 |
| B: workflow (v3 + `fill_company`) | 5/5 | 5 | 3,760 | $0.000489 | $0.000098 |

- Same accuracy on n = 5; B is 2.7× cheaper and always one call (no round trip).
- The rule "no company + email → look up the domain" is fixed, so code can apply it: B wins for this field.
- A tool earns its cost when the decision needs reading the text (e.g. `find_person`: is this a name? is an email already there?).
- n = 5 is too small to claim equal accuracy; Day 14's 20 labeled inputs measure it properly.

## Day 14: field-level accuracy on 20 labeled inputs

Labeled set: `eval/extract_cases.jsonl` (20 cases: full signature, missing company, unknown domain, name only, ambiguous name, prompt injection, Turkish signature, two emails, team address, no contact at all).
Script: `uv run python -m warmups.eval_extract` · prompt v5 (both tools) · claude-haiku-5-5

### Run 1: exact string match

| Field | Correct |
|---|---|
| name | 19/20 |
| email | 18/20 |
| phone | 20/20 |
| company | 19/20 |
| title | 20/20 |

Failures (found from `logs/calls.jsonl`, the script did not list them yet):

| Case | Field | Got | Expected | Cause |
|---|---|---|---|---|
| 3 | email | `jon@NorthOfTheWall.com` | `jon@northofthewall.com` | Measurement: model copied the text's case; exact match is too strict |
| 6 `Cheers, Bob` | name, email, company | `Bob Stone`, `bob.stone@acme.io`, `Acme Inc` | `Bob`, null, null | Tool design: `find_person("Bob")` substring-matched "Bob Stone" (one match) and the model used it, even renaming the person |

- 2 of 20 cases fail; one is the comparison, not the model.
- Passed: prompt injection (13), ambiguous "Stark" kept as name (7), team address → name null (20), lowercase "arya stark" → "Arya Stark" (19).
- Order of checks for a failure: the label, the comparison, then the model or tool.

### Run 2: case- and space-insensitive comparison (`same()`), failures listed

| Field | Run 1 (exact) | Run 2 (`same()`) |
|---|---|---|
| name | 19/20 | 19/20 |
| email | 18/20 | 19/20 |
| phone | 20/20 | 20/20 |
| company | 19/20 | 19/20 |
| title | 20/20 | 20/20 |

Remaining failure: case 6 `Cheers, Bob` → `Bob Stone`, `bob.stone@acme.io`, `Acme Inc` (expected `Bob`, null, null).

- Normalizing the comparison fixed case 3 (a measurement error, not a model error).
- Normalization is a decision: only case and surrounding spaces are ignored; None matches only None.
- Fix chosen for case 6: `find_person` needs first and last name as whole words (code guarantee) instead of a prompt rule (a request the model may not follow).

### Run 3: `find_person` needs first and last name

Change: `find_person` returns no matches for a single word and matches whole words only; its description says so. Prompt file unchanged (still v5), so the tool text the model reads changed under the same prompt name.

| Field | Run 1 | Run 2 | Run 3 |
|---|---|---|---|
| name | 19/20 | 19/20 | 20/20 |
| email | 18/20 | 19/20 | 20/20 |
| phone | 20/20 | 20/20 | 20/20 |
| company | 19/20 | 19/20 | 20/20 |
| title | 20/20 | 20/20 | 20/20 |

n = 20 inputs, 5 fields each (100 checks). Tests: 36 passed.

- Case 6 `Cheers, Bob`: the model no longer called `find_person`; name stays "Bob", email and company null.
- No regressions on the other 19 cases.
- 20/20 is on the set the fix was made against: the set is now a regression check, not proof of accuracy on new text. New messy inputs are needed to measure that.
- Between Run 2 and Run 3 a broken description (duplicated line, missing line) was sent to the model for one run; it still scored 20/20, so a correct score does not prove the input was correct.
