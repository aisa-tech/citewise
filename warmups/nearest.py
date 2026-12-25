"""Ask a question and print the 3 nearest chunks: search by meaning, not by shared words."""

import json
import sys

import numpy as np

from sourcebook.chunk import CHUNKS
from sourcebook.embed import VECTORS, embed_query

TOP = 3

if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit('usage: python -m warmups.nearest "your question"')
    with CHUNKS.open(encoding="utf-8") as f:
        chunks = [json.loads(line) for line in f]
    vectors = np.load(VECTORS)
    if len(vectors) != len(chunks):
        sys.exit(f"{len(vectors)} vectors for {len(chunks)} chunks: run sourcebook.embed again")
    scores = vectors @ embed_query(sys.argv[1])
    for i in np.argsort(-scores)[:TOP]:
        c = chunks[i]
        print(f"{scores[i]:.3f}  {c['id']}  ({c['section'] or c['title']})")
        print(f"       {c['text'][:200]}…")
