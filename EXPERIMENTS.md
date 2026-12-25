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

## Day 15: closed book vs open book

Question (fixed in `QUESTION`): "Which Kubernetes version made the PodReadyToStartContainers condition stable?"
Script: `uv run python -m warmups.open_book [pages…]` · claude-haiku-5-5 · `max_tokens` 1500

### Closed book (no pages, no system prompt), 3 runs

| Run | Answer | in | out | Cost |
|---|---|---|---|---|
| 1 | v1.32, with a history (alpha `PodHasNetwork` v1.25, renamed, beta v1.29, GA v1.32) | 35 | 377 | $0.000192 |
| 2 | v1.32 (alpha v1.25, beta v1.29) | 35 | 288 | $0.000148 |
| 3 | v1.32 | 35 | 283 | $0.000145 |

- 35 input tokens: the question only, so every word of the answer came from the weights.
- Three runs agree (the lesson's runs gave 1.32, 1.34, 1.32), output length differs every time, and the tone is confident with no hedge. Agreement shows what the model tends to say, not what is true.

### Open book: the right page, 4-rule system prompt

`… open_book data/corpus/k8s/concepts/workloads/pods/pod-lifecycle.md`

| Run | Prompt | in | out | Cost | Answer |
|---|---|---|---|---|---|
| closed (avg of 3) | question only | 35 | ~316 | ~$0.000162 | v1.32 (wrong) |
| open, `pod-lifecycle.md` | 47,282 characters | 16,953 | 179 | $0.001785 | v1.37, quotes the marker, `[1]` (right) |

- Ground truth: `pod-lifecycle.md` line 695, under "Pod readiness to start containers": `feature-state for_k8s_version="v1.37" state="stable"`. Line 637 (v1.14) is a different section; a number means something only with its heading.
- Same model, same question: only the prompt changed.
- Input tokens ×484, cost ×11: closed-book cost was 98% output; open-book cost is 95% input. Output fell (179 vs ~316): the answer was on the page.
- 47,282 / 16,953 = 2.79 characters per token (not 4).
- One useful line cost ~17K tokens: the reason to send chunks, not pages.

### Open book: right subject, answer not on the page

`… open_book data/corpus/k8s/concepts/workloads/pods/pod-condition.md`

| Prompt | in | out | Cost | Answer |
|---|---|---|---|---|
| 15,359 characters | 5,734 | 163 | $0.000655 | "I don't know." Cites [1] for the feature gate name; says the page gives no version |

- The model did not fall back on memory (v1.32): rule 4 gave it a way out.
- Why no version: line 107 is a Hugo template tag, `{{< feature-state feature_gate_name="PodReadyToStartContainersCondition" >}}`. The website fills the version at build time from the feature-gate page in `reference/` (not in our corpus); the raw file never has it.
- The answer follows the page. When an answer is poor, check what was retrieved first.

### Why not load it all?

| Prompt | Pages | Characters | in (tokens) | Cost | Latency | Answer |
|---|---|---|---|---|---|---|
| `pod-lifecycle.md` | 1 | 47,282 | 16,953 | $0.0018 | 1.56 s | v1.37 [1] |
| `pods/*.md` | 17 | 245,763 | 88,775 | $0.0090 | 2.65 s | v1.37, no citation |
| whole corpus | 489 | 5,012,487 | 1,878,747 (API count) | — | 4.51 s to reject | 400 `prompt is too long: 1878747 tokens > 1000000 maximum` |

- 17 pages: right answer but no `[n]`, though rule 3 asks for one; with one page it cited. A rule is a request; Day 19 checks citations in code.
- Whole corpus: a hard cap, refused, not trimmed; 400 is not retried. The failed call is in `logs/calls.jsonl` (error rows since Day 12), so the token count was readable even though the traceback was cut off.
- 5,012,487 / 1,878,747 = 2.67 characters per token. Divide-by-four estimate: 1.25 M (a third too low); 2.8 estimate: 1.8 M.
- If it fit (input above 100K at $0.50/M): $0.94 per question, $940 per 1,000 questions; RAG with ~4,000 tokens at $0.10/M: $0.0004 and $0.40 (~2,300×). At the lesson's $2/M: $3.76 vs $0.008.
- One run each: read as a direction, not a benchmark.

## Day 16 · Parse, chunk, embed

### Parser v1: grep for a known fact

| Check on `pod-lifecycle.md` | Raw file | Parsed v1 |
|---|---|---|
| `grep "1.37"` | line 695 (feature-state tag) | 0 lines |
| line 24 | `If a {{< glossary_tooltip term_id="node" >}} dies` | `If a  dies` |

- 41 template tags on this page; corpus-wide: glossary_tooltip 903, feature-state 397.
- v1 deletes every tag, so both the version and the word "node" are gone, silently.

### Parser v2: tags become words

| Check on `pod-lifecycle.md` | Parsed v1 | Parsed v2 |
|---|---|---|
| `grep "1.37"` | 0 lines | line 688 `Feature state: v1.37 stable`, under `### Pod readiness to start containers` (line 686) |
| `grep "If a node dies"` | 0 lines (`If a  dies`) | lines 19 and 143 |

### Chunker v1 (MAX_WORDS 220, OVERLAP 40)

| Scope | Pages | Chunks | Median words | Max words |
|---|---|---|---|---|
| `concepts/workloads/pods` | 17 | 269 | 137 | 375 (`dynamic-containers.md#8`, a bullet list with no blank lines) || whole corpus | 489 | 5,808 | 111 | 643 |

- 28 pages give 0 chunks, all `_index.md` (front matter only, no body). 461 pages are in the index.
- 599 chunks (10%) are over 220 words: paragraphs and lists with no blank line are never split.
- 553 chunks carry `acl: ["admin"]`, from 43 of the 44 admin docs (`tasks/tls/_index.md` is empty).

### Chunker v2: heading path and highlight fixes

| Version | Chunks | Median | Max | Chunks with a code comment as heading |
|---|---|---|---|---|
| v1 | 5,808 | 111 | 643 | 27 |
| v2 (`(level, name)` path, `highlight` → fence) | 5,804 | 108 | 641 | 0 |

- Paths checked against `grep "^#"`: `Reserve Compute Resources … > Node Allocatable > System Reserved`, no `prerequisites >` parent.
- Same seed showed different chunks: the list shrank by 4, so position-based sampling picks others. To track the very same chunks, save their ids.

### Parser v3: skew versions and images

- `skew currentVersion|latestVersion` → `1.38`: `topology-manager.md` now has 4 lines with `In Kubernetes 1.38` (predicted 3; the raw grep was cut by `head -3`). 151 tags corpus-wide.
- Images: 22 `![alt](src)` in 15 files left a stray `!` before the alt text.
- `whatsnext` cut: 5,804 → 5,475 chunks (−329, exactly the whatsnext chunks), median 114, max 641; `grep -c "> whatsnext"` = 0.
- Left as is: 53 chunks contain `{{`, all Go templates inside code (`kubectl … --template='{{…}}'`), real content. Code blocks are flattened to one line by `" ".join`.

### Embeddings: bge-small-en-v1.5, 512-token limit

- 5,475 chunks embedded in 39 s on the Mac GPU (MPS), 86 batches of 64; `vectors.npy` (5475, 384) float32. No API cost.
- `cut_short`: **224 of 5,475 (4.1%) over 512 tokens**. 184 of them contain code fences; 185 have ≤240 words (inside the word budget, over the token budget).
- Largest: `concepts/security/pod-security-standards.md#3`, 641 words, 4,879 tokens (a table, 7.6 tokens per word): the model sees ~10% of it.

| MAX_WORDS / OVERLAP | Chunks | Over 512 tokens | Largest (tokens) |
|---|---|---|---|
| 220 / 40 | 5,475 | 224 (4.1%) | 4,879 |
| 180 / 30 | 6,021 | 129 (2.1%) | 4,862 |
| 280 / 30 (a typo for 180) | 4,945 | 363 (7.3%) | — |

- Smaller word budgets halve the problem but cannot reach zero: the rest are single code blocks and tables `pack()` never splits. Real fix: budget in tokens and split oversized paragraphs. Deferred until recall@5 (Day 21) shows whether the cut chunks cost answers.
- The 280 run was a typo, caught because both numbers moved the wrong way against the written prediction (fewer chunks, more cut).
- Re-run with 180/30 (saved): 6,021 chunks, 129 over 512 tokens, vectors (6021, 384). Matches the measurement.

### First search: nearest 3 chunks (`warmups/nearest.py`)

| Question (no shared key words) | Rank 1 | Where the answer is |
|---|---|---|
| "My container keeps restarting and the wait between restarts gets longer each time. Why?" | 0.747 `init-containers.md#16` (restart reasons, not the answer) | rank 2, `pod-lifecycle.md#23`: "backoff delay (10s, 20s, 40s, …), capped at 300 seconds" |
| "How long does Kubernetes wait before it force-kills a container when I delete a pod?" | 0.862 `pod-termination.md#8`: "graceful within 30 seconds" | ranks 1 and 2 |
| "Which Kubernetes version made the PodReadyToStartContainers condition stable?" (Day 15) | 0.825 `pod-condition.md#5` (no version) | rank 3, 0.790 `pod-lifecycle.md#40`: "Feature state: v1.37 stable" |

- Docs say "grace period", "backoff"; the questions say "force-kill", "wait gets longer". Matched by meaning.
- Version question: the page about the condition ranks first; the answer is on another page. Top 1 would give "I don't know" (as on Day 15); top 3 includes v1.37.
- Corpus gap: `pod-condition.md` writes `{{< feature-state feature_gate_name="PodReadyToStartContainersCondition" >}}`; the site looks the version up in `reference/…/feature-gates/`, which the corpus excludes. 238 of ~397 feature-state tags use `feature_gate_name` (no version in our text), ~138 `for_k8s_version`, 21 `state=`. Possible fix: a gate → version table from the feature-gate files. Decide after the Day 21 eval.

### A retrieval miss: same question, different words

Target: `node-pressure-eviction.md`, section "Pod selection for kubelet eviction".

| Question | Target rank | Top 3 |
|---|---|---|
| "My node ran out of memory and Kubernetes killed my pod. Why that one?" | 420 | `assign-memory-resource.md#7`, `#6` (container over its own limit), `manage-resources-containers.md#42` |
| "When a node runs low on memory, which pods does the kubelet evict first?" | 5 | `node-pressure-eviction.md#34`, `#0`, `reserve-compute-resources.md#11` |

- Docs say "evict"; the user says "killed". "Killed" pulls the container-OOM pages. Embeddings narrow the vocabulary gap but do not close it. Day 18 (BM25 + RRF) and the Day 21 eval follow up.
- Side finding: 502 chunks contain HTML-like tags (code 380, li 368, td 316, tr 159, p 142, br 54, …); `node-pressure-eviction.md#0` starts with `</br>`. Some are real (`<none>` in kubectl output, `<<EOF`). HTML tables explain the 4,879-token chunk. Not fixed yet.

### Wrong on purpose: question embedded with another model

| Question model | Top 3 | Scores |
|---|---|---|
| bge-small-en-v1.5 (same as chunks) | `pod-termination.md#8`, `#4`, `force-delete-stateful-set-pod.md#4` | 0.862, 0.833, 0.828 |
| all-MiniLM-L6-v2 | `pod-lifecycle.md#55`, `updating-configuration-via-a-configmap.md#10`, `job.md#47` | 0.202, 0.192, 0.189 |

- Both models output 384 numbers, so `(6021, 384) @ (384,)` runs with no error. Results are unrelated pages. The only visible sign is scores around 0.2 instead of 0.8.

