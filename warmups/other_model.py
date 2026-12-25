"""Wrong on purpose: embed the question with a different model than the chunks. No error, bad results."""

import json
import sys

import numpy as np
from sentence_transformers import SentenceTransformer

from sourcebook.chunk import CHUNKS
from sourcebook.embed import VECTORS

OTHER = "sentence-transformers/all-MiniLM-L6-v2"  # also 384 numbers, so the shapes match

if __name__ == "__main__":
    with CHUNKS.open(encoding="utf-8") as f:
        chunks = [json.loads(line) for line in f]
    question = SentenceTransformer(OTHER).encode(sys.argv[1], normalize_embeddings=True)
    print(f"question vector: {question.shape}, chunk vectors: {np.load(VECTORS).shape}")
    scores = np.load(VECTORS) @ question
    for i in np.argsort(-scores)[:3]:
        print(f"{scores[i]:.3f}  {chunks[i]['id']}")
