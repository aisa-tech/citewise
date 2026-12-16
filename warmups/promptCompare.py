"""Day 8: compare prompt versions on the same input, several runs each."""

from pathlib import Path

from llm.client import ask

TEXT = """Hi team, forwarding below.

John Snow | Senior Data Scientist | | john.snow@northOfTheWall.com"""

RUNS = 3

# Vague baseline: everything in a single user message, no rules
# vague = ask(f"Get the contact info from this: {TEXT}", max_tokens=500)
# print("VAGUE:\n", vague, "\n")

for version in ["v1", "v2"]:
    system = Path(f"prompts/extract_{version}.md").read_text()
    for i in range(RUNS):
        structured = ask(f"<text>\n{TEXT.strip()}\n</text>", max_tokens=500, system=system)
        print(f"{version} run {i + 1}: {structured}\n")
