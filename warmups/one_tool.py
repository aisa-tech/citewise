"""one tool, one round trip, by hand.

Run from the repo root:
    uv run python -m warmups.one_tool "John Snow | john.snow@northOfTheWall.com"
"""

import sys

from llm.client import call
from warmups.tools import definitions, run_tool

# Steps 1-2 (the function and its description for the model) live in
# warmups/tools.py, shared with the extractor.
TOOLS = definitions(["lookup_company"])


def question(text: str) -> list[dict]:
    """The first user message: the question and the text inside a tag."""
    return [
        {
            "role": "user",
            "content": f"Which company does this person work for?\n<text>\n{text}\n</text>",
        }
    ]


def answer_text(response) -> str:
    return "".join(b.text for b in response.content if b.type == "text")


def ask_with_tool(text: str) -> str:
    """One round trip by hand, printing every step."""
    messages = question(text)

    # Step 3: first call, the model sees the question and the tool
    r1 = call("d11 step 1", max_tokens=1000, tools=TOOLS, messages=messages)
    print("step 3) stop_reason:", r1.stop_reason, "| blocks:", [b.type for b in r1.content])
    if r1.stop_reason != "tool_use":
        return answer_text(r1)

    # Step 4: our code runs the tool
    tool_use = next(b for b in r1.content if b.type == "tool_use")
    result, _ = run_tool(tool_use.name, tool_use.input)
    print("step 4) model asked:", tool_use.name, tool_use.input, "| we return:", result)

    # Step 5: send the result back
    messages.append({"role": "assistant", "content": r1.content})
    messages.append(
        {
            "role": "user",
            "content": [{"type": "tool_result", "tool_use_id": tool_use.id, "content": result}],
        }
    )

    # Step 6: second call, the model reads the result and answers
    r2 = call("d11 step 2", max_tokens=1000, tools=TOOLS, messages=messages)
    print("step 6) stop_reason:", r2.stop_reason)
    return answer_text(r2)


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit('usage: uv run python -m warmups.one_tool "<text with a name and an email>"')
    print("answer:", ask_with_tool(sys.argv[1]))


if __name__ == "__main__":
    main()
