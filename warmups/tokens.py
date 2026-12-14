"""Count tokens for the same content in different forms (no model output, no charge for output)."""

from llm.client import MODEL, client

SAMPLES = {
    "English": "My name is Isa",
    "Turkish": "Benim adim Isa",
    "Python": "def add(a: int, b: int) -> int:\n    return a + b\n",
    "JSON": '{"name": "Ada Lovelace", "email": "ada@example.com", "company": "Analytical"}',
    "YAML": "name: Ada Lovelace\nemail: ada@example.com\ncompany: Analytical\n",
    "Prose": "Ada Lovelace works at Analytical. Her email is ada@example.com.",
}


def count(text: str) -> int:
    r = client.messages.count_tokens(model=MODEL, messages=[{"role": "user", "content": text}])
    return r.input_tokens


overhead = count("a") - 1  # the message wrapper costs a few tokens too
print("| sample | chars | tokens | chars/token |")
print("|---|---|---|---|")
for name, text in SAMPLES.items():
    n = count(text) - overhead
    print(f"| {name} | {len(text)} | {n} | {len(text) / n:.1f} |")
