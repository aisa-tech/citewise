import json

from warmups.extract import extract, load_prompt

FIELDS = ["name", "email", "phone", "company", "title"]


def same(got, expected):
    """Equal after ignoring case and surrounding spaces; None only matches None."""
    if got is None or expected is None:
        return got == expected
    return got.strip().casefold() == expected.strip().casefold()


cases = [json.loads(line) for line in open("eval/extract_cases.jsonl")]
cfg = load_prompt("v5")

correct = {field: 0 for field in FIELDS}

failures = []

for case in cases:
    got = extract(cfg, case["text"]).contact.model_dump()
    for field in FIELDS:
        expected = case["expected"][field]
        if same(got[field], expected):
            correct[field] += 1
        else:
            failures.append(f"#{case['id']} {field}: got {got[field]!r}, expected {expected!r}")

for field in FIELDS:
    print(f"{field:<8}{correct[field]}/{len(cases)}")

print("\nFailures:")
for line in failures:
    print(" ", line)
