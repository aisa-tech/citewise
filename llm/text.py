class NoText(Exception):
    """The response has no usable text: refused, cut off, or empty."""


def claude_text(resp) -> str:
    """Join the text blocks of an Anthropic Message.

    Never read resp.content[0].text: current models think by default, so
    the first block can be a thinking block, and a refusal can come back
    with no text at all.
    """
    if resp.stop_reason in ("refusal", "max_tokens"):
        raise NoText(resp.stop_reason)  # declined, or cut off mid-answer
    text = "".join(b.text for b in resp.content if b.type == "text")
    if not text.strip():
        raise NoText("empty")
    return text
