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
