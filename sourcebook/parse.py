"""Parse one Markdown page of the corpus: its title, and clean text that keeps the headings."""

import re
import sys
from pathlib import Path

FRONT = re.compile(r"---\n(.*?)\n---\n", re.S)
TAG = re.compile(r"\{\{[<%]\s*/?([\w-]+)(.*?)[>%]\}\}", re.S)
ATTR = re.compile(r'([\w-]+)="([^"]*)"')
K8S_VERSION = "1.38"  # params.version in the site's hugo.toml at the corpus commit (data/README)


def tag_text(m: re.Match[str]) -> str:
    """What a template tag says, in words; tags that only style the page say nothing."""
    name, args = m.group(1), m.group(2)
    attrs = dict(ATTR.findall(args))
    if name == "feature-state":
        return "Feature state: " + " ".join(attrs.values())
    if name == "glossary_tooltip":
        return attrs.get("text") or attrs.get("term_id", "")
    if name == "heading":
        return args.strip().strip('"')
    if name == "skew" and args.split() and args.split()[0] in ("currentVersion", "latestVersion"):
        return K8S_VERSION
    if name == "highlight":
        return "```"  # a code block: the chunker must not read its # comments as headings
    return ""


def parse(raw: str) -> tuple[str, str]:
    """Return a page's title and its clean text: the headings and the prose, without the markup."""
    front = FRONT.match(raw)
    title = re.search(r"^title: *(.+)$", front.group(1), re.M) if front else None
    text = raw[front.end() :] if front else raw
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)  # comments
    text = TAG.sub(tag_text, text)  # template tags
    # "what's next" link list, always last
    text = re.sub(r"^ *## whatsnext\b.*", "", text, flags=re.M | re.S)
    text = re.sub(r" *\{#[\w-]+\}", "", text)  # anchors on headings
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)  # images: a text index can't see them
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)  # links: keep the words, drop the address
    return (title.group(1).strip("\"'") if title else ""), text


if __name__ == "__main__":
    title, text = parse(Path(sys.argv[1]).read_text(encoding="utf-8"))
    print(title)
    print(text)
