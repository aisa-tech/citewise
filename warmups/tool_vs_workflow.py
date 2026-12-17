"""Day 13: who decides to look the company up, the model (tool) or our code (workflow)?

    A  tool:     prompt v4 offers lookup_company; the model decides when to call it.
    B  workflow: prompt v3 has no tools; code fills a missing company afterwards.

Run from the repo root:  uv run python -m warmups.tool_vs_workflow
Makes 2 x len(TEXTS) extractions (each A needing the tool costs 2 calls).
"""

from warmups.extract import extract, fill_company, load_prompt

# text -> the company a correct record has
TEXTS = {
    "Best, Jane Doe, CTO | Acme Inc | jane@acme.io": "Acme Inc",
    "John Snow | Senior Data Scientist | john.snow@northOfTheWall.com": "Night's Watch Ltd",
    "Thanks, Arya — arya@winterfell.example": "Winterfell Holdings",
    "Talk soon, Mia Wong | mia@unknown.dev": None,
    "Cheers, Bob": None,
}


def main() -> None:
    a_cfg, b_cfg = load_prompt("v4"), load_prompt("v3")
    totals = {"A": [0, 0, 0, 0.0], "B": [0, 0, 0, 0.0]}  # correct, calls, tokens in, cost
    print(f"{'text':<40} {'A company':<22} {'B company':<22}")
    for text, expected in TEXTS.items():
        a = extract(a_cfg, text)
        b = fill_company(extract(b_cfg, text))
        for key, r in (("A", a), ("B", b)):
            t = totals[key]
            t[0] += r.contact.company == expected
            t[1] += r.calls
            t[2] += r.input_tokens
            t[3] += r.cost_usd
        print(f"{text[:39]:<40} {a.contact.company!s:<22} {b.contact.company!s:<22}")

    n = len(TEXTS)
    print()
    for key, label in (("A", "tool (v4)"), ("B", "workflow (v3+code)")):
        correct, calls, tokens_in, cost = totals[key]
        print(
            f"{label:<20} company {correct}/{n} · {calls} calls · "
            f"{tokens_in} in · ${cost:.6f} total · ${cost / n:.6f}/text"
        )


if __name__ == "__main__":
    main()
