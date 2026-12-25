from pathlib import Path

from llm.client import call
from llm.text import claude_text

belge = Path("data/corpus/k8s/concepts/architecture/leases.md").read_text()
soru = "Which Kubernetes feature uses Leases for node heartbeats, and in which namespace?"


def sor(purpose: str, content: str) -> str:
    response = call(purpose, max_tokens=400, messages=[{"role": "user", "content": content}])
    return claude_text(response)


print("\nBELGESİZ:", sor("d15 without docs", soru))
print(
    "\nBELGEYLE:",
    sor("d15 with docs", f"<source>{belge}</source>\n\nAnswer only from the source: {soru}"),
)
