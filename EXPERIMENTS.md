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
