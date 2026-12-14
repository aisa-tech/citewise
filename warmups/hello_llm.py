import anthropic

from llm.client import MODEL, ask

q = "what is the context window of the cloude models? "
try:
    print("TTTTTTTTTTTTTTTTTTTTTTTTTTTT")
    print("1--------------", ask(q))
    print("TTTTTTTTTTTTTTTTTTTTTTTTTTTT")
    print("2--------------", ask(q, max_tokens=40))
    print("TTTTTTTTTTTTTTTTTTTTTTTTTTTT")
    print("3--------------", ask(q, output_config={"effort": "low"}))
    print("TTTTTTTTTTTTTTTTTTTTTTTTTTTT")
    print("4--------------", ask(q, extra_body={"temperature": 0.2}))  # a 400 on the latest models
except anthropic.BadRequestError as exc:
    print(f"Bad request (400): {exc.body['error']['message']}")
except anthropic.NotFoundError:
    print(f"Model not found (404): LLM_MODEL is {MODEL!r}. Use a current model ID.")
except anthropic.AuthenticationError:
    print("Key rejected (401): check ANTHROPIC_API_KEY.")
