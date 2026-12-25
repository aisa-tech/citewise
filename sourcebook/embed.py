"""Turn chunks and questions into vectors with a small local model: no API, no cost per call."""

import functools
import json

import numpy as np
from sentence_transformers import SentenceTransformer

from sourcebook.chunk import CHUNKS

MODEL = "BAAI/bge-small-en-v1.5"
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "
VECTORS = CHUNKS.with_name("vectors.npy")


@functools.cache
def model() -> SentenceTransformer:
    """Load the model once per process; later calls reuse it."""
    return SentenceTransformer(MODEL)


def embed_chunks(texts: list[str]) -> np.ndarray:
    """One normalized 384-number vector per chunk text, in the same order."""
    return model().encode(texts, batch_size=64, normalize_embeddings=True, show_progress_bar=True)


def embed_query(question: str) -> np.ndarray:
    """A question's vector; bge expects the search prefix on questions, never on chunks."""
    return model().encode(QUERY_PREFIX + question, normalize_embeddings=True)


def cut_short(texts: list[str]) -> list[int]:
    """Positions of texts longer than the model reads: it drops the rest without an error."""
    limit = model().max_seq_length
    return [i for i, t in enumerate(texts) if len(model().tokenizer(t)["input_ids"]) > limit]


if __name__ == "__main__":
    with CHUNKS.open(encoding="utf-8") as f:
        texts = [json.loads(line)["text"] for line in f]
    short = cut_short(texts)
    print(
        f"{len(short)} of {len(texts)} chunks are over {model().max_seq_length} tokens and get cut"
    )
    vectors = embed_chunks(texts)
    np.save(VECTORS, vectors)
    print(f"{vectors.shape} {vectors.dtype} -> {VECTORS}")
