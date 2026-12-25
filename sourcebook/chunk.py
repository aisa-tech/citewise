"""Split every corpus page into chunks: by heading first, then by paragraph."""

import json
import re
import sys
from collections.abc import Iterator
from pathlib import Path

from sourcebook.parse import parse

DOCS = Path("data/corpus/k8s")
CHUNKS = Path("data/index/chunks.jsonl")
MAX_WORDS, OVERLAP = 180, 30
HEADING = re.compile(r"^(#{1,6}) +(.+)$")
ADMIN = ("concepts/security/", "concepts/cluster-administration/", "tasks/tls/")


def sections(text: str) -> Iterator[tuple[str, str]]:
    """Yield (heading path, body) for each section; a # inside a code fence is not a heading."""
    path: list[tuple[int, str]] = []  # (level, name) of each open heading
    lines: list[str] = []
    fenced = False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            fenced = not fenced
        heading = None if fenced else HEADING.match(line)
        if heading:
            yield " > ".join(name for _, name in path), "\n".join(lines)
            level = len(heading.group(1))
            path = [h for h in path if h[0] < level] + [(level, heading.group(2).strip())]
            lines = []
        else:
            lines.append(line)
    yield " > ".join(name for _, name in path), "\n".join(lines)


def pack(body: str) -> Iterator[str]:
    """Join whole paragraphs up to MAX_WORDS; each chunk starts with the last OVERLAP words of the one before."""
    words: list[str] = []
    for para in re.split(r"\n\s*\n", body):
        new = para.split()
        if words and len(words) + len(new) > MAX_WORDS:
            yield " ".join(words)
            words = words[-OVERLAP:]
        words += new
    if words:
        yield " ".join(words)


def chunk_doc(path: Path) -> list[dict]:
    """All chunks of one page, each with a stable id, its title and section, and who may read it."""
    doc_id = path.relative_to(DOCS).as_posix()
    title, text = parse(path.read_text(encoding="utf-8"))
    acl = ["admin"] if doc_id.startswith(ADMIN) else []
    chunks = []
    for section, body in sections(text):
        for piece in pack(body):
            heading = " > ".join(p for p in (title, section) if p)
            chunks.append(
                {
                    "id": f"{doc_id}#{len(chunks)}",
                    "doc_id": doc_id,
                    "title": title,
                    "section": section,
                    "acl": acl,
                    "text": f"{heading}\n\n{piece}",
                }
            )
    return chunks


if __name__ == "__main__":
    root = DOCS / sys.argv[1] if len(sys.argv) > 1 else DOCS
    pages = sorted(root.rglob("*.md"))
    chunks = [c for p in pages for c in chunk_doc(p)]
    CHUNKS.parent.mkdir(parents=True, exist_ok=True)
    with CHUNKS.open("w", encoding="utf-8") as f:
        for c in chunks:
            f.write(json.dumps(c, ensure_ascii=False) + "\n")
    sizes = sorted(len(c["text"].split()) for c in chunks)
    print(f"{len(pages)} pages -> {len(chunks)} chunks in {CHUNKS}")
    print(f"words per chunk: median {sizes[len(sizes) // 2]}, max {sizes[-1]}")
