import anthropic

from llm.client import call

Q = (
    "Ali is twice as old as Ayse was when Ali was as old as Ayse is now. "
    "Ayse is 24. How old is Ali? End with 'Answer: <number>'."
)

try:
    call(
        "d9 prefill",
        max_tokens=500,
        messages=[
            {"role": "user", "content": "Give the contact as JSON: Jane Doe, jane@acme.io"},
            {"role": "assistant", "content": "{"},
        ],
    )
except anthropic.BadRequestError as exc:
    print("prefill ->", exc.status_code, exc.body["error"]["message"], "\n")


# 2) Same question: with and without "think step by step", at two effort levels
def run(label: str, prompt: str, effort: str) -> None:
    r = call(
        label,
        max_tokens=4000,
        messages=[{"role": "user", "content": prompt}],
        thinking={"type": "adaptive", "display": "summarized"},
        output_config={"effort": effort},
    )
    thinking = "".join(b.thinking for b in r.content if b.type == "thinking")
    text = "".join(b.text for b in r.content if b.type == "text")
    last_line = text.strip().splitlines()[-1]
    print(
        f"{label:22} out={r.usage.output_tokens:5} "
        f"thinking_chars={len(thinking):5} text_chars={len(text):5} | {last_line}"
    )


for effort in ["low", "high"]:
    run(f"plain {effort}", Q, effort)
    run(f"step-by-step {effort}", "Think step by step. " + Q, effort)
