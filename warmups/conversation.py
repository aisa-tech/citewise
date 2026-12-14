from llm.client import chat

Questions = [
    "In two sentences, what is a context window?",
    "In one sentence, what happens when a chat grows past it?",
    "In one sentence, how would I notice that in my log?",
]
messages = []
for q in Questions:
    messages.append({"role": "user", "content": q})
    response = chat(messages)
    messages.append({"role": "assistant", "content": response})
    print(response)
    print("--------------------------------")
