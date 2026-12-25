"""Print 20 random chunks to read by eye: the check no metric replaces."""

import json
import random

from sourcebook.chunk import CHUNKS

SEED, SAMPLE = 16, 20

if __name__ == "__main__":
    with CHUNKS.open(encoding="utf-8") as f:
        chunks = [json.loads(line) for line in f]
    random.seed(SEED)
    for c in random.sample(chunks, SAMPLE):
        print(f"--- {c['id']}  ({len(c['text'].split())} words)")
        print(c["text"])
        print()
